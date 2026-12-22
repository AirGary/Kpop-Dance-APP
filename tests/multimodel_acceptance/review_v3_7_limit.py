#!/usr/bin/env python3
"""Independent acceptance review (group 03) of render_v3 v3.7 (reacquire limit = other-people p1 - 0.06).

Inputs (read-only):
  fancam-tests/exclusivity-full-v3.6-20261217.json   v3.6 gap decisions (accepted, 0 wrong)
  fancam-tests/exclusivity-full-v3.7-20261218.json   v3.7 gap decisions + conflicts (renderV3 5671a8e0...)
  fancam-tests/member-{A,B,C}-v3.{6,7}-report.json   render reports
  fancam-tests/member{1-A,-B,-C,-D,-E}-pose.json     frozen tracker picks

What it does
  --render   writes pages under fancam-tests/review-v3.7-20261218/:
     new-<M>-pNN.jpg     every A/B/C gap sample present in v3.7 but not in v3.6. Each tile: full frame
                         (decision box red, frozen tracker picks of the OTHER members coloured: A yellow,
                         B blue, C green, D magenta, E orange) above a context crop of the decision box.
     hidden-B-pNN.jpg    reacquired samples that are not in gapDecisions because the clothing check marks them
                         'occluded' (framing still follows that box's centre); needs --cache-dir.
     conflict-pNN.jpg    the 12 v3.7 same-box conflicts, full frame + crop.
     seed-<D|E>-pNN.jpg  24 evenly spaced tracker picks of D and E.
  (no flag)  writes fancam-v3.7-limit-review-20261218.json from the verdicts hardcoded below.

Usage
  python tests/multimodel_acceptance/review_v3_7_limit.py --render [--cache-dir <appearance/ReID pickles>]
  python tests/multimodel_acceptance/review_v3_7_limit.py --zoom A:205,378,742,1215   # close-ups
  python tests/multimodel_acceptance/review_v3_7_limit.py
"""
import argparse
import hashlib
import importlib.util
import json
import os
import pickle
import sys

import cv2
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = os.path.dirname(os.path.abspath(__file__))
VIDEO_SHA = "f2aa1bc6cc5fade80c848db38b83e862c4c5c25dd7dfef722e97294dd29aa12c"
EXCL36 = os.path.join(ROOT, "fancam-tests/exclusivity-full-v3.6-20261217.json")
EXCL37 = os.path.join(ROOT, "fancam-tests/exclusivity-full-v3.7-20261218.json")
SHEET_DIR = os.path.join(ROOT, "fancam-tests/review-v3.7-20261218")
OUT = os.path.join(HERE, "fancam-v3.7-limit-review-20261218.json")
POSE = {"A": "fancam-tests/member1-A-pose.json", "B": "fancam-tests/member-B-pose.json",
        "C": "fancam-tests/member-C-pose.json", "D": "fancam-tests/member-D-pose.json",
        "E": "fancam-tests/member-E-pose.json"}
REPORTS = {m: (f"fancam-tests/member-{m}-v3.6-report.json", f"fancam-tests/member-{m}-v3.7-report.json")
           for m in "ABC"}
COLORS = {"A": (0, 255, 255), "B": (255, 128, 0), "C": (0, 220, 0), "D": (255, 0, 255), "E": (0, 140, 255)}
TW = 480
N_SEED = 24


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


r35 = _load(os.path.join(HERE, "review_v3_5_reacquire.py"), "review_v3_5_ro")  # read_frames / context_crop / sha256

# ---------------------------------------------------------------- verdicts of this review
# Every page was looked at. New samples not listed in EXCEPTIONS were judged to be the target (correct).
# (member, sample) -> (verdict, note); verdict in wrong / mixed / not-visible.
REVIEWED_ALL_NEW = True
_C_A_FRONT = ("mixed", "C (denim jacket, white skirt) behind A; A (white jacket, brown shorts) passes in front and "
              "fills the right half of the box; A's own reacquired box is a separate detection (IoU 0.34-0.39) "
              "(new-C-p01..p03)")
