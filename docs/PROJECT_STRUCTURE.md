# Project Structure & Architecture (`nirudishe/data-tanzania`)

> Last updated: 2026-12-28

## Three-Phase Roadmap
1. **Step 1 — Society Absorption (Completed)**: Register all Tanzanian societies (`taxonomy/entities.json`), migration-wave strata, and core source metadata (`sources/register.json`).
2. **Step 2 — Pillar Population & Ancient Depth (Active)**: Populate all 9 pillars with bilingual, page-cited entries pushing back into Late Stone Age, Early Iron-Working (EIW), first-millennium CE, and pre-1880s interior history, while logging coordinate-safe archaeology leads.
3. **Step 3 — Platform Engineering (Deferred)**: Build the Python data/feed indexer and Rust backend API once the core historical dataset reaches flagship maturity (50–60+ validated entries).

## Repository Layout
```text
data-tanzania/
├── README.md                    # Entry point & quick navigation
├── COVERAGE.md                  # Auto-generated Society × Pillar matrix
├── TODO.md                      # Live backlog of unattended tasks & priority books
├── CITATION.cff                 # Academic citation metadata
├── LICENSE                      # Dual license (CC BY-SA 4.0 data / MIT scripts)
├── .github/workflows/           # CI validation pipeline
├── docs/
│   ├── PROJECT_STRUCTURE.md     # This architecture guide
│   ├── CONTRIBUTING.md          # Contributor rules & PR checklist
│   ├── CHANGELOG.md             # Milestone history
│   ├── assets/                  # Media files, each with a rights-audit entry
│   ├── context/                 # Notes linking deep history and modern memory
│   ├── directory/               # Vendored ethnic-groups directory used by the importer
│   └── source-audits/           # Corpus audits (what each source supports & omits)
├── pillars/
│   ├── 01-heroes/               # Founders, leaders, state-builders
│   ├── 02-geography/            # Ecology, marine terraces, land use, migration corridors
│   ├── 03-technology/           # Metallurgy, ceramics, agriculture, textiles, boats
│   ├── 04-spirituality/         # Territorial shrines, rainmaking, cosmology, possession
│   ├── 05-tradition/            # Utani, age-sets, matriliny, material aesthetics
│   ├── 06-governance/           # Chiefdoms, kingdoms, gateway polities, councils
│   ├── 07-trade-economy/        # Indian Ocean & interior trade, salt, gum copal
│   ├── 08-architecture/         # Terraces, settlements, coral-lime stone towns
│   └── 09-language-oral-archives/ # Language families, oral archives, historiography
├── schema/
│   ├── entities.schema.json
│   ├── entry.schema.json
│   └── register.schema.json
├── scripts/
│   ├── build_dataset.py         # Builds dist/ and COVERAGE.md
│   ├── import_societies.py      # Reconciles the directory with entities.json
│   └── validate_entries.py      # Validates registries, frontmatter, links & provenance
├── sources/
│   └── register.json            # Master bibliographic register
├── taxonomy/
│   └── entities.json            # Controlled entity vocabulary (peoples, sites, polities)
├── tests/                       # Validator tests
└── templates/
    └── ENTRY_TEMPLATE.md        # Standard bilingual entry skeleton
```

## Master Copy and Google Drive Exports
**GitHub (`nirudishe/data-tanzania`) is the master copy.** All edits happen on a branch and reach `main` through a Pull Request. Drive holds exports made from `main` and is never edited directly. To build an export:

```bash
git switch main && git pull
git archive --format=zip --prefix=data-tanzania/ -o ../data-tanzania-latest.zip main
```

Drive folder **`Nirudishe — data-tanzania/`**:
- `01-Current-Release/` — The latest `data-tanzania-latest.zip`, exported as above.
- `02-Docs-and-Tracking/` — Readable copies of the tracking documents.
- `03-Source-Books/` — Reference PDFs and primary source files used for ingestion.
- `04-Archive-Releases/` — Historical ZIP snapshots.
