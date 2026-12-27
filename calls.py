"""Short, turn-based outbound conversations. No recordings or raw form logging."""

import datetime as dt
import re
import xml.etree.ElementTree as ET
import agent


def speak(text, action=None, screening=False):
    root = ET.Element("Response")
    if screening:
        ET.SubElement(root, "Say").text = "Relay calling about a delivery."
        ET.SubElement(root, "Pause", length="6")
    if action:
        gather = ET.SubElement(
            root,
            "Gather",
            input="speech dtmf",
            language="en-IN",
            numDigits="1",
            timeout="12" if screening else "6",
            speechTimeout="2",
            action=action,
            method="POST",
            actionOnEmptyResult="true",
        )
        ET.SubElement(gather, "Say").text = text
    else:
        if text:
            ET.SubElement(root, "Say").text = text
        ET.SubElement(root, "Hangup")
    return ET.tostring(root, encoding="utf-8")


def opening(c):
    demo = " This is a test call." if c.get("demo") else ""
    prompt = {
        "COD_NOT_READY": "Would you prefer to pay online or pick a new delivery time?",
        "ADDRESS_ISSUE": "We had trouble finding your address. Say address help or ask for an agent.",
        "CUSTOMER_REFUSED": "Do you still want your parcel? Say a delivery time or say return it.",
    }.get(
        c["reason"],
        "We missed you. When should we try again? For example, say tomorrow evening.",
    )
    return (
        "Hi, this is Relay calling for Dellivery."
        + demo
        + " Your answers are transcribed. "
        + prompt
        + " Press 1 for available slots, 0 for support, or say stop to opt out."
    )


def menu(c):
    day = agent.today() + dt.timedelta(days=1)
    if day.weekday() == 6:
        day += dt.timedelta(days=1)
    c["menu_date"] = day.isoformat()
    return (
        day.strftime("For %A, %d %B, ")
        + "press 1 for morning, 2 for afternoon or 3 for evening. Or say a different day and time."
    )


