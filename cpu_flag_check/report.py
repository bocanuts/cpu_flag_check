"""Human-readable table rendering for the analysis report."""


def _wrap(flags, max_len=72):
    lines = []
    cur = []
    cur_len = 0
    for f in flags:
        extra = len(f) + (len(cur) and 2 or 0)
        if cur and cur_len + extra > max_len:
            lines.append(", ".join(cur))
            cur = [f]
            cur_len = len(f)
        else:
            cur.append(f)
            cur_len += extra if cur else len(f)
    if cur:
        lines.append(", ".join(cur))
    return lines


def render_text(report, verbose=False, show_flags_limit=400):
    lines = []
    archs = report["architectures"]
    lines.append("=" * 78)
    lines.append("CPU FLAG CHECK — common flags across selected architectures")
    lines.append("=" * 78)
    lines.append("")
    lines.append(f"Architectures ({len(archs)}):")
    for a in archs:
        fam = f", {a['family']}" if a.get("family") else ""
        src = f" [{a['source']}]" if a.get("source") else ""
        lines.append(f"  - {a['name']:<28} ({a['vendor']:<6}){fam}{src}  — {a['flag_count']} flags")
    lines.append("")

    common = report["intersection"]["flags"]
    lines.append(f"Common flags ({len(common)}):")
    if common:
        shown = common if verbose else common[:show_flags_limit]
        for line in _wrap(shown):
            lines.append(f"  {line}")
        if not verbose and len(common) > show_flags_limit:
            lines.append(f"  ... and {len(common) - show_flags_limit} more (see JSON report)")
    else:
        lines.append("  (none)")
    lines.append("")

    excl = report["exclusives"]["per_architecture"]
    if excl:
        lines.append("Per-architecture exclusives (flag present here but absent elsewhere):")
        for name, flags in excl.items():
            if flags:
                shown = flags if verbose else flags[:30]
                lines.append(f"  {name}: {len(flags)} — {', '.join(shown)}"
                             + (" …" if len(flags) > 30 else ""))
            else:
                lines.append(f"  {name}: (none — fully aligned)")
        lines.append("")

    per_vendor = report["exclusives"]["per_vendor"]
    if per_vendor:
        lines.append("Per-vendor exclusives (present in vendor group, absent from other vendors):")
        for vendor, flags in per_vendor.items():
            if flags:
                shown = flags if verbose else flags[:30]
                lines.append(f"  {vendor}: {len(flags)} — {', '.join(shown)}"
                             + (" …" if len(flags) > 30 else ""))
            else:
                lines.append(f"  {vendor}: (none)")
        lines.append("")

    lines.append(f"Union: {report['union']['count']} distinct flags across all selected architectures")
    lines.append(f"Normalization: {report['normalization']['note']}")
    aliases = report.get("normalization", {}).get("aliases_applied") or {}
    if aliases:
        lines.append("Aliases applied:")
        for raw, canonical in aliases.items():
            lines.append(f"  {raw} → {canonical}")
    else:
        lines.append("Aliases applied: (none)")
    return "\n".join(lines)
