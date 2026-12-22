#!/usr/bin/env python3
"""Independent acceptance review (group 03) of the render_v3 v3.6 gap-fill fix.

Inputs (read-only):
  fancam-tests/exclusivity-full-20261217.json        v3.5 gap decisions (renderV3 83beabb0...)
  fancam-tests/exclusivity-full-v3.6-20261217.json   v3.6 gap decisions (renderV3 70f7acfd...)
  tests/multimodel_acceptance/fancam-v3.5-reacquire-review-20261217.json   v3.5 visual verdicts

What it does
  1. diff v3.5 -> v3.6 gap decisions per member (removed / added / box or source changed);
  2. carries v3.5 per-sample verdicts over for unchanged samples (same sample, same xyxy, same source);
  3. renders review pages (--render) for
       remainder : every sample of the v3.5 runs that were only spot-checked and that v3.5 did
                   not display (so that no gap sample stays unviewed),
       spot      : one sample of every v3.5 mixed run + 20 random carried-over samples per member,
       changed   : every added / changed sample (none expected),
       A zoom    : A s706-747 full frames with the v3.6 / v3.5 planned crop drawn (--zoom-a; needs the
                   render_v3 v3.5 source and the appearance/ReID caches from check_fancam_exclusivity);
  4. writes fancam-v3.6-fix-review-20261217.json with per-member totals per source.

Verdicts below were entered after looking at the rendered pages.

Usage
  python tests/multimodel_acceptance/review_v3_6_fix.py --render
  python tests/multimodel_acceptance/review_v3_6_fix.py --zoom-a --v35-source <render_v3 at 159981d> --cache-dir <dir>
  python tests/multimodel_acceptance/review_v3_6_fix.py           # JSON only
"""
import argparse
import hashlib
import importlib.util
import json
import os
import pickle
import random
import sys

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.join(ROOT, "fancam-tests/videoplayback.mp4")
VIDEO_SHA = "f2aa1bc6cc5fade80c848db38b83e862c4c5c25dd7dfef722e97294dd29aa12c"
EXCL35 = os.path.join(ROOT, "fancam-tests/exclusivity-full-20261217.json")
EXCL36 = os.path.join(ROOT, "fancam-tests/exclusivity-full-v3.6-20261217.json")
REVIEW35 = os.path.join(HERE, "fancam-v3.5-reacquire-review-20261217.json")
SHEET_DIR = os.path.join(ROOT, "fancam-tests/review-v3.6-20261217")
OUT = os.path.join(HERE, "fancam-v3.6-fix-review-20261217.json")
POSE = {"A": "fancam-tests/member1-A-pose.json", "B": "fancam-tests/member-B-pose.json",
        "C": "fancam-tests/member-C-pose.json"}
SEED = 20261217
N_RANDOM = 20
TILE_W, TILE_H = 240, 400
PER_ROW, ROWS = 8, 3


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


r35 = _load(os.path.join(HERE, "review_v3_5_reacquire.py"), "review_v3_5_ro")  # read-only reuse

# ---------------------------------------------------------------- verdicts of this review
# Every page listed in the result JSON was looked at. Samples not listed in V36_EXCEPTIONS were
# judged consistent with the target member (correct); exceptions: (member, sample) -> (verdict, note).
REVIEWED_ALL = True
V36_EXCEPTIONS = {
    ("B", 1668): ("mixed", "E (plain white tee, neon shorts) walks in front of B; box spans E (left half, "
                  "foreground) and B (right half) (zoom-B-s1663-1674-p0)"),
    ("B", 1669): ("mixed", "box centre on E in the foreground, B behind at the right edge "
                  "(zoom-B-s1663-1674-p0)"),
}
# Spot-check outcome: does each spot-checked carried-over sample look as the v3.5 review said?
# (spot_mixed + spot_random pages: all 71 samples agree with the v3.5 verdicts)
SPOT_DISAGREEMENTS = {}
A_ZOOM_NOTE = ("v3.6: s710-723 have no gap box (s710 bridged + s711-723 reacquired rejected by the size check, "
               "gapRejected=13); planned crop is the full frame (full weight 1.00) for s710-723, easing back "
               "from s724. s724-741 / s743-744 reacquired boxes are on A (leftmost, white jacket, brown "
               "shorts); s743/744 stay 'mixed' (box spans A and C) as in v3.5. No sample in 71.37-72.37 s is "
               "framed on another dancer. v3.5 crop (white) sat on C/D at s713-723. Pages zoomA-s706-747-p0..4.")

