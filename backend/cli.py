import argparse,json
from forgeai.pipeline import build
p=argparse.ArgumentParser(); s=p.add_subparsers(dest='cmd'); b=s.add_parser('build'); b.add_argument('--brief',required=True); b.add_argument('--docs',required=True); b.add_argument('--auto-approve',action='store_true'); a=p.parse_args()
if a.cmd=='build': print(json.dumps(build(a.brief,a.docs,a.auto_approve),indent=2))
