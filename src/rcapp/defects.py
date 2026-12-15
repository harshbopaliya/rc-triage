"""Seeded-defect switches.

The release candidate (``RC=1``) and the fixed build (``RC=0``, the default) are the same code. Each
seeded defect is guarded by ``defects.on("Dnn")``. ``RC_BUGS=D01,D05`` turns on a chosen subset, which
``scripts/detection_matrix.py`` uses to measure which tests catch which defect.

The full list with descriptions is in ``docs/seeded_defects.md``.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

ALL_DEFECTS: dict[str, str] = {
    "D01": "Quantity 8 rejected (upper bound off by one)",
    "D02": "Service fee truncated instead of rounded half-up",
    "D03": "Start time ignores daylight saving time",
    "D04": "Stored XSS: attendee name rendered unescaped on receipt",
    "D05": "Any logged-in user can view any receipt (IDOR)",
    "D06": "Double submit creates two bookings",
    "D07": "Booking form inputs have no labels",
    "D08": "Invalid page parameter shows a stack trace",
    "D09": "Refund at >= 7 days includes the non-refundable service fee",
    "D10": "Sort by price sorts as text",
    "D11": "Order history pages 2+ start one order early (duplicate; oldest order lost when the count is a multiple of 5)",
    "D12": "Typos on booking page ('Cancelation polcy', 'confirmd')",
    "D13": "Promo code and group discount stack",
    "D14": "Sales stay open until the event starts, not 2 hours before",
    "D15": "Booking can exceed remaining tickets (oversell)",
}


@dataclass(frozen=True)
class Defects:
    enabled: frozenset[str] = field(default_factory=frozenset)

    def on(self, defect_id: str) -> bool:
        return defect_id in self.enabled

    @classmethod
    def none(cls) -> Defects:
        return cls(frozenset())

    @classmethod
    def all(cls) -> Defects:
        return cls(frozenset(ALL_DEFECTS))

    @classmethod
    def from_env(cls) -> Defects:
        subset = os.environ.get("RC_BUGS", "").strip()
        if subset:
            ids = {s.strip().upper() for s in subset.split(",") if s.strip()}
            unknown = ids - set(ALL_DEFECTS)
            if unknown:
                raise ValueError(f"unknown defect ids in RC_BUGS: {sorted(unknown)}")
            return cls(frozenset(ids))
        if os.environ.get("RC", "0").strip() == "1":
            return cls.all()
        return cls.none()

    @property
    def label(self) -> str:
        if not self.enabled:
            return "fixed"
        if self.enabled == frozenset(ALL_DEFECTS):
            return "RC1"
        return "RC subset " + ",".join(sorted(self.enabled))
