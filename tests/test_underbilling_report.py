"""BGI's own engine tests, ported: the same synthetic jobs, the same expected answers.

ELI5: BGI (the Underbilling Report tool finance already uses) ships tests with made-up jobs and
the answers its engine must give. AjaxOS runs the same jobs through its port and must give the
same answers, so the two tools can never quietly disagree. All data here is fictional.
"""
from __future__ import annotations

import io
import json
import zipfile
from datetime import date
from decimal import Decimal

import pytest

from ajaxos.services import underbilling_report as ub
from ajaxos.services import xlsx

from tests_support import D, HEADER, job_row, sample_rows, sub  # noqa: E402,F401


# --------------------------------------------------------------------------- xlsx reader


def _workbook(deflate: bool) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED if deflate else zipfile.ZIP_STORED) as z:
        z.writestr("xl/workbook.xml", '<workbook xmlns:r="x"><sheets><sheet name="Other" sheetId="1" r:id="rId1"/><sheet name="UNDERBILLING_DATA" sheetId="2" r:id="rId2"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships><Relationship Id="rId1" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Target="worksheets/sheet2.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", "<sst><si><t>JOB_CODE</t></si><si><t>Smith &amp; Sons &lt;HQ&gt;</t></si><si><r><t>rich </t></r><r><t>text</t></r></si></sst>")
        z.writestr("xl/worksheets/sheet1.xml", '<worksheet><sheetData><row r="1"><c r="A1"><v>1</v></c></row></sheetData></worksheet>')
        z.writestr("xl/worksheets/sheet2.xml", '<worksheet><sheetData>'
                   '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>NAME</t></is></c></row>'
                   '<row r="2"><c r="A2" t="s"><v>1</v></c><c r="C2"><v>1234.56</v></c><c r="D2" t="s"><v>2</v></c><c r="E2" t="b"><v>1</v></c></row>'
                   "</sheetData></worksheet>")
    return buf.getvalue()


@pytest.mark.parametrize("deflate", [False, True])
def test_xlsx_reader_preferred_sheet_and_cell_types(deflate):
    wb = xlsx.read_workbook(_workbook(deflate), "UNDERBILLING_DATA")
    assert wb["sheet_name"] == "UNDERBILLING_DATA" and wb["sheet_names"] == ["Other", "UNDERBILLING_DATA"]
    assert wb["rows"][0] == ["JOB_CODE", "NAME"]
    assert wb["rows"][1] == ["Smith & Sons <HQ>", None, 1234.56, "rich text", True]


def test_xlsx_reader_falls_back_and_rejects_non_excel():
    assert xlsx.read_workbook(_workbook(True), "NOPE")["sheet_name"] == "Other"
    with pytest.raises(xlsx.XlsxError, match="not an Excel"):
        xlsx.read_workbook(b"%PDF-1.7 not a zip")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("hello.txt", "hi")
    with pytest.raises(xlsx.XlsxError, match="not an Excel workbook"):
        xlsx.read_workbook(buf.getvalue())


def test_xlsx_writer_round_trips_through_the_reader():
    rows = [["Job", "Amount", "When", "Share"], ["1000 Alpha & <Co>", 150000, date(2026, 10, 31), 0.25], ["", -7133.5, None, None]]
    data = xlsx.write_workbook([{"name": "Schedule", "rows": rows, "formats": ["text", "money", "date", "pct"], "widths": [30, 14, 12, 8]},
                                {"name": "About", "rows": [["Key", "Value"], ["Rules", "BGI E1-E7"]]}])
    wb = xlsx.read_workbook(data, "Schedule")
    assert wb["sheet_names"] == ["Schedule", "About"]
    assert wb["rows"][1] == ["1000 Alpha & <Co>", 150000, 46326, 0.25]  # dates come back as Excel serials
    assert wb["rows"][2] == [None, -7133.5]


def test_xlsx_writer_output_opens_in_an_independent_reader():
    openpyxl = pytest.importorskip("openpyxl")
    data = xlsx.write_workbook([{"name": "Schedule", "rows": [["Job", "Amount"], ["1000", 150000]], "formats": ["text", "money"]}])
    ws = openpyxl.load_workbook(io.BytesIO(data))["Schedule"]
    assert [[c.value for c in r] for r in ws.iter_rows()] == [["Job", "Amount"], ["1000", 150000]]


# --------------------------------------------------------------------------- primitives


def test_money_is_held_in_whole_cents():
    assert ub.cents(853117.23) == 85311723
    assert ub.cents("1,019,890.76") == 101989076
    assert ub.cents(0.1 + 0.2) == 30
    assert ub.cents(None) == 0
    assert ub.cents(-0.005) == 0
    assert ub.cents(Decimal("1250000.505")) == 125000051  # BigQuery NUMERIC: exact


def test_dates_from_excel_serials_and_text():
    assert ub.iso_date(46326) == "2026-10-31"
    assert ub.iso_date(45000.75) == "2023-03-15"
    assert ub.iso_date("2026-10-15 00:00:00") == "2026-10-15"
    assert ub.iso_date("12/14/26") == "2026-12-14"
    assert ub.iso_date("") is None
    assert ub.iso_date(date(2026, 11, 30)) == "2026-11-30"


@pytest.mark.parametrize("code,name,cat", [
    ("5000", "Job", "MAIN"), ("500003", "Job-GC's", "GC"), ("500002", "Job - GCs", "GC"), ("500003", "Job General Conditions", "GC"),
    ("500003", "Job - GRs", "GR"), ("500003", "Job General Req", "GR"), ("500003", "Job-GC's/GR's", "GCGR"),
    ("500003", "Job - GC's GRs", "GCGR"), ("500003", "Job - GC/GR", "GCGR"), ("500004", "Job-Trades", "TRADES"),
    ("500004", "Job Cost of Work", "TRADES"), ("500006", "Job - Insurances, etc", "INS"), ("500004", "Job - Non Reimb", "NR"),
    ("500006", "Job-NR", "NR"), ("500001", "Job-Precon", "PRECON"), ("500002", "Job-Payroll", "PAYROLL"), ("500002", "Job - PR", "PAYROLL"),
    ("500005", "Job-GMP", "FEE"), ("500070", "Job-ODP", "ODP"), ("500098", "Job-Ops Sec", "SEC"), ("500099", "Job", "SEC"),
    ("5000ES", "Job", "EST"), ("500009", "Job phase nine", "OTHER"),
])
def test_sub_jobs_sorted_into_ap_categories_by_name(code, name, cat):
    assert ub.categorize(code, name, "5000") == cat


# --------------------------------------------------------------------------- export


def test_export_derives_underbilling_and_cash_itself_and_checks_the_file():
    exp = ub.parse_export(sample_rows())
    assert len(exp.jobs) == 4 and exp.as_of == "2026-10-31"
    a = exp.by_code["1000"]
    assert a.under == 15000000 and a.cash == 400000_00 - 510000_00 and a.cash_pct == -0.11 and a.start_date == "2025-01-15"
    assert all(a.checks.values())
    d = exp.by_code["4000"]
    assert d.checks["P1"] is False and d.checks["P2"] is False


def test_a_wrong_figure_in_the_file_is_caught_not_trusted():
    rows = sample_rows()
    rows[1][HEADER.index("UNDERBILLED_AMOUNT")] = 999
    rows[1][HEADER.index("CASH_POSITION")] = 1
    a = ub.parse_export(rows).by_code["1000"]
    assert a.under == 15000000 and a.checks["E1"] is False and a.checks["E3"] is False


def test_missing_columns_and_empty_sheets_give_a_plain_error():
    with pytest.raises(ub.ReportError, match="Missing columns: .*COST_TO_DATE"):
        ub.parse_export([["JOB_CODE", "JOB_NAME"], ["1", "x"]])
    with pytest.raises(ub.ReportError, match="empty"):
        ub.parse_export([HEADER])


def test_ap_by_category_requested_categories_always_show_and_tie_out():
    ap = ub.ap_by_category(ub.parse_export(sample_rows()).by_code["1000"])
    by = {r["id"]: r for r in ap["rows"]}
    assert [r["id"] for r in ap["rows"]] == ["GC", "GR", "TRADES", "INS", "MAIN"]
    assert by["GC"]["ap_paid"] == 5000000 and by["GR"]["present"] is False
    assert by["TRADES"]["ap_out"] == 2000000 and by["TRADES"]["ap_open"] == 3 and by["INS"]["ap_paid"] == 1000000
    assert ap["total"] == 51000000 and abs(sum(r["share"] for r in ap["rows"]) - 1) < 1e-9


def test_bigquery_rows_with_struct_sub_jobs_read_the_same_as_the_spreadsheet():
    """Straight from BigQuery the sub-jobs arrive as structs, not JSON text; the answers must not change."""
    rows = sample_rows()
    records = []
    for r in rows[1:]:
        rec = dict(zip(HEADER, r))
        rec["SUBJOB_DETAIL"] = [dict(zip(ub.SUB_FIELDS, [f["v"] for f in e["v"]["f"]])) for e in json.loads(rec["SUBJOB_DETAIL"])["v"]]
        rec["START_DATE"] = date.fromisoformat(ub.iso_date(rec["START_DATE"]))
        rec["AP_CALCULATION_DATE"] = date(2026, 10, 31)
        records.append(rec)
    a, b = ub.parse_export(rows), ub.parse_records(records)
    assert [(j.code, j.under, j.cash, j.checks, [s["category"] for s in j.subs]) for j in a.jobs] == \
           [(j.code, j.under, j.cash, j.checks, [s["category"] for s in j.subs]) for j in b.jobs]


# --------------------------------------------------------------------------- schedule

CSV = "\r\n".join([
    "row_type,section,job_code,job_name,area_manager,project_executive,underbilling_2026-09-30,underbilling_2026-10-31,const_start,net_billing_2026-10,billed_to_date_pct,comment",
    'job,NOT_STARTED,2000,Beta School,Ann Wu,Sam Roy,"30,000","40,000",2027-02-01,0,0.0,',
    "subtotal,NOT_STARTED,,Subtotal,,,30000,40000,,,,",
    "small,SMALL,,Jobs under $10K,,,5000,4000,,,,",
    "subtotal,SMALL,,Subtotal,,,5000,4000,,,,",
    'job,IN_PROCESS,1000,Alpha Tower,Ann Wu,Pat Lee,100000,150000,2025-01-15,"(7,133)",45.0,"On hold, per owner"',
    "job,IN_PROCESS,9999,Not In Export,Ann Wu,Pat Lee,12000,-,2026-01-01,0,10.0,",
    "subtotal,IN_PROCESS,,Subtotal,,,112000,150000,,,,",
    "total,,,Total,,,147000,194000,,,,",
])


def test_schedule_parses_amounts_dates_quoted_commas_and_printed_totals():
    s = ub.parse_schedule(CSV)
    assert s["periods"] == ["2026-09-30", "2026-10-31"] and s["net_month"] == "2026-10" and len(s["lines"]) == 4
    assert s["lines"][0]["amounts"] == [30000, 40000] and s["lines"][2]["net_billing"] == -7133
    assert s["lines"][2]["comment"] == "On hold, per owner" and s["lines"][3]["amounts"] == [12000, 0]
    assert s["printed"]["total"] == [147000, 194000]
    with pytest.raises(ub.ReportError, match="does not look like an Underbilling Schedule"):
        ub.parse_schedule("a,b\n1,2")


def test_report_totals_change_ranking_section_rule_and_the_join_to_excel():
    rep = ub.build_report(ub.parse_schedule(CSV), ub.parse_export(sample_rows()))
    assert rep["as_of"] == "2026-10-31" and rep["total"] == [147000, 194000] and rep["total_ok"]
    assert all(s["sums_ok"] for s in rep["sections"]) and rep["matched"] == 2 and rep["job_lines"] == 3
    alpha = next(ln for ln in rep["lines"] if ln["code"] == "1000")
    assert (alpha["change"], alpha["rank"], alpha["section_ok"], alpha["excel_under_dollars"], alpha["excel_agrees"]) == (50000, 1, True, 150000, True)
    beta = next(ln for ln in rep["lines"] if ln["code"] == "2000")
    assert beta["section_ok"] and beta["excel_agrees"]
    assert next(ln for ln in rep["lines"] if ln["code"] == "9999")["excel"] is None
    assert next(c for c in rep["checks"] if c["id"] == "X0")["failed"] == 1
    assert rep["export_stale"] is False


def test_a_subtotal_that_does_not_add_up_is_reported():
    bad = CSV.replace("subtotal,IN_PROCESS,,Subtotal,,,112000,150000", "subtotal,IN_PROCESS,,Subtotal,,,112000,175000")
    rep = ub.build_report(ub.parse_schedule(bad), None)
    assert next(s for s in rep["sections"] if s["id"] == "IN_PROCESS")["sums_ok"] is False
    assert rep["total_ok"] is False and rep["checks"] is None


def test_excel_only_schedule_is_built_by_rule_from_the_export():
    exp = ub.parse_export(sample_rows())
    rep = ub.build_report(ub.schedule_from_exports(exp, exp.as_of), exp)
    assert rep["from_export"]
    by = {ln["id"]: ln for ln in rep["lines"]}
    assert (by["1000"]["section"], by["1000"]["current"]) == ("IN_PROCESS", 150000)
    assert (by["2000"]["section"], by["2000"]["current"]) == ("NOT_STARTED", 40000)
    assert by["SMALL"]["current"] == 4000  # Gamma (3,999.25 underbilled) rolls into small jobs, rounded to whole dollars
    assert "4000" not in by  # overbilled jobs are not listed
    assert rep["total"] == [194000]
    assert all(ln["excel_agrees"] for ln in rep["lines"] if ln["excel"])


def test_last_month_comes_from_last_months_stored_export():
    """AjaxOS addition (BGI's roadmap): S5 change, new and cleared lines without an issued schedule."""
    now = ub.parse_export(sample_rows())
    rows = sample_rows()
    rows[1][HEADER.index("BILLED_TO_DATE")] = 500000  # Alpha: 100,000 under last month
    rows[2][HEADER.index("COST_TO_DATE")] = 0  # Beta wasn't underbilled last month
    rows.append(job_row("5000", "Epsilon Depot", "Pat Lee", D("2025-06-01"), [sub("5000", "Epsilon Depot", contract=90000, cost=60000, billed=20000)]))
    before = ub.parse_export(rows)
    rep = ub.build_report(ub.schedule_from_exports(now, "2026-10-31", before, "2026-09-30"), now)
    by = {ln["id"]: ln for ln in rep["lines"]}
    assert rep["periods"] == ["2026-09-30", "2026-10-31"]
    assert (by["1000"]["previous"], by["1000"]["current"], by["1000"]["change"]) == (100000, 150000, 50000)
    assert by["2000"]["is_new"] and by["5000"]["is_cleared"] and by["5000"]["current"] == 0
    assert by["SMALL"]["amounts"] == [4000, 4000]
    assert rep["total_ok"]
