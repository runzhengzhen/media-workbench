"""HTML extraction from E07; explicit URL snapshots from E09."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta, self.images, self.links = {}, [], []
        self.title = []
        self._title = False

    def handle_starttag(self, tag, attrs):
        values = {key.lower(): value or '' for key, value in attrs}
        if tag == 'meta':
            key = values.get('property') or values.get('name')
            if key and values.get('content'):
                self.meta[key.lower()] = values['content']
        elif tag == 'img':
            src = next((values[k] for k in ('src', 'data-src', 'data-lazy-src', 'data-original') if values.get(k)), '')
            if src:
                self.images.append({'src': src, 'alt': values.get('alt', ''), 'class': values.get('class', '')})
        elif tag == 'link':
            self.links.append(values)
        elif tag == 'title':
            self._title = True

    def handle_endtag(self, tag):
        if tag == 'title':
            self._title = False

    def handle_data(self, data):
        if self._title:
            self.title.append(data)


def parse_page(raw, url='', charset='utf-8'):
    parser = PageParser()
    decoded = raw.decode(charset, errors='replace')
    parser.feed(decoded)
    from lxml import html
    tree = html.fromstring(decoded or '<html></html>')
    for element in tree.xpath('//script|//style'):
        element.drop_tree()
    nodes = tree.xpath('//div[contains(@class,"article-content")]|//div[contains(@class,"entry-content")]|//div[contains(@class,"ArticleBody")]|//div[contains(@class,"article-body")]')
    if not nodes:
        nodes = tree.xpath('//article')
    content = '\n'.join(n.text_content().strip() for n in nodes)
    images = [{**row, 'src': urljoin(url, row['src'])} for row in parser.images]
    canonical = next((x.get('href', '') for x in parser.links if 'canonical' in x.get('rel', '').lower().split()), '')
    return {'url': url, 'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw),
            'title': ''.join(parser.title).strip(), 'meta': parser.meta,
            'canonical': urljoin(url, canonical) if canonical else '', 'images': images,
            'text': content or tree.text_content().strip(), 'article_container_found': bool(nodes),
            'scope': 'Page image candidates; human verification of article membership and rights is required'}


def extract_page(path, url=''):
    return parse_page(Path(path).read_bytes(), url)


def collect_pages(urls, output, workers=4):
    """Only fetch supplied HTTP(S) URLs; no discovery, credentials or browser automation."""
    if not 1 <= workers <= 16:
        raise ValueError('workers must be between 1 and 16')
    for url in urls:
        parsed = urlparse(url)
        if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Expected credential-free HTTP(S) URL')
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)

    def fetch(pair):
        index, url = pair
        row = {'id': index, 'url': url, 'retrieved_at': datetime.now(timezone.utc).isoformat()}
        try:
            request = Request(url, headers={'User-Agent': 'media-workbench/0.1 (+explicit-source-snapshot)'})
            with urlopen(request, timeout=45) as response:
                final_url = response.geturl()
                if urlparse(final_url).scheme not in ('http', 'https'):
                    raise ValueError('Unsupported redirect scheme')
                raw = response.read(20 * 1024 * 1024 + 1)
                if len(raw) > 20 * 1024 * 1024:
                    raise ValueError('Response exceeds 20 MiB')
                content_type = response.headers.get_content_type()
                charset = response.headers.get_content_charset() or 'utf-8'
            suffix = '.html' if content_type in ('text/html', 'application/xhtml+xml') else '.bin'
            target = output / f'{index:04d}{suffix}'
            target.write_bytes(raw)
            row.update({'status': 'saved', 'final_url': final_url, 'file': target.name,
                        'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(), 'content_type': content_type})
            if suffix == '.html':
                row.update(parse_page(raw, final_url, charset))
                row['url'] = url
        except Exception as exc:
            row.update({'status': 'error', 'error': type(exc).__name__, 'detail': str(exc)})
        (output / f'{index:04d}.json').write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding='utf-8')
        return row

    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(fetch, enumerate(urls, 1)))
    (output / 'manifest.json').write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
    return rows
