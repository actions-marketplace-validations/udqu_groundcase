# Groundcase's own case

Groundcase, assessed by Groundcase: its requirements, linked to its own test suite, gating its
own CI (the `assurance` job in `.github/workflows/ci.yml`).

```bash
cd assurance
groundcase verify          # run Groundcase's tests as evidence (about a minute)
groundcase trace
```

Its hazards are the ways Groundcase could mislead its user into **false assurance**: outdated
evidence reported as current, altered records accepted, unfounded agent claims accepted, human
authority bypassed, or a hole in the evidence passing silently. Each system requirement
mitigates one of them. GC-13 is verified by a test and by an inspection a person records with
`groundcase record GC-13 --file <report>`; the inspection goes stale whenever the README
changes, and has to be recorded again.

Test-run evidence is not committed (CI regenerates it on every run); inspection records are.

## What this case taught us (roadmap step 1, 2027-01-01)

This case exists to test whether Groundcase's model fits a system that isn't a robot.

**What fit without change:** hazards, requirements, `verifies` markers, `init`, `verify` and the
trace. Framing a software tool's hazards as "ways it could mislead" was natural, and 13 of 14
requirements verified on the first run. Linking the tests exposed a missing requirement
(GC-14: failures fail the requirement): three tests checked it, but nothing claimed it.

**Fixed while building the case:**

1. *A case inside its own system counted its output as system changes.* Evidence, the cache
   and assessments in `assurance/` appeared as uncommitted system files. Git status and change
   detection now leave the case folder out.
2. *Shared test fixtures were not a dependency of test evidence.* Changing `tests/conftest.py`,
   which nearly every test uses, left evidence counted as current. Test evidence now depends on
   the `conftest.py` files pytest loads for each linked test. This was a real instance of
   GC-HZ-1, found by assessing Groundcase with itself.
3. *A command that couldn't start left an orphan raw folder* and a bare `[Errno 2]`. It now
   cleans up and says which command failed and what to check.
4. *The Action's default Python hides test dependencies* when `verify` is on. Documented:
   set `python-version: ""` and install dependencies in earlier steps.

**Did not fit, for later steps:**

- **Dependencies beyond conftest.** A test's evidence still doesn't depend on helper modules it
  imports, or on data files it reads. This is the general form of fix 2, and belongs to
  step 2 (dependency staleness).
- **Disposable versus durable evidence.** Test runs are regenerated; inspections are not. The
  case separates them with `.gitignore` patterns; `init` could offer this, or evidence could
  carry a retention class.
- **Vocabulary.** The severity scale (Catastrophic, Hazardous, Major, Minor) and the "Safety"
  column come from safety engineering. They worked here, but for a software tool they mean
  "assurance-critical". A domain pack could name them.
- **Whole-file bindings make inspections of large documents churn.** GC-13's inspection names
  `README.md`; adding an unrelated README section (assumptions, in step 2) made it stale, and
  it had to be recorded again. Correct, but costly for a file that changes often. Binding to a
  part of a file would fix it, at the price of language-specific anchors; for now, keep
  inspected statements in files that rarely change.
  GC-13 is now verified by **Test and Inspection**: the test guards the wording on every push;
  the inspection, re-recorded after README changes, judges whether the README as a whole still
  says what GC-13 requires (a test cannot notice a misleading sentence added elsewhere).
- **IMPLEMENTED_IN is coarse for cross-cutting behaviour.** GC-1 (staleness) lives in
  `trace.py` and `git.py` but also depends on `config.py`; listing every file makes most
  changes stale everything, listing too few misses some. Step 2's explicit dependencies may be
  a better place to say this.
