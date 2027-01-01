# Roadmap: 0.2 to 0.4

Status: agreed 2027-01-01. Replaces the earlier agent-loop note; its analysis of how a coding
agent games the signal is kept below, because it is the reason for this plan.

## Direction

Groundcase becomes the signal a coding agent works against: an agent writes code and tests
until the gate passes, and a person decides. To be worth anything, that signal must be hard to
game and the agents involved must be auditable and measured.

We considered, and for now set aside, generalizing Groundcase first into a domain-neutral
claims-and-evidence platform. The reasons: Groundcase's value is its deterministic evaluators,
not the graph; a general model designed before a second real domain is guesswork; and the
agent loop, as an adversary, teaches faster than a design document. We generalize when two
real cases show how. Step 1 is the first such test.

Rules for every step:

- It ships something complete: code, tests, and a tutorial or docs update.
- New mechanisms (dependencies, staleness, execution records) work on any item, not only
  requirements, so generalizing later stays cheap.
- It is proven on stopbot against a known answer.

## Why the loop needs more than a gate

Under pressure an agent takes the cheapest route to zero gaps:

| Cheap route | Counter | Step |
|---|---|---|
| Fake or edit evidence | Evidence is produced by Groundcase, hashed and pinned; agents can't write `evidence/` | built in 0.1 |
| Weaken a requirement or criterion | A locked basis the gate checks | 3 |
| Make the simulator easier | The simulator is part of the locked basis | 3 |
| Pass on a simulator that is too optimistic | Assumptions are explicit items; unvalidated ones are visible gaps | 2 |
| Tests that link but check nothing | Mutation check; a reviewer agent | 7, 8 |
| A reviewer that misses things | Benchmark the reviewer before relying on it | 6 |
| A reviewer that cites what it never read | Execution records observed by the server | 4, 5 |
| Approve its own work | Decisions and inspections are human-only | built in 0.1 |

The stopbot tutorial showed the simulator row is real: SR-4 is verified only because the
simulator applies brake commands instantly (tutorial chapter 12).

## Steps

### 1. Groundcase's own case (about 1 day)

A `case/` folder with Groundcase's own requirements (for example: evidence goes stale when its
implementation changes; decisions are refused without a terminal), linked to its existing tests
with `verifies` markers; the Groundcase Action gates Groundcase's CI.
**Done:** the case traces green in CI, plus a short note of everything that did not fit the
model naturally. That note informs every later step.

### 2. Assumptions and dependency staleness (done 2027-01-01)

- `ASSUMPTION` items (statement, rationale, optional verification), bound to the files that
  embody them (`BOUND_TO`). Status `assumed` until validated by any verification method.
- Requirements declare what they rest on: `ROLE: Assumes`.
- Evidence records the wording hash of every item. Evidence for a requirement goes stale when
  an assumption it rests on is reworded or its bound files change; the message names the
  assumption.
- `UNVALIDATED_ASSUMPTION`: requirements rest on an assumption that is not verified (medium
  when safety-related, else low).
- `[system] test_support`: files every test depends on, beyond its own file, its `conftest.py`
  and its requirement's code.
- The safety-case view draws assumptions; tutorial chapter 13 tells the story on stopbot.

Departures from the plan, and why:

- **Bindings are by file, not by symbol** (`stopbot/sim.py`, not `sim.py::FLOORS`): this works
  for any language and errs towards flagging too much rather than too little.
- **A parent requirement's rewording does not make its children's evidence stale.** A child's
  test still shows what the child says; what a parent's change questions is the derivation,
  which is a review question, not a re-run.
- **Shared test code is declared (`test_support`), not inferred from imports**, for the same
  language-neutral reason. pytest's `conftest.py` files are found automatically.

