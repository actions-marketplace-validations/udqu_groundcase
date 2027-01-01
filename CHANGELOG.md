# Changelog

## 0.2.0: what the evidence rests on

**Assumptions.** Write down what evidence rests on (a floor's friction, how fast the brakes
act) as `[ASSUMPTION]` items, bound to the files that embody them (`BOUND_TO`), and link
requirements to them with `ROLE: Assumes`. An assumption nobody has validated is a gap
(`UNVALIDATED_ASSUMPTION`) naming what rests on it; it can be validated like a requirement.
Evidence goes stale when an assumption it rests on is reworded or its bound files change, and
the report names the assumption. The safety-case view draws assumptions.

**Locked basis.** `groundcase lock` fingerprints the rules (every field of every requirement,
hazard and assumption, `groundcase.toml`, and files under `[basis] paths`). Any later
difference is a high `BASIS_CHANGED` gap naming what changed, so a gate cannot be passed by
quietly weakening the rules. Terminal only, like `decide`.

**Groundcase assesses itself.** `assurance/` holds Groundcase's own hazards and requirements,
linked to its test suite, and a CI job gates every push on them.

**Fixes found by assessing Groundcase with itself**
- A changed `conftest.py` (shared test fixtures) now makes the evidence of the tests using it stale.
- A case inside the repository it assesses no longer counts its own output as changes to the system.
- Evidence records made within the same second keep their order.
- A command that cannot start cleans up and says what to check.

**Also:** `[system] test_support` declares files every test depends on; `groundcase record`
can validate assumptions; the tutorial gains chapter 13, "What the evidence rests on".

**Upgrading:** to use assumptions in an existing case, update its grammar with
`groundcase grammar requirements` (from the case folder).

## 0.1.0

First public release.
