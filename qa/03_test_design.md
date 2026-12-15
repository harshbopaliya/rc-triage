# 3. Test design: Stagepass 1.4 RC1

Derived from `docs/requirements.md` and the assumptions in `01_requirements_analysis.md`. Each row ID is
the name of an automated check: `grep -r "BVA-Q-04" tests/` finds it.

Expected money values are worked out by hand from P-1 to P-8 (half-up at each step). The catalogue
prices used: $13.99 (Open Mic Madness), $25.00 (Laugh Track Live), $48.00 (The Glass Menagerie),
$100.00 (Brass and Bass), $60.00 with capacity 3 (Intimate Acoustic Set).

Server clock is frozen at **2026-12-01 12:00 UTC** unless a row says otherwise.

## 3.1 Boundary-value analysis

### Quantity (AC-4.2, AC-4.3): valid range 1..8 (A-1: per booking)

| ID | Input | Class | Expected |
|---|---|---|---|
| BVA-Q-01 | `0` | below min | rejected, "Quantity must be a whole number from 1 to 8" |
| BVA-Q-02 | `1` | min | booked |
| BVA-Q-03 | `2` | min+1 | booked |
| BVA-Q-04 | `7` | max-1 | booked |
| BVA-Q-05 | `8` | max | booked |
| BVA-Q-06 | `9` | above max | rejected |

### Tickets remaining (AC-4.4): event with capacity 3

| ID | State | Input | Expected |
|---|---|---|---|
| BVA-R-01 | 3 left | 3 | booked, then 0 left / "sold out" |
| BVA-R-02 | 3 left | 4 | rejected "Only 3 tickets are left", nothing sold |
| BVA-R-03 | 1 left (after a booking of 2) | 2 | rejected |
| BVA-R-04 | 1 left | 1 | booked |

### Attendee name length (AC-4.6): 1..60 after trimming

| ID | Input | Expected |
|---|---|---|
| BVA-N-01 | empty | rejected |
| BVA-N-02 | 3 spaces | rejected (trims to 0) |
| BVA-N-03 | 1 char | booked |
| BVA-N-04 | 60 chars | booked |
| BVA-N-05 | 61 chars | rejected |

### Password length (AC-1.3)

| ID | Input | Expected |
|---|---|---|
| BVA-P-01 | 7 chars | rejected |
| BVA-P-02 | 8 chars | account created |

### FLAT5 minimum subtotal (P-2): at least $50.00

| ID | Booking | Subtotal | Expected |
|---|---|---|---|
| BVA-F-01 | $48.00 x 1 | $48.00 (nearest achievable below $50 in the catalogue) | rejected, no booking |
| BVA-F-02 | $25.00 x 2 | $50.00 (on the boundary) | discount $5.00, fee $5.63, total **$50.63** |
| BVA-F-03 | $13.99 x 4 | $55.96 | discount $5.00, ticket $50.96, fee $6.37, total **$57.33** |

### Group discount threshold (P-3): quantity 6 or more

| ID | Booking | Expected |
|---|---|---|
| BVA-G-01 | $25 x 5 | no discount; fee $15.63; total **$140.63** |
| BVA-G-02 | $25 x 6 | discount $22.50; ticket $127.50; fee $15.94; total **$143.44** |

### Sales window (AC-4.5): event start S; sales close at S-2h (A-2: exact instant not asserted)

| ID | Clock | Expected |
|---|---|---|
| BVA-S-01 | S - 2h - 1min | form open, booking succeeds |
| BVA-S-02 | S - 1h 59min | closed: "Ticket sales for this event have closed", POST rejected |
| BVA-S-03 | S - 1min | closed |
| BVA-S-04 | S + 1min | not listed on /events (AC-3.1) |

### Refund tiers (5.1, A-3: 168 elapsed hours; 48 h exactly falls in the 50% tier)

Booking: Open Mic Madness $13.99 x 1, no promo. Ticket amount $13.99, fee $1.75, total $15.74.

