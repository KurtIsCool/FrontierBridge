# Remaining blockers

| Gate | Status and missing evidence |
| --- | --- |
| Native private storage on the current Windows process | Explicit owner-private allocation is denied by the runtime token. Production allocation aborts without writing sensitive files. The synthetic suite passed. |
| Standard PEP 517 build and Linux CI | `uv build` previously hit the same protected-directory denial. Both distributions were produced through the direct local build. The pinned Linux/Windows CI and Linux workflow are prepared, with remote execution pending. |
| Dedicated evaluator | The Linux lock, 148 tests and trusted Docker fixture passed on Ubuntu WSL 2. The scored pilot still needs an authorized disposable evaluator and independent controls. |
| Dependency security and licensing | OSV requests for both development locks were blocked by the workspace network. Screen both locks and any separate upstream runtime dependencies. Check bundled-component notices before distributing third-party packages or images. |
| Benchmark bytes and task rights | The pinned URL was unreachable. Verify actual Parquet bytes/checksum/schema, select one task, review base revision and rights, and separate oracle data. |
| Evaluator controls | Official A/B/C/D and independent repetition await pinned evaluator, images, approved task, and isolated workers. |
| Live study | First repair and paired pilot await evaluator clearance and an authorized model provider within an approved budget. |
