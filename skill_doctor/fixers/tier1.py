from __future__ import annotations
import os
import re
import shutil
from pathlib import Path
import yaml

from ..models import Report, CheckResult

ABS_PATH_RE = re.compile(r"(/Users/[^\s\)\"']+|C:\\[^\s\)\"']+)", re.I)


def _backup(skill_path: Path) -> Path:
    backup_dir = skill_path.parent / ".skill-doctor-backup" / skill_path.name
    if backup_dir.exists():
        shutil.rmtree(backup_dir)
    shutil.copytree(skill_path, backup_dir)
    return backup_dir


def _to_kebab(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9\s-]", "", name)
    s = re.sub(r"[\s_]+", "-", s)
    return s.lower().strip("-")


def apply_tier1_fixes(skill_path: Path, report: Report, dry_run: bool = False) -> list[str]:
    """Apply deterministic fixes. Returns list of human-readable change descriptions."""
    skill_path = Path(skill_path).resolve()
    skill_file = skill_path / "SKILL.md"
    changes: list[str] = []

    fixable_ids = {r.check_id for r in report.results if not r.passed and r.fix_tier == 1}
    if not fixable_ids:
        return changes

    if not dry_run:
        _backup(skill_path)

    text = skill_file.read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---"):
        return changes
    parts = text.split("---", 2)
    if len(parts) < 3:
        return changes

    try:
        fm = yaml.safe_load(parts[1]) or {}
    except yaml.YAMLError:
        return changes

    fm_changed = False
    body = parts[2]
    body_changed = False

    # A03 — kebab-case name
    if "A03" in fixable_ids:
        old_name = str(fm.get("name", ""))
        new_name = _to_kebab(old_name)
        if new_name != old_name:
            fm["name"] = new_name
            fm_changed = True
            changes.append(f"A03: renamed `name` from '{old_name}' to '{new_name}'")

    # A04 — sync folder name to match name field
    if "A04" in fixable_ids:
        name = str(fm.get("name", ""))
        folder = skill_path.name
        if name and name != folder:
            if not dry_run:
                new_path = skill_path.parent / name
                skill_path.rename(new_path)
                skill_path = new_path
                skill_file = skill_path / "SKILL.md"
            changes.append(f"A04: renamed folder '{folder}' → '{name}'")

    # A07 — coerce compatibility to list
    if "A07" in fixable_ids:
        compat = fm.get("compatibility")
        if compat is not None and not isinstance(compat, list):
            fm["compatibility"] = [compat]
            fm_changed = True
            changes.append(f"A07: coerced `compatibility` to list: [{compat}]")

    # C02 — fix H1 heading
    if "C02" in fixable_ids:
        name = str(fm.get("name", ""))
        expected = name.replace("-", " ").title()
        h1_re = re.compile(r"^(#\s+)(.+)$", re.MULTILINE)
        m = h1_re.search(body)
        if m:
            old_h1 = m.group(2).strip()
            body = body[:m.start()] + f"# {expected}" + body[m.end():]
            changes.append(f"C02: updated H1 from '{old_h1}' to '{expected}'")
        else:
            body = f"\n# {expected}\n" + body
            changes.append(f"C02: added H1 heading '{expected}'")
        body_changed = True

    # C06 — replace absolute paths with ~
    if "C06" in fixable_ids:
        def replace_abs(m):
            path = m.group(0)
            # Replace /Users/username/... with ~/...
            replaced = re.sub(r"^/Users/[^/]+", "~", path)
            replaced = re.sub(r"^C:\\Users\\[^\\]+", "~", replaced, flags=re.I)
            return replaced
        new_body = ABS_PATH_RE.sub(replace_abs, body)
        if new_body != body:
            body = new_body
            body_changed = True
            changes.append("C06: replaced absolute filesystem paths with ~")

    # D01 — add shebangs to scripts
    if "D01" in fixable_ids and not dry_run:
        scripts_dir = skill_path / "scripts"
        if scripts_dir.exists():
            for f in scripts_dir.iterdir():
                if f.is_file() and not f.name.startswith("."):
                    content = f.read_text(errors="replace")
                    if not content.startswith("#!"):
                        if f.suffix == ".py":
                            shebang = "#!/usr/bin/env python3\n"
                        elif f.suffix in (".sh", ".bash"):
                            shebang = "#!/usr/bin/env bash\n"
                        else:
                            shebang = "#!/usr/bin/env bash\n"
                        f.write_text(shebang + content)
                        os.chmod(f, 0o755)
                        changes.append(f"D01: added shebang to scripts/{f.name}")

    # D03 — remove empty directories
    if "D03" in fixable_ids and not dry_run:
        for dirpath, dirnames, filenames in os.walk(skill_path, topdown=False):
            dp = Path(dirpath)
            if dp == skill_path:
                continue
            if not any(dp.iterdir()):
                dp.rmdir()
                changes.append(f"D03: removed empty directory {dp.relative_to(skill_path)}")

    if (fm_changed or body_changed) and not dry_run:
        new_fm = yaml.dump(fm, default_flow_style=False, allow_unicode=True).strip()
        new_text = f"---\n{new_fm}\n---{body}"
        skill_file.write_text(new_text, encoding="utf-8")

    return changes
