"""Article-production adapters for reviewed, independently maintained projects."""
import os
from pathlib import Path
import re
import sys

from .projects import project_file

EXT_OPS = {
 'research-ingest': ('research','导入文献并保留文本位置',[('source','TXT / Markdown / DOCX / PDF 项目内路径')]),
 'source-snapshot': ('research','建立来源文件哈希台账',[('registry','来源清单 JSON 项目内路径')]),
 'source-verify': ('research','复核来源文件是否变化',[('manifest','来源台账 JSON 项目内路径')]),
 'word-footnotes': ('manuscript','生成带原生脚注的 Word 副本',[('source','DOCX 项目内路径'),('notes','脚注 JSON 项目内路径')]),
 'policy-build': ('research','用本地语料建立证据图谱',[('source','政策 JSONL / TXT 项目内路径')]),
 'policy-query': ('research','检索图谱并保留原文证据',[('graph','图谱 JSON 项目内路径'),('question','检索问题')]),
 'policy-figures': ('charts','生成证据图谱 SVG 图',[('graph','图谱 JSON 项目内路径')]),
 'blender-render': ('cover','渲染可编辑的三维示例配图',[('blender','Blender 可执行文件绝对路径'),('resolution','方形输出尺寸 64–2048（默认 512）')]),
 'blender-inspect': ('cover','检查 Blender 场景副本',[('source','BLEND 项目内路径'),('blender','Blender 可执行文件绝对路径')]),
 'blender-mcp-config': ('cover','生成 Blender MCP 客户端配置',[('client','codex / cursor / claude / vscode')]),
 'chat-words': ('brief','从聊天导出提取词频',[('source','聊天导出 JSON 项目内路径')]),
 'chat-report': ('brief','生成聊天统计与检索报告',[('inputs','聊天导出 JSON 项目内路径，逗号分隔')]),
 'article-offline': ('research','整理已保存推文的离线副本',[('source','HTML 项目内路径')]),
 'photo-panels': ('cover','生成双图文字底板',[('images','两张图片项目内路径，逗号分隔'),('font','合法字体文件绝对路径'),('title','标题（可留空）'),('footer','底注（可留空）')]),
 'photo-scrapbook': ('cover','生成双图手账拼版',[('images','两张图片项目内路径，逗号分隔')]),
 'collect-assets': ('research','收集选定的本地作品或 IP 素材副本',[('inputs','选定文件的绝对路径，逗号分隔')]),
 'paperbanana-diagram': ('charts','用已配置的 PaperBanana 生成图解（联网）',[('checkout','已准备好的 PaperBanana 目录'),('python','其 Python 解释器绝对路径'),('source','允许上传的说明 TXT 项目内路径'),('caption','图解目标'),('allow_network','会上传说明并调用模型；授权后填 yes')]),
 'topic-prepare': ('research','将自己的评论整理为主题分析输入',[('checkout','众筹出版分析项目目录'),('python','其 Python 解释器绝对路径'),('source','自有评论 JSONL 项目内路径')]),
 'ai-policy-analyze': ('research','分析自有政策及 AMR 缓存',[('checkout','已解压的 AI 政策分析代码目录'),('python','其 Python 解释器绝对路径'),('corpus','自有政策 CSV 项目内路径'),('mapping','映射 CSV 项目内路径'),('amr','AMR 预测 CSV 项目内路径')]),
}
EXTERNAL = {'paperbanana-diagram','topic-prepare','ai-policy-analyze'}


