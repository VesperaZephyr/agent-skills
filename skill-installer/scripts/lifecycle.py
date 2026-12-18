"""Per-skill staging, provenance and reversible swaps."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

LOCK = '.skill-source.json'
VALIDATOR = Path(__file__).resolve().parents[2] / 'skill-creator/scripts/quick_validate.py'


CACHE_DIRS = {'__pycache__', '.pytest_cache'}
BYTECODE = ('.pyc', '.pyo')


def hashes(root):
    result = {}
    def fail(exc):
        raise exc
    for folder, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = [d for d in dirs if d not in CACHE_DIRS]
        names = [n for n in names if not n.endswith(BYTECODE)]
        for name in sorted(dirs + names):
            p = Path(folder) / name
            if p.is_symlink() or getattr(p, 'is_junction', lambda: False)():
                raise ValueError(f'Unsupported link: {p}')
            if name in names and p != root / LOCK:
                result[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return result


def record(stage, repo, path, ref, sha):
    lock = stage / LOCK
    if lock.exists() or lock.is_symlink():
        raise ValueError(f'Reserved source file: {LOCK}')
    data = dict(repo=repo, path=path, ref=ref, commit=sha,
                installed_at=datetime.now(timezone.utc).isoformat(), files=hashes(stage))
    lock.write_bytes((json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf8'))


def load(root):
    path = root / LOCK
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'Missing or unsafe {path}. Cannot infer installation source.')
    data = json.loads(path.read_bytes().decode('utf8'))
    if not isinstance(data, dict) or not all(isinstance(data.get(k), str) and data[k] for k in ('repo', 'path', 'ref', 'commit')) or not isinstance(data.get('files'), dict):
        raise ValueError('Malformed installation record')
    # Older records may include ephemeral files. Leave the on-disk lock intact.
    data['files'] = {k: v for k, v in data['files'].items()
                     if not k.endswith(BYTECODE) and CACHE_DIRS.isdisjoint(k.split('/')[:-1])}
    return data


def diff(before, after):
    return [f"{'A' if k not in before else 'D' if k not in after else 'M'} {k}"
            for k in sorted(before.keys() | after.keys()) if before.get(k) != after.get(k)]


def hook(root, run_tests):
    tests = (root / 'tests').is_dir()
    print(f'{root.name}: tests={tests}')
    peers = sorted(set(re.findall(r'\.\./([\w-]+)/', (root / 'SKILL.md').read_text('utf-8'))))
    if peers:
        print('Possible companions:', ', '.join(peers))
    if VALIDATOR.is_file():
        # Keep user-site PyYAML visible without importing from the candidate or PYTHONPATH.
        env = os.environ.copy()
        env.pop('PYTHONPATH', None)
        result = subprocess.run([sys.executable, '-B', str(VALIDATOR), str(root.resolve())],
                                cwd=VALIDATOR.parent, env=env)
        print('Validation exit:', result.returncode)
        if result.returncode:
            raise ValueError('Validation failed')
    else:
        print('Validation skipped: sibling validator absent')
    if tests and run_tests:
        result = subprocess.run([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests'],
                       cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print(result.stdout.decode('utf-8', errors='replace'))
        result.check_returncode()


def replace(dest, src, action, run_tests, provenance=None, baseline=None):
    """Stage beside destination. Retain displaced trees, including on rollback."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix='.skill-stage-') as tmp:
        stage = Path(tmp) / 'candidate'
        shutil.copytree(src, stage, ignore=shutil.ignore_patterns('.git'))
        if provenance:
            record(stage, *provenance)
        else:
            load(stage)
            hashes(stage)
        backup = None
        if action != 'install':
            if hashes(dest) != baseline:
                raise ValueError('Local files changed during staging')
            store = dest.parent / '.skill-backups'
            if store.is_symlink() or store.resolve() != store:
                raise ValueError('Unsafe backup directory')
            store.mkdir(exist_ok=True)
            backup = store / (dest.name + '-' + uuid.uuid4().hex)
            dest.rename(backup)
            print('Backup:', backup)
        elif os.path.lexists(dest):
            raise ValueError(f'Destination already exists: {dest}')
        try:
            stage.rename(dest)
            try:
                hook(dest, run_tests)
            except BaseException:
                dest.rename(stage)
                raise
        except BaseException:
            if backup:
                backup.rename(dest)
            raise
        print(f'{action} OK: {dest}')
