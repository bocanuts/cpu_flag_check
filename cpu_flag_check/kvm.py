"""KVM-oriented profile generation.

This module produces a *data* profile for a common-denominator CPU: the flag
set needed to run the same workload on both AMD and Intel hosts. It does NOT
modify or replace QEMU's built-in CPU model names — those vary by QEMU/KVM
version and vendor, and the exact `-cpu` flag string is the caller's
responsibility. See README.md.
"""

from datetime import datetime, timezone


def build_kvm_profile(report, name=None):
    """Build the KVM profile dict from an `analyze()` report."""
    common = report["intersection"]["flags"]
    arch_names = [a["name"] for a in report["architectures"]]
    arch_vendors = sorted({a["vendor"] for a in report["architectures"]})

    safe = "-".join(name.split()) if name else "kvm-common-profile"
    cpu_flag_string = ",".join("+" + f for f in common)

    return {
        "name": safe,
        "generated_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "purpose": (
            "Common-denominator CPU flag set for live migration between "
            "AMD and Intel hosts"
        ),
        "architectures_selected": arch_names,
        "vendors_selected": arch_vendors,
        "common_flags": common,
        "common_flag_count": len(common),
        "exclusives": report["exclusives"],
        "kvm": {
            "cpu_flag_string": cpu_flag_string,
            "notes": [
                "Combine with a stable base CPU model (e.g. qemu64) or your preferred "
                "base CPU; exact base-model names vary by QEMU/KVM version.",
                "Do NOT use '-cpu host' for cross-vendor live migration: it embeds "
                "vendor-specific flags and will break migration between AMD and Intel.",
                "Do NOT rely solely on the built-in database for production profiles — "
                "verify flags with real dumps from your hosts (--from-proc or --files).",
                "True cross-vendor (AMD<->Intel) live migration is limited: machine types "
                "must match and both hosts must support the negotiated CPU feature set. "
                "This profile provides the common flag set; it does not guarantee legality "
                "of a specific migration.",
            ],
        },
    }


def render_kvm_text(profile):
    """Human-readable KVM profile summary."""
    lines = []
    lines.append("=" * 78)
    lines.append(f"KVM CPU PROFILE — {profile['name']}")
    lines.append("=" * 78)
    lines.append(f"Architectures: {', '.join(profile['architectures_selected'])}")
    lines.append(f"Vendors: {', '.join(profile['vendors_selected'])}")
    lines.append(f"Common flag count: {profile['common_flag_count']}")
    lines.append("")
    lines.append("Recommended qemu-style flag string (append to a base model):")
    lines.append(f"  {profile['kvm']['cpu_flag_string']}")
    lines.append("")
    lines.append("Notes:")
    for n in profile["kvm"]["notes"]:
        lines.append(f"  - {n}")
    return "\n".join(lines)
