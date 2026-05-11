from __future__ import annotations
from typing import Literal
from .models import Report, CheckResult, Severity


# Points allocated per group (total = 100)
GROUP_WEIGHTS = {
    "A": 20,  # frontmatter
    "B": 30,  # description
    "C": 20,  # body content
    "D": 10,  # bundled assets
    "E": 10,  # security (gating)
    "F": 10,  # activation prediction
}

# Per-check weight within group (equal split by default; override here)
CHECK_WEIGHTS: dict[str, float] = {}


def _group(check_id: str) -> str:
    return check_id[0]


def compute_score(results: list[CheckResult]) -> tuple[int, Literal["A", "B", "C", "D", "F"]]:
    group_checks: dict[str, list[CheckResult]] = {}
    for r in results:
        g = _group(r.check_id)
        group_checks.setdefault(g, []).append(r)

    security_failures = [r for r in results if _group(r.check_id) == "E" and not r.passed]
    if len(security_failures) >= 2:
        return 0, "F"

    total = 0.0
    for group, weight in GROUP_WEIGHTS.items():
        checks = group_checks.get(group, [])
        if not checks:
            total += weight
            continue
        passed = sum(1 for c in checks if c.passed)
        total += weight * (passed / len(checks))

    score = int(round(total))

    has_critical_ab = any(
        not r.passed and r.severity == Severity.CRITICAL and _group(r.check_id) in ("A", "B")
        for r in results
    )
    if has_critical_ab:
        score = min(score, 60)

    score = max(0, min(100, score))

    if score >= 90:
        grade: Literal["A", "B", "C", "D", "F"] = "A"
    elif score >= 80:
        grade = "B"
    elif score >= 70:
        grade = "C"
    elif score >= 60:
        grade = "D"
    else:
        grade = "F"

    return score, grade


def apply_score(report: Report) -> Report:
    report.score, report.grade = compute_score(report.results)
    return report
