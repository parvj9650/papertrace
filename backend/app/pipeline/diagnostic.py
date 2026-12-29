"""Ask: the gap-finder. There is no AI here, only rules you can read and test.

The idea in three lines:
  1. If you pass a concept, you probably know everything it is built on.
  2. If you miss a concept, everything built on top of it is blocked.
  3. So after a miss, walk back through what it needs until you reach the first missing idea.
"""


def comes_before(concepts, cid):
    """Every concept that cid is built on, directly or further back."""
    found, to_visit = set(), list(concepts[cid]["needs"])
    while to_visit:
        c = to_visit.pop()
        if c not in found:
            found.add(c)
            to_visit.extend(concepts[c]["needs"])
    return found


def read_answers(concepts, answers):
    """Turn the list of (concept, correct) answers into passed, missed and retry.

    Only the latest answer for a concept counts. "retry" holds old misses that deserve
    another try, because the student has since learned an idea they were missing.
    """
    latest, ever_missed = {}, set()
    for time, (cid, correct) in enumerate(answers):
        latest[cid] = (time, correct)
        if not correct:
            ever_missed.add(cid)

    passed = {c for c, (_, correct) in latest.items() if correct}
    missed, retry = set(), set()
    for c, (time, correct) in latest.items():
        if correct:
            continue
        learned_since = any(b in passed and b in ever_missed and latest[b][0] > time for b in comes_before(concepts, c))
        (retry if learned_since else missed).add(c)
    return passed, missed, retry


def get_status(concepts, passed, missed):
    """Give every concept one label: passed, missed, blocked, likely or unknown."""
    status = {}
    for c in concepts:
        if c in passed:
            status[c] = "passed"
        elif c in missed:
            status[c] = "missed"
        elif comes_before(concepts, c) & missed:
            status[c] = "blocked"
        elif any(c in comes_before(concepts, p) for p in passed):
            status[c] = "likely"
        else:
            status[c] = "unknown"
    return status


def trace(concepts, answers):
    """Decide what happens next: ask a question, teach a gap, or finish."""
    passed, missed, retry = read_answers(concepts, answers)
    status = get_status(concepts, passed, missed)
    unknown = {c for c in concepts if status[c] == "unknown"}
    result = {"status": status, "gap": None, "ask": None, "because": None, "reason": None}

    def settled_if_passed(c):
        return len(({c} | comes_before(concepts, c)) & unknown)

    def settled_if_missed(c):
        return len({d for d in unknown if d == c or c in comes_before(concepts, d)})

    # After a miss, start from the earliest missed concept and check what it needs.
    if missed:
        earliest = next(c for c in concepts if c in missed and not comes_before(concepts, c) & missed)
        to_check = [n for n in concepts[earliest]["needs"] if n in unknown]
        if to_check:
            result.update(ask=max(to_check, key=settled_if_passed), because=earliest, reason="trace")
        else:
            result["gap"] = earliest  # everything it needs is fine, so this is the gap
        return result

    # A gap was just learned, so go back to the concept that was missed.
    again = [c for c in concepts if c in retry and c in unknown]
    if again:
        first = next(c for c in again if not comes_before(concepts, c) & set(again))
        result.update(ask=first, reason="retry")
        return result

    # Otherwise ask the question that settles the most, whichever way it is answered.
    if unknown:
        best = max((c for c in concepts if c in unknown),
                   key=lambda c: (min(settled_if_passed(c), settled_if_missed(c)), settled_if_passed(c) + settled_if_missed(c)))
        result.update(ask=best, reason="start" if not answers else "next")
    return result
