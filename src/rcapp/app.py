"""Stagepass: event-ticket booking web app (server-rendered, FastAPI + Jinja2).

``create_app()`` builds the fixed build by default; ``RC=1`` (or ``create_app(defects=Defects.all())``)
builds the release candidate with the seeded defects switched on.
"""

from __future__ import annotations

import math
import re
import secrets
import traceback
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates

from .defects import Defects
from .pricing import MAX_QTY, SALES_CLOSE_BEFORE, PricingError, money, quote, refund_for_customer_cancel
from .store import Booking, Event, Store, User, seeded_store
from .timefmt import venue_time

EVENTS_PER_PAGE = 10
ORDERS_PER_PAGE = 5
SESSION_COOKIE = "sp_session"
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class BadRequest(Exception):
    def __init__(self, message: str):
        self.message = message


def create_app(defects: Defects | None = None, clock: Callable[[], datetime] | None = None) -> FastAPI:
    defects = defects if defects is not None else Defects.from_env()
    app = FastAPI(title="Stagepass", docs_url=None, redoc_url=None, openapi_url=None)
    store: Store = seeded_store()
    app.state.store = store
    app.state.defects = defects
    app.state.clock = clock or (lambda: datetime.now(UTC))
    templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
    templates.env.globals["bug"] = defects.on
    templates.env.globals["build_label"] = defects.label
    templates.env.filters["money"] = money

    def now() -> datetime:
        return app.state.clock()

    def current_user(request: Request) -> User | None:
        token = request.cookies.get(SESSION_COOKIE)
        uid = store.sessions.get(token or "")
        return store.users.get(uid) if uid else None

    def render(request: Request, name: str, status: int = 200, **ctx: Any) -> HTMLResponse:
        ctx.setdefault("user", current_user(request))
        return templates.TemplateResponse(request, name, ctx, status_code=status)

    def login_redirect(request: Request) -> RedirectResponse:
        return RedirectResponse(f"/login?next={request.url.path}", status_code=303)

    def start_session(resp: Response, user: User) -> None:
        token = secrets.token_urlsafe(24)
        store.sessions[token] = user.id
        resp.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax")

    def event_view(ev: Event) -> dict[str, Any]:
        return {"ev": ev, "when": venue_time(ev.start_utc, ev.tz, defects)}

    def sales_open(ev: Event) -> tuple[bool, str]:
        if ev.cancelled:
            return False, "This event was cancelled by the organiser."
        close_at = ev.start_utc if defects.on("D14") else ev.start_utc - SALES_CLOSE_BEFORE
        if now() >= close_at:
            return False, "Ticket sales for this event have closed."
        if ev.remaining <= 0:
            return False, "This event is sold out."
        return True, ""

    def booking_status(b: Booking) -> str:
        ev = store.events[b.event_id]
        if b.status == "Confirmed" and now() >= ev.start_utc:
            return "Completed"
        return b.status

    def parse_page(raw: str | None) -> int:
        if raw is None or raw == "":
            return 1
        if defects.on("D08"):
            return max(1, int(raw))
        if not raw.isdigit() or int(raw) < 1:
            raise BadRequest("That page number isn't valid.")
        return int(raw)

    # ---------- error handling ----------
    @app.exception_handler(BadRequest)
    async def bad_request(request: Request, exc: BadRequest) -> HTMLResponse:
        return render(request, "error.html", status=400, message=exc.message, detail=None)

    @app.exception_handler(Exception)
    async def server_error(request: Request, exc: Exception) -> HTMLResponse:
        detail = "".join(traceback.format_exception(exc)) if defects.on("D08") else None
        return render(request, "error.html", status=500, message="Something went wrong on our side.", detail=detail)

    # ---------- accounts ----------
    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "build": defects.label}

    @app.get("/")
    def index() -> RedirectResponse:
        return RedirectResponse("/events", status_code=303)

    @app.get("/signup", response_class=HTMLResponse)
    def signup_form(request: Request) -> HTMLResponse:
        return render(request, "signup.html", errors=[], form={})

    @app.post("/signup", response_class=HTMLResponse)
    def signup(
        request: Request, name: str = Form(""), email: str = Form(""), password: str = Form("")
    ) -> Response:
        errors = []
        if not name.strip():
            errors.append("Display name is required.")
        if not EMAIL_RE.match(email.strip()):
            errors.append("Enter a valid email address.")
        elif store.user_by_email(email):
            errors.append("An account with that email already exists.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters.")
        if errors:
            return render(request, "signup.html", status=422, errors=errors, form={"name": name, "email": email})
        with store.lock:
            user = store.add_user(name.strip(), email, password)
        resp = RedirectResponse("/events", status_code=303)
        start_session(resp, user)
        return resp

    @app.get("/login", response_class=HTMLResponse)
    def login_form(request: Request, next: str = "/events") -> HTMLResponse:
        return render(request, "login.html", error=None, next=next)

    @app.post("/login", response_class=HTMLResponse)
    def login(request: Request, email: str = Form(""), password: str = Form(""), next: str = Form("/events")) -> Response:
        user = store.user_by_email(email)
        if not user or not user.check(password):
            return render(request, "login.html", status=401, error="Invalid email or password", next=next)
        target = next if next.startswith("/") and not next.startswith("//") else "/events"
        resp = RedirectResponse(target, status_code=303)
        start_session(resp, user)
        return resp

    @app.post("/logout")
    def logout(request: Request) -> RedirectResponse:
        store.sessions.pop(request.cookies.get(SESSION_COOKIE, ""), None)
        resp = RedirectResponse("/events", status_code=303)
        resp.delete_cookie(SESSION_COOKIE)
        return resp

    # ---------- browsing ----------
    @app.get("/events", response_class=HTMLResponse)
    def events(
        request: Request, q: str = "", city: str = "", category: str = "", sort: str = "date", page: str | None = None
    ) -> HTMLResponse:
        page_no = parse_page(page)
        t = now()
        rows = [e for e in store.events.values() if e.start_utc > t]
        if q.strip():
            rows = [e for e in rows if q.strip().lower() in e.name.lower()]
        if city:
            rows = [e for e in rows if e.city == city]
        if category:
            rows = [e for e in rows if e.category == category]
        if sort == "price":
            rows.sort(key=(lambda e: (str(e.price), e.start_utc)) if defects.on("D10") else (lambda e: (e.price, e.start_utc)))
        else:
            rows.sort(key=lambda e: e.start_utc)
        pages = max(1, math.ceil(len(rows) / EVENTS_PER_PAGE))
        shown = rows[(page_no - 1) * EVENTS_PER_PAGE : page_no * EVENTS_PER_PAGE]
        cities = sorted({e.city for e in store.events.values()})
        return render(
            request,
            "events.html",
            items=[event_view(e) for e in shown],
            q=q,
            city=city,
            category=category,
            sort=sort,
            page=page_no,
            pages=pages,
            total=len(rows),
            cities=cities,
            categories=["Concert", "Comedy", "Theatre"],
        )

    def get_event(event_id: int) -> Event:
        ev = store.events.get(event_id)
        if not ev:
            raise BadRequest("We couldn't find that event.")
        return ev

    @app.get("/events/{event_id}", response_class=HTMLResponse)
    def event_detail(request: Request, event_id: int) -> HTMLResponse:
        ev = get_event(event_id)
        open_, reason = sales_open(ev)
        return render(request, "event.html", **event_view(ev), open=open_, reason=reason)

    # ---------- booking ----------
    def booking_form(request: Request, ev: Event, user: User, status: int = 200, errors=None, form=None) -> HTMLResponse:
        token = secrets.token_urlsafe(16)
        store.form_tokens[token] = (user.id, ev.id, None)
        open_, reason = sales_open(ev)
        return render(
            request,
            "book.html",
            status=status,
            **event_view(ev),
            open=open_,
            reason=reason,
            token=token,
            errors=errors or [],
            form=form or {},
            max_qty=MAX_QTY,
        )

    @app.get("/events/{event_id}/book", response_class=HTMLResponse)
    def book_form(request: Request, event_id: int) -> Response:
        user = current_user(request)
        if not user:
            return login_redirect(request)
        return booking_form(request, get_event(event_id), user)

    @app.post("/events/{event_id}/book", response_class=HTMLResponse)
    def book(
        request: Request,
        event_id: int,
        attendee: str = Form(""),
        quantity: str = Form(""),
        promo: str = Form(""),
        form_token: str = Form(""),
    ) -> Response:
        user = current_user(request)
        if not user:
            return login_redirect(request)
        ev = get_event(event_id)
        form = {"attendee": attendee, "quantity": quantity, "promo": promo}
        with store.lock:
            if not defects.on("D06"):
                entry = store.form_tokens.get(form_token)
                if not entry or entry[0] != user.id or entry[1] != ev.id:
                    return booking_form(request, ev, user, 400, ["This form has expired. Please try again."], form)
                if entry[2] is not None:  # already submitted: show the booking it created
                    return RedirectResponse(f"/orders/{entry[2]}", status_code=303)

            errors: list[str] = []
            open_, reason = sales_open(ev)
            if not open_:
                errors.append(reason)
            name = attendee.strip()
            if not 1 <= len(name) <= 60:
                errors.append("Attendee name is required (1-60 characters).")
            qty = 0
            q = quantity.strip()
            upper_ok = (lambda n: n < MAX_QTY) if defects.on("D01") else (lambda n: n <= MAX_QTY)
            if not q.isdigit() or not (int(q) >= 1 and upper_ok(int(q))):
                errors.append(f"Quantity must be a whole number from 1 to {MAX_QTY}.")
            else:
                qty = int(q)
                enough = ev.remaining > 0 if defects.on("D15") else qty <= ev.remaining
                if open_ and not enough:
                    errors.append(f"Only {ev.remaining} tickets are left.")
            qt = None
            if not errors:
                try:
                    qt = quote(ev.price, qty, promo, defects)
                except PricingError as e:
                    errors.append(str(e))
            if errors or qt is None:
                return booking_form(request, ev, user, 422, errors, form)

            b = Booking(
                id=store.next_id(),
                user_id=user.id,
                event_id=ev.id,
                attendee=name,
                quantity=qty,
                unit_price=qt.unit_price,
                subtotal=qt.subtotal,
                discount=qt.discount,
                discount_label=qt.discount_label,
                ticket_amount=qt.ticket_amount,
                fee=qt.fee,
                total=qt.total,
                created_utc=now(),
            )
            store.bookings[b.id] = b
            ev.sold += qty
            if form_token in store.form_tokens:
                store.form_tokens[form_token] = (user.id, ev.id, b.id)
        return RedirectResponse(f"/orders/{b.id}?new=1", status_code=303)

    # ---------- orders ----------
    @app.get("/orders", response_class=HTMLResponse)
    def orders(request: Request, page: str | None = None) -> Response:
        user = current_user(request)
        if not user:
            return login_redirect(request)
        page_no = parse_page(page)
        mine = sorted((b for b in store.bookings.values() if b.user_id == user.id), key=lambda b: b.id, reverse=True)
        pages = max(1, math.ceil(len(mine) / ORDERS_PER_PAGE))
        offset = (page_no - 1) * ORDERS_PER_PAGE
        if defects.on("D11") and page_no > 1:
            offset -= 1
        rows = [
            {"b": b, "ev": store.events[b.event_id], "status": booking_status(b)}
            for b in mine[offset : offset + ORDERS_PER_PAGE]
        ]
        return render(request, "orders.html", rows=rows, page=page_no, pages=pages)

    def get_booking_for(user: User, booking_id: int, enforce_owner: bool = True) -> Booking:
        b = store.bookings.get(booking_id)
        if not b or (enforce_owner and b.user_id != user.id and not user.is_admin):
            raise BadRequest("We couldn't find that order.")
        return b

    def receipt(request: Request, b: Booking, status: int = 200, message: str | None = None, error: str | None = None):
        ev = store.events[b.event_id]
        st = booking_status(b)
        preview = None
        if st == "Confirmed":
            preview = refund_for_customer_cancel(ev.start_utc, now(), b.ticket_amount, b.total, defects)
        return render(
            request,
            "receipt.html",
            status=status,
            b=b,
            **event_view(ev),
            status_label=st,
            preview=preview,
            new=request.query_params.get("new") == "1",
            message=message,
            error=error,
        )

    @app.get("/orders/{booking_id}", response_class=HTMLResponse)
    def order_detail(request: Request, booking_id: int) -> Response:
        user = current_user(request)
        if not user:
            return login_redirect(request)
        b = get_booking_for(user, booking_id, enforce_owner=not defects.on("D05"))
        return receipt(request, b)

    @app.post("/orders/{booking_id}/cancel", response_class=HTMLResponse)
    def cancel(request: Request, booking_id: int) -> Response:
        user = current_user(request)
        if not user:
            return login_redirect(request)
        with store.lock:
            b = get_booking_for(user, booking_id)
            ev = store.events[b.event_id]
            st = booking_status(b)
            if st != "Confirmed":
                return receipt(request, b, 409, error=f"This booking is {st.lower()} and cannot be cancelled.")
            decision = refund_for_customer_cancel(ev.start_utc, now(), b.ticket_amount, b.total, defects)
            if not decision.allowed:
                return receipt(request, b, 409, error=decision.rule)
            b.status = "Cancelled"
            b.refund = decision.amount
            ev.sold -= b.quantity
        return receipt(request, b, message=f"Booking cancelled. Refund: {money(b.refund)}")

    # ---------- organiser ----------
    @app.post("/admin/events/{event_id}/cancel", response_class=HTMLResponse)
    def admin_cancel(request: Request, event_id: int) -> Response:
        user = current_user(request)
        if not user:
            return login_redirect(request)
        if not user.is_admin:
            return render(request, "error.html", status=403, message="Only organisers can cancel events.", detail=None)
        with store.lock:
            ev = get_event(event_id)
            ev.cancelled = True
            for b in store.bookings.values():
                if b.event_id == ev.id and b.status == "Confirmed":
                    b.status = "Refunded"
                    b.refund = b.total
        return RedirectResponse(f"/events/{ev.id}", status_code=303)

    return app


app = create_app()
