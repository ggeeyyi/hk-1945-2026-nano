"""Synthetic records only. Do not access devices or production samples."""
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from audit import audit


class Simulated(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        for folder in ('gpu','apps'):(self.root/folder).mkdir()

    def put(self,card,rows,app=False,epoch=1):
        p=self.root/('apps' if app else 'gpu')/f'{epoch}-{card}.csv'
        p.write_text(''.join(f'2026/12/14 08:06:{row}\n' for row in rows))
        return p

    def test_empty_then_partial(self):
        self.assertEqual(audit(self.root)['missing_gpu_cards'],list(range(8)))
        p=self.put(3,['50.120, 3, 45, 10612, 123.40'])
        with p.open('a') as f:f.write('2026/12/14 08:06:50.615, 3, 96, 118')
        r=audit(self.root)['cards'][0]
        self.assertEqual((r['card'],r['peak_mib'],r['status']),(3,10612,'no_app_samples'))
        self.assertIsNone(r['sharing_seen'])

    def test_concurrent_and_nearest(self):
        self.put(1,['50.353, 1, 96, 12000, 256','50.861, 1, 99, 11300, 290'])
        self.put(1,['50.160, GPU-one, 91, blender, 11100',
                    '50.162, GPU-one, 31, /x/other, 896',
                    '50.672, GPU-one, 91, blender, 11020'],True)
        self.put(0,['50.353, GPU-zero, 92, blender, 450'],True)
        r=audit(self.root)['cards'][0]
        self.assertEqual((r['status'],r['gap_mib'],r['max_simultaneous_pids']),('consistent',4,2))
        self.assertLess(abs(r['offset_ms']),200)
        self.assertTrue(r['sharing_seen'])
        self.assertEqual(sorted(p['pid'] for p in r['pids']),[31,91])

    def test_pid_switch_not_overlap_and_stale(self):
        self.put(0,['53.330, 0, 90, 30000, 252'])
        self.put(0,['50.120, GPU-zero, 21, blender, 10300',
                    '50.619, GPU-zero, 45, blender, 19000'],True)
        r=audit(self.root)['cards'][0]
        self.assertEqual(r['status'],'stale')
        self.assertFalse(r['sharing_seen'])

    def test_tied_peak_same_run_only(self):
        self.put(6,['51.302, 6, 98, 7600, 200','51.802, 6, 95, 7600, 210'])
        self.put(6,['51.302, GPU-six, 2, blender, 4000'],True,epoch=2)
        self.put(6,['51.805, GPU-six, 3, blender, 7525'],True)
        r=audit(self.root)['cards'][0]
        self.assertEqual((r['peak_samples'],r['offset_ms'],r['status']),(2,3,'consistent'))
        self.assertEqual(r['pids'][0]['pid'],3)

    def test_bad_card_unknown_and_gap(self):
        self.put(2,['50.123, 0, 36, 70000, 100','50.605, 2, 22, 4096, 65'])
        self.put(2,['50.612, GPU-z, 33, blender, 2240'],True)
        self.put(5,['50.443, 5, 83, 9200, 183'])
        self.put(5,['50.467, GPU-i, 39, blender, [N/A]'],True)
        r=audit(self.root)
        self.assertEqual([k['status'] for k in r['cards']],['unexplained','unknown_process_memory'])
        self.assertEqual(r['cards'][0]['gap_mib'],1856)
        self.assertEqual(r['gpu_rows_skipped'],1)

if __name__=='__main__':unittest.main()
