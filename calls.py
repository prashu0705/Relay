"""Turn-based delivery conversations with a stable recognition language per turn."""

import datetime as dt
import re
import xml.etree.ElementTree as ET
import agent
from voice_words import LOCALES, KEYS, say, language, date_text, confirm


def speak(text, action=None, screening=False, lang="en"):
    root = ET.Element("Response")
    locale = LOCALES[lang]

    def voice(parent, line):
        attrs = (
            {}
            if lang == "en"
            else {
                "voice": (
                    "Google.ta-IN-Standard-C"
                    if lang == "ta"
                    else "Google.hi-IN-Standard-A"
                ),
                "language": locale,
            }
        )
        ET.SubElement(parent, "Say", **attrs).text = line

    if screening:
        voice(root, say({"lang": lang}, "screen"))
        ET.SubElement(root, "Pause", length="6")
    if action:
        gather = ET.SubElement(
            root,
            "Gather",
            input="speech dtmf",
            language=locale,
            numDigits="1",
            timeout="12" if screening else "6",
            speechTimeout="2",
            action=action,
            method="POST",
            actionOnEmptyResult="true",
        )
        if lang != "en":
            gather.set("speechModel", "googlev2_short")
        voice(gather, text)
    else:
        if text:
            voice(root, text)
        ET.SubElement(root, "Hangup")
    return ET.tostring(root, encoding="utf-8")


def opening(c):
    reason = (
        c["reason"]
        if c["reason"] in ("ADDRESS_ISSUE", "COD_NOT_READY", "CUSTOMER_REFUSED")
        else "missed"
    )
    keys = (
        ["intro"]
        + (["demo"] if c.get("demo") else [])
        + ["notice", "keys", reason, "options"]
    )
    return " ".join(say(c, k) for k in keys)


def menu(c):
    day = agent.today() + dt.timedelta(days=1)
    if day.weekday() == 6:
        day += dt.timedelta(days=1)
    c["menu_date"] = day.isoformat()
    return say(c, "menu", date=date_text(c, day))


