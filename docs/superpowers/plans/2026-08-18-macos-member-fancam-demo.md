# macOS Member Fancam Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove on macOS, using a direct high-resolution source video, that a selected member can be tracked safely and rendered as a stable full-body 9:16 Fancam before any iOS adaptation.

**Architecture:** Build an App-independent benchmark CLI around the existing detector, Re-ID embedder and WholeBody pose estimator. It produces aggregate metrics and ignored private artifacts. A versioned local ground-truth file labels selected key scenes. Candidate tracking components are benchmarked one at a time; only a combination that passes identity gates feeds the Fancam renderer.

**Tech Stack:** Python 3.11, FFmpeg/FFprobe 8.1.2, RTMDet-m, OpenVINO person-reidentification-retail-0277, RTMPose-m COCO-WholeBody, pytest, macOS CPU.

## Global Constraints

- Stage 1 is macOS-only: no iOS, FastAPI, cloud, 720p proxy, mobile deployment, account or cost work.
- Read the supplied high-resolution source directly. Private source media, frames, crops, embeddings, rendered MP4s, labels containing identities, hashes, absolute paths, credentials and tokens remain ignored and outside Git.
- Preserve current Apache-2.0 model supply-chain gate. Any candidate model/code requires license, provenance, immutable hash, CPU probe and separate approval before installation.
- Do not use a group-size production constant. The five-member assertion is a source-specific acceptance metric only.
- No face embedding, enrolment, persistence or upload in Stage 1. Face use requires a separately approved privacy/legal task.
- No automatic identity merge may be introduced merely to make a count pass. Ambiguous evidence must remain unassigned or require a user confirmation in the eventual demo.
- Existing App/Worker files are dirty. Stage 1 work must be isolated under `backend/workers/analysis/stage_lab_analysis/fancam_demo/` and its tests; do not overwrite unrelated work.

---

### Task 1: Native-source benchmark contract and baseline runner

**Files:**
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/__init__.py`
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/benchmark.py`
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/benchmark_cli.py`
- Create: `backend/workers/analysis/tests/test_fancam_benchmark.py`
- Modify: `docs/PRODUCT_DESIGN.md`
- Modify: `docs/PROJECT_STATUS.md`

**Interfaces:**
- `BenchmarkSample(timestamp_seconds: float, detected_people: int, usable_embeddings: int, elapsed_seconds: float)` is immutable and validates finite non-negative values.
- `BenchmarkReport(samples: tuple[BenchmarkSample, ...])` exposes aggregate-only `to_json()` fields: sample count, detection-count histogram, embedding-count histogram, total elapsed seconds and frames per second.
- `run_native_benchmark(source: Path, timestamps: tuple[float, ...], detector, embedder) -> BenchmarkReport` reads the supplied source directly with OpenCV and never writes frame/crop/embedding data.
- CLI: `python -m stage_lab_analysis.fancam_demo.benchmark_cli --source <ignored-source> --timestamps 0,15,30` prints a single aggregate JSON object.

- [ ] **Step 1: Write RED tests for immutable metric validation and aggregate-only serialization.**

```python
def test_benchmark_report_never_serializes_embeddings_or_paths() -> None:
    report = BenchmarkReport((BenchmarkSample(0.0, 5, 5, 0.2),))
    assert report.to_json() == {
        "sampleCount": 1,
        "detectedPeopleHistogram": {"5": 1},
        "usableEmbeddingHistogram": {"5": 1},
        "elapsedSeconds": 0.2,
        "framesPerSecond": 5.0,
    }

def test_benchmark_sample_rejects_negative_values() -> None:
    with pytest.raises(ValueError):
        BenchmarkSample(-1.0, 5, 5, 0.1)
```

- [ ] **Step 2: Run the selected test and observe import/attribute failure.**

Run: `./.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_fancam_benchmark.py -q`

Expected: FAIL because the benchmark module does not exist.

- [ ] **Step 3: Implement the contract and direct-source runner.**

The runner must open the exact `source` passed by the CLI, seek each requested timestamp, run the injected detector and embedder, discard frame/box/embedding objects after each sample, and return aggregate counts only. It must reject unreadable sources and unsuccessful seeks without printing a source path.

- [ ] **Step 4: Add a synthetic injected-detector runner test and run focused tests.**

```python
def test_native_runner_aggregates_injected_detector_results(tmp_path: Path) -> None:
    report = run_native_benchmark(tmp_path / "video.mp4", (0.0,), detector, embedder, reader=reader)
    assert report.to_json()["detectedPeopleHistogram"] == {"5": 1}
