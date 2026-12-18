import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import quick_validate as q
import audit_skill_suite as suite
from skill_audit import audit

HEADER = '---\nname: demo\ndescription: Test skill\n---\n'


class AuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.s = self.root / 'demo'
        self.put('SKILL.md', HEADER)

    def put(self, name, text):
        p = self.s / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode())

    def notes(self):
        return '\n'.join(audit(self.s))

    def test_basic(self):
        self.put('SKILL.md', HEADER + '~~~\n[TODO: example]\n~~~\n')
        self.assertTrue(q.validate_skill(self.s)[0])
        self.put('SKILL.md', HEADER + '[TODO: replace]\n')
        self.assertFalse(q.validate_skill(self.s)[0])
        self.put('SKILL.md', HEADER.replace('name:', 'agent_created: true\nname:'))
        self.assertIn('agent_created', q.validate_skill(self.s)[1])

    def test_yaml(self):
        self.put('SKILL.md', HEADER.replace('Test skill', '"a\\tb"\nmetadata:\n  agent_created: "true"'))
        self.assertIn('DECODED_CONTROL', self.notes())
        self.assertIn('METADATA', self.notes())
        self.put('SKILL.md', HEADER.replace('Test', 'T\test'))
        self.assertIn('CONTROL SKILL.md:3', self.notes())

    def test_eol(self):
        self.put('SKILL.md', HEADER.replace('\n', '\r\n'))
        self.assertTrue(q.validate_skill(self.s)[0])
        self.assertIn('[WARN] CRLF', self.notes())
        self.put('.gitattributes', '*.md text eol=lf')
        self.put('README.md', 'a\r\nb\n')
        self.assertIn('[ERROR] MIXED', self.notes())
        self.assertIn('[ERROR] CRLF', self.notes())

    def test_links(self):
        self.put('../peer/SKILL.md', HEADER + '# 中文 One\n')
        self.put('references/a.md', '[ok](../../peer/SKILL.md#中文-one) [bad](#unknown) [x](gone.md)')
        notes = self.notes()
        self.assertNotIn('中文-one', notes)
        self.assertIn('ANCHOR', notes)
        self.assertIn('LINK', notes)

    def test_resources(self):
        self.put('SKILL.md', HEADER + 'python tools/x.py\nscripts/miss.py references/m.md assets/a.png')
        self.put('scripts/x.py', '')
        self.put('README.md', 'inventory')
        self.put('scripts/test_x.py', '')
        result = self.notes()
        for code in ('ORPHAN', 'README_OMISSION', 'TEST_LOCATION', 'PATH_MISMATCH'):
            self.assertIn(code, result)
        self.assertEqual(result.count('MISSING'), 3)

    def test_scope(self):
        local = '/' + 'home/user/bin'
        self.put('tests/fixtures/example.txt', local)
        self.put('references/local.md', '<!-- local-appendix: Ubuntu -->\n' + local)
        self.put('SKILL.md', HEADER + local + '\n' + 'z'*401 + '\n'*251)
        notes = self.notes()
        self.assertEqual(notes.count('LOCAL_PATH'), 1)
        self.assertIn('LONG_BODY', notes)
        self.assertIn('LONG_LINE', notes)

    def test_suite(self):
        self.put('../peer/SKILL.md', HEADER)
        self.put('scripts/a.py', 'x\n')
        self.put('../peer/scripts/a.py', 'x\r\n')
        self.put('tests/test_ok.py', 'import unittest\nclass T(unittest.TestCase):\n def test_ok(self): pass\n')
        args = ['--suite', str(self.root)]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(suite.main(args + ['--run-tests']), 0)
            self.assertIn('passed=1', out.getvalue())
            self.assertIn('[IDENTICAL]', out.getvalue())
            self.put('../peer/scripts/a.py', 'y\n')
            self.assertEqual(suite.main(args), 1)
            self.assertIn('[DRIFTED]', out.getvalue())
            self.put('README.md', 'former-skill')
            suite.main(args + ['--retired', 'former-skill'])
            self.assertIn('RETIRED', out.getvalue())

    def test_peer_resources(self):
        prose = ('If the companion\nskill is available, use its references/x.md and independent\n'
                 'scripts/y.py; otherwise proceed locally.\n')
        self.put('SKILL.md', HEADER + prose)
        self.assertEqual(self.notes().count('PEER_RESOURCE'), 2)
        self.put('../companion/SKILL.md', HEADER)
        self.put('../companion/references/x.md', 'ok')
        self.put('../companion/scripts/y.py', 'pass')
        self.assertEqual(self.notes(), '')
        self.put('SKILL.md', HEADER + prose + 'Run scripts/y.py locally.')
        self.assertIn('MISSING scripts/y.py', self.notes())

    def test_duplicate_scope(self):
        self.put('../peer/SKILL.md', HEADER)
        self.put('scripts/utils.py', 'a')
        self.put('../peer/tests/utils.py', 'b')
        args = ['--suite', str(self.root)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(suite.main(args), 0)
            self.put('../peer/scripts/utils.py', 'b')
            self.assertEqual(suite.main(args), 1)
            self.assertEqual(suite.main(args + ['--ignore-duplicate', 'scripts/utils.py']), 0)

    def test_body_control_in_inline_math(self):
        self.put('SKILL.md', HEADER + '`^{\text S}`\nvertical\x0btab')
        self.assertIn("CONTROL SKILL.md:5 '\\t'", self.notes())
        self.assertIn("CONTROL SKILL.md:6 '\\x0b'", self.notes())
        self.put('SKILL.md', HEADER + r'`^{\text S}`')
        self.assertNotIn('CONTROL', self.notes())
