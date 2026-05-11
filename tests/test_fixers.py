"""Tests for Tier 1 fix engine."""
from __future__ import annotations
import tempfile
from pathlib import Path
import yaml
import pytest

from skill_doctor.lint import lint_skill
from skill_doctor.fixers.tier1 import apply_tier1_fixes


def make_skill(tmp_path: Path, name: str, content: str) -> Path:
    skill_dir = tmp_path / name
    skill_dir.mkdir(parents=True, exist_ok=True)
    (skill_dir / "SKILL.md").write_text(content)
    return skill_dir


class TestTier1Fixer:
    def test_fix_kebab_case_name(self, tmp_path):
        skill_dir = make_skill(tmp_path, "My Skill",
            "---\nname: My Skill\ndescription: test desc\n---\nbody")
        # Rename dir to match
        fixed_dir = tmp_path / "My Skill"
        report = lint_skill(fixed_dir)
        changes = apply_tier1_fixes(fixed_dir, report, dry_run=True)
        assert any("A03" in c for c in changes)

    def test_fix_absolute_paths(self, tmp_path):
        skill_dir = make_skill(tmp_path, "path-skill",
            "---\nname: path-skill\ndescription: test\n---\n"
            "See /Users/johndoe/projects/file.txt for details.")
        report = lint_skill(skill_dir)
        changes = apply_tier1_fixes(skill_dir, report, dry_run=False)
        content = (skill_dir / "SKILL.md").read_text()
        assert "/Users/johndoe" not in content
        assert "~" in content

    def test_fix_compat_to_list(self, tmp_path):
        skill_dir = make_skill(tmp_path, "compat-skill",
            "---\nname: compat-skill\ndescription: test desc\ncompatibility: claude-3\n---\nbody")
        report = lint_skill(skill_dir)
        a07 = next((r for r in report.results if r.check_id == "A07"), None)
        if a07 and not a07.passed:
            changes = apply_tier1_fixes(skill_dir, report, dry_run=False)
            assert any("A07" in c for c in changes)
            content = (skill_dir / "SKILL.md").read_text()
            parts = content.split("---", 2)
            fm = yaml.safe_load(parts[1])
            assert isinstance(fm["compatibility"], list)

    def test_backup_created(self, tmp_path):
        skill_dir = make_skill(tmp_path, "path-skill2",
            "---\nname: path-skill2\ndescription: test\n---\n"
            "See /Users/foo/bar.txt here.")
        report = lint_skill(skill_dir)
        apply_tier1_fixes(skill_dir, report, dry_run=False)
        backup = tmp_path / ".skill-doctor-backup" / "path-skill2"
        assert backup.exists()
