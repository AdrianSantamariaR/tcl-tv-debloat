import copy
import unittest

from tcl_tv_debloat.inventory import load_catalog, match_guidance
from tcl_tv_debloat.privacy import snapshot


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
        return snapshot(SettingsReader(), 'fixture', device or self.device, packages or self.packages, self.catalog)

    def test_only_privacy_controls_are_eligible(self):
        self.assertTrue(all(control['eligible'] for control in self.controls()))
        for package in self.packages:
            guidance = match_guidance(package, self.device, self.catalog)
            self.assertEqual(guidance['category'], 'protected')
            self.assertFalse(guidance['disable_eligible'])

    def test_firmware_and_owner_version_mismatches_are_rejected(self):
        other_device = {**self.device, 'fingerprint': self.device['fingerprint'] + '-other'}
        self.assertFalse(any(control['eligible'] for control in self.controls(device=other_device)))

        other_packages = copy.deepcopy(self.packages)
        other_packages[0]['version_code'] += 1
        self.assertFalse(any(control['eligible'] for control in self.controls(packages=other_packages)))


if __name__ == '__main__':
    unittest.main()
