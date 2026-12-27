import os, json, time, sqlite3, uuid, threading, hashlib, hmac, base64, statistics, re, urllib.parse, urllib.request
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from collections import defaultdict
import tms, agent, calls

env = os.getenv
os.umask(0o077)
db = sqlite3.connect(
    env("DB", "rescue.db"), check_same_thread=False, isolation_level=None
)
db.executescript(
    """
pragma journal_mode=WAL;
create table if not exists cases(id text primary key, ref text unique, data text);
create table if not exists blocked(contact text primary key);
create table if not exists pins(pin text primary key);
"""
)
# Serialize statement execution and cursor consumption on the shared connection.
# Never hold this lock during external requests.
db_lock = threading.RLock()


def sql(*args):
    with db_lock:
        return db.execute(*args).fetchall()


def one(*args):
    rows = sql(*args)
    return rows[0] if rows else None


locks = defaultdict(threading.RLock)
create_lock = threading.Lock()


def get(i):
    row = one("select data from cases where id=?", (i,))
    if not row:
        raise KeyError()
    return json.loads(row[0])


def allcases():
    return [json.loads(r[0]) for r in sql("select data from cases order by rowid")]


def save(c):
    sql(
        "update cases set data=? where id=?",
        (json.dumps(c, ensure_ascii=False), c["id"]),
    )


def log(c, event):
    c["history"].append(dict(at=time.time(), event=event))


def chat(c, role, text, channel="chat"):
    if text:
        c["messages"].append(
            dict(at=time.time(), role=role, text=text, channel=channel)
        )
        log(c, role.title() + " · " + channel)


def blocked(c):
    return bool(sql("select 1 from blocked where contact=?", (c["contact"],))[:1])


def create(e, key="", evaluation=False):
    ref = hashlib.sha256((key + "|" + e["ndr_id"]).encode()).hexdigest()
    with create_lock:
        row = one("select id from cases where ref=?", (ref,))
        if row:
            return get(row[0])
        c, msg = agent.start(e)
        phone = (e.get("customer") or {}).get("phone")
        contact = hashlib.sha256(
            (key + "|" + str(e["awb"] if evaluation else phone or e["awb"])).encode()
        ).hexdigest()
        c.update(
            id=uuid.uuid4().hex,
            awb=e["awb"],
            ndr=e["ndr_id"],
            key=key,
            brand=e.get("brand", ""),
            contact=contact,
            created=time.time(),
            attempt=e.get("attempted_at"),
            history=[],
            messages=[],
            evaluation=evaluation,
            phone=(
                phone
                if not evaluation and key and e.get("voice_consent") is True
                else None
            ),
        )
        log(c, "NDR received · " + c["reason"])
        if blocked(c):
            c.update(state="Stopped", action="opt_out")
        else:
            chat(c, "agent", msg)
        sql("insert into cases values(?,?,?)", (c["id"], ref, json.dumps(c)))
        return c


def commit(c):
    p = c["outbox"]
    k = p["action"]
    if blocked(c) and k != "opt_out":
        c.update(state="Stopped", outbox=None)
        save(c)
        return ""
    log(c, "Submitting · " + k)
    save(c)
    try:
        if c["key"]:
            tms.write(c["key"], c["awb"], c["ndr"], p)
    except Exception:
        c["state"] = "Stopped" if k == "opt_out" else "Review"
        log(c, "Unverified write · retry with same key")
        reply = "" if k == "opt_out" else agent.tr(c, "human")
    else:
        c.update(
            action=k,
            state="Stopped" if k == "opt_out" else "Resolved",
            outcome=p,
            finished=time.time(),
            outbox=None,
            pending=None,
        )
        log(c, ("TMS accepted" if c["key"] else "Local simulation") + " · " + k)
        reply = c.pop("success", "")
    chat(c, "agent", reply, "voice" if c.get("voice_commit") else "chat")
    save(c)
    return reply


def service(c, pin):
    if c["key"]:
        ok = tms.served(c["key"], pin)
    else:
        ok = bool(sql("select 1 from pins where pin=?", (pin,))[:1])
    log(c, "PIN served" if ok else "PIN unavailable")
    return ok