def handle(c, text, confidence=1):
    """Return a spoken response and optional confirmed command."""
    s = re.sub(r"[.,!?।]+$", "", text.strip().lower()).strip()

    def end(reply, state="Human"):
        c.update(state=state, pending=None, voice_done=True)
        return reply, None

    if re.search(r"\bstop\b|unsubscribe|opt out|बंद करो|நிறுத்து", s):
        c.update(voice_done=True, pending=None)
        return "We will stop contacting you.", {"action": "opt_out"}
    if re.search(
        r"person.{0,18}available|name and (?:your )?reason|screening|state your name|record your name|who.s calling|hold (?:on|while)|check if .*available",
        s,
    ):
        c.update(screening=True, pending=None, state="Active")
        return (
            "Hello. If you are ready to discuss your delivery, say hello or press one.",
            None,
        )
    if re.search(
        r"leave (?:a |your )?message|after the (?:beep|tone)|voice ?mail|mailbox", s
    ):
        return end("Please check your delivery chat. Thank you.")
    if c.get("screening"):
        if s in ("hello", "hi", "yes", "1", "ready", "hello yes", "i'm ready"):
            c["screening"] = False
            return opening(c), None
        if not s:
            return end("Thank you. You can continue in your delivery chat.")
        c["screening"] = False
    if s in ("hello", "hi", "hey", "hello hello", "who is this", "who are you"):
        return opening(c), None
    if s == "0" or (
        confidence >= 0.55
        and re.search(
            r"\b(agent|human|support|representative|operator)\b|(?:talk|speak) to (?:a |an |some )?person",
            s,
        )
    ):
        return end(
            "I’ll flag this for our delivery team. You can continue in your chat. Goodbye."
        )
    if not s:
        c["silences"] = c.get("silences", 0) + 1
        if c["silences"] >= 2:
            return end("I’ll leave this with our delivery team. Goodbye.")
        return (
            "Are you there? "
            + (c.get("voice_prompt", "") if c.get("pending") else menu(c))
        ), None
    if confidence < 0.55:
        return "I didn't hear that clearly. Please repeat or press zero for help.", None
    if c.get("pending"):
        if s in (
            "1",
            "yes",
            "yes please",
            "yes confirm",
            "confirm",
            "that's correct",
            "that works",
            "correct",
            "haan",
            "हाँ",
            "ஆம்",
        ):
            p = c["pending"]
            if (
                p["action"] == "reattempt"
                and dt.date.fromisoformat(p["date"]) < agent.today()
            ):
                c.update(pending=None, state="Active")
                return menu(c), None
            c["voice_done"] = True
            return {
                "reattempt": "Your new delivery slot is confirmed. Thank you.",
                "prepaid": "Your request for online payment is confirmed. Please use the official payment link.",
                "rto": "The return is confirmed. Thank you.",
            }[p["action"]], p
        if s in (
            "2",
            "no",
            "no thanks",
            "change it",
            "not correct",
            "nahi",
            "नहीं",
            "இல்லை",
        ):
            c.update(pending=None, state="Active")
            c.pop("date", None)
            c.pop("slot", None)
            return "I haven't changed your order. " + menu(c), None
        if re.search("what|when|repeat|which", s):
            return c["voice_prompt"], None
    if s in ("1", "2", "3") and c.get("menu_date"):
        s = c["menu_date"] + " " + {"1": "morning", "2": "afternoon", "3": "evening"}[s]
    elif s == "1" or s in (
        "yes",
        "when",
        "what are my options",
        "reschedule",
        "delivery",
        "yes please",
    ):
        return menu(c), None
    if re.search("address|landmark|pincode|pin code|flat number|पता|முகவரி", s):
        return end(
            "For privacy, please send the corrected address and landmark in your delivery chat. Our team will review it."
        )
    if re.search("refund|discount|free delivery", s):
        return (
            "I can't promise that. I can help change the time or arrange a return. What would you prefer?",
            None,
        )
    if re.search(
        "not (in the )?(morning|afternoon|evening)|don't want to pay|not prepaid|don't return|do not return|don't cancel|do not cancel|not tomorrow|can't|cannot",
        s,
    ):
        c.update(pending=None, state="Active")
        c.pop("slot", None)
        c.pop("date", None)
        return "No changes made. Which day and time would work better?", None
    if " or " in s or s.endswith(" instead of") or "instead of " in s:
        return "Please say just one preferred option, such as tomorrow morning.", None
    if re.search(r"\b(what|how|which|when|available|options)\b", s):
        return menu(c), None
    if s in ("return", "send back", "cancel my order", "i did not order this"):
        s = "return it"
    if s in ("pay now", "pay by link", "pay digitally"):
        s = "prepaid"
    if re.search(r"\b\d{5,}\b", s):
        return end("Please use chat for private details. Our team will assist.")
    s = s.replace("tomorrow's", "tomorrow").replace("tonight", "today evening")
    if c.get("pending"):
        c.update(pending=None, state="Active")
    c.pop("menu_date", None)
    _, _ = agent.turn(c, s, lambda pin: False)
    p = c.get("pending")
    if p:
        if p["action"] == "reattempt":
            date = dt.date.fromisoformat(p["date"])
            action = (
                "try delivery on " + date.strftime("%A, %d %B") + " in the " + p["slot"]
            )
        elif p["action"] == "prepaid":
            action = "switch this order to online payment"
        elif p["action"] == "rto":
            action = "return this parcel to the sender"
        else:
            return end("Please continue in your delivery chat.")
        c["voice_prompt"] = (
            "Should I "
            + action
            + "? Say yes or press 1 to confirm. Say no or press 2 to change it."
        )
        return c["voice_prompt"], None
    if c["state"] == "Closed":
        return end("Sorry for the trouble. Goodbye.", "Closed")
    if c["state"] == "Human":
        return end("Our delivery team will review this in chat. Thank you.")
    if c["action"] == "slot":
        if c.get("date"):
            return "Which slot works for you? Morning, afternoon or evening?", None
        if c.get("slot"):
            return (
                "Which day would you like? Choose today or the next three days, except Sunday.",
                None,
            )
        return (
            "We deliver today through the next three days, except Sunday. " + menu(c),
            None,
        )
    return (
        "I can help with a new slot, online payment, or a return. What would you like?",
        None,
    )
