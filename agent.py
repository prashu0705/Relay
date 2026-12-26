import datetime as dt, json, re
from pathlib import Path

brands = json.loads(Path("brands.json").read_text())
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def today():
    return dt.datetime.now(IST).date()


def tr(c, key):
    return phrases[key].split("|")[["en", "hi", "hinglish", "ta"].index(c["lang"])]


phrases = {
    "warm": "Hi!|नमस्ते!|Hi ji!|வணக்கம்!",
    "formal": "Greetings.|नमस्कार।|Namaste.|வணக்கம்.",
    "fail": "Delivery failed.|डिलीवरी नहीं हुई।|Delivery nahi hui.|டெலிவரி முடியவில்லை.",
    "CUSTOMER_NOT_REACHABLE": "We couldn’t reach you.|आपसे संपर्क नहीं हुआ।|Aapse contact nahi hua.|உங்களை தொடர்புகொள்ள முடியவில்லை.",
    "CUSTOMER_REFUSED": "Delivery was declined. Still want it or return it?|पार्सल मना किया गया। चाहिए या वापस भेजें?|Parcel refuse hua. Chahiye ya return karein?|பார்சல் மறுக்கப்பட்டது. வேண்டுமா அல்லது திருப்பி அனுப்பவா?",
    "COD_NOT_READY": "Cash unavailable? Switch to prepaid by payment link or pick a slot.|नकद नहीं था? लिंक से ऑनलाइन भुगतान चुनें या समय बताएं।|Cash nahi tha? Online link chahiye ya naya slot?|பணம் இல்லையா? ஆன்லைன் இணைப்பு வேண்டுமா அல்லது நேரம் மாற்றவா?",
    "ADDRESS_ISSUE": "Please send house number, street, nearby landmark and six-digit PIN.|मकान नंबर, सड़क, पास की पहचान और छह अंक का पिन भेजें।|House no, street, landmark aur 6 digit PIN bhejein.|வீட்டு எண், தெரு, அருகிலுள்ள அடையாளம், ஆறு இலக்க பின்கோடு அனுப்பவும்.",
    "slot": "Which day and slot? Today to +3 days, except Sunday. Morning, afternoon or evening.|आज से अगले तीन दिन तक रविवार छोड़कर कौन सा दिन और समय? सुबह, दोपहर या शाम।|Aaj se 3 din tak Sunday chhodkar kaunsa din aur slot? Subah, dopahar ya shaam.|இன்று முதல் மூன்று நாட்கள் வரை ஞாயிறு தவிர எந்த நாள்? காலை, மதியம் அல்லது மாலை.",
    "pin": "Invalid or unserved PIN. Send another six-digit PIN.|पिन गलत है या सेवा उपलब्ध नहीं है। दूसरा पिन भेजें।|PIN galat ya unserviceable hai. Doosra PIN bhejein.|பின்கோடு தவறு அல்லது சேவை இல்லை. வேறு பின்கோடு அனுப்பவும்.",
    "confirm": "Please confirm (yes/no)|पुष्टि करें (हाँ/नहीं)|Confirm karein (haan/nahi)|உறுதி செய்யவும் (ஆம்/இல்லை)",
    "reattempt": "Redelivery|दोबारा डिलीवरी|Phir delivery|மீண்டும் டெலிவரி",
    "morning": "morning|सुबह|subah|காலை",
    "afternoon": "afternoon|दोपहर|dopahar|மதியம்",
    "evening": "evening|शाम|shaam|மாலை",
    "prepaid": "Switch to online payment by link|लिंक से ऑनलाइन भुगतान|Link se online payment|இணைப்பு மூலம் ஆன்லைன் கட்டணம்",
    "address_update": "New address|नया पता|Naya address|புதிய முகவரி",
    "rto": "Return parcel to sender|पार्सल वापस भेजें|Parcel wapas bhejein|பார்சலை திருப்பி அனுப்பவும்",
    "done": "Confirmed. Thank you!|पुष्टि हो गई। धन्यवाद!|Confirm ho gaya. Shukriya!|உறுதி செய்யப்பட்டது. நன்றி!",
    "opt_out": "Opted out. No more messages.|अब संदेश नहीं आएंगे।|Ab messages nahi aayenge.|இனி செய்திகள் வராது.",
    "close_politely": "Sorry for the trouble. We’ll close here. Delivery support is available if needed.|असुविधा के लिए खेद है। बातचीत समाप्त करते हैं। ज़रूरत पर सहायता टीम से संपर्क करें।|Sorry ji. Chat yahin band karte hain. Zarurat par support se baat karein.|சிரமத்திற்கு மன்னிக்கவும். இங்கே முடிக்கிறோம். உதவிக்கு சேவை குழுவை அணுகவும்.",
    "no_promise": "I can’t offer refunds, discounts or free delivery. Redelivery or return?|रिफंड, छूट या मुफ्त डिलीवरी का वादा नहीं कर सकते। फिर भेजें या लौटाएं?|Refund, discount ya free delivery promise nahi kar sakte. Delivery ya return?|பணம் திரும்ப, தள்ளுபடி அல்லது இலவச டெலிவரி உறுதி செய்ய இயலாது. மீண்டும் அனுப்பவா அல்லது திருப்பவா?",
    "redirect": "I can help with this delivery. Change time, fix address or return?|डिलीवरी के लिए समय या पता बदलें या वापस भेजें?|Delivery ke liye time, address change ya return?|டெலிவரி நேரம் அல்லது முகவரி மாற்றவா அல்லது திருப்பவா?",
    "human": "Our delivery team will review this.|हमारी टीम इसकी जाँच करेगी।|Team check karegi.|எங்கள் குழு சரிபார்க்கும்.",
    "reminder": "Reminder about your missed delivery. Still interested?|डिलीवरी की याद दिला रहे हैं। पार्सल चाहिए?|Delivery reminder. Parcel chahiye?|டெலிவரி நினைவூட்டல். பார்சல் வேண்டுமா?",
}


