import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
import unittest

from cpu_flag_check.cli import main


class TestCli(unittest.TestCase):
    def _run(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()

    def test_list_command_runs(self):
        code, out = self._run(["list"])
        self.assertEqual(code, 0)
        self.assertIn("intel-skylake-sp", out)
        self.assertIn("amd-epyc-rome", out)

    def test_default_check_runs(self):
        code, out = self._run(["check"])
        self.assertEqual(code, 0)
        self.assertIn("Common flags", out)
        self.assertIn("intel-skylake-client", out)

    def test_check_with_models(self):
        code, out = self._run(
            ["check", "--models", "intel-skylake-sp,amd-epyc-rome", "--verbose"]
        )
        self.assertEqual(code, 0)
        self.assertIn("Common flags", out)

    def test_check_writes_json_and_kvm(self):
        with tempfile.TemporaryDirectory() as d:
            json_path = str(Path(d) / "report.json")
            kvm_path = str(Path(d) / "kvm.json")
            code, out = self._run([
                "check",
                "--models", "intel-skylake-sp,amd-epyc-rome",
                "--json", json_path,
                "--kvm", kvm_path,
            ])
            self.assertEqual(code, 0)
            report = json.loads(Path(json_path).read_text())
            self.assertEqual(report["intersection"]["count"], len(report["intersection"]["flags"]))
            # fs: intersection of 2 real archs should be large
            self.assertGreater(report["intersection"]["count"], 20)
            profile = json.loads(Path(kvm_path).read_text())
            self.assertIn("common_flags", profile)
            self.assertEqual(profile["common_flags"], report["intersection"]["flags"])
            self.assertIn("cpu_flag_string", profile["kvm"])

    def test_check_with_files(self):
        with tempfile.TemporaryDirectory() as d:
            p1 = Path(d) / "a.json"
            p2 = Path(d) / "b.json"
            p1.write_text(json.dumps({"name": "a", "vendor": "intel", "flags": ["fpu", "sse", "sse2"]}))
            p2.write_text(json.dumps({"name": "b", "vendor": "amd", "flags": ["fpu", "sse", "avx2"]}))
            code, out = self._run(["check", "--files", f"{p1},{p2}"])
            self.assertEqual(code, 0)
            self.assertIn("fpu", out)
            self.assertIn("sse", out)

    def test_check_unknown_model_fails(self):
        code, out = self._run(["check", "--models", "nonexistent-model-123"])
        self.assertEqual(code, 1)

    def test_check_duplicate_names_fail(self):
        with tempfile.TemporaryDirectory() as d:
            # Same built-in model twice -> duplicate name
            code, out = self._run(
                ["check", "--models", "intel-skylake-sp,intel-skylake-sp"]
            )
            self.assertEqual(code, 1)

    def test_check_one_arch_warns(self):
        code, out = self._run(["check", "--models", "intel-skylake-sp"])
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
