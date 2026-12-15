"""Booking form validation: BVA and EP on quantity, remaining tickets, attendee name, sales window (3.1, 3.2)."""

from datetime import timedelta

import pytest
from conftest import before, errors_of, event_id, text_of

LAUGH = "Laugh Track Live"  # $25, capacity 150
TINY = "Intimate Acoustic Set"  # capacity 3


def _booked(r) -> bool:
    return r.status_code == 200 and r.url.path.startswith("/orders/")


@pytest.mark.parametrize(
    ("tid", "qty", "ok"),
    [("BVA-Q-01", 0, False), ("BVA-Q-02", 1, True), ("BVA-Q-03", 2, True), ("BVA-Q-04", 7, True), ("BVA-Q-05", 8, True), ("BVA-Q-06", 9, False)],
)
def test_quantity_boundaries(app, shopper, tid, qty, ok):
    r = shopper.book(event_id(app, LAUGH), quantity=qty)
    assert _booked(r) is ok, f"{tid}: qty={qty} -> {r.status_code} {errors_of(r.text)}"
    if not ok:
        assert r.status_code == 422
        assert "from 1 to 8" in errors_of(r.text)


@pytest.mark.parametrize(("tid", "qty"), [("EP-Q-01", "-1"), ("EP-Q-02", "2.5"), ("EP-Q-03", "abc"), ("EP-Q-04", "")])
def test_quantity_invalid_classes(app, shopper, tid, qty):
    r = shopper.book(event_id(app, LAUGH), quantity=qty)
    assert r.status_code == 422, tid
    assert shopper.order_ids() == []


def test_remaining_exact_capacity_BVA_R_01(app, shopper):
    eid = event_id(app, TINY)
    shopper.book_ok(eid, quantity=3)
    page = shopper.c.get(f"/events/{eid}").text
    assert text_of(page, "remaining") == "0 tickets left"
    assert "sold out" in (text_of(page, "closed-reason") or "")


def test_remaining_one_over_BVA_R_02(app, shopper):
    eid = event_id(app, TINY)
    r = shopper.book(eid, quantity=4)
    assert r.status_code == 422
    assert "Only 3 tickets are left" in errors_of(r.text)
    assert app.state.store.events[eid].sold == 0


def test_remaining_after_partial_sale_BVA_R_03_04(app, shopper):
    eid = event_id(app, TINY)
    shopper.book_ok(eid, quantity=2)
    r = shopper.book(eid, quantity=2)
    assert r.status_code == 422, "BVA-R-03: 2 requested with 1 left must be rejected"
    shopper.book_ok(eid, quantity=1)  # BVA-R-04
    assert app.state.store.events[eid].remaining == 0


@pytest.mark.parametrize(
    ("tid", "name", "ok"),
    [("BVA-N-01", "", False), ("BVA-N-02", "   ", False), ("BVA-N-03", "A", True), ("BVA-N-04", "N" * 60, True), ("BVA-N-05", "N" * 61, False)],
)
def test_attendee_name_length(app, shopper, tid, name, ok):
    r = shopper.book(event_id(app, LAUGH), attendee=name)
    assert _booked(r) is ok, tid


@pytest.mark.parametrize(
    ("tid", "delta", "open_"),
    [
        ("BVA-S-01", timedelta(hours=2, minutes=1), True),
        ("BVA-S-02", timedelta(hours=1, minutes=59), False),
        ("BVA-S-03", timedelta(minutes=1), False),
    ],
)
def test_sales_window(app, shopper, clock, tid, delta, open_):
    eid = event_id(app, LAUGH)
    token = shopper.form_token(eid)  # form loaded while sales are open
    clock.set(before(app, LAUGH, delta))
    r = shopper.book(eid, token=token)
    assert _booked(r) is open_, f"{tid}: {errors_of(r.text)}"
    if not open_:
        assert "sales for this event have closed" in errors_of(r.text)
        page = shopper.c.get(f"/events/{eid}").text
        assert "closed" in (text_of(page, "closed-reason") or "")
