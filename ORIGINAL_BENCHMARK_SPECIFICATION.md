# Original benchmark specification

FrontierBridge's original pilot contains ten development tasks. Each is a complete executable snapshot of an authored application, with a CLI entry point, repository documentation, source inventory, issue, evaluator-held behavior cases and Git-formatted reference repair. Each task starts with one intentionally introduced defect. The repositories are newly authored for this study. Their difficulty, style and defect distribution do not estimate performance on existing software projects.

| Task | Repository | Coverage | Expected behavior |
| --- | --- | --- | --- |
| PS-01 | Parcel Shop | Business logic | Compute free-delivery eligibility from discounted merchandise. |
| PS-02 | Parcel Shop | Boundary condition | Accept weekday orders through the precise pickup cutoff. |
| PS-03 | Parcel Shop | API contract | Return the documented shipping field in every quote. |
| PS-04 | Parcel Shop | Multi-file change | Carry gift-wrap selection from the CLI into pricing. |
| DL-01 | Desk Lending | State management | Restore stock once per active loan return. |
| DL-02 | Desk Lending | Validation | Accept only positive integer copy counts. |
| DL-03 | Desk Lending | Dependency interaction | Roll back every write in a failed SQLite checkout batch. |
| MR-01 | Meter Reports | Exception handling | Count malformed lines and continue processing subsequent readings. |
| MR-02 | Meter Reports | Regression prevention | Resolve ranking ties consistently and retain signed totals. |
| MR-03 | Meter Reports | Performance | Summarize a 42,000-meter workload within the case deadline. |

Parcel Shop has separate pricing and dispatch modules. Desk Lending uses a SQLite store with transaction-backed batch commands. Meter Reports separates ingestion, ranking and report aggregation. Each uses the standard library and CPython 3.12.13. The supported evaluation platform is Linux x86-64 with an immutable base image. The authored controls were also run on Windows. The performance deadline includes process and container startup on the evaluation worker. Calibrate both authored controls there before scoring MR-03. If the repaired control exceeds the deadline or the original passes, predeclare a revised case and validate it before any model attempt on MR-03.

## Materials and scoring

The task ZIP contains byte-pinned source, the published issue, runtime information, allowed source paths and the assigned instructions. A sorted map of source-file paths and SHA-256 hashes defines the snapshot. Create a fresh Git baseline after extraction.

The operator pack contains the independent black-box test cases and reference repairs. Tests run from the evaluator against the JSON CLI. The candidate receives one test input per disposable container. The evaluator keeps the expected response, compares outside the container and reports each acceptance or regression case separately. A pass requires every case to pass. Wrong output, invalid JSON, runtime failure, timeout and a rejected patch remain visible. Treat a worker or cleanup error as unscored. The authored original and authored repair are control evidence. An empty model patch is a recorded non-success with no target execution.

Local controls checked each original's acceptance failure and regression passes. Every reference diff applied to the pinned source and passed every case. An independent human or separately controlled operator review is still pending. Before scoring, a reviewer who did not author the tasks should verify the issue and cases agree, reproduce the two controls, check the source and oracle inventories, and approve or record discrepancies. Retain the reviewer identity, environment, catalog hash, observed statuses and any approved revisions. Use a fresh evaluator if claiming independent reproduction.

## First paired study

The operator plan fixes three tasks across the three repository families: PS-01, DL-03 and MR-01. The intervention adds one request to reproduce the defect before editing. All other task materials are byte-identical across arms. Assignment order is recorded before any model output. Freeze one available model, harness, effort, tool set and time limit before launching six fresh sessions. Keep both arms and all attempts in the report. Count pairs as both pass, both fail, baseline only, or intervention only, and report per-arm denominators, empty results and infrastructure exclusions. Report missing telemetry as unknown. Use further tasks only after worker controls and the intake path work end to end.

Three authored pairs support exploratory reporting only. The prepared but unassigned interventions prompt explicit criteria, dependency inspection or regression verification separately. Future comparisons must predeclare one change at a time. The official Phase B1 gate remains separate.
