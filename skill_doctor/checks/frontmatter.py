from __future__ import annotations
import re
from pathlib import Path
from ..models import CheckResult, Severity, Location

KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
KNOWN_KEYS = {"name", "description", "compatibility", "version", "author", "tags", "target"}


def _ok(check_id: str, severity: Severity, title: str, **kw) -> CheckResult:
    return CheckResult(check_id=check_id, severity=severity, title=title, passed=True,
                       message="OK", **kw)


def _fail(check_id: str, severity: Severity, title: str, message: str, **kw) -> CheckResult:
    return CheckResult(check_id=check_id, severity=severity, title=title, passed=False,
                       message=message, **kw)


def run_frontmatter_checks(skill_path: Path, fm: dict | None, skill_file: Path) -> list[CheckResult]:
    results: list[CheckResult] = []
    loc = Location(file=skill_file)

    # A01 — frontmatter exists and parses
    if fm is None:
        results.append(_fail("A01", Severity.CRITICAL, "Frontmatter present",
                             "No YAML frontmatter found in SKILL.md", location=loc))
        return results
    results.append(_ok("A01", Severity.CRITICAL, "Frontmatter present"))

    # A02 — name present
    name = fm.get("name", "")
    if not name:
        results.append(_fail("A02", Severity.CRITICAL, "name field present",
                             "`name` is missing or empty", location=loc))
    else:
        results.append(_ok("A02", Severity.CRITICAL, "name field present"))

    # A03 — name is kebab-case
    if name and not KEBAB_RE.match(str(name)):
        results.append(_fail("A03", Severity.CRITICAL, "name is kebab-case",
                             f"`name` '{name}' is not kebab-case ASCII",
                             auto_fixable=True, fix_tier=1, location=loc))
    else:
        results.append(_ok("A03", Severity.CRITICAL, "name is kebab-case"))

    # A04 — name matches folder
    folder_name = skill_path.name
    if name and str(name) != folder_name:
        results.append(_fail("A04", Severity.CRITICAL, "name matches folder",
                             f"`name` '{name}' != folder '{folder_name}'",
                             auto_fixable=True, fix_tier=1, location=loc))
    else:
        results.append(_ok("A04", Severity.CRITICAL, "name matches folder"))

    # A05 — description present
    desc = fm.get("description", "")
    if not desc:
        results.append(_fail("A05", Severity.CRITICAL, "description field present",
                             "`description` is missing or empty", location=loc))
    else:
        results.append(_ok("A05", Severity.CRITICAL, "description field present"))

    # A06 — no unknown keys
    unknown = set(fm.keys()) - KNOWN_KEYS
    if unknown:
        results.append(_fail("A06", Severity.WARNING, "No unknown frontmatter keys",
                             f"Unknown keys: {', '.join(sorted(unknown))}",
                             location=loc))
    else:
        results.append(_ok("A06", Severity.WARNING, "No unknown frontmatter keys"))

    # A07 — compatibility is a list if present
    compat = fm.get("compatibility")
    if compat is not None and not isinstance(compat, list):
        results.append(_fail("A07", Severity.WARNING, "compatibility is a list",
                             f"`compatibility` should be a list, got {type(compat).__name__}",
                             auto_fixable=True, fix_tier=1, location=loc))
    else:
        results.append(_ok("A07", Severity.WARNING, "compatibility is a list"))

    return results
