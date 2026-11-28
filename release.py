"""Unified release command. Importing this module performs no operations."""
from pathlib import Path
import argparse
import json
from release_manifest import compare_native_inputs, verify_release, read_json, write_json
from release_install import make_plan, install


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('verify')
    compare = sub.add_parser('compare-native', help='Compare native inputs recorded by two builds')
    compare.add_argument('before', type=Path)
    compare.add_argument('after', type=Path)
    plan = sub.add_parser('plan')
    plan.add_argument('--installed', type=Path, required=True)
    plan.add_argument('--launcher', type=Path, required=True)
    plan.add_argument('--project-target', type=Path)
    plan.add_argument('--archive-legacy', action='store_true')
    plan.add_argument('--output', type=Path, required=True)
    apply = sub.add_parser('install')
    apply.add_argument('--plan', type=Path, required=True)
    apply.add_argument('--backups', type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == 'verify':
        manifest = verify_release(args.root)
        print(f"Verified {manifest['metadata']['version']}: {len(manifest['runtime'])} runtime files")
    elif args.command == 'compare-native':
        try:
            result = compare_native_inputs(read_json(args.before), read_json(args.after))
        except (ValueError, OSError) as error:
            parser.error(str(error))
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif args.command == 'plan':
        result = make_plan(args.root, args.installed, args.launcher, args.project_target, args.archive_legacy)
        write_json(args.output, result)
        print(f"Plan: {len(result['operations'])} operations; {len(result['preserved_unmanaged'])} unmanaged files preserved")
    else:
        print('Installed; backup:', install(read_json(args.plan), args.backups))


if __name__ == '__main__':
    main()
