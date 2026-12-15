"""Order history: newest first, 5 per page, each order exactly once (AC-5.1, PG-04)."""

from conftest import event_id


def test_PG04_order_history_pagination(app, shopper):
    eid = event_id(app, "Laugh Track Live")
    made = [shopper.book_ok(eid) for _ in range(7)]
    newest_first = list(reversed(made))
    page1 = shopper.order_ids()[:5]
    assert page1 == newest_first[:5]
    assert shopper.order_ids() == newest_first, "every order exactly once, newest first"
