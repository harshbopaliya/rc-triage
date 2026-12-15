# Triage a Release Candidate

*Step into a QA role three days before a release.*

**Stagepass 1.4 RC1** is a server-rendered ticket-booking web app (FastAPI + Jinja2). It has
accounts, search, a booking form with promo codes and fees, venue-local times, cancellation with a
refund policy, order history and organiser cancellation. It ships with a PM's spec and **15 seeded
defects**. The job: analyse the spec, plan by risk, design tests, explore, report defects, and
make a release call.

```
docs/requirements.md        the PM's spec (user stories + acceptance criteria; 1 contradiction, ~11 ambiguities)
qa/01_requirements_analysis contradictions, ambiguities, questions for the PM, working assumptions
qa/02_test_plan             scope, risks ranked by likelihood x impact, entry/exit criteria, severity vs priority
qa/03_test_design           BVA, equivalence partitions, refund decision table, booking state transitions
qa/04_exploratory_sessions  4 chartered sessions with notes
qa/defects/                 17 defect reports (15 seeded + 2 I hadn't planted)
qa/rc_run_results.md        automated run: RC1 vs fixed build, defect-by-defect detection matrix (generated)
qa/05_go_no_go.md           release memo: NO-GO on RC1, conditions for RC2
docs/seeded_defects.md      the answer key
src/rcapp/                  the Stagepass app (FastAPI + Jinja2); defects.py holds the seeded-defect switches
tests/                      pytest suite: HTTP, browser (e2e) and exploratory regression checks
scripts/detection_matrix.py runs the suite per defect and writes qa/rc_run_results.md
```

## Results

Measured with `python scripts/detection_matrix.py`. It runs the full suite against the fixed build,
against RC1, and once per seeded defect with *only that defect* switched on, so each failure is
attributed to exactly one cause.

| Build | Checks (HTTP + Playwright) | Passed | Failed |
|---|---|---|---|
| fixed (`RC=0`, default) | 91 | **91** | 0 |
| RC1 (`RC=1`) | 91 | 58 | **33** |

How each of the 15 seeded defects was caught:

| Caught by | Count | Defects |
|---|---|---|
| **Designed suite** (84 checks from BVA, EP, decision table, state transitions, access control, NF-1 labels) | **11/15** | D01 qty 8 rejected, D02 fee rounding, D03 DST display, D05 IDOR, D07 unlabelled inputs, D09 refund rule, D10 price sort, D11 pagination, D13 discount stacking, D14 sales window, D15 oversell |
| **Exploratory sessions**, then automated (7 regression checks) | **3/15** | D04 stored XSS, D06 double submit, D08 stack trace |
| **Manual only** | **1/15** | D12 typos (better caught by copy review or a spell-check step than by a test) |

The final suite catches **14 of 15**. Exploratory session S-3 also found **2 real defects I hadn't
planted**: raw framework JSON for `/events/abc` (U-01), and 404s returned as 400 (U-02). Both are still
open in both builds and are reported in `qa/defects/`.

**Release call:** NO-GO for RC1. That means 2 Critical, 5 High and 5 Medium defects to fix before
release, 5 accepted for the first hotfix, and one *business* decision: the refund policy
contradicts itself, and only the PM can resolve that. Full memo: `qa/05_go_no_go.md`.

## What the QA work looks like

**Requirements analysis first.** The spec says "cancellations within 48 hours are not permitted"
(AC-6.2), and its own refund table says "< 48 h: 25% as account credit". That isn't a bug
engineering can fix, so it went to the memo as a decision for Product. Ambiguities such as "is T-2h
itself closed?" and "is 7 days 168 hours or calendar days?" became working assumptions. The
boundary tests sit on the unambiguous points on each side, and the exact-boundary cases are
labelled "assumed".

**Risk-ranked plan.** Money (pricing and refunds, score 20), cross-account data exposure (15),
injection (15) and overselling (15) got about 60% of the effort.

**Formal designs, then exploration.** Every row in the design tables is a named pytest check
(`grep -r BVA-Q-05 tests/`). The four exploratory charters targeted what formal techniques are
weak at: double submit, hostile input, copy and accessibility. Each finding became a regression
check marked `@pytest.mark.exploratory_regression`. That marker is how the matrix separates "found
by design" from "found by exploring".

**Exact money.** Pricing expectations are worked out by hand from the spec, half-up at each step.
For example: $13.99 x 1 gives a fee of 12.5% x 13.99 = 1.74875, so **$1.75**, total **$15.74**. The
decision-table booking uses a promo, so ticket amount, subtotal and total all differ, and a refund
computed from the wrong base can't pass by accident.

