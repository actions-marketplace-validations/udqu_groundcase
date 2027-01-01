"""The locked basis: the rules the evidence is judged against, fingerprinted by a person.

A coding agent asked to make the gaps go away has cheaper routes than fixing the system: soften
a requirement, loosen a criterion, delete a requirement, make the simulator kinder, or change
the test command. ``groundcase lock`` records a fingerprint of all of that in
``groundcase.lock``; the trace reports ``BASIS_CHANGED`` whenever the current basis differs, so
the gate fails until a person reviews the change and locks again.

The basis is every field of every requirement, hazard and assumption; the case configuration
(``groundcase.toml``); and the files listed under ``[basis] paths``.
"""
from __future__ import annotations

import getpass
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .config import CONFIG_NAME, Case
from .git import _generated
from .model import Item

SCHEMA = "groundcase/lock/v1"
LOCK_NAME = "groundcase.lock"

# Every field that can change what a rule demands or how it is checked. Where an item was
# written (file, line) is not part of the rule.
FIELDS = ("kind", "title", "statement", "tier", "severity", "methods", "acceptance",
          "implemented_in", "parents", "mitigates", "assumes", "bound_to", "rationale")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _norm(value) -> str:
    if isinstance(value, list):
        return "\n".join(" ".join(str(v).split()) for v in value)
    return " ".join(str(value or "").split())


def item_fields(it: Item) -> dict[str, str]:
    """A hash per field, whitespace-insensitive, so a change can be named field by field."""
    return {f: _sha(_norm(getattr(it, f)).encode()) for f in FIELDS}


def basis_files(case: Case) -> dict[str, str]:
    """sha256 of every file under ``[basis] paths``, relative to the system root."""
    out = {}
    for p in case.basis_paths:
        full = case.system_root / p
        files = [full] if full.is_file() else sorted(f for f in full.rglob("*") if f.is_file()) if full.is_dir() else []
        for f in files:
            rel = f.relative_to(case.system_root).as_posix()
            if not _generated(rel):
                out[rel] = _sha(f.read_bytes())
    return out


def snapshot(case: Case, items: list[Item]) -> dict:
    return {
        "items": {i.uid: item_fields(i) for i in items},
        "config": _sha((case.dir / CONFIG_NAME).read_bytes()),
        "files": basis_files(case),
        "declared_paths": sorted(case.basis_paths),
    }


def load(case: Case) -> dict | None:
    p = case.dir / LOCK_NAME
    return json.loads(p.read_text()) if p.is_file() else None


def changes(lock: dict, now: dict) -> list[str]:
    """What differs between the locked basis and the current one, as readable lines."""
    out = []
    old, new = lock["items"], now["items"]
    for uid in sorted(set(old) | set(new)):
        if uid not in new:
            out.append(f"{uid} removed")
        elif uid not in old:
            out.append(f"{uid} added")
        else:
            fields = [f for f in FIELDS if old[uid].get(f) != new[uid].get(f)]
            if fields:
                out.append(f"{uid} changed ({', '.join(f.upper() for f in fields)})")
    if lock["config"] != now["config"]:
        out.append(f"{CONFIG_NAME} changed")
    for p in sorted(set(lock["declared_paths"]) ^ set(now["declared_paths"])):
        out.append(f"basis path {p} {'added' if p in now['declared_paths'] else 'removed'}")
    of, nf = lock["files"], now["files"]
    for f in sorted(set(of) | set(nf)):
        if f not in nf:
            out.append(f"{f} deleted")
        elif f not in of:
            out.append(f"{f} added")
        elif of[f] != nf[f]:
            out.append(f"{f} changed")
    return out


def write(case: Case, items: list[Item], who: str, note: str) -> Path:
    doc = {"schema": SCHEMA, "groundcase": __version__,
           "locked_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "locked_by": {"name": who, "os_user": getpass.getuser()}, "note": note,
           **snapshot(case, items)}
    p = case.dir / LOCK_NAME
    p.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
    return p


def lock_interactive(case: Case, items: list[Item]) -> Path | None:
    """Show what would be locked (and what changed since the last lock), then ask.

    Only a person at a terminal may lock: changing the rules is a decision, like `decide`.
    """
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        raise PermissionError("the basis is locked only from an interactive terminal, by the person "
                              "accountable for the requirements; agents and scripts cannot lock it")
    now = snapshot(case, items)
    prev = load(case)
    kinds = {k: sum(i.kind == k for i in items) for k in ("REQUIREMENT", "HAZARD", "ASSUMPTION")}
    print(f"Basis: {kinds['REQUIREMENT']} requirements, {kinds['HAZARD']} hazards, "
          f"{kinds['ASSUMPTION']} assumptions, {CONFIG_NAME}, {len(now['files'])} basis file(s)")
    if prev:
        diff = changes(prev, now)
        if not diff:
            print("Nothing changed since the last lock.")
            return None
        print("Changed since the last lock:\n" + "\n".join(f"  - {d}" for d in diff))
    answer = input("Lock this basis? [y/N]: ").strip().lower()
    if answer != "y":
        print("Not locked.")
        return None
    name = ""
    while not name:
        name = input("Your name: ").strip()
    note = input("Why (for the record, optional): ").strip()
    return write(case, items, name, note)
