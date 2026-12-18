# Attribution and Notice

This agent-agnostic `skill-creator` skill is derived from OpenAI's Apache-2.0
`skill-creator` system skill (original license retained in `license.txt`).

## Changes from upstream

- Decoupled default paths and wording from a single runtime: resolves the target
  skills directory via `--path`, `$SKILLS_HOME`, `$CODEX_HOME/skills`, or
  `~/.agents/skills`.
- Made `agents/openai.yaml` generation opt-in (`--with-openai-yaml` or
  `--interface`), keeping the core skill layout runtime-agnostic.
- Added strict engineering checks (`scripts/skill_audit.py`), cross-skill suite
  auditing (`scripts/audit_skill_suite.py`), global maintenance guidance, and
  automated tests under `tests/`.
- Writes initialized text files explicitly as UTF-8 with LF line endings.

Original copyright notices and the Apache License 2.0 in `license.txt` remain
in full force.
