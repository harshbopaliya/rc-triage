# 1. Requirements analysis: Stagepass 1.4 RC1

Input: `docs/requirements.md` ("Final for RC1"). Read on day 1, before opening the app.
Goal: find what the spec doesn't say, or says twice in different ways, before designing tests
against it. Every item gets a question for the PM and the **working assumption** the tests use
until it is answered, so testing isn't blocked.

## 1.1 Contradiction (blocking for release sign-off)

**C-1. What happens when a customer cancels less than 48 hours before the event?**

| Source | Says |
|---|---|
| AC-6.2 (user story) | "Cancellations within 48 hours of the event are **not permitted**." |
| 5.1 refund table, row 3 | "Less than 48 hours: **25%** of the ticket amount, as account credit." |

Both can't be true. The two readings differ in money and in scope:
- The table implies an *account credit* feature. Nothing else in the spec mentions credit, so
  there is no balance, no display and no way to spend it.
- The RC follows AC-6.2: the cancel button is replaced by "not permitted" (observed in S-2).

> **Q1 (PM, + Legal/Support):** Which is the policy? If 25% credit, is credit in 1.4 scope? If not,
> the table must change before launch, because it is likely to be copied into public T&Cs.

*Working assumption:* AC-6.2 (blocked). Tests for the < 48 h class assert "blocked" and are tagged
`C-1`, so they can be flipped in one place.

## 1.2 Ambiguities

| ID | Spec text | Why it's ambiguous | Question for PM | Working assumption |
|---|---|---|---|---|
| A-1 | AC-4.2 "up to 8 tickets per event" | Per booking, or per customer across all bookings for that event? A customer can make two bookings of 8. | Q2: Is 8 a per-order limit or a per-customer-per-event limit? | Per booking. A second booking of 8 is *not* reported as a bug, but is listed as an accepted risk. |
| A-2 | AC-4.5 "sales close 2 hours before the event starts" | At exactly T-2:00:00, open or closed? | Q3: Is T-2h itself closed? | Don't test the exact instant. Test T-2h-1min (open) and T-1h59m (closed). |
| A-3 | 5.1 "7 days or more" / "48 hours to 7 days" | (a) 7 days = 168 elapsed hours, or 7 calendar days in venue time? They differ by up to 23 h, and by 1 h across a DST change. (b) Which side does exactly 48 h fall on? | Q4: Elapsed hours or calendar days? Which timezone? | 168 elapsed hours; exactly 168 h -> 100%; exactly 48 h -> 50% ("48 hours to 7 days" includes 48). |
| A-4 | AC-1.3 "Passwords must be strong: at least 8 characters" | "Strong" usually means more than length (breached-password check, character classes). | Q5: Is length the only rule for 1.4? | Length only. |
| A-5 | AC-3.1 "upcoming events only (not started yet)" versus AC-4.5 sales close at T-2h | An event between T-2h and T-0 is listed but can't be booked. Intended? | Q6: Hide events once sales close, or show them as "Sales closed"? | Listed, with a "sales closed" message. Not a bug. |
| A-6 | P-8 "rounded half-up at each step (discount, fee)" | The 50% refund is a money amount too. Is it rounded half-up? And is the group discount (P-3) rounded before or after the comparison in P-4? | Q7: Confirm refund rounding is half-up; confirm the discount is rounded before the comparison. | Half-up everywhere; compare rounded discounts. |
| A-7 | P-5 "a promo whose condition is not met shows an error" combined with P-3/P-4 | If FLAT5 fails its condition but the order qualifies for the group discount, should the booking go through with the group discount? | Q8 | Error, no booking (literal P-5). |
| A-8 | AC-7.2 status "Refunded" versus the customer-cancel status | The spec never names the status after a *customer* cancellation, or the status of a past booking (AC-6.3 says "Completed"). | Q9: Full list of booking statuses and their names? | Confirmed, Cancelled (customer), Refunded (organiser), Completed (event started). |
| A-9 | AC-3.4 sort by price | Tie-break not stated. | Q10 | Ties ordered by date. Only the non-decreasing order of price is asserted. |
| A-10 | NF-4 "under 1 second on the staging box" | There is no staging box in this exercise, and no load level is given. | Q11: What concurrency should the 1 s target hold at? | Out of scope for RC1 sign-off; noted as a test gap. |
| A-11 | AC-6.5 "cancelled tickets go back on sale" | Does this also apply after sales close (T-2h)? Moot while AC-6.2 blocks late cancels, but not if the 25% rule (C-1) wins. | Folded into Q1. | n/a |

## 1.3 Testability gaps (not ambiguities, but nothing to test against)

- No requirement for **session expiry or idle timeout**. AC-2.2 covers explicit logout only.
- No **CSRF** requirement, although every action is a cookie-authenticated form post.
- No **audit trail** for organiser cancellations (AC-7).
- No requirement on **concurrent purchase** of the last tickets (two customers, one ticket left).
  AC-4.4 only covers one customer.
- **Currency/locale**: USD only. Fine, but it should be said explicitly for venues in Phoenix (no DST).
  AC-3.7 implies DST handling. I treat it as a requirement, since a "PM EST" label in July would
  be wrong.

## 1.4 What the analysis changed in the plan

- C-1 goes on the go/no-go memo as a **business decision**, not a bug. Engineering can't "fix" it.
- A-2 and A-3 shaped the boundary-value tables. Boundaries sit at the unambiguous points on
  either side, and the exact-boundary cases are labelled "assumed".
- A-1 became accepted risk R-9 in the test plan.
