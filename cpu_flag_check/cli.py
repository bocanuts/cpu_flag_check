"""CLI entry point."""

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import analyze
from .data import ArchitectureError, load_builtin_by_names, load_builtin_db, load_files
from .kvm import build_kvm_profile, render_kvm_text
from .normalize import applied_aliases, normalize_flags, ALIASES
from .proc import load_proc_cpuinfo
from .report import render_text


def _make_parser():
    p = argparse.ArgumentParser(
        prog="cpu_flag_check",
        description=(
            "Find CPU flags common across architectures, for building "
            "common-denominator CPU profiles (e.g. for KVM live migration "
            "between AMD and Intel hosts)."
        ),
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="command")

    sub.add_parser("list", help="List built-in CPU models")

    c = sub.add_parser("check", help="Compute common flags across architectures")
    c.add_argument(
        "--models",
        default=None,
        help="Comma-separated built-in model names (see 'list'). "
        "Default: all built-in models.",
    )
    c.add_argument(
        "--files",
        action="append",
        default=[],
        metavar="FILE[,FILE2,...]",
        help="User-supplied architecture file (.json or .txt). "
        "Repeatable; each occurrence may also name several files.",
    )
    c.add_argument(
        "--from-proc",
        action="store_true",
        help="Read flags from /proc/cpuinfo (Linux hosts only).",
    )
    c.add_argument(
        "--cpu",
        type=int,
        default=0,
        metavar="N",
        help="Processor index for --from-proc (default: 0).",
    )
    c.add_argument(
        "--proc-path",
        default="/proc/cpuinfo",
        help="Path to cpuinfo for --from-proc (default: /proc/cpuinfo).",
    )
    c.add_argument(
        "--no-normalize",
        action="store_true",
        help="Disable vendor-synonym normalization (compare raw flags).",
    )
    c.add_argument("--json", metavar="PATH", default=None, help="Write JSON report to PATH.")
    c.add_argument("--kvm", metavar="PATH", default=None, help="Write KVM profile JSON to PATH.")
    c.add_argument("--kvm-txt", metavar="PATH", default=None, help="Write human-readable KVM profile text to PATH.")
    c.add_argument(
        "--verbose",
        action="store_true",
        help="Show the full flag list instead of a truncated view.",
    )
    return p


def _collect(args):
    """Resolve architectures from --models / --files / --from-proc."""
    archs = []
    if args.from_proc:
        archs.extend(load_proc_cpuinfo(args.proc_path, args.cpu))
    if args.models:
        # Models are always added on top of --files/--from-proc selections.
        archs.extend(load_builtin_by_names(args.models.split(",")))
    elif not args.from_proc and not args.files:
        archs.extend(load_builtin_db())

    # Files: append; each --files occurrence may contain comma-separated paths.
    file_list = []
    for raw in args.files:
        for part in raw.split(","):
            part = part.strip()
            if part:
                file_list.append(part)
    if file_list:
        archs.extend(load_files(file_list))

    if not archs:
        raise ArchitectureError("no architectures selected — use --models, --files or --from-proc")
    names = [a["name"] for a in archs]
    if len(set(names)) != len(names):
        raise ArchitectureError(
            "duplicate architecture names: " + ", ".join(sorted({n for n in names if names.count(n) > 1}))
            + " — names must be unique so each CPU can be distinguished"
        )
    return archs


def _cmd_list():
    archs = load_builtin_db()
    print(f"{len(archs)} built-in models (BEST-EFFORT — verify before production use):")
    print()
    for a in archs:
        fam = f" — {a['family']}" if a.get("family") else ""
        print(f"  {a['name']:<28} ({a['vendor']:<6}){fam}  — {len(a['flags'])} flags")
    print()
    print("Note: the built-in database is illustrative. For real profiles, import")
    print("real dumps with --files or --from-proc.")
    return 0


def _cmd_check(args):
    archs = _collect(args)

    aliases = None if args.no_normalize else ALIASES
    raw_flags = {}
    normalized = []
    for a in archs:
        raw = list(a["flags"])
        raw_flags[a["name"]] = raw
        if aliases is not None:
            a_norm = dict(a)
            a_norm["flags"] = normalize_flags(raw, aliases)
            normalized.append(a_norm)
        else:
            a_norm = dict(a)
            a_norm["flags"] = sorted({f.strip().lower() for f in raw if f.strip()})
            normalized.append(a_norm)

    # Report original-spelling aliases that were applied
    alias_map = {}
    if aliases is not None:
        for a in archs:
            for raw, canon in applied_aliases(raw_flags[a["name"]], aliases).items():
                alias_map[raw] = canon

    report = analyze(normalized)
    report["normalization"]["aliases_applied"] = alias_map

    text = render_text(report, verbose=args.verbose)
    print(text)

    if args.json:
        Path(args.json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(f"\nJSON report written to {args.json}")

    if args.kvm:
        profile = build_kvm_profile(report)
        Path(args.kvm).write_text(json.dumps(profile, indent=2) + "\n", encoding="utf-8")
        print(f"KVM profile JSON written to {args.kvm}")
        print("\n" + render_kvm_text(profile))

    if args.kvm_txt:
        profile = build_kvm_profile(report)
        Path(args.kvm_txt).write_text(render_kvm_text(profile) + "\n", encoding="utf-8")
        print(f"KVM profile text written to {args.kvm_txt}")

    if len(normalized) == 1:
        print("\nNOTE: only one architecture selected — the 'common' set equals that architecture's flags.",
              file=sys.stderr)
    return 0


def main(argv=None):
    argv = list(argv) if argv is not None else sys.argv[1:]
    if argv and argv[0] in ("--version", "-h", "--help"):
        pass  # top-level flag: leave argv untouched
    elif not argv or argv[0] not in ("list", "check"):
        # No subcommand given — treat the invocation as 'check' with the
        # same flags (bare 'cpu_flag_check' runs all built-in models).
        argv = ["check"] + argv
    args = _make_parser().parse_args(argv)
    try:
        if args.command == "list":
            return _cmd_list()
        return _cmd_check(args)
    except ArchitectureError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
