"""Create a fresh sandbox NDR and verify the running deployment against it."""

import os, urllib.request, json, datetime, time
import tms, agent

key = os.environ["SMOKE_KEY"]
root = os.getenv("APP_URL", "http://127.0.0.1:8080").rstrip("/")


def post(path, **body):
    r = urllib.request.Request(
        root + "/api/eval/conversations" + path,
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    return json.load(urllib.request.urlopen(r, timeout=180))


fresh = tms.request(
    key,
    "sandbox/ndr",
    dict(
        reason_code="CUSTOMER_NOT_REACHABLE",
        language="en",
        customer_name="Test Customer",
    ),
    __import__("uuid").uuid4().hex,
)
awb = next(
    obj["awb"]
    for obj in [fresh, *fresh.values()]
    if isinstance(obj, dict) and "awb" in obj
)
time.sleep(2.1)
case = post("", awb=awb, tms_api_key=key)
path = "/" + case["conversation_id"] + "/messages"
d = agent.today() + datetime.timedelta(days=1)
if d.weekday() == 6:
    d += datetime.timedelta(days=1)
assert post(path, text=str(d) + " evening")["messages"]
assert post(path, text="yes")["messages"]
assert not post(path, text="yes")["messages"]
time.sleep(2.1)
shipment = tms.request(key, "shipments/" + awb)
assert str(d) in json.dumps(shipment) and "evening" in json.dumps(shipment).lower()
print("Verified requested date and evening slot in sandbox shipment")
