"""Tests for the source-audit rule in scripts/validate_entries.py.

Each test runs the real validator as a subprocess against a small temporary
repository, so it covers the same path as CI.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
AUDIT = Path("docs/source-audits/iliffe-1979-audit.md")
ENTRY_ID = "test-shrine"
PASSED = "\n**Result:** passed. Corrections applied.\n"

ENTRY = """---
id: {entry_id}
title_en: "Test shrine"
title_sw: "Mahali pa majaribio"
pillar: 04-spirituality
country: Tanzania
region: "Singida"
era_label: "19th century"
status: {status}
evidence_tiers:
  - secondary-synthesis
provenance: fetched
source_ids:
{sources}
last_updated: "2026-12-28"
---

## Overview (English)
## Muhtasari (Kiswahili)
## Developmental Trajectory & Inflection Points
## Archaeology & Field Research Leads
## Sources & Attribution
"""


def source(source_id: str) -> dict:
    return {
        "id": source_id,
        "title": "Test source",
        "type": "book",
        "genre": "history",
        "evidence_tier": "secondary-synthesis",
        "access": "consulted-copy",
        "rights": "in-copyright",
        "status": "verified",
    }


class SourceAuditRuleTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ("scripts/validate_entries.py", "schema/entry.schema.json"):
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(REPO / name, self.root / name)
        sources = [source("iliffe-1979"), source("other-1980")]
        self.write("sources/register.json", json.dumps({"count": 2, "sources": sources}))
        self.write("taxonomy/entities.json", json.dumps({"count": 0, "entities": []}))

    def write(self, name, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def validate(self, status="active-research", sources=("iliffe-1979",), audit=None):
        source_lines = "\n".join(f"  - {sid}" for sid in sources)
        entry = ENTRY.format(entry_id=ENTRY_ID, status=status, sources=source_lines)
        self.write(f"pillars/04-spirituality/{ENTRY_ID}.md", entry)
        if audit is not None:
            self.write(AUDIT, audit)
        return subprocess.run(
            [sys.executable, str(self.root / "scripts/validate_entries.py")],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def assertRejected(self, result):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("no audit section", result.stdout)

    def assertAccepted(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_unaudited_active_research_entry_is_rejected(self):
        self.assertRejected(self.validate(audit=f"## Entry: some-other-entry\n{PASSED}"))

    def test_higher_statuses_cannot_bypass_the_audit(self):
        for status in ("peer-reviewed", "living"):
            with self.subTest(status=status):
                self.assertRejected(self.validate(status=status, audit="# Audit\n"))

    def test_missing_audit_file_is_rejected(self):
        self.assertRejected(self.validate())

    def test_longer_entry_id_does_not_count(self):
        self.assertRejected(self.validate(audit=f"## Entry: {ENTRY_ID}-extended\n{PASSED}"))

    def test_mention_outside_a_section_heading_does_not_count(self):
        self.assertRejected(self.validate(audit=f"## Entries awaiting audit\n\n- `{ENTRY_ID}`\n{PASSED}"))

    def test_near_miss_headings_do_not_count(self):
        for heading in (
            f"### Entry: {ENTRY_ID}",
            f"See ## Entry: {ENTRY_ID}",
            f"## Entry: {ENTRY_ID} (pending)",
            f"## {ENTRY_ID}",
        ):
            with self.subTest(heading=heading):
                self.assertRejected(self.validate(audit=f"{heading}\n{PASSED}"))

    def test_section_must_record_a_pass_of_its_own(self):
        heading = f"## Entry: {ENTRY_ID}\n"
        for audit in (
            heading,
            f"{heading}\n**Result:** failed. Corrections not applied.\n",
            f"{heading}\n## Entry: some-other-entry\n{PASSED}",
            f"<!--\n{heading}{PASSED}-->\n",
            f"```\n{heading}{PASSED}```\n",
        ):
            with self.subTest(audit=audit):
                self.assertRejected(self.validate(audit=audit))

    def test_every_cited_source_is_checked(self):
        for sources in (("other-1980", "iliffe-1979"), ("iliffe-1979", "other-1980")):
            with self.subTest(sources=sources):
                self.assertRejected(self.validate(sources=sources, audit="# Audit\n"))

    def test_front_matter_cannot_silently_drop_a_source(self):
        for sources in (
            ("iliffe-1979\nsource_ids:\n  - other-1980",),
            ("other-1980\n- iliffe-1979",),
        ):
            with self.subTest(sources=sources):
                result = self.validate(sources=sources)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn("Frontmatter parse error", result.stdout)

    def test_audited_entry_is_accepted(self):
        self.assertAccepted(self.validate(audit=f"# Audit\n\n## Entry: {ENTRY_ID}  \n{PASSED}"))

    def test_seed_entry_needs_no_audit(self):
        self.assertAccepted(self.validate(status="seed"))

    def test_source_without_audit_requirement_is_accepted(self):
        self.assertAccepted(self.validate(sources=("other-1980",)))


if __name__ == "__main__":
    unittest.main()
