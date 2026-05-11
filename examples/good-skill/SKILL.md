---
name: good-skill
description: >
  Analyze and fix structural issues in Claude Code skill files. Use this skill when
  the user asks to audit, lint, validate, or improve a SKILL.md file, a skill folder,
  or a library of skills. Always invoke this skill when diagnosing why a skill isn't
  triggering reliably or when checking a skill before publishing to a marketplace.
  Provides automated checks for frontmatter, description quality, body content,
  bundled assets, and security patterns.
compatibility:
  - claude-3-5-sonnet
  - claude-3-7-sonnet
---

# Good Skill

A reference implementation that demonstrates best practices for Claude Code skills.

## What this skill does

Analyze Claude Code skill files and report issues that prevent reliable activation.
Check frontmatter, description quality, body content, bundled assets, and security.

## When to use this skill

Use this skill when:
- A skill isn't triggering in Claude Code
- Before publishing a skill to the marketplace
- When auditing a library of skills for quality

## Examples

- **Audit a skill**: "Check if my skill is correctly structured"
- **Fix issues**: "Fix the frontmatter in my skill folder"
- **Batch audit**: "Lint all skills in my registry"

## Steps

1. Read the SKILL.md file and parse frontmatter.
2. Run structural checks on frontmatter, description, body, assets, and security.
3. Report issues grouped by severity.
4. Suggest or apply fixes based on the tier requested.
