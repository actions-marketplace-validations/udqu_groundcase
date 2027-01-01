"""Assumptions: explicit items that requirements rest on, bound to code, and validated or not."""
import pytest

from conftest import commit_all, gap_codes, status
from groundcase import evidence
from groundcase.config import load_case
from groundcase.trace import build

ASSUMPTION = """
[ASSUMPTION]
UID: AS-1
TITLE: Brake saturation limit
STATEMENT: >>>
The actuator cannot deliver more than 1.0.
<<<
{verification}BOUND_TO: >>>
sim.py
<<<
"""
ASSUMES = "- TYPE: Parent\n  VALUE: REQ-1\n"


def _sdoc(case):
    return case.dir / "requirements" / "mini.sdoc"


def _add_assumption(case, verification="", link=True):
    """AS-1 (bound to sim.py), and REQ-2 resting on it."""
    text = _sdoc(case).read_text()
    text += ASSUMPTION.format(verification=verification)
    if link:
        assert ASSUMES in text
        text = text.replace(ASSUMES, ASSUMES + "- TYPE: Parent\n  VALUE: AS-1\n  ROLE: Assumes\n", 1)
    _sdoc(case).write_text(text)


def _gap(tr, code, subject):
    return next(g for g in tr.gaps if g.code == code and g.subject == subject)


@pytest.mark.verifies("GC-16")
def test_an_unvalidated_assumption_is_a_gap_naming_what_rests_on_it(mini):
    _add_assumption(mini)
    tr = build(mini)
    assert status(tr, "AS-1") == "assumed"
    g = _gap(tr, "UNVALIDATED_ASSUMPTION", "AS-1")
    assert g.severity == "medium" and "REQ-2" in g.message   # REQ-2 traces to a hazard
    assert tr.summary()["assumptions"] == 1 and tr.summary()["requirements"] == 4


@pytest.mark.verifies("GC-16")
def test_an_assumption_nothing_rests_on_is_not_a_gap(mini):
    _add_assumption(mini, link=False)
    assert "UNVALIDATED_ASSUMPTION" not in gap_codes(build(mini))


@pytest.mark.verifies("GC-15")
def test_changing_the_code_an_assumption_is_bound_to_makes_dependent_evidence_stale(mini):
    _add_assumption(mini)
    evidence.run_tests(mini)
    assert status(build(mini), "REQ-2") == "verified"
    (mini.system_root / "sim.py").write_text((mini.system_root / "sim.py").read_text() + "\n# changed\n")
    commit_all(mini.system_root)
    tr = build(mini)
    assert status(tr, "REQ-2") == "weak"
    assert "sim.py (bound to AS-1)" in _gap(tr, "STALE_EVIDENCE", "REQ-2").message


@pytest.mark.verifies("GC-15")
def test_without_the_assumption_the_same_change_does_not_touch_the_tests(mini):
    _add_assumption(mini, link=False)
    evidence.run_tests(mini)
    (mini.system_root / "sim.py").write_text((mini.system_root / "sim.py").read_text() + "\n# changed\n")
    commit_all(mini.system_root)
    assert status(build(mini), "REQ-2") == "verified"


@pytest.mark.verifies("GC-15")
def test_rewording_an_assumption_makes_dependent_evidence_stale(mini):
    _add_assumption(mini)
    evidence.run_tests(mini)
    _sdoc(mini).write_text(_sdoc(mini).read_text().replace("cannot deliver more than 1.0", "cannot deliver more than 0.8"))
    tr = build(mini)
    assert "assumption AS-1 was reworded" in _gap(tr, "STALE_EVIDENCE", "REQ-2").message


def test_evidence_from_before_wording_hashes_were_recorded_still_works(mini):
    _add_assumption(mini)
    rec = evidence.run_tests(mini)
    import json
    doc = json.loads(rec.read_text())
    del doc["items_sha256"]
    rec.write_text(json.dumps(doc))
    assert status(build(mini), "REQ-2") == "verified"


@pytest.mark.verifies("GC-16")
def test_a_validated_assumption_closes_the_gap(mini, tmp_path):
    _add_assumption(mini, verification="VERIFICATION: Inspection\n")
    assert status(build(mini), "AS-1") == "manual"
    report = tmp_path / "r.md"
    report.write_text("Actuator datasheet: 1.0 maximum.\n")
    statement = "The actuator cannot deliver more than 1.0."
    evidence.record_manual(mini, "AS-1", statement, "Inspection", "pass", [report], "datasheet", "n", "r")
    tr = build(mini)
    assert status(tr, "AS-1") == "verified"
    assert "UNVALIDATED_ASSUMPTION" not in gap_codes(tr)


@pytest.mark.verifies("GC-16")
def test_an_assumption_whose_validation_failed_is_still_a_gap(mini, tmp_path):
    _add_assumption(mini, verification="VERIFICATION: Inspection\n")
    report = tmp_path / "r.md"
    report.write_text("Datasheet says 1.2.\n")
    evidence.record_manual(mini, "AS-1", "The actuator cannot deliver more than 1.0.", "Inspection",
                           "fail", [report], "datasheet says 1.2", "n", "r")
    tr = build(mini)
    assert status(tr, "AS-1") == "failing"
    assert "its evidence is failing" in _gap(tr, "UNVALIDATED_ASSUMPTION", "AS-1").message


@pytest.mark.verifies("GC-8")
def test_a_bound_file_that_does_not_exist_is_a_broken_link(mini):
    _add_assumption(mini)
    _sdoc(mini).write_text(_sdoc(mini).read_text().replace("sim.py\n<<<", "nosuch.py\n<<<"))
    assert "BOUND_TO names nosuch.py" in _gap(build(mini), "BROKEN_LINK", "AS-1").message


@pytest.mark.parametrize("edit, expect", [
    # an assumption linked as a plain parent
    (lambda t: t.replace(ASSUMES, ASSUMES + "- TYPE: Parent\n  VALUE: AS-1\n", 1), "ROLE: Assumes, not as a parent"),
    # Assumes pointing at a requirement
    (lambda t: t.replace(ASSUMES, ASSUMES + "- TYPE: Parent\n  VALUE: REQ-4\n  ROLE: Assumes\n", 1), "links only to assumptions"),
])
@pytest.mark.verifies("GC-8")
def test_wrong_relation_roles_are_flagged(mini, edit, expect):
    _add_assumption(mini, link=False)
    _sdoc(mini).write_text(edit(_sdoc(mini).read_text()))
    assert expect in _gap(build(mini), "WRONG_RELATION", "REQ-2").message


@pytest.mark.verifies("GC-1")
def test_test_support_files_are_a_dependency_of_every_test(mini):
    (mini.system_root / "helpers.py").write_text("X = 1\n")
    commit_all(mini.system_root)
    toml = mini.dir / "groundcase.toml"
    toml.write_text(toml.read_text().replace('name = "mini"\n', 'name = "mini"\ntest_support = ["helpers.py"]\n'))
    case = load_case(mini.dir)
    evidence.run_tests(case)
    (case.system_root / "helpers.py").write_text("X = 2\n")
    commit_all(case.system_root)
    assert "helpers.py" in _gap(build(case), "STALE_EVIDENCE", "REQ-2").message
