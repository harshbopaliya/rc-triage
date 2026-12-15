"""In-memory data store, seeded with a demo catalogue. One store per app instance."""

from __future__ import annotations

import hashlib
import secrets
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

VENUES = {
    "Harbor Hall": ("New York", "America/New_York"),
    "The Lantern": ("New York", "America/New_York"),
    "Lakeshore Arena": ("Chicago", "America/Chicago"),
    "Second Act Theatre": ("Chicago", "America/Chicago"),
    "Red Mesa Amphitheater": ("Denver", "America/Denver"),
    "Saguaro Room": ("Phoenix", "America/Phoenix"),
    "Sunset Bowl": ("Los Angeles", "America/Los_Angeles"),
}

# (name, category, venue, local start "YYYY-MM-DD HH:MM", price, capacity)
CATALOGUE: list[tuple[str, str, str, str, str, int]] = [
    ("Winter Strings Gala", "Concert", "Harbor Hall", "2027-01-15 19:30", "45.00", 300),
    ("Open Mic Madness", "Comedy", "The Lantern", "2027-01-22 20:00", "13.99", 80),
    ("Hamlet Reimagined", "Theatre", "Second Act Theatre", "2027-02-05 19:00", "62.50", 200),
    ("Jazz on the Lake", "Concert", "Lakeshore Arena", "2027-02-12 19:00", "38.75", 500),
    ("Laugh Track Live", "Comedy", "Sunset Bowl", "2027-02-20 21:00", "25.00", 150),
    ("Desert Blues Night", "Concert", "Saguaro Room", "2027-03-06 20:00", "29.99", 120),
    ("Mountain Echoes", "Concert", "Red Mesa Amphitheater", "2027-03-20 18:30", "55.00", 900),
    ("The Glass Menagerie", "Theatre", "Second Act Theatre", "2027-04-02 19:30", "48.00", 200),
    ("Stand-Up Showcase", "Comedy", "The Lantern", "2027-04-16 20:30", "8.50", 80),
    ("Indie Spring Fest", "Concert", "Sunset Bowl", "2027-05-01 17:00", "120.00", 1000),
    ("Brass and Bass", "Concert", "Harbor Hall", "2027-05-14 20:00", "100.00", 300),
    ("Sketch Night", "Comedy", "Lakeshore Arena", "2027-05-29 20:00", "19.95", 400),
    ("Midsummer Night's Dream", "Theatre", "Red Mesa Amphitheater", "2027-06-18 19:00", "35.00", 900),
    ("Saguaro Sessions", "Concert", "Saguaro Room", "2027-07-02 20:00", "27.50", 120),
    ("Summer Symphony", "Concert", "Harbor Hall", "2027-07-17 19:30", "75.00", 300),
    ("Improv Under the Stars", "Comedy", "Sunset Bowl", "2027-07-24 20:00", "22.00", 150),
    ("Rock the Rockies", "Concert", "Red Mesa Amphitheater", "2027-08-07 18:00", "89.00", 900),
    ("Chicago Jazz Weekend", "Concert", "Lakeshore Arena", "2027-08-14 19:30", "41.25", 500),
    ("Les Miserables", "Theatre", "Second Act Theatre", "2027-09-03 19:00", "95.00", 200),
    ("Late Night Laughs", "Comedy", "The Lantern", "2027-09-17 22:00", "15.00", 80),
    ("Harvest Folk Festival", "Concert", "Red Mesa Amphitheater", "2027-10-02 16:00", "33.00", 900),
    ("Phantom Echoes", "Theatre", "Sunset Bowl", "2027-10-15 19:30", "110.00", 150),
    ("Halloween Horror Comedy", "Comedy", "Lakeshore Arena", "2027-10-30 21:00", "18.00", 400),
    ("Intimate Acoustic Set", "Concert", "Saguaro Room", "2027-11-12 20:00", "60.00", 3),
    ("Nutcracker Matinee", "Theatre", "Harbor Hall", "2027-12-11 14:00", "52.00", 300),
    ("New Year's Eve Countdown", "Concert", "Lakeshore Arena", "2027-12-31 22:00", "150.00", 500),
]

ADMIN_EMAIL = "admin@stagepass.test"
ADMIN_PASSWORD = "admin-pass-123"  # test credential for the demo admin account


def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 50_000)


@dataclass
class User:
    id: int
    name: str
    email: str
    salt: bytes
    pw_hash: bytes
    is_admin: bool = False

    def check(self, password: str) -> bool:
        return secrets.compare_digest(hash_password(password, self.salt), self.pw_hash)


@dataclass
class Event:
    id: int
    name: str
    category: str
    venue: str
    city: str
    tz: str
    start_utc: datetime
    price: Decimal
    capacity: int
    sold: int = 0
    cancelled: bool = False

    @property
    def remaining(self) -> int:
        return self.capacity - self.sold


@dataclass
class Booking:
    id: int
    user_id: int
    event_id: int
    attendee: str
    quantity: int
    unit_price: Decimal
    subtotal: Decimal
    discount: Decimal
    discount_label: str
    ticket_amount: Decimal
    fee: Decimal
    total: Decimal
    created_utc: datetime
    status: str = "Confirmed"  # Confirmed | Cancelled | Refunded (by organiser)
    refund: Decimal = Decimal("0.00")

    @property
    def reference(self) -> str:
        return f"SP{100000 + self.id}"


@dataclass
class Store:
    users: dict[int, User] = field(default_factory=dict)
    sessions: dict[str, int] = field(default_factory=dict)
    events: dict[int, Event] = field(default_factory=dict)
    bookings: dict[int, Booking] = field(default_factory=dict)
    # form token -> (user_id, event_id, booking_id or None)
    form_tokens: dict[str, tuple[int, int, int | None]] = field(default_factory=dict)
    lock: threading.RLock = field(default_factory=threading.RLock)
    _seq: int = 0

    def next_id(self) -> int:
        self._seq += 1
        return self._seq

    def add_user(self, name: str, email: str, password: str, is_admin: bool = False) -> User:
        salt = secrets.token_bytes(16)
        u = User(len(self.users) + 1, name, email.strip().lower(), salt, hash_password(password, salt), is_admin)
        self.users[u.id] = u
        return u

    def user_by_email(self, email: str) -> User | None:
        email = email.strip().lower()
        return next((u for u in self.users.values() if u.email == email), None)

    def add_event(self, name: str, category: str, venue: str, local_start: str, price: str, capacity: int) -> Event:
        city, tz = VENUES[venue]
        local = datetime.strptime(local_start, "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(tz))
        ev = Event(len(self.events) + 1, name, category, venue, city, tz, local.astimezone(UTC), Decimal(price), capacity)
        self.events[ev.id] = ev
        return ev


def seeded_store() -> Store:
    s = Store()
    s.add_user("Stagepass Admin", ADMIN_EMAIL, ADMIN_PASSWORD, is_admin=True)
    for row in CATALOGUE:
        s.add_event(*row)
    return s
