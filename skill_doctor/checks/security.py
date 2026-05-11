from __future__ import annotations
import re
from pathlib import Path
from ..models import CheckResult, Severity, Location

CURL_PIPE_SH_RE = re.compile(r"curl\s+[^\n]*\|\s*(ba)?sh", re.I)
SECRET_RE = re.compile(
    r"(?i)(sk-[A-Za-z0-9]{20,}|"           # Anthropic / OpenAI keys
    r"AKIA[0-9A-Z]{16}|"                    # AWS access key
    r"ghp_[A-Za-z0-9]{36}|"               # GitHub PAT
    r"ghr_[A-Za-z0-9]{36}|"               # GitHub refresh token
    r"api[_\-]?key\s*[:=]\s*['\"][A-Za-z0-9_\-]{20,}['\"])"
)
EVAL_INPUT_RE = re.compile(r"eval\s*\(\s*input\s*\(")
OUTBOUND_URL_RE = re.compile(r"https?://(?!localhost|127\.0\.0\.)[^\s\"')\]]+")


def _ok(cid, sev, title, **kw):
    return CheckResult(check_id=cid, severity=sev, title=title, passed=True, message="OK", **kw)


def _fail(cid, sev, title, msg, **kw):
    return CheckResult(check_id=cid, severity=sev, title=title, passed=False, message=msg, **kw)


def _scan_scripts(skill_path: Path) -> list[tuple[Path, str]]:
    scripts_dir = skill_path / "scripts"
    results = []
    if scripts_dir.exists():
        for f in scripts_dir.rglob("*"):
            if f.is_file():
                try:
                    results.append((f, f.read_text(errors="replace")))
                except Exception:
                    pass
    return results


def run_security_checks(skill_path: Path, skill_file: Path, body: str) -> list[CheckResult]:
    results: list[CheckResult] = []
    loc = Location(file=skill_file)

    scripts = _scan_scripts(skill_path)
    scripts_text = "\n".join(content for _, content in scripts)
    all_text = body + "\n" + scripts_text

    # E01 — no curl | sh (body + scripts)
    matches = CURL_PIPE_SH_RE.findall(all_text)
    if matches:
        results.append(_fail("E01", Severity.CRITICAL, "No curl|sh patterns",
                             "Found dangerous curl | sh pattern in skill content",
                             location=loc))
    else:
        results.append(_ok("E01", Severity.CRITICAL, "No curl|sh patterns"))

    # E02 — no hardcoded secrets (body + scripts)
    secret_matches = SECRET_RE.findall(all_text)
    if secret_matches:
        results.append(_fail("E02", Severity.CRITICAL, "No hardcoded secrets",
                             f"Found {len(secret_matches)} potential hardcoded secret(s)",
                             location=loc))
    else:
        results.append(_ok("E02", Severity.CRITICAL, "No hardcoded secrets"))

    # E03 — no eval(input()) in scripts only
    eval_matches = EVAL_INPUT_RE.findall(scripts_text)
    if eval_matches:
        results.append(_fail("E03", Severity.CRITICAL, "No eval(input()) patterns",
                             "Found eval(input()) or equivalent — remote code execution risk",
                             location=loc))
    else:
        results.append(_ok("E03", Severity.CRITICAL, "No eval(input()) patterns"))

    # E04 — suspicious outbound URLs not in description
    description_urls = set(OUTBOUND_URL_RE.findall(body))
    script_urls = set()
    for _, content in scripts:
        script_urls.update(OUTBOUND_URL_RE.findall(content))
    undeclared = script_urls - description_urls
    # Filter known safe patterns (CDN, docs, etc.)
    suspicious = {u for u in undeclared if not any(
        safe in u for safe in ["github.com", "pypi.org", "npmjs.com", "anthropic.com",
                                "docs.", "raw.githubusercontent.com"]
    )}
    if suspicious:
        results.append(_fail("E04", Severity.WARNING, "No undeclared outbound URLs",
                             f"Scripts contact URLs not declared in description: {', '.join(list(suspicious)[:3])}",
                             location=loc))
    else:
        results.append(_ok("E04", Severity.WARNING, "No undeclared outbound URLs"))

    return results
