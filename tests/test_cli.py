import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tcl_tv_debloat.app import Application
from tcl_tv_debloat.cli import main
from tcl_tv_debloat.rea import Rea
from tcl_tv_debloat.store import Store
from tests.support import fake_adb, fixture_catalog


class CliTests(unittest.TestCase):
    def test_cli_confirmation_and_browser_share_journal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adb, path = fake_adb(root)
            app = Application(adb, Store(root / 'data'), fixture_catalog(), Rea())
            inv = app.run('scan', {'serial': 'fixture-tv', 'deep': False})
            plan = app.run('preview', {'inventory_id': inv['id'], 'selection': {'com.example.optional': 'disable'}})
            file = root / 'plan.json'
            file.write_text(json.dumps(plan))
            with (
                patch('tcl_tv_debloat.cli.make_app', return_value=app),
                patch('builtins.input', return_value='no'),
                patch('sys.stdout', new_callable=io.StringIO),
            ):
                self.assertEqual(main(['apply', '--plan', str(file)]), 1)
                self.assertEqual(json.loads(path.read_text())['packages']['com.example.optional']['enabled'], 0)
                self.assertEqual(main(['apply', '--plan', str(file), '--yes']), 0)
            self.assertEqual(app.store.load('plans', plan['id'])['status'], 'complete')

    def test_packaged_assets_and_guidance_load_from_package(self):
        import tcl_tv_debloat
        from tcl_tv_debloat.inventory import load_catalog

        root = Path(tcl_tv_debloat.__file__).parent
        self.assertEqual(len(load_catalog()['packages']), 142)
        for name in ['index.html', 'app.js', 'style.css']:
            self.assertTrue((root / 'web' / name).is_file())

    def test_cli_doctor_scan_preview_privacy_and_error_handling(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adb, _ = fake_adb(root, states={'com.example.optional': 0, 'android': 0, 'com.tcl.ttvs': 0})
            catalog = fixture_catalog()
            catalog['profiles'][0]['privacy_controls'] = ['tcl_bi_reporting']
            catalog['profiles'][0]['rules']['com.tcl.ttvs'] = {
                'version_code': 7,
                'version_name': '1.0',
                'category': 'protected',
                'reason': 'TCL TV services',
                'verification': 'observed',
                'features': ['Core TV services'],
            }
            app = Application(adb, Store(root / 'data'), catalog, Rea())
            inv_file = root / 'inv.json'
            plan_file = root / 'plan.json'
            with (
                patch('tcl_tv_debloat.cli.make_app', return_value=app),
                patch('sys.stdout', new_callable=io.StringIO) as out,
            ):
                self.assertEqual(main(['doctor']), 0)
                doctor = json.loads(out.getvalue())
                self.assertTrue(doctor['standard_ready'])
            with patch('tcl_tv_debloat.cli.make_app', return_value=app):
                self.assertEqual(main(['scan', '--serial', 'fixture-tv', '--out', str(inv_file)]), 0)
                self.assertEqual(
                    main(
                        [
                            'preview',
                            '--inventory',
                            str(inv_file),
                            '--privacy',
                            'tcl_bi_reporting',
                            '--out',
                            str(plan_file),
                        ]
                    ),
                    0,
                )
            plan = json.loads(plan_file.read_text(encoding='utf-8'))
            self.assertEqual([c['control_id'] for c in plan['setting_changes']], ['tcl_bi_reporting'])
            with patch('tcl_tv_debloat.cli.make_app', return_value=app), patch('sys.stderr', new_callable=io.StringIO):
                self.assertEqual(main(['apply', '--plan', str(root / 'missing.json'), '--yes']), 1)

    def test_cli_validate_catalog_and_devices(self):
        with tempfile.TemporaryDirectory() as directory, patch('sys.stdout', new_callable=io.StringIO) as out:
            self.assertEqual(main(['--data-dir', directory, 'validate-catalog']), 0)
            payload = json.loads(out.getvalue())
            self.assertTrue(payload['valid'])
            self.assertEqual(payload['errors'], [])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adb, _ = fake_adb(root)
            app = Application(adb, Store(root / 'data'), fixture_catalog(), Rea())
            with (
                patch('tcl_tv_debloat.cli.make_app', return_value=app),
                patch('sys.stdout', new_callable=io.StringIO) as out,
            ):
                self.assertEqual(main(['devices']), 0)
                devices_payload = json.loads(out.getvalue())
                self.assertEqual([d['serial'] for d in devices_payload['devices']], ['fixture-tv', 'locked-tv'])

    def test_cli_history_and_export_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adb, _ = fake_adb(root)
            app = Application(adb, Store(root / 'data'), fixture_catalog(), Rea())
            inv = app.run('scan', {'serial': 'fixture-tv', 'deep': False})
            plan = app.run('preview', {'inventory_id': inv['id'], 'selection': {'com.example.optional': 'disable'}})
            inv_file = root / 'inv.json'
            draft_file = root / 'draft.json'
            inv_file.write_text(json.dumps(inv), encoding='utf-8')
            with (
                patch('tcl_tv_debloat.cli.make_app', return_value=app),
                patch('sys.stdout', new_callable=io.StringIO) as out,
            ):
                self.assertEqual(main(['history']), 0)
                hist = json.loads(out.getvalue())
                self.assertEqual([j['id'] for j in hist['journals']], [plan['id']])
                self.assertFalse(hist['journals'][0]['legacy_recovery'])
            app.store.save('plans', {**plan, 'status': 'complete'})
            with (
                patch('tcl_tv_debloat.cli.make_app', return_value=app),
                patch('sys.stdout', new_callable=io.StringIO) as out,
            ):
                self.assertEqual(main(['history']), 0)
                legacy = json.loads(out.getvalue())['journals'][0]
                self.assertTrue(legacy['legacy_recovery'])
                self.assertFalse(legacy['recovery_verified'])
            self.assertEqual(main(['export-profile', '--inventory', str(inv_file), '--out', str(draft_file)]), 0)
            draft = json.loads(draft_file.read_text(encoding='utf-8'))
            self.assertNotIn('hardware_id', draft)
            self.assertNotIn('serial', draft)
            self.assertEqual(draft['rules']['com.example.optional']['category'], 'review')

    def test_cli_restore_package_subset(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adb, state_path = fake_adb(root, states={'com.example.optional': 0, 'com.example.second': 0, 'android': 0})
            catalog = fixture_catalog()
            catalog['profiles'][0]['rules']['com.example.second'] = {
                'version_code': 7,
                'version_name': '1.0',
                'category': 'optional',
                'reason': 'Second optional app',
                'verification': 'observed',
                'features': ['Extra'],
            }
            app = Application(adb, Store(root / 'data'), catalog, Rea())
            inv = app.run('scan', {'serial': 'fixture-tv', 'deep': False})
            plan = app.run(
                'preview',
                {
                    'inventory_id': inv['id'],
                    'selection': {'com.example.optional': 'disable', 'com.example.second': 'disable'},
                },
            )
            journal = app.run('apply', {'plan_id': plan['id']})
            journal_file = root / 'journal.json'
            journal_file.write_text(json.dumps(journal), encoding='utf-8')
            with patch('tcl_tv_debloat.cli.make_app', return_value=app), patch('sys.stdout', new_callable=io.StringIO):
                self.assertEqual(
                    main(['restore', '--journal', str(journal_file), '--packages', 'com.example.optional', '--yes']),
                    0,
                )
            packages = json.loads(state_path.read_text(encoding='utf-8'))['packages']
            self.assertEqual(packages['com.example.optional']['enabled'], 0)
            self.assertEqual(packages['com.example.second']['enabled'], 3)

    def test_validate_catalog_reports_bad_local_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            profiles = Path(tmp) / 'profiles'
            profiles.mkdir()
            (profiles / 'broken.json').write_text('{', encoding='utf-8')
            (profiles / 'bad-rule.json').write_text(
                json.dumps(
                    {
                        'schema_version': 1,
                        'name': 'bad',
                        'product': 'tv',
                        'manufacturer': 'TCL',
                        'fingerprint': 'test',
                        'privacy_controls': [None, {}],
                        'rules': {'a.b': {'category': []}},
                    }
                ),
                encoding='utf-8',
            )
            with patch('sys.stdout', new_callable=io.StringIO) as out:
                self.assertEqual(main(['--data-dir', tmp, 'validate-catalog']), 1)
            result = json.loads(out.getvalue())
            self.assertFalse(result['valid'])
            for name in ('broken.json', 'bad-rule.json'):
                self.assertTrue(any(error.startswith(name) for error in result['errors']))
