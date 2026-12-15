# Stagepass 1.4: Product Requirements (Release Candidate scope)

*Author: Product Management. Status: "Final for RC1". Target release: Friday.*

Stagepass sells tickets to live events (concerts, comedy, theatre) at venues across the US.
Release 1.4 is the first web release: accounts, browsing, booking, order history and cancellation.

All prices are in US dollars. Each event belongs to one venue, and each venue has a timezone.

---

## 1. Accounts

**US-1. As a visitor I can create an account so that I can buy tickets.**

- AC-1.1 Sign-up asks for display name, email and password.
- AC-1.2 Email must be a valid email address and unique (case-insensitive).
- AC-1.3 Passwords must be strong: at least 8 characters.
- AC-1.4 After sign-up the user is logged in and taken to the events page.

**US-2. As a customer I can log in and log out.**

- AC-2.1 Wrong email or password shows "Invalid email or password" (do not reveal which one was wrong).
- AC-2.2 Logging out ends the session.
- AC-2.3 Booking, order history and cancellation require login. Anonymous users are sent to the
  login page.

## 2. Browsing and search

**US-3. As a visitor I can find events.**

- AC-3.1 The events page lists upcoming events only (events that have not started yet).
- AC-3.2 Free-text search matches the event name, case-insensitively.
- AC-3.3 Filters: city, category (Concert, Comedy, Theatre). Filters combine with search (AND).
- AC-3.4 Sort by date (soonest first, the default) or by price (lowest first).
- AC-3.5 Results are paginated, 10 per page. Every matching event appears on exactly one page.
- AC-3.6 Each result shows name, venue, city, start time and price per ticket.
- AC-3.7 Event start times are shown in the **venue's local time**, with the timezone abbreviation
  (e.g. "Sat 14 Aug 2027, 7:30 PM EDT").
- AC-3.8 Events cancelled by the organiser are still listed, marked "Cancelled", and cannot be booked.

## 3. Booking

**US-4. As a customer I can book tickets for an event.**

- AC-4.1 The booking form asks for attendee name, quantity and an optional promo code.
- AC-4.2 Customers can book up to 8 tickets per event.
- AC-4.3 Quantity must be a whole number of at least 1.
- AC-4.4 A booking cannot exceed the tickets remaining for the event. The form shows how many are
  left.
- AC-4.5 Ticket sales close 2 hours before the event starts.
- AC-4.6 Attendee name is required, 1-60 characters.
- AC-4.7 On success the customer sees a confirmation (receipt) page with a booking reference and the
  full price breakdown.
- AC-4.8 Submitting the booking form must not create a duplicate booking (e.g. a double click or a
  browser refresh).

### 3.1 Pricing

- P-1 Subtotal = ticket price x quantity.
- P-2 Promo codes are case-insensitive:

  | Code | Discount | Condition |
  |---|---|---|
  | `SAVE10` | 10% of subtotal | none |
  | `FLAT5` | $5.00 off | subtotal of at least $50.00 |

- P-3 Group discount: 15% of subtotal, applied automatically when quantity is 6 or more.
- P-4 Discounts do not stack. If more than one applies, the customer gets the single largest one.
- P-5 An unknown promo code, or one whose condition is not met, shows an error and no booking is made.
- P-6 Service fee = 12.5% of the discounted ticket amount.
- P-7 Total = discounted ticket amount + service fee.
- P-8 All money amounts are rounded to the cent, half-up, at each step (discount, fee).
- P-9 Prices are displayed with a dollar sign and two decimals.

## 4. Order history

**US-5. As a customer I can see my orders.**

- AC-5.1 The order history page lists my bookings, newest first, 5 per page.
- AC-5.2 Each row shows booking reference, event, quantity, total and status.
- AC-5.3 A customer can only see their own orders and receipts.

## 5. Cancellation and refunds

**US-6. As a customer I can cancel a booking and get a refund according to the policy.**

- AC-6.1 The customer can cancel from the receipt page.
- AC-6.2 Cancellations within 48 hours of the event are not permitted.
- AC-6.3 After the event has started, the booking is Completed and cannot be cancelled.
- AC-6.4 A cancelled booking cannot be cancelled again.
- AC-6.5 Cancelled tickets go back on sale.
- AC-6.6 The refund amount is shown on the receipt and in order history.

### 5.1 Refund policy

| Time before event start | Refund |
|---|---|
| 7 days or more | 100% of the ticket amount. The service fee is non-refundable. |
| 48 hours to 7 days | 50% of the ticket amount |
| Less than 48 hours | 25% of the ticket amount, as account credit |
| Event cancelled by the organiser | 100% of the total, service fee included, automatically |

"Ticket amount" means the amount paid for tickets after discount, before the service fee.

## 6. Organiser operations

**US-7. As an organiser (admin) I can cancel an event.**

- AC-7.1 Only admins can cancel events.
- AC-7.2 Cancelling an event refunds every confirmed booking for it in full (see 5.1) and sets the
  bookings to "Refunded".

## 7. Non-functional

- NF-1 Accessibility: all form inputs have a programmatic label (WCAG 2.1 AA, 1.3.1 / 4.1.2).
- NF-2 Errors show a friendly message. No technical details (stack traces, SQL, file paths) are
  ever shown to users.
- NF-3 User-supplied text is displayed safely (no script injection).
- NF-4 Pages respond in under 1 second on the staging box.