CODE_REVIEW = [
    {"severity": "info", "where": "scripts/trophy/render_v3.py:218, 220, 57",
     "finding": "Changes (2) claimed-box exclusion and (3) REACQUIRE_MAX_DIST had no effect on this video: the "
                "reacquired {sample: box} maps of v3.5 and v3.6 are identical for A/B/C (170/271/113), with or "
                "without claims; no gap sample of A/B/C was on a claimed box. The A 71.37-72.37 s failure is "
                "fixed only by change (1)."},
    {"severity": "low", "where": "tests/multimodel_render/test_render_v3_reacquire.py:62",
     "finding": "test_box_held_by_another_member_is_rejected_not_given_to_runner_up does not test the "
                "'not given to runner-up' part: the runner-up (FAR box, other clothing + orthogonal ReID) is far "
                "above the limit anyway. A mutant that hands the sample to d[1] passes all 5 tests."},
    {"severity": "low", "where": "scripts/trophy/render_v3.py:162-180, 369",
     "finding": "Exclusion covers only the frozen tracker picks of members that have pose files (A/B/C). D and "
                "E have none, so reacquire can still take D/E (v3.5 s719-722 were on D); and bridged samples "
                "are never checked against claims. Not triggered in this run."},
    {"severity": "low", "where": "scripts/trophy/render_v3.py:396, 405",
     "finding": "For a gap sample f['ax'] is the gap box's own centre, so bad(chosen) can only fail on size "
                "(SIZE_JUMP); the 'position' half of the check is a no-op for gap fills."},
    {"severity": "low", "where": "scripts/trophy/render_v3.py:414-417",
     "finding": "A gap box that passes size but fails clothing (hidden) still marks the sample occluded with "
                "cx = that box's centre, i.e. horizontal framing follows an unverified box; such samples are "
                "not in gapDecisions (decision None), so no visual review sees them. 0 such samples in this "
                "run for A/B/C."},
    {"severity": "info", "where": "scripts/trophy/render_v3.py:218",
     "finding": "A claimed sample inside a confident stretch splits the run; halves shorter than "
                "REACQUIRE_MIN_RUN are dropped. Conservative (loses coverage, never adds a wrong box)."},
]


def sample_map(decisions):
    return {e["sample"]: e for e in decisions}


def diff(old, new):
    out = {}
    for m in ("A", "B", "C"):
        a, b = sample_map(old[m]), sample_map(new[m])
        changed = sorted(s for s in set(a) & set(b)
                         if a[s]["xyxy"] != b[s]["xyxy"] or a[s]["source"] != b[s]["source"])
        out[m] = {"v35": len(a), "v36": len(b), "removed": sorted(set(a) - set(b)),
                  "added": sorted(set(b) - set(a)), "changed": changed}
    return out


def v35_per_sample(review, excl35):
    """(member, sample) -> {"verdict", "viewed"} from the v3.5 review (viewed = displayed in v3.5)."""
    flagged = {}
    for c in excl35["conflicts"]:
        for m in c["members"]:
            flagged.setdefault(m, set()).add(c["sample"])
    for r in excl35["repicks"]:
        flagged.setdefault(r["member"], set()).add(r["sample"])
    out = {}
    for m in ("A", "B", "C"):
        runs = r35.build_runs(excl35["gapDecisions"][m])
        rv = {x["start_sample"]: x for x in review["members"][m]}
        for run in runs:
            x = rv[run[0]["sample"]]
            sel, _ = r35.choose_display(run, flagged.get(m, set()))
            every = x["inspected"] == "every-sample"
            shown = {run[i]["sample"] for i in sel}
            for e in run:
                s = e["sample"]
                v = ("wrong" if s in x["wrong_samples"] else "mixed" if s in x["mixed_samples"]
                     else x["verdict"] if x["verdict"] in ("correct", "uncertain") else "correct")
                out[(m, s)] = {"verdict": v, "viewed": every or s in shown, "run": x["start_sample"],
                               "runMixed": bool(x["mixed_samples"])}
    return out


