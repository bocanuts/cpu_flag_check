import unittest

from cpu_flag_check.core import (
    intersection,
    union,
    per_architecture_exclusives,
    vendor_group_exclusive,
    analyze,
)


def arch(name, vendor, flags):
    return {"name": name, "vendor": vendor, "flags": sorted(flags)}


class TestCore(unittest.TestCase):
    def test_intersection_basic(self):
        self.assertEqual(intersection([["a", "b", "c"], ["b", "c", "d"]]), ["b", "c"])

    def test_intersection_empty_input(self):
        self.assertEqual(intersection([]), [])

    def test_union(self):
        self.assertEqual(union([["a", "b"], ["b", "c"]]), ["a", "b", "c"])

    def test_exclusives_per_arch(self):
        a = arch("a", "intel", ["x", "y", "z"])
        b = arch("b", "amd", ["y", "z", "w"])
        exclusives, common = per_architecture_exclusives({a["name"]: a["flags"], b["name"]: b["flags"]})
        self.assertEqual(common, ["y", "z"])
        self.assertEqual(exclusives["a"], ["x"])
        self.assertEqual(exclusives["b"], ["w"])

    def test_vendor_exclusive(self):
        a = arch("a", "intel", ["x", "y"])
        b = arch("b", "intel", ["x"])
        c = arch("c", "amd", ["y", "z"])
        result = vendor_group_exclusive(
            {a["name"]: a["flags"], b["name"]: b["flags"], c["name"]: c["flags"]},
            {a["name"]: "intel", b["name"]: "intel", c["name"]: "amd"},
            "intel",
        )
        # x is absent from amd; y is present in amd (c), so only x is exclusive to intel
        self.assertEqual(result, ["x"])

    def test_analyze_shape(self):
        archs = [
            arch("a", "intel", ["x", "y"]),
            arch("b", "amd", ["y", "z"]),
        ]
        report = analyze(archs)
        self.assertEqual(report["intersection"]["flags"], ["y"])
        self.assertEqual(report["exclusives"]["per_architecture"]["a"], ["x"])
        self.assertEqual(report["exclusives"]["per_vendor"]["intel"], ["x"])
        self.assertEqual(report["exclusives"]["per_vendor"]["amd"], ["z"])
        self.assertEqual(report["union"]["count"], 3)
        self.assertEqual(report["architectures"][0]["flag_count"], 2)


if __name__ == "__main__":
    unittest.main()
