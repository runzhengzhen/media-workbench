"""Verify the explicit, reviewed release manifest; never scan input directories."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'docs/public-files.json'
EXCLUDE = {'.git', '.venv', '__pycache__', 'dist', '.pytest_cache'}


def verify():
    records = json.loads((ROOT / MANIFEST).read_text(encoding='utf-8'))['files']
    actual = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*')
              if p.is_file() and not EXCLUDE.intersection(p.relative_to(ROOT).parts)}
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
    print(f"Verified {len(expected)} allowlisted files and hashes; no binary project material or local paths")


if __name__ == '__main__':
    verify()
