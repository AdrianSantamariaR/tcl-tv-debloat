import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tcl_tv_debloat.inventory import record
from tcl_tv_debloat.store import Store


class StoreTests(unittest.TestCase):
    def test_atomic_records_schema_ids_and_cross_process_lock(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Store(Path(tmp))
            r = record()
            s.save('sessions', r)
            self.assertEqual(s.load('sessions', r['id']), r)
            for ident in ['../../etc/passwd', 'no-id']:
                with self.assertRaises(ValueError):
                    s.load('sessions', ident)
            with self.assertRaises(ValueError):
                s.save('plans', {**r, 'schema_version': 2})
            with s.mutation_lock():
                run = subprocess.run(
                    [
                        sys.executable,
                        '-c',
                        "from pathlib import Path; from tcl_tv_debloat.store import Store; s=Store(Path(__import__('sys').argv[1]));\nwith s.mutation_lock(): pass",
                        tmp,
                    ],
                    capture_output=True,
                    text=True,
                )
                self.assertNotEqual(run.returncode, 0)
                self.assertIn('Another operation', run.stderr)

    def test_list_skips_corrupt_or_stray_json_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = Store(Path(tmp))
            r = record()
            s.save('plans', r)
            (s.root / 'plans' / 'backup.json').write_text('{"not":"a uuid"}', encoding='utf-8')
            (s.root / 'plans' / f'{record()["id"]}.json').write_text('{corrupt', encoding='utf-8')
            listed = s.list('plans')
            self.assertEqual([item['id'] for item in listed], [r['id']])

    def test_recovery_digest_marks_tampered_journal_invalid_and_allows_legacy(self):
        from tcl_tv_debloat.store import recovery_digest, verified_recovery

        with tempfile.TemporaryDirectory() as tmp:
            s = Store(Path(tmp))
            legacy = {**record(), 'status': 'complete', 'mode': 'apply', 'changes': []}
            self.assertTrue(verified_recovery(legacy))

            journal = {
                **record(),
                'status': 'complete',
                'mode': 'apply',
                'target_user': 0,
                'changes': [{'package': 'com.example.app', 'before': 0, 'after': 3, 'outcome': 'successful'}],
                'recovery_status': 'verified',
            }
            journal['recovery_digest'] = recovery_digest(journal)
            s.save_verified('plans', journal)
            self.assertEqual(s.load('plans', journal['id'])['status'], 'complete')

            tampered = json.loads((s.root / 'plans' / f'{journal["id"]}.json').read_text(encoding='utf-8'))
            tampered['changes'][0]['before'] = 1
            (s.root / 'plans' / f'{journal["id"]}.json').write_text(json.dumps(tampered), encoding='utf-8')
            loaded = s.load('plans', journal['id'])
            self.assertEqual(loaded['status'], 'recovery_invalid')
            self.assertEqual(loaded['recovery_status'], 'failed')
