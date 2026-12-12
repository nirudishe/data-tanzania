# Source audit: batch 2 — the Utani literature and the regional monographs

**Batch:** 13 entries (1 institution, 3 polities, 4 societies, 3 language/ecology, 2 tradition)
**Audited:** 2026-12-12
**Register after batch:** 107 sources, 53 entities

## Why Utani got its own entry

Utani is the one institution that appears in every regional ethnography of Tanzania and in none of the national histories. It is recorded as a curiosity ("joking relationship") in the functionalist literature of the 1940s–60s, and then disappears from the record after the 1970s, when the Lucas volumes went out of print.

The batch therefore treats it as a first-class object: an entity of `kind: institution` in `taxonomy/entities.json`, with the documented pairs recorded as structured data (each pair carries the parties, the historical basis of the bond, and the source), plus one entry that reads the institution as a whole.

## What was actually readable

| Work | Access | Status |
| :--- | :--- | :--- |
| Ndagala 2016, *Sanaa Journal* 1(1) | open (PDF) | **read in full** — source of the Ngoni and Nyamwezi network lists |
| Tsuruta 2006, *African Studies Quarterly* 9(1–2) | open (PDF) | **read in full** — source of the economic content: forfeiture, hospitality, burial obligation |
| Moreau 1944, *Africa* 14(7) | paywalled | read only through Ndagala and Tsuruta |
| Moreau 1941, *TNR* 22 | library-only | not read |
| Rigby 1968, *Africa* 38(2) | paywalled | not read; Gogo list taken from the abstract and citation record |
| Christensen 1963, *American Anthropologist* 65(6) | paywalled | not read |
| Lucas (ed.) 1974–75, 4 vols | library-only | not consulted — the primary corpus, effectively lost |
| Chalamila 1974; Doriye 1974 | library-only | not consulted |

The two open papers are enough to establish the networks and the obligations, and not enough to establish the internal variation between pairs. Every pair in the entity record is sourced to the paper that lists it, not to the ethnography that describes it. That distinction is carried in the entry text as `[CITATION NEEDED]` markers.

## The pair record

Twenty-one pairs are recorded in `taxonomy/entities.json` under the `utani` entity. They come from three sources and are not of equal weight:

- **Ndagala 2016** — the Ngoni network (14 partners) and the Nyamwezi network (19 partners), plus the Chagga–Pare, Bondei–Nyamwezi, Ha–Makonde and Luo–Haya cases, each with the mechanism (war, trade, labour migration).
- **Rigby 1968** — the Gogo list (7 partners).
- **Ndagala 2016, citing Chalamila 1974** — Hehe–Ngoni on the basis of military equality.

The lists are not symmetric in the sources. The Ngoni list includes the Hehe; the Hehe list (as reported) includes the Ngoni. The Nyamwezi list is the longest, which is consistent with the caravan argument: the network follows the routes.

## The negative case

Doriye's 1974 chapter on the Iraqw is the control for the whole institution. The Iraqw had no inter-ethnic utani, and Doriye's explanation — that they were never militarily matched with their neighbours — is what makes the equality theory of utani testable rather than decorative. It is recorded in the register (`doriye-1974`) and in the Iraqw entry.

The Kaguru case is the second control: utani exists there, but at clan level, not between peoples. Beidelman's "here comes a witch" greeting is the clearest single piece of evidence that utani is a technology for managing dangerous speech, not just inter-ethnic diplomacy.

## Other batch-2 sources added

| Source | Type | Why it is here |
| :--- | :--- | :--- |
| Abrahams 1967 (×2) | monograph + survey | Nyamwezi chiefship and the Unyamwezi polity |
| Willis 1966, 1981 | survey + history | Ufipa, the iron economy, and the critical reading of dynastic myth |
| Woodburn 1968, 1979 | chapters | Hadza ecology and the egalitarian argument |
| Snyder 2005 | monograph | Iraqw land management and villagisation |
| Spencer 1988 | monograph | Maasai age organisation as rituals of rebellion |
| Brain 1978 | article | the Luguru *mwali* rite |
| Swantz 1970 | monograph | Zaramo ritual and the urban transformation |
| Beidelman 1963 | chapter | Kaguru witchcraft and clan utani |
| Tucker & Bryan 1956 | handbook | Sandawe/Hadza classification |
| Chalamila 1974, Doriye 1974 | chapters | Hehe and Iraqw utani |

## Cautions carried forward

1. **`Tanganyika Notes and Records` remains un-digitised.** Moreau 1941 and Wilson 1952 are in it. They are acquisition targets, not downloads.
2. **The Lucas volumes are the gap.** Four volumes of per-ethnic-group utani studies, produced at Dar es Salaam in 1974–75, are the richest Tanzanian corpus on the institution and are effectively inaccessible. A digitisation or re-publication project is the single highest-value acquisition for this pillar.
3. **Ujamaa-era framing.** Ndagala 2016 reads utani as a resource for national integration, which is a 2016 argument, not a 1940s one. The entry separates the record from the reading.
4. **No coordinates.** The Hadza entry states explicitly why camp locations are excluded: the land-rights risk. The same rule applies to Mwali shrines and Barabaig grazing areas.
5. **Kiswahili translations are authored drafts.** No Kiswahili-language scholarship was consulted for this batch; every `title_sw` and every `## Muhtasari` section is a translation written for this repository.

## Consequences

- The Utani entry, the Kaguru entry and the Ngoni entry all carry `institutions: [utani]`; the validator now checks that `institutions[]` resolves to entities of `kind: institution` and that pair references resolve to real people entities and real sources.
- All 13 new entries are `status: seed`. Model recall is part of every provenance string, so none can be promoted without new sourced work.
- The register now has 107 sources. The next batch should target the pillars still thin: `01-heroes` and `04-spirituality` have no entries at all.
