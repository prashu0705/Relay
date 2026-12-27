"""Exercise four additional paths against a disposable sandbox tenant."""

import os, json, time, urllib.request, uuid, tms

key = os.environ["SMOKE_KEY"]
root = os.environ["APP_URL"].rstrip("/") + "/api/eval/conversations"


def post(path, **data):
    req = urllib.request.Request(
        root + path, json.dumps(data).encode(), {"Content-Type": "application/json"}
    )
    return json.load(urllib.request.urlopen(req, timeout=180))


for reason, lang, turns in [
    ("COD_NOT_READY", "ta", ["ஆன்லைனில் செலுத்தலாமா?", "ஆம், சரி"]),
    ("CUSTOMER_REFUSED", "hi", ["वापस भेजें", "हाँ"]),
    ("CUSTOMER_NOT_REACHABLE", "en", ["STOP", "try again"]),
    (
        "ADDRESS_ISSUE",
        "hinglish",
        ["Flat 302, Shanti Apartments, near SBI ATM, pin 40001", "400013", "haan"],
    ),
]:
    obj = tms.request(
        key,
        "sandbox/ndr",
        dict(reason_code=reason, language=lang, customer_name="Sandbox Tester"),
        uuid.uuid4().hex,
    )
    awb = next(
        x["awb"] for x in [obj, *obj.values()] if isinstance(x, dict) and "awb" in x
    )
    time.sleep(2.1)
    c = post("", awb=awb, tms_api_key=key)
    for turn in turns:
        reply = post("/" + c["conversation_id"] + "/messages", text=turn)
    time.sleep(2.1)
    s = tms.request(key, "shipments/" + awb)
    event = {
        "COD_NOT_READY": "PAYMENT_LINK_SENT",
        "ADDRESS_ISSUE": "ADDRESS_UPDATED",
        "CUSTOMER_REFUSED": "RTO_CONFIRMED",
        "CUSTOMER_NOT_REACHABLE": "CUSTOMER_OPTED_OUT",
    }[reason]
    assert sum(t["event"] == event for t in s["timeline"]) == 1, reason
    if event == "CUSTOMER_OPTED_OUT":
        assert not reply["messages"] and s["opted_out"]
    print("Verified", event, flush=True)
