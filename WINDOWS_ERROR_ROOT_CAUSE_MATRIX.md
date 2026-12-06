# Windows error root-cause matrix

Baseline CPython 3.12.13. The 136-test run had **72 passes, 60 distinct tests with errors, 4 skips and 115 error events**. The records below account for every baseline case with an error.

The parent directories were writable. An explicit owner-private mode produced a directory the restricted Windows process could neither open nor inspect with icacls. The same probes in the checkout, the OS temp root and the scratch root reproduced the failure. An ordinary directory allowed SQLite writes. Ordinary ACLs could grant broader access. Production evaluator storage retains private mode and fails before exporting data when access is denied.

| Classification | Observed evidence | Remediation |
| --- | --- | --- |
| Temporary-directory failure and filesystem permission restriction | All 60 baseline cases involved inaccessible fixture storage or cleanup. SQLite could initialize in an ordinary authorized folder. | Tests containing generated fixture data use a test-only scratch allocator. Production uses owner-private allocation. |
| Windows test-infrastructure defect | After the fixture change, the tampering test wrote CRLF bytes while the evaluator contract expects the original patch bytes. | Write the expected evaluated bytes explicitly and retain all tampering assertions. |
| Restricted private evaluator allocation | After fixture isolation, the control preparation test still failed on actual owner-private allocation and during its cleanup. | Separate the synthetic artifact test from OS-private allocation coverage on Windows. Production now returns an explicit permission error before export. The Linux test path uses the real allocator. |
| Expected platform limitation | Three worker tests use POSIX pipes. The Windows Git regression fixture itself executes successfully. | Keep the POSIX requirements and run the Git fixture on Windows. |
| Other requested categories | No remaining Windows application, SQLite, subprocess, dependency, or configuration defect was demonstrated in this run. | Baseline, intermediate and final logs are supplied for independent inspection. |

## Case-by-case evidence

Cleanup events are listed independently of the initial error. An initial error may be absent if the test body completed and its cleanup failed.

| Test case | Baseline error before cleanup | Cleanup events | Resolution |
| --- | --- | ---: | --- |
| `test_v02.LocalTests.test_adapter.test_adapter` | Cleanup access denial only | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_cap_mismatch.test_cap_mismatch` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_invalid_tokens.test_invalid_tokens` | Cleanup access denial only | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_journal.test_journal` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_journal_tamper.test_journal_tamper` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_metered.test_metered` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_no_reuse.test_no_reuse` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_overrun_durable.test_overrun_durable` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_price.test_price` | Cleanup access denial only | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_reopen_pending.test_reopen_pending` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_settle.test_settle` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_unknown_charge.test_unknown_charge` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.LocalTests.test_unknown_usage_pending.test_unknown_usage_pending` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v02.PipelineTests.test_metered_probe_pipeline.test_metered_probe_pipeline` | Cleanup access denial only | 1 | Synthetic fixture workspace |
| `test_v03.ExperimentTests.test_budget.test_budget` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v03.ExperimentTests.test_duplicate_tasks.test_duplicate_tasks` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v03.ExperimentTests.test_identical_policy.test_identical_policy` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v03.ExperimentTests.test_pairs.test_pairs` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v03.ExperimentTests.test_provider_failure_stops.test_provider_failure_stops` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v03.ExperimentTests.test_replay.test_replay` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v03.ExperimentTests.test_reproducible.test_reproducible` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v03.ExperimentTests.test_tamper.test_tamper` | OperationalError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_duplicate.test_duplicate` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_empty_report_import.test_empty_report_import` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_export_format.test_export_format` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_family_leak.test_family_leak` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_manifest_oracle_rejected.test_manifest_oracle_rejected` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_missing_license.test_missing_license` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_no_omissions.test_no_omissions` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_no_overwrite.test_no_overwrite` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_oracle_removed.test_oracle_removed` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_plan.test_plan` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_positive_report_import_and_tampering.test_positive_report_import_and_tampering` | PermissionError | 1 | Synthetic fixture workspace and exact LF fixture bytes |
| `test_v04.RepositoryTests.test_sealed_denied.test_sealed_denied` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_sealed_statement_redacted.test_sealed_statement_redacted` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_tampered_dataset.test_tampered_dataset` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_tampered_prediction.test_tampered_prediction` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.RepositoryTests.test_unpinned.test_unpinned` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v04.WorkerTests.test_production_fix.test_production_fix` | Cleanup access denial only | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_bad_parquet_rejected.test_bad_parquet_rejected` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_control_infra_failure.test_control_infra_failure` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_control_mismatch.test_control_mismatch` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_control_pass.test_control_pass` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_controls.test_controls` | PermissionError | 1 | Synthetic fixture workspace and private allocation boundary checked separately |
| `test_v05.V05.test_fetch_checksum_failure.test_fetch_checksum_failure` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_fetch_rights.test_fetch_rights` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_fetch_verified_bytes.test_fetch_verified_bytes` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_job_changed.test_job_changed` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_job_isolation.test_job_isolation` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_job_no_docker.test_job_no_docker` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_job_vm_required.test_job_vm_required` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_missing_instance.test_missing_instance` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_model_mismatch.test_model_mismatch` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_official_no_docker.test_official_no_docker` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_official_no_vm.test_official_no_vm` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_prediction_roundtrip.test_prediction_roundtrip` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_sign_verify_tamper.test_sign_verify_tamper` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_wrong_gold_rejected.test_wrong_gold_rejected` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_wrong_key.test_wrong_key` | PermissionError | 1 | Synthetic fixture workspace |
| `test_v05.V05.test_wrong_patch_resolves.test_wrong_patch_resolves` | PermissionError | 1 | Synthetic fixture workspace |

## Windows result after recovery

**137 passed, 0 errors, 0 assertion failures, and 3 expected POSIX-only skips** across 140 tests. Native private storage on this restricted process still reports access denial. The private-storage tests cover that denial, fresh paths, and refusal to substitute ordinary permissions.

[Baseline log](docs/evidence/windows-before.txt) ? [Intermediate log](docs/evidence/windows-isolated.txt) ? [Final log](docs/evidence/windows-after.txt)
