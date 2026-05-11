from __future__ import annotations
import time
from pathlib import Path
from typing import Literal
import yaml

from .models import Report, CheckResult, Severity, Location
from .scoring import apply_score
from .checks import (
    run_frontmatter_checks,
    run_description_checks,
    run_content_checks,
    run_asset_checks,
    run_security_checks,
)
from .checks.activation import run_activation_checks


def _parse_skill_file(skill_file: Path) -> tuple[dict | None, str]:
    """Return (frontmatter_dict, body_text). frontmatter is None if missing/broken."""
    text = skill_file.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return None, text
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None, text
    try:
        fm = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return None, text
    return fm, parts[2]


def lint_skill(
    skill_path: Path,
    target: Literal["claude", "codex"] = "claude",
    include_activation: bool = False,
) -> Report:
    t0 = time.monotonic()
    skill_path = Path(skill_path).resolve()
    skill_file = skill_path / "SKILL.md"

    if not skill_file.exists():
        return Report(
            skill_path=skill_path,
            skill_name=skill_path.name,
            target=target,
            score=0,
            grade="F",
            results=[
                CheckResult(
                    check_id="A01",
                    severity=Severity.CRITICAL,
                    title="Frontmatter present",
                    passed=False,
                    message="SKILL.md not found",
                    location=Location(file=skill_file),
                )
            ],
            duration_ms=0,
        )

    fm, body = _parse_skill_file(skill_file)
    description = (fm or {}).get("description", "") if fm else ""

    results: list[CheckResult] = []
    results.extend(run_frontmatter_checks(skill_path, fm, skill_file))
    if description:
        results.extend(run_description_checks(skill_file, description, body))
    results.extend(run_content_checks(skill_path, skill_file, fm or {}, body))
    results.extend(run_asset_checks(skill_path, skill_file, body))
    results.extend(run_security_checks(skill_path, skill_file, body))
    if include_activation:
        results.extend(run_activation_checks(skill_path, skill_file))

    report = Report(
        skill_path=skill_path,
        skill_name=(fm or {}).get("name", skill_path.name),
        target=target,
        results=results,
        duration_ms=int((time.monotonic() - t0) * 1000),
    )
    apply_score(report)
    return report
