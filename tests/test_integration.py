import json
from pathlib import Path
import tempfile
import unittest

from media_workbench import projects, operations
from media_workbench.mcp_server import response


class IntegratedTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)/'article'
        projects.initialize(self.root,'虚构公众号制作')
        (self.root/'inputs/article.md').write_text('# 虚构标题\n\n这是一段虚构的完整正文。\n',encoding='utf-8')

    def tearDown(self):self.temp.cleanup()

    def execute(self,name,fields):
        plan=operations.plan(self.root,name,fields)
        return operations.run(self.root,plan['id'],plan['plan_digest'],True)

    def test_component_snapshot_integrity(self):
        self.assertTrue(operations.doctor()['integrity_ok'])

    def test_initialize_and_original_protection(self):
        with self.assertRaises(FileExistsError):projects.initialize(self.root,'again')
        source=Path(self.temp.name)/'source.txt';source.write_text('original')
        result=projects.import_file(self.root,source,'inputs/copy.txt')
        self.assertEqual((self.root/result['path']).read_text(),'original')
        with self.assertRaises(FileExistsError):projects.import_file(self.root,source,'inputs/copy.txt')
        with self.assertRaises(ValueError):projects.project_file(self.root,'../outside')

    def test_reject_git_worktree_and_symlink(self):
        repo=Path(self.temp.name)/'repo';repo.mkdir();(repo/'.git').mkdir()
        with self.assertRaises(ValueError):projects.initialize(repo/'private','bad')
        (self.root/'inputs/link.txt').symlink_to(self.root/'brief.md')
        with self.assertRaises(ValueError):projects.project_file(self.root,'inputs/link.txt')

    def test_layout_import_check_build_real_component(self):
        self.assertEqual(self.execute('layout-import',{'source':'inputs/article.md','theme':'editorial'})['returncode'],0)
        self.assertEqual(self.execute('layout-check',{})['returncode'],0)
        self.assertEqual(self.execute('layout-build',{})['returncode'],0)
        self.assertIn('虚构标题',(self.root/'layout/article/out/article.html').read_text())

    def test_cover_template_real_component_no_photoshop(self):
        self.assertEqual(self.execute('cover-template',{'title':'虚构封面'})['returncode'],0)
        scripts=list((self.root/'covers').rglob('*.jsx'))
        self.assertEqual(len(scripts),2)
        self.assertTrue(any(json.loads(p.read_text()).get('title')=='虚构封面'
                            for p in (self.root/'covers').rglob('upper.json')))

    def test_research_real_component(self):
        result=self.execute('research-new',{})
        self.assertEqual(result['returncode'],0)
        self.assertTrue(list((self.root/'research').iterdir()))

    def test_feedback_real_component(self):
        (self.root/'inputs/chat.json').write_text(json.dumps({'messages':[{
            'chat_id':'demo','time':'2026-01-01','speaker':'虚构甲方','body':'请修改封面标题','type':1}]}),encoding='utf-8')
        result=self.execute('feedback',{'inputs':'inputs/chat.json','keywords':'修改'})
        self.assertEqual(result['returncode'],0)
        evidence=list((self.root/'feedback').rglob('evidence.json'))
        self.assertEqual(len(evidence),1)

    def test_plan_confirmation_and_replay(self):
        plan=operations.plan(self.root,'cover-template',{'title':'Demo'})
        with self.assertRaises(ValueError):operations.run(self.root,plan['id'],plan['plan_digest'],False)
        with self.assertRaises(ValueError):operations.run(self.root,plan['id'],plan['plan_digest'],'false')
        with self.assertRaises(ValueError):operations.run(self.root,plan['id'],'wrong',True)
        self.assertEqual(operations.run(self.root,plan['id'],plan['plan_digest'],True)['returncode'],0)
        with self.assertRaises(ValueError):operations.run(self.root,plan['id'],plan['plan_digest'],True)

    def test_changed_content_invalidates_plan_and_review(self):
        s=projects.status(self.root)
        projects.review(self.root,'brief','核对虚构材料',['inputs/article.md'],s['content_digest'])
        plan=operations.plan(self.root,'cover-template',{'title':'Demo'})
        (self.root/'inputs/article.md').write_text('new version')
        status=projects.status(self.root)
        self.assertEqual(status['stages'][0]['status'],'stale')
        with self.assertRaises(ValueError):operations.run(self.root,plan['id'],plan['plan_digest'],True)
        with self.assertRaises(ValueError):projects.review(self.root,'brief','x',['inputs/article.md'],s['content_digest'])

    def test_sync_is_attestation_not_api_success(self):
        s=projects.status(self.root)
        with self.assertRaises(ValueError):projects.review(self.root,'sync','已核对',['inputs/article.md'],s['content_digest'],'https://mp.weixin.qq.com/?token=secret')
        record=projects.review(self.root,'sync','人工在后台检查',['inputs/article.md'],s['content_digest'],'https://mp.weixin.qq.com/')
        self.assertFalse(record['platform_verified_by_tool'])
        self.assertEqual(record['kind'],'human_attestation')

    def test_changed_review_evidence_in_run_log_is_stale(self):
        evidence=self.root/'runs/checked.txt'; evidence.write_text('checked version')
        s=projects.status(self.root)
        projects.review(self.root,'delivery','核对交付证据',['runs/checked.txt'],s['content_digest'])
        self.assertEqual(projects.status(self.root)['stages'][-1]['status'],'recorded')
        evidence.write_text('changed after review')
        self.assertEqual(projects.status(self.root)['stages'][-1]['status'],'stale')

    def test_unknown_operation_or_fields_rejected(self):
        with self.assertRaises(ValueError):operations.plan(self.root,'shell',{'command':'arbitrary'})
        with self.assertRaises(ValueError):operations.plan(self.root,'cover-template',{'title':'x','command':'extra'})

    def test_mcp_initialized_and_tools_not_shell(self):
        initialized=response(self.root,{'id':1,'method':'initialize'})
        from media_workbench import __version__
        self.assertEqual(initialized['result']['serverInfo']['version'],__version__)
        listing=response(self.root,{'id':2,'method':'tools/list'})
        names=[t['name'] for t in listing['result']['tools']]
        self.assertNotIn('shell',names)
        status=response(self.root,{'id':3,'method':'tools/call','params':{'name':'project_status','arguments':{}}})
        self.assertIn('虚构公众号制作',status['result']['content'][0]['text'])


if __name__=='__main__':unittest.main()