def message(i, text):
    with locks[i]:
        c = get(i)
        if blocked(c):
            return ""
        if c.get("voice_started") and not c.get("voice_done"):
            c.update(voice_done=True, pending=None, state="Active")
            log(c, "Customer continued in chat")
        chat(c, "customer", text)
        try:
            reply, p = agent.turn(c, text, lambda pin: service(c, pin))
        except Exception:
            c.update(state="Human", pending=None, voice_done=True)
            log(c, "Validation unavailable")
            reply, p = agent.tr(c, "human"), None
        if p:
            if p["action"] == "opt_out":
                sql("insert or ignore into blocked values(?)", (c["contact"],))
                c.update(state="Stopped", action="opt_out")
            c.update(outbox=p, success=reply)
            return commit(c)
        chat(c, "agent", reply)
        save(c)
        return reply


def operator(i, op, text):
    with locks[i]:
        c = get(i)
        if op == "retry" and c.get("outbox"):
            return commit(c)
        if (
            blocked(c)
            or c.get("outbox")
            or c["state"] in ["Closed", "Resolved", "Stopped"]
        ):
            raise ValueError()
        if op == "take":
            c.update(state="Human", pending=None, voice_done=True)
        elif op == "release" and c["state"] == "Human":
            c.update(state="Active")
        elif (
            op == "send"
            and c["state"] == "Human"
            and text
            and not re.search(
                "refund|discount|free|%|छूट|मुफ्त|रिफंड|தள்ளுபடி|இலவச", text, re.I
            )
        ):
            chat(c, "operator", text)
        else:
            raise ValueError()
        log(c, "Desk · " + op)
        save(c)


def reminder_xml(reason, demo=False):
    # No name, address, payment details or identifiers on shared voicemail.
    intro = (
        "Hello, this is a test reminder from Relay for Dellivery."
        if demo
        else "Hello, this is Dellivery."
    )
    prompt = {
        "ADDRESS_ISSUE": "We could not complete your delivery. Please open your delivery chat to confirm your address and a nearby landmark.",
        "COD_NOT_READY": "We missed you. Please open your delivery chat to choose another delivery time or review payment options.",
        "CUSTOMER_REFUSED": "Please open your delivery chat to confirm whether you still want your parcel.",
    }.get(
        reason,
        "We missed you on our last delivery attempt. Please open your delivery chat and choose a morning, afternoon, or evening slot for your next delivery.",
    )
    return f"<Response><Say>{intro} {prompt} Thank you.</Say></Response>"


def voice(c):
    number = str(c["phone"]).strip()
    if re.fullmatch("[6-9][0-9]{9}", number):
        number = "+91" + number
    if not re.fullmatch(r"\+[1-9][0-9]{7,14}", number):
        raise ValueError("Invalid number")
    sid = env("TWILIO_SID").strip()
    auth = base64.b64encode(
        (sid + ":" + os.environ["TWILIO_TOKEN"].strip()).encode()
    ).decode()
    fields = {"To": number, "From": os.environ["TWILIO_FROM"].strip()}
    origin = (env("VOICE_BASE_URL") or env("RENDER_EXTERNAL_URL") or "").rstrip("/")
    if origin.startswith("https://") and c.get("voice_ticket"):
        fields["Url"] = origin + "/voice/" + c["voice_ticket"]
    else:
        fields["Twiml"] = reminder_xml(c.get("reason"), c.get("ndr") == "demo-voice")
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(
        "https://api.twilio.com/2010-04-01/Accounts/" + sid + "/Calls.json",
        data,
        {"Authorization": "Basic " + auth},
    )
    with urllib.request.urlopen(req, timeout=10) as f:
        result = json.load(f)
        if result.get("sid"):
            c["call_sid"] = result["sid"]


def tick(i):
    with locks[i]:
        c = get(i)
        if blocked(c) or c["state"] != "Waiting":
            return
        delay = int(env("REMINDER_SECONDS", "1800"))
        if time.time() - c["created"] < delay and not c.get("demo"):
            return
        if not c.get("reminded"):
            c["reminded"] = time.time()
            if c["phone"] and env("VOICE") == "1" and env("TWILIO_SID"):
                c["voice_ticket"] = uuid.uuid4().hex
                sql(
                    "create table if not exists scripts(ticket text primary key, case_id text, expires real)"
                )
                sql(
                    "insert into scripts values(?,?,?)",
                    (c["voice_ticket"], i, time.time() + 600),
                )
                save(c)
                try:
                    voice(c)
                    log(c, "Voice reminder submitted")
                    c["called"] = True
                except urllib.error.HTTPError as exc:
                    try:
                        code = int(json.load(exc)["code"])
                    except Exception:
                        code = exc.code
                    log(
                        c,
                        f"Twilio rejected call · HTTP {exc.code} · provider code {code}",
                    )
                except Exception:
                    log(c, "Voice attempt uncertain")
            else:
                chat(c, "agent", agent.tr(c, "reminder"))
        elif time.time() - c["reminded"] >= delay:
            c["state"] = "Human"
            log(c, "No reply · assigned to desk")
        else:
            return
        save(c)


