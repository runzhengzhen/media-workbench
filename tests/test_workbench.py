import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from examples.make_demo import create
from media_workbench.cli import main
from media_workbench.documents import audit_document, compare_packages, extract_entries, inspect_document, normalize_fonts
from media_workbench.pages import collect_pages, extract_page, parse_page


class WorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.doc = create(self.root / 'demo')
        self.rules = json.loads(Path('examples/audit-rules.json').read_text())

    def tearDown(self):
        self.temp.cleanup()

    def mutate(self, source, destination, transform):
        with ZipFile(source) as old, ZipFile(destination, 'w') as new:
            for item in old.infolist():
                data = old.read(item.filename)
                new.writestr(item, transform(item.filename, data))
        return destination

    def change_xml(self, before, after):
        return self.mutate(self.doc, self.root / 'changed.docx',
                           lambda n, b: b.replace(before.encode(), after.encode()) if n == 'word/document.xml' else b)

    def test_valid_demo_and_structure(self):
        report = audit_document(self.doc, self.rules)
        self.assertTrue(report['pass'], report)
        self.assertEqual(report['images'][0]['pixels'], [120, 80])

    def test_placeholder_fails(self):
        path = self.change_xml('这是一段虚构报道。', '待核 TODO')
        self.assertFalse(audit_document(path)['pass'])

    def test_broken_relationship_fails(self):
        path = self.change_xml('r:id="source"', 'r:id="missing"')
        self.assertIn('unresolved_hyperlinks', [i['check'] for i in audit_document(path)['issues']])

    def test_stretched_image_fails(self):
        path = self.change_xml('cx="1200000" cy="800000"', 'cx="900000" cy="800000"')
        report = audit_document(path, self.rules)
        self.assertIn('image_ratio', [i['check'] for i in report['issues']])

    def test_empty_alt_and_missing_language_fail(self):
        path = self.change_xml('descr="虚构示例图片"', 'descr=""')
        self.assertFalse(audit_document(path, self.rules)['pass'])
        path2 = self.mutate(self.doc, self.root / 'language.docx', lambda n, b:
                            b.replace(b'EnglishBody', b'Unexpected') if n == 'word/document.xml' else b)
        self.assertFalse(audit_document(path2, self.rules)['pass'])

    def test_rule_typos_are_errors(self):
        with self.assertRaises(ValueError):
            audit_document(self.doc, {'require_alternative': True})
        with self.assertRaises(ValueError):
            audit_document(self.doc, {'counts': {'pictures': 1}})

    def test_page_and_explicit_style_rules(self):
        self.assertTrue(audit_document(self.doc, {'page': {'w': '11906'},
                         'styles': {'ChineseBody': {'size_pt': 14.0}}})['pass'])
        self.assertFalse(audit_document(self.doc, {'page': {'w': '12240'}})['pass'])

    def test_source_url_and_domain_rules(self):
        self.assertFalse(audit_document(self.doc, {'required_urls': ['https://example.org/missing']})['pass'])
        self.assertFalse(audit_document(self.doc, {'forbidden_domains': ['example.org']})['pass'])
        self.assertTrue(audit_document(self.doc, {'forbidden_domains': ['ample.org']})['pass'])

    def test_inspect_keeps_tracked_changes_distinct(self):
        path = self.change_xml('<w:t>虚构示例</w:t>', '<w:t>虚构示例</w:t></w:r><w:ins><w:r><w:t>新增</w:t></w:r></w:ins><w:del><w:r><w:delText>删除</w:delText></w:r></w:del><w:r>')
        paragraph = inspect_document(path)['blocks'][0]
        self.assertEqual(paragraph['inserted'], ['新增'])
        self.assertEqual(paragraph['deleted'], ['删除'])
        self.assertNotIn('删除', paragraph['text'])

    def entries_doc(self, extra=''):
        paragraphs = ['heading', 'intro', '01 2026-01-01', 'Example', '虚构标题', '虚构摘要', 'https://example.org/']
        if extra:
            paragraphs.append(extra)
        body = ''.join('<w:p><w:r><w:t>' + p + '</w:t></w:r></w:p>' for p in paragraphs)
        xml = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + body + '</w:body></w:document>'
        return self.mutate(self.doc, self.root / ('entries' + ('-extra' if extra else '') + '.docx'),
                           lambda n, b: xml.encode() if n == 'word/document.xml' else b)

    def test_source_entries(self):
        rows = extract_entries(self.entries_doc(), expected=1)
        self.assertEqual(rows[0]['number'], 1)
        self.assertEqual(rows[0]['date'], '2026-01-01')
        self.assertEqual(rows[0]['url'], 'https://example.org/')

    def test_incomplete_source_entries_fail(self):
        with self.assertRaises(ValueError):
            extract_entries(self.entries_doc('truncated'))
        with self.assertRaises(ValueError):
            extract_entries(self.entries_doc(), expected=2)

    def test_font_copy_preserves_original_and_other_parts(self):
        before = self.doc.read_bytes()
        output = self.root / 'font.docx'
        normalize_fonts(self.doc, output, 'Test Font')
        self.assertEqual(self.doc.read_bytes(), before)
        report = compare_packages(self.doc, output, ['word/document.xml', 'word/styles.xml'])
        self.assertTrue(report['pass'], report)
        with ZipFile(output) as package:
            self.assertIn(b'Test Font', package.read('word/styles.xml'))

    def test_font_rejects_original_existing_target_and_empty_font(self):
        with self.assertRaises(ValueError):
            normalize_fonts(self.doc, self.doc, 'Test')
        existing = self.root / 'exists.docx'
        existing.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):
            normalize_fonts(self.doc, existing, 'Test')
        self.assertEqual(existing.read_bytes(), b'keep')
        with self.assertRaises(ValueError):
            normalize_fonts(self.doc, self.root / 'x.docx', '')

    def test_font_preserves_namespace_and_removes_theme(self):
        old = self.root / 'namespaced.docx'
        self.mutate(self.doc, old, lambda n, b: b.replace(b'<w:styles ', b'<w:styles xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" ').replace(b'w:ascii="Example Font"', b'w:ascii="Example Font" w:asciiTheme="minorHAnsi" w14:example="value"') if n == 'word/styles.xml' else b)
        target = self.root / 'namespace-copy.docx'
        normalize_fonts(old, target, 'Replacement')
        with ZipFile(target) as package:
            xml = package.read('word/styles.xml')
            self.assertIn(b'xmlns:w14=', xml)
            self.assertIn(b'w14:example="value"', xml)
            self.assertNotIn(b'asciiTheme', xml)

    def test_comparison_rejects_unapproved_and_added_members(self):
        changed = self.change_xml('虚构示例', '另一虚构示例')
        self.assertFalse(compare_packages(self.doc, changed, [])['pass'])
        self.assertTrue(compare_packages(self.doc, changed, ['word/document.xml'])['pass'])
        with ZipFile(changed, 'a') as package:
            package.writestr('extra.txt', 'new')
        self.assertFalse(compare_packages(self.doc, changed, ['word/document.xml', 'extra.txt'])['pass'])

    def test_html_metadata_lazy_images_and_article(self):
        html = b'<title>Demo</title><meta property="og:title" content="A &amp; B"><link rel="canonical" href="/canonical"><script>SECRET</script><article>Body<img data-src="/image.png" alt="image"></article>'
        report = parse_page(html, 'https://example.org/report')
        self.assertEqual(report['canonical'], 'https://example.org/canonical')
        self.assertEqual(report['meta']['og:title'], 'A & B')
        self.assertEqual(report['images'][0]['src'], 'https://example.org/image.png')
        self.assertNotIn('SECRET', report['text'])
        self.assertTrue(report['article_container_found'])
        self.assertEqual(report['sha256'], hashlib.sha256(html).hexdigest())

    def test_no_article_container_is_explicit(self):
        report = parse_page(b'<p>Navigation and text</p>')
        self.assertFalse(report['article_container_found'])
        self.assertIn('Navigation', report['text'])

    def response(self, body):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def geturl(self): return 'https://example.org/final'
            def read(self, size): return body
            class headers:
                @staticmethod
                def get_content_type(): return 'text/html'
                @staticmethod
                def get_content_charset(): return 'utf-8'
        return Response()

    def test_snapshot_bytes_hash_and_failure_record(self):
        target = self.root / 'snapshots'
        raw = b'<article>Fictional source</article>'
        with patch('media_workbench.pages.urlopen', side_effect=[self.response(raw), OSError('unavailable')]):
            rows = collect_pages(['https://example.org/one', 'https://example.org/two'], target, workers=1)
        self.assertEqual(rows[0]['status'], 'saved')
        self.assertEqual((target / rows[0]['file']).read_bytes(), raw)
        self.assertEqual(rows[0]['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(rows[1]['status'], 'error')
        self.assertEqual(len(json.loads((target / 'manifest.json').read_text())), 2)
        with self.assertRaises(FileExistsError):
            collect_pages([], target)

    def test_snapshot_rejects_unsupported_input_before_writing(self):
        target = self.root / 'invalid'
        with self.assertRaises(ValueError):
            collect_pages(['file:///etc/hosts'], target)
        with self.assertRaises(ValueError):
            collect_pages(['https://user:password@example.org/'], target)
        self.assertFalse(target.exists())

    def test_cli_return_codes(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(['audit-docx', str(self.doc), '--rules', 'examples/audit-rules.json']), 0)
            bad = self.change_xml('虚构示例', '待核')
            self.assertEqual(main(['audit-docx', str(bad)]), 1)
            self.assertEqual(main(['audit-docx', str(self.root / 'missing.docx')]), 2)
            self.assertEqual(main(['extract-page', 'examples/source.html']), 0)


if __name__ == '__main__':
    unittest.main()