_C_D_FRONT = ("mixed", "C behind D; D (white tee, neon shorts) leans in front over the right half of the box "
              "(zoom-C-s1299-1302-p00)")
EXCEPTIONS = {
    ("A", 205): ("mixed", "box spans E (NOCTA tee, black leggings, left third) and A (centre); D has her own box "
                 "(zoom-A-s205-742-p00)"),
    ("A", 378): ("mixed", "A (white jacket, brown shorts) behind D (white tee, neon shorts, foreground) - same box D "
                 "reacquired; conflict s378 (zoom-A-s205-742-p00)"),
    ("A", 742): ("mixed", "box spans A (left) and C (black top, white skirt; C's frozen pick lies inside the box); "
                 "neighbours s743/744 were already 'mixed' A+C in v3.6 (zoom-A-s205-742-p00)"),
    ("B", 939): ("mixed", "D (white tee, neon shorts) in front of B; B visible behind (black sneakers, gold socks); "
                 "last sample of the s930-939 run (zoom-B-s937-940-p00)"),
    ("C", 519): ("mixed", "wide box spans C (centre-left) and B (navy skirt, gold socks, right) in full "
                 "(zoom-C-s519-873-p00)"),
    ("C", 520): ("mixed", "box centred on C; D behind at the left edge and half of B at the right edge "
                 "(zoom-C-s519-873-p00)"),
    **{("C", s): _C_A_FRONT for s in range(873, 885)},
    ("C", 1225): ("mixed", "C behind E; E (NOCTA tee, black leggings) foreground covers the right ~60% of the box "
                  "(zoom-C-s1303-1245-p00)"),
    ("C", 1245): ("mixed", "C behind A; A's brown shorts / white jacket fill the left half of the box "
                  "(zoom-C-s1303-1245-p00)"),
    ("C", 1246): ("mixed", "as s1245: A in front over the left half (new-C-p05)"),
    **{("C", s): _C_D_FRONT for s in (1299, 1300, 1301)},
    ("C", 1728): ("mixed", "box covers C (front, centre) and A (behind, right) (new-C-p13)"),
}
HIDDEN_VERDICTS = {  # reacquired, not in gapDecisions (clothing > OCCLUDED_DIST -> 'occluded', cx follows the box)
    ("B", 465): ("correct", "B from behind (grey tank, navy skirt) (hidden-B-p00)"),
    ("B", 1749): ("correct", "B from behind (navy skirt, gold socks, black sneakers) (hidden-B-p00)"),
    ("B", 1750): ("correct", "B from behind (hidden-B-p00)"),
}
CONFLICTS = {  # sample -> who the shared box actually is; abcVerdict = verdict for the A/B/C member's decision
    378: {"boxIs": "A+D", "abcVerdict": "mixed", "wrongMember": None,
          "note": "two overlapping dancers in one detection: D (neon shorts) in front, A (white jacket, brown shorts) "
                  "behind. Both A (reacquired) and D (reacquired) are physically in the box; neither is another "
                  "person only. A side new in v3.7."},
    379: {"boxIs": "A+D", "abcVerdict": "mixed", "wrongMember": None,
          "note": "as s378, D foreground. A side already reacquired in v3.6 (accepted there)."},
    396: {"boxIs": "D", "abcVerdict": "mixed (mostly D)", "wrongMember": "A (pre-existing v3.6 bridged)",
          "note": "D crouching in the foreground (back view, white tee/neon shorts) with A almost hidden behind her. "
                  "D's tracker pick is right; A's bridged fill is essentially D. Not new in v3.7 (v3.6 bridged, "
                  "accepted in the v3.6 review)."},
    397: {"boxIs": "D", "abcVerdict": "mixed (mostly D)", "wrongMember": "A (pre-existing v3.6 bridged)",
          "note": "as s396. Not new in v3.7."},
    702: {"boxIs": "B", "abcVerdict": "correct", "wrongMember": "D (bridged)",
          "note": "grey tank, navy skirt, gold socks = B. D's bridged fill is wrong. B side bridged in v3.6."},
    703: {"boxIs": "B", "abcVerdict": "correct", "wrongMember": "D (bridged)", "note": "as s702."},
    1239: {"boxIs": "C", "abcVerdict": "correct", "wrongMember": "D (bridged)",
           "note": "denim jacket, white skirt = C. C side reacquired in v3.6."},
    1240: {"boxIs": "C", "abcVerdict": "correct", "wrongMember": "D (bridged)", "note": "as s1239."},
    **{s: {"boxIs": "C", "abcVerdict": "correct", "wrongMember": "D (bridged)",
           "note": "denim jacket, white skirt = C (A in white jacket beside her). C side new in v3.7 and correct."}
       for s in (1272, 1273, 1274, 1275)},
}
SEEDS = {"D": {}, "E": {}}  # every one of the 24+24 checked picks was the expected dancer
SEED_NOTES = {
    "D": "24/24 tracker picks are the plain-white-tee / neon-green-shorts dancer (s42-s1748, 4.2-175.0 s). s400, s442, "
         "s701 have another dancer overlapping the box but D is the box's person; s1748 is a back view (white tee, "
         "light shorts) consistent with D. D's own BRIDGED fills are wrong at s702/703 (on B) and s1239/1240, "
         "s1272-1275 (on C) - see conflicts.",
    "E": "24/24 tracker picks are the NOCTA-print tee / black-leggings dancer (s13-s1748, 1.3-175.0 s). s267 and s1324 "
         "are partly behind A but the box is E.",
}
CODE_REVIEW = [
    {"severity": "medium", "where": "scripts/trophy/render_v3.py:220-229 (reacquire_gaps negatives)",
     "finding": "The 'nearest other person' statistic is taken only from boxes that do NOT overlap the target "
                "(inter < NEG_CONTAIN * min area), i.e. from easy, well-separated people. The hard case - a "
                "detection that holds the target plus a person in front - is never a negative, and it is exactly "
                "what the looser limit now admits: 25 of the 170 new A/B/C samples (15%; C 21/106) are 'mixed' "
                "boxes with another dancer in the foreground. None is a different person only, so no wrong-person "
                "framing, but the camera centre sits between two dancers there."},
    {"severity": "low", "where": "scripts/trophy/render_v3.py:228-229",
     "finding": "Limit = p1 - 0.06 is close to the negatives: replaying the cached features, C's limit 0.263 admits "
                "5 of 3333 negatives (0.15%), one of them A's own frozen tracker pick (distance 0.246); A and B "
                "admit 0. Only REACQUIRE_MARGIN (0.1) and REACQUIRE_MIN_RUN (8) stand between such a box and a "
                "fill. The old p90 limit for C (0.202) admitted 2 negatives."},
    {"severity": "low", "where": "scripts/trophy/render_v3.py:164-182 (claimed_boxes)",
     "finding": "Exclusion still uses only other members' frozen tracker picks. Now that D/E are included it is "
                "sound for A/B/C (D/E seeds verified), but other members' bridged/reacquired fills are not "
                "exchanged: D's bridged fills sit on B (s702/703) and on C (s1239/1240, s1272-1275). Harmless for "
                "A/B/C films; would be wrong-person framing in a D film."},
    {"severity": "low", "where": "scripts/trophy/render_v3.py:440-444 (track, hidden branch)",
     "finding": "Reacquired samples whose clothing distance exceeds OCCLUDED_DIST are marked occluded with "
                "cx = the reacquired box centre and are absent from gapDecisions. v3.7 adds 3 such B samples "
                "(s465, s1749, s1750; B occluded 61 -> 64). Viewed here: all three are B."},
]


