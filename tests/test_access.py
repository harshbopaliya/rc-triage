"""Accounts and access control (AC-1.x, AC-2.x, AC-5.3, AC-7.1)."""

import pytest
from conftest import Shopper, errors_of, event_id, text_of
from fastapi.testclient import TestClient

LAUGH = "Laugh Track Live"


@pytest.mark.parametrize(("tid", "pw", "ok"), [("BVA-P-01", "x" * 7, False), ("BVA-P-02", "x" * 8, True)])
def test_password_length(app, tid, pw, ok):
    c = TestClient(app)
    r = c.post("/signup", data={"name": "P", "email": f"{tid}@example.test", "password": pw})
    assert (r.url.path == "/events") is ok, tid


def test_AC01_anonymous_redirected_to_login(app, shopper):
    bid = shopper.book_ok(event_id(app, LAUGH))
    anon = TestClient(app)
    for method, path in [("get", f"/events/{event_id(app, LAUGH)}/book"), ("get", "/orders"), ("post", f"/orders/{bid}/cancel")]:
        r = getattr(anon, method)(path)
        assert r.url.path == "/login", path


def test_AC02_cannot_view_another_customers_receipt(app, shopper):
    bid = shopper.book_ok(event_id(app, LAUGH), attendee="Private Person")
    other = Shopper(app).signup()
    r = other.receipt(bid)
    assert "Private Person" not in r.text
    assert text_of(r.text, "reference") is None


def test_AC03_cannot_cancel_another_customers_booking(app, shopper):
    bid = shopper.book_ok(event_id(app, LAUGH))
    other = Shopper(app).signup()
    other.cancel(bid)
    assert text_of(shopper.receipt(bid).text, "status") == "Confirmed"


def test_AC04_customer_cannot_cancel_event(app, shopper):
    eid = event_id(app, LAUGH)
    r = shopper.c.post(f"/admin/events/{eid}/cancel")
    assert r.status_code == 403
    assert not app.state.store.events[eid].cancelled


def test_AC05_logout_ends_session_server_side(app, shopper):
    cookie = shopper.c.cookies.get("sp_session")
    shopper.c.post("/logout")
    replay = TestClient(app)
    replay.cookies.set("sp_session", cookie)
    assert replay.get("/orders").url.path == "/login"


def test_AC06_login_errors_do_not_reveal_which_field(app, shopper):
    c = TestClient(app)
    wrong_pw = c.post("/login", data={"email": shopper.email, "password": "nope-nope"})
    no_user = c.post("/login", data={"email": "ghost@example.test", "password": "nope-nope"})
    assert errors_of(wrong_pw.text) == errors_of(no_user.text) == "Invalid email or password"


def test_AC07_duplicate_email_case_insensitive(app, shopper):
    c = TestClient(app)
    r = c.post("/signup", data={"name": "Dup", "email": shopper.email.upper(), "password": "long-enough"})
    assert r.status_code == 422 and "already exists" in errors_of(r.text)
