import urllib.request, urllib.error, urllib.parse, threading, time, random, json, os, hashlib

base = os.getenv("TMS_URL", "https://d2fx6o52qv8n2b.cloudfront.net")
guard = threading.Lock()
next_time = {}


def request(key, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    if token:
        headers["Idempotency-Key"] = token
    r = urllib.request.Request(
        base + "/v1/" + path,
        json.dumps(data).encode() if data is not None else None,
        headers,
    )
    for attempt in range(5):
        with guard:
            now = time.monotonic()
            when = max(now, next_time.get(key, 0))
            next_time[key] = when + 2.03
        time.sleep(when - now)
        wait = 2**attempt + random.random()
        try:
            with urllib.request.urlopen(r, timeout=9) as f:
                return json.loads(f.read() or b"{}")
        except urllib.error.HTTPError as ex:
            ex.close()
            if ex.code == 429:
                wait = max(wait, float(ex.headers.get("Retry-After", "5")))
            elif ex.code < 500 and ex.code != 408:
                raise
        except (OSError, ValueError, __import__("http.client").client.HTTPException):
            pass
        if attempt < 4:
            time.sleep(wait)
    raise RuntimeError("TMS unavailable")


def events(key, awb=None):
    page = 1
    seen = set()
    while page and page not in seen:
        seen.add(page)
        q = {"page": page, "per_page": 50}
        if awb:
            q["awb"] = awb
        else:
            q["status"] = "open"
        res = request(key, "ndr?" + urllib.parse.urlencode(q))
        rows = (
            res
            if isinstance(res, list)
            else next(
                res[k]
                for k in ["data", "items", "events", "results", "ndrs"]
                if k in res
            )
        )
        for e in rows:
            if not awb or e["awb"] == awb:
                yield e
        page = None if isinstance(res, list) else res.get("next_page")


def served(key, pin):
    res = request(key, "pincodes/" + pin)
    return res.get("serviceable", res.get("is_serviceable")) is True


def write(key, awb, ndr, p):
    body = p.copy()
    action = body.pop("action")
    route = {
        "address_update": "address",
        "prepaid": "payment-mode",
        "opt_out": "opt-out",
    }.get(action, action)
    token = hashlib.sha256(
        json.dumps([ndr, awb, route, body], sort_keys=True).encode()
    ).hexdigest()
    return request(
        key, "shipments/" + urllib.parse.quote(awb, safe="") + "/" + route, body, token
    )


if __name__ == "__main__":
    print(json.dumps(request(None, "sandbox/tenants", {"name": "Rescue pilot"})))
