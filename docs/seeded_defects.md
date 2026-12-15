# Seeded defects in RC1 (the answer key)

**This file is the author's answer key, not a QA deliverable.** I wrote the app and planted these
defects, so the triage is not blind. See "Honesty" in the README for how I limited that.

Each defect sits behind `defects.on("Dnn")` in the code. `RC=1` turns all of them on;
`RC_BUGS=D04,D06` turns on a subset. With neither set you get the fixed build.

| ID | Area | Where | What RC1 does | Spec | Type |
|---|---|---|---|---|---|
| D01 | Booking validation | `app.py` `book()` | accepts 1..7, rejects 8 (`n < 8`) | AC-4.2 up to 8 | boundary off-by-one |
| D02 | Pricing | `pricing.py` `quote()` | service fee truncated to the cent (1.74875 -> 1.74) | P-8 half-up | rounding |
| D03 | Time display | `timefmt.py` | uses January's UTC offset and abbreviation all year: summer events show 1 h early, labelled "EST" | AC-3.7 | timezone / DST |
| D04 | Security | `receipt.html` | attendee name rendered with `\|safe` (stored XSS) | NF-3 | injection |
| D05 | Security | `app.py` `order_detail()` | any logged-in user can view any receipt by changing the id (cancelling it is still blocked) | AC-5.3 | missing authorization (IDOR) |
| D06 | Booking | `app.py` `book()` | form token ignored: re-submitting the form creates a second booking | AC-4.8 | double submit |
| D07 | Accessibility | `book.html` | quantity and promo inputs have only a placeholder, no `<label>` | NF-1 | a11y |
| D08 | Error handling | `app.py` `parse_page()` + 500 handler | `?page=abc` -> 500 page with a full Python traceback (file paths, code) | NF-2 | information leak |
| D09 | Refunds | `pricing.py` `refund_for_customer_cancel()` | at >= 7 days, refunds the total incl. the non-refundable fee | 5.1 | rule implemented differently from spec |
| D10 | Search | `app.py` `events()` | `sort=price` sorts the price as text ($100 before $13.99) | AC-3.4 | sort bug |
| D11 | Order history | `app.py` `orders()` | page 2+ offset is one too low: each later page repeats the last order of the previous page, and when the order count is a multiple of 5 the oldest order is never shown | AC-5.1 | pagination off-by-one |
| D12 | Copy | `book.html`, `receipt.html` | "Cancelation polcy", "Your booking is confirmd!" | - | cosmetic typo |
| D13 | Pricing | `pricing.py` `quote()` | promo and group discount are added together | P-4 no stacking | business rule |
| D14 | Booking | `app.py` `sales_open()` | sales close at the start time, not 2 h before | AC-4.5 | time boundary |
| D15 | Booking | `app.py` `book()` | only checks `remaining > 0`, so a booking can exceed the tickets left (oversell, remaining goes negative) | AC-4.4 | boundary / data integrity |

## Not seeded, found anyway

Exploratory session S-3 found two issues I did not plant. They are in **both** builds, because the
fixed build only removes the seeded defects. Reports: `qa/defects/U-01.md`, `qa/defects/U-02.md`.

| ID | What |
|---|---|
| U-01 | A non-numeric id in the URL (`/events/abc`, `/orders/abc`) returns FastAPI's raw JSON validation error, including internal parameter names (NF-2) |
| U-02 | An unknown or not-owned event/order returns HTTP 400 instead of 404 |

The specification issues (one contradiction, eleven ambiguities) were also written on purpose. They are
analysed in `qa/01_requirements_analysis.md`.
