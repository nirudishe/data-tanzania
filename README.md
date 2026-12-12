# `nirudishe/data-tanzania`

Flagship living historical knowledge base for **Tanzania** under [`@nirudishe`](https://github.com/nirudishe), focused on pre-1880s civilizations, societies, technologies, governance, spirituality, and continuous developmental understanding.

## Directory Structure
- `pillars/` — Historical entries organized across the 9 Nirudishe pillars.
- `schema/entry.schema.json` — Strict metadata schema shared across all products (Web, Mobile, Desktop, API).
- `templates/ENTRY_TEMPLATE.md` — Copy-paste starter template for new entries.
- `scripts/validate_entries.py` — Automated validator run locally and via GitHub Actions on every Pull Request.

## Continuous Development Lifecycle
Every entry carries a `status` field so readers and researchers always know how mature a record is:
1. `seed` — Initial topic documented with starter context and open research flags.
2. `active-research` — Collaborators actively adding sources, translations, and developmental context.
3. `peer-reviewed` — Verified by a Historical Reviewer against cited sources.
4. `living` — Mature entry continuously updated as new archaeology or archival studies emerge.

## Quick Local Validation
```bash
python3 scripts/validate_entries.py
```

## License
All historical content, translations, and structured data in this repository are licensed under **CC BY-SA 4.0**. Validation scripts are licensed under **MIT**.