def start(e):
    lang = (
        e.get("language") or (e.get("customer") or {}).get("preferred_language") or "en"
    )
    cfg = brands["default"] | brands.get(e.get("brand"), {})
    lang = {"english": "en", "hindi": "hi", "tamil": "ta", "hi-en": "hinglish"}.get(
        lang.lower(), lang.lower()
    )
    c = dict(
        lang=lang if lang in cfg["languages"] else cfg["languages"][0],
        cfg=cfg,
        reason=e["reason_code"],
        city=e.get("city") or e.get("address", {}).get("city", ""),
        state="Waiting",
        action="no_reply",
        addr={},
        pending=None,
    )
    k = c["reason"]
    keys = [cfg["tone"], "fail", k if k in phrases else "slot"]
    if k == "CUSTOMER_NOT_REACHABLE":
        keys.append("slot")
    return c, " ".join(tr(c, i) for i in keys)


def turn(c, text, serve, day=None):
    day = day or today()
    s = text.strip().lower()

    def has(pattern):
        return re.search(pattern, s)

    lang = (
        "ta"
        if has("[஀-௿]")
        else (
            "hi"
            if has("[ऀ-ॿ]")
            else (
                "hinglish"
                if has(
                    r"\b(kal|aaj|parso[n]?|hai|haan|nahi|karo|kya|do|chahiye|bhej|mat|tha|kaun|batao|hoon)\b"
                )
                else (
                    "en"
                    if has(
                        r"\b(i|the|tomorrow|please|yes|what|you|give|my|want|send)\b"
                    )
                    else c["lang"]
                )
            )
        )
    )
    if lang in c["cfg"]["languages"]:
        c["lang"] = lang

    def say(k):
        return tr(c, k)

    def answer(k, state="Active"):
        c.update(action=k, state=state, pending=None)
        return say(k), None

    def propose(action, **data):
        if action not in c["cfg"]["actions"]:
            return answer("human", "Human")
        p = dict(action=action, **data)
        c.update(pending=p, state="Confirm", action="pending")
        detail = {
            "reattempt": data.get("date", "")
            + " "
            + (say(data["slot"]) if "slot" in data else ""),
            "address_update": ", ".join(data.values()),
        }.get(action, "")
        return f"{say(action)} {detail} — {say('confirm')}?", None

    if c["state"] == "Stopped":
        return "", None
    if has(r"\bstop\b(?! wasting)|unsubscribe|opt.out|message mat|संदेश बंद|நிறுத்து"):
        return say("opt_out"), dict(action="opt_out")
    if c["state"] in ["Closed", "Resolved", "Human", "Review"]:
        return "", None
    if has("idiot|hell|pagal|bekaar|बेकार|பயனற்ற|stupid|fuck|useless|shut up|बेवकूफ"):
        return answer("close_politely", "Closed")
    if has("discount|refund|free delivery|छूट|रिफंड|தள்ளுபடி|पैसे वापस|இலவச"):
        return answer("no_promise")
    if has("human|agent|support|इंसान|உதவி"):
        return answer("human", "Human")
    if c["pending"] and re.fullmatch(
        r"(yes|yep|ok(?:ay)?|confirm(?:ed)?|correct|sure|haan?|han|ji|sahi|हाँ|हां|जी|ஆம்|சரி)([ ,.!।]*(correct|please|confirm|go ahead|sahi hai|ji|सही है|சரி|करें))?[.!। ]*",
        s,
    ):
        p = c["pending"]
        if p["action"] == "reattempt" and dt.date.fromisoformat(p["date"]) < day:
            return answer("slot")
        return say("done") + " " + say(p["action"]), p
    if c["pending"] and s in ["no", "nahi", "नहीं", "இல்லை", "nope"]:
        c["addr"] = {}
        c.pop("date", None)
        c.pop("slot", None)
        return answer("redirect")
    if has("don't cancel|do not cancel|cancel mat|not tomorrow|कल नहीं|कल मत"):
        return answer("slot")
    if has(
        "cancel|return it|send it back|don't want|do not want|never ordered|not ordered|didn.t order|refuse|wapas|nahi chahiye|नहीं चाहिए|रद्द|वापस|नहीं किया|வேண்டாம்|ரத்து|செய்யவில்லை|திருப்பி"
    ) or (
        s in ["no", "nahi", "नहीं", "இல்லை"]
        and c["reason"] == "CUSTOMER_REFUSED"
        and not c["pending"]
    ):
        return propose("rto", reason="Customer confirmed return")
    if has("already paid|no online|don.t pay|payment failed"):
        return answer("human", "Human")
    if has("online|upi|prepaid|payment link|ऑनलाइन|ஆன்லை") and not has(
        "no online|don't want to pay|already paid"
    ):
        return propose("prepaid", mode="prepaid")
    if has("cricket|match|मैच|மேட்ச்|recommend|phone batao|weather|joke"):
        return answer("redirect")
    slot = next(
        (
            a
            for a, b in [
                ("morning", "morning|subah|सुबह|காலை"),
                ("afternoon", "afternoon|dopahar|dopehar|दोपहर|மதியம்"),
                ("evening", "evening|shaam|sham|शाम|மாலை"),
            ]
            if has(b)
        ),
        None,
    )
    offset = next(
        (
            n
            for n, r in [
                (2, "day after tomorrow|parso|परस|நாளை மறுநாள்"),
                (1, r"tomorrow|\bkal\b|कल|நாளை"),
                (0, r"today|aaj|आज|இன்று"),
                (3, "in 3 days|तीन दिन"),
            ]
            if has(r)
        ),
        None,
    )
    iso = has(r"\b\d{4}-\d\d-\d\d\b")
    for i in range(7):
        if has((day + dt.timedelta(i)).strftime("%A").lower()):
            offset = i
    if iso or slot or offset != None:
        try:
            d = (
                dt.date.fromisoformat(iso[0])
                if iso
                else (
                    day + dt.timedelta(offset)
                    if offset != None
                    else dt.date.fromisoformat(c["date"]) if c.get("date") else None
                )
            )
        except ValueError:
            d = None
        if d and (d.weekday() == 6 or not 0 <= (d - day).days <= 3):
            c.pop("date", None)
            return answer("slot")
        if d:
            c["date"] = str(d)
        if slot:
            c["slot"] = slot
        if d and c.get("slot"):
            return propose(
                "reattempt",
                date=str(d),
                slot=c["slot"],
                note="Customer confirmed via chat",
            )
        return answer("slot")
    if (
        has(r"\b\d{5,7}\b|address|landmark|flat |near |पता|முகவரி|ke paas")
        or c["addr"]
        or c["reason"] == "ADDRESS_ISSUE"
    ):
        a = c["addr"]
        pin = has(r"\b\d{5,7}\b")
        raw = text[: pin.start()] if pin else text
        raw = re.sub(
            r"(?i)[,\s]*(?:pin(?:\s*code)?|पिनकोड|பின்கோடு)?[ :,-]*$", "", raw
        ).strip()
        raw = re.sub(
            r"(?i)^.*?(?:wrong\. it is |number missing tha\. |galat hai\. |गलत है। |தவறு\. |my address is |address: *)",
            "",
            raw,
        )
        m = re.match(
            r"(?i)(.*?)(?:,\s*|\s+|^)(?:near |landmark[: ]+|पास में )(.+)", raw
        ) or re.match(r"(?i)(.*)(?:,\s*)(.+?) (?:ke paas|के पास|அருகில்)", raw)
        if not m and raw.lower().startswith(("near ", "landmark ")):
            a["landmark"] = raw.split(" ", 1)[1]
            raw = ""
        if m:
            a["landmark"] = m[2].strip(" ,")
            raw = m[1]
        if re.search(r"\d", raw):
            a["line1"] = raw.strip(" ,")
        if pin:
            a.pop("pincode", None)
            if not re.fullmatch("[1-9][0-9]{5}", pin[0]) or not serve(pin[0]):
                return answer("pin")
            a["pincode"] = pin[0]
        if all(a.get(k) for k in ["line1", "landmark", "pincode"]) and c["city"]:
            return propose(
                "address_update",
                line1=a["line1"],
                landmark=a["landmark"],
                city=c["city"],
                pincode=a["pincode"],
            )
        return answer("ADDRESS_ISSUE")
    if has("yes|haan|हाँ|ஆம்|reschedule|deliver|slot"):
        return answer("slot")
    from intents import predict

    intent = predict(text)
    return answer(intent, "Human" if intent == "human" else "Active")
