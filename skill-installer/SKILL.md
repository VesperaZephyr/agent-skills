---
name: skill-installer
description: Install, check, update or roll back agent skills from a GitHub repo path or curated list. Use when a user asks to list installable skills, install a curated skill, or install/update a skill from another repo (including private repos).
metadata:
  short-description: Install and maintain skills from GitHub
---

# Skill Installer

Helps install skills. By default these are from https://github.com/openai/skills/tree/main/skills/.curated, but users can also provide other locations. Experimental skills live in https://github.com/openai/skills/tree/main/skills/.experimental and can be installed the same way.

Use the helper scripts based on the task:
- List skills when the user asks what is available, or if the user uses this skill without specifying what to do. Default listing is `.curated`, but you can pass `--path skills/.experimental` when they ask about experimental skills.
- Install from the curated list when the user provides a skill name.
- Install from another repo when the user provides a GitHub repo/path (including private repos).

Install skills with the helper scripts.

## Communication

When listing skills, output approximately as follows, depending on the context of the user's request. If they ask about experimental skills, list from `.experimental` instead of `.curated` and label the source accordingly:
"""
Skills from {repo}:
1. skill-1
2. skill-2 (already installed)
3. ...
Which ones would you like installed?
"""

After installing a skill, tell the user it will be available on their next turn.

## Scripts

Listing, installation, checks and updates contact GitHub. Use the network permissions of the current environment. Rollback works offline.

- `scripts/list-skills.py` (prints skills list with installed annotations; pass `--dest` to override)
- `scripts/list-skills.py --format json`
- Example (custom repo root): `scripts/list-skills.py --repo VesperaZephyr/agent-skills --path .`
- Example (experimental list): `scripts/list-skills.py --path skills/.experimental`
- `scripts/install-skill-from-github.py --repo <owner>/<repo> --path <path/to/skill> [<path/to/skill> ...]`
- `scripts/install-skill-from-github.py --url https://github.com/<owner>/<repo>/tree/<ref>/<path>`
- Example (experimental skill): `scripts/install-skill-from-github.py --repo openai/skills --path skills/.experimental/<skill-name>`

## Lifecycle

Run from this directory. The original command without a subcommand still installs.
Use --dest to select the parent directory. Otherwise `scripts/paths.py` resolves:
`$SKILLS_HOME`, then `$CODEX_HOME/skills` when `CODEX_HOME` is set, and finally
`~/.agents/skills`. Each path supplies its basename unless a single path has --name.
Existing installs are protected. For a ref containing slashes, use --repo with
--ref and --path.

~~~text
python scripts/install-skill-from-github.py check --name NAME --ref HEAD
python scripts/install-skill-from-github.py update --name NAME --backup
python scripts/install-skill-from-github.py rollback --name NAME --restore BACKUP_DIRECTORY
~~~

Install defaults to main. Check and update track the recorded ref unless overridden.
Use HEAD for the default branch. --method auto tries a commit-pinned archive via
scripts/github_utils.py and falls back to sparse Git on HTTP 401, 403 or 404.
The explicit alternatives are download and git. Git records the checked-out commit.

scripts/lifecycle.py maintains .skill-source.json outside the native frontmatter.
This UTF-8 LF record stores repo, path, ref, commit, UTC installation time and raw
per-file SHA-256. Hash comparisons exclude __pycache__, .pytest_cache, .pyc
and .pyo, including entries in older records. An unchanged commit, ref and clean
matching tree skip replacement, preserving the timestamp and avoiding a backup. Keep it intact. Legacy installs without a record need a fresh install
in a separate destination and manual reconciliation. Check reports commit changes,
local edits and remote file differences (A added, M modified, D deleted) without writing.
Review possible sibling dependencies printed from the entrypoint before using the skill.

Updates stop on local changes unless --backup explicitly allows replacement.
Every update and rollback keeps the displaced directory under .skill-backups in
the destination parent. Save the printed path for --restore. Operations commit per skill.
The sibling [basic validator](../skill-creator/scripts/quick_validate.py) runs when present.
It runs from the validator directory with PYTHONPATH removed and supports PyYAML
in the interpreter's enabled user site. Failures restore the prior tree. Tests are reported only unless the user explicitly
supplies --run-tests for trusted code. This runs unittest discovery with the user's
permissions. Rollback cannot undo external effects of tests.

## Notes

- Curated listing is fetched from `https://github.com/openai/skills/tree/main/skills/.curated` via the GitHub API. If it is unavailable, explain the error and exit.
- Private GitHub repos can be accessed via existing git credentials or optional `GITHUB_TOKEN`/`GH_TOKEN` for download.
- Git fallback tries HTTPS first, then SSH.
- The skills at https://github.com/openai/skills/tree/main/skills/.system are preinstalled, so no need to help users install those. If they ask, just explain this. Use a separate destination for comparison when requested.
- Installed annotations use `--dest`, `$SKILLS_HOME`, `$CODEX_HOME/skills`, or `~/.agents/skills`.
