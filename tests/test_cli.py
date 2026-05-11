"""Tests for CLI commands."""
from __future__ import annotations
from pathlib import Path
import json
import pytest
from click.testing import CliRunner
from skill_doctor.cli import cli


GOOD_SKILL = Path(__file__).parent.parent / "examples" / "good-skill"
BAD_SKILL = Path(__file__).parent.parent / "examples" / "bad-skill"


class TestLintCommand:
    def test_lint_good_skill(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["lint", str(GOOD_SKILL)])
        assert result.exit_code == 0
        assert "good-skill" in result.output

    def test_lint_bad_skill_shows_issues(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["lint", str(BAD_SKILL)])
        assert "CRITICAL" in result.output or "WARNING" in result.output

    def test_lint_json_output(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["lint", str(GOOD_SKILL), "--json"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "score" in data
        assert "results" in data
        assert data["skill_name"] == "good-skill"

    def test_lint_missing_skill(self, tmp_path):
        runner = CliRunner()
        result = runner.invoke(cli, ["lint", str(tmp_path / "nonexistent")])
        assert result.exit_code != 0

    def test_lint_min_score_exit(self):
        runner = CliRunner()
        result = runner.invoke(cli, ["lint", str(BAD_SKILL), "--min-score", "99"])
        assert result.exit_code == 1


class TestFixCommand:
    def test_fix_dry_run(self, tmp_path):
        import shutil
        skill_copy = tmp_path / "bad-skill"
        shutil.copytree(BAD_SKILL, skill_copy)
        runner = CliRunner()
        result = runner.invoke(cli, ["fix", str(skill_copy), "--tier", "1"])
        assert "Dry run" in result.output
        # Original should be unchanged (dry run)

    def test_fix_tier1_apply(self, tmp_path):
        import shutil
        skill_copy = tmp_path / "bad-skill"
        shutil.copytree(BAD_SKILL, skill_copy)
        runner = CliRunner()
        result = runner.invoke(cli, ["fix", str(skill_copy), "--tier", "1", "--apply"])
        assert result.exit_code == 0
