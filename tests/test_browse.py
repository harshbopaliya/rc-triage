"""Search, filters, sort, pagination and time display (AC-3.x)."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from conftest import before, event_id, soup, text_of


def names(html: str) -> list[str]:
    return [a.get_text(strip=True) for a in soup(html).select('[data-testid="event-name"]')]


def walk(client, query: str) -> list[dict]:
    rows, page = [], 1
    while True:
        html = client.get(f"/events?{query}&page={page}").text
        for tr in soup(html).select('[data-testid="event-row"]'):
            rows.append(
                {
                    "id": tr["data-event-id"],
                    "price": Decimal(tr.select_one('[data-testid="event-price"]').get_text().lstrip("$").replace(",", "")),
                }
            )
        if "Next" not in (text_of(html, "pager") or ""):
            return rows
        page += 1


def test_SR01_search_is_case_insensitive(client):
    assert sorted(names(client.get("/events?q=JAZZ").text)) == ["Chicago Jazz Weekend", "Jazz on the Lake"]


def test_SR02_filters_combine(client):
    assert names(client.get("/events?city=Chicago&category=Comedy").text) == ["Sketch Night", "Halloween Horror Comedy"]


def test_SR03_no_results(client):
    html = client.get("/events?q=zzz").text
    assert names(html) == [] and text_of(html, "result-count") == "0 events found"


def test_SR04_started_events_not_listed(client, clock):
    clock.set(datetime(2027, 1, 16, 12, 0, tzinfo=UTC))  # gala starts 2027-01-16 00:30 UTC
    rows = walk(client, "")
    assert len(rows) == 25
    assert "Winter Strings Gala" not in client.get("/events?q=winter").text


def test_BVA_S04_event_disappears_after_start(app, client, clock):
    clock.set(before(app, "Laugh Track Live", -timedelta(minutes=1)))
    assert names(client.get("/events?q=laugh+track").text) == []


def test_PG01_default_sort_by_date(app, client):
    ids = [r["id"] for r in walk(client, "")]
    starts = [app.state.store.events[int(i)].start_utc for i in ids]
    assert starts == sorted(starts)


def test_PG02_sort_by_price_lowest_first(client):
    prices = [r["price"] for r in walk(client, "sort=price")]
    assert prices == sorted(prices), prices


@pytest.mark.parametrize("sort", ["date", "price"])
def test_PG03_every_event_on_exactly_one_page(client, sort):
    ids = [r["id"] for r in walk(client, f"sort={sort}")]
    assert len(ids) == 26 and len(set(ids)) == 26
    assert "Page 1 of 3" in client.get(f"/events?sort={sort}").text


@pytest.mark.parametrize(
    ("tid", "event", "expected"),
    [
        ("EP-TZ-01", "Winter Strings Gala", "Fri 15 Jan 2027, 7:30 PM EST"),
        ("EP-TZ-02", "Summer Symphony", "Sat 17 Jul 2027, 7:30 PM EDT"),
        ("EP-TZ-03", "Jazz on the Lake", "Fri 12 Feb 2027, 7:00 PM CST"),
        ("EP-TZ-04", "Mountain Echoes", "Sat 20 Mar 2027, 6:30 PM MDT"),
        ("EP-TZ-05", "Saguaro Sessions", "Fri 2 Jul 2027, 8:00 PM MST"),
        ("EP-TZ-06", "Improv Under the Stars", "Sat 24 Jul 2027, 8:00 PM PDT"),
    ],
)
def test_start_time_in_venue_local_time(app, client, tid, event, expected):
    html = client.get(f"/events/{event_id(app, event)}").text
    assert text_of(html, "event-when") == expected, tid
