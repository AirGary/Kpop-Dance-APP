"""Cross-member exclusivity audit for render_v3 fancam framing (read-only; never renders).

render_v3.py decides each member's framing box independently. The blueprint requires
exclusive assignment: at one sampled frame a detected person may frame at most one
member. This script replays render_v3's per-sample box decision for every member and
reports

  * conflicts: two members framed on the same detection (or on boxes with IoU >=
    --overlap-iou, i.e. the same person detected twice) at the same sample;
  * repicks: samples where the size/position check replaced the chosen box, with the
    source of the original box (tracker, bridged, reacquired);
  * reacquired runs: contiguous re-identified stretches, for human review.

Modes
  tracker  -- no video needed: only the r16 tracker's own picks (ax present).
  full     -- render_v3 v3.5 behaviour (appearance + bridge + ReID reacquire); needs
              the source video. Features are shared by all members (identical box
              lists are asserted) and cached in --cache-dir.

The replayed selection is cross-checked against each member's render report
(--report) so it cannot silently drift from render_v3.track(). Exit code 0 = no
conflict and replay consistent, 1 = conflicts found, 2 = replay inconsistent/input error.

Usage
  python tests/multimodel_acceptance/check_fancam_exclusivity.py --mode full \
      --source videoplayback.mp4 --member A=fancam-tests/member1-A-pose.json \
      --report A=fancam-tests/member-A-v3.5-report.json ... --output out.json
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import pickle
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
RENDER_V3 = ROOT / "scripts/trophy/render_v3.py"


def load_render_v3():
    spec = importlib.util.spec_from_file_location("render_v3_audited", RENDER_V3)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def select(rv, frames, features, reid, claimed=None):
    """Replay render_v3.track()'s per-sample decision. Returns (decisions, stats).

    decisions[i] = None (lost / occluded) or {"box", "source", "repicked", "original"}.
    Mirrors track() line for line; any change there must be mirrored here, which the
    report cross-check enforces.
    """
    n = len(frames)
    t = np.array([f["t"] for f in frames])
    box_h = np.full(n, np.nan)
    for i, f in enumerate(frames):
        if f["pick"] is not None:
            b = f["boxes"][f["pick"]]
            box_h[i] = b[3] - b[1]
    sample_rate = 1 / np.median(np.diff(t))
    local = rv._rolling(box_h, int(sample_rate * 1.5), np.median)
    model = rv.target_model(frames, features) if features is not None else None
    bridged = rv.bridge_gaps(frames, features, model) if rv.BRIDGE else {}
    reacquire = rv.reacquire_gaps
    if claimed is not None:  # renderer with cross-member exclusion (v3.6+)
        reacquired = (reacquire(frames, features, model, reid, bridged, claimed)
                      if rv.REACQUIRE and reid is not None else {})
    else:
        reacquired = (reacquire(frames, features, model, reid, bridged)
                      if rv.REACQUIRE and reid is not None else {})
    bridged = {**bridged, **reacquired}

    decisions = [None] * n
    stats = {"samples": n, "repicked": 0, "occluded": 0, "lost": 0,
             "bridged": len(bridged) - len(reacquired), "reacquired": len(reacquired), "gapRejected": 0}
    gap_guard = hasattr(rv, "claimed_boxes")  # v3.6+: a gap fill is never swapped for a neighbour
    for i, f in enumerate(frames):
        boxes = [b[:4] for b in f["boxes"]]
        ref = local[i]
        source = "tracker"
        if f["ax"] is None and i in bridged:
            b = boxes[bridged[i]]
            f = dict(f, ax=(b[0] + b[2]) / 2, pick=bridged[i], pose=None)
            source = "reacquired" if i in reacquired else "bridged"
        elif f["ax"] is None:
            stats["lost"] += 1
            continue

        def bad(k):
            b = boxes[k]
            h = b[3] - b[1]
            far = abs((b[0] + b[2]) / 2 - f["ax"]) > max(rv.CORRIDOR * (b[2] - b[0]), 60)
            return far or (np.isfinite(ref) and max(h / ref, ref / h) > rv.SIZE_JUMP)

        def hidden(k):
            return model is not None and rv._bhattacharyya(features[f["i"]][k], model) > rv.OCCLUDED_DIST

        chosen = f["pick"]
        if gap_guard and source != "tracker" and bad(chosen):
            stats["lost"] += 1
            stats["gapRejected"] += 1
            continue
        if chosen is not None and bad(chosen):
            alternatives = [k for k in range(len(boxes)) if k != chosen and not bad(k) and not hidden(k)]
            chosen = min(alternatives, key=lambda k: abs((boxes[k][0] + boxes[k][2]) / 2 - f["ax"])) if alternatives else None
        if chosen is None or hidden(chosen):
            stats["occluded"] += 1
            continue
        repicked = chosen != f["pick"]
        stats["repicked"] += int(repicked)
        decisions[i] = {"box": chosen, "source": source, "repicked": bool(repicked), "original": f["pick"]}
    return decisions, stats


def find_conflicts(rv, frames, decisions_by_member: dict, overlap_iou: float) -> list[dict]:
    """Samples where two members are framed on the same detection or overlapping duplicates."""
    conflicts = []
    names = sorted(decisions_by_member)
    for i, f in enumerate(frames):
        for a_pos, a in enumerate(names):
            da = decisions_by_member[a][i]
            if da is None:
                continue
            for b in names[a_pos + 1:]:
                db = decisions_by_member[b][i]
                if db is None:
                    continue
                if da["box"] == db["box"]:
                    kind, iou = "same-box", 1.0
                else:
                    iou = rv._iou(f["boxes"][da["box"]][:4], f["boxes"][db["box"]][:4])
                    if iou < overlap_iou:
                        continue
                    kind = "overlapping-boxes"
                conflicts.append({"sample": i, "frame": f["i"], "t": f["t"], "kind": kind, "iou": round(iou, 3),
                                  "members": {a: {"box": da["box"], "source": da["source"]},
                                              b: {"box": db["box"], "source": db["source"]}}})
    return conflicts


def runs(frames, decisions, source: str) -> list[dict]:
    """Contiguous stretches of samples whose box came from `source`."""
    out, start = [], None
    for i in range(len(frames) + 1):
        on = i < len(frames) and decisions[i] is not None and decisions[i]["source"] == source
        if on and start is None:
            start = i
        elif not on and start is not None:
            out.append({"start_t": frames[start]["t"], "end_t": frames[i - 1]["t"], "samples": i - start})
            start = None
    return out


def cached(cache_dir: Path | None, key: str, compute):
    if cache_dir is None:
        return compute()
    path = cache_dir / f"{key}.pkl"
    if path.exists():
        return pickle.loads(path.read_bytes())
    value = compute()
    cache_dir.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(value))
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=("tracker", "full"), default="full")
    parser.add_argument("--member", action="append", required=True, metavar="NAME=POSE_JSON")
    parser.add_argument("--report", action="append", default=[], metavar="NAME=REPORT_JSON",
                        help="render_v3 report of the run being audited; its track stats must match the replay")
    parser.add_argument("--source", type=Path, help="source video (full mode)")
    parser.add_argument("--reid-model", type=Path, default=ROOT / ".local-ai/models/person-reidentification-retail-0277.xml")
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--overlap-iou", type=float, default=0.6)
    parser.add_argument("--exclude-others", action="store_true",
                        help="replay a run rendered with --exclude-pose for every other listed member")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    rv = load_render_v3()
    members = dict(m.split("=", 1) for m in args.member)
    reports = {k: json.loads(Path(v).read_text()) for k, v in (r.split("=", 1) for r in args.report)}
    poses = {name: json.loads(Path(p).read_text()) for name, p in members.items()}
    first = next(iter(poses.values()))
    for name, data in poses.items():
        if data["source"]["sha256"] != first["source"]["sha256"] or len(data["frames"]) != len(first["frames"]):
            print(f"{name}: pose file is for a different source or sampling", file=sys.stderr)
            return 2
        for fa, fb in zip(first["frames"], data["frames"]):
            if fa["i"] != fb["i"] or fa["boxes"] != fb["boxes"]:
                print(f"{name}: detection boxes differ from the other members at frame {fb['i']}", file=sys.stderr)
                return 2

    features = reid = None
    if args.mode == "full":
        if args.source is None:
            print("--source is required in full mode", file=sys.stderr)
            return 2
        rv.BRIDGE, rv.REACQUIRE = True, True
        key = first["source"]["sha256"][:16] + "-" + hashlib.sha256(
            json.dumps([[f["i"], f["boxes"]] for f in first["frames"]]).encode()).hexdigest()[:16]
        features = cached(args.cache_dir, f"appearance-{key}", lambda: rv.appearance_features(args.source, first["frames"]))
        reid = cached(args.cache_dir, f"reid-{key}-{sha256(args.reid_model.with_suffix('.bin'))[:12]}",
                      lambda: rv.reid_features(args.source, first["frames"], args.reid_model))
    else:
        rv.BRIDGE, rv.REACQUIRE = False, False

    decisions, member_stats, mismatches = {}, {}, []
    for name, data in poses.items():
        claimed = None
        if args.exclude_others:
            claimed = rv.claimed_boxes(data["frames"], [d["frames"] for o, d in poses.items() if o != name])
        decisions[name], member_stats[name] = select(rv, data["frames"], features, reid, claimed)
        if name in reports:
            expected = reports[name]["track"]
            for k, v in member_stats[name].items():
                if k in expected and expected[k] != v:
                    mismatches.append({"member": name, "stat": k, "report": expected[k], "replay": v})

    frames = first["frames"]
    conflicts = find_conflicts(rv, frames, decisions, args.overlap_iou)
    repicks = []
    for name in sorted(decisions):
        for i, d in enumerate(decisions[name]):
            if d is not None and d["repicked"]:
                f = frames[i]
                repicks.append({"member": name, "sample": i, "frame": f["i"], "t": f["t"], "source": d["source"],
                                "originalBox": d["original"], "chosenBox": d["box"],
                                "iouOriginalChosen": round(rv._iou(f["boxes"][d["original"]][:4], f["boxes"][d["box"]][:4]), 3)})

    report = {
        "mode": args.mode,
        "renderV3Sha256": sha256(RENDER_V3),
        "sourceSha256": first["source"]["sha256"],
        "members": {name: str(Path(p)) for name, p in members.items()},
        "parameters": {"overlapIou": args.overlap_iou, "BRIDGE": rv.BRIDGE, "REACQUIRE": rv.REACQUIRE,
                       "excludeOthers": args.exclude_others},
        "replayStats": member_stats,
        "reportMismatches": mismatches,
        "conflictCount": len(conflicts),
        "conflictsBySources": {},
        "conflicts": conflicts,
        "repicks": repicks,
        "reacquiredRuns": {name: runs(frames, decisions[name], "reacquired") for name in sorted(decisions)},
        # final framing box of every non-tracker sample (bridged / reacquired), for visual review
        "gapDecisions": {name: [{"sample": i, "frame": frames[i]["i"], "t": frames[i]["t"], "source": d["source"],
                                 "box": d["box"], "xyxy": [round(v, 1) for v in frames[i]["boxes"][d["box"]][:4]],
                                 "repicked": d["repicked"]}
                                for i, d in enumerate(decisions[name]) if d is not None and d["source"] != "tracker"]
                         for name in sorted(decisions)},
    }
    for c in conflicts:
        k = "+".join(sorted(v["source"] for v in c["members"].values()))
        report["conflictsBySources"][k] = report["conflictsBySources"].get(k, 0) + 1
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=1, ensure_ascii=False))

    print(json.dumps({"mode": args.mode, "replayStats": member_stats, "reportMismatches": mismatches,
                      "conflictCount": len(conflicts), "conflictsBySources": report["conflictsBySources"],
                      "repicks": len(repicks)}, indent=1))
    if mismatches:
        return 2
    return 1 if conflicts else 0


if __name__ == "__main__":
    sys.exit(main())
