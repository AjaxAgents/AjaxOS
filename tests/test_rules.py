"""Tests for the ported business rules (BGI underbilling, Granted deliveries)."""
from datetime import date, datetime

from ajaxos.services.deliveries import Booking, SiteRules, evaluate
from ajaxos.services.underbilling import JobInput, build_schedule, evaluate_job


def job(**kw):
    base = dict(job_code="1000", job_name="Test", contract_value=100_000_00, cost_to_date=60_000_00, billed_to_date=50_000_00,
                ar_paid=40_000_00, ar_outstanding=10_000_00, ap_paid_voucher=30_000_00, ap_paid_non_voucher=5_000_00)
    base.update(kw)
    return JobInput(**base)


def test_bgi_formulas():
    r = evaluate_job(job())
    assert r.value("E1") == 10_000_00  # 60k cost - 50k billed
    assert r.value("E4") == 35_000_00
    assert r.value("E3") == 5_000_00  # 40k AR paid - 35k AP paid
    assert r.value("E5") == 50_000_00
    assert r.value("E7") == 5.0
    assert "$60,000.00 − $50,000.00 = $10,000.00" == r.figures["E1"].worked


def test_bgi_plausibility_flags():
    r = evaluate_job(job(cost_to_date=10_000_00, billed_to_date=120_000_00))
    assert {f["rule"] for f in r.flags} == {"P1", "P2"}


def test_schedule_small_jobs_and_sections():
    jobs = [job(job_code="A", cost_to_date=60_000_00, billed_to_date=50_000_00),  # 10,000 -> listed
            job(job_code="B", cost_to_date=55_000_00, billed_to_date=50_000_00),  # 5,000 -> small jobs
            job(job_code="C", cost_to_date=40_000_00, billed_to_date=50_000_00),  # overbilled -> not listed
            job(job_code="D", cost_to_date=80_000_00, billed_to_date=50_000_00, start_date=date(2030, 1, 1))]  # not started
    s = build_schedule(jobs, date(2026, 10, 31))
    assert [ln["job_code"] for ln in s["sections"]["IN_PROCESS"]["lines"]] == ["A"]
    assert [ln["job_code"] for ln in s["sections"]["NOT_STARTED"]["lines"]] == ["D"]
    assert s["small"]["amount"] == 5_000_00 and s["small"]["count"] == 1
    assert s["total"] == 10_000_00 + 30_000_00 + 5_000_00


def booking(**kw):
    base = dict(company="Summit", material="Studs", gate="Gate 1", delivery_date=date(2026, 3, 12), slot_start="08:00", pallets=4,
                contact_name="Pat", contact_phone="813-555-0101", activity_id=1)
    base.update(kw)
    return Booking(**base)


ACTS = {1: {"code": "A1", "name": "Framing", "start": date(2026, 3, 16), "finish": date(2026, 4, 10)}}
NOW = datetime(2026, 3, 9, 9, 0)  # Monday morning


def test_delivery_approved_when_all_rules_pass():
    assert evaluate(booking(), SiteRules(), [], ACTS, NOW)["outcome"] == "Approved"


def test_delivery_notice_and_gate_rules():
    res = evaluate(booking(delivery_date=date(2026, 3, 10)), SiteRules(), [], ACTS, NOW)
    assert res["outcome"] == "Rejected" and any(c["code"] == "R05" and not c["ok"] for c in res["checks"])
    sunday = evaluate(booking(delivery_date=date(2026, 3, 15)), SiteRules(), [], ACTS, NOW)
    assert any(c["code"] == "R06" and not c["ok"] for c in sunday["checks"])


def test_delivery_slot_full_and_review_flags():
    taken = [{"gate": "Gate 1", "delivery_date": date(2026, 3, 12), "slot_start": "08:00", "company": "X", "activity_id": 9, "status": "Approved"}] * 2
    assert evaluate(booking(), SiteRules(), taken, ACTS, NOW)["outcome"] == "Rejected"
    assert evaluate(booking(pallets=25), SiteRules(), [], ACTS, NOW)["outcome"] == "Needs review"


def test_delivery_too_early_needs_reason():
    early = booking(delivery_date=date(2026, 3, 4))  # 12 days before install
    now = datetime(2026, 3, 1, 9, 0)
    assert evaluate(early, SiteRules(), [], ACTS, now)["outcome"] == "Rejected"
    early.early_reason = "Supplier closes for inventory"
    assert evaluate(early, SiteRules(), [], ACTS, now)["outcome"] == "Needs review"
