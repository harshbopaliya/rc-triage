# Defect reports: Stagepass 1.4 RC1

Severity = technical/user impact. Priority = when to fix (P1 before release, P2 first hotfix, P3 backlog). See test plan §2.7.

| ID | Title | Severity | Priority | Found by |
|---|---|---|---|---|
| [D01](D01.md) | Booking a quantity of 8 is rejected although the limit is 8 | Medium | P1 | designed (BVA-Q-05) |
| [D02](D02.md) | Service fee is truncated to the cent instead of rounded half-up | Medium | P1 | designed (EP-PR-01, BVA-G, DT-5/6, ...) |
| [D03](D03.md) | Summer event times are shown one hour early and labelled with the standard-time zone (e.g. 'EST' in July) | High | P1 | designed (EP-TZ-02/04/06) |
| [D04](D04.md) | Stored XSS: attendee name is rendered as HTML on the receipt | Critical | P1 | exploratory S-3 |
| [D05](D05.md) | Any logged-in customer can view any other customer's receipt by changing the order id | Critical | P1 | designed (AC-02) and exploratory S-3 |
| [D06](D06.md) | Submitting the booking form twice creates two bookings and sells the tickets twice | High | P1 | exploratory S-1 |
| [D07](D07.md) | Quantity and promo-code inputs on the booking form have no accessible label | Medium | P1 | designed (NF1-01, NF1-02) |
| [D08](D08.md) | A non-numeric page parameter shows a Python stack trace to the user | Medium | P1 | exploratory S-3 |
| [D09](D09.md) | Cancelling 7+ days before the event refunds the non-refundable service fee | High | P1 | designed (DT-1, BVA-T-01, E2E-3) |
| [D10](D10.md) | Sort by price orders prices as text ($100 before $13.99) | Low | P2 | designed (PG-02) |
| [D11](D11.md) | Order history pages 2+ start one order early: duplicates, and the oldest order can disappear | Medium | P2 | designed (PG-04) |
| [D12](D12.md) | Typos on the booking page and confirmation banner | Low | P1 if the build is re-cut, else P2 | exploratory S-4 |
| [D13](D13.md) | Promo code and group discount are added together instead of the larger one applying | High | P1 | designed (EP-ST-01/02) |
| [D14](D14.md) | Tickets can be bought until the event starts, instead of until 2 hours before | Medium | P1 | designed (BVA-S-02, BVA-S-03) |
| [D15](D15.md) | A booking can exceed the remaining tickets (oversell) | High | P1 | designed (BVA-R-02, BVA-R-03) |
| [U-01](U-01.md) | Non-numeric ids in URLs return the framework's raw JSON validation error | Low | P2 | exploratory S-3 (not seeded) |
| [U-02](U-02.md) | Unknown event and order ids return HTTP 400 instead of 404 | Low | P3 | exploratory S-3 (not seeded) |
