# Accuracy-First Candidate Sampling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prevent fast K-pop choreography from fragmenting five members into eight candidate identities by running the candidate Re-ID pass at 5 fps while retaining the existing 1 fps target-pose cost control.

**Architecture:** `AnalysisWorker` receives independent candidate and target frame strides. The local runner forwards both values to the worker CLI. The local Demo derives a candidate stride of 6 whenever its target stride is 30. No association threshold, candidate cap, API, result package, face processing, or cloud component changes.

**Tech Stack:** Python 3.11, RTMDet-m, OpenVINO 0277, RTMPose WholeBody, FastAPI, pytest.

## Global Constraints

- Local CPU only; no new model, cloud/API/account, face biometric template, or result-v1 schema change.
- Candidate stride is exactly 6 and target stride remains exactly 30 for the local accuracy acceptance path.
- The five-member count is an acceptance-test baseline only, never a production constant.
- Candidate polling may run for up to 600 seconds; source/result/embedding files remain ignored and temporary.

### Task 1: Decouple candidate sampling from target pose sampling

**Files:**
- Modify: `backend/workers/analysis/stage_lab_analysis/worker.py`
- Modify: `backend/workers/analysis/stage_lab_analysis/worker_cli.py`
- Modify: `backend/api/app/adapters/analysis/local_analysis_runner.py`
- Test: `backend/workers/analysis/tests/test_worker_detection.py`
- Test: `backend/tests/unit/test_local_analysis_runner.py`

**Interfaces:**
- `AnalysisWorker(..., frame_stride=30, candidate_frame_stride=6)` uses the latter only from `detect_candidates`.
- Worker CLI accepts `--candidate-frame-stride`; local runner passes it for both detect and target processes.

- [ ] **Step 1:** Add RED tests proving candidate detection calls its reader at 6 while target analysis calls it at 30, and proving the runner command includes both strides.
- [ ] **Step 2:** Run the selected tests and observe failure because no independent candidate stride exists.
- [ ] **Step 3:** Implement only the new argument/data flow, validate positive integer values, and retain old `frame_stride` behavior when no explicit candidate stride is supplied.
- [ ] **Step 4:** Run worker/runner focused tests, `verify-local-ai.sh`, and `verify-backend.sh`.

### Task 2: Re-run unchanged private five-member acceptance

**Files:**
- Modify: `backend/tests/smoke/test_local_ai_real_chain.py`
- Modify: `docs/PROJECT_STATUS.md`
- Modify: `docs/KNOWN_ISSUES.md`

- [ ] **Step 1:** Change only the candidate polling bound from 420 to 600 seconds; preserve the exact `candidateClusterCount == 5` assertion.
- [ ] **Step 2:** Run the opt-in private source with candidate stride 6 and target stride 30; record aggregates only.
- [ ] **Step 3:** Only on a passing real gate, run local-AI, backend and iPhone 17 Pro Max iOS gates; otherwise preserve the failure and stop.
