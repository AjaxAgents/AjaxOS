"""Synthetic CMiC export rows shared by the underbilling tests (the same made-up jobs BGI's tests use)."""
from __future__ import annotations

import json
from datetime import date

HEADER = ["BU_CODE", "JOB_CODE", "JOB_NAME", "PX", "RD", "RD_2", "CONTRACT_VALUE", "START_DATE", "COST_TO_DATE", "BILLED_TO_DATE",
          "UNDERBILLED_AMOUNT", "OVERBILLED_AMOUNT", "BILLING_POSITION", "NET_BILL_AMOUNT", "AR_PAID_AMOUNT", "AR_OUTSTANDING_AMOUNT",
          "AP_PAID_AMOUNT", "PAID_AMOUNT_VOUCHER", "PAID_AMOUNT_NON_VOUCHER", "AP_OUTSTANDING_AMOUNT", "AP_OPEN_COUNT", "CASH_POSITION",
          "CASH_POSITION_PERCENT", "AP_CALCULATION_DATE", "JOB_AND_SUBJOB_COUNT", "SUBJOB_DETAIL"]


def sub(code, name, **o):
    cost, billed = o.get("cost", 0), o.get("billed", 0)
    v = [code, name, "I", None, o.get("contract", 0), None, None, None, None, None, None, cost, billed, cost - billed,
         o.get("netBill", 0), 0, o.get("arPaid", 0), o.get("arOut", 0), o.get("apPaid", 0), o.get("apV", 0), o.get("apNV", 0),
         o.get("apOut", 0), o.get("apOpen", 0), None, None, None]
    return {"v": {"f": [{"v": None if x is None else _js_str(x)} for x in v]}}


def _js_str(x):
    """String(x) as JavaScript writes numbers (5000.5 -> '5000.5', 600000 -> '600000')."""
    return str(int(x)) if isinstance(x, float) and x.is_integer() else str(x)


def job_row(code, name, px, start, subs, **over):
    def s(i):
        return sum(float(x["v"]["f"][i]["v"]) for x in subs)
    cost, billed, ar_paid, ar_out, ap_paid = s(11), s(12), s(16), s(17), s(18)
    row = {"BU_CODE": "500", "JOB_CODE": code, "JOB_NAME": name, "PX": px, "RD": "R", "RD_2": None, "CONTRACT_VALUE": s(4),
           "START_DATE": start, "COST_TO_DATE": cost, "BILLED_TO_DATE": billed, "UNDERBILLED_AMOUNT": cost - billed,
           "OVERBILLED_AMOUNT": billed - cost, "BILLING_POSITION": "X", "NET_BILL_AMOUNT": s(14), "AR_PAID_AMOUNT": ar_paid,
           "AR_OUTSTANDING_AMOUNT": ar_out, "AP_PAID_AMOUNT": ap_paid, "PAID_AMOUNT_VOUCHER": s(19), "PAID_AMOUNT_NON_VOUCHER": s(20),
           "AP_OUTSTANDING_AMOUNT": s(21), "AP_OPEN_COUNT": s(22), "CASH_POSITION": ar_paid - ap_paid,
           "CASH_POSITION_PERCENT": (ar_paid - ap_paid) / s(4) if s(4) else None, "AP_CALCULATION_DATE": 46326,  # 2026-10-31
           "JOB_AND_SUBJOB_COUNT": len(subs), "SUBJOB_DETAIL": json.dumps({"v": subs}), **over}
    return [row[h] for h in HEADER]


def D(iso):
    return (date.fromisoformat(iso) - date(1970, 1, 1)).days + 25569


def sample_rows():
    return [HEADER,
            job_row("1000", "Alpha Tower", "Pat Lee", D("2025-01-15"), [
                sub("1000", "Alpha Tower", contract=1000000, cost=600000, billed=450000, netBill=450000, arPaid=400000, arOut=50000, apPaid=300000, apV=300000),
                sub("100002", "Alpha Tower - GC's", apPaid=50000, apNV=50000),
                sub("100003", "Alpha Tower - Trades", apPaid=150000, apV=150000, apOut=20000, apOpen=3),
                sub("100006", "Alpha Tower - Insurances", apPaid=10000, apNV=10000)]),
            job_row("2000", "Beta School", "Sam Roy", D("2027-02-01"), [sub("2000", "Beta School", contract=500000, cost=40000, billed=0)]),
            job_row("3000", "Gamma Clinic", "Pat Lee", D("2026-03-01"), [sub("3000", "Gamma Clinic", contract=200000, cost=5000.5, billed=1000.25)]),
            job_row("4000", "Delta Lab", "Sam Roy", D("2026-03-01"), [sub("4000", "Delta Lab", contract=100000, cost=0, billed=900000, apPaid=70000, apV=70000)])]
