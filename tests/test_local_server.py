import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from media_workbench.projects import initialize
from media_workbench.server import make_server


class LocalServerTests(unittest.TestCase):
    def test_http_session_and_cross_site_boundary(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)/'project';initialize(root,'虚构测试')
            try:server=make_server(root,0)
            except PermissionError:self.skipTest('loopback bind unavailable in this sandbox')
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            try:
                def request(method,path,body=None,headers=None):
                    conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
                    conn.request(method,path,body=body,headers=headers or {})
                    response=conn.getresponse();data=response.read();code=response.status;conn.close()
                    return code,data
                code,data=request('GET','/api/state');self.assertEqual(code,200)
                token=json.loads(data)['token']
                code,data=request('GET','/api/integrations');self.assertEqual(code,200)
                self.assertIn('repositories',json.loads(data))
                self.assertEqual(request('GET','/api/state',headers={'Host':'evil.example'})[0],403)
                payload=json.dumps({'operation':'cover-template','fields':{'title':'虚构测试'}})
                self.assertEqual(request('POST','/api/plan',payload,{'Content-Type':'application/json'})[0],403)
                headers={'X-Workbench-Token':token,'Content-Type':'application/json','Origin':'https://evil.example'}
                self.assertEqual(request('POST','/api/plan',payload,headers)[0],403)
                headers['Origin']=f'http://127.0.0.1:{server.server_port}'
                code,data=request('POST','/api/plan',payload,headers);self.assertEqual(code,200)
                self.assertIn('plan_digest',json.loads(data))
                self.assertEqual(request('GET','/api/file?path=../private')[0],400)
                self.assertEqual(request('GET','/')[0],200)
            finally:server.shutdown();server.server_close();thread.join()


if __name__=='__main__':unittest.main()
