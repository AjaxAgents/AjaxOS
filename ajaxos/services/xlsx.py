"""Read and write Excel .xlsx files with nothing but the Python standard library.

ELI5: an .xlsx file is a zip folder of small XML text files - one lists the sheets, one holds
the shared text, one per sheet holds the cells. Reading means unzipping and picking the cells
out; writing means making those few XML files and zipping them. Doing it ourselves (instead of
a big library) keeps AjaxOS installable anywhere, including the in-browser preview.

Reading returns plain rows: numbers stay numbers (dates arrive as Excel serial numbers, as in
the file), text is unescaped, booleans are True/False, empty cells are None. Same behaviour as
BGI's web/src/xlsx.js, so both tools read a CMiC export the same way.
"""
from __future__ import annotations

import io
import re
import zipfile
from datetime import date, datetime
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape

MAX_FILE_BYTES = 60 * 1024 * 1024
_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_REL_NS = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


class XlsxError(ValueError):
    """The file isn't a workbook we can read; the message says what to do."""


def _local(tag: str) -> str:
    """An XML tag without its namespace ('{...}row' -> 'row')."""
    return tag.rsplit("}", 1)[-1]


def _unescape_x(s: str) -> str:
    """Excel writes some characters as _x000D_; turn them back into the character."""
    return re.sub(r"_x([0-9A-Fa-f]{4})_", lambda m: chr(int(m.group(1), 16)), s)


def _text_of(el) -> str:
    """All the <t> text inside an element (shared strings can be split into rich-text runs)."""
    return _unescape_x("".join(t.text or "" for t in el.iter() if _local(t.tag) == "t"))


def _col_index(ref: str) -> int:
    """A cell reference's column as a number ('C7' -> 2, 'AA1' -> 26)."""
    n = 0
    for ch in ref:
        if not ch.isalpha():
            break
        n = n * 26 + (ord(ch.upper()) - 64)
    return n - 1


def read_workbook(data: bytes, preferred_sheet: str | None = None) -> dict:
    """{'sheet_name', 'sheet_names', 'rows'} for the preferred sheet (or the first one)."""
    if len(data) > MAX_FILE_BYTES:
        raise XlsxError("That file is larger than 60 MB, which is not a normal export.")
    if len(data) < 4 or data[:2] != b"PK":
        raise XlsxError("This is not an Excel .xlsx file. Export the report from Excel as .xlsx and try again.")
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
    except zipfile.BadZipFile as exc:
        raise XlsxError("This is not an Excel .xlsx file. Export the report from Excel as .xlsx and try again.") from exc
    if "xl/workbook.xml" not in names or "xl/_rels/workbook.xml.rels" not in names:
        raise XlsxError("This file is a ZIP but not an Excel workbook.")

    def xml(name: str):
        """Read one part of the .xlsx (it's a zip of XML files), or None if it isn't there."""
        return ET.fromstring(z.read(name)) if name in names else None

    rels = {r.get("Id"): r.get("Target") for r in xml("xl/_rels/workbook.xml.rels").iter() if _local(r.tag) == "Relationship"}
    sheets = []
    for s in xml("xl/workbook.xml").iter():
        if _local(s.tag) != "sheet":
            continue
        rid = s.get(f"{_REL_NS}id") or next((v for k, v in s.attrib.items() if k.endswith("id") and k != "sheetId"), None)
        target = rels.get(rid)
        if target:
            target = re.sub(r"^/?(xl/)?", "", target)
            sheets.append((s.get("name"), "xl/" + target))
    if not sheets:
        raise XlsxError("The workbook has no worksheets.")
    chosen = next((s for s in sheets if s[0] == preferred_sheet), sheets[0])

    shared = []
    sst = xml("xl/sharedStrings.xml")
    if sst is not None:
        shared = [_text_of(si) for si in sst if _local(si.tag) == "si"]

    sheet = xml(chosen[1])
    if sheet is None:
        raise XlsxError(f'The worksheet "{chosen[0]}" could not be read.')
    rows: list[list] = []
    for row in sheet.iter():
        if _local(row.tag) != "row":
            continue
        r_index = int(row.get("r", len(rows) + 1)) - 1
        while len(rows) < r_index:
            rows.append([])
        cells: list = []
        for c in row:
            if _local(c.tag) != "c":
                continue
            idx = _col_index(c.get("r", "")) if c.get("r") else len(cells)
            kind = c.get("t", "n")
            v = next((x for x in c if _local(x.tag) == "v"), None)
            value = None
            if kind == "inlineStr":
                is_ = next((x for x in c if _local(x.tag) == "is"), None)
                value = _text_of(is_) if is_ is not None else ""
            elif v is not None and v.text is not None:
                if kind == "s":
                    value = shared[int(v.text)] if int(v.text) < len(shared) else ""
                elif kind in ("str", "e"):
                    value = _unescape_x(v.text)
                elif kind == "b":
                    value = v.text.strip() == "1"
                else:
                    try:
                        num = float(v.text)
                        value = int(num) if num.is_integer() and "." not in v.text and "E" not in v.text.upper() else num
                    except ValueError:
                        value = v.text
            while len(cells) < idx:
                cells.append(None)
            if len(cells) == idx:
                cells.append(value)
            else:
                cells[idx] = value
        rows.append(cells)
    return {"sheet_name": chosen[0], "sheet_names": [s[0] for s in sheets], "rows": rows}


