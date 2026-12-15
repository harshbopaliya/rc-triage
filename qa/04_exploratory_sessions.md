# 4. Exploratory testing: charters and session notes

Session-based test management: one charter per session, time-boxed, notes taken while testing.
Build: **RC1** (`RC=1`). I drove the app over HTTP with a probe script, since there's no
interactive browser in this environment; the probe output is saved as evidence. For S-4 I
also used Playwright locators. The raw output of every probe quoted below is in
`evidence/exploratory_probe_rc1.txt` and `evidence/unseeded_findings_fixed_build.txt`.

Bug IDs refer to `defects/`. Seeded IDs (Dnn) are used so this file can be checked against the
answer key. In a real triage they would be tracker numbers.

---

## S-1: Double submit and resubmission

**Charter:** Explore the booking submission *with repeated and interrupted requests* to discover
whether a customer can end up with duplicate or partial bookings (AC-4.8, risk R-4).
**Time box:** 45 min. **Areas:** booking POST, receipt redirect, ticket counts.

**Notes**
- Loaded the booking form once and posted the same form (same hidden `form_token`) twice: the
  first POST got `SP100001`, the second `SP100002`. Both had the same total, $56.25. The order history
  shows 2 orders, and event 5's `sold` went from 0 to 4. **Bug -> D06.**
- The form carries a `form_token`, so the developer clearly *intended* idempotency, but the server
  never checks it.
- Browser side: two `requestSubmit()` calls in Chromium did **not** reproduce it, because the
  browser cancels the first navigation. Two `fetch` POSTs of the same `FormData` did. Real-world
  triggers would be a double click on a slow connection, the "resubmit form?" refresh, or a flaky
  mobile retry.
- Follow-up idea, not done: two *different* customers racing for the last ticket. Not
  in the spec (testability gap in 01 §1.3).

**Outcome:** 1 bug (D06, High). Regression checks added: `XR03` (HTTP), `E2E_4` (browser).

---

## S-2: Money and time sweep

**Charter:** Explore pricing, refunds and times *with odd prices, combined discounts and
summer dates* to discover cases where the screen disagrees with a hand calculation.
**Time box:** 60 min. Mostly re-confirmed what the designed suite had already flagged, from a
user's eye view.

**Notes**
- $13.99 x 1: fee shows **$1.74**. By hand, 12.5% x 13.99 = 1.74875, which is $1.75 half-up (P-8). Off by
  one cent *down* on every odd-cent fee, so the business loses money and the error is systematic. -> D02.
- $25 x 6 + SAVE10: discount **-$37.50** = $15 + $22.50. The two discounts were added, but P-4 says the
  single largest applies. -> D13.
- Summer Symphony (New York, July) shows **"6:30 PM EST"**. The real start is 7:30 PM EDT, so a
  customer would arrive an hour early. Winter events and Phoenix (no DST) are correct, so it's DST-only. -> D03.
- Sort by price, page 1: `$100.00, $110.00, $120.00, $13.99, $15.00 ...`. That's a text sort. -> D10.
- Capacity-3 event, quantity 5: **booked**, and remaining is now **-2**. -> D15.
- Quantity 8: rejected "from 1 to 8", although the message itself says 8 is allowed. -> D01.
- Refund preview on a $13.99 booking 42 days out: **$15.73**, which is the full total including
  the fee. The policy says the fee is non-refundable. -> D09.
- Order history with 14 orders: page 1 ends `SP100010`, page 2 *starts* with `SP100010`. -> D11.

**Outcome:** no new bugs beyond what the designed suite caught (D01, D02, D03, D09, D10, D11, D13, D15).
That is useful in itself: it means the formal designs were aimed at the right risks.

---

## S-3: Hostile and malformed input

**Charter:** Explore every free-text field and URL parameter *with injection payloads and
malformed values* to discover security and error-handling failures (NF-2, NF-3, R-2, R-3, R-8).
**Time box:** 60 min.

**Notes**
- Attendee name `<img src=x onerror="alert(document.cookie)">`: the receipt contains the tag
  **unescaped** (raw HTML in the span). Stored XSS. The session cookie is `HttpOnly`, which
  limits cookie theft, but the script still runs with the victim's session. -> D04.
- Search box `<script>alert(1)</script>`: escaped (`&lt;script&gt;`). Search is fine.
- `GET /events?page=abc` and `/orders?page=x`: **HTTP 500 with a full Python traceback**,
  including file paths and source lines ("ValueError: invalid literal for int()"). -> D08.
- `?page=0`: quietly shows page 1. Acceptable.
- Second account, `GET /orders/3` (an order belonging to account 1): **200, full receipt**:
  reference, event, total, and the attendee name. Combined with D04, user 2's browser ran user
  1's XSS payload. `POST /orders/3/cancel` *is* refused, so only the read path is missing the
  check. -> D05.
- Customer `POST /admin/events/3/cancel`: 403. Good.
- **Not seeded, real:** `GET /events/abc` and `/orders/abc` return **raw JSON**
  `{"detail":[{"type":"int_parsing","loc":["path","event_id"],...}]}`. That's a framework error
  format with internal parameter names, served as `application/json` in an HTML app. Present in the
  fixed build too. -> **U-01**.
- **Not seeded, real:** `GET /events/9999` and `/orders/9999` (and someone else's order on the
  fixed build) return **HTTP 400**. It should be 404. Monitoring would count these as client
  errors of the wrong kind, and crawlers will retry them. -> **U-02**.
- Noted, not a bug against the spec: no CSRF tokens on cancel, logout or admin cancel.
  `SameSite=Lax` cookies mitigate cross-site POSTs in modern browsers. Raised as a gap (01 §1.3).

**Outcome:** 5 bugs (D04, D05, D08, U-01, U-02). Regression checks added: `XR01`, `XR02`, `XR04`.
D05 was *also* caught by the designed access-control check AC-02.

---

## S-4: First-time customer, keyboard and screen-reader eyes

**Charter:** Explore the booking journey *as a first-time customer using assistive technology*
to discover copy and accessibility problems (NF-1, R-11, R-12). **Time box:** 30 min.

**Notes**
- Booking page inputs: `#attendee` has a label. **`#quantity` and `#promo` have none**, only
  placeholders ("Tickets (1-8)", "Promo code"), which disappear on typing and aren't reliably
  announced. Playwright `get_by_label("Number of tickets")` finds nothing. -> D07. This was also caught by
  the designed NF1-01 check.
- Heading on the booking page: **"Cancelation polcy"**. Confirmation banner: **"Your booking is
  confirmd!"** -> D12.
- The sign-up, login and search forms are all labelled. Errors use `role="alert"`, and the
  confirmation uses `role="status"`. Good.
- Not tested: colour contrast, focus order, zoom to 400%. Out of scope for this RC (test plan §2.1).

**Outcome:** 2 bugs (D07, D12). No regression check for D12: copy is better caught by a
review or a spell-check step in CI than by asserting known misspellings are absent.

---

## Session summary

| Session | Time | Bugs | New (not already caught by automation) |
|---|---|---|---|
| S-1 | 45 min | D06 | D06 |
| S-2 | 60 min | 8 re-confirmed | none |
| S-3 | 60 min | D04, D05, D08, U-01, U-02 | D04, D08, U-01, U-02 |
| S-4 | 30 min | D07, D12 | D12 |
