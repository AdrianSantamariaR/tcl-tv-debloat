import unittest

from tcl_tv_debloat.report import audit_permissions, generate_markdown_report


class ReportAndAuditTests(unittest.TestCase):
    def _sample_inventory(self):
        return {
            'id': '00000000-0000-0000-0000-000000000001',
            'captured_at': '2026-10-10T10:00:00+00:00',
            'status': 'complete',
            'device': {
                'serial': '192.168.1.42:5555',
                'hardware_id': 'PRIVATE-HW-ID',
                'manufacturer': 'TCL',
                'product': 'G10_4K_TEST',
                'model': '55P6K',
                'fingerprint': 'TCL/G10/12:user/release-keys',
                'android': '12',
            },
            'health': {
                'mem_total_mb': 2048,
                'mem_available_mb': 800,
                'storage_total_mb': 8192,
                'storage_available_mb': 4096,
            },
            'packages': [
                {
                    'package': 'com.example.voice',
                    'label': 'Voice Helper',
                    'category': 'optional',
                    'enabled_state': 0,
                    'disable_eligible': True,
                    'granted_permissions': ['android.permission.RECORD_AUDIO'],
                    'adb_requested_permissions': ['android.permission.RECORD_AUDIO'],
                },
                {
                    'package': 'com.example.disabled_cam',
                    'label': 'Disabled Cam',
                    'category': 'optional',
                    'enabled_state': 3,
                    'disable_eligible': False,
                    'granted_permissions': ['android.permission.CAMERA'],
                    'adb_requested_permissions': [],
                },
            ],
            'privacy_controls': [
                {
                    'control_id': 'tcl_bi_reporting',
                    'label': 'TCL BI reporting',
                    'key': 'gdpr_user_action',
                    'current_value': '0',
                    'eligible': True,
                }
            ],
        }

    def test_audit_permissions_only_counts_enabled_apps(self):
        audit = audit_permissions(self._sample_inventory())
        self.assertEqual(audit['enabled_packages'], 1)
        self.assertEqual(audit['disabled_packages'], 1)
        mic = audit['groups']['microphone_camera']
        self.assertEqual(mic['count'], 1)
        self.assertEqual(mic['granted_count'], 1)
        self.assertEqual(mic['packages'][0]['package'], 'com.example.voice')

    def test_markdown_report_redacts_identifiers_by_default_and_includes_radar(self):
        inv = self._sample_inventory()
        md = generate_markdown_report(inv)
        self.assertIn('# TV Audit Report — TCL 55P6K', md)
        self.assertIn('Microphone & Camera', md)
        self.assertIn('com.example.voice', md)
        self.assertIn('RAM 800 MB free / 2048 MB', md)
        self.assertNotIn('PRIVATE-HW-ID', md)
        self.assertNotIn('192.168.1.42:5555', md)

        md_with_ids = generate_markdown_report(inv, include_identifiers=True)
        self.assertIn('PRIVATE-HW-ID', md_with_ids)
