---
name: skill-creator
description: Create or update an agent skill with appropriately scoped instructions and any needed supporting resources.
metadata:
  short-description: Create or update a skill
---

# Skill Creator

Create skills that give an AI agent useful, non-obvious guidance without constraining unrelated work.

## Core Principles

**Assume the agent is already capable.** Include only information that changes its decisions or improves its work. Remove generic advice, repeated instructions, speculative edge cases, and examples that do not materially clarify the task.

**Preserve user intent and scope.** A skill should support the requested task, not replace the user's chosen product, expand the assignment, modify unrelated configuration, or imply permission for additional external actions. Do not turn a particular example, past failure, or personal preference into a universal requirement.

Approval to complete a task does not expand its scope or execution permissions. For retrying or externally mutating workflows, define a stopping condition proportional to the risk.

**Match specificity to the risk.** Give the model room to choose an appropriate approach when multiple approaches are reasonable. Use detailed steps, deterministic scripts, or absolute language only when correctness, safety, permissions, or a genuinely fragile workflow requires them.

For open-ended work, describe the outcome and relevant decision criteria. For workflows with a preferred
shape, offer useful examples or configurable scripts. Reserve fixed sequences and narrow parameters for
operations where deviation would cause a concrete problem. Preserve non-obvious operational invariants,
distinguish actual requirements from optional recommendations or local conventions, and avoid restating
policies already enforced elsewhere.

**Keep discovery cheap and precise.** Skill names and descriptions are available before a skill is loaded. Describe the actual capability and when it applies, adding exclusions only when they prevent likely misrouting. Avoid exhaustive capability lists and catchalls that attract unrelated requests.

Keep skills self-contained; refer to another skill or tool only when the requested workflow genuinely requires it and it is available in the target environment. Specialized review, hardening, or audit workflows should apply when requested or genuinely needed, not merely because ordinary work touches the same subject.

**Disclose detail progressively.** Keep shared purpose, essential constraints, and useful routing in `SKILL.md`. Put substantial mode-specific guidance, schemas, examples, or procedures in supporting references and read only the references relevant to the current task. A simple self-contained skill does not need a router or extra files.

## Anatomy of a Skill

Every skill is a folder containing a required `SKILL.md` file and any optional resources its actual workflow needs:

```text
skill-name/
|-- SKILL.md                 Required skill instructions
|   |-- YAML frontmatter     Required name and description
|   `-- Markdown body        Instructions loaded when the skill is used
|-- agents/                  Optional UI metadata and invocation policy
|   `-- openai.yaml
|-- scripts/                 Optional executable helpers
|-- references/              Optional documentation loaded as needed
`-- assets/                  Optional files used in generated output
```

Choose the structure that fits the actual task. Some skills are short and self-contained; others route among operating modes or delegate complex mechanics to scripts. Avoid creating directories, placeholders, examples, or ancillary documentation without a clear use.

### SKILL.md

The YAML frontmatter identifies the skill and determines when it should be considered. Include the required `name` and `description`, and preserve supported optional fields such as existing `metadata` when appropriate.

The Markdown body is loaded only when the skill is used. Put the purpose, essential workflow, real constraints, and useful links there. Keep detailed procedures and examples in supporting references when they are relevant only to particular modes.

Skill information is disclosed in three stages:

1. **Name and description:** Available during skill selection, so keep them concise and discriminating.
2. **SKILL.md body:** Loaded when the skill applies, so keep its instructions relevant to that task.
3. **Supporting resources:** Read or execute only when the current task actually needs them.

The entrypoint should be as short as the task permits while retaining important constraints. A large upper bound is not a target: move conditional detail into references when doing so improves clarity or context use, rather than waiting for the file to become unwieldy.

### Scripts

Use `scripts/` for executable code when the same logic would otherwise be rewritten repeatedly or deterministic execution materially improves reliability.

- **Useful for:** Repeated transformations, reliable API operations, data processing, and other concrete automation.
- **Validation:** Run new or changed scripts to verify their behavior. Scripts can usually be executed without loading their full implementation into context, although an agent may need to inspect them when patching or adapting them.

### References

Use `references/` for documentation that is needed only in particular contexts.

- **Useful for:** Schemas, API documentation, company policies, format-specific procedures, detailed workflows, and substantial examples.
- **Routing:** Link each reference from `SKILL.md` or another relevant resource and explain when it should be read. Keep information in one place instead of duplicating it across the entrypoint and references.

Keep references focused on maintained, task-specific information that changes the agent's decisions. Avoid copied manuals, exhaustive catalogs, and generic tutorials already available from authoritative sources. Before removing existing resources, inspect their callers and purpose.

For large references, include useful search terms or a short contents section when that makes the needed material easier to find.

### Assets

Use `assets/` for files that belong in generated output rather than in the model's instructions.

- **Useful for:** Templates, images, fonts, icons, boilerplate projects, and other files copied or adapted into the result.
- **Context:** Do not load assets as instructions unless the task requires inspecting them.

### UI Metadata and Invocation Policy

`agents/openai.yaml` is optional UI metadata (used by OpenAI/Codex clients for `display_name`, `short_description`, `default_prompt`, and invocation policy; other agents ignore it). When creating or updating those settings, read [references/openai_yaml.md](references/openai_yaml.md) and keep the values consistent with the skill.

Automatic skill selection is allowed by default. Change that default only when the user explicitly requests an explicit-only skill:

```yaml
policy:
  allow_implicit_invocation: false
