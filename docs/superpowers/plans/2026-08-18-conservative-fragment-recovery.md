# Conservative Fragment Recovery Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Reduce candidate-track fragmentation through strict short-gap full-body Re-ID reconnects while preserving conservative identity decisions.

**Architecture:** Keep candidate tracks dormant for at most 3.0 seconds after ordinary expiry. Reconnect only with a 0.90 full-body Re-ID score and a 0.08 lead over every other dormant track; otherwise create a new fragment and leave downstream confirmation unchanged.

**Tech Stack:** Python 3.11, RTMDet-m, OpenVINO 0277, existing `AppearanceAwarePersonTracker`, pytest.

## Global Constraints

- Candidate stride stays 6; target stride stays 30.
- Do not lower identity thresholds 0.82/0.93/0.68, hard-code group size, add face processing/cloud/API/result-schema changes, or persist raw Re-ID vectors.
- A low-confidence reconnect must never auto-lock a dancer; ambiguous cases remain new fragments and use the existing target confirmation route when selected.
- Real source/artifacts remain ignored and aggregate-only; retain no media, frames, IDs, embeddings, screenshots, credentials, or tokens.

### Task 1: Strict dormant-track reconnect

**Files:**
- Modify: `backend/workers/analysis/stage_lab_analysis/tracking.py`
- Test: `backend/workers/analysis/tests/test_tracking.py`

**Interfaces:**
- `AppearanceAwarePersonTracker.update(detections, embeddings, *, allow_dormant_reid=False)` preserves existing callers; only `AnalysisWorker.detect_candidates` passes `True`.
- Add private dormant-track selection that returns one eligible track only when score >= 0.90 and its lead >= 0.08.

- [ ] **Step 1: Write failing tests**

```python
def test_reconnects_a_short_occlusion_only_with_an_unambiguous_high_quality_embedding():
    tracker = AppearanceAwarePersonTracker(max_missed_frames=0)
    tracker.update((detection(0.0, 0.2),), (embedding(1.0),))
    tracker.update((), ())
    tracks = tracker.update((detection(1.0, 0.7),), (embedding(1.0),))
    assert [track.track_id for track in tracks] == [1]

def test_ambiguous_dormant_embeddings_start_a_new_track():
    # two dormant tracks score within 0.08 of the returning detection
    assert [track.track_id for track in tracks] == [3]
```

- [ ] **Step 2: Run the two tests and observe the original tracker either expires the first track or reconnects without the required ambiguity rule.**

Run: `backend/.venv/bin/python -m pytest backend/workers/analysis/tests/test_tracking.py -q`

- [ ] **Step 3: Implement the private dormant gallery and strict selection.**

```python
if similarity < 0.90 or similarity - next_best < 0.08:
    return None
if detection.time_seconds - track.last_sample.time_seconds > 3.0:
    return None
```

Move a normally expired eligible track into the private gallery only when
`allow_dormant_reid=True`; restore it only after this predicate. Purge expired
entries on every update. Keep non-Re-ID and target-pose lifecycle unchanged.

- [ ] **Step 4: Run focused tests and full Worker gate.**

Run: `./scripts/verify-local-ai.sh`
Expected: exit 0, with CPU detector/pose/Re-ID probes ready.

### Task 2: Real acceptance and downstream gates

**Files:**
- Modify: `backend/tests/smoke/test_local_ai_real_chain.py` only if a missing aggregate assertion is required.
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/KNOWN_ISSUES.md`

- [ ] **Step 1: Run the unchanged private real-chain gate.**

Run: `STAGE_LAB_ACCEPTANCE_VIDEO=<ignored-source> LOCAL_AI_CANDIDATE_FRAME_STRIDE=6 LOCAL_AI_FRAME_STRIDE=30 backend/.venv/bin/python -m pytest backend/tests/smoke/test_local_ai_real_chain.py::test_real_video_upload_candidates_restart_and_target_selection -q -s`

Expected: exact `candidateClusterCount == 5`; aggregate-only evidence.

- [ ] **Step 2: If and only if Step 1 passes, run full gates.**

Run: `./scripts/verify-local-ai.sh`, `./scripts/verify-backend.sh`, and `./scripts/verify-ios.sh` on iPhone 17 Pro Max iOS 26.5.

- [ ] **Step 3: Record only actual results.**

On failure, leave the issue blocked with aggregate evidence and do not claim target, crop, backend, or iOS success. On success, record the exact results and set the task to awaiting user acceptance.