def tenant_key():
    if env("TMS_KEY"):
        return env("TMS_KEY")
    sql("create table if not exists tenant(id integer primary key, api_key text)")
    row = one("select api_key from tenant where id=1")
    if row:
        return row[0]
    key = tms.request(
        None, "sandbox/tenants", {"name": "Relay pilot"}, uuid.uuid4().hex
    )["api_key"]
    sql("insert into tenant values(1,?)", (key,))
    return key


def poll():
    while True:
        try:
            key = tenant_key()
            for e in tms.events(key):
                create(e, key)
        except Exception:
            print("Poll failed. Retrying next cycle.", flush=True)
        time.sleep(180)


def worker():
    while True:
        for c in allcases():
            if (
                c.get("voice_started")
                and not c.get("voice_done")
                and time.time() - c["last_voice_at"] > 120
            ):
                with locks[c["id"]]:
                    c = get(c["id"])
                    if (
                        not c.get("voice_done")
                        and time.time() - c["last_voice_at"] > 120
                        and c["state"] in ("Active", "Waiting", "Confirm")
                    ):
                        c.update(state="Human", pending=None, voice_done=True)
                        log(c, "Call ended without a confirmed choice")
                        save(c)
            if c["state"] == "Waiting" and time.time() - c.get(
                "reminded", c["created"]
            ) >= int(env("REMINDER_SECONDS", "1800")):
                tick(c["id"])
        time.sleep(5)


def voice_callback(i, step, form, wait=3):
    # Keep Twilio responsive while the locked, idempotent TMS operation finishes.
    result = []
    job = threading.Thread(
        target=lambda: result.append(voice_step(i, step, form)), daemon=True
    )
    job.start()
    job.join(wait)
    if result:
        return result[0]
    return calls.speak(
        "I'm still checking this. Please check your delivery chat for the final status. Goodbye."
    )


def voice_step(i, step, form):
    with locks[i]:
        c = get(i)
        if (
            blocked(c)
            or c["state"] in ("Human", "Stopped", "Closed", "Resolved", "Review")
            or c.get("voice_done")
        ):
            return calls.speak("")
        if c.get("call_sid") and c["call_sid"] != form.get("CallSid"):
            return calls.speak("")
        if step != c.get("voice_step", 0):
            return calls.speak("")
        c["voice_step"] = step + 1
        c["last_voice_at"] = time.time()
        if step == 0:
            if c["state"] != "Waiting":
                return calls.speak("")
            c.update(voice_started=True)
            log(c, "Interactive call connected")
            reply = calls.opening(c)
        else:
            text = (form.get("Digits") or form.get("SpeechResult") or "").strip()[:400]
            try:
                confidence = float(form.get("Confidence") or 1)
            except ValueError:
                confidence = 0
            if text:
                chat(
                    c,
                    "customer",
                    re.sub(r"(?:[0-9][ -]?){5,}", "[private number]", text),
                    "voice",
                )
            else:
                log(c, "No voice input")
            reply, command = calls.handle(c, text, confidence)
            if command:
                if command["action"] == "opt_out":
                    sql("insert or ignore into blocked values(?)", (c["contact"],))
                    c.update(state="Stopped", action="opt_out")
                c.update(outbox=command, success=reply, voice_commit=True)
                save(c)
                return calls.speak(commit(c))
            if step >= 8 and not c.get("voice_done"):
                c.update(voice_done=True, state="Human", pending=None)
                reply = "Please continue with our delivery team in chat. Goodbye."
        if c.get("voice_done"):
            log(c, "Voice conversation ended")
        chat(c, "agent", reply, "voice")
        save(c)
        origin = (env("VOICE_BASE_URL") or env("RENDER_EXTERNAL_URL") or "").rstrip("/")
        action = origin + "/voice/" + c["voice_ticket"] + "/" + str(step + 1)
        return calls.speak(
            reply,
            None if c.get("voice_done") else action,
            screening=c.get("screening", False) and not c.get("voice_done"),
        )


