"""The locked basis: the gate fails when the rules change without a person re-locking them."""
import subprocess
import sys

import pytest

from conftest import gap_codes
from groundcase import basis
from groundcase.adapters import strictdoc
from groundcase.config import load_case
from groundcase.trace import build


def _lock(case):
    items = strictdoc.load_items(case.requirement_paths, case.dir / ".groundcase-cache")
    return basis.write(case, items, "A. Owner", "test")


def _sdoc(case):
    return case.dir / "requirements" / "mini.sdoc"


def _edit(case, old, new):
    text = _sdoc(case).read_text()
    assert old in text, old
    _sdoc(case).write_text(text.replace(old, new, 1))


def _changed(case):
    tr = build(case)
    g = [g for g in tr.gaps if g.code == "BASIS_CHANGED"]
    return g[0] if g else None


def test_without_a_lock_there_is_no_basis_gap(mini):
    assert "BASIS_CHANGED" not in gap_codes(build(mini))


@pytest.mark.verifies("GC-17")
def test_an_unchanged_basis_passes(mini):
    _lock(mini)
    assert _changed(mini) is None


@pytest.mark.verifies("GC-17")
@pytest.mark.parametrize("old, new, expect", [
    ("The brake shall saturate at 1.0.", "The brake shall saturate at 2.0.", "REQ-2 changed (STATEMENT)"),
    ("stop / * / distance <= 10", "stop / * / distance <= 1000", "REQ-1 changed (ACCEPTANCE)"),
    ("VERIFICATION: Test\nTITLE: Brake command", "VERIFICATION: Inspection\nTITLE: Brake command",
     "REQ-2 changed (METHODS)"),
    ("  VALUE: HAZ-1\n  ROLE: Mitigates\n", "  VALUE: HAZ-2\n  ROLE: Mitigates\n", "REQ-1 changed (MITIGATES)"),
])
def test_weakening_a_rule_fails_the_gate_and_names_the_field(mini, old, new, expect):
    _lock(mini)
    _edit(mini, old, new)
    g = _changed(mini)
    assert g.severity == "high" and expect in g.message and "groundcase lock" in g.message


@pytest.mark.verifies("GC-17")
def test_deleting_a_requirement_fails_the_gate(mini):
    _lock(mini)
    text = _sdoc(mini).read_text()
    start = text.index("[REQUIREMENT]\nUID: REQ-3")
    end = text.index("[REQUIREMENT]", start + 1)
    _sdoc(mini).write_text(text[:start] + text[end:])
    assert "REQ-3 removed" in _changed(mini).message


@pytest.mark.verifies("GC-17")
def test_a_changed_basis_file_fails_the_gate(mini):
    toml = mini.dir / "groundcase.toml"
    toml.write_text(toml.read_text() + '\n[basis]\npaths = ["sim.py"]\n')
    case = load_case(mini.dir)
    _lock(case)
    (case.system_root / "sim.py").write_text((case.system_root / "sim.py").read_text() + "\n# kinder\n")
    assert "sim.py changed" in _changed(case).message


@pytest.mark.verifies("GC-17")
def test_changing_the_case_configuration_fails_the_gate(mini):
    _lock(mini)
    toml = mini.dir / "groundcase.toml"
    toml.write_text(toml.read_text().replace("-m pytest -q", "-c 'print(1)'"))
    assert "groundcase.toml changed" in _changed(load_case(mini.dir)).message


def test_whitespace_and_moving_items_do_not_change_the_basis(mini):
    _lock(mini)
    _edit(mini, "The brake shall saturate at 1.0.", "The brake   shall\nsaturate at 1.0.")
    moved = _sdoc(mini).read_text()                     # move REQ-3 to the end of the file
    block = moved[moved.index("[REQUIREMENT]\nUID: REQ-3"):]
    block = block[:block.index("[REQUIREMENT]", 1)]
    _sdoc(mini).write_text(moved.replace(block, "") + "\n" + block)
    assert _changed(mini) is None


@pytest.mark.verifies("GC-17")
def test_locking_again_accepts_the_reviewed_change(mini):
    _lock(mini)
    _edit(mini, "The brake shall saturate at 1.0.", "The brake shall saturate at 0.9.")
    assert _changed(mini) is not None
    _lock(mini)
    assert _changed(mini) is None


@pytest.mark.verifies("GC-7")
def test_the_basis_cannot_be_locked_without_a_terminal(mini):
    r = subprocess.run([sys.executable, "-m", "groundcase.cli", "--case", str(mini.dir), "lock"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    assert r.returncode == 2 and "interactive terminal" in r.stderr
    assert not (mini.dir / basis.LOCK_NAME).exists()


@pytest.mark.verifies("GC-17")
def test_the_ci_gate_fails_on_a_changed_basis(mini):
    _lock(mini)
    _edit(mini, "The brake shall saturate at 1.0.", "The brake shall saturate at 5.0.")
    r = subprocess.run([sys.executable, "-m", "groundcase.cli", "--case", str(mini.dir), "trace",
                        "--fail-on", "high"], capture_output=True, text=True)
    assert r.returncode == 1 and "BASIS_CHANGED" in r.stdout