```

This keeps the skill available when explicitly invoked (for example as `$skill-name` or by reading `SKILL.md`) without adding it to the model context automatically. Preserve unrelated existing UI, policy, and dependency fields when updating `agents/openai.yaml`.

The initializer creates `agents/openai.yaml` only when `--with-openai-yaml` or `--interface` is supplied. For new or interface-only metadata, generate it with:

```bash
scripts/generate_openai_yaml.py <path/to/skill-folder> --interface key=value
```

The generator replaces the entire file. If an existing file contains `policy` or `dependencies`, update only the intended fields in place instead of regenerating it.

Include optional interface fields only when the user provides or requests them.

### Maintenance and suites

A new simple skill can omit README.md. Keep existing README.md and NOTICE.md synchronized
with the actual files, interfaces, attribution and capabilities whenever those change.
Preserve license text. Keep all custom fields under metadata. Use a YAML boolean for
metadata.agent_created, never a quoted string or a top-level custom key.

Keep reusable commands portable. Resolve paths from the skill, configuration, environment
or PATH. Put machine-specific observations in a scoped references appendix with
`<!-- local-appendix: environment and scope -->` at the top.
Move project regexes, page baselines and book-specific rules into configuration or examples.
Keep regression code in tests/ and private fixtures outside the distributed skill.
Reserve tests/fixtures/ for test data. Never ship temporary tests in scripts/.

For a tightly coupled suite, name one canonical owner for each shared resource.
Link to shared documents by relative path. If standalone deployment requires script copies,
identify the master and every copy in the entrypoints, keep the same filename,
and verify normalized SHA-256 equality with the suite audit after each change.
Investigate identical copies and resolve drift against the master. Rename unrelated tools
that collide or audit independent suites separately. Comparisons group by resource
category and basename. For unrelated files sharing both, repeat --ignore-duplicate
CATEGORY/NAME as needed. This excludes only the duplicate comparison.

## Create or Update a Skill

Adapt the work to the request. Creating a complex new skill may involve understanding realistic use cases, choosing supporting resources, initializing files, writing instructions, and validating the result. Limit narrow edits to a typo or isolated function fix.
After repeated patches, any CLI or cross-skill contract change, or adding, removing or renaming
files in scripts/, references/, assets/ or tests/, review the entire skill and affected callers.
Reconcile the entrypoint, README, NOTICE, actual tree, help output and observed behavior.
Remove obsolete skill names, broken anchors, stale dated headings and long patch paragraphs.
Check portability, ownership and project-specific assumptions again.

Ask clarifying questions only when the missing information matters and cannot be reasonably inferred. Respect a user-specified location; otherwise resolve the skills directory in order: `$SKILLS_HOME`, then `$CODEX_HOME/skills` when `CODEX_HOME` is set, and finally `~/.agents/skills`.

Keep automatic skill selection enabled unless the user explicitly requests an explicit-only skill. When the
intended invocation mode is genuinely unclear and matters to the requested workflow, ask whether the user
wants normal automatic discovery or explicit-only invocation; otherwise preserve the default. Do not infer
explicit-only invocation from sensitive operations or required approvals: keep the skill discoverable and
require authorization immediately before the actual mutation. Preserve an existing skill's invocation policy
unless the user asks to change it.

### Naming

- Use lowercase letters, digits, and hyphens.
- Keep names under 64 characters and prefer short action-oriented names.
- Namespace by tool or domain when doing so improves discovery.
- Name the skill folder after the skill.

### Initialize a New Skill

For a new skill, use the bundled initializer when it helps create the required files consistently:

```bash
scripts/init_skill.py <skill-name> [--path <output-directory>] [--resources scripts,references,assets] [--examples] [--with-openai-yaml]
```

For example:

```bash
scripts/init_skill.py my-skill
scripts/init_skill.py my-skill --path "${SKILLS_HOME:-$HOME/.agents/skills}" --resources references
scripts/init_skill.py my-skill --with-openai-yaml --interface short_description="Short UI label"
```

Request only the resource directories the skill needs. Use `--examples` only when concrete placeholders would help, and replace or remove them before finishing. Do not initialize an existing skill again.

The initializer creates the skill directory and a concise `SKILL.md` starter. It creates resource directories, example files, and optional `agents/openai.yaml` only when requested (passing `--interface` also enables `agents/openai.yaml`).

### Write the Instructions

The frontmatter `description` should briefly explain what the skill does and when it applies. Include a meaningful boundary when similar requests should not activate the skill.

For example:

```yaml
description: Create or edit Word documents when formatting, tracked changes, or comments require document-specific handling.
```

Put detailed workflows, tool choices, examples, and operating modes in the body or relevant references rather than listing them all in the description. Preserve supported optional frontmatter, such as existing `metadata`, when appropriate.

Write only the instructions needed for another agent instance to perform the task well. State the desired outcome, non-obvious context, real constraints, and relevant references or tools. Preserve the user's explicit choices and existing authorization boundaries. Avoid prescribing a fixed structure, process, or number of steps when the task does not require one.

### Required completion checks

Run from the creator directory after every creation or edit. Basic mode needs PyYAML.
Strict mode uses scripts/skill_audit.py and also requires markdown-it-py.
Inspect control characters throughout SKILL.md, including math and inline code.
If missing, install dependencies in the interpreter running the checks with
python -m pip install PyYAML markdown-it-py.

```text
python scripts/quick_validate.py SKILL_DIR
python scripts/quick_validate.py --strict SKILL_DIR
python scripts/audit_skill_suite.py --suite PARENT --only NAME COMPANION --run-tests
```

For a standalone skill use its name alone. Include all affected siblings for suites.
Omit --only to scan all. Repeat --retired OLD_NAME for merged or deleted identifiers.
Review warnings even when exit status is zero. Static checks cannot establish behavior.
Run trusted tests/ via the suite command and any additional project test commands.
For untrusted code omit --run-tests until explicitly authorized and report the untested scope.
Exercise changed commands on realistic input. Fix errors and repeat checks before completion.
Report actual commands, results, remaining warnings and skipped checks.

## Independent Forward-Testing

Use an independent subagent pass when a skill is sufficiently complex or risky that realistic behavioral validation would add meaningful confidence, and when delegation is available and authorized. Ordinary creation or small edits do not automatically require subagents.

Give the evaluating agent a realistic user request, the skill, and the minimum raw artifacts needed to perform the task. Do not provide the intended answer, suspected bug, proposed fix, or prior conclusions unless the evaluation genuinely requires them.

For example:

```text
Use $skill-name at /path/to/skill-name to complete this realistic request.
```

Or, for agents without `$skill-name` syntax:

```text
Read /path/to/skill-name/SKILL.md and follow it to complete this realistic request.
```

Keep the evaluation scoped to permitted resources and side effects. Use an isolated temporary workspace for
generated artifacts so they do not enter the working tree or contaminate later evaluations. Ask for approval
when the proposed evaluation would require additional authorization, affect a live production system, or
impose substantial time or cost. Review the actual outcome and artifacts, then make only changes supported by
the observed behavior.
