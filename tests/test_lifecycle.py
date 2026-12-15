"""Booking lifecycle: state-transition tests ST-01..ST-07 (3.4)."""

from datetime import timedelta

from conftest import before, event_id, text_of

LAUGH = "Laugh Track Live"


def test_ST01_new_booking_is_confirmed_with_reference(app, shopper):
    bid = shopper.book_ok(event_id(app, LAUGH), quantity=2)
    page = shopper.receipt(bid).text
    assert text_of(page, "status") == "Confirmed"
    assert (text_of(page, "reference") or "").startswith("SP")
    assert text_of(page, "subtotal") == "$50.00"


def test_ST02_cancel_releases_tickets(app, shopper, clock):
    eid = event_id(app, LAUGH)
    bid = shopper.book_ok(eid, quantity=4)
    assert app.state.store.events[eid].remaining == 146
    clock.set(before(app, LAUGH, timedelta(days=10)))
    assert text_of(shopper.cancel(bid).text, "status") == "Cancelled"
    assert app.state.store.events[eid].remaining == 150


def test_ST03_organiser_cancel_marks_event_and_closes_sales(app, shopper, admin):
    eid = event_id(app, LAUGH)
    bid = shopper.book_ok(eid)
    admin.c.post(f"/admin/events/{eid}/cancel")
    assert text_of(shopper.receipt(bid).text, "status") == "Refunded"
    listing = shopper.c.get("/events?q=laugh").text
    assert "Cancelled" in listing
    r = shopper.book(eid)
    assert r.status_code in (400, 422) and not r.url.path.startswith("/orders/")
    assert len(shopper.order_ids()) == 1


def test_ST04_completed_after_start(app, shopper, clock):
    bid = shopper.book_ok(event_id(app, LAUGH))
    clock.set(before(app, LAUGH, -timedelta(hours=1)))
    page = shopper.receipt(bid).text
    assert text_of(page, "status") == "Completed"
    assert "Cancel booking" not in page


def test_ST05_cancelled_cannot_be_cancelled_again(app, shopper, clock):
    bid = shopper.book_ok(event_id(app, LAUGH))
    clock.set(before(app, LAUGH, timedelta(days=10)))
    first = shopper.cancel(bid)
    second = shopper.cancel(bid)
    assert second.status_code == 409
    assert text_of(second.text, "status") == "Cancelled"
    assert text_of(second.text, "refund") == text_of(first.text, "refund")


def test_ST06_refunded_cannot_be_cancelled(app, shopper, admin):
    eid = event_id(app, LAUGH)
    bid = shopper.book_ok(eid)
    admin.c.post(f"/admin/events/{eid}/cancel")
    assert shopper.cancel(bid).status_code == 409


def test_ST07_completed_cannot_be_cancelled(app, shopper, clock):
    bid = shopper.book_ok(event_id(app, LAUGH))
    clock.set(before(app, LAUGH, -timedelta(minutes=5)))
    r = shopper.cancel(bid)
    assert r.status_code == 409
    assert text_of(r.text, "status") == "Completed"
