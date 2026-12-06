# Repository repair: ledger call identifier validation

Development task derived from the actual v0.3 Ledger implementation. A numeric call identifier can alias a string reservation in SQLite because the `id` column uses TEXT affinity. `reserve` requires a nonempty string ID; `settle` should enforce the same constraint before querying or modifying the database. Invalid identifiers must raise `ValueError` without altering accounting. Valid identifiers must continue to settle normally.

Editable file: `frontierbridge/ledger.py`. The snapshot contains the unchanged v0.3 ledger and package initializer. This public regression is not a held-out model benchmark.
