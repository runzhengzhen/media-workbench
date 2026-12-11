import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from PIL import Image
from media_workbench import operations, projects, registry
from media_workbench.mcp_server import call


class ExtensionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / 'article'
        projects.initialize(self.root, '虚构研究推文')

    def tearDown(self):
        self.temp.cleanup()

    def execute(self, operation, fields, expected=0):
        plan = operations.plan(self.root, operation, fields)
        result = operations.run(self.root, plan['id'], plan['plan_digest'], True)
        error = (self.root / result['stderr']).read_text()
        self.assertEqual(result['returncode'], expected, error)
        return plan

    def test_ingest_and_source_change_detection(self):
        source = self.root / 'inputs/research.txt'
        source.write_text('虚构研究资料。核对原文再引用。', encoding='utf-8')
        self.execute('research-ingest', {'source':'inputs/research.txt'})
        data = list((self.root/'research').glob('*.json'))[0].read_text()
        self.assertIn('核对原文', data)
        config = {'sources':[{'id':'demo','path':'inputs/research.txt','title':'虚构来源','kind':'text','date':'2026-01-01'}]}
        (self.root/'inputs/sources.json').write_text(json.dumps(config))
        plan = self.execute('source-snapshot', {'registry':'inputs/sources.json'})
        manifest = 'research/'+plan['id']+'.json'
        self.execute('source-verify', {'manifest':manifest})
        source.write_text('虚构资料已变化', encoding='utf-8')
        self.execute('source-verify', {'manifest':manifest}, expected=1)

    def test_native_footnotes_preserve_input(self):
        source = self.root/'inputs/draft.docx'
        w = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
        rel = 'http://schemas.openxmlformats.org/package/2006/relationships'
        office = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        with zipfile.ZipFile(source,'w') as z:
            z.writestr('[Content_Types].xml','<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
            z.writestr('_rels/.rels',f'<Relationships xmlns="{rel}"><Relationship Id="rId1" Type="{office}/officeDocument" Target="word/document.xml"/></Relationships>')
            z.writestr('word/document.xml',f'<w:document xmlns:w="{w}"><w:body><w:p><w:r><w:t>虚构引文[[cite:a]]</w:t></w:r></w:p></w:body></w:document>')
        before = source.read_bytes()
        (self.root/'inputs/notes.json').write_text(json.dumps({'notes':[{'id':'a','text':'Synthetic source, p. 2.'}]}))
        plan = self.execute('word-footnotes',{'source':'inputs/draft.docx','notes':'inputs/notes.json'})
        with zipfile.ZipFile(self.root/'manuscript'/(plan['id']+'.docx')) as z:
            self.assertIn(b'Synthetic source',z.read('word/footnotes.xml'))
        self.assertEqual(source.read_bytes(),before)

    def test_policy_build_query_and_vector_figures(self):
        (self.root/'inputs/policy.jsonl').write_text(json.dumps({'id':'demo','title':'虚构政策','date':'2026-01-01','text':'教育部门支持学校建设数字教材平台。学校应当开展教师培训。'},ensure_ascii=False)+'\n')
        plan=self.execute('policy-build',{'source':'inputs/policy.jsonl'})
        graph='research/'+plan['id']+'/graph.json'
        query=self.execute('policy-query',{'graph':graph,'question':'数字教材'})
        self.assertIn('数字教材',(self.root/'research'/(query['id']+'.json')).read_text())
        charts=self.execute('policy-figures',{'graph':graph})
        self.assertTrue(list((self.root/'charts'/charts['id']).glob('*.svg')))

    def test_photo_and_selected_asset_copies(self):
        for i in (1,2):
            Image.new('RGB',(120,160),(60*i,80,100)).save(self.root/f'inputs/photo{i}.png')
        plan=self.execute('photo-scrapbook',{'images':'inputs/photo1.png,inputs/photo2.png'})
        self.assertTrue((self.root/'covers'/plan['id']/'panel.png').is_file())
        originals=Path(self.temp.name)/'originals';originals.mkdir()
        original=originals/'asset.txt';original.write_text('synthetic local asset')
        plan=self.execute('collect-assets',{'inputs':str(original)})
        manifest=json.loads((self.root/'inputs'/plan['id']/'manifest.json').read_text())
        self.assertEqual(manifest['unique_files'],1)
        self.assertEqual(original.read_text(),'synthetic local asset')

    def test_external_input_change_invalidates_plan(self):
        source=Path(self.temp.name)/'asset.txt';source.write_text('one')
        plan=operations.plan(self.root,'collect-assets',{'inputs':str(source)})
        source.write_text('two')
        with self.assertRaisesRegex(ValueError,'外部素材'):
            operations.run(self.root,plan['id'],plan['plan_digest'],True)
        self.assertFalse((self.root/'runs'/plan['id']/'started.json').exists())

    def test_external_entry_hash_and_network_authorization(self):
        checkout=Path(self.temp.name)/'tool';(checkout/'skill').mkdir(parents=True)
        script=checkout/'skill/run.py';script.write_text('pass\n')
        with self.assertRaisesRegex(ValueError,'已审阅版本'):
            registry.external_script('paperbanana-diagram',checkout)
        spec={'repositories':[{'external':{'operation':'paperbanana-diagram','script':'skill/run.py','sha256':hashlib.sha256(script.read_bytes()).hexdigest()}}]}
        with patch.object(registry,'catalog',return_value=spec):
            self.assertEqual(registry.external_script('paperbanana-diagram',checkout),script)
            with self.assertRaisesRegex(ValueError,'授权'):
                operations.plan(self.root,'paperbanana-diagram',{'checkout':str(checkout),'python':__import__('sys').executable,'source':'inputs/none.txt','caption':'demo'})

    def test_registry_references_real_operations_and_mcp(self):
        data=call(self.root,'list_integrations',{})
        for row in data['repositories']:
            self.assertTrue(row['url'].startswith('https://github.com/runzhengzhen/'))
            self.assertTrue(set(row['operations']) <= operations.OPS.keys())
            if row['mode']=='bundled':self.assertTrue((operations.BUNDLED/row['name']).is_dir())

    def test_blender_mcp_config_without_client_mutation(self):
        plan=self.execute('blender-mcp-config',{'client':'codex'})
        output=(self.root/'runs'/plan['id']/'stdout.txt').read_text()
        self.assertIn('blender',output.lower())


if __name__=='__main__':unittest.main()
