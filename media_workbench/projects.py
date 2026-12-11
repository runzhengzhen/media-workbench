"""Local article projects and version-bound human review records."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import threading
import uuid

STAGES = [
    ('brief', '需求与甲方意见'), ('research', '核真录研究与事实核验'),
    ('manuscript', '正文与来源'), ('charts', '数据可视化'), ('cover', '封面头图'),
    ('layout', '秀米排版'), ('sync', '同步公众号草稿'), ('delivery', '复核与交付'),
]
LOCK = threading.RLock()
PACKAGE = Path(__file__).resolve().parent


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_workspace(path):
    root = Path(path).expanduser().resolve()
    if root == PACKAGE or PACKAGE in root.parents:
        raise ValueError('项目必须位于安装包之外')
    for parent in (root, *root.parents):
        if (parent / '.git').exists():
            raise ValueError('私人稿件项目不能放在 Git 工作树内')
    return root


def write_json(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
    Path(path).chmod(0o600)


def initialize(path, title):
    root = check_workspace(path)
    if not isinstance(title, str) or not title.strip():
        raise ValueError('请输入项目标题')
    root.mkdir(parents=True, exist_ok=False, mode=0o700)
    for name in ('inputs', 'feedback', 'research', 'manuscript', 'charts', 'covers', 'layout', 'delivery', 'runs', 'reviews'):
        (root / name).mkdir(mode=0o700)
    write_json(root / 'project.json', {'schema': 1, 'title': title, 'created': now(), 'id': uuid.uuid4().hex})
    (root / 'brief.md').write_text('# 公众号推文制作需求\n\n请填写：受众、目标、甲方意见、当前稿件、素材授权和交付时间。\n', encoding='utf-8')
    (root / 'brief.md').chmod(0o600)
    return status(root)


def load(path):
    root = check_workspace(path)
    meta = json.loads((root / 'project.json').read_text(encoding='utf-8'))
    if meta.get('schema') != 1:
        raise ValueError('不支持的项目格式')
    return root, meta


def project_file(root, name, exists=False):
    if not isinstance(name, str) or not name:
        raise ValueError('需要项目内相对路径')
    rel = Path(name)
    if rel.is_absolute() or '..' in rel.parts:
        raise ValueError('仅接受项目内相对路径')
    result = (root / rel).resolve()
    if root not in result.parents or any(p.is_symlink() for p in [root / Path(*rel.parts[:i]) for i in range(1, len(rel.parts)+1)]):
        raise ValueError('路径不能离开项目或通过符号链接')
    if exists and not result.is_file():
        raise ValueError('文件不存在：' + name)
    return result


def snapshot(root):
    rows = []
    for folder in ('project.json', 'brief.md', 'inputs', 'feedback', 'research', 'manuscript', 'charts', 'covers', 'layout', 'delivery'):
        p = root / folder
        paths = [p] if p.is_file() else sorted(p.rglob('*'))
        for f in paths:
            if f.is_symlink() or not f.is_file():
                continue
            rel = f.relative_to(root).as_posix()
            project_file(root, rel, exists=True)
            rows.append((rel, digest(f.read_bytes())))
    return digest(json.dumps(rows, ensure_ascii=False).encode())


def status(path):
    root, meta = load(path)
    version = snapshot(root)
    records = [json.loads(p.read_text()) for p in sorted((root / 'reviews').glob('*.json'))]
    stages = []
    for sid, label in STAGES:
        review = next((r for r in reversed(records) if r['stage'] == sid), None)
        evidence_current = True
        if review:
            for row in review['evidence']:
                try:
                    evidence_current &= digest(project_file(root, row['path'], True).read_bytes()) == row['sha256']
                except (ValueError, OSError):
                    evidence_current = False
        stages.append({'id': sid, 'label': label, 'review': review,
                       'status': 'pending' if not review else ('stale' if review['content_digest'] != version or not evidence_current else 'recorded')})
    return {'project': meta, 'root': str(root), 'content_digest': version, 'stages': stages,
            'files': [{'path': p.relative_to(root).as_posix(), 'bytes': p.stat().st_size}
                      for p in sorted(root.rglob('*')) if p.is_file() and not p.is_symlink()
                      and p.relative_to(root).parts[0] not in ('runs', 'reviews')],
            'review_meaning': 'recorded 是人工声明及本地内容指纹，不是平台验证或自动事实判断'}


def review(path, stage, note, evidence, expected_digest, url=''):
    with LOCK:
        root, _ = load(path)
        if stage not in dict(STAGES) or not isinstance(note, str) or not note.strip():
            raise ValueError('需要有效阶段和具体复核说明')
        current = snapshot(root)
        if expected_digest != current:
            raise ValueError('项目内容已变化，请重新查看并复核')
        if not isinstance(evidence, list) or not evidence:
            raise ValueError('至少选择一项本地证据文件')
        rows = []
        for name in evidence:
            file = project_file(root, name, exists=True)
            rows.append({'path': name, 'sha256': digest(file.read_bytes())})
        if stage == 'sync':
            from urllib.parse import urlparse
            parsed = urlparse(url)
            if parsed.scheme != 'https' or parsed.hostname != 'mp.weixin.qq.com' or parsed.username or parsed.password or parsed.query or parsed.fragment:
                raise ValueError('后台地址须为不带 token、查询参数或片段的 https://mp.weixin.qq.com/ 路径；详情记在本地说明')
        record = {'stage': stage, 'note': note, 'evidence': rows, 'content_digest': current,
                  'platform_url': url, 'recorded_at': now(), 'kind': 'human_attestation',
                  'platform_verified_by_tool': False}
        write_json(root / 'reviews' / (datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f') + '.json'), record)
        return record


def import_file(path, source, destination):
    root, _ = load(path)
    source = Path(source).expanduser().resolve()
    if not source.is_file():
        raise ValueError('输入不是文件')
    output = project_file(root, destination)
    if output.parent != root / 'inputs':
        raise ValueError('导入素材只写入 inputs 的新文件')
    data = source.read_bytes()
    with output.open('xb') as handle:
        handle.write(data)
    output.chmod(0o600)
    return {'path': destination, 'sha256': digest(data), 'bytes': len(data)}
