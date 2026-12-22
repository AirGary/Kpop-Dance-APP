#!/usr/bin/env python3
"""Independent acceptance review (group 03) of render_v3 v3.5 gap decisions.

For every contiguous run of bridged / reacquired samples per member, render a
contact sheet with reference crops (built from frozen tracker picks) and source
frames with the decision box drawn. Verdicts are recorded by the human/agent
reviewer in VERDICTS below after looking at the sheets; the script then writes
the result JSON with per-run verdicts and totals.

Usage:
  python tests/multimodel_acceptance/review_v3_5_reacquire.py --render   # sheets + JSON
  python tests/multimodel_acceptance/review_v3_5_reacquire.py            # JSON only
"""
import argparse
import hashlib
import json
import math
import os
import sys

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
VIDEO = os.path.join(ROOT, "fancam-tests/videoplayback.mp4")
VIDEO_SHA = "f2aa1bc6cc5fade80c848db38b83e862c4c5c25dd7dfef722e97294dd29aa12c"
EXCL = os.path.join(ROOT, "fancam-tests/exclusivity-full-20261217.json")
POSE = {
    "A": "fancam-tests/member1-A-pose.json",
    "B": "fancam-tests/member-B-pose.json",
    "C": "fancam-tests/member-C-pose.json",
}
SHEET_DIR = os.path.join(ROOT, "fancam-tests/review-v3.5-20261217")
OUT = os.path.join(ROOT, "tests/multimodel_acceptance/fancam-v3.5-reacquire-review-20261217.json")

TILE_W, TILE_H = 240, 400
REF_W, REF_H = 160, 266
PER_ROW = 8
N_REFS = 6
MAX_TILES_LONG = 12

