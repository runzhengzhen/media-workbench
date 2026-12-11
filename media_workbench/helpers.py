"""Small composition helpers; underlying creative work stays in its project."""
import argparse
import importlib.util
from pathlib import Path
import shutil


def blender(operation, workspace, application, source=None, resolution=512):
    from .operations import BUNDLED
    spec=importlib.util.spec_from_file_location('workbench_blender',BUNDLED/'blender-agent-workshop/workshop.py')
    workshop=importlib.util.module_from_spec(spec);spec.loader.exec_module(workshop)
    workspace=Path(workspace)
    if workspace.exists():raise ValueError('Blender 输出工作区必须是新目录')
    workshop.initialize(workspace)
    args=['run','demo/lathe' if operation=='blender-render' else 'demo/inspect','--workspace',str(workspace),'--blender',application]
    if source:
        copied=workspace/'inputs/models/source.blend';shutil.copyfile(source,copied)
        args+=['--input',str(copied)]
    if operation=='blender-render':args+=['--','--resolution',str(resolution),'--samples','16']
    return workshop.main(args)


def main():
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['blender-render','blender-inspect'])
    p.add_argument('--workspace',required=True);p.add_argument('--blender',required=True)
    p.add_argument('--source');p.add_argument('--resolution',type=int,default=512)
    a=p.parse_args();return blender(a.operation,a.workspace,a.blender,a.source,a.resolution)


if __name__=='__main__':raise SystemExit(main())
