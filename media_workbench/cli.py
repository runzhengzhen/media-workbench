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
    new = commands.add_parser('new', help='创建仓库外的公众号项目')
    new.add_argument('directory', type=Path)
    new.add_argument('--title', required=True)
    status = commands.add_parser('status', help='项目和复核状态')
    status.add_argument('directory', type=Path)
    commands.add_parser('doctor', help='固定组件完整性检查')
    commands.add_parser('operations', help='所有集成操作与字段')
    commands.add_parser('integrations', help='公开项目目录、集成方式和来源版本')
    commands.add_parser('paths',help='组件、手册和统一 Skill 的安装路径')
    install=commands.add_parser('install-skill',help='安装统一公众号 Skill，不覆盖旧文件')
    install.add_argument('--directory',required=True,type=Path,help='目标 Skills 父目录')
    for name in ('serve','mcp'):
        p=commands.add_parser(name, help='启动本地工作台' if name=='serve' else '启动项目 stdio MCP')
        p.add_argument('directory',type=Path)
        if name=='serve':p.add_argument('--port',type=int,default=8766)
    p=commands.add_parser('plan',help='为集成操作生成可核对计划')
    p.add_argument('directory',type=Path);p.add_argument('operation')
    p.add_argument('--fields',required=True,type=Path,help='JSON 字段文件')
    p=commands.add_parser('run',help='执行已核对计划')
    p.add_argument('directory',type=Path);p.add_argument('id');p.add_argument('--digest',required=True)
    p.add_argument('--confirm',action='store_true')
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
        from . import projects, operations
        if args.command == 'new':result=projects.initialize(args.directory,args.title)
        elif args.command == 'status':result=projects.status(args.directory)
        elif args.command == 'doctor':result=operations.doctor()
        elif args.command == 'operations':result=operations.catalog()
        elif args.command == 'integrations':
            from .registry import catalog
            result=catalog()
        elif args.command == 'paths':
            result={'components':str(operations.BUNDLED),'skill':str(projects.PACKAGE/'skill'),
                    'nuclear_record':str(operations.BUNDLED/'nuclear-record'),
                    'xiumi_typesetter':str(operations.BUNDLED/'xiumi-typesetter'),
                    'wechat_toolbox':str(operations.BUNDLED/'wechat-toolbox'),
                    'social_science_autoresearch':str(operations.BUNDLED/'social-science-autoresearch'),
                    'policy_graphrag':str(operations.BUNDLED/'PolicyGraphRAG'),
                    'blender_agent_workshop':str(operations.BUNDLED/'blender-agent-workshop')}
        elif args.command == 'install-skill':
            import shutil
            target=args.directory.expanduser()/'public-account-workbench'
            if target.exists():raise ValueError('已有同名 Skill，先保留旧版并选择新的目标目录')
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copytree(projects.PACKAGE/'skill',target)
            result={'installed':str(target)}
        elif args.command == 'plan':result=operations.plan(args.directory,args.operation,json.loads(args.fields.read_text(encoding='utf-8')))
        elif args.command == 'run':result=operations.run(args.directory,args.id,args.digest,args.confirm)
        elif args.command == 'serve':
            from .server import serve
            serve(args.directory,args.port);return 0
        elif args.command == 'mcp':
            from .mcp_server import serve
            serve(args.directory);return 0
        elif args.command == 'audit-docx':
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
