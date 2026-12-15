"""Pricing: EP on promo codes, discount stacking, BVA on FLAT5 minimum and group threshold (P-1..P-9)."""

import pytest
from conftest import errors_of, event_id, text_of

OPEN_MIC = "Open Mic Madness"  # $13.99
LAUGH = "Laugh Track Live"  # $25.00
GLASS = "The Glass Menagerie"  # $48.00
BRASS = "Brass and Bass"  # $100.00

CASES = [
    # id, event, qty, promo, discount, ticket amount, fee, total
    ("EP-PR-01", OPEN_MIC, 1, "", None, "$13.99", "$1.75", "$15.74"),
    ("EP-PR-02", OPEN_MIC, 2, "SAVE10", "-$2.80", "$25.18", "$3.15", "$28.33"),
    ("EP-PR-03", LAUGH, 1, " save10 ", "-$2.50", "$22.50", "$2.81", "$25.31"),
    ("BVA-F-02", LAUGH, 2, "FLAT5", "-$5.00", "$45.00", "$5.63", "$50.63"),
    ("BVA-F-03", OPEN_MIC, 4, "FLAT5", "-$5.00", "$50.96", "$6.37", "$57.33"),
    ("BVA-G-01", LAUGH, 5, "", None, "$125.00", "$15.63", "$140.63"),
    ("BVA-G-02", LAUGH, 6, "", "-$22.50", "$127.50", "$15.94", "$143.44"),
    ("EP-ST-01", LAUGH, 6, "SAVE10", "-$22.50", "$127.50", "$15.94", "$143.44"),
    ("EP-ST-02", LAUGH, 6, "FLAT5", "-$22.50", "$127.50", "$15.94", "$143.44"),
    ("EP-ST-03", BRASS, 8, "", "-$120.00", "$680.00", "$85.00", "$765.00"),
]


@pytest.mark.parametrize(("tid", "event", "qty", "promo", "discount", "ticket", "fee", "total"), CASES)
def test_price_breakdown(app, shopper, tid, event, qty, promo, discount, ticket, fee, total):
    r = shopper.book(event_id(app, event), quantity=qty, promo=promo)
    assert r.url.path.startswith("/orders/"), f"{tid}: not booked: {errors_of(r.text)}"
    got = {k: text_of(r.text, k) for k in ("discount", "ticket-amount", "fee", "total")}
    assert got == {"discount": discount, "ticket-amount": ticket, "fee": fee, "total": total}, tid


@pytest.mark.parametrize(("tid", "event", "qty", "promo"), [("BVA-F-01", GLASS, 1, "FLAT5"), ("EP-PR-04", LAUGH, 1, "SAVE99")])
def test_promo_rejected_and_no_booking(app, shopper, tid, event, qty, promo):
    r = shopper.book(event_id(app, event), quantity=qty, promo=promo)
    assert r.status_code == 422, tid
    assert promo.strip().upper() in errors_of(r.text)
    assert shopper.order_ids() == []


def test_prices_shown_with_dollar_and_two_decimals_P9(client):
    prices = [p.get_text() for p in __import__("conftest").soup(client.get("/events").text).select('[data-testid="event-price"]')]
    assert prices and all(p.startswith("$") and p[-3] == "." for p in prices)
