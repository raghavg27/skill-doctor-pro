from __future__ import annotations
import re
from pathlib import Path
from ..models import CheckResult, Severity, Location

WHEN_RE = re.compile(r"\b(use when|use this skill when|trigger when|whenever|if the user)\b", re.I)
ACTION_VERBS = re.compile(
    r"^(analyze|audit|build|check|clean|compare|convert|create|debug|detect|diagnose|"
    r"display|download|enforce|explain|export|extract|fetch|find|fix|format|generate|"
    r"help|identify|import|inspect|install|lint|list|load|manage|monitor|parse|process|"
    r"provide|publish|read|refactor|rename|report|rewrite|run|scan|search|set|show|"
    r"suggest|test|transform|validate|verify|watch|write)\b",
    re.I,
)
PUSHY_RE = re.compile(
    r"\b(always use|invoke this|use this skill|trigger this|activate this|"
    r"call this skill|use this tool|invoke this skill)\b",
    re.I,
)
PASSIVE_OPENER_RE = re.compile(r"^(this skill|a skill that)\b", re.I)
FIRST_PERSON_RE = re.compile(r"\b(I will|I help|I can|I am|I'll)\b")
INTERNAL_URL_RE = re.compile(r"https?://[^\s]*\.anthropic\.com[^\s]*internal[^\s]*", re.I)
SECRET_URL_RE = re.compile(r"https?://localhost|https?://127\.0\.0\.", re.I)


def _ok(check_id, severity, title, **kw):
    return CheckResult(check_id=check_id, severity=severity, title=title, passed=True,
                       message="OK", **kw)


def _fail(check_id, severity, title, message, **kw):
    return CheckResult(check_id=check_id, severity=severity, title=title, passed=False,
                       message=message, **kw)


def run_description_checks(skill_file: Path, description: str, body: str) -> list[CheckResult]:
    results: list[CheckResult] = []
    loc = Location(file=skill_file)
    desc = description.strip()

    # B01 — length 30-1024
    length = len(desc)
    if length < 30:
        results.append(_fail("B01", Severity.CRITICAL, "Description length 30–1024 chars",
                             f"Description too short ({length} chars, min 30)",
                             auto_fixable=True, fix_tier=2, location=loc))
    elif length > 1024:
        results.append(_fail("B01", Severity.CRITICAL, "Description length 30–1024 chars",
                             f"Description too long ({length} chars, max 1024) — will be truncated by skillListingBudgetFraction",
                             auto_fixable=True, fix_tier=2, location=loc))
    else:
        results.append(_ok("B01", Severity.CRITICAL, "Description length 30–1024 chars"))

    # B02 — WHEN-to-trigger language
    if not WHEN_RE.search(desc):
        results.append(_fail("B02", Severity.CRITICAL, "Contains trigger-condition language",
                             "No 'use when', 'trigger when', 'whenever', or 'if the user' found",
                             auto_fixable=True, fix_tier=2, location=loc))
    else:
        results.append(_ok("B02", Severity.CRITICAL, "Contains trigger-condition language"))

    # B03 — action verb in first 30 words
    first_30 = " ".join(desc.split()[:30])
    if not ACTION_VERBS.search(first_30):
        results.append(_fail("B03", Severity.CRITICAL, "Action verb in first 30 words",
                             "No recognized action verb found in opening words",
                             auto_fixable=True, fix_tier=2, location=loc))
    else:
        results.append(_ok("B03", Severity.CRITICAL, "Action verb in first 30 words"))

    # B04 — pushy trigger phrase
    if not PUSHY_RE.search(desc):
        results.append(_fail("B04", Severity.WARNING, "Contains pushy trigger phrase",
                             "Anthropic recommends explicit self-referential trigger like 'use this skill when'",
                             auto_fixable=True, fix_tier=2, location=loc))
    else:
        results.append(_ok("B04", Severity.WARNING, "Contains pushy trigger phrase"))

    # B05 — no passive opener
    if PASSIVE_OPENER_RE.match(desc):
        results.append(_fail("B05", Severity.WARNING, "No passive opener",
                             "Description starts with 'This skill' or 'A skill that' — use active voice",
                             auto_fixable=True, fix_tier=2, location=loc))
    else:
        results.append(_ok("B05", Severity.WARNING, "No passive opener"))

    # B06 — ≥3 distinct trigger keywords shared with body
    body_words = set(re.findall(r"\b[a-z]{4,}\b", body.lower()))
    desc_words = set(re.findall(r"\b[a-z]{4,}\b", desc.lower()))
    shared = body_words & desc_words - {"this", "that", "with", "from", "will", "when", "have", "been", "they", "your"}
    if len(shared) < 3:
        results.append(_fail("B06", Severity.WARNING, "≥3 trigger keywords shared with body",
                             f"Only {len(shared)} keyword(s) shared between description and body",
                             auto_fixable=True, fix_tier=2, location=loc))
    else:
        results.append(_ok("B06", Severity.WARNING, "≥3 trigger keywords shared with body"))

    # B07 — no first-person
    if FIRST_PERSON_RE.search(desc):
        results.append(_fail("B07", Severity.WARNING, "No first-person language",
                             "Description contains first-person ('I will', 'I help', etc.)",
                             auto_fixable=True, fix_tier=2, location=loc))
    else:
        results.append(_ok("B07", Severity.WARNING, "No first-person language"))

    # B08 — no leaked internal Anthropic URLs
    if INTERNAL_URL_RE.search(desc):
        results.append(_fail("B08", Severity.WARNING, "No internal Anthropic URLs",
                             "Description contains internal Anthropic URL",
                             location=loc))
    else:
        results.append(_ok("B08", Severity.WARNING, "No internal Anthropic URLs"))

    return results
