# skill-doctor-pro — Checks Catalog

## Group A: Frontmatter

| ID | Severity | Title | Description |
|----|----------|-------|-------------|
| A01 | CRITICAL | Frontmatter present | SKILL.md must begin with `---` YAML frontmatter. Without it the skill cannot be parsed by Claude Code. |
| A02 | CRITICAL | name field present | `name` must be set and non-empty. |
| A03 | CRITICAL | name is kebab-case | `name` must match `^[a-z0-9]+(-[a-z0-9]+)*$`. Auto-fixed by Tier 1. |
| A04 | CRITICAL | name matches folder | The value of `name` must equal the parent directory name. Auto-fixed by Tier 1 (renames folder). |
| A05 | CRITICAL | description field present | `description` must be set and non-empty — it is the sole mechanism by which Claude decides to activate the skill. |
| A06 | WARNING | No unknown frontmatter keys | Unknown keys are silently ignored; warn authors so they don't think unsupported keys work. |
| A07 | WARNING | compatibility is a list | `compatibility` must be a YAML list, not a scalar. Auto-fixed by Tier 1. |

## Group B: Description Quality

| ID | Severity | Title | Description |
|----|----------|-------|-------------|
| B01 | CRITICAL | Description length 30–1024 chars | Below 30: not enough signal. Above 1024: truncated by `skillListingBudgetFraction`. |
| B02 | CRITICAL | Contains trigger-condition language | Must include "use when", "trigger when", "whenever", or "if the user". |
| B03 | CRITICAL | Action verb in first 30 words | Description must start with or contain an imperative action verb early. |
| B04 | WARNING | Contains pushy trigger phrase | Anthropic recommends self-referential trigger phrases like "use this skill when". |
| B05 | WARNING | No passive opener | Don't start with "This skill" or "A skill that". |
| B06 | WARNING | ≥3 trigger keywords shared with body | Description should share noun-phrases with the body to improve retrieval. |
| B07 | WARNING | No first-person language | "I will", "I help", etc. confuse the activation model. |
| B08 | WARNING | No internal Anthropic URLs | Internal paths leaked in description may expose confidential information. |

## Group C: Body Content

| ID | Severity | Title | Description |
|----|----------|-------|-------------|
| C01 | WARNING | Body content present | SKILL.md must contain content beyond frontmatter. |
| C02 | WARNING | First H1 matches skill name | The first `# Heading` should match the title-cased skill name. |
| C03 | WARNING | Body ≤ 500 lines | Anthropic guidance: split large skills into reference files. |
| C04 | WARNING | scripts/ references resolve | All `scripts/filename` references must exist on disk. |
| C05 | WARNING | No broken relative links | Relative markdown links `[text](path)` must resolve. |
| C06 | WARNING | No absolute filesystem paths | `/Users/...` and `C:\...` paths are machine-specific and will break on other systems. |
| C07 | WARNING | Example or Use Case section present | Skills without examples have lower discovery rates. |
| C08 | INFO | Imperative voice ratio ≥ 0.4 | Instruction lines should mostly use imperative verbs (Run, Set, Configure, etc.). |

## Group D: Bundled Assets

| ID | Severity | Title | Description |
|----|----------|-------|-------------|
| D01 | WARNING | scripts/ files have shebangs | Scripts without shebangs won't execute correctly on Unix systems. |
| D02 | WARNING | references/ files cited in SKILL.md | Unreferenced files in references/ add size without benefit. |
| D03 | INFO | No empty directories | Empty directories add noise to the skill package. |
| D04 | WARNING | Total size < 10 MB | Oversized skills are slow to load and may hit package limits. |
| D05 | INFO | Skill file readable/packagable | SKILL.md must be readable as UTF-8. |

## Group E: Security (CRITICAL — gating)

| ID | Severity | Title | Description |
|----|----------|-------|-------------|
| E01 | CRITICAL | No curl\|sh patterns | `curl ... \| bash` is a remote code execution vector. |
| E02 | CRITICAL | No hardcoded secrets | API keys, tokens, and credentials must not appear in skill content. |
| E03 | CRITICAL | No eval(input()) patterns | Dynamic code execution from user input is a critical security risk. |
| E04 | WARNING | No undeclared outbound URLs | Scripts that contact undeclared URLs may exfiltrate data. |

## Group F: Activation Prediction (requires API)

| ID | Severity | Title | Description |
|----|----------|-------|-------------|
| F01 | INFO | Trigger rate ≥ 0.7 | Skill should activate on ≥70% of should-trigger synthetic queries. |
| F02 | INFO | False-positive rate ≤ 0.2 | Skill should not activate on >20% of should-not-trigger queries. |
| F03 | INFO | No overlap conflict | Description should not conflict with sibling skills in the same library. |
