"""Static suite audit with optional trusted unittest discovery."""
import argparse
import hashlib
import subprocess
import sys
import re
from pathlib import Path
from collections import defaultdict
from quick_validate import check
from skill_audit import files


def digest(p):
    raw = p.read_bytes()
    if b'\0' not in raw:
        raw = raw.replace(b'\r\n', b'\n').replace(b'\r', b'\n')
    return hashlib.sha256(raw).hexdigest()


RUNNER = """
import unittest, sys
class Count(unittest.TextTestResult):
    passed = 0
    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed += 1
suite = unittest.defaultTestLoader.discover('tests')
result = unittest.TextTestRunner(resultclass=Count).run(suite)
print('SUCCESSES=', result.passed, flush=True)
sys.exit(not result.wasSuccessful())
"""


def run_tests(skill):
    proc = subprocess.run([sys.executable, '-B', '-c', RUNNER],
                          cwd=skill, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding='utf-8', errors='replace')
    count = re.search(r'SUCCESSES= (\d+)\s*$', proc.stdout)
    passed = int(count[1]) if count else 0
    code = proc.returncode or int(not count)
    if code:
        print(proc.stdout)
    print(f'[TESTS] {skill.name} exit={code} passed={passed}')
    return code, passed


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--suite', required=True, type=Path)
    parser.add_argument('--only', nargs='+')
    parser.add_argument('--run-tests', action='store_true', help='Execute trusted suites only')
    parser.add_argument('--retired', action='append', default=[], help='Former skill name, repeatable')
    parser.add_argument('--ignore-duplicate', action='append', default=[], metavar='CATEGORY/NAME',
                        help='Exclude one category and basename from duplicate comparisons. Repeatable.')
    args = parser.parse_args(argv)
    groups = defaultdict(dict)
    errors = passed = failed = found = 0
    selected = set(args.only or [])
    for s in sorted(args.suite.iterdir()):
        if not (s / 'SKILL.md').is_file() or (selected and s.name not in selected):
            continue
        found += 1
        print(f'=== {s.name} ===')
        errors += check(s, True)
        for p in files(s):
            rel = p.relative_to(s)
            if rel.parts[0] in ('scripts', 'references', 'tests'):
                key = f'{rel.parts[0]}/{p.name}'
                if key not in args.ignore_duplicate:
                    groups[key][p] = digest(p)
            if p.suffix.lower() in ('.md', '.py', '.yaml'):
                content = p.read_text('utf-8-sig', errors='replace')
                for old in args.retired:
                    if re.search(r'(?<![\w-])' + re.escape(old) + r'(?![\w-])', content):
                        print('[ERROR] RETIRED', s.name, rel, old)
                        errors += 1
        if (s / 'tests').is_dir():
            if args.run_tests:
                code, count = run_tests(s)
                failed += int(code != 0)
                passed += count
            else:
                print('[TESTS] skipped (requires --run-tests)')
    if not found or selected and found != len(selected):
        parser.error('Empty suite or missing --only target')
    for name, paths in sorted(groups.items()):
        if len({p.relative_to(args.suite).parts[0] for p in paths}) < 2:
            continue
        drift = len(set(paths.values())) > 1
        errors += int(drift)
        print('[DRIFTED]' if drift else '[IDENTICAL]', name,
              *(f'{p.relative_to(args.suite).as_posix()}={h}' for p, h in paths.items()))
    print(f'Skills={found} errors={errors} tests_passed={passed} failed_suites={failed}')
    return int(bool(errors or failed))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(main())
