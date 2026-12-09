"""Core intersection / difference logic for CPU flag sets."""

from .normalize import normalize_flags


def intersection(sets):
    """Sorted flags present in every set. Empty input -> empty."""
    sets = [set(s) for s in sets]
    if not sets:
        return []
    return sorted(set.intersection(*sets))


def union(sets):
    """Sorted flags across all sets (empty input -> empty)."""
    if not sets:
        return []
    return sorted(set.union(*[set(s) for s in sets]))


def per_architecture_exclusives(flags_by_arch):
    """For each architecture, the sorted list of flags it holds that are absent
    from every *other* selected architecture. Also returns the common set."""
    names = list(flags_by_arch)
    common = set(intersection(flags_by_arch.values()))
    result = {}
    for n in names:
        result[n] = sorted(set(flags_by_arch[n]) - common)
    return result, sorted(common)


def vendor_group_exclusive(flags_by_arch, vendor_by_arch, vendor):
    """Flags appearing in at least one arch of `vendor` and in zero arches of
    any other vendor group."""
    other_vendors = {v for v in set(vendor_by_arch.values()) if v != vendor}
    other_arch_flags = set()
    for arch, v in vendor_by_arch.items():
        if v in other_vendors:
            other_arch_flags |= set(flags_by_arch[arch])
    own_arch_flags = set()
    for arch, v in vendor_by_arch.items():
        if v == vendor:
            own_arch_flags |= set(flags_by_arch[arch])
    return sorted(own_arch_flags - other_arch_flags)


def analyze(architectures):
    """Run full analysis over a list of architecture dicts.

    Each architecture is a dict with keys: name (str), vendor (str),
    flags (list of str, already normalized). Returns a JSON-serializable dict.
    """
    flags_by_arch = {a["name"]: a["flags"] for a in architectures}
    vendor_by_arch = {a["name"]: a["vendor"] for a in architectures}

    exclusives, common = per_architecture_exclusives(flags_by_arch)

    vendors = sorted({a["vendor"] for a in architectures})
    per_vendor = {v: vendor_group_exclusive(flags_by_arch, vendor_by_arch, v) for v in vendors}

    return {
        "architectures": [
            {
                "name": a["name"],
                "vendor": a["vendor"],
                "family": a.get("family"),
                "source": a.get("source", "builtin"),
                "flag_count": len(a["flags"]),
                "flags": list(a["flags"]),
            }
            for a in architectures
        ],
        "normalization": {
            "note": "flags were normalized to canonical (Intel/QEMU-style) names before comparison",
        },
        "intersection": {"count": len(common), "flags": common},
        "exclusives": {
            "per_architecture": exclusives,
            "per_vendor": per_vendor,
        },
        "union": {"count": len(union(flags_by_arch.values()))},
    }
