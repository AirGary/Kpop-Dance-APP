"""Opt-in CPU experiment. Export mapping decisions only, never descriptors."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import runpy


MODELS = {
    "yunet.onnx": "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    "sface.onnx": "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
}
MEMBERS = tuple(map(str, range(5)))
FIRST_LOCAL_TRIAL = ("1", 530, 533)


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def replay(bundle, models, start, end, enabled=False, observe=None, local_scope=None):
    # Same sparse-patch interface in both modes. Disabled does no I/O.
    if not enabled:
        return {"enabled": False, "additions": []}
    if local_scope is not None and local_scope != FIRST_LOCAL_TRIAL:
        raise ValueError("only B samples 530–533 are authorized for this trial")
    import cv2
    import numpy as np

    if not 0 <= start < end:
        raise ValueError("expected a positive time window")
    for name, sha in MODELS.items():
        if digest(models / name) != sha:
            raise ValueError(f"model SHA-256 mismatch: {name}")
    cv2.setNumThreads(2)
    detector = cv2.FaceDetectorYN.create(str(models / "yunet.onnx"), "", (1600, 900), 0.90)
    recognizer = cv2.FaceRecognizerSF.create(str(models / "sface.onnx"), "")
    actual_path = bundle / "actual-mappings.json"
    validation = read(bundle / "validation.json")
    actual_sha = digest(actual_path)
    if validation["artifactHashes"][actual_path.name] != actual_sha:
        raise ValueError("actual mappings SHA-256 mismatch")
    actual = read(actual_path)
    _, experiment, source, _ = map(Path, actual["argv"])
    receipt = read(bundle / "B-fixed-gap-r16.json")
    if not digest(source) == actual["sourceSha256"] == receipt["files"][str(source)]:
        raise ValueError("source SHA-256 mismatch")
    run = experiment / "new-baseline-20261104-run1"
    obs_path = run / "observations.json"
    tracks_path = experiment / "cbiou-replay-full.json"
    for path in (obs_path, tracks_path):
        if digest(path) != receipt["files"][str(path)]:
            raise ValueError(f"input SHA-256 mismatch: {path}")
    rows = read(obs_path)
    tracks = read(tracks_path)["rows"]
    anchors, baseline = actual["anchors"], actual["maps"]
    if not len(rows) == len(tracks) == len(anchors) == len(baseline):
        raise ValueError("unaligned mapping inputs")
    audit = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/audit-track-identities.py"))
    if anchors != audit["load_frozen_anchors"](run):
        raise ValueError("frozen anchors differ from actual anchors")
    track_maps = [dict(zip(row["candidate"], row["track_id"])) for row in tracks]
    track_owners, sightings = defaultdict(set), defaultdict(list)
    for i, (row, mapping, anchor, track_row, by_candidate) in enumerate(
        zip(rows, baseline, anchors, tracks, track_maps)
    ):
        if (track_row["frame"] != i or abs(track_row["time"] - row["time"]) > 1e-6
                or len(track_row["candidate"]) != len(track_row["track_id"])
                or len(by_candidate) != len(track_row["candidate"])
                or len(set(t for t in by_candidate.values() if t >= 0))
                != sum(t >= 0 for t in by_candidate.values())
                or any(not 0 <= c < len(row["candidates"]) for c in by_candidate)
                or len(set(mapping.values())) != len(mapping)
                or any(mapping.get(k) != c for k, c in anchor.items())):
            raise ValueError(f"misaligned or conflicting frozen sample: {i}")
        for k, c in mapping.items():
            if k not in MEMBERS or not 0 <= c < len(row["candidates"]):
                raise ValueError(f"invalid frozen assignment: {i}")
            track = by_candidate.get(c, -1)
            if track >= 0:
                track_owners[track].add(k)
                sightings[track, k].append((row["time"], i, c))

    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise ValueError("cannot decode frozen source")
    fps = capture.get(cv2.CAP_PROP_FPS)
    decisions = []
    wrong = []
    state = {k: Counter() for k in MEMBERS}
    gallery = defaultdict(list)
    local_frames = []

    @lru_cache(maxsize=600)
    def features(i):
        frame_index = round(rows[i]["time"] * fps)
        if round(capture.get(cv2.CAP_PROP_POS_FRAMES)) != frame_index:
            if not capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index):
                raise ValueError(f"cannot seek source frame {frame_index}")
        ok, image = capture.read()
        if not ok or round(capture.get(cv2.CAP_PROP_POS_FRAMES)) != frame_index + 1:
            raise ValueError(f"cannot read source frame {frame_index}")
        height, width = image.shape[:2]
        scaled = cv2.resize(image, (1600, round(height * 1600 / width)))
        h, w = scaled.shape[:2]
        detector.setInputSize((w, h))
        _, found = detector.detect(scaled)
        bodies = rows[i]["candidates"]
        attached = defaultdict(list)
        hsv = cv2.cvtColor(scaled, cv2.COLOR_BGR2HSV)
        body_features = {}
        for c, obj in enumerate(bodies):
            x, y, bw, bh = obj["box"]
            left, right = max(0, round((x + .15 * bw) * w)), min(w, round((x + .85 * bw) * w))
            top, bottom = max(0, round((y + .22 * bh) * h)), min(h, round((y + .92 * bh) * h))
            crop = hsv[top:bottom, left:right]
            if crop.size:
                hist = cv2.calcHist([crop], [0, 1, 2], None, [12, 4, 4], [0, 180, 0, 256, 0, 256])
                body_features[c] = cv2.normalize(hist, None, alpha=1, norm_type=cv2.NORM_L1)
        face_audit = []
        for face in () if found is None else found:
            fx, fy, fw, fh = face[:4]
            cx, cy = (fx + fw / 2) / w, (fy + fh / 2) / h
            matches = [c for c, obj in enumerate(bodies)
                       for x, y, bw, bh in [obj["box"]]
                       if x <= cx <= x + bw and y <= cy <= y + .35 * bh]
            if min(fw, fh) < 22 or fx < 0 or fy < 0 or fx + fw > w or fy + fh > h:
                face_audit.append(("size_or_border", matches))
                continue
            face_audit.append(("unique" if len(matches) == 1 else "ambiguous" if matches else "unattached", matches))
            if len(matches) == 1:
                attached[matches[0]].append(face)
        faces = {}
        for c, picks in attached.items():
            if len(picks) == 1:
                value = recognizer.feature(recognizer.alignCrop(scaled, picks[0])).ravel()
                norm = np.linalg.norm(value)
                if np.isfinite(norm) and norm > 0:
                    faces[c] = value / norm
        return faces, body_features, face_audit

    try:
        # Reference only frozen anchors outside the evaluation window, sampled at 2 Hz.
        for i, row in enumerate(rows):
            t = row["time"]
            if i % 5 or start - 0.5 <= t <= end + 0.5 or abs(t - (start + end) / 2) > 20:
                continue
            if not anchors[i]:
                continue
            faces, _, _ = features(i)
            for k, c in anchors[i].items():
                if c in faces:
                    gallery[k].append((i, faces[c]))

        strong = defaultdict(list)
        indices = [i for i, row in enumerate(rows) if start <= row["time"] <= end]
        for i in indices:
            row, mapping = rows[i], baseline[i]
            missing = [k for k in MEMBERS if k not in mapping]
            for k in MEMBERS:
                state[k]["baselineMissing" if k in missing else "baselineAssigned"] += 1
            faces, bodies, face_audit = features(i) if missing or i % 5 == 0 or observe else ({}, {}, [])
            in_local_scope = local_scope is not None and local_scope[1] <= i <= local_scope[2]
            if observe or in_local_scope:
                predictions = {}
                if all(len(gallery[k]) >= 3 for k in MEMBERS):
                    for c, face in faces.items():
                        votes = {k: sorted((float(face @ v) for _, v in gallery[k]), reverse=True) for k in MEMBERS}
                        k = max(votes, key=lambda member: votes[member][2])
                        own = votes[k][2]
                        rival = max(votes[other][0] for other in MEMBERS if other != k)
                        if own >= .50 and own - rival >= .10:
                            predictions[c] = k
                if observe:
                    observe(i, row, mapping, anchors[i], track_maps[i], track_owners, face_audit, faces.keys(), predictions)
                if in_local_scope:
                    local_frames.append({"sample": i, "time": row["time"], "mapping": mapping,
                                         "anchors": anchors[i], "candidates": row["candidates"],
                                         "faceAudit": face_audit, "votes": predictions})
            if i % 5 == 0 and all(len(gallery[member]) >= 3 for member in MEMBERS):
                for k, c in anchors[i].items():
                    state[k]["holdoutAnchors"] += 1
                    if c not in faces:
                        state[k]["holdoutNoFace"] += 1
                        continue
                    scores = {member: sorted((float(faces[c] @ v) for _, v in gallery[member]), reverse=True)
                              for member in MEMBERS}
                    predicted = max(scores, key=lambda member: scores[member][2])
                    best = scores[predicted][2]
                    rival = max(scores[member][0] for member in MEMBERS if member != predicted)
                    if best < .50 or best - rival < .10:
                        state[k]["holdoutAbstained"] += 1
                    elif predicted == k:
                        state[k]["holdoutCorrect"] += 1
                    else:
                        state[k]["holdoutWrong"] += 1
                        wrong.append({"sample": i, "expected": k, "predicted": predicted})
            for k in missing:
                for c in range(len(row["candidates"])):
                    track = track_maps[i].get(c, -1)
                    reason = None
                    if c in mapping.values():
                        reason = "candidate_already_owned"
                    elif track < 0:
                        reason = "no_track"
                    elif len(track_owners[track]) > 1:
                        reason = "frozen_track_conflict"
                    elif track_owners[track] != {k}:
                        reason = "no_exclusive_frozen_track_support"
                    elif c not in faces:
                        reason = "face_missing_or_ambiguous"
                    elif any(len(gallery[member]) < 3 for member in MEMBERS):
                        reason = "incomplete_anchor_gallery"
                    if reason:
                        state[k][reason] += 1
                        continue
                    votes = sorted(((float(faces[c] @ v), j) for j, v in gallery[k]), reverse=True)
                    rival = max(float(faces[c] @ v) for member in MEMBERS if member != k for _, v in gallery[member])
                    if votes[2][0] < .50 or votes[2][0] - rival < .10:
                        state[k]["face_score_or_margin"] += 1
                        continue
                    neighbors = sorted(sightings[track, k], key=lambda hit: abs(hit[0] - row["time"]))[:3]
                    neighbors = [(j, ref) for t, j, ref in neighbors if abs(t - row["time"]) <= 1.2]
                    distances = []
                    for j, ref in neighbors:
                        hist = features(j)[1].get(ref)
                        if hist is not None and c in bodies:
                            distances.append(cv2.compareHist(hist, bodies[c], cv2.HISTCMP_BHATTACHARYYA))
                    if len(distances) < 2 or sorted(distances)[1] > .42:
                        state[k]["body_or_local_track_support"] += 1
                        continue
                    strong[k, track].append({"sample": i, "time": row["time"], "member": k,
                                             "candidate": c, "track": track,
                                             "anchorSamples": [j for _, j in votes[:3]],
                                             "bodySamples": [j for j, _ in neighbors]})

        proposals = defaultdict(list)
        for (k, _), hits in strong.items():
            for hit in hits:
                near = [other for other in hits if abs(other["time"] - hit["time"]) <= .4]
                if len(near) >= 3:
                    proposals[hit["sample"]].append(hit)
                else:
                    state[k]["insufficient_nearby_face_frames"] += 1
        for i, hits in sorted(proposals.items()):
            count_members = Counter(hit["member"] for hit in hits)
            count_candidates = Counter(hit["candidate"] for hit in hits)
            for hit in hits:
                k, c = hit["member"], hit["candidate"]
                if count_members[k] != 1 or count_candidates[c] != 1:
                    state[k]["proposal_contention"] += 1
                    continue
                if k in baseline[i] or c in baseline[i].values():
                    raise ValueError(f"proposal overwrites frozen mapping: {i}")
                decisions.append(hit)
                state[k]["recovered"] += 1
        if local_scope is not None:
            from local_face_reconnect import propose

            def distance(i, c, j, d):
                left, right = features(i)[1].get(c), features(j)[1].get(d)
                if left is None or right is None:
                    return None
                return cv2.compareHist(left, right, cv2.HISTCMP_BHATTACHARYYA)

            local_result = propose(local_scope, local_frames, distance)
    finally:
        features.cache_clear()
        capture.release()
    result = {"enabled": True, "opencv": cv2.__version__, "modelSha256": MODELS,
            "actualMappingsSha256": actual_sha, "sourceSha256": actual["sourceSha256"],
            "windowSeconds": [start, end], "samples": len(indices),
            "anchorReferenceCounts": {k: len(gallery[k]) for k in MEMBERS},
            "members": state, "holdoutWrong": wrong, "additions": decisions}
    if local_scope is not None:
        result["localScope"] = list(local_scope)
        result["localDecision"] = {k: v for k, v in local_result.items() if k != "additions"}
        result["additions"] = local_result["additions"]
        result["codeSha256"] = {p.name: digest(p) for p in (
            Path(__file__), Path(__file__).with_name("local_face_reconnect.py"))}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("--start", type=float, default=44)
    parser.add_argument("--end", type=float, default=56)
    parser.add_argument("--enable-face-reconnect", action="store_true")
    parser.add_argument("--enable-local-trial", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = replay(args.bundle, args.models, args.start, args.end,
                    enabled=args.enable_face_reconnect or args.enable_local_trial,
                    local_scope=FIRST_LOCAL_TRIAL if args.enable_local_trial else None)
    payload = json.dumps(result, indent=2) + "\n"
    if args.output:
        with args.output.open("x") as file:
            file.write(payload)
    print(payload, end="")


if __name__ == "__main__":
    main()
