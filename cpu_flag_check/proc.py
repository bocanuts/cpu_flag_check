"""Read flags from /proc/cpuinfo (Linux)."""

import re
from pathlib import Path

from .data import ArchitectureError, _normalise_vendor


def _parse_blocks(text):
    """Split /proc/cpuinfo into per-processor blocks keyed by processor index."""
    blocks = {}
    current = None
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("processor"):
            m = re.search(r"(\d+)", line)
            idx = int(m.group(1)) if m else 0
            current = idx
            blocks.setdefault(idx, {})
            continue
        if current is None:
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            blocks[current][key.strip().lower()] = value.strip()
    return blocks


def load_proc_cpuinfo(path="/proc/cpuinfo", cpu=0):
    """Return an architecture dict for processor `cpu` (default 0)."""
    p = Path(path)
    if not p.exists():
        raise ArchitectureError(
            f"{path} not found — --from-proc is only available on Linux "
            "hosts with /proc/cpuinfo (macOS/Windows: use --files or the built-in database)"
        )
    text = p.read_text(encoding="utf-8", errors="replace")
    blocks = _parse_blocks(text)
    if cpu not in blocks:
        raise ArchitectureError(
            f"processor {cpu} not found in {path}; available processors: "
            f"{sorted(blocks)}"
        )
    block = blocks[cpu]
    flags_raw = block.get("flags") or block.get("features")
    if not flags_raw:
        raise ArchitectureError(f"processor {cpu} in {path} has no flags line")
    flags = [tok for tok in flags_raw.split() if tok]
    model = block.get("model name") or f"processor-{cpu}"
    vendor_id = block.get("vendor_id") or "unknown"
    entry = {
        "name": model.strip().lower().replace(" ", "-"),
        "vendor": _normalise_vendor(vendor_id),
        "family": None,
        "source": "proc",
        "flags": flags,
    }
    return [entry]
