"""Reviewed public repositories and explicitly configured external adapters."""
import hashlib
import json
from pathlib import Path


def catalog():
    return json.loads(Path(__file__).with_name('integrations.json').read_text(encoding='utf-8'))


def external_script(operation, checkout):
    for entry in catalog()['repositories']:
        spec = entry.get('external', {})
        if spec.get('operation') != operation:
            continue
        script = Path(checkout) / spec['script']
        if not script.is_file():
            raise ValueError('工具入口不存在：' + spec['script'])
        if hashlib.sha256(script.read_bytes()).hexdigest() != spec['sha256']:
            raise ValueError('外部工具入口与已审阅版本不同；先核对版本并更新集成记录')
        return script
    raise ValueError('没有已审阅的外部适配器')
