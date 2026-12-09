import unittest

from cpu_flag_check.normalize import normalize_flags, normalize_flag, applied_aliases


class TestNormalize(unittest.TestCase):
    def test_alias_applies(self):
        self.assertEqual(normalize_flag("ssse3"), "sse3")
        self.assertEqual(normalize_flag("npt"), "ept")
        self.assertEqual(normalize_flag("svm"), "vmx")

    def test_case_insensitive_and_trimmed(self):
        self.assertEqual(normalize_flag("  SSSE3 "), "sse3")

    def test_unknown_flag_left_alone(self):
        self.assertEqual(normalize_flag("3dnow"), "3dnow")
        self.assertEqual(normalize_flag("brand_new_flag"), "brand_new_flag")

    def test_normalize_flags_dedupes_and_sorts(self):
        self.assertEqual(
            normalize_flags(["sse2", "sse2", "ssse3", "3dnow", "sse2"]),
            ["3dnow", "sse2", "sse3"],
        )

    def test_normalize_flags_skips_empty(self):
        self.assertEqual(normalize_flags(["", "  ", "sse2"]), ["sse2"])

    def test_applied_aliases_reports_raw_spellings(self):
        self.assertEqual(
            applied_aliases(["ssse3", "avx2", "npt"]),
            {"ssse3": "sse3", "npt": "ept"},
        )


if __name__ == "__main__":
    unittest.main()
