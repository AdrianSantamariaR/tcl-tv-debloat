import unittest

from tcl_tv_debloat.inventory import load_catalog, match_guidance


class P6KUpdateTests(unittest.TestCase):
    def setUp(self):
        self.catalog = load_catalog()
        self.updated = next(p for p in self.catalog['profiles'] if p['name'].endswith('(2026-12)'))
        self.original = next(p for p in self.catalog['profiles'] if p['name'] == 'TCL P6K Android 12 observed')
        self.tv = {**self.original, 'active_user': 0}

    def test_only_tested_versions_are_selectable(self):
        allowed = {
            'com.antena3.atresplayer.tv',
            'com.disney.disneyplus',
            'com.wbd.stream',
            'com.netflix.ninja',
            'com.amazon.amazonvideo.livingroom',
            'com.spotify.tv.android',
            'com.google.android.youtube.tv',
            'com.google.android.youtube.tvmusic',
        }
        self.assertEqual(len(self.updated['rules']), 14)
        self.assertFalse(self.updated.get('privacy_controls'))
        self.assertTrue(allowed.issubset(self.updated['rules']))
        for name, rule in self.updated['rules'].items():
            with self.subTest(name=name):
                pkg = {
                    'package': name,
                    'uid': 10100,
                    'enabled_state': 0,
                    'version_code': rule['version_code'],
                    'version_name': rule['version_name'],
                }
                result = match_guidance(pkg, self.tv, self.catalog)
                self.assertEqual(result['guidance_level'], 'exact_firmware')
                self.assertEqual(result['disable_eligible'], name in allowed)
                self.assertNotIn('version_mismatch', result)
                self.assertEqual(result['reference_base_apk_sha256'], rule['base_apk_sha256'])
                for changes in [{'version_code': -1}, {'version_name': 'unknown'}]:
                    other = match_guidance({**pkg, **changes}, self.tv, self.catalog)
                    self.assertFalse(other['disable_eligible'])
                    self.assertTrue(other['version_mismatch'])
                for changes in [{'fingerprint': 'other'}, {'active_user': 10}]:
                    self.assertFalse(match_guidance(pkg, {**self.tv, **changes}, self.catalog)['disable_eligible'])
                self.assertFalse(
                    match_guidance({**pkg, 'shared_uid': 'shared'}, self.tv, self.catalog)['disable_eligible']
                )
                old = self.original['rules'][name]
                legacy = match_guidance(
                    {**pkg, 'version_name': old['version_name'], 'version_code': old['version_code']},
                    self.tv,
                    self.catalog,
                )
                self.assertTrue(legacy['disable_eligible'])
                self.assertNotIn('version_mismatch', legacy)