```

Run: `./.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_fancam_benchmark.py -q`

Expected: PASS.

- [ ] **Step 5: Execute the current direct-high-resolution baseline once.**

Run: `./.local-ai/venv/bin/python -m stage_lab_analysis.fancam_demo.benchmark_cli --source <ignored-source> --timestamps 0,15,30,45,60,75,90,105,120,135,150,165`

Record only the aggregate JSON in `docs/PROJECT_STATUS.md`; do not record the source path, raw vectors or images.

### Task 2: Local key-scene truth and evaluator

**Files:**
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/truth.py`
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/evaluate.py`
- Create: `backend/workers/analysis/tests/test_fancam_truth.py`
- Create: `docs/fancam-demo-ground-truth.template.json`
- Modify: `.gitignore`
- Modify: `docs/PRODUCT_DESIGN.md`

**Interfaces:**
- `GroundTruthScene(timestamp_seconds: float, visible_member_ids: tuple[str, ...])` validates unique non-empty opaque IDs.
- `GroundTruthSet(scenes: tuple[GroundTruthScene, ...])` accepts 30–50 scenes and is loaded only from an ignored local file matching the tracked template schema.
- `EvaluationResult(detection_recall: float, identity_accuracy: float | None, id_switches: int, false_locks: int, confirmation_requests: int)` validates `[0,1]` scores and non-negative counts.
- `evaluate_membership(truth: GroundTruthSet, observations: tuple[SceneObservation, ...]) -> EvaluationResult` calculates metrics without serializing labels or observations.

- [ ] **Step 1: Write RED tests for duplicate IDs, missing scene observations, recall and false-lock calculation.**

```python
def test_evaluator_counts_wrong_identity_as_a_false_lock() -> None:
    result = evaluate_membership(truth_with_member("m1"), observation_for("m2"))
    assert result.false_locks == 1
    assert result.identity_accuracy == 0.0
```

- [ ] **Step 2: Run the test and observe missing evaluator failure.**

Run: `./.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_fancam_truth.py -q`

- [ ] **Step 3: Implement schema validation and metrics.**

The tracked template contains only timestamp and anonymous member-ID fields, no source path or images. Add `.gitignore` for `docs/fancam-demo-ground-truth.local.json`; the user creates the local 30–50 scene annotation from the template.

- [ ] **Step 4: Run focused tests and document the annotation protocol.**

Run: `./.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_fancam_truth.py -q`

Expected: PASS. Document exact scene categories: full formation, crossing, occlusion, back-facing, rapid movement and distant framing.

### Task 3: Component benchmark harness and selection gate

**Files:**
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/components.py`
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/selection.py`
- Create: `backend/workers/analysis/tests/test_fancam_components.py`
- Create: `docs/fancam-demo-component-scorecard.md`
- Modify: `docs/PRODUCT_DESIGN.md`
- Modify: `docs/KNOWN_ISSUES.md`

**Interfaces:**
- `ComponentCandidate(name: str, version: str, license_id: str, cpu_probe: Callable[[], bool], run: Callable[..., tuple[SceneObservation, ...]])` rejects empty names/versions/licenses.
- `ComponentScore(candidate: ComponentCandidate, result: EvaluationResult, elapsed_seconds: float)` is aggregate-only.
- `select_candidate(scores: tuple[ComponentScore, ...]) -> ComponentScore | None` returns a candidate only when `false_locks == 0`, identity accuracy is at least `0.95`, detection recall is at least `0.95`, and it has no more than one confirmation request per labelled minute. It returns `None` rather than selecting a lower-scoring unsafe candidate.

- [ ] **Step 1: Write RED tests for safe selection and unsafe tie rejection.**

```python
def test_selection_rejects_a_faster_candidate_that_has_a_false_lock() -> None:
    assert select_candidate((fast_but_wrong, safe_candidate)) == safe_candidate

def test_selection_returns_none_when_no_candidate_meets_identity_gate() -> None:
    assert select_candidate((unsafe_candidate,)) is None
