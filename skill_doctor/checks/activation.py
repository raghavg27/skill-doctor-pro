from __future__ import annotations
from pathlib import Path
from ..models import CheckResult, Severity, Location

# F group checks require LLM API — stubs that indicate "not run"


def _skip(cid, title):
    return CheckResult(check_id=cid, severity=Severity.INFO, title=title,
                       passed=True, message="Skipped (requires --test flag + API key)")


def run_activation_checks(skill_path: Path, skill_file: Path) -> list[CheckResult]:
    return [
        _skip("F01", "Trigger rate ≥ 0.7 on should-trigger queries"),
        _skip("F02", "False-positive rate ≤ 0.2 on should-not-trigger queries"),
        _skip("F03", "No description-overlap conflict with sibling skills"),
    ]