def smap(dec):
    return {e["sample"]: e for e in dec}


def new_samples(x6, x7):
    out = {}
    for m in "ABC":
        a, b = smap(x6["gapDecisions"][m]), smap(x7["gapDecisions"][m])
        out[m] = sorted(set(b) - set(a))
        changed = [s for s in set(a) & set(b) if a[s]["xyxy"] != b[s]["xyxy"] or a[s]["source"] != b[s]["source"]]
        removed = sorted(set(a) - set(b))
        if changed or removed:
            out[m + "_changedOrRemoved"] = {"changed": sorted(changed), "removed": removed}
    return out


def seed_samples(frames):
    picks = [i for i, f in enumerate(frames) if f["ax"] is not None and f["pick"] is not None]
    idx = [picks[int(round(k * (len(picks) - 1) / (N_SEED - 1)))] for k in range(N_SEED)]
    return idx


def hidden_reacquired(poses, cache_dir):
    """Replay render_v3.reacquire_gaps for A/B/C with all-member exclusion; return reacquired samples that are
    not in gapDecisions because hidden() marks them occluded (clothing > OCCLUDED_DIST; framing then follows
    the box centre). {member: {"limit", "hidden": [(sample, box, clothing distance)]}}"""
    rv = _load(os.path.join(ROOT, "scripts/trophy/render_v3.py"), "rv37_ro")
    first = poses["A"]
    key = VIDEO_SHA[:16] + "-" + hashlib.sha256(
        json.dumps([[f["i"], f["boxes"]] for f in first]).encode()).hexdigest()[:16]
    feat = pickle.load(open([os.path.join(cache_dir, p) for p in os.listdir(cache_dir)
                             if p.startswith(f"appearance-{key}")][0], "rb"))
    reid = pickle.load(open([os.path.join(cache_dir, p) for p in os.listdir(cache_dir)
                             if p.startswith(f"reid-{key}")][0], "rb"))
    x7 = json.load(open(EXCL37))
    rv.BRIDGE, rv.REACQUIRE = True, True
    out = {}
    for m in "ABC":
        fr = poses[m]
        claimed = rv.claimed_boxes(fr, [poses[o] for o in POSE if o != m])
        model = rv.target_model(fr, feat)
        bridged = rv.bridge_gaps(fr, feat, model)
        info = {}
        re = rv.reacquire_gaps(fr, feat, model, reid, bridged, claimed, info)
        gd = smap(x7["gapDecisions"][m])
        out[m] = {"limit": info, "hidden": []}
        for s, k in sorted(re.items()):
            if s in gd:
                continue
            d = rv._bhattacharyya(feat[fr[s]["i"]][k], model)
            if d > rv.OCCLUDED_DIST:  # else the sample was gapRejected (size), i.e. not framed at all
                out[m]["hidden"].append((s, k, round(d, 3)))
    return out


