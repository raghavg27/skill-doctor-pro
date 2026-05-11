from __future__ import annotations
import os
import re
import subprocess
from pathlib import Path
from ..models import CheckResult, Severity, Location

SHEBANG_RE = re.compile(r"^#!")
MAX_SIZE_MB = 10


def _ok(cid, sev, title, **kw):
    return CheckResult(check_id=cid, severity=sev, title=title, passed=True, message="OK", **kw)


def _fail(cid, sev, title, msg, **kw):
    return CheckResult(check_id=cid, severity=sev, title=title, passed=False, message=msg, **kw)


def run_asset_checks(skill_path: Path, skill_file: Path, body: str) -> list[CheckResult]:
    results: list[CheckResult] = []
    loc = Location(file=skill_file)

    scripts_dir = skill_path / "scripts"
    refs_dir = skill_path / "references"

    # D01 — scripts/ files have shebangs
    if scripts_dir.exists():
        no_shebang = []
        for f in scripts_dir.iterdir():
            if f.is_file() and not f.name.startswith("."):
                try:
                    first = f.read_text(errors="replace").split("\n")[0]
                    if not SHEBANG_RE.match(first):
                        no_shebang.append(f.name)
                except Exception:
                    pass
        if no_shebang:
            results.append(_fail("D01", Severity.WARNING, "scripts/ files have shebangs",
                                 f"Missing shebang: {', '.join(no_shebang)}",
                                 auto_fixable=True, fix_tier=1, location=loc))
        else:
            results.append(_ok("D01", Severity.WARNING, "scripts/ files have shebangs"))
    else:
        results.append(_ok("D01", Severity.WARNING, "scripts/ files have shebangs"))

    # D02 — references/ files cited in SKILL.md
    if refs_dir.exists():
        ref_files = {f.name for f in refs_dir.iterdir() if f.is_file()}
        cited = set()
        for f_name in ref_files:
            if f_name in body or f_name.rsplit(".", 1)[0] in body:
                cited.add(f_name)
        dead = ref_files - cited
        if dead:
            results.append(_fail("D02", Severity.WARNING, "references/ files cited in SKILL.md",
                                 f"Unreferenced files: {', '.join(sorted(dead))}",
                                 location=loc))
        else:
            results.append(_ok("D02", Severity.WARNING, "references/ files cited in SKILL.md"))
    else:
        results.append(_ok("D02", Severity.WARNING, "references/ files cited in SKILL.md"))

    SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".skill-doctor-backup"}

    # D03 — no empty directories
    empty_dirs = []
    for dirpath, dirnames, filenames in os.walk(skill_path):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        dp = Path(dirpath)
        if dp == skill_path:
            continue
        if not any(dp.iterdir()):
            empty_dirs.append(str(dp.relative_to(skill_path)))
    if empty_dirs:
        results.append(_fail("D03", Severity.INFO, "No empty directories",
                             f"Empty dirs: {', '.join(empty_dirs)}",
                             auto_fixable=True, fix_tier=1, location=loc))
    else:
        results.append(_ok("D03", Severity.INFO, "No empty directories"))

    # D04 — total size < 10 MB (exclude .git, .venv, backups)
    skip = {".git", ".venv", "venv", "__pycache__", "node_modules", ".skill-doctor-backup"}
    total_bytes = sum(
        f.stat().st_size for f in skill_path.rglob("*")
        if f.is_file() and not any(p in skip or p.startswith(".") for p in f.parts[len(skill_path.parts):])
    )
    total_mb = total_bytes / (1024 * 1024)
    if total_mb > MAX_SIZE_MB:
        results.append(_fail("D04", Severity.WARNING, f"Total size < {MAX_SIZE_MB} MB",
                             f"Skill is {total_mb:.1f} MB",
                             location=loc))
    else:
        results.append(_ok("D04", Severity.WARNING, f"Total size < {MAX_SIZE_MB} MB"))

    # D05 — package_skill build succeeds (best-effort: just verify SKILL.md readable)
    try:
        content = skill_file.read_text(encoding="utf-8")
        results.append(_ok("D05", Severity.INFO, "Skill file readable/packagable"))
    except Exception as e:
        results.append(_fail("D05", Severity.INFO, "Skill file readable/packagable",
                             f"Could not read SKILL.md: {e}", location=loc))

    return results
