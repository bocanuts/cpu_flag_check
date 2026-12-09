"""Flag normalization across CPU vendors.

Normalization is deliberately conservative. Only vendor-name synonyms whose
meaning is well attested are aliased; anything unknown is left untouched so
that no capability is silently dropped or merged.

Canonical names follow the Intel/QEMU-style vocabulary, which is the naming
scheme used by KVM/QEMU CPU model definitions.
"""

ALIASES = {
    "ssse3": "sse3",   # AMD spelling of SSE3 (AMD /proc/cpuinfo lists "ssse3")
    "npt": "ept",      # AMD Nested Page Tables -> Intel Extended Page Tables
    "svm": "vmx",      # AMD Secure Virtual Machine -> Intel VMX
}

# Vendor spellings that appear in AMD /proc/cpuinfo and that are *different
# capabilities* (not synonyms) from Intel flags, and are therefore deliberately
# left un-aliased so they can be surfaced as vendor-specific.
VENDOR_SPECIFIC_NAMES = {
    "nopl": "intel-specific micro-op rename (no functional synonym on AMD)",
    "3dnow": "AMD-specific 3DNow! (Intel has no equivalent)",
    "3dnowext": "AMD-specific 3DNow! Ext (Intel has no equivalent)",
    "sse4a": "AMD-specific SSE4a instruction set (Intel has no SSE4a; SSE4_1/4_2 are Intel names)",
    "up": "AMD-specific uniprocessor bit",
    "extapic": "AMD-specific Extended APIC bit",
    "cr8_legacy": "AMD-specific APIC priority-mode bit",
    "svm": "AMD-specific Secure Virtual Machine (aliased to vmx when normalized)",
    "fsgsbase": "name is the same on both vendors; listed here for clarity",
}


def normalize_flag(flag, aliases=ALIASES):
    """Normalize a single flag name to canonical form."""
    return aliases.get(flag.strip().lower(), flag.strip().lower())


def normalize_flags(flags, aliases=ALIASES):
    """Normalize a collection of flags. Returns sorted, deduplicated list."""
    seen = set()
    for f in flags:
        f = normalize_flag(f, aliases)
        if f:
            seen.add(f)
    return sorted(seen)


def applied_aliases(original_flags, aliases=ALIASES):
    """Return {raw_spelling: canonical} for spellings actually present."""
    out = {}
    for f in original_flags:
        raw = f.strip().lower()
        target = aliases.get(raw, raw)
        if raw != target:
            out[raw] = target
    return dict(sorted(out.items()))
