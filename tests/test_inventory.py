import json
import tempfile
import threading
import unittest
from pathlib import Path

from tcl_tv_debloat.inventory import match_guidance, parse_package, scan
from tests.support import fake_adb, fixture_catalog


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.adb, self.path = fake_adb(Path(self.tmp.name))
        self.catalog = fixture_catalog()

    def test_read_only_scan_and_exact_firmware_rules(self):
        inv = scan(self.adb, 'fixture-tv', self.catalog)
        self.assertEqual(inv['coverage']['installed_packages'], 2)
        p = next(p for p in inv['packages'] if p['package'] == 'com.example.optional')
        self.assertTrue(p['disable_eligible'])
        for key, value in [('fingerprint', 'other/build'), ('manufacturer', 'Other'), ('product', 'other')]:
            self.assertFalse(match_guidance(p, {**inv['device'], key: value}, self.catalog)['disable_eligible'])
        self.assertFalse(match_guidance({**p, 'version_code': 8}, inv['device'], self.catalog)['disable_eligible'])
        self.assertNotIn('disable-user', self.path.with_name('commands.jsonl').read_text())

    def test_missing_state_is_partial_and_blocked(self):
        d = json.loads(self.path.read_text())
        d['packages']['com.example.optional']['enabled'] = None
        self.path.write_text(json.dumps(d))
        inv = scan(self.adb, 'fixture-tv', self.catalog)
        self.assertEqual(inv['status'], 'partial')
        self.assertFalse(inv['packages'][0]['disable_eligible'])

    def test_scope_missing_hardware_and_cancellation(self):
        d = json.loads(self.path.read_text())
        d['props']['ro.serialno'] = ''
        d['user'] = 10
        self.path.write_text(json.dumps(d))
        inv = scan(self.adb, 'fixture-tv', self.catalog)
        self.assertIsNone(inv['device']['hardware_id'])
        self.assertFalse(inv['packages'][0]['disable_eligible'])
        stop = threading.Event()
        stop.set()
        inv = scan(self.adb, 'fixture-tv', self.catalog, cancel=stop)
        self.assertEqual(inv['status'], 'cancelled')
        self.assertEqual(inv['packages'], [])

    def test_parser_crlf_and_user_scope(self):
        p = parse_package(
            'com.example.optional',
            'versionCode=7 minSdk=23\r\nversionName=1.0\r\nuserId=1000\r\nUser 10: installed=true enabled=1\r\nUser 0: installed=true enabled=0\r\n',
        )
        self.assertEqual(p['enabled_state'], 0)
        self.assertEqual(p['uid'], 1000)

    def test_permissions_do_not_leak_from_other_users_or_packages(self):
        text = 'Package [com.example.optional]:\n userId=10100\n versionCode=7\n versionName=1.0\n install permissions:\n  android.permission.INTERNET: granted=true\n User 0: enabled=0\n  runtime permissions:\n   android.permission.CAMERA: granted=false\n User 10: enabled=1\n   android.permission.CAMERA: granted=true\n Package [other.app]:\n  android.permission.RECORD_AUDIO: granted=true\n'
        p = parse_package('com.example.optional', text)
        self.assertEqual(p['granted_permissions'], ['android.permission.INTERNET'])

    def test_updated_system_app_uses_installed_package_not_factory_copy(self):
        text = 'Packages:\n Package [com.example.optional]:\n  userId=10100\n  versionCode=8\n  versionName=2.0\n  User 0: installed=true enabled=3\n   android.permission.CAMERA: granted=true\nHidden system packages:\n Package [com.example.optional]:\n  userId=10100\n  versionCode=7\n  versionName=1.0\n  User 0: installed=true enabled=0\n   android.permission.RECORD_AUDIO: granted=true\n'
        p = parse_package('com.example.optional', text)
        self.assertEqual((p['version_code'], p['version_name'], p['enabled_state']), (8, '2.0', 3))
        self.assertEqual(p['granted_permissions'], ['android.permission.CAMERA'])
        # The factory version's reviewed rule must not authorize the updated APK.
        inv = scan(self.adb, 'fixture-tv', self.catalog)
        self.assertFalse(match_guidance(p, inv['device'], self.catalog)['disable_eligible'])

    def test_parser_supports_android_13_app_id(self):
        text = 'Package [com.example.optional]:\n  appId=10142\n  versionCode=7\n  versionName=1.0\n  User 0: installed=true enabled=0\n'
        p = parse_package('com.example.optional', text)
        self.assertEqual(p['uid'], 10142)
        self.assertEqual(p['enabled_state'], 0)

    def test_scan_attaches_device_health_and_diff_detects_ota_and_privacy_drift(self):
        from tcl_tv_debloat.inventory import diff_inventories

        before = scan(self.adb, 'fixture-tv', self.catalog)
        self.assertEqual(before['health']['mem_total_mb'], 2048)
        self.assertEqual(before['health']['mem_available_mb'], 800)
        self.assertEqual(before['health']['storage_total_mb'], 8192)
        self.assertEqual(before['health']['storage_available_mb'], 4096)

        after = json.loads(json.dumps(before))
        after['device']['fingerprint'] = 'fixture/build-ota2'
        after['packages'][0]['enabled_state'] = 3
        after['packages'][0]['version_code'] = 8
        after['packages'][0]['version_name'] = '2.0'
        after['packages'].append(
            {
                'package': 'com.example.newapp',
                'label': 'New App',
                'version_code': 1,
                'version_name': '1.0',
                'enabled_state': 0,
            }
        )
        after['privacy_controls'] = [{'control_id': 'tcl_bi_reporting', 'label': 'TCL BI', 'current_value': '0'}]
        before['privacy_controls'] = [{'control_id': 'tcl_bi_reporting', 'label': 'TCL BI', 'current_value': '1'}]

        diff = diff_inventories(before, after)
        self.assertTrue(diff['firmware_changed'])
        self.assertEqual(diff['summary']['added'], 1)
        self.assertEqual(diff['summary']['state_changes'], 1)
        self.assertEqual(diff['summary']['version_changes'], 1)
        self.assertEqual(diff['summary']['privacy_changes'], 1)

    def test_load_catalog_loads_valid_user_profiles_and_skips_invalid(self):
        from tcl_tv_debloat.inventory import load_catalog

        user_dir = Path(self.tmp.name) / 'user_profiles'
        user_dir.mkdir()
        valid_profile = {
            'schema_version': 1,
            'name': 'Custom Community Profile',
            'manufacturer': 'TCL',
            'product': 'CUSTOM_MODEL',
            'fingerprint': 'TCL/CUSTOM_MODEL/test:14/ABC/1:user/release-keys',
            'rules': {
                'com.example.custom': {
                    'version_code': 1,
                    'version_name': '1.0',
                    'category': 'optional',
                }
            },
        }
        (user_dir / 'valid.json').write_text(json.dumps(valid_profile), encoding='utf-8')
        (user_dir / 'corrupt.json').write_text('{bad json', encoding='utf-8')
        (user_dir / 'leaked.json').write_text(json.dumps({**valid_profile, 'hardware_id': 'SECRET'}), encoding='utf-8')

        catalog = load_catalog(user_dir)
        names = [p['name'] for p in catalog['profiles']]
        self.assertIn('Custom Community Profile', names)
        self.assertEqual(names.count('Custom Community Profile'), 1)
