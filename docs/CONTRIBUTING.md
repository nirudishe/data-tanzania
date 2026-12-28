# Contributing to `nirudishe/data-tanzania`

> Last updated: 2026-12-16

Every contribution must uphold Nirudishe's core editorial ethos: **rigorous, verifiable, bilingual (English + Kiswahili) historical understanding**, grounded in primary/peer-reviewed sources, written objectively without attacking any group or faith, and protecting archaeological sites.

## 5-Step Contribution Workflow
1. **Register the Source (`sources/register.json`)**:
   - Add a unique lowercase kebab-case `id` (e.g., `chami-1994`).
   - Verify `type`, `genre`, `evidence_tier`, `access`, `rights`, and `status` against `schema/register.schema.json`.
   - Update the top-level `count` and `generated` date.
2. **Register Any New Entities (`taxonomy/entities.json`)**:
   - Check for existing aliases before adding a society, polity, or site.
   - **Site-Protection Charter (Strict)**: Archaeological `site` records MUST use **region/district-level locations only**—never include GPS latitude/longitude coordinates.
3. **Draft the Bilingual Entry (`pillars/<pillar>/<slug>.md`)**:
   - Start from `templates/ENTRY_TEMPLATE.md`.
   - Include all 5 required sections:
     - `## Overview (English)`
     - `## Muhtasari (Kiswahili)`
     - `## Developmental Trajectory & Inflection Points`
     - `## Archaeology & Field Research Leads`
     - `## Sources & Attribution`
   - Cite exact book/journal page numbers, tables, or radiocarbon lab IDs wherever possible.
   - Only list `people`, `polity`, or `dynasty` IDs in frontmatter `societies:` (never `site` IDs).
   - An entry citing `iliffe-1979` stays at `status: seed` until its claims are checked against the book and recorded under `## Entry: <entry id>`, with a `**Result:** passed` line, in `docs/source-audits/iliffe-1979-audit.md`. The validator rejects it otherwise. Commit each audited entry separately, together with its audit section.
4. **Refresh Coverage & Run Validation**:
   ```bash
   python3 -m unittest discover -s tests
   python3 scripts/validate_entries.py
   python3 scripts/build_dataset.py   # rebuilds COVERAGE.md and dist/
   ```
5. **Update `TODO.md` & `docs/CHANGELOG.md`** before opening a Pull Request. Changes reach `main` through a Pull Request with green CI, never by editing a Drive copy.