def handle(c, text, confidence=1):
    s = re.sub(r"[.,!?।]+$", "", text.strip().lower()).strip()

    def reply(key):
        return say(c, key), None

    def end(key, state="Human"):
        c.update(state=state, pending=None, voice_done=True)
        return reply(key)

    def clear():
        c.update(pending=None, state="Active")
        for key in ("slot", "date", "menu_date"):
            c.pop(key, None)

    def repeat():
        if c.get("pending"):
            return confirm(c), None
        if c.get("menu_date"):
            return menu(c), None
        if c.get("date"):
            return reply("time")
        if c.get("slot"):
            return reply("day")
        return opening(c), None

    if re.search(
        r"\bstop\b|unsubscribe|opt out|बंद कर|रोक दो|स्टॉप|நிறுத்து|ஸ்டாப்|அழைக்காதீர்கள்", s
    ):
        c.update(voice_done=True, pending=None)
        return say(c, "stop"), {"action": "opt_out"}
    switch = KEYS.get(s)
    if not switch:
        for lang, pattern in [
            ("hi", r"\bhindi\b|हिंदी|हिन्दी|இந்தி"),
            ("ta", r"\btamil\b|தமிழ்|தமிழில்|தமிழ்ல|तमिल"),
            ("en", r"\benglish\b|अंग्रेज़ी|अंग्रेजी|इंग्लिश|ஆங்கில|இங்கிலீஷ்"),
        ]:
            if re.search(pattern, s):
                switch = lang
                break
    if switch:
        if switch not in c.get("cfg", {}).get("languages", LOCALES):
            return end("human")
        c.update(voice_lang=switch, lang=switch, screening=False)
        return repeat()
    if re.search(
        r"person.{0,18}available|name and (?:your )?reason|screening|state your name|record your name|who.s calling|hold (?:on|while)|check if .*available",
        s,
    ):
        clear()
        c["screening"] = True
        return reply("ready")
    if re.search(
        r"leave (?:a |your )?message|after the (?:beep|tone)|voice ?mail|mailbox", s
    ):
        return end("chat")
    if c.pop("screening", False):
        if not s:
            return end("chat")
        if s in ("yes", "1", "ready", "hello yes", "i'm ready", "हाँ", "ஆம்"):
            return opening(c), None
    if s in (
        "hello",
        "hi",
        "hey",
        "hello hello",
        "who is this",
        "who are you",
        "हेलो",
        "नमस्ते",
        "வணக்கம்",
        "ஹலோ",
    ):
        return repeat()
    if s == "0" or (
        confidence >= 0.55
        and re.search(
            r"\b(agent|human|support|representative|operator)\b|(?:talk|speak) to (?:a |an |some )?person|मदद|सहायता|एजेंट|इंसान|உதவி|முகவர்|ஏஜென்ட்",
            s,
        )
    ):
        return end("human")
    if not s:
        c["silences"] = c.get("silences", 0) + 1
        if c["silences"] >= 2:
            return end("human")
        return (
            say(c, "silence") + " " + (confirm(c) if c.get("pending") else menu(c)),
            None,
        )
    if not 0.55 <= confidence <= 1:
        return reply("unclear")
    c["silences"] = 0
    yes = s in (
        "yes",
        "yes please",
        "yes confirm",
        "that's correct",
        "that works",
        "correct",
        "confirm",
        "haan",
        "हाँ",
        "हां",
        "जी",
        "जी हाँ",
        "जी हां",
        "हाँ ठीक है",
        "ठीक है",
        "सही है",
        "पक्का",
        "कन्फर्म",
        "ஆம்",
        "ஆமாம்",
        "சரி",
        "ஆம் சரி",
        "சரி தான்",
        "உறுதி செய்",
        "ஓகே",
        "aama",
        "seri",
    )
    no = s in (
        "no",
        "no thanks",
        "change it",
        "not correct",
        "nahi",
        "नहीं",
        "नही",
        "बदल दो",
        "இல்லை",
        "வேண்டாம்",
        "மாற்றவும்",
        "illa",
    )
    if c.get("pending"):
        p = c["pending"]
        if yes or s == "1":
            if (
                p["action"] == "reattempt"
                and dt.date.fromisoformat(p["date"]) < agent.today()
            ):
                clear()
                return menu(c), None
            c["voice_done"] = True
            return say(c, "done_" + p["action"]), p
        if no or s == "2":
            clear()
            return say(c, "unchanged") + " " + menu(c), None
        if re.search("what|when|repeat|which|दोहर|फिर से बोल|மீண்டும் சொல்", s):
            return repeat()
    if s in ("1", "2", "3") and c.get("menu_date"):
        s = c["menu_date"] + " " + {"1": "morning", "2": "afternoon", "3": "evening"}[s]
    elif yes or s in (
        "1",
        "when",
        "what are my options",
        "reschedule",
        "delivery",
        "yes please",
        "समय",
        "कब",
        "நேரம்",
        "எப்போது",
    ):
        return menu(c), None
    if re.search(
        r"address|landmark|pincode|pin code|flat number|पता|एड्रेस|पिन कोड|முகவரி|பின்கோடு|\b\d{5,}\b",
        s,
    ):
        return end("address")
    if re.search(
        "refund|discount|free delivery|रिफंड|छूट|मुफ्त|தள்ளுபடி|இலவச|பணத்தைத் திரும்ப", s
    ):
        clear()
        return reply("promise")
    if re.search(
        "not (in the )?(morning|afternoon|evening)|don't want to pay|not prepaid|don't return|do not return|don't cancel|do not cancel|not tomorrow|can't|cannot|मत करो|मत भेज|नहीं कर|नहीं लेना|नहीं आ|नहीं चाहिए.*ऑनलाइन|करना नहीं|செய்யாத|அனுப்பாத|வராத|முடியாது|ஆன்லைன்.*வேண்டாம்",
        s,
    ) or (
        re.search("कल|सुबह|शाम|दोपहर|நாளை|காலை|மாலை|மதியம்", s)
        and re.search("नहीं|मत|வேண்டாம்|இல்லை", s)
    ):
        clear()
        return say(c, "unchanged") + " " + say(c, "one"), None
    if re.search(" or |instead of| या |அல்லது", s):
        clear()
        return reply("one")
    if re.search(
        r"\b(what|how|which|when|available|options)\b|कौन सा समय|कब आए|என்ன நேரம்", s
    ):
        return menu(c), None
    if s in (
        "return",
        "send back",
        "cancel my order",
        "i did not order this",
    ) or re.search("कैंसिल|रिटर्न|கேன்சல்|ரிட்டர்ன்", s):
        s = "return it"
    if s in ("pay now", "pay by link", "pay digitally") or re.search(
        "यूपीआई|प्रीपेड|யூபிஐ|ப்ரீபெய்ட்", s
    ):
        s = "prepaid"
    s = s.replace("tomorrow's", "tomorrow").replace("tonight", "today evening")
    for token, value in [
        (
            "நாளை மறுநாள்|நாளை மறுநாளில்|நாளைக்கு மறுநாள்|நாளைமறுநாள்|naalai marunaal",
            "day after tomorrow",
        ),
        ("நாளைக்கு|நாளை|naalai|naalaikku", "tomorrow"),
        ("காலையில|காலை|kaalai", "morning"),
        ("மதியம்|மதிய|mathiyam", "afternoon"),
        ("மாலை|சாயங்காலம்|maalai", "evening"),
        ("मॉर्निंग", "morning"),
        ("इवनिंग", "evening"),
        ("आफ्टरनून", "afternoon"),
    ]:
        s = re.sub(token, value, s)
    for locale in ("hi", "ta"):
        for i, word in enumerate(say({"lang": locale}, "days").split()):
            s = s.replace(
                word,
                (
                    "monday",
                    "tuesday",
                    "wednesday",
                    "thursday",
                    "friday",
                    "saturday",
                    "sunday",
                )[i],
            )
    if c.get("pending"):
        c.update(pending=None, state="Active")
    c.pop("menu_date", None)
    original = language(c)
    agent.turn(c, s, lambda pin: False)
    c["lang"] = original
    if c.get("pending"):
        if c["pending"]["action"] == "address_update":
            return end("address")
        return confirm(c), None
    if c["state"] == "Closed":
        return end("close", "Closed")
    if c["state"] == "Human":
        return end("human")
    if c["action"] == "slot":
        if c.get("date"):
            return reply("time")
        if c.get("slot"):
            return reply("day")
        return say(c, "day") + " " + menu(c), None
    return reply("help")
