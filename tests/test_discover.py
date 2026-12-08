import threading
import unittest

from tcl_tv_debloat.discover import discover_adb_hosts, private_subnet_hosts


class DiscoverTests(unittest.TestCase):
    def test_private_subnet_hosts_rejects_public_and_loopback(self):
        for bad in ('8.8.8.8', '1.1.1.1', '127.0.0.1'):
            with self.assertRaises(ValueError):
                private_subnet_hosts(bad)
        hosts = private_subnet_hosts('192.168.1.10')
        self.assertEqual(len(hosts), 253)
        self.assertNotIn('192.168.1.10', hosts)
        self.assertIn('192.168.1.100', hosts)

    def test_discover_finds_matching_hosts_and_honors_cancel(self):
        def fake_probe(ip, port, timeout):
            return ip in ('192.168.1.42', '192.168.1.99') and port == 5555

        result = discover_adb_hosts(port=5555, local_ip='192.168.1.10', probe=fake_probe, max_workers=8)
        self.assertEqual(result['status'], 'complete')
        self.assertEqual(result['subnet'], '192.168.1.0/24')
        self.assertEqual([c['address'] for c in result['candidates']], ['192.168.1.42:5555', '192.168.1.99:5555'])

        stop = threading.Event()
        stop.set()
        cancelled = discover_adb_hosts(port=5555, local_ip='192.168.1.10', probe=fake_probe, cancel=stop)
        self.assertEqual(cancelled['status'], 'cancelled')

        with self.assertRaises(ValueError):
            discover_adb_hosts(port=0, local_ip='192.168.1.10', probe=fake_probe)
