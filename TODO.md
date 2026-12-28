# Nirudishe (`data-tanzania`) — Master To-Do List & Backlog

> Last updated: 2026-12-28
> Current validated snapshot: **110 sources** · **144 entities** (128 peoples, 10 sites, 4 polities, 1 dynasty, 1 institution) · **45 bilingual pillar entries** · **50 / 128 peoples covered** · **0 empty or thin pillars** (all 9 pillars have >= 3 entries).

---

## Completed Milestones
- [x] **Step 1 — Society Absorption**: Absorbed all 128 Tanzanian peoples into `taxonomy/entities.json` with migration-wave strata, upgraded `schema/entities.schema.json`, registered `iliffe-1979` & `msekwa-tanganyika-independence`, and built a coverage generator (since replaced by `scripts/build_dataset.py`).
- [x] **Step 2 (Batch 1) — Empty Pillars & Iliffe Core**: Eliminated empty pillars (`01-heroes`, `04-spirituality`) and added 8 bilingual entries grounded in Iliffe (1979).
- [x] **Step 2 (Batch 2) — Deep Chami (1994) Ingestion**: Registered `chami-1994` and 7 first-millennium coastal/hinterland archaeological sites (coordinate-safe), and wrote 7 deep bilingual entries covering iron/copper/lead metallurgy, Lindahl's 26 petrographic thin sections, 18 calibrated C-14 dates, marine terraces, Mpiji faunal/shell tables, gum copal (*msandarusi*), and the 8th-century rupture.
- [x] **Step 2 (Batch 3) — Zero Thin Pillars & Wave 2 Cushitic Lift**: Added 4 bilingual entries covering Chanzi/Kolelo/Tiita/Lwembe territorial shrines, Sandawe *simbo* & ancient possession, Tanzania's 4 language families (lifting Wave 2 Southern Cushitic to 5/6 covered; `kwadza` remains), and pre-colonial ecological identities vs. colonial tribalization.

---

## Unattended Tasks — Step 2 (Data Gathering & Ancient Depth)

### A. Priority Ancient-Tanzania Books to Ingest Next
- [ ] **UNESCO *General History of Africa*, Vol. II: *Ancient Civilizations of Africa*** (ed. G. Mokhtar; free open-access PDF) — ingest Ch. 22 (A. M. H. Sheriff, East African coastal maritime trade) & Ch. 23 (J. E. G. Sutton, East Africa before the 7th century CE).
- [ ] **Christopher Ehret (1998)**, *An African Classical Age: Eastern and Southern Africa in World History, 1000 B.C. to A.D. 400* — deepen Wave 2 Southern Cushitic (`iraqw`, `alagwa`, `burunge`, `gorowa`, `assa`, `mbugu`) & early Bantu linguistic reconstructions.
- [ ] **Mary D. Leakey (1983)**, *Africa's Vanishing Art: The Rock Paintings of Tanzania* — ingest Kondoa rock-art synthesis (186 sites, coordinate-safe region-level summaries) for `04-spirituality` and `05-tradition`.
- [ ] **T. O. Ranger & Isaria N. Kimambo (eds., 1972)**, *The Historical Study of African Religion* — deepen `04-spirituality` (territorial cults, rainmaking, prophecy, and Chanzi/Kolelo/Lwembe oral records).
- [ ] **J. E. G. Sutton (1990)**, *A Thousand Years of East Africa* — bridge 1000–1800 CE interior & coastal synthesis (Engaruka, pastoral iron age, salt & iron trade).
- [ ] **H. Neville Chittick (1974)**, *Kilwa: An Islamic Trading City on the East African Coast* (2 vols.) — deepen `08-architecture` & `07-trade-economy` with Period Ia–IV stratigraphy alongside Chami's C-14 recalibration.
- [ ] **Stephanie Wynne-Jones & Adria LaViolette (eds., 2018)**, *The Swahili World* — update post-1994 archaeological findings on Pemba, Unguja Ukuu, Kilwa, and Swahili urbanism.

### B. Society Coverage Gaps (`COVERAGE.md` — 78 Peoples Still Uncovered)
- [ ] **Wave 1 (Foragers / Click Isolates)**: Add entry covering **Akie** (`akie`, Manyara/Tanga) to reach 3/3 (100%).
- [ ] **Wave 3 (Nilotic Pastoralists)**: Expand beyond `maasai` & `tatoga` to cover `arusha`, `barabaig` (alias), `luo`, `parakuyo`, `datooga` subgroups, `sonjo` (Bantu enclave in Maasailand).
- [ ] **Wave 4 (Bantu — Lake Victoria, Western, Southern Highlands, South-East)**: Systematically ingest uncovered peoples in batches of 10–15 using verified sources (`iliffe-1979`, Kimambo, Koponen, Feierman, Shorter, Willis) rather than model recall.
- [ ] **Wave 5 (Coastal / Island Communities)**: Add dedicated entries for `hadimu`, `tumbatu`, `pemba`, `digo`, `segeju`, `dhaiso`.

### C. Specific Archival & Archaeological Leads to Follow Up
- [ ] Locate and extract the **June 1908 *Missions-Blätter der St. Benediktus-Genossenschaft*** primary report on the **Chanzi** oracle above the Kilombero (cited in Iliffe 1979, pp. 30, 208).
- [ ] Track Chami's post-1994 publications (e.g., Juani/Mafia, Rufiji Delta, Limbo/Kwale follow-ups) to check whether the *Rhapta* / River Luhute (Rufute) and Kiwangwa Late Stone Age escarpment leads were later excavated.
- [x] Audit every entry that cites `iliffe-1979` against the book (`docs/source-audits/iliffe-1979-audit.md`).
- [ ] Audit `status: seed` entries from the original repo snapshot and upgrade them to `active-research` once verified against primary sources (`provenance: fetched`).

### D. Repository & Sync Hygiene
- [x] Sync the latest Drive release into Git. GitHub is now the master copy; Drive holds exports only.
- [ ] Verify GitHub Actions CI (`validate_entries.py`) passes on `main` after push.
- [ ] Publish an initial contributor call (`CONTRIBUTING.md` + `COVERAGE.md` good-first-issues) once the flagship core reaches **50–60 validated entries**.

---

## Deferred Tasks — Step 3 (App & Backend Development — DO NOT START YET)
- [ ] **Python Data & Feed Pipeline**: Build parser/indexer over `pillars/**/*.md`, `taxonomy/entities.json`, and `sources/register.json` + bilingual search and discovery feed algorithm.
- [ ] **Rust Backend API**: Build read-only JSON API serving validated entries, society-by-pillar matrix, citation graphs, and archaeology leads.
- [ ] **Public Web Explorer**: Lightweight static/web frontend for students, teachers, and researchers to browse Tanzania's pre-1880s archive in English and Kiswahili.
