# Known Issues

## High-precision Fancam tracking fails the real five-member candidate baseline

- **Status:** blocked by measured local acceptance failure on 2026-08-18.
- **Impact:** the appearance-aware tracker does not hardcode a group size, but
  the supplied five-member practice source produced `8` durable top-level
  candidates in `88.99s` at the original CPU stride `30`, and again produced
  `8` candidates in `411.29s` with the approved accuracy-first candidate stride
  `6` and target stride `30`. A subsequent strict 3-second, high-confidence
  dormant-track Re-ID reconnect (`>=0.90`, lead `>=0.08`) was independently
  tested but the same acceptance still produced `8` candidates in `366.54s`;
  it therefore still
  presents fragmented/extra identities as dancers. The real chain correctly
  stopped before target selection, so selected-member continuity,
  low-confidence confirmation frequency, WholeBody landmark coverage and
  Fancam crop coverage are unverified.
- **Next:** diagnose the extra durable-cluster evidence using only transient
  local job artifacts. Neither denser sampling nor strict short-gap reconnect
  resolved the split, so identify the remaining tracking/association boundary
  before changing production logic; then add a failing regression that distinguishes the five
  members from fragments/background people without a production group-size
  constant, and rerun the same private acceptance test. Do not retain the
  source video, result package, embeddings, frames or screenshots in Git.

## Re-ID Task 4 CPU sampling baseline

- **Status:** resolved for the documented local acceptance path on 2026-08-14.
- **Impact:** the default stride 6 makes CPU target-pose analysis of the 180
  second local acceptance video exceed the smoke polling window; it must not be
  used as a bounded acceptance configuration.
- **Resolution:** use the existing local Demo baseline
  `LOCAL_AI_FRAME_STRIDE=30`. The real smoke reached `resultReady` in 155.07s
  with the required identity, confirmation, coverage, and v1-package checks.
- **Risk:** stride 30 is a local Demo sampling trade-off, not evidence of
  full-30fps pose fidelity. A product-quality performance/precision baseline
  remains future work.

## Manual Simulator visual confirmation is blocked by real app-path input

- **Status:** observed on 2026-08-14; the prescribed iPhone 17 Pro Max iOS
  26.5 Simulator run cannot reach the confirmation UI with its actual managed
  upload. This was corrected in the Worker on 2026-08-17 and requires a fresh
  managed upload for Simulator confirmation.
- **Root cause:** the local app imported the ignored real video from Photos,
  produced the managed compressed upload, and received 8 displayed candidate
  clusters. The persisted Worker output contained 124 fragments, while the
  selected longest cluster had only fragment 17 (11–74 seconds). Although the
  clustering output contained 99 `awaiting_confirmation` boundaries, all were
  directed toward the selected fragment. The checkpoint scheduler only looked
  forward from an accepted fragment, so it silently skipped the reverse
  boundaries and produced a partial result.
- **Resolution:** selected fragments now also inspect reverse ambiguous
  boundaries and pause for the same private-image confirmation before any pose
  checkpoint is produced. The regression is covered by the Worker confirmation
  test suite. This preserves the conservative rule: no ambiguous predecessor
  is added to a member Fancam without a user decision.
- **Impact:** the existing direct-source automated smoke does not establish
  that the real iOS managed-upload path has an ambiguous identity boundary.
  Consequently this run cannot visually confirm private crops, `same` tracking
  resumption, or `different` complete-frame fallback. Fixture UI tests and
  scripted API decisions remain distinct, non-substituting evidence.
- **Next:** run a fresh Simulator upload and validate the real confirmation
  sequence plus the member-Fancam view. Do not manufacture a confirmation in
  the runtime and present it as natural Worker behavior.

## Simulator analysis view can retain an obsolete 5% state

- **Status:** resolved in the local working tree on 2026-08-17; a fresh
  simulator import remains required for manual end-to-end confirmation.
- **Root cause:** the developer-only Jobs API diagnostic action created a
  metadata Job and overwrote `DanceProject.remoteJobId`. SwiftUI then cancelled
  the real polling task while retaining its already-rendered `detecting` state,
  even though the Worker job had reached `awaitingTarget`.
- **Resolution:** `AnalysisConnectionModel` now treats the diagnostic Job as
  transient connection state and never writes it to the project's real
  analysis identity. The explicit regression test preserves an existing active
  Job ID after a diagnostic request.
- **Verification:** `AnalysisConnectionModelTests` passed 2/2 on iPhone 17
  Pro Max (iOS 26.5); the local FastAPI health endpoint was reachable. The App
  was reinstalled after clearing only its sandbox, so its old persisted Jobs
  cannot be displayed as a fresh run.
- **Next:** import the source video again and confirm the status progresses
  from candidate detection to dancer selection rather than remaining at 5%.

## Single-sample identity fragment caused target analysis to fail

- **Status:** resolved in the local working tree on 2026-08-17; a fresh
  Simulator upload is required because the failed temporary Job cannot be
  retroactively resumed by the currently running local server process.
- **Root cause:** the real upload created an otherwise valid one-sample
  fragment at 54 seconds. Its serialized start and end were equal, while the
  confirmation API correctly requires a strictly positive interval. Building
  the protected identity confirmation therefore raised
  `identity fragment interval is invalid`, surfaced generically as
  `analysis_runner_failed`.
- **Resolution:** a one-sample fragment is now represented as the minimum
  valid 1 ms confirmation interval; malformed reverse intervals remain
  rejected. The coordinator also safely requeues an identical target request
  after `failedRecoverable`, rather than making a previous Worker fault
  permanent.
- **Verification:** the exact failed Job's persisted plan now constructs the
  expected confirmation (`54.000–54.001s`) without error. Worker gate: `110
  passed`; backend gate: `232 passed, 1 skipped` (one existing
  Starlette/httpx deprecation warning).

## iOS identity confirmation decoder drift

- **Status:** resolved in the local working tree on 2026-08-17; awaiting
  manual Simulator confirmation.
- **Root cause:** the iOS DTO required a `kind` property that is neither part
  of the backend `IdentityConfirmationResponse` schema nor used by the
  application. A valid `awaitingConfirmation` response was therefore mapped
  to the generic “后端响应无法识别” error.
- **Resolution:** removed the obsolete required DTO property and changed the
  networking regression fixture to the server's actual response contract.
- **Verification:** `AnalysisAPIClientTests` passed 6/6 on iPhone 17 Pro Max
  (iOS 26.5). The local FastAPI health endpoint was reachable and the updated
  app was installed with its current local-AI configuration. The user still
  needs to confirm the visual identity-decision screen.
