# Dependency and release audit

| Check | Result |
| --- | --- |
| Windows CPython 3.12.13, x86-64 | Clean environment synchronized all 13 exact pins from the cache using required hashes and binary-only selection. Dependency consistency passed. |
| Linux CPython 3.12.13, x86-64 | Ubuntu WSL 2 installed all 12 pins with hashes enforced and passed the dependency consistency check. See the [experimental recovery report](EXPERIMENTAL_RECOVERY_REPORT.md). |
| Advisory screening | The OSV requests for 13 Windows and 12 Linux pins failed at the workspace's network boundary. Both screens remain incomplete. |
| Dependency licensing and SBOM | `SBOM.cdx.json` inventories the 13 installed distributions, versioned package URLs, available license metadata, license-file locations, and active dependency relationships. |
| Evaluator and agent dependencies | SWE-bench, Mini-SWE-Agent, PyArrow, Docker base images, and runtime dependencies are outside this development lock and require a separate reviewed lock and inventory. |
| Redistribution | The source ZIP contains original source and dependency specifications. Review the license texts and transitive notices before redistributing third-party dependencies or container images. See the [source license](LICENSE). |

The Windows lock preserves the Phase A pins and hashes. The Linux lock removes
pytest's Windows-only Colorama dependency. It reuses universal wheel hashes and
pins selected Linux wheels for cffi, cryptography, nodejs-wheel-binaries and
Ruff. [cffi files](https://pypi.org/project/cffi/2.1.1/) ·
[cryptography files](https://pypi.org/project/cryptography/51.0.1/) ·
[Node wheel files](https://pypi.org/project/nodejs-wheel-binaries/24.19.0/) ·
[Ruff files](https://pypi.org/project/ruff/0.16.10/)

## License inventory

Use the wheel's SPDX expression where present and its metadata classifiers and
packaged license paths where available. A blank expression means the installed
metadata did not declare one. Inspect the packaged texts before redistribution.
The SBOM covers Python distributions. It does not enumerate native components
inside Node, cryptography, libraries bundled in a wheel, base images, or the
operating system. [CycloneDX 1.6 schema](https://github.com/CycloneDX/specification/blob/master/schema/bom-1.6.schema.json)

## Reproduce

From the source directory and with the matching locked environment installed:

```sh
python -m scripts.dependency_evidence inventory requirements-windows-x86_64-py312.lock
python -m scripts.dependency_evidence advisories requirements-windows-x86_64-py312.lock
```

Replace the lock filename with the Linux lock on the Linux worker. Advisory
exit codes are 0 for a completed screen with no reported matches, 1 when the
service reports advisory IDs, and 2 for an incomplete query. Keep the output
with the date and lock digest. Query the native dependencies and Docker images
separately. [OSV API](https://google.github.io/osv.dev/api/)

See the [release recovery report](INFRASTRUCTURE_RECOVERY_REPORT.md) for the
source distribution and wheel build procedures and their execution evidence.
