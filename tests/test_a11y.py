"""NF-1: every visible form control has a programmatic label (NF1-01)."""

import pytest
from conftest import event_id, soup


def unlabeled(html: str) -> list[str]:
    s = soup(html)
    labelled = {lbl.get("for") for lbl in s.find_all("label")}
    bad = []
    for el in s.select("main input, main select, main textarea"):
        if el.get("type") in ("hidden", "submit"):
            continue
        if el.get("id") in labelled or el.get("aria-label") or el.get("aria-labelledby"):
            continue
        bad.append(el.get("name") or str(el)[:40])
    return bad


@pytest.mark.parametrize("path", ["/signup", "/login", "/events"])
def test_NF1_01_public_forms_labelled(client, path):
    assert unlabeled(client.get(path).text) == []


def test_NF1_01_booking_form_labelled(app, shopper):
    html = shopper.c.get(f"/events/{event_id(app, 'Laugh Track Live')}/book").text
    assert unlabeled(html) == []
