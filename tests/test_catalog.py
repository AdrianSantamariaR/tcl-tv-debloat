import unittest

from tcl_tv_debloat.inventory import load_catalog, validate_catalog


class CatalogAndProfileTests(unittest.TestCase):
    def test_packaged_catalog_and_profiles_pass_validation(self):
        catalog = load_catalog()
        self.assertGreater(len(catalog.get('packages', {})), 0)
        self.assertGreater(len(catalog.get('profiles', [])), 0)
        self.assertEqual(validate_catalog(catalog), [])

    def test_validate_catalog_rejects_device_identifiers_and_unknown_privacy_controls(self):
        bad = {
            'schema_version': 1,
            'packages': {'com.example.app': {'label': 'App', 'purpose': 'Test'}},
            'profiles': [
                {
                    'schema_version': 1,
                    'name': 'Bad profile',
                    'manufacturer': 'TCL',
                    'product': 'P6K',
                    'fingerprint': 'TCL/P6K/test',
                    'hardware_id': 'LEAKED-SERIAL',
                    'privacy_controls': ['nonexistent_control'],
                    'rules': {
                        'com.example.app': {
                            'category': 'invalid_cat',
                            'version_code': 'not-an-int',
                            'version_name': '',
                        }
                    },
                }
            ],
        }
        errors = validate_catalog(bad)
        joined = '\n'.join(errors)
        self.assertIn('hardware_id', joined)
        self.assertIn('nonexistent_control', joined)
        self.assertIn('invalid category', joined)
        self.assertIn('version_code', joined)
        self.assertIn('version_name', joined)
