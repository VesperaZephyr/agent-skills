# Attribution and Notice

This agent-agnostic `skill-installer` skill is derived from OpenAI's Apache-2.0
`skill-installer` system skill (original license retained in `LICENSE.txt`).

## Changes from upstream

- Added `scripts/paths.py` to resolve the target skills directory across agents:
  explicit `--dest`, `$SKILLS_HOME`, `$CODEX_HOME/skills`, or `~/.agents/skills`.
- Added `--dest` support to `scripts/list-skills.py` and switched HTTP
  User-Agent headers to neutral values (`agent-skill-install` /
  `agent-skill-list`).
- Added provenance tracking (`.skill-source.json`), `check`, `update`,
  `rollback`, cache filtering, sibling validator hook, and automated tests
  under `tests/`.

Original copyright notices and the Apache License 2.0 in `LICENSE.txt` remain
in full force.
