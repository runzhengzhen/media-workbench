"""OOXML inspection, auditing and narrow edits. Origins: E01–E06, E08."""
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import posixpath
import re
import zipfile
from xml.etree import ElementTree as ET

NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'pr': 'http://schemas.openxmlformats.org/package/2006/relationships',
    'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
}


def q(name):
    prefix, local = name.split(':')
    return '{' + NS[prefix] + '}' + local


def text(node, tag='w:t'):
    return ''.join(n.text or '' for n in node.findall('.//' + tag, NS))


def load_document(path):
    with zipfile.ZipFile(path) as package:
        doc = ET.fromstring(package.read('word/document.xml'))
        rel_name = 'word/_rels/document.xml.rels'
        rels = ET.fromstring(package.read(rel_name)) if rel_name in package.namelist() else ET.Element('Relationships')
        return doc, {r.get('Id'): dict(r.attrib) for r in rels}


def inspect_document(path):
    doc, rels = load_document(path)
    body = doc.find('w:body', NS)
    if body is None:
        raise ValueError('DOCX has no document body')
    blocks = []
    for child in body:
        if child.tag == q('w:p'):
            style = child.find('w:pPr/w:pStyle', NS)
            links = []
            for node in child.findall('.//w:hyperlink', NS):
                rid = node.get(q('r:id'))
                links.append({'id': rid, 'target': rels.get(rid, {}).get('Target'),
                              'anchor': node.get(q('w:anchor'))})
            blocks.append({'type': 'paragraph', 'text': text(child),
                           'style': style.get(q('w:val')) if style is not None else 'Normal',
                           'links': links, 'fields': [n.text or '' for n in child.findall('.//w:instrText', NS)],
                           'inserted': [text(n) for n in child.findall('.//w:ins', NS)],
                           'deleted': [text(n, 'w:delText') for n in child.findall('.//w:del', NS)]})
        elif child.tag == q('w:tbl'):
            blocks.append({'type': 'table', 'rows': [
                [text(c) for c in row.findall('w:tc', NS)] for row in child.findall('w:tr', NS)]})
    return {'blocks': blocks, 'relationships': rels}


