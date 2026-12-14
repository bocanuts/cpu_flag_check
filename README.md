# cpu_flag_check

Find the CPU flags that are common across multiple CPU architectures, for
building **common-denominator CPU profiles used with KVM-based hypervisors**
(e.g. live migration between AMD and Intel hosts).

Zero dependencies — Python 3.9+ standard library only. Run directly from this
source tree.

## What it does

- Loads per-architecture flag sets (built-in database, your own JSON/TXT files,
  or live `/proc/cpuinfo` on Linux hosts).
- Normalizes vendor-name synonyms to a canonical (Intel/QEMU-style) vocabulary.
- Computes the intersection (common flags), per-architecture and per-vendor
  exclusives, and the union size.
- Prints a human-readable report, and can emit:
  - a **JSON report** (`--json`), and
  - a **KVM-ready profile** (`--kvm`) with the recommended flag string.

## ⚠️  Built-in database is BEST-EFFORT

The built-in models ship approximate flag lists compiled from
public documentation and typical `/proc/cpuinfo` dumps. They are included for
illustration and offline testing. The database spans two generations of
current-gen families per vendor:

- Intel: `intel-skylake-sp`, `intel-skylake-client` (illustrative baseline),
  `intel-sapphire-rapids`, `intel-granite-rapids`, `intel-arrow-lake`
- AMD: `amd-epyc-rome`, `amd-epyc-milan` (illustrative baseline),
  `amd-epyc-genoa`, `amd-epyc-turin`, `amd-ryzen-9000`

**Do not use the built-in data for production profiles.** For a real profile,
import real dumps:

- `--files my-cpu.json` — hand-written or exported flag lists, or
- `--from-proc [--cpu N]` — reads `/proc/cpuinfo` from a Linux host
  (default `/proc/cpuinfo`), or
- a mix: `--files` + `--from-proc`.

## Usage

```bash
# List built-in models
python3 -m cpu_flag_check list

# Common flags across ALL built-in models (default)
python3 -m cpu_flag_check check

# Specific models
python3 -m cpu_flag_check check --models intel-skylake-sp,amd-epyc-rome

# With your own flag dumps
python3 -m cpu_flag_check check --files examples/example-cpu.json

# From a live Linux host
python3 -m cpu_flag_check check --from-proc --cpu 0 --models amd-epyc-rome

# Write JSON report + KVM profile
python3 -m cpu_flag_check check --models intel-skylake-sp,amd-epyc-rome \
    --json out/report.json --kvm out/kvm-profile.json --kvm-txt out/kvm-profile.txt

# Disable vendor-synonym normalization (compare raw flags)
python3 -m cpu_flag_check check --no-normalize

# Show the full flag list (not truncated)
python3 -m cpu_flag_check check --verbose
```

## JSON report shape

```
{
  "architectures": [{"name", "vendor", "family", "source", "flag_count", "flags": [...]}],
  "normalization": {"aliases_applied": {"ssse3": "sse3", ...}, "note": "..."},
  "intersection": {"count": N, "flags": [...]},
  "exclusives": {
    "per_architecture": {"<name>": [flags]},
    "per_vendor": {"intel": [flags], "amd": [flags]}
  },
  "union": {"count": N}
}
```

An architecture with only one selected entry reports its own flags as "common"
and a note is printed to stderr (selecting a single arch is usually not what
you want).

## KVM profile shape

```
{
  "name": "kvm-common-profile",
  "architectures_selected": ["..."],
  "vendors_selected": ["intel", "amd"],
  "common_flags": ["aes", "avx", ...],
  "common_flag_count": N,
  "exclusives": {...},
  "kvm": {
    "cpu_flag_string": "+aes,+avx2,+...",
    "notes": [...]
  }
}
```

### How to use it in QEMU/KVM

The recommended `cpu_flag_string` (`+flag,+flag,...`) is meant to be appended
to a **stable base CPU model** chosen for your QEMU/KVM version (e.g.
`qemu64` or another conservative base — **not** `-cpu host`):

```
qemu-system-x86_64 -cpu qemu64,<cpu_flag_string> ...
```

Do **not** use `-cpu host` for cross-vendor live migration — it embeds
vendor-specific flags (VMX vs SVM, nested paging, …) and will break migration
between AMD and Intel hosts.

**Important caveats**

- True cross-vendor (AMD ↔ Intel) live migration is genuinely limited.
  Machine types must match and both hosts must support the negotiated CPU
  feature set; the profile provides the *common flag set*, not a guarantee of
  migration legality.
- Exact base-model names vary by QEMU/KVM version — pick the base per your
  environment; do not invent a model name.
- Flags exposed to the guest are subject to KVM's own filtering (e.g. the
  `hypervisor` flag is what the guest sees under KVM, not the bare-metal
  `vmx`/`svm` flags).

## File formats

**JSON** — a single object or a list of objects:

```json
{
  "name": "my-cpu",
  "vendor": "intel",
  "family": "Skylake-SP",
  "flags": ["fpu", "sse", "sse2", "avx2"]
}
```

**TXT** — a single line / whitespace-separated flag list. The file stem is
used as the architecture name (`cpu-a.txt` → `cpu-a`).

## Normalization

Vendor-name synonyms are folded into a canonical (Intel/QEMU-style) vocabulary
so cross-vendor comparison works:

| Raw spelling | Canonical name | Meaning |
|--------------|----------------|---------|
| `ssse3`      | `sse3`         | AMD spelling of SSE3 |
| `npt`        | `ept`          | AMD Nested Page Tables → Intel Extended Page Tables |
| `svm`        | `vmx`          | AMD SVM → Intel VMX (hardware virtualization support) |

Deliberately **not** aliased (different capabilities): `sse4a` (AMD) vs
`sse4_1`/`sse4_2` (Intel), `3dnow`/`3dnowext` (AMD-specific), `up`,
`extapic`, `cr8_legacy` (AMD-specific). These remain visible as vendor-specific
in exclusives.

Flags are **not** merged when they have the same name but different
meaning — the tool only refuses to know what it cannot verify. Names are
lowercased, trimmed and deduplicated before comparison.

## Tests

```bash
make test          # or: python3 -m unittest discover -v
```

## Project layout

```
cpu_flag_check/     # package
  cli.py            # argparse CLI (list / check)
  core.py           # intersection / exclusives logic
  data.py           # built-in DB + file loading & validation
  normalize.py      # vendor-synonym normalization
  proc.py           # /proc/cpuinfo parsing (Linux)
  report.py         # human-readable rendering
  kvm.py            # KVM profile generation
data/builtin_cpus.json   # built-in (best-effort) database
examples/                # sample user-supplied CPU definition
tests/                   # unittest suite (zero deps)
Makefile
```
# cpu_flag_check
