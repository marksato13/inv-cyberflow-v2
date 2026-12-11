import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
import planificar_escala

SCRIPT = Path(__file__).with_name('replicar_pcap.py')


class ReplicaTests(unittest.TestCase):
    def test_shared_shift_covers_both_references_and_eve(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); (root / 'pcap').mkdir(); (root / 'eve').mkdir()
            header = struct.pack('<IHHIIII', 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)
            start = 1796601600  # 2026-12-07 00:00 UTC
            for path, ts in [(root / 'pcap/live-20261207000000.pcap', start),
                             (root / 'extremo.pcap', start + 3600)]:
                path.write_bytes(header + struct.pack('<IIII', ts, 0, 1, 1) + b'x')
            (root / 'eve/eve-a.json').write_text('{"timestamp":"2026-12-07T01:00:01+00:00"}\n')
            plan = planificar_escala.planificar(root, root / 'extremo.pcap')
            self.assertEqual(plan['desfase_s'], 7200)
            self.assertEqual(plan['paquetes_base'], 2)

    def run_replica(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True)

    def test_collision_rejected_before_any_output(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); src = root / 'src'; src.mkdir()
            header = struct.pack('<IHHIIII', 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)
            for name in ['live-20261207000000.pcap', 'live-20261207010000.pcap']:
                (src / name).write_bytes(header)
            result = self.run_replica('dir', src, root / 'out', '--veces', 2)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(b'colision_planificada', result.stderr)
            self.assertFalse((root / 'out').exists())

    def test_complete_repetition(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); src = root / 'src'; src.mkdir()
            payload = b'packet'
            header = struct.pack('<IHHIIII', 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)
            (src / 'live-20261207000000.pcap').write_bytes(
                header + struct.pack('<IIII', 100, 123, len(payload), len(payload)) + payload)
            result = self.run_replica('dir', src, root / 'out', '--veces', 2)
            self.assertEqual(result.returncode, 0, result.stderr)
            files = sorted((root / 'out').glob('*.pcap'))
            self.assertEqual(len(files), 2)
            self.assertEqual(struct.unpack('<I', files[1].read_bytes()[24:28])[0], 3700)
            self.assertEqual(files[1].read_bytes()[28:], files[0].read_bytes()[28:])

    def test_invalid_eve_not_silently_discarded(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t); src = root / 'src'; src.mkdir()
            (src / 'eve-a.json').write_text('{"event_type":"test"}\nINVALID\n')
            result = self.run_replica('eve', src, root / 'out', '--veces', 1)
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((root / 'out' / 'manifiesto-replica.json').exists())
            self.assertIn('test', (root / 'out' / 'eve-0-a.json').read_text())


if __name__ == '__main__':
    unittest.main()