def tile(img, frame_poses, s, box, member, label, show_all=False):
    """Full frame (decision box red + other members' frozen picks) above a context crop."""
    full = img.copy()
    for k, fr in frame_poses.items():
        if k == member and not show_all:
            continue
        f = fr[s]
        if f.get("pick") is not None and f.get("ax") is not None:
            b = f["boxes"][f["pick"]]
            cv2.rectangle(full, (int(b[0]) + 10, int(b[1]) + 10), (int(b[2]) - 10, int(b[3]) - 10), COLORS[k], 7)
            cv2.putText(full, k, (int(b[0]) + 18, int(b[1]) + 90), cv2.FONT_HERSHEY_SIMPLEX, 3, COLORS[k], 8)
    if box is not None:
        cv2.rectangle(full, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), (0, 0, 255), 12)
    top = cv2.resize(full, (TW, int(TW * img.shape[0] / img.shape[1])), interpolation=cv2.INTER_AREA)
    bot = r35.context_crop(img, box, TW, 440, (0, 0, 255), None) if box is not None else np.zeros((440, TW, 3), np.uint8)
    t = np.vstack([top, bot])
    cv2.rectangle(t, (0, 0), (TW, 24), (0, 0, 0), -1)
    cv2.putText(t, label, (4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.rectangle(t, (0, 0), (TW - 1, t.shape[0] - 1), (80, 80, 80), 2)
    return t


def write_pages(tiles, tag, per_row=4, rows=2):
    names = []
    per = per_row * rows
    for pg in range(0, len(tiles), per):
        ch = tiles[pg:pg + per]
        while len(ch) % per_row:
            ch.append(np.zeros_like(tiles[0]))
        img = np.vstack([np.hstack(ch[j:j + per_row]) for j in range(0, len(ch), per_row)])
        name = f"{tag}-p{pg // per:02d}.jpg"
        cv2.imwrite(os.path.join(SHEET_DIR, name), img, [cv2.IMWRITE_JPEG_QUALITY, 88])
        names.append(os.path.relpath(os.path.join(SHEET_DIR, name), ROOT))
    return names


def render(x6, x7, cache_dir):
    if r35.sha256(r35.VIDEO) != VIDEO_SHA:
        raise SystemExit("video sha256 mismatch")
    os.makedirs(SHEET_DIR, exist_ok=True)
    poses = {k: json.load(open(os.path.join(ROOT, v)))["frames"] for k, v in POSE.items()}
    news = new_samples(x6, x7)
    hidden = hidden_reacquired(poses, cache_dir) if cache_dir else None
    seeds = {m: seed_samples(poses[m]) for m in "DE"}
    first = poses["A"]
    needed = set()
    for m in "ABC":
        needed |= {first[s]["i"] for s in news[m]}
        if hidden:
            needed |= {first[s]["i"] for s, _, _ in hidden[m]["hidden"]}
    needed |= {c["frame"] for c in x7["conflicts"]}
    for m in "DE":
        needed |= {first[s]["i"] for s in seeds[m]}
    print(f"reading {len(needed)} frames", flush=True)
    frames = r35.read_frames(needed)
    pages = {}
    for m in "ABC":
        cur = smap(x7["gapDecisions"][m])
        tl = [tile(frames[cur[s]["frame"]], poses, s, cur[s]["xyxy"], m,
                   f"{m} s{s} t{cur[s]['t']:.2f} {cur[s]['source'][:5]} b{cur[s]['box']}") for s in news[m]]
        pages[f"new-{m}"] = write_pages(tl, f"new-{m}")
        if hidden and hidden[m]["hidden"]:
            tl = [tile(frames[first[s]["i"]], poses, s, first[s]["boxes"][k][:4], m,
                       f"{m} s{s} t{first[s]['t']:.2f} HIDDEN reacq b{k} cloth{d}") for s, k, d in hidden[m]["hidden"]]
            pages[f"hidden-{m}"] = write_pages(tl, f"hidden-{m}")
    tl = []
    for c in x7["conflicts"]:
        s = c["sample"]
        mem = "/".join(f"{k}:{v['source'][:5]}" for k, v in c["members"].items())
        k = next(iter(c["members"].values()))["box"]
        tl.append(tile(frames[c["frame"]], poses, s, first[s]["boxes"][k][:4], "-",
                       f"s{s} t{c['t']:.2f} b{k} {mem}", show_all=True))
    pages["conflicts"] = write_pages(tl, "conflict", per_row=3, rows=2)
    for m in "DE":
        fr = poses[m]
        tl = [tile(frames[fr[s]["i"]], poses, s, fr[s]["boxes"][fr[s]["pick"]][:4], m,
                   f"{m} seed s{s} t{fr[s]['t']:.1f} tracker b{fr[s]['pick']}") for s in seeds[m]]
        pages[f"seed-{m}"] = write_pages(tl, f"seed-{m}")
    info = {"pages": pages, "newSamples": news, "seedSamples": seeds,
            "hidden": hidden}
    json.dump(info, open(os.path.join(SHEET_DIR, "pages.json"), "w"), indent=1)
    print(json.dumps({k: len(v) for k, v in pages.items()}), flush=True)
    if hidden:
        print(json.dumps(hidden), flush=True)


def zoom(x7, spec):
    """--zoom M:s1,s2,...  close-up pages (decision box red, other frozen picks coloured, 3x box context)."""
    m, ss = spec.split(":")
    ss = [int(v) for v in ss.split(",")]
    os.makedirs(SHEET_DIR, exist_ok=True)
    poses = {k: json.load(open(os.path.join(ROOT, v)))["frames"] for k, v in POSE.items()}
    cur = smap(x7["gapDecisions"][m]) if m in "ABCDE" else {}
    first = poses["A"]
    frames = r35.read_frames({first[s]["i"] for s in ss})
    tiles = []
    for s in ss:
        img = frames[first[s]["i"]].copy()
        box = cur[s]["xyxy"] if s in cur else None
        for k, fr in poses.items():
            f = fr[s]
            if f.get("pick") is not None and f.get("ax") is not None:
                b = f["boxes"][f["pick"]]
                cv2.rectangle(img, (int(b[0]) + 6, int(b[1]) + 6), (int(b[2]) - 6, int(b[3]) - 6), COLORS[k], 3)
                cv2.putText(img, k, (int(b[0]) + 10, int(b[1]) + 50), cv2.FONT_HERSHEY_SIMPLEX, 1.6, COLORS[k], 4)
        if box is not None:
            cv2.rectangle(img, (int(box[0]), int(box[1])), (int(box[2]), int(box[3])), (0, 0, 255), 4)
            cx, bw = (box[0] + box[2]) / 2, box[2] - box[0]
        else:
            cx, bw = img.shape[1] / 2, img.shape[1] / 3
        w = max(3 * bw, 900)
        x0, x1 = int(max(0, cx - w / 2)), int(min(img.shape[1], cx + w / 2))
        crop = img[:, x0:x1]
        t = cv2.resize(crop, (int(720 * crop.shape[1] / crop.shape[0]), 720), interpolation=cv2.INTER_AREA)
        t = cv2.copyMakeBorder(t, 0, 0, 0, max(0, 900 - t.shape[1]), cv2.BORDER_CONSTANT)[:, :900]
        lab = f"{m} s{s} t{first[s]['t']:.2f} " + (f"{cur[s]['source']} b{cur[s]['box']}" if s in cur else "no gap box")
        cv2.rectangle(t, (0, 0), (900, 30), (0, 0, 0), -1)
        cv2.putText(t, lab, (4, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        tiles.append(t)
    names = write_pages(tiles, f"zoom-{m}-s{ss[0]}-{ss[-1]}", per_row=2, rows=2)
    print(names)


def report_diff():
    out = {}
    for m, (p6, p7) in REPORTS.items():
        a, b = json.load(open(os.path.join(ROOT, p6)))["track"], json.load(open(os.path.join(ROOT, p7)))["track"]
        out[m] = {k: [a.get(k), b.get(k)] for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)}
        out[m]["repicked_v37"] = b.get("repicked")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--zoom", action="append", default=[], help="M:s1,s2,... close-up pages")
    ap.add_argument("--cache-dir", help="appearance/ReID pickles written by check_fancam_exclusivity --cache-dir")
    args = ap.parse_args()
    x6, x7 = json.load(open(EXCL36)), json.load(open(EXCL37))
    if args.render:
        render(x6, x7, args.cache_dir)
        return 0
    if args.zoom:
        for z in args.zoom:
            zoom(x7, z)
        return 0

    news = new_samples(x6, x7)
    pages = json.load(open(os.path.join(SHEET_DIR, "pages.json")))
    result = {"reviewer": "03 independent acceptance (Claude subagent, v3.7 limit review)", "date": "2026-12-18",
              "inputs": {"v36": os.path.relpath(EXCL36, ROOT), "v37": os.path.relpath(EXCL37, ROOT)},
              "renderV3Sha256": {"v36": x6.get("renderV3Sha256"), "v37": x7.get("renderV3Sha256")},
              "sourceSha256": VIDEO_SHA, "pages": pages["pages"], "reportDiff": report_diff(),
              "repicks": x7["repicks"], "reportMismatches": x7["reportMismatches"],
              "newSamples": {m: news[m] for m in "ABC"}, "perSample": {}, "summary": {},
              "hiddenReacquired": {}, "conflicts": [], "seedCheck": {}, "codeReview": CODE_REVIEW}
    for m in "ABC":
        cur = smap(x7["gapDecisions"][m])
        rows, sm = [], {"new": len(news[m]), "correct": 0, "wrong": 0, "mixed": 0, "notVisible": 0, "unviewed": 0}
        for s in news[m]:
            v, note = EXCEPTIONS.get((m, s), ("correct" if REVIEWED_ALL_NEW else "unviewed", ""))
            key = {"not-visible": "notVisible"}.get(v, v)
            sm[key] += 1
            rows.append({"sample": s, "t": cur[s]["t"], "source": cur[s]["source"], "box": cur[s]["box"],
                         "verdict": v, "note": note})
        result["perSample"][m] = rows
        result["summary"][m] = sm
    hid = pages.get("hidden") or {}
    for m in "ABC":
        if m in hid:
            result["hiddenReacquired"][m] = {"limit": hid[m]["limit"], "samples": [
                {"sample": s, "box": k, "clothingDist": d,
                 "verdict": HIDDEN_VERDICTS.get((m, s), ("unviewed", ""))[0],
                 "note": HIDDEN_VERDICTS.get((m, s), ("", ""))[1]} for s, k, d in hid[m]["hidden"]]}
    v36 = {m: set(smap(x6["gapDecisions"][m])) for m in "ABC"}
    conflicts_ok = True
    for c in x7["conflicts"]:
        s = c["sample"]
        abc = [k for k in c["members"] if k in "ABC"][0]
        r = CONFLICTS.get(s, {"boxIs": "unviewed", "abcVerdict": "unviewed", "wrongMember": "unviewed", "note": ""})
        entry = dict(sample=s, t=c["t"], members=c["members"], abcMember=abc, abcSideNewInV37=s not in v36[abc], **r)
        result["conflicts"].append(entry)
        # A/B/C side must be the target (correct, or mixed = target physically in the box) when new in v3.7;
        # sides already in v3.6 were accepted there and are reported, not re-gated.
        if s not in v36[abc] and not r["abcVerdict"].startswith(("correct", "mixed")):
            conflicts_ok = False
    for m in "DE":
        ss = pages["seedSamples"][m]
        rows = [{"sample": s, "verdict": SEEDS[m].get(s, ("correct", ""))[0], "note": SEEDS[m].get(s, ("", ""))[1]}
                for s in ss]
        result["seedCheck"][m] = {"checked": len(ss), "correct": sum(r["verdict"] == "correct" for r in rows),
                                  "samples": rows, "note": SEED_NOTES[m]}
    wrong = sum(result["summary"][m]["wrong"] for m in "ABC")
    unviewed = sum(result["summary"][m]["unviewed"] for m in "ABC")
    for m in "ABC":
        sm = result["summary"][m]
        bad_conf = [c["sample"] for c in result["conflicts"] if c["abcMember"] == m and c["abcSideNewInV37"]
                    and not c["abcVerdict"].startswith(("correct", "mixed"))]
        sm["identityPass"] = sm["wrong"] == 0 and sm["unviewed"] == 0 and not bad_conf
        sm["mixedSamples"] = [r["sample"] for r in result["perSample"][m] if r["verdict"] == "mixed"]
    result["conflictsResolvedABCcorrect"] = conflicts_ok
    result["identityPass"] = wrong == 0 and unviewed == 0 and conflicts_ok
    json.dump(result, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(json.dumps({"summary": result["summary"], "conflictsOk": conflicts_ok,
                      "identityPass": result["identityPass"]}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