def review_plan(old, new, v35):
    d = diff(old, new)
    rng = random.Random(SEED)
    groups = {}
    for m in ("A", "B", "C"):
        cur = sample_map(new[m])
        carried = [s for s in sorted(cur) if s not in d[m]["added"] and s not in d[m]["changed"]]
        remainder = [s for s in carried if not v35[(m, s)]["viewed"]]
        mixed_runs = sorted({v35[(m, s)]["run"] for s in carried if v35[(m, s)]["runMixed"]})
        spot_mixed = []
        for run in mixed_runs:
            ss = [s for s in carried if v35[(m, s)]["run"] == run and v35[(m, s)]["verdict"] == "mixed"]
            if ss:
                spot_mixed.append(ss[0])
        pool = [s for s in carried if s not in remainder and s not in spot_mixed]
        spot_random = sorted(rng.sample(pool, min(N_RANDOM, len(pool))))
        groups[m] = {"remainder": remainder, "spot_mixed": spot_mixed, "spot_random": spot_random,
                     "changed": sorted(d[m]["added"] + d[m]["changed"])}
    return d, groups


def page_tiles(frames, cur, m, samples, v35, tag):
    tiles = []
    prev_run = None
    for s in samples:
        e = cur[s]
        old = v35.get((m, s), {}).get("verdict", "new")
        t = r35.context_crop(frames[e["frame"]], e["xyxy"], TILE_W, TILE_H, (0, 0, 255),
                             f"{m} s{s} {e['t']:.1f} {e['source'][0]} {old[:3]}")
        run = v35.get((m, s), {}).get("run")
        if run != prev_run:
            t[:, :6] = (0, 255, 255)
        prev_run = run
        tiles.append(t)
    pages = []
    per = PER_ROW * ROWS
    for pg in range(0, len(tiles), per):
        chunk = tiles[pg:pg + per]
        rows = []
        for j in range(0, len(chunk), PER_ROW):
            row = chunk[j:j + PER_ROW]
            while len(row) < PER_ROW:
                row.append(np.zeros((TILE_H, TILE_W, 3), np.uint8))
            rows.append(np.hstack(row))
        name = f"{tag}-{m}-p{pg // per:02d}.jpg"
        cv2.imwrite(os.path.join(SHEET_DIR, name), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
        pages.append(os.path.relpath(os.path.join(SHEET_DIR, name), ROOT))
    return pages


def render(new, groups, v35):
    if r35.sha256(VIDEO) != VIDEO_SHA:
        raise SystemExit("video sha256 mismatch")
    os.makedirs(SHEET_DIR, exist_ok=True)
    needed = set()
    for m in groups:
        cur = sample_map(new[m])
        for g in groups[m].values():
            needed |= {cur[s]["frame"] for s in g}
    print(f"reading {len(needed)} frames", flush=True)
    frames = r35.read_frames(needed)
    pages = {}
    for m in groups:
        cur = sample_map(new[m])
        for g, ss in groups[m].items():
            if ss:
                pages[f"{g}-{m}"] = page_tiles(frames, cur, m, ss, v35, g)
    json.dump(pages, open(os.path.join(SHEET_DIR, "pages.json"), "w"), indent=1)
    print("pages written", flush=True)


def zoom_a(new, old, v35_source, cache_dir, s0=706, s1=747, x0c=0, x1c=1700):
    """A s706-747: all detections grey, frozen picks A yellow / B blue / C green, v3.6 decision box red,
    planned v3.6 crop magenta (thick), v3.5 crop white (thin)."""
    rv6 = _load(os.path.join(ROOT, "scripts/trophy/render_v3.py"), "rv36_ro")
    rv5 = _load(v35_source, "rv35_ro")
    poses = {k: json.load(open(os.path.join(ROOT, v)))["frames"] for k, v in POSE.items()}
    first = poses["A"]
    key = VIDEO_SHA[:16] + "-" + hashlib.sha256(
        json.dumps([[f["i"], f["boxes"]] for f in first]).encode()).hexdigest()[:16]
    feat = pickle.load(open([os.path.join(cache_dir, p) for p in os.listdir(cache_dir)
                             if p.startswith(f"appearance-{key}")][0], "rb"))
    reid = pickle.load(open([os.path.join(cache_dir, p) for p in os.listdir(cache_dir)
                             if p.startswith(f"reid-{key}")][0], "rb"))
    cap = cv2.VideoCapture(VIDEO)
    fps, count = cap.get(cv2.CAP_PROP_FPS), int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    crops = {}
    for name, rv in (("v36", rv6), ("v35", rv5)):
        rv.BRIDGE, rv.REACQUIRE = True, True
        if name == "v36":
            claimed = rv.claimed_boxes(first, [poses["B"], poses["C"]])
            tr = rv.track(first, feat, reid, claimed)
        else:
            tr = rv.track(first, feat, reid)
        crops[name] = rv.plan(tr, fps, count, W, H)
        crops[name + "_stats"] = tr["stats"]
    dec6, dec5 = sample_map(new["A"]), sample_map(old["A"])
    frames = r35.read_frames({first[s]["i"] for s in range(s0, s1 + 1)})
    colors = {"A": (0, 255, 255), "B": (255, 128, 0), "C": (0, 220, 0)}
    tiles, full = [], {}
    for s in range(s0, s1 + 1):
        fi = first[s]["i"]
        img = frames[fi].copy()
        for b in first[s]["boxes"]:
            cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (160, 160, 160), 2)
        for k in poses:
            f = poses[k][s]
            if f.get("pick") is not None and f.get("ax") is not None:
                b = f["boxes"][f["pick"]]
                cv2.rectangle(img, (int(b[0]) + 8, int(b[1]) + 8), (int(b[2]) - 8, int(b[3]) - 8), colors[k], 6)
                cv2.putText(img, k, (int(b[0]) + 14, int(b[1]) + 60), cv2.FONT_HERSHEY_SIMPLEX, 2, colors[k], 5)
        lab = f"A s{s} t{first[s]['t']:.2f}"
        if s in dec6:
            b = dec6[s]["xyxy"]
            cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])), (0, 0, 255), 8)
            lab += f" {dec6[s]['source'][:5]}"
        elif s in dec5:
            lab += " REMOVED"
        elif first[s]["ax"] is not None:
            lab += " tracker"
        for name, col, th in (("v35", (255, 255, 255), 3), ("v36", (255, 0, 255), 9)):
            c = crops[name]
            x, y, w, h = (float(c[k][fi]) for k in ("x", "y", "w", "h"))
            cv2.rectangle(img, (int(x), int(y)), (int(x + w), int(y + h)), col, th)
        full[s] = round(float(crops["v36"]["full"][fi]), 3)
        lab += f" full={full[s]:.2f}"
        crop = img[:, x0c:x1c]
        t = cv2.resize(crop, (640, int(640 * crop.shape[0] / crop.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.rectangle(t, (0, 0), (640, 28), (0, 0, 0), -1)
        cv2.putText(t, lab, (4, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(t)
    os.makedirs(SHEET_DIR, exist_ok=True)
    per = 9
    names = []
    for pg in range(0, len(tiles), per):
        ch = tiles[pg:pg + per]
        while len(ch) % 3:
            ch.append(np.zeros_like(tiles[0]))
        img = np.vstack([np.hstack(ch[j:j + 3]) for j in range(0, len(ch), 3)])
        name = f"zoomA-s{s0}-{s1}-p{pg // per}.jpg"
        cv2.imwrite(os.path.join(SHEET_DIR, name), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
        names.append(name)
    info = {"pages": names, "fullViewWeight": full, "stats": {k: crops[k] for k in ("v36_stats", "v35_stats")},
            "cropCentreX": {k: {s: round(float(crops[k]["x"][first[s]["i"]] + crops[k]["w"][first[s]["i"]] / 2), 1)
                                for s in range(s0, s1 + 1)} for k in ("v35", "v36")}}
    json.dump(info, open(os.path.join(SHEET_DIR, "zoomA.json"), "w"), indent=1)
    print("zoom written", names)


def zoom(new, spec):
    """Wide view of member m samples s0..s1, columns x0..x1: detections grey, frozen picks A yellow /
    B blue / C green, v3.6 decision box red."""
    m, s0, s1, x0c, x1c = spec.split(",")
    s0, s1, x0c, x1c = int(s0), int(s1), int(x0c), int(x1c)
    poses = {k: json.load(open(os.path.join(ROOT, v)))["frames"] for k, v in POSE.items()}
    dec = sample_map(new[m])
    frames = r35.read_frames({poses[m][s]["i"] for s in range(s0, s1 + 1)})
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
            lab += f" {dec[s]['source']}"
        crop = img[:, x0c:x1c]
        t = cv2.resize(crop, (640, int(640 * crop.shape[0] / crop.shape[1])), interpolation=cv2.INTER_AREA)
        cv2.rectangle(t, (0, 0), (640, 28), (0, 0, 0), -1)
        cv2.putText(t, lab, (4, 21), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(t)
    os.makedirs(SHEET_DIR, exist_ok=True)
    per = 9
    for pg in range(0, len(tiles), per):
        ch = tiles[pg:pg + per]
        while len(ch) % 3:
            ch.append(np.zeros_like(tiles[0]))
        img = np.vstack([np.hstack(ch[j:j + 3]) for j in range(0, len(ch), 3)])
        cv2.imwrite(os.path.join(SHEET_DIR, f"zoom-{m}-s{s0}-{s1}-p{pg // per}.jpg"), img,
                    [cv2.IMWRITE_JPEG_QUALITY, 88])
    print("zoom written")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--zoom-a", action="store_true")
    ap.add_argument("--zoom", help="member,first_sample,last_sample,x0,x1 : wide pages for one member")
    ap.add_argument("--v35-source", help="render_v3.py at commit 159981d (git show 159981d:scripts/trophy/render_v3.py)")
    ap.add_argument("--cache-dir", help="appearance/ReID pickles written by check_fancam_exclusivity --cache-dir")
    args = ap.parse_args()

    old = json.load(open(EXCL35))
    new_x = json.load(open(EXCL36))
    new = new_x["gapDecisions"]
    review = json.load(open(REVIEW35))
    v35 = v35_per_sample(review, old)
    d, groups = review_plan(old["gapDecisions"], new, v35)

    if args.render:
        render(new, groups, v35)
    if args.zoom:
        zoom(new, args.zoom)
        return 0
    if args.zoom_a:
        zoom_a(new, old["gapDecisions"], args.v35_source, args.cache_dir)
        return 0

    result = {"reviewer": "03 independent acceptance (Claude subagent, v3.6 fix review)", "date": "2026-12-17",
              "inputs": {"v35": os.path.relpath(EXCL35, ROOT), "v36": os.path.relpath(EXCL36, ROOT),
                         "v35Review": os.path.relpath(REVIEW35, ROOT)},
              "renderV3Sha256": {"v35": old.get("renderV3Sha256"), "v36": new_x.get("renderV3Sha256")},
              "sourceSha256": VIDEO_SHA, "diff": d,
              "viewedThisReview": groups, "spotDisagreements": {f"{m}:s{s}": v for (m, s), v in SPOT_DISAGREEMENTS.items()},
              "aZoomS706to747": A_ZOOM_NOTE, "exceptions": {f"{m}:s{s}": v for (m, s), v in V36_EXCEPTIONS.items()},
              "codeReview": CODE_REVIEW, "totals": {}, "unviewed": {}}
    for m in ("A", "B", "C"):
        cur = sample_map(new[m])
        seen_now = set().union(*groups[m].values())
        tot, unviewed = {}, []
        for s, e in sorted(cur.items()):
            t = tot.setdefault(e["source"], {"correct": 0, "wrong": 0, "mixed": 0, "uncertain": 0, "unviewed": 0,
                                             "samples": 0})
            t["samples"] += 1
            if (m, s) in V36_EXCEPTIONS:
                verdict = V36_EXCEPTIONS[(m, s)][0]
            elif (m, s) in SPOT_DISAGREEMENTS:
                verdict = SPOT_DISAGREEMENTS[(m, s)][0]
            elif s in seen_now and s in groups[m]["remainder"] + groups[m]["changed"]:
                verdict = "correct" if REVIEWED_ALL else "unviewed"
            elif (m, s) in v35 and v35[(m, s)]["viewed"]:
                verdict = v35[(m, s)]["verdict"]
            else:
                verdict = "unviewed"
            if verdict == "unviewed":
                unviewed.append(s)
            t[verdict] += 1
        result["totals"][m] = tot
        result["unviewed"][m] = unviewed
    result["wrongSamples"] = {m: [] for m in ("A", "B", "C")}
    result["mixedSamples"] = {m: [] for m in ("A", "B", "C")}
    for m in ("A", "B", "C"):
        for s in sorted(sample_map(new[m])):
            v = (V36_EXCEPTIONS.get((m, s)) or SPOT_DISAGREEMENTS.get((m, s)) or (v35.get((m, s), {}).get("verdict"),))[0]
            if v in ("wrong", "mixed"):
                result[f"{v}Samples"][m].append(s)
    result["identityPass"] = all(not result["wrongSamples"][m] for m in result["wrongSamples"]) and \
        all(not result["unviewed"][m] for m in result["unviewed"])
    json.dump(result, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(json.dumps({"diff": d, "totals": result["totals"], "unviewed": {m: len(v) for m, v in result["unviewed"].items()},
                      "wrong": result["wrongSamples"], "identityPass": result["identityPass"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
