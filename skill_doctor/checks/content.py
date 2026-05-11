from __future__ import annotations
import re
from pathlib import Path
from ..models import CheckResult, Severity, Location

ABS_PATH_RE = re.compile(r"(/Users/[^\s\)\"']+|C:\\[^\s\)\"']+)", re.I)
BROKEN_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
IMPERATIVE_VERBS_RE = re.compile(
    r"^(add|analyze|avoid|build|call|check|clean|configure|copy|create|define|delete|"
    r"deploy|describe|do|edit|enable|ensure|export|fetch|fix|generate|get|go|handle|"
    r"include|install|list|make|move|open|parse|place|provide|pull|push|read|remove|"
    r"replace|require|return|run|save|set|show|specify|start|stop|test|update|use|"
    r"validate|verify|watch|write)\b",
    re.I | re.MULTILINE,
)
EXAMPLE_SECTION_RE = re.compile(r"^#+\s*(example|use case|usage|sample)", re.I | re.MULTILINE)


def _ok(cid, sev, title, **kw):
    return CheckResult(check_id=cid, severity=sev, title=title, passed=True, message="OK", **kw)


def _fail(cid, sev, title, msg, **kw):
    return CheckResult(check_id=cid, severity=sev, title=title, passed=False, message=msg, **kw)


def run_content_checks(skill_path: Path, skill_file: Path, fm: dict, body: str) -> list[CheckResult]:
    results: list[CheckResult] = []
    loc = Location(file=skill_file)
    lines = body.splitlines()

    # C01 — body content exists
    if not body.strip():
        results.append(_fail("C01", Severity.WARNING, "Body content present",
                             "SKILL.md has no content beyond frontmatter", location=loc))
    else:
        results.append(_ok("C01", Severity.WARNING, "Body content present"))

    # C02 — first H1 matches skill name (title-cased)
    name = fm.get("name", "")
    expected_h1 = name.replace("-", " ").title()
    h1_match = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    if h1_match:
        actual = h1_match.group(1).strip()
        if actual.lower() != expected_h1.lower():
            results.append(_fail("C02", Severity.WARNING, "First H1 matches skill name",
                                 f"H1 is '{actual}', expected '{expected_h1}'",
                                 auto_fixable=True, fix_tier=1, location=loc))
        else:
            results.append(_ok("C02", Severity.WARNING, "First H1 matches skill name"))
    else:
        results.append(_fail("C02", Severity.WARNING, "First H1 matches skill name",
                             "No H1 heading found in body",
                             auto_fixable=True, fix_tier=1, location=loc))

    # C03 — body ≤ 500 lines
    if len(lines) > 500:
        results.append(_fail("C03", Severity.WARNING, "Body ≤ 500 lines",
                             f"Body is {len(lines)} lines; consider splitting into references/",
                             location=loc))
    else:
        results.append(_ok("C03", Severity.WARNING, "Body ≤ 500 lines"))

    # C04 — scripts/ references resolve
    scripts_dir = skill_path / "scripts"
    script_refs = re.findall(r"scripts/([^\s\)\]\"']+)", body)
    broken = []
    for ref in script_refs:
        if not (skill_path / "scripts" / ref).exists():
            broken.append(ref)
    if broken:
        results.append(_fail("C04", Severity.WARNING, "scripts/ references resolve",
                             f"Broken script refs: {', '.join(broken)}", location=loc))
    else:
        results.append(_ok("C04", Severity.WARNING, "scripts/ references resolve"))

    # C05 — no broken relative markdown links
    broken_links = []
    for m in BROKEN_LINK_RE.finditer(body):
        href = m.group(2)
        if href.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = (skill_path / href).resolve()
        if not target.exists():
            broken_links.append(href)
    if broken_links:
        results.append(_fail("C05", Severity.WARNING, "No broken relative links",
                             f"Broken links: {', '.join(broken_links[:5])}",
                             location=loc))
    else:
        results.append(_ok("C05", Severity.WARNING, "No broken relative links"))

    # C06 — no absolute filesystem paths
    abs_paths = ABS_PATH_RE.findall(body)
    if abs_paths:
        results.append(_fail("C06", Severity.WARNING, "No absolute filesystem paths",
                             f"Found absolute paths: {', '.join(abs_paths[:3])}",
                             auto_fixable=True, fix_tier=1, location=loc))
    else:
        results.append(_ok("C06", Severity.WARNING, "No absolute filesystem paths"))

    # C07 — example/use-case section
    if not EXAMPLE_SECTION_RE.search(body):
        results.append(_fail("C07", Severity.WARNING, "Example or Use Case section present",
                             "No Examples / Use Cases / Usage section found",
                             auto_fixable=True, fix_tier=2, location=loc))
    else:
        results.append(_ok("C07", Severity.WARNING, "Example or Use Case section present"))

    # C08 — imperative-voice ratio ≥ 0.4
    instruction_lines = [l for l in lines if l.strip() and not l.strip().startswith("#")]
    imperative_count = sum(1 for l in instruction_lines if IMPERATIVE_VERBS_RE.match(l.strip()))
    if instruction_lines:
        ratio = imperative_count / len(instruction_lines)
        if ratio < 0.4:
            results.append(_fail("C08", Severity.INFO, "Imperative voice ratio ≥ 0.4",
                                 f"Imperative ratio is {ratio:.2f} ({imperative_count}/{len(instruction_lines)} lines)",
                                 auto_fixable=True, fix_tier=2, location=loc))
        else:
            results.append(_ok("C08", Severity.INFO, "Imperative voice ratio ≥ 0.4"))
    else:
        results.append(_ok("C08", Severity.INFO, "Imperative voice ratio ≥ 0.4"))

    return results
