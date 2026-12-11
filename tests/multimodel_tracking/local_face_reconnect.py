"""Pure gates for a bounded, face-supported local body track."""
from math import isfinite


def iou(a, b):
    x, y, w, h = a
    xx, yy, ww, hh = b
    intersection = max(0, min(x + w, xx + ww) - max(x, xx)) * max(0, min(y + h, yy + hh) - max(y, yy))
    return intersection / (w * h + ww * hh - intersection)


def unique_links(previous, current):
    scores = [[iou(a["box"], b["box"]) for b in current] for a in previous]

    def best(values):
        ranked = sorted(enumerate(values), key=lambda pair: pair[1], reverse=True)
        if ranked and ranked[0][1] >= .40 and (len(ranked) == 1 or ranked[0][1] - ranked[1][1] >= .12):
            return ranked[0][0]
        return None

    links = {}
    for c, values in enumerate(scores):
        d = best(values)
        if d is not None and best([values[d] for values in scores]) == c:
            links[d] = c
    return links


def propose(scope, frames, distance):
    member, first, last = scope

    def reject(reason, sample=None):
        return {"decision": "reject", "reason": reason, "sample": sample, "additions": []}

    if first < 0 or last - first < 3 or [f["sample"] for f in frames] != list(range(first, last + 1)):
        return reject("out_of_scope_or_nonconsecutive")

    points = []
    for frame in frames:
        i = frame["sample"]
        matches = [c for c, owner in frame["votes"].items() if owner == member]
        if len(matches) != 1:
            return reject("missing_face_vote" if not matches else "parallel_identity_competition", i)
        c = matches[0]
        if [status for status, boxes in frame["faceAudit"] if c in boxes] != ["unique"]:
            return reject("face_body_ambiguity", i)
        if any(member in frozen or c in frozen.values() for frozen in (frame["mapping"], frame["anchors"])):
            return reject("frozen_occupancy", i)
        if points and unique_links(frames[len(points) - 1]["candidates"], frame["candidates"]).get(c) != points[-1]["candidate"]:
            return reject("body_track_ambiguity", i)
        points.append({"sample": i, "time": frame["time"], "member": member, "candidate": c})

    # Each point must match at least two other directly evidenced, nearby body observations.
    for point in points:
        support = 0
        for other in points:
            if point is other or abs(point["time"] - other["time"]) > 1.2:
                continue
            value = distance(point["sample"], point["candidate"], other["sample"], other["candidate"])
            if value is not None and isfinite(value) and value <= .42:
                support += 1
        if support < 2:
            return reject("insufficient_local_body_support", point["sample"])
    return {"decision": "candidate", "method": "local_face_reconnect_v1", "additions": points}
