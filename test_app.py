import os, io, json, datetime, unittest, uuid, concurrent.futures

os.environ.update(DB=":memory:", ENABLE_EVAL="1", REMINDER_SECONDS="0")
from unittest.mock import patch
import app, agent, tms

unittest.addModuleCleanup(app.db.close)
from email.message import Message
from urllib.error import HTTPError


def fresh(**kw):
    return (
        dict(
            awb=uuid.uuid4().hex,
            ndr_id=uuid.uuid4().hex,
            reason_code="CUSTOMER_NOT_REACHABLE",
            city="Mumbai",
            brand="Wakefit",
        )
        | kw
    )


def post(path, data):
    h = object.__new__(app.Handler)
    h.command = "POST"
    h.path = path
    h.headers = Message()
    h.headers["Content-Type"] = "application/json"
    raw = json.dumps(data).encode()
    h.headers["Content-Length"] = str(len(raw))
    h.rfile = io.BytesIO(raw)
    h.send = lambda obj, status=200: obj
    return h.route()


class Test(unittest.TestCase):
    def test_lost_response(self):
        e = fresh()
        seen = set()
        attempts = []

        def transport(req, **kw):
            if not req.data:
                return io.BytesIO(json.dumps({"items": [e]}).encode())
            key = req.headers["Idempotency-key"]
            attempts.append(key)
            if key not in seen:
                seen.add(key)
                raise TimeoutError()
            return io.BytesIO(b"{}")

        with patch("urllib.request.urlopen", transport), patch("time.sleep"), patch(
            "agent.today", return_value=datetime.date(2026, 12, 21)
        ):
            route = "/api/eval/conversations"
            r = post(route, dict(awb=e["awb"], tms_api_key="test"))
            self.assertTrue(r["messages"][0]["text"])
            path = route + "/" + r["conversation_id"] + "/messages"
            post(path, dict(text="kal shaam"))
            self.assertFalse(attempts)
            with concurrent.futures.ThreadPoolExecutor(2) as pool:
                replies = list(
                    pool.map(lambda _: post(path, dict(text="haan")), range(2))
                )
            self.assertEqual(sum(bool(x["messages"]) for x in replies), 1)
            self.assertEqual(len(seen), 1)
            self.assertEqual(len(attempts), 2)

    def test_stop(self):
        c = app.create(fresh(customer={"phone": "fake"}), "test")
        with patch("tms.write") as w:
            self.assertTrue(app.message(c["id"], "STOP"))
            self.assertFalse(app.message(c["id"], "hello"))
            self.assertFalse(
                app.create(fresh(customer={"phone": "fake"}), "test")["messages"]
            )
            w.assert_called_once()

    def test_reminder(self):
        i = app.create(fresh())["id"]
        for _ in range(4):
            app.tick(i)
        self.assertEqual(len(app.get(i)["messages"]), 2)
        self.assertEqual(app.get(i)["state"], "Human")

    def test_voice(self):
        i = app.create(fresh(customer={"phone": "dummy"}, voice_consent=True), "voice")[
            "id"
        ]
        with patch.dict(os.environ, VOICE="1", TWILIO_SID="sid"), patch(
            "app.voice"
        ) as call:
            for _ in range(3):
                app.tick(i)
            call.assert_called_once()
            self.assertEqual(len(app.get(i)["messages"]), 1)

    def test_takeover(self):
        i = app.create(fresh())["id"]
        app.operator(i, "take", "")
        self.assertFalse(app.message(i, "cancel"))
        app.operator(i, "send", "Hello")
        app.operator(i, "release", "")
        self.assertTrue(app.message(i, "upi link"))

    def test_sunday(self):
        c, _ = agent.start(fresh())
        for t in ["tomorrow evening", "in 3 days morning", "2026-12-31 morning", "yes"]:
            _, p = agent.turn(c, t, None, datetime.date(2026, 12, 26))
            if t == "in 3 days morning":
                self.assertEqual(c["pending"]["date"], "2026-12-29")
            else:
                self.assertIsNone(p)

    def test_pin(self):
        c, _ = agent.start(fresh(reason_code="ADDRESS_ISSUE"))
        agent.turn(c, "Flat 21, near tower, 400013", lambda p: False)
        self.assertIsNone(c["pending"])
        agent.turn(c, "400021", lambda p: True)
        self.assertEqual(c["pending"]["landmark"], "tower")

    def test_pages(self):
        with patch(
            "urllib.request.urlopen",
            side_effect=[
                HTTPError("", 429, "", {"Retry-After": "3"}, None),
                HTTPError("", 500, "", {}, None),
                io.BytesIO(b'{"data":[1],"next_page":2}'),
                io.BytesIO(b'{"data":[2],"next_page":null}'),
            ],
        ), patch("time.sleep") as sleep:
            self.assertEqual(list(tms.events("pages")), [1, 2])
            self.assertGreaterEqual(sleep.call_args_list[1].args[0], 3)

    def test_review(self):
        i = app.create(fresh(), "key")["id"]
        with patch("tms.write", side_effect=[TimeoutError(), {}]) as w:
            app.message(i, "cancel")
            app.message(i, "yes")
            self.assertEqual(app.get(i)["state"], "Review")
            app.operator(i, "retry", "")
            self.assertEqual(w.call_args_list[0], w.call_args_list[1])
            self.assertEqual(app.get(i)["state"], "Resolved")

    def test_policy(self):
        c, _ = agent.start(fresh(brand="ExampleRestricted"))
        agent.turn(c, "online payment", None)
        self.assertEqual(c["state"], "Human")

    def test_synthetic_phone_reuse(self):
        with patch("tms.write"):
            a = app.create(fresh(customer={"phone": "shared"}), "trial", True)
            app.message(a["id"], "STOP")
            self.assertFalse(app.message(a["id"], "hello"))
            b = app.create(fresh(customer={"phone": "shared"}), "trial", True)
            self.assertTrue(b["messages"])

    def test_voice_demo_once(self):
        with patch.dict(
            os.environ,
            VOICE="1",
            TWILIO_SID="demo",
            TWILIO_TOKEN="demo",
            TWILIO_FROM="test",
            VOICE_TEST_TO="+910000000000",
            OPS_TOKEN="test",
        ), patch("app.voice") as call:
            self.assertTrue(app.voice_demo()["submitted"])
            with self.assertRaises(ValueError):
                app.voice_demo()
            call.assert_called_once()

    def test_voice_webhook(self):
        from urllib.parse import parse_qs
        import xml.etree.ElementTree as ET

        with patch.dict(
            os.environ,
            TWILIO_SID="test",
            TWILIO_TOKEN="fake",
            TWILIO_FROM="+12025550111",
            VOICE_BASE_URL="https://example.org",
            VOICE="1",
        ), patch("urllib.request.urlopen") as send:
            c = app.create(
                fresh(customer={"phone": "+12025550112"}, voice_consent=True), "webhook"
            )
            send.return_value.__enter__.return_value = io.BytesIO(b'{"sid":"trial"}')
            app.tick(c["id"])
            body = parse_qs(send.call_args.args[0].data.decode())
            url = body["Url"][0]
            self.assertRegex(url, r"^https://example.org/voice/[a-f0-9]{32}$")
            h = object.__new__(app.Handler)
            h.command = "POST"
            h.headers = {"Content-Length": "13"}
            h.rfile = io.BytesIO(b"CallSid=trial")
            h.path = url.removeprefix("https://example.org")
            h.send = lambda obj, status=200, mime=None: (status, obj, mime)
            status, xml, mime = h.route()
            self.assertEqual((status, mime), (200, "application/xml"))
            self.assertIn("tomorrow", ET.fromstring(xml).findtext("Gather/Say"))
            self.assertNotIn(c["awb"], str(xml))
            with patch("app.time.time", return_value=9999999999):
                self.assertEqual(h.route()[0], 404)
            app.operator(c["id"], "take", "")
            self.assertIn(b"Hangup", h.route()[1])


