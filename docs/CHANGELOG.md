# Changelog — `nirudishe/data-tanzania`

## [Iliffe (1979) audit] - 2026-12-28
- Started `docs/source-audits/iliffe-1979-audit.md`, which checks each entry's claims against the printed page.
- Returned the 11 entries that cite `iliffe-1979` and have not been audited to `status: seed`.
- Corrected page citations, chapter titles, dating and overstated claims in the territorial-shrines entry.
- Audited those 11 entries, corrected them and raised them to `active-research`. Page numbers were mostly right; the usual fault was wording stronger than the book's. Start or end dates with no source were removed or replaced.
- `feierman-1974`, `roberts-1968` and `shorter-1972` were listed as sources of three hero entries but had not been consulted. They are now listed as further reading.
- The validator now rejects an entry above `seed` that cites `iliffe-1979` without an audit section.
- Added the `consulted-copy` access value for in-copyright works checked against a copy that is not stored here.

## [Step 2 — GitHub becomes the master copy] - 2026-12-28
- Merged the Drive release of 2026-12-16 (Step 1 and Step 2 batches 1–3) with the ethnographic-directory work already on `main` (#3). The two had diverged since batch 2 (utani).
- `taxonomy/entities.json`: merged field by field to 144 entities. `mwanga` and `nyamwanga` were the same people and are now one record, `nyamwanga`.
- Adopted the finer migration waves from the Drive release in the schema, importer and build script.
- `scripts/build_dataset.py` is the only generator of `COVERAGE.md`; `scripts/generate_coverage.py` from the Drive release was not carried over. Its rule crediting a people for entries on its polities and dynasties was ported.
- Added `.gitattributes` to keep line endings as LF.
- Correction: batch 3 covered 5 of 6 Southern Cushitic societies, not 6 of 6. Kw'adza (`kwadza`) has no entry.

## [Step 2 — Repo & Drive Organization] - 2026-12-16
- Added `docs/PROJECT_STRUCTURE.md`, `docs/CONTRIBUTING.md`, `docs/CHANGELOG.md`, and `docs/source-audits/chami-1994-audit.md`.
- Updated `README.md` with live project metrics and quick-navigation table.
- Organized Google Drive into `Nirudishe — data-tanzania/` with 4 subfolders (`01-Current-Release`, `02-Docs-and-Tracking`, `03-Source-Books`, `04-Archive-Releases`).

## [Step 2 — Batch 3: Zero Thin Pillars & Wave 2 Cushitic Lift] - 2026-12-16
- Added 4 bilingual entries grounded in `iliffe-1979`:
  - `04-spirituality/chanzi-kolelo-tiita-and-lwembe-territorial-shrines.md`
  - `04-spirituality/sandawe-simbo-and-ancient-spirit-possession.md`
  - `09-language-oral-archives/four-language-families-and-cushitic-nilotic-strata.md`
  - `09-language-oral-archives/precolonial-ecological-identities-vs-colonial-tribes.md`
- Added `TODO.md` master backlog.
- Eliminated all thin pillars (all 9 pillars now have >= 3 entries); coverage lifted to **50 / 128 peoples (39%)** and **Wave 2 Southern Cushitic to 5 / 6**.

## [Step 2 — Batch 2: Deep Felix Chami (1994) Ingestion] - 2026-12-15
- Registered `chami-1994` in `sources/register.json` (110 sources) and 7 central-coast/hinterland sites (`limbo`, `misasa`, `mpiji`, `kiwangwa`, `masuguru`, `kaole-hill`, `changwehela`) in `taxonomy/entities.json` (144 entities, zero coordinates).
- Added 7 deep bilingual archaeological entries across 7 pillars (`02-geography`, `03-technology`, `05-tradition`, `06-governance`, `07-trade-economy`, `08-architecture`, `09-language-oral-archives`).
- Coverage lifted to **38 / 128 peoples (29%)** across 41 validated entries.

## [Step 2 — Batch 1: Empty Pillars & Iliffe Core] - 2026-12-13
- Added 8 bilingual entries grounded in `iliffe-1979`, eliminating empty pillars (`01-heroes`: 0 → 4, `04-spirituality`: 0 → 2) and boosting `03-technology` and `08-architecture`.
- Coverage lifted from 21 to **34 / 128 peoples** across 34 validated entries.

## [Step 1 — Society Absorption & Schema Upgrade] - 2026-12-13
- Absorbed all 128 Tanzanian peoples into `taxonomy/entities.json` (137 entities total) with migration-wave strata and deduplicated colonial aliases.
- Upgraded `schema/entities.schema.json`, registered `iliffe-1979` and `msekwa-tanganyika-independence` (109 sources), and added `scripts/generate_coverage.py` + `COVERAGE.md`.
