"""Explicit adapters to bundled components; no shell or implicit platform writes."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid

from .projects import PACKAGE, LOCK, digest, load, project_file, snapshot, write_json
from .extensions import EXT_OPS, EXTERNAL, build as build_extension

BUNDLED = PACKAGE.parent / 'projects' if (PACKAGE.parent / 'projects/components.lock.json').is_file() else PACKAGE / 'components'

# Fields are also used by the local UI; all descriptions refer to existing tools.
OPS = {
 'feedback': ('brief', '整理甲方意见', [('inputs','导出 JSON 路径，逗号分隔'), ('keywords','检索词，逗号分隔（可留空）')]),
 'wechat-export': ('brief', '从本地快照导出指定会话', [('data_dir','读取器快照目录（本地绝对路径）'), ('account','账号目录 ID'), ('chat','会话 ID')]),
 'research-new': ('research', '建立核真录子项目', []),
 'chart-draft': ('charts', '核真录数据层草图', [('data','数据 CSV 项目内路径'), ('title','图标题'), ('source_note','数据来源说明')]),
 'chart-preflight': ('charts', 'Illustrator 作业预检', [('job','作业 JSON 项目内路径'), ('stage','import 或 export')]),
 'illustrator-inspect': ('charts', 'Illustrator 对象检查', [('job','检查 JSON 项目内路径'), ('app','Illustrator .app 路径')]),
 'illustrator-import': ('charts', '在 Illustrator 拼装新图', [('job','作业 JSON 项目内路径'), ('app','Illustrator .app 路径')]),
 'illustrator-export': ('charts', '从 Illustrator 导出 PNG', [('job','作业 JSON 项目内路径'), ('app','Illustrator .app 路径')]),
 'cover-template': ('cover', '生成横方双版式原生 PS 脚本', [('title','封面标题'), ('subtitle','副标题（可留空）'), ('font','已安装字体 PostScript 名（可留空）')]),
 'photoshop-probe': ('cover', 'Photoshop 只读连接检查', [('config','PS 配置 JSON 项目内路径')]),
 'photoshop-tools': ('cover', '发现 Photoshop 标准 MCP 工具', [('config','PS 配置 JSON 项目内路径')]),
 'photoshop-compose': ('cover', 'Photoshop 分层合成', [('config','PS 配置 JSON 项目内路径'), ('job','合成 JSON 项目内路径')]),
 'photoshop-template': ('cover', '在 Photoshop 执行封面 JSX', [('config','PS 配置 JSON 项目内路径'), ('script','已审阅 JSX 项目内路径')]),
 'layout-import': ('layout', '从 Markdown 建立秀米稿', [('source','Markdown 项目内路径'), ('theme','editorial / youth / warm')]),
 'layout-check': ('layout', '检查秀米稿与配图', []),
 'layout-build': ('layout', '导出秀米内联 HTML', []),
 'audit-docx': ('manuscript', '核对 Word 稿件', [('source','DOCX 项目内路径'), ('rules','检查规则 JSON（可留空）')]),
}
OPS.update(EXT_OPS)
APP_OPS = {'illustrator-inspect','illustrator-import','illustrator-export','photoshop-probe',
           'photoshop-tools','photoshop-compose','photoshop-template','blender-render','blender-inspect'} | EXTERNAL
PROCESSES = {}


def catalog():
    return [{'id': key, 'stage': row[0], 'label': row[1], 'fields': [{'id': a, 'label': b} for a,b in row[2]],
             'opens_application_or_server': key in APP_OPS} for key,row in OPS.items()]


def doctor():
    lock = json.loads((BUNDLED / 'components.lock.json').read_text())
    errors=[]
    for comp in lock['components']:
        for row in comp['files']:
            path = BUNDLED / comp['name'] / row['path']
            if not path.is_file() or digest(path.read_bytes()) != row['sha256']:
                errors.append(comp['name'] + '/' + row['path'])
    return {'components':[{'name': c['name'], 'commit':c['commit'], 'license':c['license']} for c in lock['components']],
            'integrity_ok':not errors, 'errors':errors,
            'runtime':{tool:shutil.which(tool) for tool in ('node','osascript','zsh','swift')},
            'python':sys.version.split()[0], 'application_connection_tested':False,
            'platform_sync':'通过已登录的秀米/公众号界面执行并回看；没有附私有 API 或免登录同步接口'}


def prepare(path, operation, fields):
    root, meta = load(path)
    if operation not in OPS or not isinstance(fields, dict):
        raise ValueError('未知操作或参数格式')
    allowed = {x[0] for x in OPS[operation][2]}
    if set(fields) - allowed or any(not isinstance(v,str) for v in fields.values()):
        raise ValueError('参数必须来自操作字段，且为字符串')
    fields = {k:v.strip() for k,v in fields.items()}
    def required(key):
        value=fields.get(key,'')
        if not value: raise ValueError('缺少参数：'+key)
        return value
    def file(key): return str(project_file(root, required(key), True))
    nr = BUNDLED / 'nuclear-record'
    wx = BUNDLED / 'wechat-toolbox'
    xm = BUNDLED / 'xiumi-typesetter'
    run_id = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')+'-'+uuid.uuid4().hex[:8]
    out = root / 'runs' / run_id
    env = dict(os.environ)
    env['PYTHONPATH'] = os.pathsep.join((str(wx), str(xm/'src'), str(PACKAGE.parent)))
    env['PYTHONDONTWRITEBYTECODE']='1'
    command=[];external=[]
    if operation in EXT_OPS:
        command,env,external=build_extension(root,operation,fields,run_id,BUNDLED,env)
    elif operation=='feedback':
        files=[str(project_file(root, p.strip(), True)) for p in required('inputs').split(',')]
        command=[sys.executable,str(wx/'tools/editorial_workspace.py'),*files,'--output',str(root/'feedback'/run_id)]
        for keyword in fields.get('keywords','').split(','):
            if keyword.strip():command.extend(['--keyword',keyword.strip()])
    elif operation=='wechat-export':
        data=Path(required('data_dir')).expanduser().resolve()
        if not data.is_dir():raise ValueError('读取器快照目录不存在；不会自动寻找密钥或读取微信界面')
        command=[sys.executable,str(wx/'tools/export_chat.py'),'--data-dir',str(data),
                 '--account',required('account'),'--chat',required('chat'),'--output',str(root/'inputs'/(run_id+'.json'))]
    elif operation=='research-new':
        command=[sys.executable,str(nr/'nr.py'),'new',str(root/'research'/run_id),'--title',meta['title']]
    elif operation=='chart-draft':
        command=[sys.executable,str(nr/'toolkit/scripts/build_chart.py'),'--data',file('data'),
                 '--title',required('title'),'--source-note',required('source_note'),'--output',str(root/'charts'/(run_id+'.svg'))]
    elif operation=='chart-preflight':
        stage=fields.get('stage','import') or 'import'
        if stage not in ('import','export'):raise ValueError('stage 仅接受 import/export')
        command=[sys.executable,str(nr/'toolkit/scripts/preflight_chart_job.py'),'--job',file('job'),'--stage',stage]
    elif operation.startswith('illustrator-'):
        if sys.platform!='darwin':raise ValueError('已验证的 Illustrator 脚本桥接仅适用于 macOS')
        app=Path(required('app')).expanduser().resolve()
        if not app.is_dir() or app.suffix!='.app':raise ValueError('请指定实际 Illustrator .app')
        script={'illustrator-inspect':'inspect_illustrator.jsx','illustrator-import':'import_svg_to_ai.jsx',
                'illustrator-export':'export_ai_to_png.jsx'}[operation]
        if not (nr/'toolkit/scripts'/script).exists():raise ValueError('组件缺少该 JSX')
        env['ILLUSTRATOR_APP']=str(app)
        command=['zsh',str(nr/'toolkit/scripts/run_illustrator_jsx.sh'),str(nr/'toolkit/scripts'/script),file('job')]
    elif operation=='cover-template':
        command=[sys.executable,'-m','xiumi_typesetter','cover-template',str(root/'covers'/run_id),
                 '--period','both','--title',required('title')]
        for key in ('subtitle','font'):
            if fields.get(key):command.extend(['--'+key,fields[key]])
    elif operation.startswith('photoshop-'):
        verb={'photoshop-probe':'probe','photoshop-tools':'list','photoshop-compose':'compose','photoshop-template':'direct'}[operation]
        command=['node',str(nr/'toolkit/scripts/photoshop_mcp.mjs'),verb,'--config',file('config')]
        if operation=='photoshop-compose':command.extend(['--job',file('job')])
        if operation=='photoshop-template':command.extend(['--script',file('script')])
    elif operation.startswith('layout-'):
        layout=root/'layout/article'
        command=[sys.executable,'-m','xiumi_typesetter']
        if operation=='layout-import':
            theme=fields.get('theme') or 'editorial'
            if theme not in ('editorial','youth','warm'):raise ValueError('未知主题')
            if layout.exists():raise ValueError('已有排版稿，使用排版编辑器继续；不会覆盖')
            command.extend(['import-markdown',file('source'),str(layout),'--theme',theme])
        else:
            command.extend(['check' if operation=='layout-check' else 'build',str(layout)])
    elif operation=='audit-docx':
        command=[sys.executable,'-m','media_workbench','audit-docx',file('source')]
        if fields.get('rules'):command.extend(['--rules',file('rules')])
    version=snapshot(root)
    record={'id':run_id,'operation':operation,'fields':fields,'command':command,'cwd':str(root),
            'content_digest':version,'application_operation':operation in APP_OPS}
    if external:record['external_inputs']=[{'path':str(p),'sha256':digest(p.read_bytes())} for p in external]
    record['plan_digest']=digest(json.dumps(record,sort_keys=True,ensure_ascii=False).encode())
    return record, env, out


def plan(path, operation, fields):
    record, _, out=prepare(path,operation,fields)
    out.mkdir(mode=0o700)
    write_json(out/'plan.json',record)
    return record


def run(path, run_id, expected_plan_digest, confirmed=False):
    with LOCK:
        root,_=load(path)
        if confirmed is not True:raise ValueError('执行前需要明确确认计划')
        if not isinstance(run_id,str) or '/' in run_id or '..' in run_id:raise ValueError('无效计划 ID')
        out=root/'runs'/run_id
        record=json.loads((out/'plan.json').read_text())
        given=record.pop('plan_digest')
        actual=digest(json.dumps(record,sort_keys=True,ensure_ascii=False).encode())
        record['plan_digest']=given
        if actual!=given or expected_plan_digest!=given:raise ValueError('执行计划已变化')
        if (out/'result.json').exists() or (out/'started.json').exists():raise ValueError('计划已尝试，检查输出后另建新计划；不自动重试')
        if snapshot(root)!=record['content_digest']:raise ValueError('项目内容已变化，请重建计划')
        # Revalidate path inputs and construct the environment; execute only the saved, hashed command.
        current,env,_=prepare(root,record['operation'],record['fields'])
        if current.get('external_inputs')!=record.get('external_inputs'):
            raise ValueError('外部素材或工具配置已变化，请重建计划')
        write_json(out/'started.json',{'started_at':time.time()})
        started=time.monotonic()
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            try:
                proc=subprocess.run(record['command'],cwd=root,env=env,stdout=stdout,stderr=stderr,timeout=300,check=False)
                result={'returncode':proc.returncode,'status':'succeeded' if proc.returncode==0 else 'failed'}
            except (OSError,subprocess.TimeoutExpired) as exc:
                result={'returncode':None,'status':'failed','error':type(exc).__name__+': '+str(exc)}
        result.update({'id':run_id,'operation':record['operation'],'duration_seconds':round(time.monotonic()-started,2),
                       'stdout':str((out/'stdout.txt').relative_to(root)), 'stderr':str((out/'stderr.txt').relative_to(root)),
                       'meaning':'进程结果；不代表事实、视觉或线上保存已验收'})
        write_json(out/'result.json',result)
        for p in out.iterdir():p.chmod(0o600)
        return result


def start_editor(path):
    root,_=load(path)
    article=root/'layout/article/article.json'
    if not article.is_file():raise ValueError('先从 Markdown 建立秀米稿')
    key=str(root)
    if key in PROCESSES and PROCESSES[key][0].poll() is None:
        return {'url':PROCESSES[key][1], 'already_running':True}
    import socket
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
    env=dict(os.environ);env['PYTHONPATH']=str(BUNDLED/'xiumi-typesetter/src');env['PYTHONDONTWRITEBYTECODE']='1'
    proc=subprocess.Popen([sys.executable,'-m','xiumi_typesetter','serve',str(article.parent),'--port',str(port)],
                          env=env,cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(50):
        if proc.poll() is not None:raise ValueError('排版编辑器未启动')
        try:
            with socket.create_connection(('127.0.0.1',port),timeout=.1):break
        except OSError:time.sleep(.05)
    else:
        proc.terminate();raise ValueError('排版编辑器启动超时')
    url=f'http://127.0.0.1:{port}'
    PROCESSES[key]=(proc,url)
    return {'url':url,'meaning':'本地编辑器；不是秀米线上保存'}