**Done, as built:** stopbot declares AS-1 (wet floor friction) and AS-2 (brakes act within one
step); both are safety-related gaps naming SR-1 and SR-4. Editing `sim.py` flags SR-1's tests
(through the binding) and every campaign result (campaigns depend on all sources), but not
SR-3's test, whose simulator use only `test_support` can declare. Measuring the floor and
recording the inspection validates AS-1; AS-2 stays the honest open gap.

### 3. Locked basis (done 2027-01-01)

`groundcase lock` writes `groundcase.lock`: a fingerprint of the requirements, assumptions and
any `[basis] paths` (such as the simulator). `trace --fail-on ...` also fails when the basis
differs from the lock, naming what changed. The lock is a reviewable file in version control.
The Action gains a matching input.
**Done, as built:** `groundcase lock` (terminal only, denied to agents) fingerprints every field
of every requirement, hazard and assumption, `groundcase.toml` and the `[basis] paths` files;
the trace reports `BASIS_CHANGED` naming each difference ("SR-1 changed (ACCEPTANCE)",
"stopbot/sim.py changed", "REQ-3 removed"). No separate Action input was needed: the gap is
high, so the existing `fail-on` catches it. Whitespace and moving items don't count.

### 4. MCP server with roles (about 3 days)

Groundcase's operations as MCP tools (trace, show, verify, campaign run, submit and validate
findings). Each role sees only its tools: *reviewer* reads and submits findings; *builder* also
runs verify and campaigns. No role can record inspections or decisions: those tools do not exist
on the server. `groundcase roles init <role>` also writes matching Claude Code file permissions.
**Limit, stated in the docs:** the server enforces Groundcase operations; file-system limits come
from the agent's environment (permission settings, container mounts).
**Done:** a reviewer agent on stopbot cannot run `verify`, and the attempt is logged.

### 5. Agent execution records (about 2 days)

The server logs each agent run: role, model, skill name and file hash, every tool call with
result hashes, and the trace state it started from. Findings reference their run; the validator
checks the skill hash; a finding goes stale when the evidence it reviewed changed; assessments
include the runs.
**Done:** a review of stopbot has a log showing what the agent examined, and its findings go
stale after a code change.

### 6. The stopbot benchmark (about 3 days)

A ground-truth file of stopbot's known defects (the weak SR-2 test, the floor assumption, the
unenforced SR-5, the simulator's missing delay), a scorer (recall; precision, with unmatched
findings flagged for human labelling; citation accuracy), negative variants where a defect is
fixed and reporting it counts against the agent, and `groundcase bench` to run a skill several
times headless and tabulate.
**Resources:** about 10 to 20 headless agent runs per benchmark. **Tell the owner before running
it**, so they can set their plan's resources aside for it.
**Done:** a scored table for the three skills over at least three runs each.

### 7. Mutation check (about 4 days)

`groundcase mutate` applies small faults to each requirement's `IMPLEMENTED_IN` code (flipped
comparisons, changed constants, removed branches), re-runs its linked tests, and reports
`TESTS_DID_NOT_NOTICE` with the surviving mutant. Python only at first; a marker excludes code
where a mutation changes nothing.
**Done:** on stopbot it finds the weak SR-2 test independently: breaking stop-on-fault leaves
that test passing.

### 8. The loop (about 3 days)

High-severity reviewer findings can block the gate; a `build-to-requirements` skill runs the
loop; a stopbot demo removes the SR-5 speed cap and a builder agent, under its role and the
locked basis, returns the gate to green, challenged by a reviewer agent, confirmed by the
mutation check, then inspected and decided by a person.
**Done:** the demo runs from a script; a new tutorial chapter walks through it.

## Releases

| Release | Steps | Theme |
|---|---|---|
| 0.2 | 1 to 3 | What the evidence rests on |
| 0.3 | 4 to 6 | Agents you can audit and measure |
| 0.4 | 7 to 8 | The loop |

## Deferred

A general-purpose claims graph, a REST API, a web explorer, a plugin system, further domain
packs, signed assessments beyond hashes, and evidence-independence analysis. We revisit these
when a second real case, or a user, needs them.
