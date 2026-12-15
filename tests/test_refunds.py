"""Refunds: decision table (3.3) and BVA on the refund tiers (3.1)."""

from datetime import timedelta

import pytest
from conftest import before, errors_of, event_id, text_of

OPEN_MIC = "Open Mic Madness"  # $13.99


@pytest.mark.parametrize(
    ("tid", "left", "allowed", "refund"),
    [
        ("BVA-T-01", timedelta(hours=168), True, "$13.99"),
        ("BVA-T-02", timedelta(hours=167, minutes=59), True, "$7.00"),
        ("BVA-T-03", timedelta(hours=48), True, "$7.00"),
        ("BVA-T-04", timedelta(hours=47, minutes=59), False, None),
    ],
)
def test_refund_tier_boundaries(app, shopper, clock, tid, left, allowed, refund):
    bid = shopper.book_ok(event_id(app, OPEN_MIC), quantity=1)
    clock.set(before(app, OPEN_MIC, left))
    r = shopper.cancel(bid)
    if allowed:
        assert r.status_code == 200, f"{tid}: {errors_of(r.text)}"
        assert text_of(r.text, "status") == "Cancelled"
        assert text_of(r.text, "refund") == refund, tid
    else:
        assert r.status_code == 409, tid
        assert "not permitted" in errors_of(r.text)
        assert text_of(shopper.receipt(bid).text, "status") == "Confirmed"


# Booking for the decision table: $13.99 x 2 SAVE10 -> ticket amount $25.18, total $28.33.
@pytest.mark.parametrize(
    ("tid", "left", "status_code", "status", "refund"),
    [
        ("DT-1", timedelta(days=10), 200, "Cancelled", "$25.18"),
        ("DT-2", timedelta(days=3), 200, "Cancelled", "$12.59"),
        ("DT-3", timedelta(hours=24), 409, "Confirmed", None),
        ("DT-4", -timedelta(minutes=1), 409, "Completed", None),
    ],
)
def test_customer_cancellation_rules(app, shopper, clock, tid, left, status_code, status, refund):
    bid = shopper.book_ok(event_id(app, OPEN_MIC), quantity=2, promo="SAVE10")
    clock.set(before(app, OPEN_MIC, left))
    r = shopper.cancel(bid)
    assert r.status_code == status_code, f"{tid}: {errors_of(r.text)}"
    assert text_of(r.text, "status") == status, tid
    assert text_of(r.text, "refund") == refund, tid


@pytest.mark.parametrize(("tid", "left"), [("DT-5", timedelta(days=10)), ("DT-6", timedelta(hours=24))])
def test_organiser_cancellation_refunds_total(app, shopper, admin, clock, tid, left):
    eid = event_id(app, OPEN_MIC)
    bid = shopper.book_ok(eid, quantity=2, promo="SAVE10")
    clock.set(before(app, OPEN_MIC, left))
    admin.c.post(f"/admin/events/{eid}/cancel")
    page = shopper.receipt(bid).text
    assert text_of(page, "status") == "Refunded", tid
    assert text_of(page, "refund") == "$28.33", tid


def test_refund_shown_in_order_history_AC_6_6(app, shopper, clock):
    bid = shopper.book_ok(event_id(app, OPEN_MIC), quantity=2, promo="SAVE10")
    clock.set(before(app, OPEN_MIC, timedelta(days=3)))
    shopper.cancel(bid)
    history = shopper.c.get("/orders").text
    assert "$12.59" in history and text_of(history, "order-status") == "Cancelled"