def voice_demo():
    # One deliberate operator action, restricted to the verified test destination.
    if env("VOICE") != "1" or not all(
        env(k)
        for k in (
            "VOICE_TEST_TO",
            "TWILIO_SID",
            "TWILIO_TOKEN",
            "TWILIO_FROM",
            "OPS_TOKEN",
        )
    ):
        raise ValueError()
    with locks["voice-demo"]:
        if any(row.get("demo") for row in allcases()):
            raise ValueError()
        if env("SANDBOX_BOOTSTRAP") == "1" and not env("TMS_KEY"):
            key = tenant_key()
            obj = tms.request(
                key,
                "sandbox/ndr",
                dict(
                    reason_code="CUSTOMER_NOT_REACHABLE",
                    language="en",
                    customer_name="Relay Demo",
                ),
                uuid.uuid4().hex,
            )
            awb = next(
                x["awb"]
                for x in [obj, *obj.values()]
                if isinstance(x, dict) and "awb" in x
            )
            e = next(tms.events(key, awb))
            c = create(e, key, True)
        else:
            c = create(
                dict(
                    awb="DEMO-CALL",
                    ndr_id="demo-voice",
                    city="Mumbai",
                    brand="Relay",
                    reason_code="CUSTOMER_NOT_REACHABLE",
                    customer={"phone": env("VOICE_TEST_TO")},
                )
            )
        c["demo"] = True
        c["contact"] = hashlib.sha256(
            ("demo|" + env("VOICE_TEST_TO")).encode()
        ).hexdigest()
        if c.get("reminded") or blocked(c) or c["state"] != "Waiting":
            raise ValueError()
        c["phone"] = env("VOICE_TEST_TO")
        log(c, "Operator authorized test reminder")
        save(c)
        tick(c["id"])
        return {
            "submitted": bool(get(c["id"]).get("called")),
            "id": c["id"],
            "awb": c["awb"],
        }