def audit_document(path, rules=None):
    """Inspect package structure; never infer factual accuracy from a passing result."""
    rules = rules or {}
    allowed = {'counts', 'required_text', 'forbidden_text', 'required_urls', 'forbidden_domains',
               'require_alt_text', 'require_fixed_table_widths', 'placeholder_pattern',
               'page', 'styles', 'style_counts', 'equal_style_counts', 'max_image_ratio_error'}
    unknown = set(rules) - allowed
    if unknown:
        raise ValueError('Unknown audit rules: ' + ', '.join(sorted(unknown)))
    doc, rels = load_document(path)
    paragraphs = doc.findall('.//w:p', NS)
    full_text = '\n'.join(text(p) for p in paragraphs)
    hyperlinks = doc.findall('.//w:hyperlink', NS)
    external = [n for n in hyperlinks if rels.get(n.get(q('r:id')), {}).get('TargetMode') == 'External']
    unresolved = [n.get(q('r:id')) for n in hyperlinks if n.get(q('r:id')) and n.get(q('r:id')) not in rels]
    drawings = doc.findall('.//w:drawing', NS)
    properties = doc.findall('.//wp:docPr', NS)
    alts = [n.get('descr', '').strip() for n in properties]
    style_counts = Counter()
    for p in paragraphs:
        st = p.find('w:pPr/w:pStyle', NS)
        if text(p).strip():
            style_counts[st.get(q('w:val')) if st is not None else 'Normal'] += 1
    bad_tables = []
    tables = doc.findall('.//w:tbl', NS)
    for i, table in enumerate(tables):
        width = table.find('w:tblPr/w:tblW', NS)
        cells = table.findall('.//w:tc', NS)
        if (width is None or width.get(q('w:type')) != 'dxa'
                or not table.findall('w:tblGrid/w:gridCol', NS)
                or any(c.find('w:tcPr/w:tcW', NS) is None or
                       c.find('w:tcPr/w:tcW', NS).get(q('w:type')) != 'dxa' for c in cells)):
            bad_tables.append(i)
    pattern = rules.get('placeholder_pattern', r'\{\{[^}]+\}\}|\[CITATION[^\]]*\]|\b(?:TODO|TBD|PLACEHOLDER)\b|待补|待核')
    placeholders = sorted({m.group(0) for m in re.finditer(pattern, full_text, re.I)}) if pattern else []
    pages = []
    for sect in doc.findall('.//w:sectPr', NS):
        values = {}
        for tag in ('pgSz', 'pgMar'):
            node = sect.find('w:' + tag, NS)
            if node is not None:
                values.update({k.split('}')[-1]: v for k, v in node.attrib.items()})
        pages.append(values)
    style_info, images = {}, []
    with zipfile.ZipFile(path) as package:
        if 'word/styles.xml' in package.namelist():
            for st in ET.fromstring(package.read('word/styles.xml')).findall('w:style', NS):
                values = {}
                for name, query, attr in [('size_pt', 'w:rPr/w:sz', 'val'), ('color', 'w:rPr/w:color', 'val'),
                                          ('line', 'w:pPr/w:spacing', 'line'), ('line_rule', 'w:pPr/w:spacing', 'lineRule')]:
                    n = st.find(query, NS)
                    raw = n.get(q('w:' + attr)) if n is not None else None
                    values[name] = float(raw) / 2 if raw is not None and name == 'size_pt' else raw
                style_info[st.get(q('w:styleId'))] = values
        from PIL import Image
        for i, drawing in enumerate(drawings):
            extent = drawing.find('.//wp:extent', NS)
            blip = drawing.find('.//a:blip', NS)
            row = {'index': i, 'ratio_error': None}
            if extent is not None and blip is not None:
                rel = rels.get(blip.get(q('r:embed')), {})
                target = rel.get('Target', '')
                member = posixpath.normpath('word/' + target) if not target.startswith('/') else target.lstrip('/')
                try:
                    if rel.get('TargetMode') == 'External':
                        raise ValueError('External image is not read')
                    with Image.open(io.BytesIO(package.read(member))) as image:
                        w, h = image.size
                    cx, cy = int(extent.get('cx')), int(extent.get('cy'))
                    row.update({'member': member, 'pixels': [w, h],
                                'ratio_error': abs(cx / cy - w / h)})
                except (KeyError, ValueError, OSError, ZeroDivisionError, TypeError) as e:
                    row['error'] = type(e).__name__
            images.append(row)
    counts = {'paragraphs': len(paragraphs), 'hyperlinks': len(hyperlinks),
              'external_hyperlinks': len(external), 'drawings': len(drawings),
              'alt_texts': sum(bool(a) for a in alts), 'tables': len(tables),
              'floating_images': len(doc.findall('.//wp:anchor', NS))}
    issues = []
    def fail(check, detail):
        issues.append({'check': check, 'detail': detail})
    if unresolved:
        fail('unresolved_hyperlinks', unresolved)
    if placeholders:
        fail('placeholders', placeholders)
    for key, expected in rules.get('counts', {}).items():
        if key not in counts:
            raise ValueError('Unknown count: ' + key)
        if counts[key] != expected:
            fail('count:' + key, {'expected': expected, 'actual': counts[key]})
    for token in rules.get('required_text', []):
        if token not in full_text:
            fail('missing_text', token)
    for token in rules.get('forbidden_text', []):
        if token in full_text:
            fail('forbidden_text', token)
    targets = {rel.get('Target') for rel in rels.values() if rel.get('TargetMode') == 'External'}
    from urllib.parse import urlparse
    for url in rules.get('required_urls', []):
        if url not in targets:
            fail('missing_url', url)
    for target in targets:
        domain = (urlparse(target).hostname or '').lower()
        if any(domain == d.lower() or domain.endswith('.' + d.lower()) for d in rules.get('forbidden_domains', [])):
            fail('forbidden_domain', domain)
    if rules.get('require_alt_text') and (len(properties) != len(drawings) or not all(alts)):
        fail('alt_text', {'drawings': len(drawings), 'properties': len(properties), 'nonempty': sum(bool(a) for a in alts)})
    if rules.get('require_fixed_table_widths') and bad_tables:
        fail('table_widths', bad_tables)
    for key, expected in rules.get('page', {}).items():
        if not pages or any(p.get(key) != str(expected) for p in pages):
            fail('page:' + key, pages)
    for key, expected in rules.get('style_counts', {}).items():
        if style_counts[key] != expected:
            fail('style_count:' + key, {'expected': expected, 'actual': style_counts[key]})
    for group in rules.get('equal_style_counts', []):
        values = {s: style_counts[s] for s in group}
        if not group or 0 in values.values() or len(set(values.values())) != 1:
            fail('bilingual_style_counts', values)
    for sid, expected in rules.get('styles', {}).items():
        actual = style_info.get(sid, {})
        for key, value in expected.items():
            if key not in {'size_pt', 'color', 'line', 'line_rule'}:
                raise ValueError('Unknown style property: ' + key)
            if actual.get(key) != value:
                fail('style:' + sid + ':' + key, {'expected': value, 'actual': actual.get(key)})
    if 'max_image_ratio_error' in rules:
        for row in images:
            if row['ratio_error'] is None or row['ratio_error'] > rules['max_image_ratio_error']:
                fail('image_ratio', row)
    return {'pass': not issues, 'scope': 'OOXML structure and supplied rules; factual and visual review remain manual',
            'counts': counts, 'style_counts': dict(style_counts), 'pages': pages, 'styles': style_info,
            'images': images, 'issues': issues}


