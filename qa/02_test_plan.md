# 2. Risk-based test plan: Stagepass 1.4 RC1

**Situation:** RC1 handed to QA on Tuesday, release on Friday. One tester, three days.
That isn't enough to test everything to the same depth, so effort follows risk.

## 2.1 Scope

| In scope | Out of scope (and why) |
|---|---|
| Accounts: sign-up, login, logout, access control | Password reset (not in 1.4) |
| Search, filters, sort, pagination, time display | Performance and load (NF-4 has no target load, see A-10) |
| Booking: validation, pricing, promos, capacity, sales window | Payment provider (the RC has no card capture; totals only) |
| Order history, receipts, cancellation, refunds | Email notifications (not built) |
| Organiser event cancellation | Mobile apps; browsers other than Chromium (see Limits) |
| NF-1 accessibility (labels), NF-2 error handling, NF-3 injection | Full WCAG audit (only 1.3.1 and 4.1.2 for form inputs) |

## 2.2 Risks ranked by likelihood x impact

Likelihood and impact are scored 1-5. Likelihood is judged from complexity and how much logic
the spec leaves to the developer. Impact is judged by money, security, legal exposure, and how
many users are affected.

| # | Risk | L | I | Score | Test response |
|---|---|---|---|---|---|
| R-1 | Customer charged or refunded the wrong amount (pricing rounding, discount rules, refund tiers) | 4 | 5 | **20** | Decision table (refunds), EP + BVA (pricing), exact-cent assertions. Automated. |
| R-2 | One customer sees another customer's orders or personal data | 3 | 5 | **15** | Two-user authorization tests on every order URL. Automated. |
| R-3 | Script injection via free-text fields (attendee name, search) | 3 | 5 | **15** | Exploratory session S-3 (injection payloads), then a regression check. |
| R-4 | Overselling capacity / duplicate bookings | 3 | 5 | **15** | BVA on remaining tickets; exploratory double-submit (S-1). |
| R-5 | Booking allowed outside the sales window, or a cancellation allowed or blocked at the wrong time | 3 | 4 | **12** | BVA on time boundaries with a frozen clock. State-transition tests. Automated. |
| R-6 | Wrong event time shown (timezone, DST) and customers arrive at the wrong time | 3 | 4 | **12** | EP over timezones x DST/standard, plus Phoenix (no DST). Automated. |
| R-7 | Input validation boundaries (quantity, name length) | 4 | 3 | **12** | BVA. Automated. |
| R-8 | Technical details leaked in errors | 2 | 4 | 8 | Exploratory S-3 (malformed parameters). |
| R-9 | Per-customer ticket limit bypassed via multiple bookings (A-1) | 3 | 2 | 6 | Not tested as a defect until Q2 is answered. Accepted risk. |
| R-10 | Search/sort/pagination wrong (missing or duplicated items) | 3 | 2 | 6 | Coverage check "every event on exactly one page". Automated. |
| R-11 | Accessibility gaps block screen-reader users from booking | 3 | 3 | 9 | Label check on every form + Playwright `get_by_label`. Exploratory S-4. |
| R-12 | Cosmetic and copy errors | 4 | 1 | 4 | Exploratory S-4 only. |

**Allocation:** about 60% of the time on R-1 to R-6, which are automated plus one exploratory
session each where the formal techniques are weak (injection, double submit). About 25% on
R-7, R-10 and R-11. About 15% on everything else, including exploratory sweeps for R-12.

## 2.3 Approach

1. **Black-box first.** Test design (`03_test_design.md`) is derived from the requirements and from
   the analysis in `01`. I did not read the code to design tests. (Caveat: I also wrote the app and seeded
   the defects. See "Honesty" in the README.)
2. **Automate the formal designs.** Every row in the BVA, EP, decision-table and state-transition
   tables maps to a pytest check (HTTP level, `TestClient`, frozen clock). Playwright covers 4
   end-to-end journeys in a real browser.
3. **Then explore.** Four time-boxed charters (`04_exploratory_sessions.md`) target what the formal
   designs are weak at: security probing, concurrency/double submit, copy and accessibility,
   error handling.
4. **Regression.** Each exploratory finding gets an automated check where one is cheap. These are
   marked `@pytest.mark.exploratory_regression`, so the matrix can separate "found by design" from
   "found by exploring".

## 2.4 Environments

- App: `uvicorn rcapp.app:app` with `RC=1` (the release candidate as delivered) on Windows 11, Python 3.12.
- Browser: Playwright Chromium (headless shell 1255).
- Clock: automated tests freeze the server clock (`app.state.clock`) to hit time boundaries exactly.
  Exploratory sessions use the real clock, with events in 2027.
- Data: seeded catalogue of 26 events in 5 cities and 4 US timezones (one without DST). Fresh store per test.

## 2.5 Entry criteria (met Tuesday 10:00)

- RC1 build deploys and `/healthz` returns `ok`.
- Requirements frozen ("Final for RC1"). Open questions are logged, but they don't block testing.
- Seed data available. A test admin account exists.

## 2.6 Exit criteria (for a "Go")

- 100% of planned automated checks executed against RC1. Results recorded (`rc_run_results.md`).
- **No open Critical or High defects**, unless the PM explicitly accepts and records it.
- All R-1 and R-2 checks passing.
- C-1 (refund contradiction) resolved in writing by the PM.
- Medium defects have an owner and a fix version, or are accepted in the memo.

## 2.7 Severity and priority definitions

| Severity | Meaning |
|---|---|
| Critical | Security or privacy breach, money lost at scale, or data corruption. No workaround. |
| High | Core flow produces wrong results (money, bookings) or a large group can't complete it. |
| Medium | Wrong behaviour with a workaround or limited reach; compliance gap. |
| Low | Cosmetic; no functional impact. |

**Priority** is the business's call on *when to fix* (P1 = before release, P2 = hotfix within 1
week, P3 = backlog). It can differ from severity, and the defect reports give the rationale when it does.

## 2.8 Deliverables

`01_requirements_analysis.md`, this plan, `03_test_design.md`, `04_exploratory_sessions.md`,
`defects/*.md` (one report per defect), `rc_run_results.md` (automated run against RC1 and the
fixed build), `05_go_no_go.md`.