def summary():
    rows = allcases()
    resolved = [c for c in rows if c["state"] == "Resolved"]
    rescued = sum(c["action"] != "rto" for c in resolved)
    n = sum(bool(c["messages"]) for c in rows)
    cost = sum(
        sum(
            m["role"] != "customer" and m.get("channel") != "voice"
            for m in c["messages"]
        )
        * float(env("CHAT_INR", ".30"))
        + bool(c.get("called")) * float(env("VOICE_INR", "3"))
        for c in rows
    )
    metrics = {
        "Contacted": n,
        "Resolved": len(resolved),
        "Rescued": f"{100*rescued/max(n,1):.1f}%",
        "Median resolve": (
            str(
                round(
                    statistics.median(c["finished"] - c["created"] for c in resolved)
                    / 60,
                    1,
                )
            )
            + " min"
            if resolved
            else "—"
        ),
        "Est. / rescue": f"₹{cost/rescued:.2f}" if rescued else "—",
    }
    return dict(
        voice_ready=bool(
            env("VOICE") == "1" and env("VOICE_TEST_TO") and env("OPS_TOKEN")
        ),
        metrics=metrics,
        rows=[
            {
                k: c[k]
                for k in [
                    "id",
                    "awb",
                    "brand",
                    "lang",
                    "state",
                    "reason",
                    "action",
                    "city",
                ]
            }
            | dict(
                retry=bool(c.get("outbox")),
                live=bool(c["key"]),
                voice=bool(c.get("voice_ticket")),
                demo=bool(c.get("demo")),
            )
            for c in rows
        ],
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, x, status=200, mime=None):
        html = isinstance(x, bytes)
        out = x if html else json.dumps(x, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header(
            "Content-Type",
            (mime or ("text/html" if html else "application/json")) + "; charset=utf-8",
        )
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def route(self):
        path = self.path.split("?")[0]
        post = self.command == "POST"
        if path in ["/", "/chat"]:
            return self.send(Path("index.html").read_bytes())
        if path == "/health":
            return self.send({"ok": True})
        if path == "/voice-preview":
            return self.send(
                calls.speak(
                    calls.opening({"reason": "CUSTOMER_NOT_REACHABLE", "demo": True}),
                    "/voice-preview",
                ),
                mime="application/xml",
            )
        route = re.fullmatch(r"/voice/([a-f0-9]{32})(?:/([1-8]))?", path)
        if route:
            sql(
                "create table if not exists scripts(ticket text primary key, case_id text, expires real)"
            )
            row = one(
                "select case_id from scripts where ticket=? and expires>?",
                (route[1], time.time()),
            )
            if not row:
                return self.send({}, 404)
            size = int(self.headers.get("Content-Length", 0))
            if not post or not 0 <= size <= 32768:
                return self.send({}, 400)
            params = dict(
                urllib.parse.parse_qsl(
                    self.rfile.read(size).decode(), max_num_fields=150
                )
            )
            return self.send(
                voice_callback(row[0], int(route[2] or 0), params),
                mime="application/xml",
            )
        data = {}
        if post:
            size = int(self.headers.get("Content-Length", 0))
            if (
                not 0 < size < 8192
                or self.headers.get_content_type() != "application/json"
            ):
                raise ValueError()
            data = json.loads(self.rfile.read(size))
        if path.startswith("/api/eval/") and env("ENABLE_EVAL") != "1":
            return self.send({}, 404)
        if (
            path.startswith("/ops")
            and env("OPS_TOKEN")
            and not hmac.compare_digest(
                self.headers.get("Authorization", ""), "Bearer " + env("OPS_TOKEN")
            )
        ):
            return self.send({}, 401)
        if path == "/ops/voice-demo" and post and data.get("confirm") is True:
            return self.send(voice_demo())
        if path == "/ops" and not post:
            return self.send(summary())
        if path == "/api/eval/conversations" and post:
            key = data["tms_api_key"]
            if not key or not re.fullmatch("[A-Za-z0-9_-]+", data["awb"]):
                raise ValueError()
            e = next(tms.events(key, data["awb"]), None)
            if not e:
                return self.send({}, 404)
            c = create(e, key, True)
            return self.send(
                dict(
                    conversation_id=c["id"],
                    messages=(
                        [{"text": m["text"]} for m in c["messages"][:1]]
                        if not blocked(c)
                        else []
                    ),
                )
            )
        m = re.fullmatch(
            r"/(ops|chat|api/eval/conversations)/([0-9a-f]{32})(/messages)?", path
        )
        if not m:
            return self.send({}, 404)
        i = m[2]
        c = get(i)
        if m[1] == "ops":
            if post:
                operator(i, data["op"], data.get("text", "").strip())
                return self.send({})
            return self.send(
                dict(
                    messages=c["messages"],
                    history=c["history"],
                    attempt=c["attempt"],
                    outcome=c.get("outcome") or c.get("pending"),
                    voice_done=c.get("voice_done", False),
                )
            )
        if m[1] == "chat" and not post:
            return self.send(
                dict(messages=c["messages"], brand=c["brand"], state=c["state"])
            )
        if not post or not m[3] or not data["text"].strip():
            raise ValueError()
        reply = message(i, data["text"].strip())
        return self.send({"messages": [{"text": reply}] if reply else []})

    def do_GET(self):
        try:
            self.route()
        except (KeyError, ValueError, TypeError, AttributeError):
            self.send({"error": "Invalid request or unavailable action"}, 400)
        except Exception:
            self.send({"error": "Service unavailable"}, 503)

    do_POST = do_GET


if __name__ == "__main__":
    if env("HOST", "127.0.0.1") != "127.0.0.1" and not env("OPS_TOKEN"):
        raise SystemExit("Set OPS_TOKEN")
    if env("TMS_KEY") or env("SANDBOX_BOOTSTRAP") == "1":
        threading.Thread(target=poll, daemon=True).start()
    else:
        path = env("EVENTS")
        if path:
            rows = list(map(json.loads, open(path)))
        else:
            rows = [
                dict(
                    awb="DEMO" + str(i),
                    ndr_id=str(i),
                    brand="Wakefit",
                    reason_code=k,
                    city="Mumbai",
                    language="en",
                )
                for i, k in enumerate(
                    [
                        "CUSTOMER_NOT_REACHABLE",
                        "ADDRESS_ISSUE",
                        "COD_NOT_READY",
                        "CUSTOMER_REFUSED",
                    ]
                )
            ]
        db.executemany(
            "insert or ignore into pins values(?)",
            [(r.get("address", {}).get("pincode", "400013"),) for r in rows]
            + [("560038",), ("400021",)],
        )
        for e in rows:
            create(e)
    threading.Thread(target=worker, daemon=True).start()
    ThreadingHTTPServer(
        (env("HOST", "127.0.0.1"), int(env("PORT", "8080"))), Handler
    ).serve_forever()