def extract_entries(path, skip=2, expected=None):
    if skip < 0 or (expected is not None and expected < 0):
        raise ValueError('skip and expected must be nonnegative')
    doc, _ = load_document(path)
    body = doc.find('w:body', NS)
    texts = [text(p).strip() for p in body.findall('w:p', NS)]
    remaining = texts[skip:]
    if len(remaining) % 5:
        raise ValueError('Incomplete five-paragraph entry block')
    rows = []
    for offset in range(0, len(remaining), 5):
        marker, english, title, summary, url = remaining[offset:offset + 5]
        match = re.match(r'^(\d+)\s+(.*)$', marker)
        if not match:
            raise ValueError('Invalid entry marker at paragraph ' + str(skip + offset))
        rows.append({'number': int(match.group(1)), 'date': match.group(2).strip(),
                     'english': english, 'title': title, 'summary': summary, 'url': url})
    if expected is not None and len(rows) != expected:
        raise ValueError(f'Expected {expected} entries, got {len(rows)}')
    return rows


def normalize_fonts(source, output, font):
    """Adapt E04's narrow XML font edit; write a new file exclusively."""
    if not font.strip():
        raise ValueError('Font name must not be empty')
    source, output = Path(source), Path(output)
    if source.resolve() == output.resolve():
        raise ValueError('Output must differ from the original')
    # lxml preserves the complete prefix map and unknown OOXML extension attributes.
    from lxml import etree
    with zipfile.ZipFile(source) as zin:
        parts = [(info, zin.read(info.filename)) for info in zin.infolist()]
    revised = []
    for info, data in parts:
        if info.filename in ('word/document.xml', 'word/styles.xml'):
            root = etree.fromstring(data, parser=etree.XMLParser(resolve_entities=False, no_network=True))
            for rpr in root.findall('.//' + q('w:rPr')):
                fonts = rpr.find(q('w:rFonts'))
                if fonts is None:
                    fonts = etree.SubElement(rpr, q('w:rFonts'))
                for attr in ('ascii', 'hAnsi', 'eastAsia', 'cs'):
                    fonts.set(q('w:' + attr), font)
                    fonts.attrib.pop(q('w:' + ('cstheme' if attr == 'cs' else attr + 'Theme')), None)
            data = etree.tostring(root, xml_declaration=True, encoding='UTF-8', standalone=True)
        revised.append((info, data))
    with output.open('xb') as stream, zipfile.ZipFile(stream, 'w') as zout:
        for info, data in revised:
            zout.writestr(info, data)


def compare_packages(reference, revised, allowed):
    """E08: detect changes outside explicitly editable package members."""
    with zipfile.ZipFile(reference) as old, zipfile.ZipFile(revised) as new:
        old_names, new_names = set(old.namelist()), set(new.namelist())
        changed = sorted(n for n in old_names & new_names
                         if hashlib.sha256(old.read(n)).digest() != hashlib.sha256(new.read(n)).digest())
    unexpected = sorted(set(changed) - set(allowed))
    return {'pass': not unexpected and old_names == new_names,
            'changed': changed, 'unexpected': unexpected,
            'added': sorted(new_names - old_names), 'removed': sorted(old_names - new_names)}
