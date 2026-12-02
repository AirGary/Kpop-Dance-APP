# Conservative Fragment Recovery Design

> **失败实验记录。** 严格短遮挡 dormant Re-ID 重连的自动门禁通过，但同一真实五人基准仍得到八个候选，未改善验收结果。保留其测试与诊断证据；不再作为当前技术路线。后续从 macOS 组件基准重新选型，见 `docs/PRODUCT_DESIGN.md`。

## Decision

On 2026-08-18 the user selected the accuracy-first recovery path after the
private five-member acceptance source produced eight published candidates from
47 one-fragment identity clusters. The system must improve cross-fragment
association without lowering identity-cluster automatic-merge thresholds,
hard-coding a group size, adding face processing, changing public APIs, or
retaining private media or raw Re-ID vectors.

## Scope

The candidate pass samples every six source frames and the target pose pass
every 30 source frames. Only the candidate tracker will retain a short-lived,
appearance-qualified dormant track after a detection gap, then reconnect it
only when the returning detection has a usable OpenVINO full-body embedding,
passes an explicit high Re-ID similarity threshold, and wins by a fixed margin
over every other dormant track. Non-qualifying cases remain new fragments.

The identity clusterer retains its current automatic threshold (`0.82` with
valid Re-ID, `0.93` without pose) and confirmation floor (`0.68`). This work
does not lower those values. A candidate cannot be silently locked across an
ambiguous gap: an ambiguous dormant-track match is not reconnected, and the
existing sparse-target confirmation flow remains the only way to admit a
low-confidence fragment after a user selects a dancer.

## Data flow

`RTMDet-m detection -> candidate-pass active tracks -> dormant gallery -> strict Re-ID
reconnect or new track -> fragments -> existing conservative identity
clusterer -> candidates`.

Dormant tracks are held in memory only for the candidate Worker run. The
gallery is explicitly disabled for target-pose analysis, uses the existing
runtime embedding objects, and is discarded when the
process ends. It is never serialized to public candidates, confirmation API
payloads, or `result-v1.zip`. Existing private descriptor artifacts remain
subject to their current job-local cleanup rules.

## Safety rules

- A dormant reconnect requires usable embeddings on both sides, cosine
  similarity at least `0.90`, and a lead of at least `0.08` over every other
  eligible dormant track.
- Dormant candidates expire after `3.0` seconds in the 5 fps candidate pass.
- Tracks without an eligible Re-ID match preserve the prior lifecycle: missed
  frames end the active track and the next detection begins a new fragment.
- No candidate count, source-specific rule, background filter, or cluster
  publication cap is used as an identity decision.
- The real five-member `candidateClusterCount == 5` assertion remains
  unchanged and is the acceptance gate.

## Verification

Unit tests must first reproduce a short occlusion where appearance-qualified
same-member reappearance reconnects to the original track, an ambiguous
competing dormant gallery creates a new track, and a missing/low-quality
embedding preserves legacy behaviour. Existing identity confirmation tests
must continue to show that low-confidence sparse reassociation pauses for the
displayed target fragment. After code review and local gates, the opt-in
private real-chain test runs with candidate stride 6 and target stride 30.
Only if that test observes exactly five candidates may target, WholeBody,
Fancam crop, backend, and iPhone 17 Pro Max iOS 26.5 gates run.

## Rollback

Removing the dormant gallery restores the previous `max_missed_frames=2`
candidate behaviour. No persistent schema or migration is involved.
