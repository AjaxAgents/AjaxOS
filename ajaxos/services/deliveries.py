"""Delivery booking rules, ported from the Granted gate-control app.

ELI5: Before a truck is allowed on site, its booking is checked against fixed
rules: enough notice, gate open that day, room left in that time slot, the
material is for work that's actually coming up soon, and so on. Every check runs
(so a rejection lists ALL the problems at once), each has a code (R05, F02...)
that matches Granted's docs/business-rules.md, and the outcome is:
  any "reject"  -> Rejected
  else any "review" -> Needs review (a project admin decides)
  else -> Approved
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


@dataclass
class SiteRules:
    """Per-project settings (Granted defaults)."""

    min_notice_hours: int = 48
    max_days_before_install: int = 7
    gate_open: str = "06:00"
    gate_close: str = "16:00"
    work_days: tuple[str, ...] = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
    slot_minutes: int = 60
    trucks_per_slot: dict[str, int] = field(default_factory=lambda: {"Gate 1": 2, "Gate 2": 1})
    max_pallets: int = 20
    duplicate_window_days: int = 7


@dataclass
class Booking:
    """One delivery request as the rules see it: who, what, which gate, when, how many pallets, the site contact, the
    activity it feeds and why it's early (if it is)."""
    company: str
    material: str
    gate: str
    delivery_date: date
    slot_start: str
    pallets: int
    contact_name: str
    contact_phone: str
    activity_id: int | None = None
    early_reason: str = ""


def _minutes(hhmm: str) -> int:
    """'07:30' -> 450 minutes after midnight, so time slots can be compared."""
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def evaluate(b: Booking, rules: SiteRules, existing: list[dict], activities: dict[int, dict], now: datetime) -> dict:
    """Run every check on a booking request.

    existing    other live bookings on the project: dicts with gate, delivery_date, slot_start, company, activity_id, status
    activities  look-ahead activities by id: dicts with code, name, start (date), finish (date)
    """
    checks: list[dict] = []

    def add(code: str, ok: bool, severity: str, message: str) -> None:
        """Record one rule's verdict (pass, or a warning/rejection with its reason)."""
        checks.append({"code": code, "ok": ok, "severity": "pass" if ok else severity, "message": message})

    # R01 required information
    digits = "".join(ch for ch in b.contact_phone if ch.isdigit())
    missing = [n for n, v in (("company", b.company), ("material", b.material), ("gate", b.gate),
                              ("contact name", b.contact_name)) if not str(v).strip()]
    if len(digits) != 10:
        missing.append("10-digit phone")
    add("R01", not missing, "reject", "All required information is present." if not missing else f"Missing: {', '.join(missing)}.")

    # R03 activity is in the look-ahead
    act = activities.get(b.activity_id) if b.activity_id else None
    add("R03", act is not None, "reject",
        f"Feeds {act['code']} {act['name']}." if act else "Pick the look-ahead activity this material is for.")

    # R05 notice
    slot_dt = datetime.combine(b.delivery_date, datetime.min.time()) + timedelta(minutes=_minutes(b.slot_start))
    notice_ok = slot_dt >= now + timedelta(hours=rules.min_notice_hours)
    add("R05", notice_ok, "reject",
        f"Booked at least {rules.min_notice_hours} hours ahead." if notice_ok
        else f"Needs {rules.min_notice_hours} hours' notice; the earliest allowed slot is {(now + timedelta(hours=rules.min_notice_hours)):%a %b %d %H:%M}.")

    # R06 gate open
    weekday = WEEKDAYS[b.delivery_date.weekday()]
    start = _minutes(b.slot_start)
    in_hours = _minutes(rules.gate_open) <= start and start + rules.slot_minutes <= _minutes(rules.gate_close)
    gate_ok = weekday in rules.work_days and in_hours
    add("R06", gate_ok, "reject",
        f"Gate is open {weekday} {rules.gate_open}-{rules.gate_close}." if gate_ok
        else f"The gate takes deliveries {', '.join(rules.work_days)} {rules.gate_open}-{rules.gate_close}.")

    # R07 slot has room
    live = [e for e in existing if e.get("status") in ("Approved", "Needs review")]
    in_slot = [e for e in live if e["gate"] == b.gate and e["delivery_date"] == b.delivery_date and e["slot_start"] == b.slot_start]
    cap = rules.trucks_per_slot.get(b.gate, 1)
    add("R07", len(in_slot) < cap, "reject",
        f"{cap - len(in_slot)} of {cap} truck spaces left in this slot." if len(in_slot) < cap
        else f"{b.gate} {b.slot_start} is full ({cap} trucks). Pick another slot.")

    if act:
        # R09 before the activity finishes
        before_finish = act.get("finish") is None or b.delivery_date <= act["finish"]
        add("R09", before_finish, "reject",
            "Arrives before the activity finishes." if before_finish else f"{act['code']} finishes {act['finish']:%b %d}; this arrives after it.")
        # R10 / F01 within 7 days of install
        days_early = (act["start"] - b.delivery_date).days if act.get("start") else 0
        if days_early <= rules.max_days_before_install:
            add("R10", True, "pass", f"Arrives {max(days_early, 0)} days before install (limit {rules.max_days_before_install}).")
        elif b.early_reason.strip():
            add("F01", False, "review", f"Arrives {days_early} days before install; reason given, so a project admin reviews it.")
        else:
            add("R10", False, "reject", f"Arrives {days_early} days before install (limit {rules.max_days_before_install}). Give a reason or book later.")

    # F02 normal size
    add("F02", b.pallets <= rules.max_pallets, "review",
        f"{b.pallets} pallets." if b.pallets <= rules.max_pallets else f"{b.pallets} pallets is over {rules.max_pallets}; a project admin reviews it.")

    # F03 not a repeat
    window = timedelta(days=rules.duplicate_window_days)
    dup = [e for e in live if e["company"].lower() == b.company.lower() and e.get("activity_id") == b.activity_id
           and b.activity_id and abs(e["delivery_date"] - b.delivery_date) <= window]
    add("F03", not dup, "review", "No repeat booking found." if not dup
        else f"{b.company} already has a delivery for this activity within {rules.duplicate_window_days} days.")

    if any(c["severity"] == "reject" for c in checks):
        outcome = "Rejected"
    elif any(c["severity"] == "review" for c in checks):
        outcome = "Needs review"
    else:
        outcome = "Approved"
    return {"outcome": outcome, "checks": checks}
