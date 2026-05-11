---
name: skill-doctor-pro
description: >
  Audit, lint, and auto-fix Claude Code skill files and skill libraries.
  Use this skill when the user wants to check a SKILL.md file for structural
  issues, validate frontmatter, test skill activation reliability, or run a
  bulk quality audit on a folder of skills. Always invoke this skill when
  diagnosing why a Claude Code skill isn't triggering, before publishing a
  skill to a marketplace, or when setting up CI gating for a skill registry.
  Provides 34 automated checks covering frontmatter, description quality,
  body content, bundled assets, and security patterns.
compatibility:
  - claude-3-5-sonnet-20241022
  - claude-3-7-sonnet-20250219
  - claude-sonnet-4-6
---

# Skill Doctor Pro

Audit, lint, and auto-fix Claude Code skill files. Use this skill to diagnose
activation failures, fix structural issues, and enforce quality gates in CI.

## When to invoke

Use this skill when the user:
- Asks why a skill isn't triggering or activating in Claude Code
- Wants to lint, audit, validate, or score a SKILL.md file
- Wants to fix issues in a skill before publishing
- Wants to batch-audit a library or registry of skills
- Wants to add CI gating for skill quality on GitHub

## Commands

```bash
# Lint a skill folder
dr lint ./my-skill

# Auto-fix deterministic issues (dry run)
dr fix ./my-skill --tier 1

# Apply fixes
dr fix ./my-skill --tier 1 --apply

# LLM-assisted description rewrite
dr fix ./my-skill --tier 2 --apply

# Activation test (requires API key)
dr test ./my-skill

# Revert to pre-fix state
dr revert ./my-skill

# Batch audit a library
dr batch ./skill-library --html-report report.html

# CI mode
dr ci --path skills/ --min-score 70
```

## Check groups

| Group | Weight | Checks |
|-------|--------|--------|
| A – Frontmatter | 20 pts | A01–A07: YAML parse, name, kebab-case, folder match, description presence |
| B – Description | 30 pts | B01–B08: length, trigger language, action verb, pushy phrase, passive opener |
| C – Body content | 20 pts | C01–C08: body exists, H1 match, line count, script refs, links, paths, examples |
| D – Assets | 10 pts | D01–D05: shebangs, dead refs, empty dirs, size limit |
| E – Security | 10 pts | E01–E04: curl\|sh, hardcoded secrets, eval(input()), undeclared URLs |
| F – Activation | 10 pts | F01–F03: trigger rate, false-positive rate, overlap conflicts |

## Scoring

- Score 0–100. Grade A (≥90), B (80–89), C (70–79), D (60–69), F (<60).
- Any critical A or B failure: score capped at 60.
- Two or more security (E) failures: score 0, exit non-zero.

## Fix tiers

- **Tier 1** (deterministic, no LLM): kebab-case names, folder rename, shebang injection, absolute path replacement, empty dir removal.
- **Tier 2** (LLM-assisted, Claude Haiku 4.5): description rewrite, examples scaffolding. Shows diff before applying.
- **Tier 3** (suggestions only): advisory notes, never auto-applied.

Every fix backs up to `.skill-doctor-backup/` first. Revert any time with `dr revert`.

## Examples

- **"Why isn't my skill triggering?"** → run `dr lint ./my-skill` and check B-group failures
- **"Fix my skill before I publish"** → run `dr fix ./my-skill --tier 1 --apply && dr fix ./my-skill --tier 2 --apply`
- **"Add CI gating to my skill marketplace"** → add `skill-doctor-pro/action@v1` to your GitHub Actions workflow
- **"Audit my whole skill library"** → run `dr batch ./skills --html-report report.html`

## References

- [checks-catalog.md](references/checks-catalog.md) — full description of all 34 checks
- [report-schema.md](references/report-schema.md) — JSON output schema for `--json` mode
