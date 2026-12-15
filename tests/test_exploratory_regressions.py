"""Checks added after exploratory sessions (qa/04_exploratory_sessions.md). Not part of the original design."""

import pytest
from conftest import event_id, soup, text_of

pytestmark = pytest.mark.exploratory_regression

LAUGH = "Laugh Track Live"
PAYLOAD = '<img src=x onerror="alert(1)">'


def test_XR01_attendee_name_is_escaped_on_receipt(app, shopper):
    """S-3 finding: stored XSS through the attendee name (NF-3)."""
    bid = shopper.book_ok(event_id(app, LAUGH), attendee=PAYLOAD)
    html = shopper.receipt(bid).text
    assert soup(html).find("img", attrs={"onerror": True}) is None
    assert text_of(html, "attendee") == PAYLOAD  # shown as text, not dropped


def test_XR02_search_term_is_escaped(client):
    html = client.get("/events", params={"q": PAYLOAD}).text
    assert soup(html).find("img", attrs={"onerror": True}) is None


def test_XR03_resubmitting_the_same_form_books_once(app, shopper):
    """S-1 finding: double-click / refresh created two bookings (AC-4.8)."""
    eid = event_id(app, LAUGH)
    token = shopper.form_token(eid)
    first = shopper.book(eid, quantity=2, token=token)
    second = shopper.book(eid, quantity=2, token=token)
    assert first.url.path == second.url.path
    assert len(shopper.order_ids()) == 1
    assert app.state.store.events[eid].sold == 2


@pytest.mark.parametrize("path", ["/events?page=abc", "/events?page=-1", "/orders?page=1e3"])
def test_XR04_malformed_page_param_gives_friendly_error(shopper, path):
    """S-3 finding: a non-numeric page number showed a Python stack trace (NF-2)."""
    r = shopper.c.get(path)
    assert r.status_code == 400
    assert "Traceback" not in r.text and ".py" not in r.text
    assert text_of(r.text, "error-message")
