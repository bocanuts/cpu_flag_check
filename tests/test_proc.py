import unittest
from pathlib import Path
import tempfile

from cpu_flag_check.proc import load_proc_cpuinfo, _parse_blocks
from cpu_flag_check.data import ArchitectureError

CPUINFO = """\
processor\t: 0
vendor_id\t: GenuineIntel
model name\t: Intel(R) Core(TM) i7-8700K CPU @ 3.70GHz
flags\t\t: fpu vme de pse tsc msr pae mce sse sse2 avx2 ept

processor\t: 1
vendor_id\t: AuthenticAMD
model name\t: AMD EPYC 7742 32-Core Processor
flags\t\t: fpu vme de pse tsc msr pae mce sse sse2 avx2 npt
flags\t\t: fpu vme de pse tsc msr pae mce sse sse2 avx2 npt
"""


class TestProc(unittest.TestCase):
    def test_parse_blocks(self):
        blocks = _parse_blocks(CPUINFO)
        self.assertIn(0, blocks)
        self.assertIn(1, blocks)
        self.assertEqual(blocks[0]["vendor_id"], "GenuineIntel")
        self.assertIn("avx2", blocks[0]["flags"])

    def test_load_proc_by_index(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "cpuinfo"
            p.write_text(CPUINFO)
            archs = load_proc_cpuinfo(p, cpu=0)
            self.assertEqual(len(archs), 1)
            self.assertEqual(archs[0]["vendor"], "intel")
            self.assertIn("avx2", archs[0]["flags"])
            self.assertEqual(archs[0]["source"], "proc")

    def test_load_proc_amd_vendor(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "cpuinfo"
            p.write_text(CPUINFO)
            archs = load_proc_cpuinfo(p, cpu=1)
            self.assertEqual(archs[0]["vendor"], "amd")

    def test_missing_cpu_raises(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "cpuinfo"
            p.write_text(CPUINFO)
            with self.assertRaises(ArchitectureError):
                load_proc_cpuinfo(p, cpu=9)

    def test_missing_file_raises(self):
        with self.assertRaises(ArchitectureError):
            load_proc_cpuinfo("/nonexistent/cpuinfo", cpu=0)


if __name__ == "__main__":
    unittest.main()
