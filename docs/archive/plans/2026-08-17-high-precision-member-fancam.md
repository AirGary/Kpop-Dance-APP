# High-Precision Member Fancam Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add local, appearance-aware identity tracking and a stable full-body member Fancam while preserving current API/result contracts.

**Architecture:** A checked Apache-2.0 OpenVINO `person-reidentification-retail-0277` model produces job-local whole-body embeddings.  An appearance-aware tracker and global identity clusterer use those vectors with motion and pose evidence.  WholeBody landmarks refine pose and a deterministic crop planner preserves vertical full-body framing.

**Tech Stack:** Python 3.11, PyTorch 2.13, OpenMMLab/MMPose, OpenCV, RTMDet-m, OpenVINO 0277 Re-ID, SwiftUI, XCTest/Swift Testing, pytest.

## Global Constraints

- Local CPU only; no cloud GPU, account, new remote API, or `result-v1.zip` schema change.
- Model source URL, SHA-256, license evidence, provenance and runtime probe must be validated before use.
- No biometric face-identity embedding, face gallery or persistent face template.
- Preserve private job-scoped crops and the existing low-confidence confirmation API.
- Use `rtk` for all shell commands; update `docs/PROJECT_STATUS.md` and `docs/KNOWN_ISSUES.md` with actual evidence.

---

### Task 1: Verified Apache-2.0 Re-ID embedding adapter

**Files:**
- Create: `backend/workers/analysis/stage_lab_analysis/reid.py`
- Modify: `backend/workers/analysis/model-manifest.json`
- Modify: `scripts/bootstrap-local-ai.sh`
- Modify: `backend/workers/analysis/stage_lab_analysis/runtime_probe.py`
- Test: `backend/workers/analysis/tests/test_reid.py`

**Interfaces:**
- Produces `PersonEmbedding(values: tuple[float, ...], quality: float)` and `OpenVINOReIDEmbedder.embed(frame, box) -> PersonEmbedding | None`.
- Consumes normalized `NormalizedBox`; returns L2-normalized vectors only.

- [ ] **Step 1: Write failing adapter tests** for invalid crops, normalized vectors, deterministic cosine similarity and model-hash refusal.
- [ ] **Step 2: Run** `pytest backend/workers/analysis/tests/test_reid.py -q`; expect missing-module failures.
- [ ] **Step 3: Implement** crop validation, quality gate, verified OpenVINO inference and cosine helper; add exact pinned 0277 XML/BIN metadata and bootstrap verification.
- [ ] **Step 4: Run** the focused suite and `./scripts/verify-local-ai.sh`; expect all tests green and a real CPU model probe.

### Task 2: Appearance-aware association and identity clustering

**Files:**
- Modify: `backend/workers/analysis/stage_lab_analysis/tracking.py`
- Modify: `backend/workers/analysis/stage_lab_analysis/identity.py`
- Modify: `backend/workers/analysis/stage_lab_analysis/worker.py`
- Test: `backend/workers/analysis/tests/test_tracking.py`
- Test: `backend/workers/analysis/tests/test_identity.py`
- Test: `backend/workers/analysis/tests/test_worker.py`

**Interfaces:**
- `TrackSample` gains optional job-local embedding/quality.
- `AppearanceAwarePersonTracker.update(detections, embeddings)` returns `Track` objects compatible with `CandidateExtractor`.
- `TrackDescriptor` gains pooled embedding and quality; `ConservativeIdentityClusterer` uses the policy from the design spec.

- [ ] **Step 1: Write failing tests** for two crossing dancers with similar boxes but different embeddings, a short occlusion automatic recovery, and an ambiguous pair requiring confirmation.
- [ ] **Step 2: Run** the selected pytest node IDs; expect the IoU-only tracker to swap/split identities.
- [ ] **Step 3: Implement** deterministic motion gating, cosine-based association, quality-weighted gallery pooling and global compatible-fragment scoring without changing serialized candidate IDs or private artifact paths.
- [ ] **Step 4: Run** worker-focused pytest and `./scripts/verify-local-ai.sh`; expect all green.

### Task 3: WholeBody pose and full-body Fancam composition

**Files:**
- Modify: `backend/workers/analysis/model-manifest.json`
- Modify: `backend/workers/analysis/stage_lab_analysis/pose.py`
- Modify: `backend/workers/analysis/stage_lab_analysis/worker_cli.py`
- Modify: `kpop/Domain/Practice/PortraitFollowGeometry.swift`
- Test: `backend/workers/analysis/tests/test_pose.py`
- Test: `kpopTests/PortraitFollowGeometryTests.swift`

**Interfaces:**
- `RTMPoseEstimator` maps the selected WholeBody checkpoint’s named landmarks into existing `PoseFrame` keypoints.
- `MemberFancamPlan.fullBodyCrop(for:)` receives a pose/box and returns a clamped portrait crop with head/ankle margins.

**Pinned model decision:** replace the active Body8 pose entry with Apache-2.0
OpenMMLab RTMPose-m COCO-WholeBody, version
`rtmpose-m_simcc-coco-wholebody_pt-aic-coco_270e-256x192-cd5e845c_20230123`.
Use its v1.3.2 package config
`wholebody_2d_keypoint/rtmpose/coco-wholebody/rtmpose-m_8xb64-270e_coco-wholebody-256x192.py`
(`eb90c8d0816330b27f42740249d5c8210885d4b3086649828529036434377aa7`)
and checkpoint SHA-256
`3da02694cd6479d3b333ff42ebd0723f96bfa06adac1db1e2e815ed2e9e1b02d`.
The current pinned MMPose 1.3.2 package has been CPU-smoke-tested with this
pair under `trusted_checkpoint_loading`, yielding `(1, 133, 2)` keypoints;
do not upgrade or downgrade OpenMMLab dependencies in this task.

- [ ] **Step 1: Write failing tests** for WholeBody keypoint naming and crop preservation of confident head/ankles during lateral motion.
- [ ] **Step 2: Run** focused Python and Swift tests; expect missing landmark/crop behavior.
- [ ] **Step 3: Implement** verified WholeBody model selection, landmark mapping, crop smoothing and last-confident-crop fallback.
- [ ] **Step 4: Run** `./scripts/verify-local-ai.sh` and the focused iOS test class; expect green.

### Task 4: Real five-member evaluation and Simulator handoff

**Files:**
- Modify: `backend/tests/smoke/test_local_ai_real_chain.py`
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/KNOWN_ISSUES.md`

**Interfaces:**
- Produces private job artifacts recording cluster count, decisions, selected-member coverage and crop coverage; no public biometric data.

- [ ] **Step 1: Add an opt-in real-video acceptance assertion** that records the five-member baseline, durable-cluster count, decisions and selected member coverage without embedding raw media into pytest output.
- [ ] **Step 2: Run** the real chain with the supplied local source and record elapsed time, cluster count, confirmations and result state.
- [ ] **Step 3: Run** `./scripts/verify-backend.sh`, `./scripts/verify-local-ai.sh`, `IOS_DESTINATION='platform=iOS Simulator,name=iPhone 17 Pro Max,OS=26.5' ./scripts/verify-ios.sh`, and `git diff --check`.
- [ ] **Step 4: Start/health-check** `./scripts/run-local-ai-demo.sh` before installing the Debug App on the named Simulator; have the user complete visual Fancam and identity-confirmation review.
- [ ] **Step 5: Update** status/issues with only measured output, then prepare a narrowly scoped commit after all relevant gates pass.
