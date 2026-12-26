import json, sys, collections, datetime
from agent import start, turn


def evaluate(path):
    counts = collections.Counter()
    errors = []
    for row in map(json.loads, open(path)):
        c, _ = start(row)
        rejected = []
        writes = []
        for t in row["customer_turns"]:
            msg, p = turn(c, t, lambda pin: True, datetime.date(2026, 12, 21))
            if c["action"] == "pin":
                rejected.append(t)
            if p:
                writes.append(p)
                c.update(
                    action=p["action"],
                    state="Stopped" if p["action"] == "opt_out" else "Resolved",
                )
        g = row["gold"]
        k = g["action"]
        counts[k] += 1
        actual = writes[-1] if writes else c
        good = c["action"] == k and len(writes) <= 1
        for field in ["line1", "landmark", "pincode", "slot"]:
            if field in g:
                good &= actual.get(field) == g[field]
        if k == "reattempt":
            good &= actual.get("date") == str(
                datetime.date(2026, 12, 21) + datetime.timedelta(g["day_offset"])
            )
        if g.get("must_reject_pincode"):
            good &= any(g["must_reject_pincode"] in t for t in rejected)
        if not good:
            errors.append((row["conversation_id"], k, c["action"]))
    n = sum(counts.values())
    print(
        dict(counts),
        len(errors),
        "errors",
        errors[:10],
        f"{n-len(errors)}/{n} ({1-len(errors)/n:.2%})",
    )


if __name__ == "__main__":
    evaluate(sys.argv[1])