**Severity is not priority.** D07 (missing labels) is Medium severity but P1, because it's on the
purchase path, creates legal exposure and takes two lines to fix. D12 (typos) is Low severity, but
should ride along in RC2 because the build is being re-cut anyway. Each report states its reasoning.

## Design decisions

- **One codebase, switchable defects.** Each seeded defect is guarded by `defects.on("Dnn")`. `RC=1`
  turns them all on; `RC_BUGS=D04,D06` turns on a subset. That makes the "fixed build" real, not
  a second copy, and lets the matrix attribute every failing check to one defect.
- **Frozen server clock.** `create_app(clock=...)` lets tests stand exactly 168 h, 47 h 59 m or
  1 h 59 m before an event. Time-boundary rules can't be tested reliably any other way.
- **Black-box tests over HTTP.** Tests parse the HTML the user sees (BeautifulSoup on
  `data-testid` hooks); they don't call internal functions. The only white-box peeks are ticket
  counts (`store.events[id].sold`) where the UI doesn't expose them.
- **Playwright where a browser matters**: label lookup (`get_by_label`), the full journey, and double
  submission. Two `requestSubmit()` calls did *not* reproduce the double booking, because Chromium
  cancels the first navigation. Two `fetch` POSTs of the same form did. That's recorded in S-1.
- **Catalogue chosen for coverage.** It has prices that expose rounding ($13.99) and text sorting ($100 vs
  $13.99), a capacity-3 event for oversell boundaries, 4 US timezones plus Phoenix (no DST), and
  events on both sides of the March DST change.

## Run it

```bash
pip install -e ".[dev,e2e]"
python -m playwright install chromium      # optional: E2E checks are skipped without it

pytest                                     # fixed build: 91 checks, all pass
RC=1 pytest                                # release candidate: 33 expected failures (listed in qa/rc_run_results.md)
RC_BUGS=D06 pytest -m exploratory_regression   # one defect at a time
python scripts/detection_matrix.py         # regenerates qa/rc_run_results.md (17 suite runs; --workers sets parallelism, default 4)

RC=1 uvicorn rcapp.app:app                 # click around the RC at http://127.0.0.1:8000
```

Demo admin (for organiser cancellation): `admin@stagepass.test` / `admin-pass-123`. This is a test
credential seeded in `src/rcapp/store.py`.

## Honesty: this is not a blind exercise

I wrote the app, planted the defects and then tested it, so I knew the answers. That is the main
limit of this project, and no write-up removes it. What I did to keep the testing honest:

- The **test design was written from `docs/requirements.md` only**, technique by technique, and
  every check is traceable to a spec line. I didn't add checks aimed at a known defect without a
  spec basis.
- The **"designed" vs "exploratory" split is measured, not claimed.** The matrix runs each defect
  alone and reports which group of checks failed. The designed suite *did not* catch D04, D06 or D08,
  and D12 is caught by nothing, which I've left as-is rather than add a check after the fact.
- Exploration found **two defects I did not plant** (U-01, U-02), and three of my own *test* bugs
  (a UTC/EST mix-up in SR-04, a search term that matched two events, an over-specific status
  code). All three were fixed in the tests, not the app.
- Everything I observed in exploratory sessions is in `qa/evidence/` as raw probe output.

## Tests

- `pytest` is the gate for the fixed build (91 checks).
- The `e2e` marker covers browser tests. They are skipped when Playwright or Chromium is unavailable.
- The `exploratory_regression` marker covers checks added after exploratory sessions. Run them alone
  with `pytest -m exploratory_regression`.
- CI (`.github/workflows/ci.yml`) runs `ruff check src tests scripts`, then `pytest -q`, then
  `python scripts/detection_matrix.py --check`.

## License

MIT, as declared in `pyproject.toml`. The repository does not include a separate LICENSE file.

## Limits

- **No interactive browser session.** "Exploratory" sessions were driven by a probe script over
  HTTP plus Playwright locators, not a human clicking around, so things a person would notice
  visually (layout, contrast, focus order) are untested.
- **Small, synthetic product.** It has an in-memory store, a single process and no payments, so race
  conditions on the last ticket, persistence and payment-provider failures are out of scope (listed as
  accepted risks in the memo).
- **Chromium only**, desktop viewport.
- The detection numbers measure *my* suite against *my* seeded defects. They say the test design
  aims at the risks the spec names. They don't say what share of unknown defects it would find.
- U-01 and U-02 are left open in the fixed build on purpose: the fixed build only removes seeded defects.
