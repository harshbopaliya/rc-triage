"""End-to-end journeys in a real browser (Playwright + Chromium) against a live uvicorn server.

Skipped automatically when Playwright or its Chromium build is not installed.
"""

from __future__ import annotations

import socket
import threading
import time
import uuid

import pytest
from conftest import T0, Clock

pw = pytest.importorskip("playwright.sync_api")
uvicorn = pytest.importorskip("uvicorn")

pytestmark = pytest.mark.e2e


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def live(defects):
    from rcapp import create_app

    app = create_app(defects, clock=Clock(T0))
    port = _free_port()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    t = threading.Thread(target=server.run, daemon=True)
    t.start()
    deadline = time.time() + 10
    while not server.started and time.time() < deadline:
        time.sleep(0.05)
    yield app, f"http://127.0.0.1:{port}"
    server.should_exit = True
    t.join(timeout=5)


@pytest.fixture(scope="module")
def pw_browser():
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # Chromium not downloaded
            pytest.skip(f"Chromium unavailable: {e}")
        yield b
        b.close()


@pytest.fixture
def bpage(pw_browser):
    ctx = pw_browser.new_context()
    pg = ctx.new_page()
    pg.set_default_timeout(5000)
    yield pg
    ctx.close()


def _signup(page, base: str) -> None:
    page.goto(f"{base}/signup")
    page.get_by_label("Display name").fill("E2E Customer")
    page.get_by_label("Email").fill(f"e2e-{uuid.uuid4().hex[:8]}@example.test")
    page.get_by_label("Password").fill("correct-horse")
    page.get_by_role("button", name="Sign up").click()
    page.wait_for_url(f"{base}/events")


def _open_booking(page, base: str, query: str) -> None:
    page.get_by_label("Search events").fill(query)
    page.get_by_role("button", name="Search").click()
    page.get_by_test_id("event-name").first.click()
    page.get_by_test_id("book-link").click()


def test_E2E_1_signup_search_book_receipt(live, bpage):
    page = bpage
    _, base = live
    _signup(page, base)
    _open_booking(page, base, "open mic")
    page.get_by_label("Attendee name").fill("Robin Q")
    page.locator("#quantity").fill("1")
    page.get_by_role("button", name="Book now").click()
    page.wait_for_url("**/orders/*")
    assert page.get_by_test_id("status").inner_text() == "Confirmed"
    assert page.get_by_test_id("total").inner_text() == "$15.74"


def test_NF1_02_booking_fields_reachable_by_label(live, bpage):
    page = bpage
    _, base = live
    _signup(page, base)
    _open_booking(page, base, "laugh track")
    for label in ("Attendee name", "Number of tickets", "Promo code"):
        assert page.get_by_label(label).count() == 1, f"no input labelled {label!r}"


def test_E2E_3_cancel_from_receipt(live, bpage):
    page = bpage
    _app, base = live
    _signup(page, base)
    _open_booking(page, base, "laugh track")
    page.get_by_label("Attendee name").fill("Robin Q")
    page.get_by_role("button", name="Book now").click()
    page.wait_for_url("**/orders/*")
    page.get_by_role("button", name="Cancel booking").click()
    assert page.get_by_test_id("status").inner_text() == "Cancelled"
    assert page.get_by_test_id("refund").inner_text() == "$25.00"  # ticket amount; the fee is not refunded


@pytest.mark.exploratory_regression
def test_E2E_4_double_click_book_now_creates_one_booking(live, bpage):
    page = bpage
    app, base = live
    _signup(page, base)
    _open_booking(page, base, "laugh track")
    page.get_by_label("Attendee name").fill("Robin Q")
    # Send the same form twice from the page, as a double click on a slow connection or a refresh does.
    # (Two requestSubmit() calls don't work: Chromium cancels the first navigation before it is sent.)
    page.evaluate(
        """async () => {
            const f = document.querySelector('[data-testid=booking-form]');
            const send = () => fetch(f.action, {method: 'POST', body: new FormData(f)});
            await Promise.all([send(), send()]);
        }"""
    )
    assert len(app.state.store.bookings) == 1
