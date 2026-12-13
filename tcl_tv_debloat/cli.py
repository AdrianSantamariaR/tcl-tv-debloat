"""Terminal operations call exactly the same engine as the browser."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .adb import Adb
from .app import Application
from .discover import discover_adb_hosts
from .inventory import diff_inventories, export_profile_draft, load_catalog, validate_catalog
from .privacy import CONTROLS
from .rea import Rea, check_prerequisites
from .report import audit_permissions, generate_markdown_report
from .store import Store, verified_recovery


def make_app(data_dir=None):
    store = Store(Path(data_dir or '~/.tcl-tv-debloat'))
    return Application(Adb(), store, load_catalog(store.root / 'profiles'), Rea())


def read_json(path):
    value = json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(value, dict):
        raise ValueError('Expected a JSON object.')
    return value


def import_record(app, kind, path):
    r = read_json(path)
    if 'id' not in r:
        raise ValueError('Imported JSON record is missing an "id" field.')
    try:
        existing = app.store.load(kind, r['id'])
    except FileNotFoundError:
        app.store.save(kind, r)
        return r
    if existing != r and existing.get('status') == 'preview':
        raise ValueError('Imported preview differs from the saved record.')
    return existing


def main(argv=None):
    parser = argparse.ArgumentParser(description='Local Google TV package review, preview and exact-state recovery')
    parser.add_argument('--version', action='version', version=__version__)
    parser.add_argument('--data-dir', help='Private local data directory')
    commands = parser.add_subparsers(dest='command')
    commands.add_parser('doctor', help='Check standard and optional deep-analysis dependencies')
    commands.add_parser('devices', help='List connected ADB devices and their authorization state')
    discover = commands.add_parser('discover', help='Scan local private /24 network for ADB-enabled TVs')
    discover.add_argument('--port', type=int, default=5555)
    discover.add_argument('--timeout', type=float, default=0.35)
    commands.add_parser('history', help='List saved previews, apply journals and recovery points')
    commands.add_parser('validate-catalog', help='Validate packaged catalog.json and firmware profiles')
    diff_cmd = commands.add_parser('diff', help='Compare two saved inventories (before/after or OTA drift)')
    diff_cmd.add_argument('--before', required=True)
    diff_cmd.add_argument('--after', required=True)
    diff_cmd.add_argument('--out')
    audit_cmd = commands.add_parser('audit', help='Summarize sensitive permissions held by enabled apps')
    audit_cmd.add_argument('--inventory', required=True)
    audit_cmd.add_argument('--out')
    report_cmd = commands.add_parser('report', help='Generate a sanitized Markdown audit report')
    report_cmd.add_argument('--inventory', required=True)
    report_cmd.add_argument('--before', help='Optional earlier inventory to include a before/after diff')
    report_cmd.add_argument('--include-identifiers', action='store_true')
    report_cmd.add_argument('--out')
    export_profile = commands.add_parser(
        'export-profile', help='Export a sanitized firmware profile draft (without device serials)'
    )
    export_profile.add_argument('--inventory', required=True)
    export_profile.add_argument('--out')
    serve = commands.add_parser('serve', help='Open the local browser wizard')
    serve.add_argument('--no-browser', action='store_true')
    serve.add_argument('--port', type=int, default=0)
    scan = commands.add_parser('scan', help='Read-only package inventory')
    scan.add_argument('--serial', required=True)
    scan.add_argument('--deep', action='store_true')
    scan.add_argument('--out')
    analyze = commands.add_parser('analyze', help='Add optional REA evidence')
    analyze.add_argument('--inventory', required=True)
    analyze.add_argument('--out')
    preview = commands.add_parser('preview', help='Save a change preview')
    preview.add_argument('--inventory', required=True)
    preview.add_argument('--selection')
    preview.add_argument('--privacy', nargs='+', choices=list(CONTROLS))
    preview.add_argument('--out')
    apply = commands.add_parser('apply', help='Apply a saved preview')
    apply.add_argument('--plan', required=True)
    apply.add_argument('--yes', action='store_true')
    apply.add_argument('--out')
    restore = commands.add_parser('restore', help='Scan, preview and restore a saved apply journal')
    restore.add_argument('--journal', required=True)
    restore.add_argument('--packages', nargs='+', help='Restore only the specified package names from the journal')
    restore.add_argument('--yes', action='store_true')
    restore.add_argument('--out')
    args = parser.parse_args(argv)
    try:
        command = args.command or 'serve'
        if command == 'validate-catalog':
            data_profiles = Path(args.data_dir or '~/.tcl-tv-debloat').expanduser() / 'profiles'
            errors = []
            catalog = load_catalog(data_profiles, profile_errors=errors)
            errors.extend(validate_catalog(catalog))
            result = {
                'valid': not errors,
                'packages': len(catalog.get('packages', {})),
                'profiles': len(catalog.get('profiles', [])),
                'errors': errors,
            }
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0 if not errors else 1
        if command == 'discover':
            result = discover_adb_hosts(port=args.port, timeout=args.timeout)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            return 0
        if command == 'diff':
            result = diff_inventories(read_json(args.before), read_json(args.after))
            output = json.dumps(result, indent=2, ensure_ascii=False)
            if args.out:
                Path(args.out).write_text(output + '\n', encoding='utf-8')
            else:
                print(output)
            return 0
        if command == 'audit':
            result = audit_permissions(read_json(args.inventory))
            output = json.dumps(result, indent=2, ensure_ascii=False)
            if args.out:
                Path(args.out).write_text(output + '\n', encoding='utf-8')
            else:
                print(output)
            return 0
        if command == 'report':
            md = generate_markdown_report(
                read_json(args.inventory),
                before=read_json(args.before) if args.before else None,
                include_identifiers=args.include_identifiers,
            )
            if args.out:
                Path(args.out).write_text(md, encoding='utf-8')
            else:
                print(md, end='')
            return 0
        if command == 'export-profile':
            result = export_profile_draft(read_json(args.inventory))
            output = json.dumps(result, indent=2, ensure_ascii=False)
            if args.out:
                Path(args.out).write_text(output + '\n', encoding='utf-8')
            else:
                print(output)
            return 0
        app = make_app(args.data_dir)
        if command == 'serve':
            from .server import serve as launch

            launch(app, open_browser=not getattr(args, 'no_browser', False), port=getattr(args, 'port', 0))
            return 0
        if command == 'doctor':
            result = check_prerequisites(app.adb, app.rea)
        elif command == 'devices':
            result = {'devices': app.adb.devices()}
        elif command == 'history':
            plans = app.store.list('plans')
            result = {
                'data_dir': str(app.store.root),
                'journals': [
                    {
                        'id': p['id'],
                        'mode': p.get('mode'),
                        'status': p.get('status'),
                        'recovery_verified': verified_recovery(p) and 'recovery_digest' in p,
                        'legacy_recovery': verified_recovery(p) and 'recovery_digest' not in p,
                        'created_at': p.get('created_at'),
                        'device_model': p.get('device', {}).get('model'),
                        'device_serial': p.get('device', {}).get('serial'),
                        'changes': len(p.get('changes', [])) + len(p.get('setting_changes', [])),
                        'path': str(app.store.root / 'plans' / f'{p["id"]}.json'),
                    }
                    for p in plans
                ],
            }
        elif command == 'scan':
            result = app.run('scan', {'serial': args.serial, 'deep': args.deep})
        elif command in ('analyze', 'preview'):
            inv = import_record(app, 'sessions', args.inventory)
            result = app.run(
                command,
                {
                    'inventory_id': inv['id'],
                    **(
                        {
                            'selection': read_json(args.selection) if args.selection else {},
                            'privacy_selection': args.privacy or [],
                        }
                        if command == 'preview'
                        else {}
                    ),
                },
            )
        else:
            if command == 'restore':
                journal = import_record(app, 'plans', args.journal)
                inv = app.run('scan', {'serial': journal['device']['serial'], 'deep': False})
                restore_payload = {'inventory_id': inv['id'], 'source_plan_id': journal['id']}
                if args.packages:
                    restore_payload['packages'] = args.packages
                plan = app.run('restore_preview', restore_payload)
            else:
                plan = import_record(app, 'plans', args.plan)
            print(json.dumps(plan, indent=2))
            if not args.yes:
                try:
                    confirmed = input('Apply this preview to Android user 0? Type yes: ').strip().lower() == 'yes'
                except EOFError:
                    confirmed = False
                if not confirmed:
                    print('No changes made.')
                    return 1
            result = app.run(command, {'plan_id': plan['id']})
        output = json.dumps(result, indent=2, ensure_ascii=False)
        if getattr(args, 'out', None):
            Path(args.out).write_text(output + '\n', encoding='utf-8')
        else:
            print(output)
        return 1 if result.get('status') in ('failed', 'cancelled', 'recovery_failed', 'recovery_invalid') else 0
    except (ValueError, RuntimeError, OSError, KeyError) as e:
        print('Error: ' + str(e), file=sys.stderr)
        return 1
