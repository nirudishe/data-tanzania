#!/usr/bin/env python3
"""Validate Nirudishe Markdown historical entries against schema rules.

Uses only the Python standard library so it runs effortlessly in CI and locally.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PILLARS_DIR = ROOT / "pillars"
SCHEMA_PATH = ROOT / "schema" / "entry.schema.json"

REQUIRED_SECTIONS = [
    "## Overview (English)",
    "## Muhtasari (Kiswahili)",
    "## Developmental Trajectory & Inflection Points",
    "## Archaeology & Field Research Leads",
    "## Sources & Attribution",
]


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
    return data


def validate_file(md_path: Path, schema: dict) -> list[str]:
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

    for sec in REQUIRED_SECTIONS:
        if sec not in body:
            errors.append(f"Missing required section heading: '{sec}'")

    return errors


def main() -> int:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    md_files = sorted(PILLARS_DIR.rglob("*.md"))
    if not md_files:
        print("No Markdown entries found under pillars/.")
        return 0

    all_errors = 0
    seen_ids = set()
    for path in md_files:
        rel = path.relative_to(ROOT)
        errs = validate_file(path, schema)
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
