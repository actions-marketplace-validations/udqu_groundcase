"""GC-13: Groundcase never claims to certify. These tests guard the wording; a person's
recorded inspection judges the meaning (a new sentence elsewhere could still mislead)."""
import json
from pathlib import Path

import pytest

from groundcase import assess
from groundcase.trace import build

README = Path(__file__).resolve().parents[1] / "README.md"


@pytest.mark.verifies("GC-13")
def test_the_readme_says_groundcase_does_not_certify():
    text = " ".join(README.read_text().split())
    assert "Groundcase and its agents prepare evidence and find gaps." in text
    assert "They never certify, approve or release anything." in text


@pytest.mark.verifies("GC-13")
def test_every_assessment_carries_the_disclaimer(mini):
    assert "not a certification, a safety approval or a release authorisation" in assess.DISCLAIMER
    p = assess.create(mini, build(mini), [], "t", [])
    assert json.loads(p.read_text())["disclaimer"] == assess.DISCLAIMER
    assert assess.DISCLAIMER in p.with_suffix(".md").read_text()
