#!/usr/bin/env python3
"""Ingest the 132-group Tanzanian ethnographic directory into the entity registry.

The source is a self-contained HTML table prepared for Nirudishe.  This script
uses only the Python standard library so it runs in CI and on a fresh machine.

Design rules:
  * Existing entity ids, kinds, aliases and sources are never removed.
  * People already present in ``taxonomy/entities.json`` are enriched in place.
  * Known overlaps are recorded as aliases or ``parent_entity`` links, never as
    duplicate ``people`` rows (for example Barabaig -> tatoga and
    Nyanyembe -> the polity unyanyembe).
  * New records are registered with ``sources: []`` until a verified entry or a
    register source backs them.  They are not promoted to ``seed`` entries.
  * Only region/district names are retained.  No coordinates are read or
    written, in line with the no-lootable-GPS rule.

Usage:
    python3 scripts/import_societies.py
    python3 scripts/import_societies.py --input path/to/directory.html --dry-run
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import unicodedata
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTITIES_PATH = ROOT / "taxonomy" / "entities.json"
DIRECTORY_NAME = "Directory of Tanzanian Ethnic Groups & Ancestral Origins.html"
DEFAULT_INPUTS = [
    ROOT / "docs" / "directory" / DIRECTORY_NAME,
    ROOT.parent / DIRECTORY_NAME,
    Path.cwd() / DIRECTORY_NAME,
]

# Overlaps that cannot be inferred safely from spelling alone.  The value is a
# canonical entity id already present in the registry (or the new canonical
# people id ``nyamwanga``).
OVERLAP_MAP = {
    "barabaig": "tatoga",
    "datooga": "tatoga",
    "datoga": "tatoga",
    "taturu": "tatoga",
    "iramba": "nyiramba",
    "nilamba": "nyiramba",
    "nyanyembe": "unyanyembe",
    "pogolo": "pogoro",
    "asu": "pare",
    "zigula": "zigua",
    "sambaa": "shambaa",
    "hadzabe": "hadza",
    "joluo": "luo",
    "turu": "nyaturu",
    "mwanga": "nyamwanga",
    "namwanga": "nyamwanga",
}

# A few historical people are absent from the 132-row directory.  They keep
# their existing ids and receive conservative, region-derived enrichment.
LEGACY_ENRICHMENT = {
    "ngulu": {
        "ethnolinguistic_family": "Bantu",
        "migration_wave": "bantu-expansion",
        "districts": ["Morogoro", "Tanga"],
    },
}

NILOTIC_GROUPS = {
    "maasai",
    "arusha",
    "parakuyo",
    "mosiro",
    "ngasa",
    "tatoga",
    "barabaig",
    "datooga",
    "datoga",
    "taturu",
}

COASTAL_GROUPS = {"swahili", "shirazi", "hadimu", "tumbatu"}


class DirectoryTableParser(HTMLParser):
    """Extract the four-column ethnographic directory table."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._in_table = False
        self._row: list[str] | None = None
        self._cell: str | None = None

    def handle_starttag(self, tag: str, attrs) -> None:  # noqa: ANN001
        if tag == "table":
            self._in_table = True
        if not self._in_table:
            return
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = ""

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell += data

    def handle_endtag(self, tag: str) -> None:
        if not self._in_table:
            return
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(re.sub(r"\s+", " ", self._cell).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if any(self._row):
                self.rows.append(self._row)
            self._row = None
        elif tag == "table":
            self._in_table = False


def slugify(text: str) -> str:
    """ASCII, lower-case, hyphenated id."""
    text = text.replace("'", "").replace("\u2019", "")
    folded = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", folded.lower()).strip("-")


def split_name(raw: str) -> tuple[str, list[str]]:
    """Split 'Iramba (Nyiramba)' into ('Iramba', ['Nyiramba'])."""
    match = re.match(r"^(?P<primary>.*?)\s*\((?P<alternates>[^)]*)\)\s*$", raw)
    if not match:
        return raw.strip(), []
    primary = match.group("primary").strip()
    alternates = [
        part.strip(" .")
        for part in re.split(r"[,/&]", match.group("alternates"))
        if part.strip(" .")
    ]
    return primary, alternates


def split_places(raw: str, *, inside_parentheses: bool = False) -> list[str]:
    """Split a region string into place names without inventing coordinates."""
    text = raw.replace("\u00a0", " ")
    text = re.sub(r"\bborderlands?\b", " ", text, flags=re.IGNORECASE)
    if inside_parentheses:
        pieces = re.split(r"[,/]", text)
    else:
        text = re.sub(r"\band\b", ",", text, flags=re.IGNORECASE)
        pieces = re.split(r"[,&/]", text)

    places: list[str] = []
    for piece in pieces:
        place = re.sub(r"\s+", " ", piece).strip(" .;-")
        place = re.sub(r"\s+(District|Region)$", "", place, flags=re.IGNORECASE)
        if not place:
            continue
        if place.lower() in {"coastal regions", "kenya border"}:
            places.append(place.title() if place.lower() != "kenya border" else "Kenya border")
            continue
        places.append(place)
    return places


def parse_locations(raw: str) -> tuple[list[str], list[str]]:
    """Return (regions, districts) parsed from an ancestral-region cell."""
    parenthetical = re.findall(r"\(([^)]*)\)", raw)
    outside = re.sub(r"\([^)]*\)", " ", raw)
    regions = split_places(outside)
    districts: list[str] = []
    for group in parenthetical:
        districts.extend(split_places(group, inside_parentheses=True))
    # De-duplicate while preserving order.
    return list(dict.fromkeys(regions)), list(dict.fromkeys(districts))


def normalize_family(raw: str) -> str:
    value = raw.lower()
    if "mixed" in value:
        return "Mixed Bantu-Cushitic"
    if "afro-persian" in value or "afro persian" in value:
        return "Afro-Persian / Bantu"
    if "khoisan" in value:
        return "Khoisan"
    if "isolate" in value:
        return "Language Isolate"
    if "cushitic" in value:
        return "Cushitic"
    if "nilotic" in value:
        return "Nilotic"
    if "bantu" in value:
        return "Bantu"
    return "Unknown"


def migration_wave_for(name: str, family: str) -> str:
    slug = slugify(name)
    if family in {"Khoisan", "Language Isolate"}:
        return "indigenous-forager-click"
    if family == "Mixed Bantu-Cushitic":
        return "mixed-contact"
    if family == "Cushitic":
        return "southern-cushitic"
    if family == "Afro-Persian / Bantu":
        return "coastal-indian-ocean"
    if slug == "ngoni":
        return "southern-ngoni-19c"
    if family == "Nilotic" or slug in NILOTIC_GROUPS:
        return "nilotic-pastoralist"
    if slug in COASTAL_GROUPS:
        return "coastal-indian-ocean"
    if family == "Bantu":
        return "bantu-expansion"
    return "unknown"


def swahili_name(name: str) -> str:
    overrides = {
        "Swahili": "Waswahili",
        "Shirazi": "Washirazi",
        "Hadimu": "Wahadimu",
        "Tumbatu": "Watumbatu",
        "Mwanga": "Wanyamwanga",
        "Kara": "Wakara",
        "Meru": "Wameru",
        "Sonjo": "Wasonjo",
        "Assa": "Waassa",
        "Akie": "Waakie",
        "Mbugu": "Wambugu",
        "Zanaki": "Wazanaki",
    }
    return overrides.get(name, f"Wa{name}")


def alias_key(value: str) -> str:
    return value.casefold().strip()


def add_alias(entity: dict, alias: str) -> bool:
    alias = re.sub(r"\s+", " ", alias).strip()
    if not alias:
        return False
    existing = {alias_key(a) for a in entity.get("aliases", [])}
    if alias_key(alias) in existing or alias_key(alias) == alias_key(entity.get("name_en", "")):
        return False
    entity.setdefault("aliases", []).append(alias)
    return True


def lookup_existing(entities: list[dict]) -> dict[str, dict]:
    """Map slugs and alias strings to existing entity records."""
    lookup: dict[str, dict] = {}
    for entity in entities:
        keys = {
            entity.get("id", ""),
            slugify(entity.get("id", "")),
            slugify(entity.get("name_en", "").split("(")[0]),
            slugify(entity.get("name_sw", "")),
            slugify(entity.get("endonym", "")),
        }
        for alias in entity.get("aliases", []):
            keys.add(slugify(alias))
        for key in keys:
            if key:
                lookup.setdefault(key, entity)
    return lookup


def resolve_target(primary: str, alternates: list[str], lookup: dict[str, dict]) -> dict | None:
    candidates = [primary, *alternates]
    for candidate in candidates:
        slug = slugify(candidate)
        target_id = OVERLAP_MAP.get(slug)
        if target_id and target_id in lookup:
            return lookup[target_id]
        if slug in lookup:
            return lookup[slug]
    return None


def enrich_existing(entity: dict, records: list[dict]) -> None:
    """Add family, wave and district fields to an existing people record."""
    if entity.get("kind") != "people":
        return

    families = [r["ethnolinguistic_family"] for r in records if r["ethnolinguistic_family"] != "Unknown"]
    waves = [r["migration_wave"] for r in records if r["migration_wave"] != "unknown"]
    districts: list[str] = []
    for record in records:
        districts.extend(record["districts"])
    for record in records:
        for alias in record["aliases"]:
            add_alias(entity, alias)

    if families:
        # Preserve the first directory classification; all rows for one people
        # should agree, and disagreement is visible in the source table.
        entity.setdefault("ethnolinguistic_family", families[0])
    if waves:
        entity.setdefault("migration_wave", waves[0])
    if districts:
        merged = list(dict.fromkeys([*entity.get("districts", []), *districts]))
        entity["districts"] = merged
    elif not entity.get("districts"):
        # Rows without parenthetical district detail still carry a region.
        # Keep that region-level mapping rather than leaving districts empty.
        entity["districts"] = list(dict.fromkeys(entity.get("region", [])))

    legacy = LEGACY_ENRICHMENT.get(entity["id"])
    if legacy:
        entity.setdefault("ethnolinguistic_family", legacy["ethnolinguistic_family"])
        entity.setdefault("migration_wave", legacy["migration_wave"])
        entity["districts"] = list(dict.fromkeys([*entity.get("districts", []), *legacy["districts"]]))


def new_entity_from_record(record: dict) -> dict:
    return {
        "id": record["id"],
        "kind": "people",
        "name_en": record["name_en"],
        "name_sw": record["name_sw"],
        "endonym": record["endonym"],
        "aliases": record["aliases"],
        "region": record["region"],
        "districts": record["districts"] or record["region"],
        "ethnolinguistic_family": record["ethnolinguistic_family"],
        "migration_wave": record["migration_wave"],
        "sources": [],
        "status": "registered",
        "notes": "Registered from the Directory of Tanzanian Ethnic Groups & Ancestral Origins; awaits a verified entry or source-register record.",
    }


def load_rows(path: Path) -> list[dict]:
    parser = DirectoryTableParser()
    parser.feed(path.read_text(encoding="utf-8", errors="replace"))
    rows = [row for row in parser.rows if len(row) >= 4]
    if rows and rows[0][0].strip().lower() in {"#", "no", "no."}:
        rows = rows[1:]
    records: list[dict] = []
    for row in rows:
        number, tribe, region_raw, family_raw = row[:4]
        if not re.fullmatch(r"\d+", number.strip()):
            continue
        primary, alternates = split_name(tribe)
        regions, districts = parse_locations(region_raw)
        family = normalize_family(family_raw)
        records.append(
            {
                "number": int(number),
                "raw_name": tribe,
                "name_en": primary,
                "name_sw": swahili_name(primary),
                "endonym": primary,
                "aliases": alternates,
                "region": regions,
                "districts": districts,
                "ethnolinguistic_family": family,
                "migration_wave": migration_wave_for(primary, family),
                "id": slugify(primary),
            }
        )
    if len(records) != 132:
        raise SystemExit(f"Expected 132 directory rows, parsed {len(records)} from {path}")
    return records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Path to the directory HTML file")
    parser.add_argument("--dry-run", action="store_true", help="Report changes without writing entities.json")
    args = parser.parse_args()

    input_path = args.input
    if input_path is None:
        input_path = next((candidate for candidate in DEFAULT_INPUTS if candidate.exists()), None)
    if input_path is None or not input_path.exists():
        raise SystemExit(
            "Directory HTML not found. Pass --input or place it at docs/directory/"
            + DIRECTORY_NAME
        )

    registry = json.loads(ENTITIES_PATH.read_text(encoding="utf-8"))
    entities: list[dict] = registry["entities"]
    by_id = {entity["id"]: entity for entity in entities}
    lookup = lookup_existing(entities)

    records = load_rows(input_path)
    matches: dict[str, list[dict]] = {}
    unmatched: list[dict] = []
    for record in records:
        target = resolve_target(record["name_en"], record["aliases"], lookup)
        if target is None and record["id"] in OVERLAP_MAP:
            target = by_id.get(OVERLAP_MAP[record["id"]])
        if target is None:
            unmatched.append(record)
        else:
            matches.setdefault(target["id"], []).append(record)

    # Enrich existing people and record overlap aliases on all target kinds.
    for entity_id, record_group in matches.items():
        entity = by_id[entity_id]
        enrich_existing(entity, record_group)
        for record in record_group:
            add_alias(entity, record["name_en"])
            for alias in record["aliases"]:
                add_alias(entity, alias)

    # Historical people absent from the directory still receive conservative
    # enrichment (for example Ngulu, which predates this directory snapshot).
    for entity_id in LEGACY_ENRICHMENT:
        if entity_id in by_id:
            enrich_existing(by_id[entity_id], [])

    # Keep the Nyanyembe overlap explicitly a polity link, not a new people row.
    if "unyanyembe" in by_id:
        add_alias(by_id["unyanyembe"], "Nyanyembe")
        by_id["unyanyembe"].setdefault("parent_entity", "nyamwezi")

    # Register genuinely new groups in source order.  Rows 75 (Mwanga) and 91
    # (Nyamwanga) both resolve to ``nyamwanga`` via OVERLAP_MAP.
    added: list[str] = []
    for record in unmatched:
        entity_id = record["id"]
        overlap_id = OVERLAP_MAP.get(entity_id)
        if overlap_id and overlap_id in by_id:
            # A later spelling of a group whose canonical row was just created
            # or already existed (for example Mwanga -> nyamwanga).
            target = by_id[overlap_id]
            enrich_existing(target, [record])
            for alias in [record["name_en"], *record["aliases"]]:
                add_alias(target, alias)
            continue
        if entity_id in by_id:
            # A same-slug record already exists under a different spelling.
            enrich_existing(by_id[entity_id], [record])
            for alias in [record["name_en"], *record["aliases"]]:
                add_alias(by_id[entity_id], alias)
            continue
        entity = new_entity_from_record(record)
        entities.append(entity)
        by_id[entity_id] = entity
        added.append(entity_id)

    # Preserve the existing count/generated contract and keep the registry
    # deterministic.
    registry["generated"] = dt.date.today().isoformat()
    registry["count"] = len(entities)

    payload = json.dumps(registry, ensure_ascii=False, indent=2) + "\n"
    if args.dry_run:
        print(f"Matched {len(matches)} existing entities; would add {len(added)}: {', '.join(added) or '(none)'}")
        print(f"Count would be {registry['count']} (was {len(entities) - len(added)})")
        return 0

    ENTITIES_PATH.write_text(payload, encoding="utf-8")
    print(f"Enriched {len(matches)} existing entities.")
    print(f"Added {len(added)} new people: {', '.join(added) if added else '(none)'}")
    print(f"Entity count: {registry['count']} -> {ENTITIES_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
