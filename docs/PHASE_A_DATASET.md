# SWE-bench Lite development subset

| Provenance field | Value |
| --- | --- |
| Dataset | `princeton-nlp/SWE-bench_Lite` |
| Revision | `6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2` |
| Split and expected size | `dev`, 23 rows, 119,551 bytes |
| Path | `data/dev-00000-of-00001.parquet` |
| Expected SHA-256 | `8312f321838051849d2fa7c6ca071244733a3e90bb517ff6ca8186f722199b5c` |
| Acquisition, byte validation and materialized subset | Blocked |

The upstream pointer confirms the revision, path, byte count and SHA-256. The
row count is the v0.5 acquisition contract. The workspace HTTP
HEAD probe failed before receiving an HTTP response. No data file was saved.
[Pinned commit](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite/commit/6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2)
· [Raw pointer](https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite/raw/6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2/data/dev-00000-of-00001.parquet)

The harness source carries an MIT license. The dataset card reviewed here did
not establish a dataset-wide redistribution grant for the underlying issue text,
patches, or tests. Review each selected upstream repository's license at the
exact task base commit and the terms for the issue and patch materials before
setting the runbook's rights attestation. Retain required attribution and license
notices. Raw rows and evaluator material remain on the evaluator VM.
[Harness license](https://github.com/SWE-bench/SWE-bench/blob/main/LICENSE)
· [Dataset card](https://huggingface.co/datasets/SWE-bench/SWE-bench_Lite)

## Planned smoke subset

After acquisition and SHA-256 verification, target two eligible development IDs
from distinct repository families for the infrastructure smoke. Before scoring,
exclude rows with ambiguous rights, unsafe execution requirements, sensitive
material, and missing image or base-commit provenance. Sort the eligible
families, repositories, and instance IDs lexicographically. Start with one task
from each of the first two eligible families. Record exclusions, selected IDs,
base commits, review sources and evaluator revision before the first run. The
selected IDs are pending acquisition and review.

| Material | Location and audience |
| --- | --- |
| Parquet, oracle patch, private test patch, test identifiers, evaluator logs and signing key | Evaluator-only storage. Key in its own secret store. |
| Instance ID, repository, exact base commit, public issue text | Agent-side task view after review. Keep the pre-fix repo checkout isolated from later history. |
| Development, validation and sealed split manifests | Operator-controlled. Reserve disjoint repository families and time windows for validation and sealed evaluation. |

The Lite dev slice is public historical data for infrastructure smoke. Keep all
of its selected families out of the FrontierBridge validation and sealed panels.
Check ancestry and duplicate issues, patches and tests before publishing a split
manifest. The v0.5 round-trip tests exercise fixture-level public/evaluator
separation and split checks. Real dataset separation is pending.
