import unittest

from tcl_tv_debloat.adb import PACKAGE
from tcl_tv_debloat.inventory import load_catalog
from tcl_tv_debloat.privacy import CONTROLS

VALID_CATEGORIES = {'protected', 'optional', 'review'}
FORBIDDEN_PROFILE_KEYS = {'hardware_id', 'serial', 'device_id', 'mac_address'}


class CatalogAndProfileTests(unittest.TestCase):
    def test_catalog_packages_have_valid_names_and_metadata(self):
        catalog = load_catalog()
        self.assertEqual(catalog.get('schema_version'), 1)
        packages = catalog.get('packages')
        self.assertIsInstance(packages, dict)
        self.assertGreater(len(packages), 0)
        for name, entry in packages.items():
            self.assertRegex(name, PACKAGE, f'Invalid catalog package name: {name}')
            self.assertIsInstance(entry, dict)
            self.assertIsInstance(entry.get('label'), str)
            self.assertTrue(entry['label'].strip())
            self.assertIsInstance(entry.get('purpose'), str)
            self.assertTrue(entry['purpose'].strip())
            if 'features' in entry:
                self.assertIsInstance(entry['features'], list)
            if 'protected' in entry:
                self.assertIsInstance(entry['protected'], bool)

    def test_profiles_are_valid_and_free_of_device_identifiers(self):
        catalog = load_catalog()
        profiles = catalog.get('profiles', [])
        self.assertGreater(len(profiles), 0)
        for profile in profiles:
            self.assertEqual(profile.get('schema_version'), 1)
            for key in ('name', 'manufacturer', 'product', 'fingerprint'):
                self.assertIsInstance(profile.get(key), str)
                self.assertTrue(profile[key].strip(), f'Missing profile field: {key}')
            self.assertEqual(
                FORBIDDEN_PROFILE_KEYS.intersection(profile.keys()),
                set(),
                'Profile must not contain per-device identifiers',
            )
            for control_id in profile.get('privacy_controls', []):
                self.assertIn(control_id, CONTROLS, f'Unknown privacy control in profile: {control_id}')
            rules = profile.get('rules', {})
            self.assertIsInstance(rules, dict)
            self.assertGreater(len(rules), 0)
            for pkg, rule in rules.items():
                self.assertRegex(pkg, PACKAGE, f'Invalid profile rule package name: {pkg}')
                self.assertIn(rule.get('category'), VALID_CATEGORIES, f'Invalid category for {pkg}')
                self.assertIs(type(rule.get('version_code')), int)
                self.assertIsInstance(rule.get('version_name'), str)
                self.assertTrue(rule['version_name'].strip())
