#!/usr/bin/env python3
"""Validate Nirudishe Markdown historical entries against schema rules.

Uses only the Python standard library so it runs effortlessly in CI and locally.

Checks, in order:
  1. sources/register.json and taxonomy/entities.json are structurally sound
     and internally consistent (unique ids, known cross-references).
  2. Every pillars/**/*.md entry matches schema/entry.schema.json.
  3. Entry front matter references only known source ids and known entities.
  4. Provenance discipline: content derived from model recall may never be
     promoted above `seed`, because it has not been checked against a source.
  5. Source audits: an entry citing a source listed in AUDITED_SOURCES stays at
     `seed` until that source's audit file has a section for the entry recording a pass.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILLARS_DIR = ROOT / "pillars"
SCHEMA_PATH = ROOT / "schema" / "entry.schema.json"
REGISTER_PATH = ROOT / "sources" / "register.json"
ENTITIES_PATH = ROOT / "taxonomy" / "entities.json"

REQUIRED_SECTIONS = [
    "## Overview (English)",
    "## Muhtasari (Kiswahili)",
    "## Developmental Trajectory & Inflection Points",
    "## Archaeology & Field Research Leads",
    "## Sources & Attribution",
]

PROVENANCE_TOKENS = {"fetched", "bibliographic", "model-recall"}
# Statuses that assert a human has checked the content against evidence.
EVIDENCE_REQUIRED_STATUSES = {"peer-reviewed", "living"}
# Sources whose citations must be audited entry by entry, and their audit files.
# An audited entry has its own section there: a `## Entry: <entry id>` heading and
# a `**Result:** passed` line.
AUDITED_SOURCES = {
    "iliffe-1979": ROOT / "docs" / "source-audits" / "iliffe-1979-audit.md",
}
# Entity kinds an entry may list in `societies`.
SOCIETY_KINDS = {"people", "polity", "dynasty"}
# Entity kinds an entry may list in `institutions`.
INSTITUTION_KINDS = {"institution"}


def parse_simple_yaml(frontmatter: str) -> dict:
    data = {}
    current_key = None
    for raw_line in frontmatter.splitlines():
        line = raw_line.rstrip()
        if not line or line.lstrip().startswith("#"):
            continue
        if re.match(r"^\s+-\s+", line):
            if current_key is None or not isinstance(data.get(current_key), list):
                raise ValueError(f"List item without parent key: {line}")
            val = re.sub(r"^\s+-\s+", "", line).strip().strip('"').strip("'")
            data[current_key].append(val)
            continue
        if ":" in line:
            key, val = line.split(":", 1)
            key = key.strip()
            if key in data:
                raise ValueError(f"Duplicate key: {key}")
            val = val.strip()
            if val == "":
                data[key] = []
                current_key = key
            else:
                current_key = key
                if val.lower() == "true":
                    data[key] = True
                elif val.lower() == "false":
                    data[key] = False
                elif val.lower() == "null":
                    data[key] = None
                elif re.fullmatch(r"-?\d+", val):
                    data[key] = int(val)
                else:
                    data[key] = val.strip('"').strip("'")
        else:
            raise ValueError(f"Unrecognised line: {line}")
    return data


def load_json(path: Path, label: str, errors: list[str]):
    if not path.exists():
        errors.append(f"Missing {label} at {path.relative_to(ROOT)}")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        errors.append(f"{label} is not valid JSON: {exc}")
        return None


def check_registry(errors: list[str]):
    """Structural checks for the source register and entity registry."""
    register = load_json(REGISTER_PATH, "source register", errors)
    entities = load_json(ENTITIES_PATH, "entity registry", errors)
    if register is None or entities is None:
        return set(), {}

    reg_sources = register.get("sources", [])
    if register.get("count") != len(reg_sources):
        errors.append(
            f"register 'count' is {register.get('count')} but contains {len(reg_sources)} sources"
        )

    src_ids = set()
    for src in reg_sources:
        sid = src.get("id")
        if not sid:
            errors.append("register source without an 'id'")
            continue
        if sid in src_ids:
            errors.append(f"register: duplicate source id '{sid}'")
        src_ids.add(sid)
        for field in ("title", "type", "genre", "evidence_tier", "access", "rights", "status"):
            if not src.get(field):
                errors.append(f"register '{sid}': missing '{field}'")

    ents = entities.get("entities", [])
    if entities.get("count") != len(ents):
        errors.append(
            f"entities 'count' is {entities.get('count')} but contains {len(ents)} entities"
        )

    ent_by_id = {}
    for ent in ents:
        eid = ent.get("id")
        if not eid:
            errors.append("entity without an 'id'")
            continue
        if eid in ent_by_id:
            errors.append(f"entities: duplicate entity id '{eid}'")
        ent_by_id[eid] = ent

    for ent in ents:
        for sid in ent.get("sources", []):
            if sid not in src_ids:
                errors.append(f"entity '{ent.get('id')}': unknown source id '{sid}'")

    for src in reg_sources:
        for pid in src.get("peoples", []):
            if pid not in ent_by_id:
                errors.append(f"register '{src.get('id')}': unknown people id '{pid}'")

    # Institution records (e.g. utani) list the parties they bind.
    for ent in ents:
        for pair in ent.get("pairs", []) or []:
            for side in ("a", "b"):
                party = pair.get(side)
                if party not in ent_by_id:
                    errors.append(
                        f"entity '{ent.get('id')}': pair references unknown entity '{party}'"
                    )
            if pair.get("source") not in src_ids:
                errors.append(
                    f"entity '{ent.get('id')}': pair cites unknown source '{pair.get('source')}'"
                )

    return src_ids, ent_by_id


def audited_entry_ids(audit_path: Path) -> set[str]:
    """Entry ids whose own section in a source audit file records a pass."""
    if not audit_path.exists():
        return set()
    text = audit_path.read_text(encoding="utf-8")
    text = re.sub(r"<!--.*?-->|^```.*?^```", "", text, flags=re.DOTALL | re.MULTILINE)
    audited = set()
    for section in re.split(r"^(?=## )", text, flags=re.MULTILINE):
        heading = re.match(r"## Entry: ([a-z0-9-]+)[ \t]*(?:\n|$)", section)
        if heading and re.search(r"^\*\*Result:\*\* passed\b", section, re.MULTILINE):
            audited.add(heading.group(1))
    return audited


def check_source_audits(meta: dict) -> list[str]:
    """Entries above `seed` need an audit section for every audited source they cite."""
    source_ids = meta.get("source_ids")
    if meta.get("status") == "seed" or not isinstance(source_ids, list):
        return []
    return [
        f"status '{meta.get('status')}' is not allowed: it cites '{sid}' but has no audit section "
        f"'## Entry: {meta.get('id')}' with '**Result:** passed' in {AUDITED_SOURCES[sid].relative_to(ROOT).as_posix()}"
        for sid in source_ids
        if sid in AUDITED_SOURCES and meta.get("id") not in audited_entry_ids(AUDITED_SOURCES[sid])
    ]


def validate_file(md_path: Path, schema: dict, src_ids: set, ent_by_id: dict) -> list[str]:
    errors = []
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return ["Missing YAML frontmatter opening '---'"]
    parts = text.split("---\n", 2)
    if len(parts) < 3:
        return ["Unclosed YAML frontmatter"]

    try:
        meta = parse_simple_yaml(parts[1])
    except Exception as exc:
        return [f"Frontmatter parse error: {exc}"]

    body = parts[2]

    for req in schema["required"]:
        if req not in meta or meta[req] in (None, "", []):
            errors.append(f"Missing required metadata field: '{req}'")

    props = schema["properties"]
    if "pillar" in meta:
        allowed_pillars = props["pillar"]["enum"]
        if meta["pillar"] not in allowed_pillars:
            errors.append(f"Invalid pillar '{meta['pillar']}'. Expected one of {allowed_pillars}")
        elif md_path.parent.name != meta["pillar"]:
            errors.append(
                f"Folder mismatch: file is in '{md_path.parent.name}' but frontmatter pillar is '{meta['pillar']}'"
            )

    if "status" in meta:
        allowed_status = props["status"]["enum"]
        if meta["status"] not in allowed_status:
            errors.append(f"Invalid status '{meta['status']}'. Expected one of {allowed_status}")

    if "evidence_tiers" in meta:
        allowed_tiers = set(props["evidence_tiers"]["items"]["enum"])
        tiers = meta["evidence_tiers"]
        if not isinstance(tiers, list) or not tiers:
            errors.append("'evidence_tiers' must be a non-empty list")
        else:
            invalid = [t for t in tiers if t not in allowed_tiers]
            if invalid:
                errors.append(f"Invalid evidence_tiers: {invalid}")

    if "last_updated" in meta:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(meta["last_updated"])):
            errors.append(f"Invalid last_updated format '{meta['last_updated']}' (expected YYYY-MM-DD)")

    # --- source register references -------------------------------------------------
    if "source_ids" in meta:
        ids = meta["source_ids"]
        if not isinstance(ids, list) or not ids:
            errors.append("'source_ids' must be a non-empty list")
        else:
            unknown = [s for s in ids if s not in src_ids]
            if unknown:
                errors.append(f"Unknown source_ids (not in sources/register.json): {unknown}")
    elif "provenance" in meta:
        errors.append("'provenance' is set but 'source_ids' is missing")

    # --- entity references -----------------------------------------------------------
    if "societies" in meta:
        socs = meta["societies"]
        if not isinstance(socs, list):
            errors.append("'societies' must be a list of entity ids")
        else:
            for sid in socs:
                ent = ent_by_id.get(sid)
                if ent is None:
                    errors.append(f"Unknown society id '{sid}' (see taxonomy/entities.json)")
                elif ent.get("kind") not in SOCIETY_KINDS:
                    errors.append(
                        f"'{sid}' is a {ent.get('kind')}, but societies[] expects one of {sorted(SOCIETY_KINDS)}"
                    )

    if "institutions" in meta:
        insts = meta["institutions"]
        if not isinstance(insts, list):
            errors.append("'institutions' must be a list of entity ids")
        else:
            for iid in insts:
                ent = ent_by_id.get(iid)
                if ent is None:
                    errors.append(f"Unknown institution id '{iid}' (see taxonomy/entities.json)")
                elif ent.get("kind") not in INSTITUTION_KINDS:
                    errors.append(
                        f"'{iid}' is a {ent.get('kind')}, but institutions[] expects one of {sorted(INSTITUTION_KINDS)}"
                    )

    # --- provenance discipline --------------------------------------------------------
    if "provenance" in meta:
        raw = str(meta["provenance"])
        tokens = {t.strip() for t in re.split(r"[+,]", raw) if t.strip()}
        unknown_tokens = tokens - PROVENANCE_TOKENS
        if unknown_tokens:
            errors.append(
                f"Unknown provenance token(s) {sorted(unknown_tokens)}; expected subset of {sorted(PROVENANCE_TOKENS)}"
            )
        if "model-recall" in tokens and meta.get("status") in EVIDENCE_REQUIRED_STATUSES:
            errors.append(
                f"status '{meta.get('status')}' is not allowed while provenance includes 'model-recall'"
            )

    errors.extend(check_source_audits(meta))

    for sec in REQUIRED_SECTIONS:
        if sec not in body:
            errors.append(f"Missing required section heading: '{sec}'")

    return errors


def main() -> int:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    registry_errors: list[str] = []
    src_ids, ent_by_id = check_registry(registry_errors)
    if registry_errors:
        print("FAIL: registry")
        for e in registry_errors:
            print(f"  - {e}")
        print(f"\nRegistry validation failed with {len(registry_errors)} error(s).")
        return 1
    print(f"OK:   sources/register.json ({len(src_ids)} sources)")
    print(f"OK:   taxonomy/entities.json ({len(ent_by_id)} entities)")

    md_files = sorted(PILLARS_DIR.rglob("*.md"))
    if not md_files:
        print("No Markdown entries found under pillars/.")
        return 0

    all_errors = 0
    seen_ids = set()
    for path in md_files:
        rel = path.relative_to(ROOT)
        errs = validate_file(path, schema, src_ids, ent_by_id)
        # Check duplicate IDs
        text = path.read_text(encoding="utf-8")
        m = re.search(r"^id:\s*(.+)$", text, re.MULTILINE)
        if m:
            entry_id = m.group(1).strip().strip('"').strip("'")
            if entry_id in seen_ids:
                errs.append(f"Duplicate entry id: '{entry_id}'")
            seen_ids.add(entry_id)

        if errs:
            all_errors += len(errs)
            print(f"FAIL: {rel}")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"OK:   {rel}")

    if all_errors:
        print(f"\nValidation failed with {all_errors} error(s).")
        return 1
    print(f"\nAll {len(md_files)} entry file(s) passed validation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
