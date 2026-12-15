"""Pricing and refund rules (requirements sections 3.1 and 5.1)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from .defects import Defects

CENT = Decimal("0.01")
FEE_RATE = Decimal("0.125")
GROUP_MIN_QTY = 6
GROUP_RATE = Decimal("0.15")
MAX_QTY = 8
SALES_CLOSE_BEFORE = timedelta(hours=2)
FULL_REFUND_BEFORE = timedelta(days=7)
NO_CANCEL_WITHIN = timedelta(hours=48)


def round_cents(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


def money(x: Decimal) -> str:
    return f"${x:,.2f}"


class PricingError(ValueError):
    pass


@dataclass(frozen=True)
class Quote:
    unit_price: Decimal
    quantity: int
    subtotal: Decimal
    discount: Decimal
    discount_label: str
    ticket_amount: Decimal
    fee: Decimal
    total: Decimal


def _promo_discount(code: str, subtotal: Decimal) -> tuple[Decimal, str]:
    if code == "SAVE10":
        return round_cents(subtotal * Decimal("0.10")), "Promo SAVE10 (10%)"
    if code == "FLAT5":
        if subtotal < Decimal("50.00"):
            raise PricingError("FLAT5 needs a subtotal of at least $50.00.")
        return Decimal("5.00"), "Promo FLAT5 ($5 off)"
    raise PricingError(f"Promo code '{code}' is not valid.")


def quote(unit_price: Decimal, quantity: int, promo: str, defects: Defects) -> Quote:
    subtotal = round_cents(unit_price * quantity)
    candidates: list[tuple[Decimal, str]] = []
    code = promo.strip().upper()
    if code:
        candidates.append(_promo_discount(code, subtotal))
    if quantity >= GROUP_MIN_QTY:
        candidates.append((round_cents(subtotal * GROUP_RATE), "Group discount (15%)"))

    if not candidates:
        discount, label = Decimal("0.00"), ""
    elif defects.on("D13"):
        discount = sum((d for d, _ in candidates), Decimal("0.00"))
        label = " + ".join(lbl for _, lbl in candidates)
    else:
        discount, label = max(candidates, key=lambda c: c[0])

    ticket_amount = subtotal - discount
    raw_fee = ticket_amount * FEE_RATE
    fee = (raw_fee / CENT).to_integral_value(rounding=ROUND_DOWN) * CENT if defects.on("D02") else round_cents(raw_fee)
    return Quote(unit_price, quantity, subtotal, discount, label, ticket_amount, fee, ticket_amount + fee)


@dataclass(frozen=True)
class RefundDecision:
    allowed: bool
    amount: Decimal
    rule: str


def refund_for_customer_cancel(
    start: datetime, now: datetime, ticket_amount: Decimal, total: Decimal, defects: Defects
) -> RefundDecision:
    """Customer-initiated cancellation. Organiser cancellations always refund ``total``."""
    remaining = start - now
    if remaining <= timedelta(0):
        return RefundDecision(False, Decimal("0.00"), "The event has started; the booking is completed.")
    if remaining >= FULL_REFUND_BEFORE:
        amount = total if defects.on("D09") else ticket_amount
        return RefundDecision(True, amount, "7 days or more before the event: full ticket refund")
    if remaining >= NO_CANCEL_WITHIN:
        return RefundDecision(True, round_cents(ticket_amount / 2), "48 hours to 7 days before the event: 50% refund")
    return RefundDecision(False, Decimal("0.00"), "Cancellations within 48 hours of the event are not permitted.")
