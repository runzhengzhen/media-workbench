"""One-project loopback UI. No telemetry, browser credentials or public hosting."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import secrets
from urllib.parse import urlsplit, parse_qs

from . import operations, projects


def make_server(project, port=8766):
    root,_=projects.load(project)
    token=secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass

        def trusted(self):
            return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')

        def send(self,code,data,kind='application/json; charset=utf-8'):
            if isinstance(data,(dict,list)):data=json.dumps(data,ensure_ascii=False)
            if isinstance(data,str):data=data.encode()
            self.send_response(code)
            for key,value in [('Content-Type',kind),('Content-Length',str(len(data))),('Cache-Control','no-store'),
                ('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),
                ('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")]:
                self.send_header(key,value)
            self.end_headers();self.wfile.write(data)

        def do_GET(self):
            if not self.trusted():return self.send(403,{'error':'只接受本机地址'})
            url=urlsplit(self.path)
            try:
                if url.path=='/api/state':
                    state=projects.status(root)
                    return self.send(200,{'token':token,'state':state,'operations':operations.catalog()})
                if url.path=='/api/doctor':return self.send(200,operations.doctor())
                if url.path=='/api/integrations':
                    from .registry import catalog
                    return self.send(200,catalog())
                if url.path=='/api/file':
                    p=projects.project_file(root,parse_qs(url.query).get('path',[''])[0],True)
                    if p.suffix.lower() not in ('.txt','.md','.json','.csv','.svg','.js','.jsx'):
                        raise ValueError('文本预览仅支持指定格式')
                    if p.stat().st_size>2*1024*1024:raise ValueError('文件过大，请在本地查看')
                    return self.send(200,{'path':str(p.relative_to(root)),'text':p.read_text(encoding='utf-8')})
                files={'/':('index.html','text/html'),'/app.js':('app.js','text/javascript'),'/style.css':('style.css','text/css')}
                if url.path in files:
                    name,kind=files[url.path]
                    return self.send(200,(Path(__file__).parent/'web'/name).read_bytes(),kind+'; charset=utf-8')
                return self.send(404,{'error':'未找到'})
            except (ValueError,OSError,KeyError) as exc:self.send(400,{'error':str(exc)})

        def do_POST(self):
            if not self.trusted() or self.headers.get('X-Workbench-Token')!=token:
                return self.send(403,{'error':'会话校验失败'})
            if self.headers.get('Origin') not in (None,'http://'+self.headers['Host']):
                return self.send(403,{'error':'拒绝跨站请求'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=1024*1024:raise ValueError('请求过大或为空')
                data=json.loads(self.rfile.read(size))
                if not isinstance(data,dict):raise ValueError('需要 JSON 对象')
                route=urlsplit(self.path).path
                if route=='/api/plan':result=operations.plan(root,data['operation'],data.get('fields',{}))
                elif route=='/api/run':result=operations.run(root,data['id'],data['plan_digest'],data.get('confirmed') is True)
                elif route=='/api/review':result=projects.review(root,data['stage'],data['note'],data['evidence'],data['content_digest'],data.get('url',''))
                elif route=='/api/import':result=projects.import_file(root,data['source'],data['destination'])
                elif route=='/api/editor':result=operations.start_editor(root)
                else:return self.send(404,{'error':'未找到'})
                self.send(200,result)
            except (ValueError,OSError,KeyError,TypeError) as exc:self.send(400,{'error':str(exc)})

    return ThreadingHTTPServer(('127.0.0.1',port),Handler)


def serve(project,port=8766):
    server=make_server(project,port)
    print(f'公众号推文制作工作台：http://127.0.0.1:{server.server_port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        server.server_close()
        for child,_ in operations.PROCESSES.values():
            if child.poll() is None:child.terminate()