# Verdicts filled in after visual inspection of the run sheets / flow pages and the wide zoom
# pages (zoom-*.jpg, which also draw the frozen tracker picks of A/B/C for context).
# Appearance seen in the reference crops: A = white oversized jacket + white crop top + brown
# shorts; B = grey Nike tank + navy pleated skirt + gold socks/black shoes; C = light-blue denim
# jacket + black top + white skirt. Other dancers: D = white NOCTA tee + black leggings,
# E = plain white tee + white/neon-green shorts.
# key: (member, first_sample) -> (verdict, [wrong samples], note, [mixed samples])
# Every run not listed here was looked at and judged "correct".
REVIEWED_ALL = True
VERDICTS = {
    ("A", 188): ("correct", [], "", []),
    ("A", 206): ("correct", [], "s206/207/215 boxes very wide (A's outstretched jacket sleeves) and "
                 "include parts of D and E, but centred on A (zoom-A-s204-216)", []),
    ("A", 379): ("mixed", [], "s379: box centred on E (white tee, neon shorts) in front, A only on the "
                 "right half behind her; s380-382 on A (zoom-A-s377-398)", [379]),
    ("A", 395): ("mixed", [], "A occluded behind E; single merged detection covering both, E in "
                 "foreground (s397 A almost hidden) (zoom-A-s377-398)", [395, 396, 397]),
    ("A", 416): ("correct", [], "A and E dance as overlapping pair; box on A, same geometry as frozen "
                 "tracker box at s422-428 (zoom-A-s413-438)", []),
    ("A", 429): ("correct", [], "A/E pair overlap, A partly occluded at s435-437, box on A "
                 "(zoom-A-s413-438)", []),
    ("A", 713): ("wrong", [713, 714], "box is C's box (denim jacket, black top, white skirt) - same box "
                 "C's tracker uses; A is visible at far left (zoom-A-s706-747-p0)", []),
    ("A", 717): ("mixed", [717, 718, 719, 720, 721, 722, 723],
                 "s717/718/723 box = C; s719-722 box on D (NOCTA tee, black leggings); A is leftmost "
                 "dancer throughout. s724-741 back on A (zoom-A-s706-747 p1-p3)", []),
    ("A", 743): ("mixed", [], "box spans A (left half) and C (right half), centre at the A/C boundary "
                 "(zoom-A-s706-747-p4)", [743, 744]),
    ("A", 1479): ("correct", [], "s1479/1480 A partly covered by E's foreground arm/hair, A still in box "
                  "(zoom-A-s1476-1506)", []),
    ("A", 1495): ("mixed", [], "A behind E and C; s1498/1499 box mostly C's face/jacket, s1500 mostly "
                  "E's hair/body, s1503 E's torso fills left half; other samples on A "
                  "(zoom-A-s1476-1506 p2-p3)", [1498, 1499, 1500, 1503]),
    ("A", 1583): ("mixed", [], "s1585/1586 box centre on C's denim jacket/white skirt with A in left "
                  "part; s1583/1584/1587 on A (zoom-A-s1578-1592)", [1585, 1586]),
    ("B", 999): ("correct", [], "C passes in front of B; box centred on B (zoom-B-s997-1006)", []),
    ("B", 1005): ("mixed", [], "B mostly hidden behind C; C's jacket/skirt fill half the box "
                  "(zoom-B-s997-1006)", [1005]),
    ("B", 1232): ("mixed", [], "box spans C (left half, denim) and B (right half) (zoom-B-s1229-1233)",
                  [1232]),
    ("B", 1471): ("correct", [], "box centred on B's navy skirt, C at right edge (zoom-B-s1469-1472)", []),
    ("B", 1598): ("correct", [], "B partly behind D's arm, B visible (zoom-B-s1598-1604)", []),
    ("B", 1601): ("correct", [], "B partly occluded by D, navy skirt/gold socks visible "
                  "(zoom-B-s1598-1604)", []),
    ("B", 1602): ("correct", [], "B partly occluded by D (zoom-B-s1598-1604)", []),
    ("C", 417): ("correct", [], "C partly behind B, face/torso visible and centred "
                 "(zoom-C-s415-418)", []),
    ("C", 821): ("mixed", [], "A in foreground covers left half of the box, C behind "
                 "(zoom-C-s819-822)", [821]),
    ("C", 885): ("mixed", [], "s885 box dominated by A's body (A in front of C); s887 centre on A/C "
                 "boundary; s886, s888-905 on C (zoom-C-s883-889)", [885, 887]),
    ("C", 1057): ("correct", [], "C largely behind B at s1071-1077, box still centred on C "
                  "(zoom-C-s1069-1078)", []),
    ("C", 1132): ("mixed", [], "box spans C (left) and B's body (right half, foreground) "
                  "(zoom-C-s1130-1137)", [1132]),
    ("C", 1133): ("correct", [], "C with B overlapping at right, box centred on C (zoom-C-s1130-1137)",
                  []),
    ("C", 1310): ("correct", [], "C partly behind E, box on C (zoom-C-s1308-1312)", []),
    ("C", 1472): ("mixed", [], "box spans B (front, navy skirt) and C (right) (zoom-C-s1470-1473)",
                  [1472]),
    ("C", 1662): ("correct", [], "C mostly behind A; narrow box on C's visible part "
                  "(zoom-C-s1660-1663)", []),
}
# runs inspected sample-by-sample via zoom pages in addition to the flow pages
ZOOM_FULL = {("A", 206), ("A", 379), ("A", 395), ("A", 416), ("A", 429), ("A", 713), ("A", 717),
             ("A", 743), ("A", 1476), ("A", 1479), ("A", 1488), ("A", 1495), ("A", 1578), ("A", 1579),
             ("A", 1583), ("A", 1591), ("B", 999), ("B", 1005), ("B", 1232), ("B", 1471), ("B", 1598),
             ("B", 1601), ("B", 1602), ("C", 417), ("C", 821), ("C", 1132), ("C", 1133), ("C", 1472),
             ("C", 1662)}


def iou(a, b):
    x0, y0 = max(a[0], b[0]), max(a[1], b[1])
    x1, y1 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x1 - x0) * max(0, y1 - y0)
    ua = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / ua if ua > 0 else 0.0


def build_runs(decisions):
    runs = []
    for e in decisions:
        if runs and e["sample"] == runs[-1][-1]["sample"] + 1 and e["source"] == runs[-1][-1]["source"]:
            runs[-1].append(e)
        else:
            runs.append([e])
    return runs


def pick_refs(pose_path):
    frames = json.load(open(os.path.join(ROOT, pose_path)))["frames"]
    good = []
    for f in frames:
        if f.get("ax") is None or f.get("pick") is None:
            continue
        bx = f["boxes"][f["pick"]]
        others = [b for j, b in enumerate(f["boxes"]) if j != f["pick"]]
        # isolated: no horizontal overlap with other boxes
        iso = all(min(bx[2], o[2]) - max(bx[0], o[0]) < 0 for o in others)
        if iso and (bx[3] - bx[1]) > 500:
            good.append((f["i"], f["t"], bx[:4]))
    if not good:
        raise SystemExit("no isolated reference samples for " + pose_path)
    idx = [int(round(k * (len(good) - 1) / (N_REFS - 1))) for k in range(N_REFS)]
    return [good[i] for i in idx]


