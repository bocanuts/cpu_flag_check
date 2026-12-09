import unittest

from cpu_flag_check.data import load_builtin_db, load_builtin_by_names, load_files, ArchitectureError
import json
import tempfile
from pathlib import Path


class TestData(unittest.TestCase):
    def test_builtin_db_loads(self):
        archs = load_builtin_db()
        self.assertGreaterEqual(len(archs), 3)
        names = {a["name"] for a in archs}
        self.assertIn("intel-skylake-sp", names)
        self.assertIn("amd-epyc-rome", names)
        for a in archs:
            self.assertTrue(a["flags"])
            self.assertIn(a["vendor"], {"intel", "amd"})

    def test_builtin_by_names(self):
        archs = load_builtin_by_names(["intel-skylake-sp", "amd-epyc-rome"])
        self.assertEqual([a["name"] for a in archs], ["intel-skylake-sp", "amd-epyc-rome"])

    def test_builtin_unknown_raises(self):
        with self.assertRaises(ArchitectureError):
            load_builtin_by_names(["nonexistent-model"])

    def test_file_load_json(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "cpu.json"
            p.write_text(json.dumps({"name": "test-cpu", "vendor": "intel", "flags": ["sse", "sse2"]}))
            archs = load_files([str(p)])
            self.assertEqual(archs[0]["name"], "test-cpu")
            self.assertEqual(archs[0]["vendor"], "intel")
            self.assertEqual(archs[0]["flags"], ["sse", "sse2"])

    def test_file_load_txt(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "my-cpu.txt"
            p.write_text("fpu sse sse2 avx2\n")
            archs = load_files([str(p)])
            self.assertEqual(archs[0]["name"], "my-cpu")
            self.assertEqual(archs[0]["flags"], ["fpu", "sse", "sse2", "avx2"])

    def test_file_load_bad_json_raises(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text("{not valid json")
            with self.assertRaises(ArchitectureError):
                load_files([str(p)])

    def test_file_load_missing_raises(self):
        with self.assertRaises(ArchitectureError):
            load_files(["/nonexistent/cpu.json"])


if __name__ == "__main__":
    unittest.main()
