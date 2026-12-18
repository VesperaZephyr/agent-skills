import contextlib
import importlib
import io
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
cli = importlib.import_module('install-skill-from-github')
life = cli.life
HEADER = '---\nname: demo\ndescription: Example\n---\nSee ../peer/SKILL.md\n'


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root / 'repo' / 'demo'
        self.src.mkdir(parents=True)
        self.parent = self.root / 'installed'
        self.dest = self.parent / 'demo'
        (self.src / 'SKILL.md').write_bytes(HEADER.encode())
        self.install = ['--repo', 'owner/repo', '--path', 'demo']
        self.sha = 'a' * 40

    def invoke(self, *args):
        with patch.object(cli, '_prepare_repo', return_value=(str(self.src.parent), self.sha)), \
             contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(out):
            rc = cli.main(['--dest', str(self.parent), *args])
            self.output = out.getvalue()
            return rc

    def test_diff(self):
        self.assertEqual(life.diff({'a':1,'b':2}, {'a':3,'c':2}), ['M a','D b','A c'])

    def test_lifecycle(self):
        self.assertEqual(self.invoke(*self.install), 0, self.output)
        self.assertIn('peer', self.output)
        self.assertEqual(self.invoke(*self.install), 1)
        lock = life.load(self.dest)
        self.assertEqual(lock['commit'], self.sha)
        self.assertEqual(lock['files'], life.hashes(self.dest))
        self.assertNotIn(b'\r', (self.dest / life.LOCK).read_bytes())
        (self.dest / 'mine').write_bytes(b'local')
        (self.src / 'new').write_bytes(b'upstream')
        self.sha = 'b'*40
        self.assertEqual(self.invoke('check', '--name', 'demo'), 0)
        self.assertIn('A new', self.output)
        self.assertFalse((self.dest / 'new').exists())
        self.assertEqual(self.invoke('update', '--name', 'demo'), 1)
        self.assertIn('A mine', self.output)
        self.assertEqual(self.invoke('update', '--name', 'demo', '--backup'), 0, self.output)
        backup = next((self.parent / '.skill-backups').iterdir())
        self.assertEqual(life.load(self.dest)['commit'], self.sha)
        self.assertEqual(self.invoke('rollback', '--name', 'demo', '--restore', str(backup)), 0, self.output)
        self.assertEqual((self.dest / 'mine').read_bytes(), b'local')
        self.assertEqual(life.load(self.dest), lock)

    def test_unknown_tests(self):
        tests = self.src / 'tests'
        tests.mkdir()
        (tests / 'test_fail.py').write_bytes(b'raise AssertionError("opt-in only")')
        self.assertEqual(self.invoke(*self.install), 0)
        old = life.load(self.dest)
        self.sha = 'c'*40
        self.assertEqual(self.invoke('update', '--name', 'demo', '--run-tests'), 1)
        self.assertEqual(life.load(self.dest), old)

    def test_recorded_ref(self):
        self.assertEqual(self.invoke(*self.install, '--ref', 'feature/demo'), 0)
        self.assertEqual(self.invoke('update', '--name', 'demo'), 0)
        self.assertEqual(life.load(self.dest)['ref'], 'feature/demo')

    def test_validation_failure(self):
        if not life.VALIDATOR.is_file():
            self.skipTest('sibling validator absent')
        self.assertEqual(self.invoke(*self.install), 0)
        (self.src / 'SKILL.md').write_bytes(b'no frontmatter')
        self.assertEqual(self.invoke('update', '--name', 'demo'), 1)
        self.assertEqual((self.dest / 'SKILL.md').read_bytes(), HEADER.encode())

    def test_download_pinned(self):
        src = cli._resolve_source(cli.Args(url='https://github.com/a/b/tree/dev/demo'))
        self.assertEqual(src.ref, 'dev')
        with patch.object(cli, '_request', return_value=b'{"sha":"' + self.sha.encode() + b'"}'), \
             patch.object(cli, '_download_repo_zip', return_value='repo') as download:
            self.assertEqual(cli._prepare_repo(src, 'download', 'tmp'), ('repo', self.sha))
            download.assert_called_once_with('a', 'b', self.sha, 'tmp')

    def test_local_git(self):
        git = ['git', '-C', str(self.src.parent)]
        subprocess.run(git + ['init', '-q', '-b', 'main'], check=True)
        subprocess.run(git + ['add', 'demo'], check=True)
        subprocess.run(git + ['-c', 'user.name=Test', '-c', 'user.email=t@example.org', 'commit', '--no-gpg-sign', '-qm', 'fixture'], check=True)
        expected = subprocess.check_output(git + ['rev-parse', 'HEAD'], text=True).strip()
        with patch.object(cli, '_build_repo_url', return_value=str(self.src.parent)):
            self.assertEqual(cli.main(self.install + ['--method','git','--dest',str(self.parent)]), 0)
        self.assertEqual(life.load(self.dest)['commit'], expected)

    def test_cache_and_clean_update(self):
        import json
        self.assertEqual(self.invoke(*self.install), 0)
        path = self.dest / life.LOCK
        data = life.load(self.dest)
        data['files']['old/__pycache__/gone.pyc'] = 'stale'
        data['files']['.pytest_cache/v/cache/nodeids'] = 'stale'
        before = json.dumps(data).encode()
        path.write_bytes(before)
        for rel in ('scripts/__pycache__/x.pyc', '.pytest_cache/x', 'a.pyc', 'b.pyo'):
            p = self.dest / rel
            p.parent.mkdir(exist_ok=True, parents=True)
            p.touch()
        self.assertEqual(self.invoke('check', '--name', 'demo'), 0)
        self.assertIn('Local vs installed: []', self.output)
        self.assertEqual(self.invoke('update', '--name', 'demo'), 0)
        self.assertIn('already up to date', self.output)
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse((self.parent / '.skill-backups').exists())
        self.assertEqual(self.invoke('update', '--name', 'demo', '--ref', 'other'), 0)
        self.assertEqual(life.load(self.dest)['ref'], 'other')

    def test_user_site_and_candidate_isolation(self):
        import os, site, shutil, yaml
        if not life.VALIDATOR.is_file() or not site.ENABLE_USER_SITE:
            self.skipTest('requires sibling and enabled user site')
        env = dict(PYTHONUSERBASE=str(self.root / 'site'), PYTHONPATH=str(self.src))
        with patch.dict(os.environ, env):
            user = Path(subprocess.check_output([sys.executable, '-m', 'site', '--user-site'], text=True).strip())
            self.assertIn(self.root.resolve(), user.resolve().parents)
            marker = self.root / 'used'
            shutil.copytree(Path(yaml.__file__).parent, user / 'yaml')
            with (user / 'yaml/__init__.py').open('a', encoding='utf8') as f:
                f.write('\nfrom pathlib import Path\nPath(' + repr(str(marker)) + ').touch()\n')
            (self.src / 'yaml.py').write_bytes(b'raise AssertionError("candidate loaded")')
            self.assertEqual(self.invoke(*self.install), 0, self.output)
            self.assertTrue(marker.exists())
