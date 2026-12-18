import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import init_skill


class InitSkillTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_default_skills_dir_precedence(self):
        fake_home = self.root / "home"
        with patch.object(Path, "home", return_value=fake_home):
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(
                    init_skill.default_skills_dir(),
                    fake_home / ".agents" / "skills",
                )
            with patch.dict(os.environ, {"CODEX_HOME": str(self.root / "codex")}, clear=True):
                self.assertEqual(
                    init_skill.default_skills_dir(),
                    self.root / "codex" / "skills",
                )
            with patch.dict(
                os.environ,
                {
                    "SKILLS_HOME": str(self.root / "custom"),
                    "CODEX_HOME": str(self.root / "codex"),
                },
                clear=True,
            ):
                self.assertEqual(
                    init_skill.default_skills_dir(),
                    self.root / "custom",
                )

    def test_init_is_agent_agnostic_by_default(self):
        out = init_skill.init_skill(
            "demo-skill",
            self.root,
            ["scripts", "references"],
            include_examples=True,
            interface_overrides=[],
        )
        self.assertIsNotNone(out)
        skill_md = (out / "SKILL.md").read_bytes()
        self.assertNotIn(b"\r", skill_md)
        self.assertNotIn(b"Codex", skill_md)
        self.assertFalse((out / "agents" / "openai.yaml").exists())
        self.assertNotIn(b"\r", (out / "references" / "api_reference.md").read_bytes())

    def test_with_openai_yaml_and_interface_override(self):
        out1 = init_skill.init_skill(
            "opt-in-skill",
            self.root,
            [],
            include_examples=False,
            interface_overrides=[],
            with_openai_yaml=True,
        )
        self.assertTrue((out1 / "agents" / "openai.yaml").is_file())

        out2 = init_skill.init_skill(
            "override-skill",
            self.root,
            [],
            include_examples=False,
            interface_overrides=["short_description=Custom label for testing skill"],
        )
        yaml_text = (out2 / "agents" / "openai.yaml").read_text(encoding="utf-8")
        self.assertIn("Custom label for testing skill", yaml_text)
