import copy
import json
import tempfile
import unittest
from pathlib import Path

from tcl_tv_debloat.inventory import load_catalog, match_guidance, scan
from tcl_tv_debloat.plans import build_plan, build_restore_plan, execute_plan
from tcl_tv_debloat.privacy import snapshot
from tcl_tv_debloat.store import Store
from tests.support import fake_adb


class SettingsReader:
    def shell(self, serial, args):
        return 'tcl_diagnostic_status=1\nother=1'


class C655ProfileTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog()
        self.device = {
            'manufacturer': 'TCL',
            'product': 'G10_4K_GB',
            'fingerprint': 'TCL/G10_4K_GB/G10:12/STT2.230203.001/AS07:user/release-keys',
            'active_user': 0,
        }
        self.packages = [
            {
                'package': 'com.tcl.ttvs',
                'version_code': 106512,
                'version_name': '10.65.12_0c7383a_261112_overseaTV',
                'uid': 1000,
                'enabled_state': 0,
                'limitations': [],
            },
            {
                'package': 'com.tcl.useragreement',
                'version_code': 10927,
                'version_name': '1.09.27_7c74d6d_240624',
                'uid': 10037,
                'enabled_state': 0,
                'limitations': [],
            },
        ]

    def controls(self, device=None, packages=None):
        return snapshot(
            SettingsReader(),
            'fixture',
            self.device if device is None else device,
            self.packages if packages is None else packages,
            self.catalog,
        )

    def test_only_privacy_controls_are_eligible(self):
        self.assertEqual({c['control_id'] for c in self.controls()}, {'tcl_bi_reporting', 'tcl_diagnostics'})
        self.assertTrue(all('55C655' in c['evidence'][0] for c in self.controls()))
        profile = next(p for p in self.catalog['profiles'] if p['fingerprint'] == self.device['fingerprint'])
        self.assertEqual(set(profile['rules']), {p['package'] for p in self.packages})
        self.assertTrue(all(rule['category'] == 'protected' for rule in profile['rules'].values()))
        self.assertTrue(all(control['eligible'] for control in self.controls()))
        for package in self.packages:
            guidance = match_guidance(package, self.device, self.catalog)
            self.assertEqual(guidance['category'], 'protected')
            self.assertFalse(guidance['disable_eligible'])

    def test_firmware_and_owner_version_mismatches_are_rejected(self):
        other_device = {**self.device, 'fingerprint': self.device['fingerprint'] + '-other'}
        self.assertFalse(any(control['eligible'] for control in self.controls(device=other_device)))

        for i in range(2):
            self.assertFalse(any(c['eligible'] for c in self.controls(packages=[self.packages[i]])))
            for key, value in [('version_code', 1), ('version_name', 'different'), ('limitations', ['partial'])]:
                other = copy.deepcopy(self.packages)
                other[i][key] = value
                with self.subTest(owner=i, key=key):
                    self.assertFalse(any(c['eligible'] or c['evidence'] for c in self.controls(packages=other)))

    def test_p6k_bi_still_requires_only_ttvs(self):
        device = {
            'manufacturer': 'TCL',
            'product': 'G10_4K_GB_NF_32BIT',
            'fingerprint': 'TCL/G10_4K_GB_NF_32BIT/G10:12/STT2.230203.001/AS12:user/release-keys',
            'active_user': 0,
        }
        owner = {
            'package': 'com.tcl.ttvs',
            'version_code': 105006,
            'version_name': '10.50.06_61f413c_251029_overseaTV',
        }
        bi, diagnostics = self.controls(device=device, packages=[owner])
        self.assertTrue(bi['eligible'])
        self.assertIn('GDPRInterceptor', bi['evidence'][0])
        self.assertFalse(diagnostics['eligible'])

    def test_bi_rechecks_useragreement_and_round_trip_restores_absence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adb, path = fake_adb(root)
            store = Store(root / 'store')
            data = json.loads(path.read_text())
            data['props']['ro.product.name'] = self.device['product']
            data['props']['ro.build.fingerprint'] = self.device['fingerprint']
            data['packages'] = {p['package']: {**p, 'enabled': 0} for p in self.packages}
            data['settings'] = {'tcl_diagnostic_status': '1'}
            path.write_text(json.dumps(data))
            inv = scan(adb, 'fixture-tv', self.catalog)
            plan = build_plan(inv, {}, ['tcl_bi_reporting'])
            store.save('plans', plan)
            changed = copy.deepcopy(data)
            changed['packages']['com.tcl.useragreement']['version_code'] += 1
            path.write_text(json.dumps(changed))
            with self.assertRaisesRegex(ValueError, 'owner version'):
                execute_plan(adb, store, self.catalog, plan)
            self.assertEqual(json.loads(path.read_text()), changed)
            path.write_text(json.dumps(data))
            plan = build_plan(inv, {}, ['tcl_bi_reporting', 'tcl_diagnostics'])
            store.save('plans', plan)
            journal = execute_plan(adb, store, self.catalog, plan)
            self.assertEqual(journal['status'], 'complete')
            self.assertEqual(
                json.loads(path.read_text())['settings'], {'gdpr_user_action': '0', 'tcl_diagnostic_status': '0'}
            )
            undo = build_restore_plan(scan(adb, 'fixture-tv', self.catalog), journal)
            store.save('plans', undo)
            self.assertEqual(execute_plan(adb, store, self.catalog, undo)['status'], 'complete')
            self.assertEqual(json.loads(path.read_text()), data)


if __name__ == '__main__':
    unittest.main()
