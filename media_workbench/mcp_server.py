"""Local stdio MCP for one article project; no general shell tool."""
import argparse
import json
import sys
from . import operations, projects


def tools():
    return [
      {'name':'project_status','description':'查看当前公众号项目、文件与人工复核状态。',
       'inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
      {'name':'workbench_doctor','description':'检查固定组件文件及本机工具位置，不连接应用。',
       'inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
      {'name':'list_operations','description':'列出固定操作及参数字段，包含微信、核真录、PS、Illustrator、秀米。',
       'inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
      {'name':'list_integrations','description':'列出公开子项目、来源版本与随包、外部配置或链接等集成方式。',
       'inputSchema':{'type':'object','properties':{},'additionalProperties':False}},
      {'name':'plan_operation','description':'生成输入与输出明确的计划，不执行应用；参数先参考 list_operations。',
       'inputSchema':{'type':'object','properties':{'operation':{'type':'string','enum':list(operations.OPS)},
          'fields':{'type':'object','additionalProperties':{'type':'string'}}},'required':['operation','fields'],'additionalProperties':False}},
      {'name':'execute_plan','description':'仅在当前任务已授权且核对计划后执行。应用命令可能修改新文件；失败不自动重试。',
       'inputSchema':{'type':'object','properties':{'id':{'type':'string'},'plan_digest':{'type':'string'},
          'confirmed':{'type':'boolean','const':True}},'required':['id','plan_digest','confirmed'],'additionalProperties':False}},
      {'name':'record_review','description':'记录有依据的人工复核声明。不得替用户编造确认；不执行平台同步或发布。',
       'inputSchema':{'type':'object','properties':{'stage':{'type':'string','enum':[s[0] for s in projects.STAGES]},
          'note':{'type':'string'},'evidence':{'type':'array','items':{'type':'string'}},
          'content_digest':{'type':'string'},'url':{'type':'string'}},
          'required':['stage','note','evidence','content_digest'],'additionalProperties':False}}
    ]


def call(project,name,args):
    if name=='project_status':return projects.status(project)
    if name=='workbench_doctor':return operations.doctor()
    if name=='list_operations':return operations.catalog()
    if name=='list_integrations':
        from .registry import catalog
        return catalog()
    if name=='plan_operation':return operations.plan(project,args['operation'],args['fields'])
    if name=='execute_plan':return operations.run(project,args['id'],args['plan_digest'],args['confirmed'])
    if name=='record_review':return projects.review(project,args['stage'],args['note'],args['evidence'],args['content_digest'],args.get('url',''))
    raise ValueError('Unknown tool')


def response(project,request):
    rid=request.get('id')
    if rid is None:return None
    try:
        method=request.get('method')
        if method=='initialize':
            result={'protocolVersion':'2024-11-05','capabilities':{'tools':{}},
                    'serverInfo':{'name':'public-account-media-workbench','version':'0.4.0'}}
        elif method=='ping':result={}
        elif method=='tools/list':result={'tools':tools()}
        elif method=='tools/call':
            params=request.get('params',{})
            try:
                value=call(project,params['name'],params.get('arguments',{}))
                result={'content':[{'type':'text','text':json.dumps(value,ensure_ascii=False)}]}
            except Exception as exc:
                result={'isError':True,'content':[{'type':'text','text':str(exc)}]}
        else:return {'jsonrpc':'2.0','id':rid,'error':{'code':-32601,'message':'Method not found'}}
        return {'jsonrpc':'2.0','id':rid,'result':result}
    except Exception as exc:
        return {'jsonrpc':'2.0','id':rid,'error':{'code':-32602,'message':str(exc)}}


def serve(project):
    projects.load(project)
    for line in sys.stdin:
        try:
            if len(line)>2*1024*1024:raise ValueError('MCP message too large')
            req=json.loads(line)
            if not isinstance(req,dict):raise ValueError('Expected object')
            reply=response(project,req)
        except Exception as exc:
            reply={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':str(exc)}}
        if reply is not None:
            print(json.dumps(reply,ensure_ascii=False),flush=True)
