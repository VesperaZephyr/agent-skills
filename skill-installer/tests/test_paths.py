import importlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import paths

list_mod = importlib.import_module("list-skills")


class PathsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_default_skills_dir_precedence(self):
        fake_home = self.root / "home"
        with patch.object(Path, "home", return_value=fake_home):
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(
                    Path(paths.default_skills_dir()),
                    fake_home / ".agents" / "skills",
                )
            with patch.dict(os.environ, {"CODEX_HOME": str(self.root / "codex")}, clear=True):
                self.assertEqual(
                    Path(paths.default_skills_dir()),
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
                    Path(paths.default_skills_dir()),
                    self.root / "custom",
                )

    def test_list_skills_uses_dest(self):
        dest = self.root / "skills"
        (dest / "alpha").mkdir(parents=True)
        self.assertEqual(list_mod._installed_skills(str(dest)), {"alpha"})
        args = list_mod._parse_args(["--dest", str(dest), "--format", "json"])
        self.assertEqual(args.dest, str(dest))
