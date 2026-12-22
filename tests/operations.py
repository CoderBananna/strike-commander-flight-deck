"""Offline catalogue and custom save checks. No game or controller required."""
import base64
import hashlib
import json
from pathlib import Path
import runpy
import struct
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'SC-Deck'
tools = runpy.run_path(str(ROOT / 'operations.py'))
create = tools['create_pilot']
counts = [61, 17, 15, 23, 25, 28]


class Operations(unittest.TestCase):
    def test_catalogue(self):
        rows = json.loads((ROOT / 'Missions.json').read_text('ascii'))
        self.assertEqual(len(set(m['code'] for m in rows)), 76)
        self.assertEqual([bool(m['page']) for m in rows], [True]*46 + [False]*30)
        self.assertEqual(len({m['pack'] for m in rows}), 17)
        self.assertEqual(sum(bool(m['scan']) for m in rows), 45)
        for m in rows:
            self.assertTrue(all(m[k] for k in ('world','title','jet','brief','load','contact')))
            self.assertTrue(0 < m['offset'] < m['offset'] + m['length'] <= 171974656)
            data = base64.b64decode(m['stores'], validate=True)
            self.assertEqual(data[20:28], ('MISN-'+m['code']).encode().ljust(8,b'\0'))
            self.assertEqual(data[:4], b'FORM')
            self.assertEqual(int.from_bytes(data[4:8], 'big'), len(data)-8)
            if m['scan']:
                pos, size, x, y, r, b = m['scan']
                self.assertTrue(0 <= x < r <= 1000 and 0 <= y < b <= 1000)
                self.assertTrue(0 < pos < pos+size <= 27740682)
            else:
                self.assertTrue(m['nav'] and (m['code']=='12B' or not m['page']))

    def test_generate_and_copy(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p/'BUILD.TXT').write_text('fixture')
            name = 'Falcon test'
            a = create(p, name, 'Lucy', 'Tester', 'Falcon', counts)
            self.assertEqual(a.name, 'FALCONTE.SAV')
            self.assertEqual(a.with_suffix('.fdname').read_text('utf8'), name)
            data = a.read_bytes()
            # Fingerprint of the synthetic pilot reloaded by the game in DOSBox.
            self.assertEqual(hashlib.sha256(data).hexdigest(),
                             'a58d838805941cfb02a574f1a15ad635d36d496883ad5f3c1f384a7f003aa1aa')
            other = create(p, name, 'Sam', 'Jones', 'Hawk', [999]*6, a)
            self.assertNotEqual(a, other)
            self.assertEqual(a.read_bytes(), data)
            copy = other.read_bytes()
            self.assertEqual(copy[497:502], b'Hawk\0')
            for pos in [367,373,375,377,379,381]:
                self.assertEqual(struct.unpack_from('<H', copy, pos)[0], 999)
            self.assertEqual(copy[383:457], data[383:457])
            self.assertEqual(copy[517:], data[517:])
            for invalid in [[-1]*6, [1000]*6, [5]]:
                with self.assertRaises(ValueError):
                    create(p, name, 'Sam', 'Jones', 'Hawk', invalid)
            self.assertEqual(len(list(p.glob('*.SAV'))), 2)


    def test_both_campaigns(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p/'BUILD.TXT').write_text('fixture')
            for to, expected in [(False,45),(True,30)]:
                campaign = tools['campaign'](to)
                self.assertEqual(len(campaign), expected)
                for code, row in campaign.items():
                    a = create(p, code, 'Alex','West','Echo',tools['DEFAULTS'][to],
                               to=to, mission=code, cash='45,678,000')
                    data = a.read_bytes()
                    self.assertEqual(len(data), 598 if to else 597)
                    self.assertEqual(a.suffix,'.TO1' if to else '.SAV')
                    self.assertEqual(struct.unpack_from('<i',data,393)[0],45678)
                    self.assertEqual(data[8],row['checkpoint']['stage'])
                copy = create(p,'Copy','Alex','West','Echo',tools['DEFAULTS'][to],
                              base=a,to=to,cash=0)
                b = copy.read_bytes()
                self.assertEqual(b[:393]+b[397:],data[:393]+data[397:])
                self.assertEqual(a.read_bytes(),data)
                with self.assertRaises(ValueError):
                    create(p,'Wrong','Alex','West','Echo',counts,base=a,to=not to)
                for value in ('-1000', '499', '1,000,000,000', '1.5', ''):
                    with self.assertRaises(ValueError):
                        tools['funds'](value,100)
                self.assertEqual(tools['funds']('$999,999,000',100),999999)


if __name__ == '__main__':
    unittest.main()
