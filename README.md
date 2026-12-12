# `nirudishe/data-tanzania`

Flagship living historical knowledge base for **Tanzania** under [`@nirudishe`](https://github.com/nirudishe), focused on pre-1880s civilizations, societies, technologies, governance, spirituality, and continuous developmental understanding.

## Directory Structure
- `pillars/` — Historical entries organized across the 9 Nirudishe pillars.
- `sources/register.json` — Machine-readable source register: one record per work, with pillar, evidence tier, access status and rights.
- `taxonomy/entities.json` — Controlled vocabulary for peoples, polities, dynasties, sites and institutions, with aliases for colonial and German spellings. Sites carry region only, never coordinates. Institution records (e.g. `utani`) list the parties they bind.
- `schema/` — Strict metadata schemas for entries, the source register and the entity registry.
- `templates/ENTRY_TEMPLATE.md` — Copy-paste starter template for new entries.
- `scripts/validate_entries.py` — Automated validator run locally and via GitHub Actions on every Pull Request.
- `docs/source-audits/` — Audits of particular source corpora and what they can and cannot support.

## Provenance and source discipline
Every entry declares how its content was produced:

```yaml
provenance: bibliographic+model-recall   # never "fetched" for paywalled material
source_ids:
  - sutton-roberts-1968
```

- `source_ids` must exist in `sources/register.json`.
- `societies` must use ids from `taxonomy/entities.json`.
- `institutions` must use ids of `kind: institution` from `taxonomy/entities.json`.
- An entry whose provenance includes `model-recall` may never be promoted to `peer-reviewed` or `living`; the validator rejects it.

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