def build(root, operation, fields, run_id, bundled, env):
    def required(key):
        value=fields.get(key,'')
        if not value:raise ValueError('缺少参数：'+key)
        return value
    def file(key):return str(project_file(root,required(key),True))
    def files(key):return [str(project_file(root,p.strip(),True)) for p in required(key).split(',')]
    external=[]
    sr=bundled/'social-science-autoresearch'
    pg=bundled/'PolicyGraphRAG'
    bw=bundled/'blender-agent-workshop'
    wx=bundled/'wechat-toolbox'
    output=root/'research'/run_id
    if operation in {'research-ingest','source-snapshot','source-verify','word-footnotes'}:
        env['PYTHONPATH']=os.pathsep.join([str(sr/'src'),str(bundled.parent)])
        command=[sys.executable,'-m','ssresearch']
        if operation=='research-ingest':command+=['ingest',file('source'),'--output',str(output.with_suffix('.json'))]
        elif operation=='word-footnotes':command+=['docx','footnotes','--input',file('source'),'--notes',file('notes'),'--output',str(root/'manuscript'/(run_id+'.docx'))]
        elif operation=='source-snapshot':command+=['evidence','snapshot','--input',file('registry'),'--root',str(root),'--output',str(output.with_suffix('.json'))]
        else:command+=['evidence','verify','--manifest',file('manifest'),'--root',str(root),'--output',str(output.with_suffix('.json'))]
    elif operation.startswith('policy-'):
        env['PYTHONPATH']=str(pg)
        command=[sys.executable,'-m','policygraph']
        if operation=='policy-build':command+=['build','--input',file('source'),'--output',str(output),'--community','components']
        elif operation=='policy-query':command+=['query','--graph',file('graph'),'--question',required('question'),'--output',str(output.with_suffix('.json'))]
        else:command+=['plot','--graph',file('graph'),'--output',str(root/'charts'/run_id)]
    elif operation=='blender-mcp-config':
        client=fields.get('client') or 'codex'
        if client not in {'codex','cursor','claude','vscode'}:raise ValueError('不支持的 MCP 客户端')
        command=[sys.executable,str(bw/'workshop.py'),'mcp','config','--client',client]
    elif operation in {'blender-render','blender-inspect'}:
        app=Path(required('blender')).expanduser().resolve()
        if not app.is_file() or not os.access(app,os.X_OK):raise ValueError('请指定可运行的 Blender 程序')
        command=[sys.executable,'-m','media_workbench.helpers',operation,'--workspace',str(root/'covers'/run_id),'--blender',str(app)]
        if operation=='blender-inspect':command+=['--source',file('source')]
        else:
            size=int(fields.get('resolution') or '512')
            if not 64<=size<=2048:raise ValueError('尺寸须为 64–2048')
            command+=['--resolution',str(size)]
    elif operation=='chat-words':
        command=[sys.executable,str(wx/'tools/chat_words.py'),file('source'),'--output',str(root/'feedback'/(run_id+'.json'))]
    elif operation=='chat-report':
        command=[sys.executable,str(wx/'tools/chat_report.py'),*files('inputs'),'--output',str(root/'feedback'/run_id)]
    elif operation=='article-offline':
        command=[sys.executable,str(wx/'tools/article_archive.py'),'--html',file('source'),'--output',str(output)]
    elif operation in {'photo-panels','photo-scrapbook'}:
        images=files('images')
        if len(images)!=2:raise ValueError('需要恰好两张图片')
        script='photo_panels.py' if operation=='photo-panels' else 'photo_scrapbook.py'
        command=[sys.executable,str(wx/'tools'/script),*images,'--output',str(root/'covers'/run_id)]
        if operation=='photo-panels':
            font=Path(required('font')).expanduser().resolve()
            if not font.is_file():raise ValueError('字体文件不存在')
            external.append(font);command+=['--font',str(font),'--title',fields.get('title',''),'--footer',fields.get('footer','')]
    elif operation=='collect-assets':
        paths=[Path(p.strip()).expanduser().resolve() for p in required('inputs').split(',')]
        if any(not p.is_file() for p in paths):raise ValueError('仅接受明确选择的现有文件')
        external+=paths
        command=[sys.executable,str(wx/'tools/collect_artifacts.py'),*[str(p) for p in paths],'--output',str(root/'inputs'/run_id)]
    elif operation in EXTERNAL:
        from .registry import external_script
        checkout=Path(required('checkout')).expanduser().resolve()
        script=external_script(operation,checkout)
        python=Path(required('python')).expanduser().resolve()
        if not python.is_file() or not os.access(python,os.X_OK) or not re.fullmatch(r'python(?:\d+(?:\.\d+)*)?',python.name):
            raise ValueError('请指定此工具环境中的 Python 解释器')
        external.append(script)
        command=[str(python),str(script)]
        if operation=='paperbanana-diagram':
            if fields.get('allow_network')!='yes':raise ValueError('此工具会上传说明并调用付费模型；需要本轮授权后填写 yes')
            cfg=checkout/'configs/model_config.yaml';data=checkout/'data/PaperBananaBench/diagram'
            if not cfg.is_file() or not (data/'ref.json').is_file() or not (data/'images').is_dir():
                raise ValueError('先按原项目准备模型配置与参考数据；工作台不自动下载或写入工具源码目录')
            external.append(cfg)
            command+=['--content-file',file('source'),'--caption',required('caption'),'--output',str(root/'charts'/(run_id+'.png')),'--task','diagram','--num-candidates','1','--retrieval-setting','none']
        elif operation=='topic-prepare':command+=['--work',str(output),'prepare','--source',file('source')]
        else:command+=['analyze','--corpus',file('corpus'),'--mapping',file('mapping'),'--amr',file('amr'),'--output',str(output)]
    else:raise ValueError('未知扩展操作')
    return command,env,external