| ID | Time before start | Expected |
|---|---|---|
| BVA-T-01 | 168h 00m (exactly 7 days) | Cancelled, refund **$13.99** |
| BVA-T-02 | 167h 59m | Cancelled, refund **$7.00** (6.995 rounds half-up) |
| BVA-T-03 | 48h 00m | Cancelled, refund $7.00 (assumed, A-3) |
| BVA-T-04 | 47h 59m | blocked (C-1 assumption), booking stays Confirmed |

## 3.2 Equivalence partitioning

### Quantity: invalid input classes

| ID | Class | Representative | Expected |
|---|---|---|---|
| EP-Q-01 | negative | `-1` | rejected |
| EP-Q-02 | non-integer number | `2.5` | rejected |
| EP-Q-03 | non-numeric | `abc` | rejected |
| EP-Q-04 | missing | empty | rejected |

### Promo codes (P-2, P-5)

| ID | Class | Booking | Expected |
|---|---|---|---|
| EP-PR-01 | no code | $13.99 x 1 | fee $1.75, total **$15.74** |
| EP-PR-02 | valid, upper case | $13.99 x 2 `SAVE10` | discount $2.80, ticket $25.18, fee $3.15, total **$28.33** |
| EP-PR-03 | valid, lower case + spaces | $25 x 1 ` save10 ` | discount $2.50, total **$25.31** |
| EP-PR-04 | unknown | $25 x 1 `SAVE99` | rejected, no booking |

### Discount combination (P-4, no stacking): highest single discount wins

| ID | Booking | Candidates | Expected |
|---|---|---|---|
| EP-ST-01 | $25 x 6 + `SAVE10` | promo $15.00, group $22.50 | discount **$22.50**, total **$143.44** |
| EP-ST-02 | $25 x 6 + `FLAT5` | promo $5.00, group $22.50 | discount **$22.50**, total **$143.44** |
| EP-ST-03 | $100 x 8, no promo | group $120.00 | ticket $680.00, fee $85.00, total **$765.00** |

### Time display (AC-3.7): timezone x DST partitions

| ID | Partition | Event | Expected text |
|---|---|---|---|
| EP-TZ-01 | Eastern, standard | Winter Strings Gala | `Fri 15 Jan 2027, 7:30 PM EST` |
| EP-TZ-02 | Eastern, daylight | Summer Symphony | `Sat 17 Jul 2027, 7:30 PM EDT` |
| EP-TZ-03 | Central, standard | Jazz on the Lake | `Fri 12 Feb 2027, 7:00 PM CST` |
| EP-TZ-04 | Mountain, daylight (6 days after DST starts) | Mountain Echoes | `Sat 20 Mar 2027, 6:30 PM MDT` |
| EP-TZ-05 | Arizona, no DST, summer | Saguaro Sessions | `Fri 2 Jul 2027, 8:00 PM MST` |
| EP-TZ-06 | Pacific, daylight | Improv Under the Stars | `Sat 24 Jul 2027, 8:00 PM PDT` |

### Search and filters (AC-3.2, AC-3.3)

| ID | Input | Expected |
|---|---|---|
| SR-01 | `q=JAZZ` | exactly: Jazz on the Lake, Chicago Jazz Weekend |
| SR-02 | `city=Chicago&category=Comedy` | exactly: Sketch Night, Halloween Horror Comedy |
| SR-03 | `q=zzz` | 0 results, "0 events found" |
| SR-04 | clock = 2027-01-16 | Winter Strings Gala (15 Jan) not listed; 25 events |

### Sort and pagination (AC-3.4, AC-3.5, AC-5.1)

| ID | Check | Expected |
|---|---|---|
| PG-01 | default sort, all pages | start times non-decreasing |
| PG-02 | `sort=price`, all pages | prices non-decreasing |
| PG-03 | walk every page | 26 events, each on exactly one page, 3 pages |
| PG-04 | 7 orders, history pages 1-2 | page 1 = 5 newest, page 2 = the 2 oldest; each order exactly once |

## 3.3 Decision table: refunds (5.1, AC-6.2, AC-6.3, AC-7.2)

Conditions: who cancels, and time left before the start. Booking: $13.99 x 2 with `SAVE10`
(ticket amount $25.18, fee $3.15, total $28.33). A promo booking is used so that ticket amount,
subtotal and total are all different and a wrong base shows up.

