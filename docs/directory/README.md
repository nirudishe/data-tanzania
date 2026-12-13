# Ethnographic directory snapshot

`Directory of Tanzanian Ethnic Groups & Ancestral Origins.html` is the vendored source used by [`scripts/import_societies.py`](../../scripts/import_societies.py).

It is a 132-row working directory, not a primary source. The importer treats its region and district labels as **locational metadata only** (never coordinates) and leaves every newly registered society with `sources: []` until a verified entry or source-register record backs it.

To refresh the snapshot, replace the HTML file and run:

```bash
python3 scripts/import_societies.py --dry-run
python3 scripts/import_societies.py
python3 scripts/validate_entries.py
python3 scripts/build_dataset.py
```