# --------------------------------------------------------------------------- writing

# Number formats people expect in a finance workbook. Index = style id used in the sheet XML.
_FORMATS = {"text": 0, "bold": 1, "money": 2, "money_bold": 3, "date": 4, "pct": 5, "int": 6, "cents": 7}


def _styles_xml() -> str:
    """The workbook's styles part: the number formats used (money, dates, percentages) and bold headers."""
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<styleSheet xmlns="{_NS[1:-1]}">'
        '<numFmts count="4">'
        '<numFmt numFmtId="164" formatCode="&quot;$&quot;#,##0;[Red]-&quot;$&quot;#,##0"/>'
        '<numFmt numFmtId="165" formatCode="yyyy-mm-dd"/>'
        '<numFmt numFmtId="166" formatCode="0.0%"/>'
        '<numFmt numFmtId="167" formatCode="&quot;$&quot;#,##0.00;[Red]-&quot;$&quot;#,##0.00"/>'
        "</numFmts>"
        '<fonts count="2"><font><sz val="11"/><name val="Calibri"/></font><font><b/><sz val="11"/><name val="Calibri"/></font></fonts>'
        '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
        '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>'
        '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
        '<cellXfs count="8">'
        '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
        '<xf numFmtId="0" fontId="1" fillId="0" borderId="0" xfId="0" applyFont="1"/>'
        '<xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        '<xf numFmtId="164" fontId="1" fillId="0" borderId="0" xfId="0" applyNumberFormat="1" applyFont="1"/>'
        '<xf numFmtId="165" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        '<xf numFmtId="166" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        '<xf numFmtId="3" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        '<xf numFmtId="167" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>'
        "</cellXfs>"
        '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>'
        "</styleSheet>"
    )


def _col_name(i: int) -> str:
    """A column number as letters (0 -> 'A', 26 -> 'AA')."""
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _serial(d: date) -> int:
    """A date as Excel's day number (days since 30 Dec 1899)."""
    return (d - date(1899, 12, 30)).days


def _cell(ref: str, value, fmt: str | None) -> str:
    """One cell's XML: numbers, dates, true/false or text, with the right format."""
    if value is None or value == "":
        return ""
    style = _FORMATS.get(fmt or "text", 0)
    s = f' s="{style}"' if style else ""
    if isinstance(value, bool):
        return f'<c r="{ref}" t="b"{s}><v>{int(value)}</v></c>'
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        style = _FORMATS["date"]
        return f'<c r="{ref}" s="{style}"><v>{_serial(value)}</v></c>'
    if isinstance(value, (int, float)):
        return f'<c r="{ref}"{s}><v>{value}</v></c>'
    text = escape(str(value)).replace("\n", "&#10;")
    return f'<c r="{ref}" t="inlineStr"{s}><is><t xml:space="preserve">{text}</t></is></c>'


def write_workbook(sheets: list[dict]) -> bytes:
    """Build an .xlsx. Each sheet: {name, rows: [[...]], formats: [fmt per column], widths: [...],
    bold_rows: {row indexes}}. Row 0 is the header: bold, frozen, with a filter."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            + "".join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                      for i in range(len(sheets)))
            + "</Types>"))
        z.writestr("_rels/.rels", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"))
        z.writestr("xl/workbook.xml", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<workbook xmlns="{_NS[1:-1]}" xmlns:r="{_REL_NS[1:-1]}"><sheets>'
            + "".join(f'<sheet name="{escape(s["name"][:31])}" sheetId="{i + 1}" r:id="rId{i + 1}"/>' for i, s in enumerate(sheets))
            + "</sheets></workbook>"))
        z.writestr("xl/_rels/workbook.xml.rels", (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + "".join(f'<Relationship Id="rId{i + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i + 1}.xml"/>'
                      for i in range(len(sheets)))
            + f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            "</Relationships>"))
        z.writestr("xl/styles.xml", _styles_xml())
        for i, s in enumerate(sheets):
            rows, fmts = s["rows"], s.get("formats", [])
            bold = set(s.get("bold_rows", ()))
            width = max((len(r) for r in rows), default=1)
            body = []
            for ri, row in enumerate(rows):
                cells = []
                for ci, value in enumerate(row):
                    fmt = fmts[ci] if ci < len(fmts) else None
                    if ri == 0:
                        fmt = "bold"
                    elif ri in bold:
                        fmt = "money_bold" if fmt in ("money",) else ("bold" if not isinstance(value, (int, float)) else fmt)
                    cells.append(_cell(f"{_col_name(ci)}{ri + 1}", value, fmt))
                body.append(f'<row r="{ri + 1}">{"".join(cells)}</row>')
            cols = "".join(f'<col min="{c + 1}" max="{c + 1}" width="{w}" customWidth="1"/>' for c, w in enumerate(s.get("widths", [])))
            last = f"{_col_name(width - 1)}{max(1, len(rows))}"
            z.writestr(f"xl/worksheets/sheet{i + 1}.xml", (
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<worksheet xmlns="{_NS[1:-1]}">'
                '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
                + (f"<cols>{cols}</cols>" if cols else "")
                + f'<sheetData>{"".join(body)}</sheetData>'
                + (f'<autoFilter ref="A1:{last}"/>' if s.get("filter", True) and len(rows) > 1 else "")
                + "</worksheet>"))
    return out.getvalue()
