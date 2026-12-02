"""Read-only mapping diagnostic with full source frames and candidate labels."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

import cv2
import numpy as np

from face_gap_replay import read, replay
from local_face_reconnect import unique_links


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("models", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    actual = read(args.bundle / "actual-mappings.json")
    _, experiment, source, _ = map(Path, actual["argv"])
    rows = []
    visited = set()
    previous = []
    previous_labels = {}
    chains = defaultdict(list)
    next_label = 0

    def observe(i, row, mapping, anchors, tracks, owners, face_audit, usable, predictions):
        nonlocal previous, previous_labels, next_label
        if not 53 <= row["time"] < 55.1:
            return
        bodies = row["candidates"]
        links = unique_links(previous, bodies)
        labels = {}
        frozen = {c: k for k, c in mapping.items()}
        evidence = []
        for c, body in enumerate(bodies):
            if c in links:
                labels[c] = previous_labels[links[c]]
            else:
                next_label += 1
                labels[c] = next_label
            t = tracks.get(c, -1)
            if t >= 0:
                visited.add(t)
            item = {"sample": i, "candidate": c, "box": body["box"], "shortTrack": labels[c],
                    "anonymousTrack": t, "actualOwners": sorted(owners.get(t, ())),
                    "actualOwnerHere": frozen.get(c), "anchorHere": c in anchors.values(),
                    "faceStatus": [status for status, matches in face_audit if c in matches],
                    "faceUsable": c in usable, "faceVote": predictions.get(c)}
            chains[labels[c]].append(item)
            evidence.append(item)
        rows.append({"sample": i, "time": row["time"], "faceDetections": face_audit, "candidates": evidence})
        previous, previous_labels = bodies, labels

    verdict = replay(args.bundle, args.models, 44, 56, enabled=True, observe=observe)
    conflicts = read(Path(__file__).with_name("full-identity-audit.json"))["conflicts"]
    replay_tracks = read(experiment / "cbiou-replay-full.json")["rows"]
    track_source = defaultdict(lambda: defaultdict(lambda: {"anchors": 0, "nonAnchors": 0, "firstSample": None}))
    for i, row in enumerate(replay_tracks):
        ids = dict(zip(row["candidate"], row["track_id"]))
        for member, candidate in actual["maps"][i].items():
            track = ids.get(candidate, -1)
            if track not in visited:
                continue
            entry = track_source[track][member]
            entry["anchors" if actual["anchors"][i].get(member) == candidate else "nonAnchors"] += 1
            if entry["firstSample"] is None:
                entry["firstSample"] = i

    args.output.mkdir(parents=True, exist_ok=True)
    capture = cv2.VideoCapture(str(source))
    fps = capture.get(cv2.CAP_PROP_FPS)
    for offset in range(0, len(rows), 4):
        tiles = []
        for row in rows[offset:offset + 4]:
            assert capture.set(cv2.CAP_PROP_POS_FRAMES, round(row["time"] * fps))
            ok, frame = capture.read()
            if not ok:
                raise ValueError(f"source decode failed at {row['sample']}")
            tile = cv2.resize(frame, (960, 540))
            for item in row["candidates"]:
                x, y, w, h = (round(v * scale) for v, scale in zip(item["box"], (960, 540, 960, 540)))
                label = f"C{item['candidate']}/S{item['shortTrack']}"
                cv2.rectangle(tile, (x, y), (x + w, y + h), (15, 235, 250), 1)
                pos = (x, min(532, y + 14))
                cv2.putText(tile, label, pos, 0, .40, (0, 0, 0), 3, cv2.LINE_AA)
                cv2.putText(tile, label, pos, 0, .40, (15, 235, 250), 1, cv2.LINE_AA)
            cv2.putText(tile, f"{row['sample']}  {row['time']:.3f}s", (16, 28), 0, .65, (15, 235, 250), 2)
            tiles.append(tile)
        while len(tiles) < 4:
            tiles.append(np.zeros_like(tiles[0]))
        assert cv2.imwrite(str(args.output / f"samples-{offset // 4 + 1:02}.jpg"),
                           np.vstack((np.hstack(tiles[:2]), np.hstack(tiles[2:]))))
    capture.release()
    summaries = {}
    for track, items in chains.items():
        owners = Counter(k for item in items if (k := item["actualOwnerHere"]) is not None)
        votes = Counter(k for item in items if (k := item["faceVote"]) is not None)
        summaries[track] = {"length": len(items), "owners": owners, "faceVotes": votes,
                            "usableFaces": sum(item["faceUsable"] for item in items),
                            "start": [items[0]["sample"], items[0]["candidate"]],
                            "end": [items[-1]["sample"], items[-1]["candidate"]]}
    evidence = {"replay": verdict, "rows": rows, "shortTracks": summaries, "trackSources": track_source,
                "anchorConflicts": {t: conflicts[str(t)] for t in sorted(visited) if str(t) in conflicts}}
    (args.output / "decisions.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps({"samples": len(rows), "faceDetections": Counter(status for row in rows
                      for status, _ in row["faceDetections"]), "shortTracks": summaries,
                      "trackSources": track_source}, indent=2))


if __name__ == "__main__":
    main()
