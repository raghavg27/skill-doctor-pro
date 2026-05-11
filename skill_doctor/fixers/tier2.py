from __future__ import annotations
import difflib
import hashlib
import json
import os
import shutil
from pathlib import Path
import yaml

from ..models import Report

CACHE_DIR = Path.home() / ".skill-doctor" / "tier2-cache"
MODEL = "claude-haiku-4-5-20251001"


def _cache_key(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _load_cache(key: str) -> str | None:
    cache_file = CACHE_DIR / f"{key}.json"
    if cache_file.exists():
        try:
            return json.loads(cache_file.read_text())["result"]
        except Exception:
            pass
    return None


def _save_cache(key: str, result: str) -> None:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    (CACHE_DIR / f"{key}.json").write_text(json.dumps({"result": result}))


def _rewrite_description(client, description: str, body: str, issues: list[str]) -> str:
    from pathlib import Path as _Path
    prompt_file = _Path(__file__).parent.parent / "prompts" / "rewrite_description.md"
    if prompt_file.exists():
        system = prompt_file.read_text()
    else:
        system = (
            "You are an expert at writing Claude Code skill descriptions that maximize skill activation. "
            "Rewrite the description to be concise (50-200 words), include 'use this skill when' language, "
            "start with an action verb, avoid first-person, and contain 3+ distinct trigger keywords. "
            "Return ONLY the rewritten description text, no explanation."
        )

    issues_text = "\n".join(f"- {i}" for i in issues)
    user = (
        f"Current description:\n{description}\n\n"
        f"Issues to fix:\n{issues_text}\n\n"
        f"Skill body (excerpt):\n{body[:2000]}\n\n"
        "Rewrite the description:"
    )

    key = _cache_key(description + "\n".join(issues))
    cached = _load_cache(key)
    if cached:
        return cached

    message = client.messages.create(
        model=MODEL,
        max_tokens=600,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    result = message.content[0].text.strip()
    _save_cache(key, result)
    return result


def _scaffold_examples(client, description: str, name: str) -> str:
    prompt_file = Path(__file__).parent.parent / "prompts" / "scaffold_examples.md"
    if prompt_file.exists():
        system = prompt_file.read_text()
    else:
        system = (
            "Generate a brief Examples section for a Claude Code skill. "
            "Return a markdown section with 2-3 concrete usage examples. "
            "Format as: ## Examples\\n\\n- **Example 1**: description\\n..."
        )

    user = f"Skill name: {name}\nDescription: {description}\n\nGenerate examples section:"

    key = _cache_key(description + name + "examples")
    cached = _load_cache(key)
    if cached:
        return cached

    message = client.messages.create(
        model=MODEL,
        max_tokens=400,
        system=system,
        messages=[{"role": "user", "content": user}],
    )
    result = message.content[0].text.strip()
    _save_cache(key, result)
    return result


def apply_tier2_fixes(
    skill_path: Path,
    report: Report,
    api_key: str | None = None,
    accept_all: bool = False,
    interactive: bool = True,
    dry_run: bool = False,
) -> list[str]:
    try:
        import anthropic
    except ImportError:
        return ["ERROR: `anthropic` package not installed — run `pip install anthropic`"]

    api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return ["ERROR: No ANTHROPIC_API_KEY — set env var or pass --api-key"]

    client = anthropic.Anthropic(api_key=api_key)
    skill_path = Path(skill_path).resolve()
    skill_file = skill_path / "SKILL.md"

    text = skill_file.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return []
    parts = text.split("---", 2)
    if len(parts) < 3:
        return []
    try:
        fm = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return []
    body = parts[2]

    description = fm.get("description", "")
    name = fm.get("name", skill_path.name)

    fixable_ids = {r.check_id for r in report.results if not r.passed and r.fix_tier == 2}
    changes: list[str] = []

    if not fixable_ids:
        return changes

    if not dry_run:
        backup_dir = skill_path.parent / ".skill-doctor-backup" / skill_path.name
        if not backup_dir.exists():
            shutil.copytree(skill_path, backup_dir)

    desc_issue_ids = {"B01", "B02", "B03", "B04", "B05", "B06", "B07"}
    desc_fixes = fixable_ids & desc_issue_ids
    if desc_fixes and description:
        issues = [r.message for r in report.results
                  if r.check_id in desc_fixes and not r.passed]
        new_desc = _rewrite_description(client, description, body, issues)

        diff = list(difflib.unified_diff(
            description.splitlines(keepends=True),
            new_desc.splitlines(keepends=True),
            fromfile="description (before)",
            tofile="description (after)",
        ))
        diff_text = "".join(diff)

        apply = accept_all
        if not accept_all and interactive:
            print("\n--- Description rewrite diff ---")
            print(diff_text or "(no diff)")
            resp = input("Apply this change? [y/N] ").strip().lower()
            apply = resp == "y"

        if apply and not dry_run:
            fm["description"] = new_desc
            new_fm = yaml.dump(fm, default_flow_style=False, allow_unicode=True).strip()
            skill_file.write_text(f"---\n{new_fm}\n---{body}", encoding="utf-8")
            changes.append(f"B-group: rewrote description ({len(description)} → {len(new_desc)} chars)")

    # C07 — scaffold examples section
    if "C07" in fixable_ids:
        examples_md = _scaffold_examples(client, description, name)
        diff = list(difflib.unified_diff(
            [],
            examples_md.splitlines(keepends=True),
            fromfile="/dev/null",
            tofile="SKILL.md (examples appended)",
        ))
        diff_text = "".join(diff)

        apply = accept_all
        if not accept_all and interactive:
            print("\n--- Examples section scaffold ---")
            print(diff_text or examples_md)
            resp = input("Append this examples section? [y/N] ").strip().lower()
            apply = resp == "y"

        if apply and not dry_run:
            new_body = body.rstrip() + "\n\n" + examples_md + "\n"
            new_fm_text = yaml.dump(fm, default_flow_style=False, allow_unicode=True).strip()
            skill_file.write_text(f"---\n{new_fm_text}\n---{new_body}", encoding="utf-8")
            changes.append("C07: appended scaffolded Examples section")

    return changes