```

- [ ] **Step 2: Run tests and observe missing selection failure.**

Run: `./.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_fancam_components.py -q`

- [ ] **Step 3: Implement candidate registration and selection.**

Register the current RTMDet-m + 0277 + existing tracker baseline first. Do not download or enable another model in this task. The scorecard must record candidate provenance, license, CPU status and aggregate metrics; no component may be selected without a passing supply-chain review.

- [ ] **Step 4: Run the baseline against the local truth and update the scorecard.**

Run: `./.local-ai/venv/bin/python -m stage_lab_analysis.fancam_demo.benchmark_cli --source <ignored-source> --ground-truth docs/fancam-demo-ground-truth.local.json --candidate current-baseline`

Expected: a scorecard row or an explicit `no_safe_candidate` result. If no candidate passes, record this fact and stop before installing/replacing a component; the next component requires a separate approved supply-chain task.

### Task 4: Safe member Fancam composition and renderer

**Files:**
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/follow.py`
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/render.py`
- Create: `backend/workers/analysis/stage_lab_analysis/fancam_demo/demo_cli.py`
- Create: `backend/workers/analysis/tests/test_fancam_follow.py`
- Create: `backend/workers/analysis/tests/test_fancam_render.py`
- Modify: `docs/PRODUCT_DESIGN.md`

**Interfaces:**
- `MemberFrame(timestamp_seconds: float, member_id: str | None, box: NormalizedBox | None, head: Point | None, left_ankle: Point | None, right_ankle: Point | None, confidence: float)`.
- `build_member_fancam_track(frames: tuple[MemberFrame, ...], source_aspect_ratio: float) -> tuple[FancamCrop, ...]` returns a clamped 9:16 crop for a confident target; it returns a full-frame crop when the identity/body evidence is insufficient.
- `render_member_fancam(source: Path, crops: tuple[FancamCrop, ...], destination: Path) -> None` invokes FFmpeg through an argument list, writes only an ignored destination and refuses an existing non-empty destination.

- [ ] **Step 1: Write RED geometry and safety tests.**

```python
def test_track_uses_head_and_both_ankles_for_a_full_body_crop() -> None:
    assert build_member_fancam_track((confident_frame,), 16 / 9)[0].is_full_frame is False

def test_low_confidence_never_uses_another_members_box() -> None:
    assert build_member_fancam_track((ambiguous_frame,), 16 / 9)[0].is_full_frame is True
```

- [ ] **Step 2: Run tests and observe missing follow/renderer failures.**

Run: `./.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_fancam_follow.py backend/workers/analysis/tests/test_fancam_render.py -q`

- [ ] **Step 3: Implement full-body crops, interpolation and renderer.**

Use only selected-member frames from the Task 3 winning candidate. Preserve 9:16, source bounds, head/ankle margins and a maximum one-second last-confident reuse; after that emit full-frame fallback. Never substitute a competing member. Rendering uses direct high-resolution source and a temporary FFmpeg filter/metadata file outside Git.

- [ ] **Step 4: Run unit tests, then a real ignored-source render only after a component passes Task 3.**

Run: `./.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_fancam_follow.py backend/workers/analysis/tests/test_fancam_render.py -q`

Run: `./.local-ai/venv/bin/python -m stage_lab_analysis.fancam_demo.demo_cli --source <ignored-source> --member <local-member-id> --output <ignored-output.mp4>`

Expected: output is 9:16 and playable by FFprobe. If Task 3 has no safe candidate, do not render a falsely claimed member Fancam.

### Task 5: Stage 1 acceptance report and handoff decision

**Files:**
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/KNOWN_ISSUES.md`
- Modify: `docs/PRODUCT_DESIGN.md`

- [ ] **Step 1: Run all Stage 1 synthetic tests.**

Run: `./.local-ai/venv/bin/python -m pytest backend/workers/analysis/tests/test_fancam_benchmark.py backend/workers/analysis/tests/test_fancam_truth.py backend/workers/analysis/tests/test_fancam_components.py backend/workers/analysis/tests/test_fancam_follow.py backend/workers/analysis/tests/test_fancam_render.py -q`

- [ ] **Step 2: Run the selected component on the private real benchmark and inspect the ignored Fancam video manually.**

Record only aggregate detection/identity/ID-switch/confirmation/runtime/crop-coverage results and the human conclusion. Do not describe a passing Demo unless both automatic and visual gates pass.

- [ ] **Step 3: Record the exact Stage 1 outcome.**

If successful, mark Stage 1 `待用户验收`, name the selected components and record their provenance/metrics. If unsuccessful, leave Stage 1 `进行中`, preserve the measured blocker in `KNOWN_ISSUES`, and propose one next component investigation without changing iOS.

- [ ] **Step 4: Commit only isolated Stage 1 files after all applicable gates pass.**

Because the shared worktree is already dirty, stage only the exact files created or modified by the completed Task. Do not stage, revert, reset or commit unrelated backend/iOS/document changes.
