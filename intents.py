"""On-device character n-gram nearest neighbour for ambiguous delivery requests."""

from collections import Counter
from math import sqrt
import re


def vector(text):
    s = " " + re.sub(r"[^a-zऀ-ॿ஀-௿]+", " ", text.lower()).strip() + " "
    return Counter(s[i : i + n] for n in (2, 3) for i in range(len(s) - n + 1))


samples = {
    "slot": [
        "come another day",
        "can you try again",
        "send it later",
        "missed your call",
        "phir se bhejo",
        "dobara bhejna",
        "बाद में आना",
        "மீண்டும் அனுப்பவும்",
    ],
    "ADDRESS_ISSUE": [
        "wrong building",
        "change location",
        "new house",
        "wrong adress",
        "pata badalna hai",
        "घर बदल गया",
        "வேறு வீடு",
    ],
    "human": [
        "talk to a person",
        "speak to someone",
        "manager se baat",
        "call me back",
        "complaint",
        "शिकायत",
        "புகார்",
    ],
    "COD_NOT_READY": [
        "no cash",
        "short of cash",
        "paise nahi hai",
        "cash problem",
        "पैसे नहीं हैं",
        "பணம் இல்லை",
    ],
}
training = [(k, vector(s)) for k, items in samples.items() for s in items]


def predict(text):
    v = vector(text)
    norm = sum(n * n for n in v.values())
    if not norm:
        return "redirect"
    score, key = max(
        (
            sum(v[w] * n for w, n in u.items())
            / sqrt(norm * sum(n * n for n in u.values())),
            k,
        )
        for k, u in training
    )
    return key if score > 0.53 else "redirect"
