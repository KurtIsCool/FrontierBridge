# Changelog

## Unreleased

- Added the Apache 2.0 license and notice to the source and package metadata.
- Reworked the README around the offline demo, the public classroom booking
  example, and the export, patch intake, and evaluation workflows.
- Recorded the Windows, WSL 2, and trusted Docker results with the remaining
  pilot and advisory-screening requirements.

## 0.5.2 · December 6, 2026

- Checkpointed v0.5.1 and classified all 60 Windows test errors.
- Separated synthetic test scratch space from owner-private evaluator storage.
  Evaluator tools now stop before writing data when private access fails.
- Kept patch comparisons byte-for-byte and fixed the Windows fixture's CRLF
  conversion. Enabled the authored Git regression test on Windows.
- Added Windows and Linux hash locks, pinned compatibility and container-test
  workflows, a dependency inventory and advisory commands, and source packaging.
- Documented the blocked official controls, first model run, and paired pilot.

## 0.5.1 · December 6, 2026

- Added `frontierbridge.checkpoint verify-controls` to verify three Ed25519
  signatures against the retained evaluator plans, revisions, and patch hashes.
- Changed the controls CLI to return a failing exit status when a control outcome
  differs from its expected result. Empty test output is classified as missing
  evidence for a patch that applied.
- Repaired the public ledger smoke runner. It uses a fresh caller-supplied path
  when requested, prevents Git from treating the fixture as a subdirectory of
  the parent checkout, and requires the expected assertion outcome in each arm.
- Updated the B1 execution guide, research review, and experimental protocol.
  The external evaluator, live model validity, and release gates are pending.

## 0.5.0

Added revision-pinned dataset tooling, official evaluator and Mini-SWE-Agent
adapters, and Ed25519 evidence. The adapters had local fixture coverage.