class VoiceFlow(unittest.TestCase):
    def setUp(self):
        self.clock = patch("agent.today", return_value=datetime.date(2026, 12, 21))
        self.clock.start()
        self.addCleanup(self.clock.stop)
        c = app.create(fresh(), "sandbox-test")
        c.update(voice_ticket="abc", call_sid="demo")
        app.save(c)
        self.i = c["id"]
        self.write = patch("tms.write")
        self.mock = self.write.start()
        self.addCleanup(self.write.stop)
        self.assertIn("Gather", self.step(0))

    def step(self, n, s="", **kw):
        return app.voice_step(
            self.i, n, dict(CallSid="demo", SpeechResult=s) | kw
        ).decode()

    def test_change(self):
        self.assertIn("evening", self.step(1, "Tomorrow evening."))
        self.assertIn("morning", self.step(2, "Actually, tomorrow morning."))
        self.mock.assert_not_called()
        self.assertIn("confirmed", self.step(3, "Yes."))
        self.step(3, "Yes.")
        self.mock.assert_called_once()
        self.assertEqual(self.mock.call_args.args[-1]["slot"], "morning")

    def test_keypad(self):
        for n, key in enumerate("131", 1):
            self.step(n, Digits=key)
        self.assertEqual(app.get(self.i)["outcome"]["slot"], "evening")

    def test_voice_stop(self):
        self.step(1, "Stop.")
        self.assertFalse(app.message(self.i, "tomorrow morning"))
        self.assertEqual(app.get(self.i)["action"], "opt_out")

    def test_handoff(self):
        self.step(1, Digits="0")
        self.assertEqual(app.get(self.i)["state"], "Human")
        self.mock.assert_not_called()

    def test_silence(self):
        self.step(1)
        self.step(2)
        self.assertEqual(app.get(self.i)["state"], "Human")
        self.mock.assert_not_called()

    def test_untrusted_and_uncertain(self):
        self.assertIn("Hangup", self.step(1, "return it", CallSid="other"))
        self.step(1, "return it")
        self.step(2, "yes", Confidence=".2")
        self.mock.assert_not_called()
        self.step(3, "no")
        self.assertIsNone(app.get(self.i)["pending"])

    def test_prepay(self):
        self.step(1, "Can I pay online?")
        self.step(2, "yes")
        self.assertEqual(app.get(self.i)["action"], "prepaid")

    def test_chat_interrupts(self):
        self.step(1, "return it")
        app.message(self.i, "I have a question")
        self.assertIn("Hangup", self.step(2, "yes"))
        self.mock.assert_not_called()

    def test_slow_write(self):
        import threading

        ready = threading.Event()
        self.mock.side_effect = lambda *args: ready.wait(1)
        self.step(1, "tomorrow morning")
        result = app.voice_callback(
            self.i, 2, {"CallSid": "demo", "Digits": "1"}, wait=0.02
        )
        self.assertIn(b"still checking", result)
        ready.set()
        with app.locks[self.i]:
            self.assertEqual(app.get(self.i)["state"], "Resolved")

    def test_phone_screening(self):
        prompt = self.step(1, "I Vil Si ife dis person is D available.")
        self.assertIn("Pause", prompt)
        self.assertIn("Gather", prompt)
        self.assertFalse(app.get(self.i).get("pending"))
        self.assertIn("tomorrow evening", self.step(2, "Hello"))
        self.assertIn("Should I", self.step(3, "tomorrow evening"))
        self.mock.assert_not_called()
        self.step(4, "yes")
        self.mock.assert_called_once()

    def test_voicemail(self):
        self.assertIn("Hangup", self.step(1, "Please leave a message after the beep."))
        self.mock.assert_not_called()

    def test_indic_voice_and_recognition(self):
        import calls, xml.etree.ElementTree as ET

        for lang, voice, word in [
            ("hi", "Google.hi-IN-Standard-A", "नमस्ते"),
            ("ta", "Google.ta-IN-Standard-C", "வணக்கம்"),
        ]:
            c, _ = agent.start(fresh(language=lang))
            xml = ET.fromstring(
                calls.speak(calls.opening(c), "/next", lang=calls.language(c))
            )
            gather = xml.find("Gather")
            self.assertEqual(gather.get("language"), lang + "-IN")
            self.assertEqual(gather.find("Say").get("voice"), voice)
            self.assertIn(word, gather.findtext("Say"))

    def test_hindi_voice(self):
        self.assertIn("नमस्ते", self.step(1, Digits="8"))
        self.assertIn("शाम", self.step(2, "कल शाम को आ जाइए"))
        self.assertIn("सुबह", self.step(3, "परसों सुबह"))
        self.assertIn("तय हो गया", self.step(4, "हाँ"))
        self.assertEqual(app.get(self.i)["outcome"]["date"], "2026-12-23")
        self.mock.assert_called_once()

    def test_tamil_voice(self):
        self.assertIn("வணக்கம்", self.step(1, "Tamil please"))
        self.assertIn("மாலையில்", self.step(2, "நாளை மாலை வரவும்"))
        self.assertIn("காலையில்", self.step(3, "நாளை மறுநாள் காலை"))
        self.assertIn("உறுதி", self.step(4, "ஆமாம்"))
        self.assertEqual(app.get(self.i)["outcome"]["date"], "2026-12-23")
        self.mock.assert_called_once()

    def test_switch_pending(self):
        self.step(1, "tomorrow morning")
        self.assertIn("सुबह", self.step(2, "Hindi"))
        self.assertIn("காலையில்", self.step(3, Digits="9"))
        self.mock.assert_not_called()
        self.assertIn("morning", self.step(4, Digits="7"))
        self.step(5, Digits="1")
        self.mock.assert_called_once()

    def test_localized_stop_and_rejection(self):
        self.step(1, "தமிழ்")
        self.step(2, "நாளை காலை")
        self.step(3, "இல்லை")
        self.mock.assert_not_called()
        self.assertIn("தொடர்பு", self.step(4, "நிறுத்துங்கள்"))
        self.assertEqual(app.get(self.i)["action"], "opt_out")

    def test_hindi_prepaid(self):
        self.step(1, "हिंदी")
        self.assertIn("भुगतान", self.step(2, "ऑनलाइन भुगतान करना है"))
        self.step(3, "जी हाँ")
        self.assertEqual(app.get(self.i)["action"], "prepaid")

    def test_tamil_return(self):
        self.step(1, Digits="9")
        self.assertIn("திருப்பி", self.step(2, "திருப்பி அனுப்புங்கள்"))
        self.step(3, "சரி")
        self.assertEqual(app.get(self.i)["action"], "rto")
