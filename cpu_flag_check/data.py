"""Loading of built-in and user-supplied CPU architecture data."""

import json
from pathlib import Path

BUILTIN_DB = Path(__file__).resolve().parent.parent / "data" / "builtin_cpus.json"


class ArchitectureError(ValueError):
    """Raised when an architecture definition is invalid."""


def _normalise_vendor(raw):
    if not raw:
        return "unknown"
    v = str(raw).strip().lower()
    if v.startswith("intel") or v == "GenuineIntel".lower():
        return "intel"
    if v.startswith("amd") or v.startswith("authentic") or "amd" in v:
        return "amd"
    return v


def _validate(entry, source):
    if not isinstance(entry, dict):
        raise ArchitectureError(f"{source}: entry must be a JSON object")
    name = entry.get("name")
    if not name or not isinstance(name, str):
        raise ArchitectureError(f"{source}: entry is missing a string 'name'")
    flags = entry.get("flags")
    if not isinstance(flags, list) or not flags:
        raise ArchitectureError(f"{source}: entry '{name}' must have a non-empty 'flags' list")
    if not all(isinstance(f, str) for f in flags):
        raise ArchitectureError(f"{source}: entry '{name}' has non-string flag entries")
    vendor = _normalise_vendor(entry.get("vendor"))
    return {
        "name": name,
        "vendor": vendor,
        "family": entry.get("family"),
        "source": entry.get("source", "user"),
        "flags": [f.strip() for f in flags if f.strip()],
    }


def load_builtin_db(path=None):
    """Load the built-in database. Returns list of raw architecture dicts."""
    path = Path(path) if path else BUILTIN_DB
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise ArchitectureError(f"built-in database not found: {path}") from e
    except json.JSONDecodeError as e:
        raise ArchitectureError(f"built-in database {path} is not valid JSON: {e}") from e
    cpus = data.get("cpus")
    if not isinstance(cpus, list):
        raise ArchitectureError(f"built-in database {path} has no 'cpus' list")
    archs = []
    for entry in cpus:
        raw = _validate(entry, f"builtin:{path.name}")
        raw["source"] = "builtin"
        archs.append(raw)
    return archs


def load_builtin_by_names(names, path=None):
    """Load built-in architectures by (comma-separated) name list."""
    archs = load_builtin_db(path)
    by_name = {a["name"]: a for a in archs}
    selected = []
    for n in names:
        n = n.strip()
        if not n:
            continue
        key = n.lower()
        if key in by_name:
            selected.append(by_name[key])
            continue
        # Case-insensitive match
        match = next((a for a in archs if a["name"].lower() == key), None)
        if match is None:
            raise ArchitectureError(
                f"unknown built-in architecture '{n}'. "
                f"Available: {', '.join(sorted(by_name))}"
            )
        selected.append(match)
    return selected


def _load_txt_file(path):
    """Single-line or comma/newline-separated flags, one entry per file."""
    text = Path(path).read_text(encoding="utf-8")
    flags = []
    for token in text.replace(",", " ").replace("\n", " ").replace("\t", " ").split():
        flags.append(token)
    name_hint = Path(path).stem
    return {"name": name_hint, "vendor": "unknown", "source": "file", "flags": flags}


def load_file(path):
    """Load a user-supplied architecture definition from a JSON or TXT file."""
    path = Path(path)
    if not path.exists():
        raise ArchitectureError(f"file not found: {path}")
    suffix = path.suffix.lower()
    if suffix == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise ArchitectureError(f"{path}: invalid JSON: {e}") from e
        if isinstance(data, dict) and isinstance(data.get("flags"), list):
            entry = _validate(data, str(path))
            entry["source"] = "file"
            return [entry]
        if isinstance(data, list):
            archs = []
            for d in data:
                entry = _validate(d, str(path))
                entry["source"] = "file"
                archs.append(entry)
            if not archs:
                raise ArchitectureError(f"{path}: empty architecture list")
            return archs
        raise ArchitectureError(f"{path}: unsupported JSON shape")
    elif suffix == ".txt":
        return [_load_txt_file(path)]
    else:
        raise ArchitectureError(f"{path}: unsupported file type '{suffix}' (use .json or .txt)")


def load_files(paths):
    archs = []
    for p in paths:
        archs.extend(load_file(p))
    return archs
