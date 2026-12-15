"""Fixtures shared by the automated checks.

The build under test comes from the environment: default (no env) = fixed build; ``RC=1`` = release
candidate; ``RC_BUGS=D03,D07`` = just those seeded defects (used by scripts/detection_matrix.py).
"""

from __future__ import annotations

import itertools
from datetime import UTC, datetime, timedelta

import pytest
from bs4 import BeautifulSoup
from fastapi import FastAPI
from fastapi.testclient import TestClient

from rcapp import Defects, create_app

T0 = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
_emails = itertools.count(1)


class Clock:
    def __init__(self, t: datetime = T0):
        self.t = t

    def __call__(self) -> datetime:
        return self.t

    def set(self, t: datetime) -> None:
        self.t = t


def soup(html: str) -> BeautifulSoup:
    return BeautifulSoup(html, "html.parser")


def text_of(html: str, testid: str) -> str | None:
    el = soup(html).find(attrs={"data-testid": testid})
    return el.get_text(" ", strip=True) if el else None


def errors_of(html: str) -> str:
    return text_of(html, "errors") or ""


class Shopper:
    """A logged-in customer driving the app over HTTP, like a browser would."""

    def __init__(self, app: FastAPI, email: str | None = None, password: str = "correct-horse"):
        self.app = app
        self.c = TestClient(app, raise_server_exceptions=False)
        self.email = email or f"user{next(_emails)}@example.test"
        self.password = password

    def signup(self, name: str = "Test Customer") -> Shopper:
        r = self.c.post("/signup", data={"name": name, "email": self.email, "password": self.password})
        assert r.status_code == 200 and r.url.path == "/events", (r.status_code, errors_of(r.text))
        return self

    def login(self) -> Shopper:
        r = self.c.post("/login", data={"email": self.email, "password": self.password})
        assert r.status_code == 200, errors_of(r.text)
        return self

    def form_token(self, event_id: int) -> str:
        r = self.c.get(f"/events/{event_id}/book")
        tok = soup(r.text).find("input", attrs={"name": "form_token"})
        return tok["value"] if tok else ""

    def book(self, event_id: int, quantity: object = 1, promo: str = "", attendee: str = "Alex Doe", token: str | None = None):
        tok = self.form_token(event_id) if token is None else token
        return self.c.post(
            f"/events/{event_id}/book",
            data={"attendee": attendee, "quantity": str(quantity), "promo": promo, "form_token": tok},
        )

    def book_ok(self, event_id: int, **kw) -> int:
        r = self.book(event_id, **kw)
        assert r.status_code == 200 and r.url.path.startswith("/orders/"), (r.status_code, errors_of(r.text))
        return int(r.url.path.rsplit("/", 1)[1])

    def cancel(self, booking_id: int):
        return self.c.post(f"/orders/{booking_id}/cancel")

    def receipt(self, booking_id: int):
        return self.c.get(f"/orders/{booking_id}")

    def order_ids(self) -> list[int]:
        ids: list[int] = []
        page = 1
        while True:
            r = self.c.get(f"/orders?page={page}")
            for a in soup(r.text).select('[data-testid="order-ref"]'):
                ids.append(int(a["href"].rsplit("/", 1)[1]))
            if "Next" not in (text_of(r.text, "pager") or ""):
                return ids
            page += 1


@pytest.fixture(scope="session")
def defects() -> Defects:
    return Defects.from_env()


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def app(defects: Defects, clock: Clock) -> FastAPI:
    return create_app(defects, clock=clock)


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def shopper(app: FastAPI) -> Shopper:
    return Shopper(app).signup()


@pytest.fixture
def admin(app: FastAPI) -> Shopper:
    from rcapp.store import ADMIN_EMAIL, ADMIN_PASSWORD

    return Shopper(app, ADMIN_EMAIL, ADMIN_PASSWORD).login()


def event_id(app: FastAPI, name: str) -> int:
    return next(e.id for e in app.state.store.events.values() if e.name == name)


def event_start(app: FastAPI, name: str) -> datetime:
    return app.state.store.events[event_id(app, name)].start_utc


def before(app: FastAPI, name: str, delta: timedelta) -> datetime:
    return event_start(app, name) - delta
