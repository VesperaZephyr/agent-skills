#!/usr/bin/env python3
"""Shared destination resolution for agent-agnostic skill scripts."""

from __future__ import annotations

import os
from pathlib import Path


def default_skills_dir() -> str:
    """Resolve the default skills directory across agents.

    Precedence:
    1. SKILLS_HOME
    2. CODEX_HOME/skills
    3. ~/.agents/skills
    """
    skills_home = os.environ.get("SKILLS_HOME")
    if skills_home:
        return str(Path(skills_home).expanduser())
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home:
        return str(Path(codex_home).expanduser() / "skills")
    return str(Path.home() / ".agents" / "skills")
