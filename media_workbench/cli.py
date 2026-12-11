import argparse
import json
from pathlib import Path
import sys
import zipfile
from xml.etree.ElementTree import ParseError
from .documents import audit_document, compare_packages, extract_entries, inspect_document, normalize_fonts
from .pages import collect_pages, extract_page


def main(argv=None):
    parser = argparse.ArgumentParser(description='Tools from reporting and editing practice; see docs/provenance.md')
    commands = parser.add_subparsers(dest='command', required=True)
    audit = commands.add_parser('audit-docx', help='Audit structure and supplied rules (not factual truth)')
    audit.add_argument('source', type=Path)
    audit.add_argument('--rules', type=Path)
    inspect = commands.add_parser('inspect-docx', help='Read paragraph styles, links and tracked changes')
    inspect.add_argument('source', type=Path)
    entries = commands.add_parser('extract-entries', help='Read five-paragraph source entry blocks')
    entries.add_argument('source', type=Path)
    entries.add_argument('--skip', type=int, default=2)
    entries.add_argument('--expected', type=int)
    font = commands.add_parser('normalize-fonts', help='Write a separate DOCX with explicitly selected font')
    font.add_argument('source', type=Path)
    font.add_argument('output', type=Path)
    font.add_argument('--font', required=True)
    compare = commands.add_parser('compare-docx', help='Detect changes outside editable OOXML members')
    compare.add_argument('source', type=Path)
    compare.add_argument('revised', type=Path)
    compare.add_argument('--allow', action='append', default=[])
    page = commands.add_parser('extract-page', help='Read metadata and candidate images from saved HTML')
    page.add_argument('source', type=Path)
    page.add_argument('--url', default='')
    fetch = commands.add_parser('collect-pages', help='Fetch only a supplied JSON array of URLs to a new directory')
    fetch.add_argument('urls', type=Path)
    fetch.add_argument('output', type=Path)
    fetch.add_argument('--workers', type=int, default=4)
    args = parser.parse_args(argv)
    try:
        if args.command == 'audit-docx':
            rules = json.loads(args.rules.read_text(encoding='utf-8')) if args.rules else None
            result = audit_document(args.source, rules)
        elif args.command == 'inspect-docx':
            result = inspect_document(args.source)
        elif args.command == 'extract-entries':
            result = extract_entries(args.source, args.skip, args.expected)
        elif args.command == 'normalize-fonts':
            normalize_fonts(args.source, args.output, args.font)
            result = {'output': str(args.output), 'font': args.font}
        elif args.command == 'compare-docx':
            result = compare_packages(args.source, args.revised, args.allow)
        elif args.command == 'extract-page':
            result = extract_page(args.source, args.url)
        else:
            urls = json.loads(args.urls.read_text(encoding='utf-8'))
            if not isinstance(urls, list) or not all(isinstance(u, str) for u in urls):
                raise ValueError('URL file must contain a JSON array of strings')
            result = collect_pages(urls, args.output, args.workers)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and result.get('pass') is False:
            return 1
        if args.command == 'collect-pages' and any(r['status'] == 'error' for r in result):
            return 1
        return 0
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, ParseError) as exc:
        print(f'{type(exc).__name__}: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
