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

    def test_export_profile_draft_is_sanitized_and_passes_validation(self):
        from tcl_tv_debloat.inventory import export_profile_draft

        inv = {
            'device': {
                'serial': '192.168.1.50:5555',
                'hardware_id': 'SENSITIVE-HW-SERIAL',
                'manufacturer': 'TCL',
                'product': 'G10_4K_TEST',
                'model': '55C645',
                'fingerprint': 'TCL/G10_4K_TEST/G10:12/TEST/1:user/release-keys',
                'android': '12',
            },
            'packages': [
                {
                    'package': 'com.example.optional',
                    'version_code': 10,
                    'version_name': '1.2.3',
                    'category': 'optional',
                    'purpose': 'Optional app',
                    'features': ['Streaming'],
                },
                {
                    'package': 'android',
                    'version_code': 31,
                    'version_name': '12',
                    'category': 'protected',
                    'purpose': 'Core OS',
                    'features': [],
                },
            ],
        }
        draft = export_profile_draft(inv)
        self.assertNotIn('serial', draft)
        self.assertNotIn('hardware_id', draft)
        self.assertNotIn('SENSITIVE-HW-SERIAL', str(draft))
        self.assertEqual(draft['rules']['com.example.optional']['category'], 'review')
        self.assertEqual(draft['rules']['android']['category'], 'protected')
        catalog = {
            'schema_version': 1,
            'packages': {'android': {'label': 'Android', 'purpose': 'OS'}},
            'profiles': [draft],
        }
        self.assertEqual(validate_catalog(catalog), [])