def choose_display(run, flagged):
    n = len(run)
    if n <= 6 or any(e["sample"] in flagged for e in run):
        return list(range(n)), True
    step = max(1, math.ceil(n / (MAX_TILES_LONG - 1)))
    sel = sorted(set(list(range(0, n, step)) + [n // 2, n - 1]))
    return sel, False


def context_crop(img, box, w_out, h_out, color=(0, 0, 255), label=None):
    H, W = img.shape[:2]
    x0, y0, x1, y1 = [float(v) for v in box[:4]]
    bw = x1 - x0
    cw = max(2.4 * bw, H * w_out / h_out)
    cx = (x0 + x1) / 2
    ch = cw * h_out / w_out
    cy = H / 2 if ch >= H else (y0 + y1) / 2
    X0, Y0 = int(cx - cw / 2), int(cy - ch / 2)
    canvas = np.zeros((int(ch), int(cw), 3), np.uint8)
    sx0, sy0 = max(0, X0), max(0, Y0)
    sx1, sy1 = min(W, X0 + int(cw)), min(H, Y0 + int(ch))
    if sx1 > sx0 and sy1 > sy0:
        canvas[sy0 - Y0:sy1 - Y0, sx0 - X0:sx1 - X0] = img[sy0:sy1, sx0:sx1]
    cv2.rectangle(canvas, (int(x0 - X0), int(y0 - Y0)), (int(x1 - X0), int(y1 - Y0)), color, 6)
    t = cv2.resize(canvas, (w_out, h_out), interpolation=cv2.INTER_AREA)
    if label:
        cv2.rectangle(t, (0, 0), (w_out, 22), (0, 0, 0), -1)
        cv2.putText(t, label, (3, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    return t


def read_frames(needed):
    cap = cv2.VideoCapture(VIDEO)
    out = {}
    targets = sorted(needed)
    cur = 0
    for fr in targets:
        while cur < fr:
            cap.grab()
            cur += 1
        ok, img = cap.read()
        cur += 1
        if not ok:
            raise SystemExit(f"cannot read frame {fr}")
        out[fr] = img
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--zoom", help="member,first_sample,last_sample,x0,x1 : write wide zoom pages")
    args = ap.parse_args()

    excl = json.load(open(EXCL))
    gaps = excl["gapDecisions"]
    flagged = {}
    for c in excl["conflicts"]:
        for m in c["members"]:
            flagged.setdefault(m, set()).add(c["sample"])
    for r in excl["repicks"]:
        flagged.setdefault(r["member"], set()).add(r["sample"])

    plan = {}
    for m in ("A", "B", "C"):
        runs = build_runs(gaps[m])
        plan[m] = []
        for r in runs:
            sel, full = choose_display(r, flagged.get(m, set()))
            plan[m].append({"run": r, "sel": sel, "full": full})

    refs = {m: pick_refs(POSE[m]) for m in POSE}

    if args.render:
        if sha256(VIDEO) != VIDEO_SHA:
            raise SystemExit("video sha256 mismatch")
        os.makedirs(SHEET_DIR, exist_ok=True)
        needed = set()
        for m in refs:
            needed |= {r[0] for r in refs[m]}
        for m in plan:
            for p in plan[m]:
                needed |= {p["run"][i]["frame"] for i in p["sel"]}
        print(f"reading {len(needed)} frames", flush=True)
        frames = read_frames(needed)
        ref_strips = {}
        for m in refs:
            tiles = [context_crop(frames[f], b, REF_W, REF_H, (0, 255, 0), f"{m} ref t{t:.1f}") for f, t, b in refs[m]]
            ref_strips[m] = np.hstack(tiles)
            cv2.imwrite(os.path.join(SHEET_DIR, f"refs-{m}.jpg"), ref_strips[m])
        cv2.imwrite(os.path.join(SHEET_DIR, "refs-all.jpg"),
                    np.vstack([ref_strips[m] for m in ("A", "B", "C")]))
        for m in plan:
            for k, p in enumerate(plan[m]):
                r = p["run"]
                tiles = []
                for i in p["sel"]:
                    e = r[i]
                    tag = ""
                    if e.get("repicked"):
                        tag += " RP"
                    if e["sample"] in flagged.get(m, set()) and any(
                            c["sample"] == e["sample"] for c in excl["conflicts"]):
                        tag += " CF"
                    tiles.append(context_crop(frames[e["frame"]], e["xyxy"], TILE_W, TILE_H, (0, 0, 255),
                                              f"s{e['sample']} {e['t']:.2f}s{tag}"))
                rows = []
                for j in range(0, len(tiles), PER_ROW):
                    row = tiles[j:j + PER_ROW]
                    while len(row) < PER_ROW:
                        row.append(np.zeros((TILE_H, TILE_W, 3), np.uint8))
                    rows.append(np.hstack(row))
                body = np.vstack(rows)
                W = body.shape[1]
                head = np.zeros((40, W, 3), np.uint8)
                cv2.putText(head, f"member {m}  run {k:02d}  {r[0]['source']}  s{r[0]['sample']}-s{r[-1]['sample']}  "
                            f"{r[0]['t']:.2f}-{r[-1]['t']:.2f}s  n={len(r)}  shown={len(p['sel'])}",
                            (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
                rs = ref_strips[m]
                refrow = np.zeros((rs.shape[0], W, 3), np.uint8)
                refrow[:, :min(W, rs.shape[1])] = rs[:, :W]
                sheet = np.vstack([head, refrow, body])
                name = f"{m}-run{k:02d}-{r[0]['source']}-s{r[0]['sample']}-{r[-1]['sample']}.jpg"
                p["sheet"] = os.path.relpath(os.path.join(SHEET_DIR, name), ROOT)
                cv2.imwrite(os.path.join(SHEET_DIR, name), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
            # flow-layout review pages: all displayed tiles of a member, runs separated by a yellow bar
            flow = []
            for k, p in enumerate(plan[m]):
                r = p["run"]
                for n_i, i in enumerate(p["sel"]):
                    e = r[i]
                    t = context_crop(frames[e["frame"]], e["xyxy"], TILE_W, TILE_H, (0, 0, 255),
                                     f"{m}{k:02d}{e['source'][0]} s{e['sample']} {e['t']:.1f}"
                                     + (" RP" if e.get("repicked") else ""))
                    if n_i == 0:
                        t[:, :8] = (0, 255, 255)
                    flow.append(t)
            per_page = PER_ROW * 4
            for pg in range(0, len(flow), per_page):
                chunk = flow[pg:pg + per_page]
                rows = []
                for j in range(0, len(chunk), PER_ROW):
                    row = chunk[j:j + PER_ROW]
                    while len(row) < PER_ROW:
                        row.append(np.zeros((TILE_H, TILE_W, 3), np.uint8))
                    rows.append(np.hstack(row))
                cv2.imwrite(os.path.join(SHEET_DIR, f"page-{m}-{pg // per_page:02d}.jpg"), np.vstack(rows),
                            [cv2.IMWRITE_JPEG_QUALITY, 85])
        print("sheets written", flush=True)

    if args.zoom:
        # wide zoom of a sample range for one member: all detections (grey), decision box (red),
        # frozen tracker picks of A (yellow), B (blue), C (green)
        m, s0, s1, x0c, x1c = args.zoom.split(",")
        s0, s1, x0c, x1c = int(s0), int(s1), int(x0c), int(x1c)
        poses = {k: json.load(open(os.path.join(ROOT, v)))["frames"] for k, v in POSE.items()}
        dec = {e["sample"]: e for e in gaps[m]}
        frames = read_frames({poses[m][s]["i"] for s in range(s0, s1 + 1)})
        colors = {"A": (0, 255, 255), "B": (255, 128, 0), "C": (0, 220, 0)}
        tiles = []
        for s in range(s0, s1 + 1):
            img = frames[poses[m][s]["i"]].copy()
            for b in poses[m][s]["boxes"]:
                cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (160, 160, 160), 2)
            for k in poses:
                f = poses[k][s]
                if f.get("pick") is not None and f.get("ax") is not None:
                    b = f["boxes"][f["pick"]]
                    cv2.rectangle(img, (int(b[0]) + 8, int(b[1]) + 8), (int(b[2]) - 8, int(b[3]) - 8), colors[k], 6)
                    cv2.putText(img, k, (int(b[0]) + 14, int(b[1]) + 60), cv2.FONT_HERSHEY_SIMPLEX, 2, colors[k], 5)
            lab = f"{m} s{s} t{poses[m][s]['t']:.2f}"
            if s in dec:
                b = dec[s]["xyxy"]
                cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 0, 255), 8)
                lab += f" {dec[s]['source']}" + (" RP" if dec[s].get("repicked") else "")
            crop = img[:, x0c:x1c]
            t = cv2.resize(crop, (600, int(600 * crop.shape[0] / crop.shape[1])), interpolation=cv2.INTER_AREA)
            cv2.rectangle(t, (0, 0), (600, 28), (0, 0, 0), -1)
            cv2.putText(t, lab, (4, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
            tiles.append(t)
        per = 9
        for pg in range(0, len(tiles), per):
            ch = tiles[pg:pg + per]
            while len(ch) % 3:
                ch.append(np.zeros_like(tiles[0]))
            img = np.vstack([np.hstack(ch[j:j + 3]) for j in range(0, len(ch), 3)])
            cv2.imwrite(os.path.join(SHEET_DIR, f"zoom-{m}-s{s0}-{s1}-p{pg // per}.jpg"), img,
                        [cv2.IMWRITE_JPEG_QUALITY, 88])
        print("zoom written")
        return 0

    result = {"reviewer": "03 independent acceptance (Claude subagent)", "date": "2026-12-17",
              "input": os.path.relpath(EXCL, ROOT), "renderV3Sha256": excl.get("renderV3Sha256"),
              "sourceSha256": VIDEO_SHA,
              "references": {m: [{"frame": f, "t": t, "box": b} for f, t, b in refs[m]] for m in refs},
              "members": {}, "totals": {}, "unreviewed": []}
    for m in plan:
        runs_out = []
        tot = {}
        for k, p in enumerate(plan[m]):
            r = p["run"]
            key = (m, r[0]["sample"])
            v = VERDICTS.get(key)
            if v is None:
                if REVIEWED_ALL:
                    v = ("correct", [], "", [])
                else:
                    result["unreviewed"].append(f"{m}:s{r[0]['sample']}")
                    v = ("unreviewed", [], "", [])
            verdict, wrong, note, mixed = v
            src = r[0]["source"]
            full = len(p["sel"]) == len(r) or key in ZOOM_FULL
            runs_out.append({"run": k, "source": src, "start_sample": r[0]["sample"], "end_sample": r[-1]["sample"],
                             "start_t": r[0]["t"], "end_t": r[-1]["t"], "samples": len(r),
                             "inspected": "every-sample" if full else f"{len(p['sel'])} of {len(r)} (start/mid/end + evenly spaced)",
                             "verdict": verdict, "wrong_samples": wrong, "mixed_samples": mixed, "note": note,
                             "sheet": p.get("sheet", os.path.relpath(os.path.join(
                                 SHEET_DIR, f"{m}-run{k:02d}-{src}-s{r[0]['sample']}-{r[-1]['sample']}.jpg"), ROOT))})
            t = tot.setdefault(src, {"correct": 0, "wrong": 0, "mixed": 0, "uncertain": 0, "unreviewed": 0, "runs": 0})
            t["runs"] += 1
            n = len(r)
            t.setdefault("runs_every_sample", 0)
            t["runs_every_sample"] += int(full)
            if verdict == "unreviewed":
                t["unreviewed"] += n
            else:
                t["wrong"] += len(wrong)
                t["mixed"] += len(mixed)
                rest = n - len(wrong) - len(mixed)
                t["uncertain" if verdict == "uncertain" else "correct"] += rest
        result["members"][m] = runs_out
        result["totals"][m] = tot
    starts = {(m, p["run"][0]["sample"]) for m in plan for p in plan[m]}
    bad = sorted(set(VERDICTS) - starts) + sorted(set(ZOOM_FULL) - starts)
    if bad:
        raise SystemExit(f"verdict keys not matching a run start: {bad}")
    for (m, s0), v in VERDICTS.items():
        run = next(p["run"] for p in plan[m] if p["run"][0]["sample"] == s0)
        ids = {e["sample"] for e in run}
        if not set(v[1]) <= ids or not set(v[3]) <= ids:
            raise SystemExit(f"listed samples outside run {m}:{s0}")
    result["wrongSampleSummary"] = {m: [s for r in result["members"][m] for s in r["wrong_samples"]] for m in plan}
    result["mixedSampleSummary"] = {m: [s for r in result["members"][m] for s in r["mixed_samples"]] for m in plan}
    json.dump(result, open(OUT, "w"), indent=1, ensure_ascii=False)
    print("wrote", os.path.relpath(OUT, ROOT), "unreviewed runs:", len(result["unreviewed"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
