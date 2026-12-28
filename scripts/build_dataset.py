#!/usr/bin/env python3
"""Compile the validated Markdown + JSON repository into distributable artifacts.

Outputs (all under ``dist/``, which is gitignored):

  * ``nirudishe.sqlite``  — read-only SQLite database with entries, entities,
    sources, utani_pairs and an FTS5 index over English + Kiswahili text.
  * ``coverage.json``     — society x 9-pillar matrix, underrepresented
    families/waves, and open archaeology leads.
  * ``feed_graph.json``   — precomputed entry-to-entry knowledge-graph edges.

It also refreshes ``COVERAGE.md`` at the repository root.

The script uses only the Python standard library.  It is deliberately
deterministic: rebuilds with the same inputs produce the same ordering.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILLARS_DIR = ROOT / "pillars"
ENTITIES_PATH = ROOT / "taxonomy" / "entities.json"
REGISTER_PATH = ROOT / "sources" / "register.json"
DIST_DIR = ROOT / "dist"
DB_PATH = DIST_DIR / "nirudishe.sqlite"
COVERAGE_JSON = DIST_DIR / "coverage.json"
FEED_GRAPH_JSON = DIST_DIR / "feed_graph.json"
COVERAGE_MD = ROOT / "COVERAGE.md"

PILLARS = [
    ("01-heroes", "Heroes"),
    ("02-geography", "Geography"),
    ("03-technology", "Technology"),
    ("04-spirituality", "Spirituality"),
    ("05-tradition", "Tradition"),
    ("06-governance", "Governance & Polities"),
    ("07-trade-economy", "Trade & Economy"),
    ("08-architecture", "Architecture & Settlements"),
    ("09-language-oral-archives", "Language & Oral Archives"),
]
PILLAR_IDS = [pillar_id for pillar_id, _ in PILLARS]

SOCIETY_KINDS = {"people", "polity", "dynasty"}
UNDERREPRESENTED_FAMILIES = [
    "Cushitic",
    "Khoisan",
    "Khoisan / Language Isolate (Click)",
    "Khoisan / Nilotic-influenced",
    "Language Isolate",
    "Language Isolate (Click)",
    "Mixed Bantu-Cushitic",
]
UNDERREPRESENTED_WAVES = ["southern-cushitic", "indigenous-forager-click"]

# ---------------------------------------------------------------------------
# Front matter parsing
# ---------------------------------------------------------------------------


def parse_simple_yaml(frontmatter: str) -> dict:
    """Parse the deliberately small YAML subset used by pillar entries."""
    data: dict = {}
    current_key = None
    for raw_line in frontmatter.splitlines():
        line = raw_line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if re.match(r"^\s+-\s+", line):
            if current_key is None or not isinstance(data.get(current_key), list):
                raise ValueError(f"List item without parent key: {line}")
            value = re.sub(r"^\s+-\s+", "", line).strip().strip('"').strip("'")
            data[current_key].append(value)
            continue
        if ":" in line:
            key, value = line.split(":", 1)
            key = key.strip()
            value = value.strip()
            if value == "":
                data[key] = []
                current_key = key
            else:
                current_key = key
                if value.lower() == "true":
                    data[key] = True
                elif value.lower() == "false":
                    data[key] = False
                elif value.lower() == "null":
                    data[key] = None
                elif re.fullmatch(r"-?\d+", value):
                    data[key] = int(value)
                else:
                    data[key] = value.strip('"').strip("'")
    return data


def split_sections(body: str) -> dict[str, str]:
    """Split a Markdown body into level-2 sections by heading text."""
    sections: dict[str, str] = {}
    current = None
    buffer: list[str] = []
    for line in body.splitlines():
        match = re.match(r"^##\s+(.+?)\s*$", line)
        if match:
            if current is not None:
                sections[current] = "\n".join(buffer).strip()
            current = match.group(1).strip()
            buffer = []
        elif current is not None:
            buffer.append(line)
    if current is not None:
        sections[current] = "\n".join(buffer).strip()
    return sections


def load_entries() -> list[dict]:
    entries = []
    for path in sorted(PILLARS_DIR.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.DOTALL)
        if not match:
            raise SystemExit(f"Malformed front matter in {path.relative_to(ROOT)}")
        meta = parse_simple_yaml(match.group(1))
        body = match.group(2)
        sections = split_sections(body)
        entry = dict(meta)
        entry["path"] = str(path.relative_to(ROOT))
        entry["body"] = body
        entry["_sections"] = sections
        entry["overview_en"] = sections.get("Overview (English)", "")
        entry["muhtasari_sw"] = sections.get("Muhtasari (Kiswahili)", "")
        entry["development"] = sections.get("Developmental Trajectory & Inflection Points", "")
        entry["archaeology"] = sections.get("Archaeology & Field Research Leads", "")
        entry["sources_section"] = sections.get("Sources & Attribution", "")
        entry["societies"] = entry.get("societies") or []
        entry["institutions"] = entry.get("institutions") or []
        entry["development_themes"] = entry.get("development_themes") or []
        entry["source_ids"] = entry.get("source_ids") or []
        entry["evidence_tiers"] = entry.get("evidence_tiers") or []
        entry["archaeology_lead"] = bool(entry.get("archaeology_lead"))
        entries.append(entry)
    return entries


# ---------------------------------------------------------------------------
# SQLite artifact
# ---------------------------------------------------------------------------


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def build_sqlite(entries: list[dict], entities: dict, register: dict) -> dict:
    DIST_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        os.chmod(DB_PATH, 0o644)
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA journal_mode=DELETE")
        conn.execute("PRAGMA foreign_keys=ON")
        conn.executescript(
            """
            CREATE TABLE metadata (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE TABLE entries (
                id TEXT PRIMARY KEY,
                title_en TEXT NOT NULL,
                title_sw TEXT NOT NULL,
                pillar TEXT NOT NULL,
                country TEXT,
                region TEXT,
                era_label TEXT,
                year_start INTEGER,
                year_end INTEGER,
                status TEXT,
                provenance TEXT,
                last_updated TEXT,
                archaeology_lead INTEGER NOT NULL DEFAULT 0,
                path TEXT NOT NULL,
                overview_en TEXT,
                muhtasari_sw TEXT,
                development TEXT,
                archaeology TEXT,
                sources_section TEXT,
                body TEXT NOT NULL,
                societies TEXT NOT NULL,
                institutions TEXT NOT NULL,
                development_themes TEXT NOT NULL,
                source_ids TEXT NOT NULL,
                evidence_tiers TEXT NOT NULL
            );

            CREATE TABLE entities (
                id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                name_en TEXT NOT NULL,
                name_sw TEXT NOT NULL,
                endonym TEXT,
                aliases TEXT NOT NULL,
                region TEXT NOT NULL,
                districts TEXT NOT NULL,
                ethnolinguistic_family TEXT,
                migration_wave TEXT,
                parent_entity TEXT,
                sources TEXT NOT NULL,
                status TEXT NOT NULL,
                notes TEXT,
                pairs TEXT NOT NULL
            );

            CREATE TABLE sources (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                authors TEXT NOT NULL,
                container TEXT,
                year INTEGER,
                type TEXT,
                genre TEXT,
                evidence_tier TEXT,
                language TEXT,
                peoples TEXT NOT NULL,
                places TEXT NOT NULL,
                pillars TEXT NOT NULL,
                access TEXT,
                rights TEXT,
                status TEXT,
                notes TEXT
            );

            CREATE TABLE utani_pairs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                institution_id TEXT NOT NULL,
                a TEXT NOT NULL,
                b TEXT NOT NULL,
                basis TEXT NOT NULL,
                source TEXT NOT NULL,
                note TEXT
            );

            CREATE VIRTUAL TABLE entries_fts USING fts5(
                entry_id UNINDEXED,
                title,
                body_en,
                body_sw,
                tokenize='unicode61 remove_diacritics 2'
            );

            CREATE INDEX idx_entries_pillar ON entries(pillar);
            CREATE INDEX idx_entries_status ON entries(status);
            CREATE INDEX idx_entities_kind ON entities(kind);
            CREATE INDEX idx_entities_family ON entities(ethnolinguistic_family);
            CREATE INDEX idx_entities_wave ON entities(migration_wave);
            CREATE INDEX idx_sources_tier ON sources(evidence_tier);
            """
        )

        entry_rows = []
        for entry in entries:
            entry_rows.append(
                (
                    entry["id"],
                    entry.get("title_en", ""),
                    entry.get("title_sw", ""),
                    entry.get("pillar", ""),
                    entry.get("country", ""),
                    entry.get("region", ""),
                    entry.get("era_label", ""),
                    entry.get("year_start"),
                    entry.get("year_end"),
                    entry.get("status", ""),
                    entry.get("provenance", ""),
                    entry.get("last_updated", ""),
                    1 if entry["archaeology_lead"] else 0,
                    entry["path"],
                    entry["overview_en"],
                    entry["muhtasari_sw"],
                    entry["development"],
                    entry["archaeology"],
                    entry["sources_section"],
                    entry["body"],
                    _json(entry["societies"]),
                    _json(entry["institutions"]),
                    _json(entry["development_themes"]),
                    _json(entry["source_ids"]),
                    _json(entry["evidence_tiers"]),
                )
            )
        conn.executemany(
            """
            INSERT INTO entries (
                id, title_en, title_sw, pillar, country, region, era_label,
                year_start, year_end, status, provenance, last_updated,
                archaeology_lead, path, overview_en, muhtasari_sw, development,
                archaeology, sources_section, body, societies, institutions,
                development_themes, source_ids, evidence_tiers
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            entry_rows,
        )

        entity_rows = []
        for entity in entities["entities"]:
            entity_rows.append(
                (
                    entity["id"],
                    entity["kind"],
                    entity.get("name_en", ""),
                    entity.get("name_sw", ""),
                    entity.get("endonym", ""),
                    _json(entity.get("aliases", [])),
                    _json(entity.get("region", [])),
                    _json(entity.get("districts", [])),
                    entity.get("ethnolinguistic_family"),
                    entity.get("migration_wave"),
                    entity.get("parent_entity"),
                    _json(entity.get("sources", [])),
                    entity.get("status", ""),
                    entity.get("notes", ""),
                    _json(entity.get("pairs", [])),
                )
            )
        conn.executemany(
            """
            INSERT INTO entities (
                id, kind, name_en, name_sw, endonym, aliases, region, districts,
                ethnolinguistic_family, migration_wave, parent_entity, sources,
                status, notes, pairs
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            entity_rows,
        )

        source_rows = []
        for source in register.get("sources", []):
            source_rows.append(
                (
                    source["id"],
                    source.get("title", ""),
                    _json(source.get("authors", [])),
                    source.get("container", ""),
                    source.get("year"),
                    source.get("type", ""),
                    source.get("genre", ""),
                    source.get("evidence_tier", ""),
                    source.get("language", ""),
                    _json(source.get("peoples", [])),
                    _json(source.get("places", [])),
                    _json(source.get("pillars", [])),
                    source.get("access", ""),
                    source.get("rights", ""),
                    source.get("status", ""),
                    source.get("notes", ""),
                )
            )
        conn.executemany(
            """
            INSERT INTO sources (
                id, title, authors, container, year, type, genre, evidence_tier,
                language, peoples, places, pillars, access, rights, status, notes
            ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
            """,
            source_rows,
        )

        utani = next((e for e in entities["entities"] if e.get("id") == "utani"), None)
        utani_pairs = []
        if utani:
            for pair in utani.get("pairs", []):
                utani_pairs.append(
                    (
                        "utani",
                        pair["a"],
                        pair["b"],
                        pair.get("basis", ""),
                        pair.get("source", ""),
                        pair.get("note", ""),
                    )
                )
        conn.executemany(
            """
            INSERT INTO utani_pairs (institution_id, a, b, basis, source, note)
            VALUES (?,?,?,?,?,?)
            """,
            utani_pairs,
        )

        fts_rows = []
        for entry in entries:
            fts_rows.append(
                (
                    entry["id"],
                    f"{entry.get('title_en', '')} {entry.get('title_sw', '')}",
                    f"{entry['overview_en']}\n\n{entry['body']}",
                    f"{entry['muhtasari_sw']}\n\n{entry['body']}",
                )
            )
        conn.executemany(
            "INSERT INTO entries_fts (entry_id, title, body_en, body_sw) VALUES (?,?,?,?)",
            fts_rows,
        )

        metadata = {
            "generated": dt.date.today().isoformat(),
            "entry_count": str(len(entries)),
            "entity_count": str(len(entities["entities"])),
            "source_count": str(len(register.get("sources", []))),
            "utani_pair_count": str(len(utani_pairs)),
            "schema": "nirudishe-sqlite-v1",
        }
        conn.executemany("INSERT INTO metadata (key, value) VALUES (?, ?)", metadata.items())
        conn.commit()
        conn.execute("PRAGMA optimize")
    finally:
        conn.close()

    os.chmod(DB_PATH, 0o444)
    return {
        "path": str(DB_PATH.relative_to(ROOT)),
        "entries": len(entries),
        "entities": len(entities["entities"]),
        "sources": len(register.get("sources", [])),
        "utani_pairs": len(utani_pairs),
        "fts_rows": len(entries),
    }


# ---------------------------------------------------------------------------
# Coverage artifact
# ---------------------------------------------------------------------------


def entry_society_ids(entry: dict) -> set[str]:
    return {society for society in entry.get("societies", []) if society}


def build_coverage(entries: list[dict], entities: dict) -> dict:
    society_entities = [
        entity
        for entity in entities["entities"]
        if entity.get("kind") in SOCIETY_KINDS and entity.get("status") != "retired"
    ]
    society_entities.sort(key=lambda entity: (entity.get("name_en", ""), entity["id"]))

    mentions: dict[str, dict[str, list[str]]] = {
        entity["id"]: {pillar_id: [] for pillar_id in PILLAR_IDS} for entity in society_entities
    }
    parent_of = {
        entity["id"]: entity["parent_entity"]
        for entity in society_entities
        if entity.get("parent_entity")
    }
    for entry in entries:
        pillar = entry.get("pillar")
        if pillar not in PILLAR_IDS:
            continue
        society_ids = entry_society_ids(entry)
        # An entry on a polity or dynasty also covers the people it belongs to.
        credited = society_ids | {parent_of[sid] for sid in society_ids if sid in parent_of}
        for society_id in credited:
            if society_id in mentions:
                mentions[society_id][pillar].append(entry["id"])

    matrix = []
    for entity in society_entities:
        pillar_map = {}
        score = 0
        for pillar_id in PILLAR_IDS:
            ids = sorted(mentions[entity["id"]][pillar_id])
            pillar_map[pillar_id] = ids
            if ids:
                score += 1
        matrix.append(
            {
                "id": entity["id"],
                "name_en": entity.get("name_en", ""),
                "kind": entity.get("kind", ""),
                "region": entity.get("region", []),
                "districts": entity.get("districts", []),
                "ethnolinguistic_family": entity.get("ethnolinguistic_family", "Unknown"),
                "migration_wave": entity.get("migration_wave", "unknown"),
                "pillars": pillar_map,
                "score": score,
                "max_score": len(PILLAR_IDS),
                "gap": score == 0,
            }
        )

    family_counts = Counter(row["ethnolinguistic_family"] for row in matrix)
    wave_counts = Counter(row["migration_wave"] for row in matrix)
    family_covered = Counter()
    wave_covered = Counter()
    family_entries = Counter()
    wave_entries = Counter()
    for row in matrix:
        if row["score"] > 0:
            family_covered[row["ethnolinguistic_family"]] += 1
            wave_covered[row["migration_wave"]] += 1
        family_entries[row["ethnolinguistic_family"]] += row["score"]
        wave_entries[row["migration_wave"]] += row["score"]

    def group_rows(counts: Counter, covered: Counter, journal: Counter) -> list[dict]:
        rows = []
        for key in sorted(counts):
            rows.append(
                {
                    "key": key,
                    "societies": counts[key],
                    "covered_societies": covered.get(key, 0),
                    "pillar_mentions": journal.get(key, 0),
                    "underrepresented": key in UNDERREPRESENTED_FAMILIES
                    or key in UNDERREPRESENTED_WAVES
                    or covered.get(key, 0) == 0,
                }
            )
        return rows

    archaeology_leads = []
    for entry in entries:
        if not entry.get("archaeology_lead"):
            continue
        archaeology_leads.append(
            {
                "id": entry["id"],
                "title_en": entry.get("title_en", ""),
                "title_sw": entry.get("title_sw", ""),
                "pillar": entry.get("pillar", ""),
                "region": entry.get("region", ""),
                "societies": entry.get("societies", []),
                "lead_text": entry.get("archaeology", ""),
                "path": entry["path"],
            }
        )
    archaeology_leads.sort(key=lambda item: item["id"])

    pillar_totals = []
    for pillar_id, pillar_name in PILLARS:
        pillar_entries = [entry for entry in entries if entry.get("pillar") == pillar_id]
        pillar_totals.append(
            {
                "id": pillar_id,
                "name": pillar_name,
                "entries": len(pillar_entries),
            }
        )

    zero_coverage = [
        {
            "id": row["id"],
            "name_en": row["name_en"],
            "ethnolinguistic_family": row["ethnolinguistic_family"],
            "migration_wave": row["migration_wave"],
            "region": row["region"],
        }
        for row in matrix
        if row["score"] == 0
    ]

    return {
        "generated": dt.date.today().isoformat(),
        "total_entries": len(entries),
        "total_societies": len(matrix),
        "pillars": [{"id": pillar_id, "name": name} for pillar_id, name in PILLARS],
        "pillar_totals": pillar_totals,
        "matrix": matrix,
        "zero_coverage": zero_coverage,
        "underrepresented": {
            "families": group_rows(family_counts, family_covered, family_entries),
            "waves": group_rows(wave_counts, wave_covered, wave_entries),
            "priority_families": UNDERREPRESENTED_FAMILIES,
            "priority_waves": UNDERREPRESENTED_WAVES,
            "note": "Families/waves are under-represented when few societies have any pillar entry; the matrix shows the exact 0/9 gaps.",
        },
        "archaeology_leads": archaeology_leads,
    }


def render_coverage_md(coverage: dict) -> str:
    lines = [
        "<!-- Generated by scripts/build_dataset.py. Do not edit by hand. -->",
        "",
        "# Coverage Matrix",
        "",
        f"Generated: **{coverage['generated']}**",
        "",
        f"- Entries: **{coverage['total_entries']}**",
        f"- Registered societies (people, polities, dynasties): **{coverage['total_societies']}**",
        f"- Societies with no entry in any pillar: **{len(coverage['zero_coverage'])}**",
        f"- Open archaeology leads: **{len(coverage['archaeology_leads'])}**",
        "",
        "## Underrepresented groups",
        "",
        "The matrix tracks the full register, not only the groups that already have entries. "
        "A low covered-society count means the historical record is thin, not that the society is unimportant.",
        "",
        "### Ethnolinguistic families",
        "",
        "| Family | Societies | With >=1 entry | Pillar mentions | Priority |",
        "| :--- | ---: | ---: | ---: | :---: |",
    ]
    for row in coverage["underrepresented"]["families"]:
        lines.append(
            f"| {row['key']} | {row['societies']} | {row['covered_societies']} | "
            f"{row['pillar_mentions']} | {'yes' if row['underrepresented'] else ''} |"
        )
    lines += [
        "",
        "### Migration waves",
        "",
        "| Wave | Societies | With >=1 entry | Pillar mentions | Priority |",
        "| :--- | ---: | ---: | ---: | :---: |",
    ]
    for row in coverage["underrepresented"]["waves"]:
        lines.append(
            f"| {row['key']} | {row['societies']} | {row['covered_societies']} | "
            f"{row['pillar_mentions']} | {'yes' if row['underrepresented'] else ''} |"
        )

    lines += [
        "",
        "## Entries per pillar",
        "",
        "| Pillar | Entries |",
        "| :--- | ---: |",
    ]
    for row in coverage["pillar_totals"]:
        lines.append(f"| {row['id']} — {row['name']} | {row['entries']} |")

    lines += [
        "",
        "## 0/9 gaps",
        "",
        "These registered societies have no entry in any of the nine pillars. "
        "They are the highest-value starting points for new research.",
        "",
        "| Society | Family | Migration wave | Region |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for row in coverage["zero_coverage"]:
        lines.append(
            f"| {row['name_en']} (`{row['id']}`) | {row['ethnolinguistic_family']} | "
            f"{row['migration_wave']} | {', '.join(row['region']) or '—'} |"
        )
    if not coverage["zero_coverage"]:
        lines.append("| — | — | — | — |")

    legend = " · ".join(
        f"P{index} {name}" for index, (_, name) in enumerate(PILLARS, start=1)
    )
    lines += [
        "",
        "## Full matrix",
        "",
        "Cell values are the number of entries in that pillar that name the society, "
        "or a polity or dynasty belonging to it. "
        "`·` means zero.",
        "",
        f"Columns: {legend}.",
        "",
        "| Society | Family | Wave | " + " | ".join(f"P{index}" for index in range(1, 10)) + " | Score |",
        "| :--- | :--- | :--- | " + " | ".join(":---:" for _ in PILLAR_IDS) + " | :---: |",
    ]
    for row in coverage["matrix"]:
        cells = []
        for pillar_id in PILLAR_IDS:
            count = len(row["pillars"][pillar_id])
            cells.append(str(count) if count else "·")
        lines.append(
            f"| {row['name_en']} (`{row['id']}`) | {row['ethnolinguistic_family']} | "
            f"{row['migration_wave']} | " + " | ".join(cells) + f" | {row['score']}/9 |"
        )

    lines += [
        "",
        "## Open archaeology leads",
        "",
        "Entries flagged `archaeology_lead: true`. Region-level only: no coordinates are recorded.",
        "",
        "| Entry | Pillar | Region | Lead |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for lead in coverage["archaeology_leads"]:
        summary = re.sub(r"\s+", " ", lead["lead_text"]).strip()
        if len(summary) > 240:
            summary = summary[:237].rstrip() + "..."
        summary = summary.replace("|", "\\|")
        lines.append(
            f"| [{lead['title_en']}]({lead['path']}) | {lead['pillar']} | "
            f"{lead['region']} | {summary} |"
        )
    if not coverage["archaeology_leads"]:
        lines.append("| — | — | — | — |")

    lines += [
        "",
        "## Rebuild",
        "",
        "```bash",
        "python3 scripts/validate_entries.py",
        "python3 scripts/build_dataset.py",
        "```",
        "",
        "`dist/` is gitignored. `COVERAGE.md` is regenerated by the build and is committed so that gaps are visible in the repository.",
        "",
    ]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Feed graph artifact
# ---------------------------------------------------------------------------


def region_tokens(value: str) -> set[str]:
    text = value or ""
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"\bstrongest in\b", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"\bnationwide\b", " ", text, flags=re.IGNORECASE)
    pieces = re.split(r"[,;/&]|\band\b", text, flags=re.IGNORECASE)
    tokens = set()
    for piece in pieces:
        token = re.sub(r"[^a-z0-9]+", "-", piece.lower()).strip("-")
        if len(token) >= 3:
            tokens.add(token)
    return tokens


def build_feed_graph(entries: list[dict], entities: dict) -> dict:
    entity_by_id = {entity["id"]: entity for entity in entities["entities"]}
    utani = entity_by_id.get("utani", {})
    utani_pairs = {
        frozenset((pair["a"], pair["b"])): f"{pair['a']}~{pair['b']}"
        for pair in utani.get("pairs", [])
    }

    nodes = []
    node_lookup = {}
    for entry in entries:
        societies = entry_society_ids(entry)
        families = {
            entity_by_id[society].get("ethnolinguistic_family")
            for society in societies
            if society in entity_by_id
            and entity_by_id[society].get("ethnolinguistic_family")
        }
        node = {
            "id": entry["id"],
            "title_en": entry.get("title_en", ""),
            "title_sw": entry.get("title_sw", ""),
            "pillar": entry.get("pillar", ""),
            "region": entry.get("region", ""),
            "societies": sorted(societies),
            "ethnolinguistic_families": sorted(families),
            "development_themes": sorted(entry.get("development_themes", [])),
            "archaeology_lead": bool(entry.get("archaeology_lead")),
            "path": entry["path"],
        }
        nodes.append(node)
        node_lookup[entry["id"]] = node

    edges = []
    for i, left in enumerate(nodes):
        for right in nodes[i + 1 :]:
            reasons = []
            left_societies = set(left["societies"])
            right_societies = set(right["societies"])
            shared_societies = sorted(left_societies & right_societies)
            for society in shared_societies:
                reasons.append(f"shared_society:{society}")

            shared_regions = sorted(region_tokens(left["region"]) & region_tokens(right["region"]))
            for region in shared_regions:
                reasons.append(f"shared_region:{region}")

            shared_families = sorted(
                set(left["ethnolinguistic_families"]) & set(right["ethnolinguistic_families"])
            )
            for family in shared_families:
                reasons.append(f"shared_ethnolinguistic_family:{family}")

            shared_themes = sorted(
                set(left["development_themes"]) & set(right["development_themes"])
            )
            for theme in shared_themes:
                reasons.append(f"shared_development_theme:{theme}")

            utani_links = []
            for a in left_societies:
                for b in right_societies:
                    if a == b:
                        continue
                    link = utani_pairs.get(frozenset((a, b)))
                    if link and link not in utani_links:
                        utani_links.append(link)
            for link in sorted(utani_links):
                reasons.append(f"utani_pair:{link}")

            if not reasons:
                continue

            weight = (
                3 * len(shared_societies)
                + 2 * len(shared_regions)
                + 1 * len(shared_families)
                + 1 * len(shared_themes)
                + 4 * len(utani_links)
            )
            edges.append(
                {
                    "source": left["id"],
                    "target": right["id"],
                    "weight": weight,
                    "reasons": reasons,
                }
            )

    edges.sort(key=lambda edge: (-edge["weight"], edge["source"], edge["target"]))
    reason_counts = Counter(
        reason.split(":", 1)[0] for edge in edges for reason in edge["reasons"]
    )
    return {
        "generated": dt.date.today().isoformat(),
        "nodes": nodes,
        "edges": edges,
        "stats": {
            "node_count": len(nodes),
            "edge_count": len(edges),
            "reason_counts": dict(sorted(reason_counts.items())),
        },
    }


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> int:
    entities = json.loads(ENTITIES_PATH.read_text(encoding="utf-8"))
    register = json.loads(REGISTER_PATH.read_text(encoding="utf-8"))
    entries = load_entries()

    sqlite_summary = build_sqlite(entries, entities, register)

    coverage = build_coverage(entries, entities)
    COVERAGE_JSON.write_text(json.dumps(coverage, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    COVERAGE_MD.write_text(render_coverage_md(coverage), encoding="utf-8")

    feed_graph = build_feed_graph(entries, entities)
    FEED_GRAPH_JSON.write_text(
        json.dumps(feed_graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Built {sqlite_summary['path']} ({sqlite_summary['entries']} entries, "
          f"{sqlite_summary['entities']} entities, {sqlite_summary['sources']} sources, "
          f"{sqlite_summary['utani_pairs']} utani pairs)")
    print(f"Built {COVERAGE_JSON.relative_to(ROOT)} and {COVERAGE_MD.name}")
    print(f"Built {FEED_GRAPH_JSON.relative_to(ROOT)} "
          f"({feed_graph['stats']['node_count']} nodes, {feed_graph['stats']['edge_count']} edges)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
