# High-Precision Member Fancam Identity Design

> **已验证但未达真实验收的技术基线。** 全身 9:16、低置信确认、无错误自动锁定和隐私边界继续有效；当前 `0277`、具体阈值和现有追踪组合作为基准候选，而非最终选型。后续由 macOS 组件基准决定，见 `docs/PRODUCT_DESIGN.md`。

## Goal

For a multi-member K-pop practice video, automatically preserve the selected
member's identity through crossings, short occlusions, turns and camera motion;
ask for confirmation only when the evidence is genuinely ambiguous.  The
rendered practice video remains a vertical, full-body member Fancam.

## User-confirmed product rule

- Prefer automatic, continuous tracking.
- Pause only below the configured identity-confidence gate.
- A track fragment is not a dancer.  Five durable identity clusters in a
  five-member source must not be displayed as eight candidates merely because
  tracking fragmented during choreography.
- Do not hard-code a group size.  The candidate list may contain extra people
  only when their accumulated identity evidence is durable; a caller can
  provide an expected-member-count prior in a later product task.

## Scope

The local CPU Demo adds Apache-2.0 OpenVINO `person-reidentification-retail-0277`
whole-person embeddings to the existing RTMDet-m detector, replaces IoU-only association with an appearance-aware
BoT-SORT-compatible tracker, upgrades pose to RTMPose WholeBody, and derives a
smoothed full-body 9:16 Fancam crop.  Existing private artifacts, the two-stage
API, confirmation workflow, and `result-v1.zip` schema remain compatible.

Face landmarks from WholeBody may be used for pose quality and frame quality;
this task does **not** add biometric face-recognition embeddings, face identity
enrolment, cloud processing, or persistent face templates.  Such a feature is
a separate privacy/legal decision.

## Design

1. Each accepted RTMDet person crop receives a normalized 0277 Re-ID embedding and
   an image-quality score.  Crops with invalid geometry, insufficient pixels,
   excessive blur or a failed model inference contribute no embedding.
2. The tracker first applies IoU/Kalman motion gating, then uses cosine distance
   between recent track embeddings and current detection embeddings.  It uses
   camera-motion compensation for global movement.  The implementation keeps
   the existing `Track` output boundary so downstream code does not depend on a
   third-party tracker package.
3. A fragment descriptor pools up to six quality-weighted OpenVINO 0277 embeddings plus
   the existing color/edge, motion and pose signals.  Global identity clustering
   considers all time-compatible fragments, rather than only the most recent
   cluster tail.  Strong matches merge automatically; only a narrow middle band
   creates the existing private-image confirmation.
4. Selecting a candidate creates an identity gallery from its reliable
   fragments.  Target analysis assigns each frame to that identity using Re-ID,
   tracker continuity and WholeBody quality.  A low-confidence gap pauses at a
   confirmation boundary; rejected identities are never silently used.
5. The Fancam compositor smooths the target full-body box with head/ankle
   landmarks, preserves a 9:16 crop, clamps to source bounds, adds head/foot
   safety margins, and falls back to the last confident full-body crop rather
   than jumping to another person.

## Confidence policy

- Auto merge/assignment: Re-ID cosine similarity at or above `0.82`, valid
  body quality, and no motion-gate conflict.
- Confirmation: score in `[0.68, 0.82)` or a candidate gallery disagreement.
- Reject: below `0.68`, invalid embedding, or incompatible temporal/motion
  evidence.
- Values are initial local-Demo defaults, calibrated against the supplied
  practice video and fixture tests; they must be recorded with test results,
  not presented as a universal model guarantee.

## Accuracy-first sampling decision

On 2026-08-17 the supplied five-member source failed the durable-candidate
gate at the prior local Demo stride of 30 (about 1 fps): it produced eight
candidates despite representative source frames containing five detected
people. The user confirmed an accuracy-first correction that accepts a longer
local analysis time. Candidate detection and Re-ID association therefore use
an independent stride of 6 (about 5 fps for the source), while target pose
analysis remains at stride 30. This preserves identity continuity through fast
crossings without weakening the motion or Re-ID confidence gates. The local
candidate wait bound increases to 600 seconds; a run that exceeds it is a
measured performance failure, not a reason to silently fall back to sparse
sampling.

## Acceptance criteria

1. Synthetic crossings and occlusions keep identities distinct and exercise
   automatic merge, confirmation, and reject paths.
2. The supplied five-member video produces five durable top-level member
   clusters after the Re-ID pass; any additional cluster must have an explicit
   artifact reason and cannot be silently treated as a member.
3. After selecting one member, target analysis resumes automatically through
   high-confidence crossings, only yielding `awaitingConfirmation` at the
   low-confidence gate.
4. WholeBody output contains the body/hand/face-landmark set required by the
   selected checkpoint and full-body crop frames retain head and both ankles
   where those landmarks are confident.
5. The existing local-AI, backend, and iOS gates remain green; the FastAPI
   service is health-checked before each Simulator run.  Manual simulator
   review remains distinct from automated acceptance.

## Risks and rollback

The OpenVINO 0277 checkpoint/data provenance and any new dependency must pass the existing
manifest, hash, license and local CPU runtime gates before activation.  Generic
Re-ID cannot reliably distinguish identical costumes in every lighting/camera
condition; the confirmation boundary is a safety mechanism, not a failure.
If the new tracker worsens ID stability or CPU time, configuration selects the
existing ByteTrack-compatible tracker and old RTMPose body checkpoint without
changing persisted job/result contracts.
