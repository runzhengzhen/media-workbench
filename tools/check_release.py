"""Verify the explicit, reviewed release manifest; never scan input directories."""
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'docs/public-files.json'
EXCLUDE = {'.git', '.venv', '__pycache__', 'dist', '.pytest_cache'}


def files_under(root, skip_components=False):
    result = set()
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in EXCLUDE]
        here = Path(folder)
        if skip_components and here == root / 'projects':
            dirs[:] = []
        for name in files:
            if name in EXCLUDE:
                continue
            result.add((here / name).relative_to(root).as_posix())
    return result


def verify():
    records = json.loads((ROOT / MANIFEST).read_text(encoding='utf-8'))['files']
    actual = files_under(ROOT, skip_components=True)
    if not (ROOT / '.git').exists() and (ROOT / 'PKG-INFO').is_file():
        actual.discard('PKG-INFO')  # Build-generated source-distribution metadata.
    expected = {r['path'] for r in records} | {MANIFEST}
    if actual != expected:
        raise ValueError({'unlisted': sorted(actual - expected), 'missing': sorted(expected - actual)})
    for row in records:
        path = ROOT / row['path']
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != row['sha256']:
            raise ValueError('Changed since review: ' + row['path'])
        if path.suffix.lower() in {'.docx', '.pdf', '.xlsx', '.sqlite', '.png', '.jpg', '.zip', '.psd'}:
            raise ValueError('Binary project material is not part of this release: ' + row['path'])
        content = data.decode('utf-8')
        # Construct markers to avoid matching this checker itself.
        forbidden = ['/' + 'Users/', '/home' + '/', 'gh' + 'p_', 'github' + '_pat_', '-----BEGIN ' + 'PRIVATE KEY']
        if any(marker in content for marker in forbidden):
            raise ValueError('Private path or credential marker: ' + row['path'])
    lock = json.loads((ROOT / 'projects/components.lock.json').read_text())
    count = 0
    for component in lock['components']:
        root = ROOT / 'projects' / component['name']
        entries = {r['path']: r['sha256'] for r in component['files']}
        if files_under(root) != set(entries):
            raise ValueError('Component file set differs: ' + component['name'])
        if (root / '.git').exists():
            commit = subprocess.check_output(['git', '-C', str(root), 'rev-parse', 'HEAD'], text=True).strip()
            if commit != component['commit']:
                raise ValueError('Component commit differs: ' + component['name'])
        for name, sha in entries.items():
            if hashlib.sha256((root / name).read_bytes()).hexdigest() != sha:
                raise ValueError('Component changed: ' + component['name'] + '/' + name)
        count += len(entries)
    print(f"Verified {len(expected)} parent files and {count} exact public component files; no unlisted files")


if __name__ == '__main__':
    verify()