| Rule | DT-1 | DT-2 | DT-3 | DT-4 | DT-5 | DT-6 |
|---|---|---|---|---|---|---|
| C1: cancelled by | customer | customer | customer | customer | organiser | organiser |
| C2: time left | >= 7 d (10 d) | 48 h-7 d (3 d) | < 48 h (24 h) | <= 0 (started) | >= 7 d (10 d) | < 48 h (24 h) |
| A1: allowed? | yes | yes | **no (C-1)** | no | yes | yes |
| A2: refund | ticket amount **$25.18** | 50% = **$12.59** | none | none | total **$28.33** | total **$28.33** |
| A3: status after | Cancelled | Cancelled | Confirmed | Completed | Refunded | Refunded |
| A4: tickets back on sale | yes | yes | n/a | n/a | n/a (event cancelled) | n/a |

## 3.4 State transitions: booking lifecycle

```
            book (valid)
  [none] ───────────────► Confirmed ──customer cancel (allowed window)──► Cancelled
                              │  └──organiser cancels event──────────────► Refunded
                              └──event start time passes─────────────────► Completed
```

| ID | From | Event | Expected to state | Notes |
|---|---|---|---|---|
| ST-01 | none | valid booking | Confirmed | receipt shows reference + breakdown |
| ST-02 | Confirmed | customer cancel at 10 d | Cancelled | remaining tickets go back up by qty (AC-6.5) |
| ST-03 | Confirmed | organiser cancels event | Refunded | event shows "Cancelled", booking form closed (AC-3.8) |
| ST-04 | Confirmed | clock passes start | Completed | no cancel button |
| ST-05 | Cancelled | cancel again | **invalid**: 409, stays Cancelled, refund unchanged | AC-6.4 |
| ST-06 | Refunded | customer cancel | **invalid**: 409 | |
| ST-07 | Completed | customer cancel | **invalid**: 409 | AC-6.3 |

## 3.5 Access control (AC-2.2, AC-2.3, AC-5.3, AC-7.1)

| ID | Actor | Action | Expected |
|---|---|---|---|
| AC-01 | anonymous | GET booking form, GET /orders, POST cancel | redirect to /login |
| AC-02 | user B | GET user A's receipt `/orders/{id}` | not shown (404-style "couldn't find") and no A data in page |
| AC-03 | user B | POST cancel on user A's booking | refused; A's booking still Confirmed |
| AC-04 | customer | POST organiser cancel | 403; event not cancelled |
| AC-05 | user after logout | reuse old session cookie on /orders | redirected to login (session ended server-side) |
| AC-06 | anyone | wrong password, or unknown email | same message "Invalid email or password" |
| AC-07 | visitor | sign up with an existing email in other case | rejected |

## 3.6 Non-functional checks in the designed suite

| ID | Requirement | Check |
|---|---|---|
| NF1-01 | NF-1 | every `<input>`/`<select>` (not hidden) on sign-up, login, search and booking forms has a `<label for>` or `aria-label` |
| NF1-02 | NF-1 | Playwright: booking form fields reachable with `get_by_label` |

NF-2 (errors) and NF-3 (injection) are deliberately left to exploratory session S-3. Formal
techniques give a poor handle on "what malformed input is interesting", so I went looking by hand
and automated whatever I found.

## 3.7 Coverage summary

| Requirement | Covered by |
|---|---|
| AC-1.x, AC-2.x | BVA-P, AC-01, AC-05..07, E2E-1 |
| AC-3.1..3.8 | SR, PG, EP-TZ, BVA-S-04, ST-03 |
| AC-4.1..4.7 | BVA-Q, EP-Q, BVA-R, BVA-N, BVA-S, E2E-1 |
| AC-4.8 | exploratory S-1, then regression |
| P-1..P-9 | EP-PR, EP-ST, BVA-F, BVA-G |
| AC-5.x | PG-04, AC-02 |
| AC-6.x, 5.1 | DT-1..6, BVA-T, ST-02..07 |
| AC-7.x | DT-5/6, ST-03, AC-04 |
| NF-1 | NF1-01, NF1-02 |
| NF-2, NF-3 | exploratory S-3, then regression |
| NF-4 | not tested (A-10) |
