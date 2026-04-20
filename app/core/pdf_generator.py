"""
pdf_generator.py — Professional PDF invoice generation using ReportLab.

Supports:
  • Business (GST Tax Invoice — Indian format)
  • Rental Invoice (Commercial / Residential)
  • Paycheck / Salary Slip
"""

from __future__ import annotations

import io
import platform
from pathlib import Path
from typing import Optional

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    HRFlowable, Image, Paragraph, SimpleDocTemplate,
    Spacer, Table, TableStyle,
)

# ── Palette ────────────────────────────────────────────────────────────────────
NAVY        = colors.HexColor("#1B3A5C")
STEEL       = colors.HexColor("#2D6A9F")
LIGHT_BLUE  = colors.HexColor("#EBF4FF")
AMBER       = colors.HexColor("#F4A024")
TEXT_DARK   = colors.HexColor("#1A1A1A")
TEXT_GRAY   = colors.HexColor("#5A5A5A")
BORDER      = colors.HexColor("#C8D6E2")
ALT_ROW     = colors.HexColor("#F3F8FD")
SUCCESS_GRN = colors.HexColor("#1A7A4A")
WHITE       = colors.white

PAGE_W, PAGE_H = A4
MARGIN = 15 * mm


# ── Font registration ─────────────────────────────────────────────────────────

def _register_fonts() -> tuple[str, str]:
    """
    Try to register a Unicode-capable system font.
    Returns (regular_name, bold_name).
    """
    sys = platform.system()
    candidates: list[tuple[str, str]] = []

    if sys == "Windows":
        win = "C:/Windows/Fonts/"
        candidates = [
            (win + "calibri.ttf",   win + "calibrib.ttf"),
            (win + "arial.ttf",     win + "arialbd.ttf"),
            (win + "verdana.ttf",   win + "verdanab.ttf"),
        ]
    elif sys == "Darwin":  # macOS
        mac = "/System/Library/Fonts/Supplemental/"
        candidates = [
            (mac + "Arial.ttf",           mac + "Arial Bold.ttf"),
            ("/Library/Fonts/Arial.ttf",  "/Library/Fonts/Arial Bold.ttf"),
        ]
    else:  # Linux
        lnx = "/usr/share/fonts/truetype/dejavu/"
        candidates = [
            (lnx + "DejaVuSans.ttf", lnx + "DejaVuSans-Bold.ttf"),
        ]

    for reg, bold in candidates:
        if Path(reg).exists() and Path(bold).exists():
            try:
                pdfmetrics.registerFont(TTFont("AppFont",     reg))
                pdfmetrics.registerFont(TTFont("AppFont-Bold", bold))
                return "AppFont", "AppFont-Bold"
            except Exception:
                continue

    return "Helvetica", "Helvetica-Bold"


_FONT_REG, _FONT_BOLD = _register_fonts()


# ── Style factory ─────────────────────────────────────────────────────────────

def _s(name: str, **kw) -> ParagraphStyle:
    base = getSampleStyleSheet()["Normal"]
    kw.setdefault("fontName", _FONT_REG)
    kw.setdefault("fontSize", 9)
    kw.setdefault("textColor", TEXT_DARK)
    return ParagraphStyle(name, parent=base, **kw)


STYLE_TITLE     = _s("Title",    fontName=_FONT_BOLD, fontSize=18, textColor=NAVY,
                      alignment=TA_RIGHT)
STYLE_SUBTITLE  = _s("Sub",      fontName=_FONT_BOLD, fontSize=10, textColor=STEEL,
                      alignment=TA_RIGHT)
STYLE_LABEL     = _s("Label",    fontName=_FONT_BOLD, fontSize=8,  textColor=TEXT_GRAY)
STYLE_VALUE     = _s("Value",    fontSize=9,          textColor=TEXT_DARK)
STYLE_SMALL     = _s("Small",    fontSize=7.5,        textColor=TEXT_GRAY)
STYLE_CENTER    = _s("Center",   fontSize=9,          alignment=TA_CENTER)
STYLE_RIGHT     = _s("Right",    fontSize=9,          alignment=TA_RIGHT)
STYLE_BOLD      = _s("Bold",     fontName=_FONT_BOLD, fontSize=9)
STYLE_TH        = _s("TH",       fontName=_FONT_BOLD, fontSize=8,  textColor=WHITE,
                      alignment=TA_CENTER)
STYLE_COMPANY   = _s("Company",  fontName=_FONT_BOLD, fontSize=13, textColor=NAVY)
STYLE_WORDS     = _s("Words",    fontName=_FONT_BOLD, fontSize=8.5,textColor=SUCCESS_GRN)
STYLE_NET_PAY   = _s("NetPay",   fontName=_FONT_BOLD, fontSize=14, textColor=WHITE,
                      alignment=TA_CENTER)


# ── Generic helpers ───────────────────────────────────────────────────────────

def _para(text: str, style=STYLE_VALUE) -> Paragraph:
    return Paragraph(str(text) if text else "&nbsp;", style)


def _hr(color=NAVY, width=0.5) -> HRFlowable:
    return HRFlowable(width="100%", thickness=width, color=color, spaceAfter=3)


def _spacer(h: float = 4) -> Spacer:
    return Spacer(1, h * mm)


def _tbl_style(extra: list | None = None) -> TableStyle:
    base = [
        ("FONTNAME",    (0, 0), (-1, -1), _FONT_REG),
        ("FONTSIZE",    (0, 0), (-1, -1), 8.5),
        ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING",(0, 0), (-1, -1), 5),
        ("TOPPADDING",  (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING",(0,0), (-1, -1), 4),
    ]
    return TableStyle(base + (extra or []))


def _load_logo(path: str, max_w: float = 35*mm, max_h: float = 20*mm):
    """Return an Image flowable or None."""
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        return None
    try:
        img = Image(str(p))
        ratio = min(max_w / img.drawWidth, max_h / img.drawHeight)
        img.drawWidth  *= ratio
        img.drawHeight *= ratio
        return img
    except Exception:
        return None


# ── Page border callback ───────────────────────────────────────────────────────

def _page_border(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(NAVY)
    canvas.setLineWidth(1)
    canvas.rect(10*mm, 10*mm, PAGE_W - 20*mm, PAGE_H - 20*mm)
    canvas.restoreState()


# ═══════════════════════════════════════════════════════════════════════════════
#  BUSINESS INVOICE
# ═══════════════════════════════════════════════════════════════════════════════

def generate_business_invoice(data: dict, output_path: str | None = None) -> bytes:
    """
    Generate a GST-compliant Tax Invoice PDF.

    data keys
    ---------
    company, invoice, client, items (list), totals, payment
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=MARGIN,  bottomMargin=MARGIN + 5*mm)

    co   = data.get("company",  {})
    inv  = data.get("invoice",  {})
    cli  = data.get("client",   {})
    tots = data.get("totals",   {})
    pay  = data.get("payment",  {})
    items= data.get("items",    [])
    sym  = inv.get("currency_symbol", "Rs.")
    trans= inv.get("transaction_type", "intra")

    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    logo_img  = _load_logo(co.get("logo_path", ""))
    logo_cell = logo_img if logo_img else _para("", STYLE_VALUE)

    co_lines  = [
        _para(co.get("name", ""), _s("CN", fontName=_FONT_BOLD, fontSize=12, textColor=NAVY)),
        _para(co.get("address", ""), STYLE_SMALL),
        _para(f'{co.get("city","")}  {co.get("state","")}  {co.get("pincode","")}', STYLE_SMALL),
        _para(f'Ph: {co.get("phone","")}  |  {co.get("email","")}', STYLE_SMALL),
        _para(f'GSTIN: {co.get("gstin","")}   PAN: {co.get("pan","")}', STYLE_SMALL),
    ]

    title_lines = [
        _para("TAX INVOICE", STYLE_TITLE),
        _para(f'Invoice #: {inv.get("number","")}', STYLE_SUBTITLE),
        _para(f'Date: {inv.get("date","")}', STYLE_SMALL),
        _para(f'Due Date: {inv.get("due_date","")}', STYLE_SMALL),
        _para(f'Currency: {inv.get("currency","INR")}', STYLE_SMALL),
    ]

    hdr_tbl = Table(
        [[logo_cell, co_lines, title_lines]],
        colWidths=[(35+5)*mm, None, 65*mm],
    )
    hdr_tbl.setStyle(_tbl_style([
        ("VALIGN",  (0,0), (-1,-1), "TOP"),
        ("ALIGN",   (2,0), (2, 0),  "RIGHT"),
        ("LINEBELOW",(0,0),(-1,0),  1, NAVY),
    ]))
    story += [hdr_tbl, _spacer(3)]

    # ── Bill To / Invoice meta ─────────────────────────────────────────────────
    bill_to = [
        _para("BILL TO", _s("BT", fontName=_FONT_BOLD, fontSize=8, textColor=STEEL)),
        _para(cli.get("name",""), STYLE_BOLD),
        _para(cli.get("company",""), STYLE_VALUE),
        _para(cli.get("address",""), STYLE_SMALL),
        _para(f'{cli.get("city","")}  {cli.get("state","")}  {cli.get("pincode","")}', STYLE_SMALL),
        _para(f'GSTIN: {cli.get("gstin","")}', STYLE_SMALL),
        _para(f'Ph: {cli.get("phone","")}', STYLE_SMALL),
    ]
    inv_meta = [
        _para("", STYLE_VALUE),
        _para(f'PO Number: {inv.get("po_number","")}',  STYLE_SMALL),
        _para(f'Place of Supply: {inv.get("place_of_supply","")}', STYLE_SMALL),
        _para(f'Transaction: {"Intra-State (CGST+SGST)" if trans=="intra" else "Inter-State (IGST)"}', STYLE_SMALL),
    ]
    meta_tbl = Table([[bill_to, inv_meta]], colWidths=[None, 80*mm])
    meta_tbl.setStyle(_tbl_style([
        ("BACKGROUND", (0,0),(0,0), LIGHT_BLUE),
        ("BACKGROUND", (1,0),(1,0), colors.HexColor("#F9F9F9")),
        ("BOX",  (0,0),(-1,-1), 0.5, BORDER),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
    ]))
    story += [meta_tbl, _spacer(4)]

    # ── Items Table ───────────────────────────────────────────────────────────
    if trans == "intra":
        hdrs = ["#", "Description", "HSN/SAC", "Qty", "Unit",
                "Rate", "Disc%", "Taxable\nValue", "GST%",
                "CGST", "SGST", "Total"]
        col_w = [8,None,18,12,12,22,12,24,10,20,20,24]
    else:
        hdrs = ["#", "Description", "HSN/SAC", "Qty", "Unit",
                "Rate", "Disc%", "Taxable\nValue", "GST%", "IGST", "Total"]
        col_w = [8,None,18,12,12,22,12,26,10,22,24]

    # Normalise col widths to available width
    avail = PAGE_W - 2*MARGIN
    fixed = sum(c for c in col_w if c is not None) * mm
    flex  = avail - fixed
    col_w = [(flex if c is None else c*mm) for c in col_w]

    rows = [[_para(h, STYLE_TH) for h in hdrs]]

    def _num(v): return _para(f"{v:,.2f}", STYLE_RIGHT)
    def _pct(v): return _para(f"{v:.1f}%", STYLE_CENTER)
    def _ctr(v): return _para(str(v), STYLE_CENTER)

    for i, item in enumerate(items, 1):
        r = [
            _ctr(i),
            _para(item.get("description",""), STYLE_VALUE),
            _ctr(item.get("hsn_sac","")),
            _num(item.get("quantity",0)),
            _ctr(item.get("unit","Nos")),
            _num(item.get("rate",0)),
            _pct(item.get("discount_pct",0)),
            _num(item.get("taxable_value",0)),
            _pct(item.get("gst_rate",0)),
        ]
        if trans == "intra":
            r += [_num(item.get("cgst_amount",0)),
                  _num(item.get("sgst_amount",0)),
                  _num(item.get("line_total",0))]
        else:
            r += [_num(item.get("igst_amount",0)),
                  _num(item.get("line_total",0))]
        rows.append(r)

    # Blank rows for visual breathing room
    for _ in range(max(0, 5 - len(items))):
        rows.append([_para("") for _ in hdrs])

    items_tbl = Table(rows, colWidths=col_w, repeatRows=1)
    items_tbl.setStyle(_tbl_style([
        ("BACKGROUND",   (0,0),(-1,0), NAVY),
        ("TEXTCOLOR",    (0,0),(-1,0), WHITE),
        ("FONTNAME",     (0,0),(-1,0), _FONT_BOLD),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[WHITE, ALT_ROW]),
        ("BOX",          (0,0),(-1,-1), 0.5, BORDER),
        ("INNERGRID",    (0,0),(-1,-1), 0.25, BORDER),
        ("ALIGN",        (0,0),(-1,-1), "CENTER"),
        ("ALIGN",        (1,1),(1,-1), "LEFT"),
    ]))
    story += [items_tbl, _spacer(3)]

    # ── Tax summary ───────────────────────────────────────────────────────────
    summary_rows = [
        ["Subtotal",        f"{sym} {tots.get('subtotal',0):>12,.2f}"],
    ]
    if tots.get("total_discount", 0):
        summary_rows.append(["Discount (-)",  f"{sym} {tots['total_discount']:>12,.2f}"])
    summary_rows.append(["Taxable Amount", f"{sym} {tots.get('taxable_amount',0):>12,.2f}"])
    if trans == "intra":
        summary_rows += [
            [f'CGST @ avg',   f"{sym} {tots.get('cgst',0):>12,.2f}"],
            [f'SGST @ avg',   f"{sym} {tots.get('sgst',0):>12,.2f}"],
        ]
    else:
        summary_rows.append([f'IGST', f"{sym} {tots.get('igst',0):>12,.2f}"])
    summary_rows.append(["Total Tax",     f"{sym} {tots.get('total_tax',0):>12,.2f}"])

    def _sum_row(label, value, bold=False, bg=None):
        sty = _s("sr", fontName=(_FONT_BOLD if bold else _FONT_REG),
                  fontSize=9, alignment=TA_RIGHT)
        lsty= _s("sl", fontName=(_FONT_BOLD if bold else _FONT_REG),
                  fontSize=9)
        row = [_para(label, lsty), _para(value, sty)]
        return row

    # Build right-aligned summary block
    sum_data = [[_para(l, STYLE_BOLD), _para(v, STYLE_RIGHT)] for l, v in summary_rows]
    # Grand total row
    gt_val = tots.get("grand_total", 0)
    sum_data.append([
        _para("GRAND TOTAL", _s("GT", fontName=_FONT_BOLD, fontSize=11, textColor=WHITE)),
        _para(f"{sym} {gt_val:>10,.2f}",
              _s("GTV", fontName=_FONT_BOLD, fontSize=11, textColor=WHITE, alignment=TA_RIGHT)),
    ])
    sum_tbl = Table(sum_data, colWidths=[70*mm, 55*mm],
                    hAlign="RIGHT")
    sum_tbl.setStyle(_tbl_style([
        ("BOX",          (0,0),(-1,-2), 0.5, BORDER),
        ("INNERGRID",    (0,0),(-1,-2), 0.25, BORDER),
        ("BACKGROUND",   (0,-1),(-1,-1), NAVY),
        ("ROWBACKGROUNDS",(0,0),(-1,-2),[WHITE, ALT_ROW]),
        ("LINEABOVE",    (0,-1),(-1,-1), 1.5, AMBER),
    ]))
    story += [sum_tbl, _spacer(3)]

    # ── Amount in words ────────────────────────────────────────────────────────
    words_tbl = Table(
        [[_para("Amount in Words:  ", STYLE_LABEL),
          _para(tots.get("amount_in_words",""), STYLE_WORDS)]],
        colWidths=[35*mm, None],
    )
    words_tbl.setStyle(_tbl_style([
        ("BACKGROUND", (0,0),(-1,-1), colors.HexColor("#E8F5EE")),
        ("BOX", (0,0),(-1,-1), 0.5, SUCCESS_GRN),
    ]))
    story += [words_tbl, _spacer(4)]

    # ── Bank details + Notes ──────────────────────────────────────────────────
    bank = [
        _para("BANK DETAILS", _s("BK", fontName=_FONT_BOLD, fontSize=8, textColor=STEEL)),
        _para(f'Bank: {co.get("bank_name","")}', STYLE_SMALL),
        _para(f'Account No: {co.get("account_no","")}', STYLE_SMALL),
        _para(f'IFSC: {co.get("ifsc","")}', STYLE_SMALL),
    ]
    notes_list = [
        _para("TERMS & NOTES", _s("TN", fontName=_FONT_BOLD, fontSize=8, textColor=STEEL)),
        _para(pay.get("terms",""), STYLE_SMALL),
    ]
    if pay.get("notes"):
        notes_list.append(_para(pay["notes"], STYLE_SMALL))

    btn_tbl = Table([[bank, notes_list]], colWidths=[None, None])
    btn_tbl.setStyle(_tbl_style([
        ("BOX",  (0,0),(-1,-1), 0.5, BORDER),
        ("LINEAFTER", (0,0),(0,-1), 0.5, BORDER),
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("BACKGROUND",(0,0),(0,-1), LIGHT_BLUE),
    ]))
    story += [btn_tbl, _spacer(5)]

    # ── Signature ─────────────────────────────────────────────────────────────
    sig_tbl = Table(
        [[_para(""),
          _para(f'For {co.get("name","")}\n\n\n\n___________________________\nAuthorised Signatory',
                _s("Sig", alignment=TA_RIGHT, fontSize=8))]],
        colWidths=[None, 80*mm],
    )
    story.append(sig_tbl)

    doc.build(story, onFirstPage=_page_border, onLaterPages=_page_border)
    pdf_bytes = buf.getvalue()

    if output_path:
        Path(output_path).write_bytes(pdf_bytes)

    return pdf_bytes


# ═══════════════════════════════════════════════════════════════════════════════
#  RENTAL INVOICE
# ═══════════════════════════════════════════════════════════════════════════════

def generate_rental_invoice(data: dict, output_path: str | None = None) -> bytes:
    """Generate a Rental Invoice PDF (commercial or residential)."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=MARGIN,  bottomMargin=MARGIN + 5*mm)

    lld  = data.get("landlord", {})
    ten  = data.get("tenant",   {})
    prop = data.get("property", {})
    inv  = data.get("invoice",  {})
    chg  = data.get("charges",  {})
    gst  = data.get("gst",      {})
    tots = data.get("totals",   {})
    sym  = inv.get("currency_symbol", "Rs.")
    ptype = prop.get("type", "residential").title()

    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    logo_cell = _load_logo(lld.get("logo_path","")) or _para("")
    co_lines  = [
        _para(lld.get("name",""), _s("RC", fontName=_FONT_BOLD, fontSize=12, textColor=NAVY)),
        _para(lld.get("company",""), STYLE_SMALL),
        _para(lld.get("address",""), STYLE_SMALL),
        _para(f'Ph: {lld.get("phone","")}  |  {lld.get("email","")}', STYLE_SMALL),
        _para(f'PAN: {lld.get("pan","")}', STYLE_SMALL),
    ]
    title_lines = [
        _para("RENTAL INVOICE", STYLE_TITLE),
        _para(f'Invoice #: {inv.get("number","")}', STYLE_SUBTITLE),
        _para(f'Date: {inv.get("date","")}', STYLE_SMALL),
        _para(f'Due: {inv.get("due_date","")}', STYLE_SMALL),
        _para(f'Type: {ptype} Property', STYLE_SMALL),
    ]
    hdr = Table([[logo_cell, co_lines, title_lines]],
                colWidths=[40*mm, None, 65*mm])
    hdr.setStyle(_tbl_style([
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("ALIGN", (2,0),(2,0), "RIGHT"),
        ("LINEBELOW",(0,0),(-1,0), 1, NAVY),
    ]))
    story += [hdr, _spacer(3)]

    # ── Property & Tenant info ────────────────────────────────────────────────
    prop_info = [
        _para("PROPERTY DETAILS", _s("PD", fontName=_FONT_BOLD, fontSize=8, textColor=STEEL)),
        _para(f'Address: {prop.get("address","")}', STYLE_SMALL),
        _para(f'Unit No: {prop.get("unit_no","")}', STYLE_SMALL),
        _para(f'City / State: {prop.get("city","")} — {prop.get("state","")}', STYLE_SMALL),
    ]
    ten_info = [
        _para("TENANT DETAILS", _s("TD", fontName=_FONT_BOLD, fontSize=8, textColor=STEEL)),
        _para(ten.get("name",""), STYLE_BOLD),
        _para(ten.get("company",""), STYLE_SMALL),
        _para(ten.get("address",""), STYLE_SMALL),
        _para(f'Ph: {ten.get("phone","")}  |  {ten.get("email","")}', STYLE_SMALL),
        _para(f'GSTIN: {ten.get("gstin","")}', STYLE_SMALL),
    ]
    period_info = [
        _para("RENTAL PERIOD", _s("RP", fontName=_FONT_BOLD, fontSize=8, textColor=STEEL)),
        _para(f'From : {inv.get("period_from","")}', STYLE_SMALL),
        _para(f'To     : {inv.get("period_to","")}', STYLE_SMALL),
        _para(f'Currency: {inv.get("currency","INR")}', STYLE_SMALL),
    ]
    info_tbl = Table([[prop_info, ten_info, period_info]])
    info_tbl.setStyle(_tbl_style([
        ("BOX",         (0,0),(-1,-1), 0.5, BORDER),
        ("INNERGRID",   (0,0),(-1,-1), 0.25, BORDER),
        ("BACKGROUND",  (0,0),(0,0), LIGHT_BLUE),
        ("BACKGROUND",  (2,0),(2,0), ALT_ROW),
        ("VALIGN",      (0,0),(-1,-1), "TOP"),
    ]))
    story += [info_tbl, _spacer(4)]

    # ── Charges table ─────────────────────────────────────────────────────────
    charge_rows = [
        [_para("Particulars", STYLE_TH), _para("Amount", STYLE_TH)],
    ]
    charge_items = [
        ("Rent",                  chg.get("rent",0)),
        ("Electricity",           chg.get("electricity",0)),
        ("Water Charges",         chg.get("water",0)),
        ("Gas Charges",           chg.get("gas",0)),
        ("Maintenance",           chg.get("maintenance",0)),
        ("Parking",               chg.get("parking",0)),
        ("Late Payment Fees",     chg.get("late_fees",0)),
    ]
    if chg.get("other_label") and chg.get("other",0):
        charge_items.append((chg["other_label"], chg["other"]))

    for label, amt in charge_items:
        if amt:
            charge_rows.append([
                _para(label, STYLE_VALUE),
                _para(f"{sym} {amt:,.2f}", STYLE_RIGHT),
            ])

    # Subtotal
    charge_rows.append([
        _para("Subtotal", STYLE_BOLD),
        _para(f"{sym} {tots.get('subtotal',0):,.2f}", STYLE_RIGHT),
    ])

    # GST rows
    if gst.get("applicable") and gst.get("rate",0):
        rate = gst["rate"]
        if gst.get("type","intra") == "intra":
            charge_rows += [
                [_para(f"CGST @ {rate/2:.1f}%", STYLE_VALUE),
                 _para(f"{sym} {gst.get('cgst',0):,.2f}", STYLE_RIGHT)],
                [_para(f"SGST @ {rate/2:.1f}%", STYLE_VALUE),
                 _para(f"{sym} {gst.get('sgst',0):,.2f}", STYLE_RIGHT)],
            ]
        else:
            charge_rows.append([
                _para(f"IGST @ {rate:.1f}%", STYLE_VALUE),
                _para(f"{sym} {gst.get('igst',0):,.2f}", STYLE_RIGHT),
            ])

    # Grand total
    charge_rows.append([
        _para("TOTAL AMOUNT DUE", _s("GT2", fontName=_FONT_BOLD, fontSize=11, textColor=WHITE)),
        _para(f"{sym} {tots.get('total',0):,.2f}",
              _s("GV2", fontName=_FONT_BOLD, fontSize=11, textColor=WHITE, alignment=TA_RIGHT)),
    ])

    chg_tbl = Table(charge_rows, colWidths=[None, 55*mm])
    chg_tbl.setStyle(_tbl_style([
        ("BACKGROUND",   (0,0),(-1,0),  NAVY),
        ("ROWBACKGROUNDS",(0,1),(-1,-2),[WHITE, ALT_ROW]),
        ("BACKGROUND",   (0,-1),(-1,-1), NAVY),
        ("LINEABOVE",    (0,-1),(-1,-1), 1.5, AMBER),
        ("BOX",          (0,0),(-1,-1), 0.5, BORDER),
        ("INNERGRID",    (0,0),(-1,-1), 0.25, BORDER),
        ("LINEABOVE",    (0,-3),(-1,-3), 0.75, NAVY),  # above subtotal
    ]))
    story += [chg_tbl, _spacer(3)]

    # ── Amount in words ────────────────────────────────────────────────────────
    w_tbl = Table(
        [[_para("Amount in Words:  ", STYLE_LABEL),
          _para(tots.get("amount_in_words",""), STYLE_WORDS)]],
        colWidths=[35*mm, None],
    )
    w_tbl.setStyle(_tbl_style([
        ("BACKGROUND", (0,0),(-1,-1), colors.HexColor("#E8F5EE")),
        ("BOX", (0,0),(-1,-1), 0.5, SUCCESS_GRN),
    ]))
    story += [w_tbl, _spacer(4)]

    # ── Bank details + Notes ──────────────────────────────────────────────────
    bank = [
        _para("PAYMENT TO", _s("PT", fontName=_FONT_BOLD, fontSize=8, textColor=STEEL)),
        _para(f'Bank: {lld.get("bank_name","")}', STYLE_SMALL),
        _para(f'Account No: {lld.get("account_no","")}', STYLE_SMALL),
        _para(f'IFSC: {lld.get("ifsc","")}', STYLE_SMALL),
    ]
    notes = [
        _para("NOTES", _s("NT", fontName=_FONT_BOLD, fontSize=8, textColor=STEEL)),
        _para(data.get("notes",""), STYLE_SMALL),
    ]
    bn = Table([[bank, notes]])
    bn.setStyle(_tbl_style([
        ("BOX",         (0,0),(-1,-1), 0.5, BORDER),
        ("LINEAFTER",   (0,0),(0,-1),  0.5, BORDER),
        ("BACKGROUND",  (0,0),(0,0), LIGHT_BLUE),
        ("VALIGN",      (0,0),(-1,-1), "TOP"),
    ]))
    story += [bn, _spacer(5)]

    # ── Signature ─────────────────────────────────────────────────────────────
    sig = Table(
        [[_para(""),
          _para(f'For {lld.get("name","")}\n\n\n\n___________________________\nAuthorised Signatory',
                _s("Sig2", alignment=TA_RIGHT, fontSize=8))]],
        colWidths=[None, 80*mm],
    )
    story.append(sig)

    doc.build(story, onFirstPage=_page_border, onLaterPages=_page_border)
    pdf_bytes = buf.getvalue()
    if output_path:
        Path(output_path).write_bytes(pdf_bytes)
    return pdf_bytes


# ═══════════════════════════════════════════════════════════════════════════════
#  PAYCHECK / SALARY SLIP
# ═══════════════════════════════════════════════════════════════════════════════

def generate_paycheck(data: dict, output_path: str | None = None) -> bytes:
    """Generate a formal Salary Slip / Pay Stub PDF."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=MARGIN, rightMargin=MARGIN,
                            topMargin=MARGIN,  bottomMargin=MARGIN + 5*mm)

    co   = data.get("company",    {})
    emp  = data.get("employee",   {})
    pp   = data.get("pay_period", {})
    inv  = data.get("invoice",    {})
    earn = data.get("earnings",   {})
    ded  = data.get("deductions", {})
    tots = data.get("totals",     {})
    sym  = inv.get("currency_symbol", "Rs.")

    story = []

    # ── Header ────────────────────────────────────────────────────────────────
    logo_cell = _load_logo(co.get("logo_path","")) or _para("")
    co_lines  = [
        _para(co.get("name",""),    _s("PC", fontName=_FONT_BOLD, fontSize=12, textColor=NAVY)),
        _para(co.get("address",""), STYLE_SMALL),
        _para(f'{co.get("city","")}  {co.get("state","")}  {co.get("pincode","")}', STYLE_SMALL),
        _para(f'PAN: {co.get("pan","")}', STYLE_SMALL),
    ]
    title_lines = [
        _para("SALARY SLIP", STYLE_TITLE),
        _para(f'Ref #: {inv.get("number","")}', STYLE_SUBTITLE),
        _para(f'Pay Period: {pp.get("start","")} to {pp.get("end","")}', STYLE_SMALL),
        _para(f'Pay Date: {pp.get("pay_date","")}', STYLE_SMALL),
    ]
    hdr = Table([[logo_cell, co_lines, title_lines]],
                colWidths=[40*mm, None, 65*mm])
    hdr.setStyle(_tbl_style([
        ("VALIGN",(0,0),(-1,-1),"TOP"),
        ("ALIGN", (2,0),(2,0), "RIGHT"),
        ("LINEBELOW",(0,0),(-1,0), 1, NAVY),
    ]))
    story += [hdr, _spacer(3)]

    # ── Employee info bar ─────────────────────────────────────────────────────
    emp_rows = [
        [_para("Employee Name",    STYLE_LABEL), _para(emp.get("name",""),        STYLE_BOLD),
         _para("Employee ID",      STYLE_LABEL), _para(emp.get("id",""),          STYLE_VALUE)],
        [_para("Designation",      STYLE_LABEL), _para(emp.get("designation",""), STYLE_VALUE),
         _para("Department",       STYLE_LABEL), _para(emp.get("department",""),  STYLE_VALUE)],
        [_para("Date of Joining",  STYLE_LABEL), _para(emp.get("date_of_joining",""), STYLE_VALUE),
         _para("Location",         STYLE_LABEL), _para(emp.get("location",""),    STYLE_VALUE)],
        [_para("PAN",              STYLE_LABEL), _para(emp.get("pan",""),         STYLE_VALUE),
         _para("Working Days",     STYLE_LABEL), _para(f'{pp.get("working_days",0)} / {pp.get("paid_days",0)} paid', STYLE_VALUE)],
        [_para("Bank",             STYLE_LABEL), _para(emp.get("bank_name",""),   STYLE_VALUE),
         _para("Account No",       STYLE_LABEL), _para(emp.get("account_no",""), STYLE_VALUE)],
    ]
    emp_tbl = Table(emp_rows, colWidths=[30*mm, None, 30*mm, None])
    emp_tbl.setStyle(_tbl_style([
        ("BACKGROUND",  (0,0),(-1,-1), LIGHT_BLUE),
        ("FONTNAME",    (0,0),(0,-1),  _FONT_BOLD),
        ("FONTNAME",    (2,0),(2,-1),  _FONT_BOLD),
        ("BOX",         (0,0),(-1,-1), 0.5, BORDER),
        ("INNERGRID",   (0,0),(-1,-1), 0.25, BORDER),
    ]))
    story += [emp_tbl, _spacer(5)]

    # ── Earnings | Deductions columns ─────────────────────────────────────────
    def _e_row(label, val, bold=False):
        sty = STYLE_BOLD if bold else STYLE_VALUE
        return [_para(label, sty), _para(f"{sym} {val:,.2f}", STYLE_RIGHT if not bold else
                _s("BV", fontName=_FONT_BOLD, alignment=TA_RIGHT, fontSize=9))]

    earn_rows = [
        [_para("Earnings", _s("EH", fontName=_FONT_BOLD, fontSize=9, textColor=WHITE)),
         _para("Amount",   _s("EA", fontName=_FONT_BOLD, fontSize=9, textColor=WHITE, alignment=TA_RIGHT))],
    ]
    earn_items = [
        ("Basic Pay",           earn.get("basic",0)),
        ("HRA",                 earn.get("hra",0)),
        ("Dearness Allowance",  earn.get("da",0)),
        ("Transport Allowance", earn.get("ta",0)),
        ("Special Allowance",   earn.get("special_allowance",0)),
        ("Bonus",               earn.get("bonus",0)),
    ]
    if earn.get("other_earnings",0):
        earn_items.append((earn.get("other_earnings_label","Other Earnings"), earn["other_earnings"]))

    for lbl, amt in earn_items:
        earn_rows.append(_e_row(lbl, amt))
    earn_rows.append(_e_row("Gross Earnings", earn.get("gross",0), bold=True))

    ded_rows = [
        [_para("Deductions", _s("DH", fontName=_FONT_BOLD, fontSize=9, textColor=WHITE)),
         _para("Amount",     _s("DA2", fontName=_FONT_BOLD, fontSize=9, textColor=WHITE, alignment=TA_RIGHT))],
    ]
    ded_items = [
        ("PF (Employee 12%)",   ded.get("pf_employee",0)),
        ("ESI (Employee 0.75%)",ded.get("esi_employee",0)),
        ("Professional Tax",    ded.get("professional_tax",0)),
        ("TDS",                 ded.get("tds_monthly",0)),
        ("Advance Deduction",   ded.get("advance",0)),
    ]
    if ded.get("other_deductions",0):
        ded_items.append((ded.get("other_deductions_label","Other Deductions"), ded["other_deductions"]))
    for lbl, amt in ded_items:
        ded_rows.append(_e_row(lbl, amt))
    ded_rows.append(_e_row("Total Deductions", ded.get("total_deductions",0), bold=True))

    # Pad to same number of rows
    max_rows = max(len(earn_rows), len(ded_rows))
    while len(earn_rows) < max_rows:
        earn_rows.append([_para(""), _para("")])
    while len(ded_rows) < max_rows:
        ded_rows.append([_para(""), _para("")])

    # Build earn table and ded table separately, then combine side by side
    earn_tbl = Table(earn_rows, colWidths=[None, 35*mm])
    earn_tbl.setStyle(_tbl_style([
        ("BACKGROUND",    (0,0),(-1,0), colors.HexColor("#1A6A3A")),
        ("ROWBACKGROUNDS",(0,1),(-1,-2),[WHITE, ALT_ROW]),
        ("BOX",           (0,0),(-1,-1), 0.5, BORDER),
        ("INNERGRID",     (0,0),(-1,-1), 0.25, BORDER),
        ("BACKGROUND",    (0,-1),(-1,-1), colors.HexColor("#C8E6D4")),
    ]))

    ded_tbl = Table(ded_rows, colWidths=[None, 35*mm])
    ded_tbl.setStyle(_tbl_style([
        ("BACKGROUND",    (0,0),(-1,0), colors.HexColor("#8B1A1A")),
        ("ROWBACKGROUNDS",(0,1),(-1,-2),[WHITE, colors.HexColor("#FDF0F0")]),
        ("BOX",           (0,0),(-1,-1), 0.5, BORDER),
        ("INNERGRID",     (0,0),(-1,-1), 0.25, BORDER),
        ("BACKGROUND",    (0,-1),(-1,-1), colors.HexColor("#F5CCCC")),
    ]))

    combined = Table([[earn_tbl, _para(""), ded_tbl]],
                     colWidths=[None, 4*mm, None])
    combined.setStyle(TableStyle([("VALIGN",(0,0),(-1,-1),"TOP")]))
    story += [combined, _spacer(5)]

    # ── Net Pay box ───────────────────────────────────────────────────────────
    net_pay = tots.get("net_pay", 0)
    ctc     = tots.get("ctc",    0)
    net_tbl = Table(
        [[_para(f"NET PAY:  {sym} {net_pay:,.2f}", STYLE_NET_PAY)],
         [_para(f'CTC: {sym} {ctc:,.2f}  |  Employer PF: {sym} {ded.get("pf_employer",0):,.2f}  |  ESI (Employer): {sym} {ded.get("esi_employer",0):,.2f}',
                _s("CTC", fontSize=8, textColor=WHITE, alignment=TA_CENTER))]],
    )
    net_tbl.setStyle(_tbl_style([
        ("BACKGROUND", (0,0),(-1,-1), NAVY),
        ("LINEABOVE",  (0,0),(-1,0),  2, AMBER),
        ("TOPPADDING", (0,0),(-1,0),  8),
        ("BOTTOMPADDING",(0,-1),(-1,-1),8),
    ]))
    story += [net_tbl, _spacer(3)]

    # Amount in words
    w_tbl = Table(
        [[_para("Amount in Words:  ", STYLE_LABEL),
          _para(tots.get("amount_in_words",""), STYLE_WORDS)]],
        colWidths=[35*mm, None],
    )
    w_tbl.setStyle(_tbl_style([
        ("BACKGROUND", (0,0),(-1,-1), colors.HexColor("#E8F5EE")),
        ("BOX", (0,0),(-1,-1), 0.5, SUCCESS_GRN),
    ]))
    story += [w_tbl, _spacer(5)]

    # ── Footer / Signature ─────────────────────────────────────────────────────
    ft = Table(
        [[_para("This is a computer generated salary slip and does not require a physical signature.",
                _s("Foot", fontSize=7.5, textColor=TEXT_GRAY, alignment=TA_CENTER)),
          _para(f'For {co.get("name","")}\n\n\n\n___________________________\nAuthorised Signatory',
                _s("Sig3", alignment=TA_RIGHT, fontSize=8))]],
        colWidths=[None, 80*mm],
    )
    story.append(ft)

    doc.build(story, onFirstPage=_page_border, onLaterPages=_page_border)
    pdf_bytes = buf.getvalue()
    if output_path:
        Path(output_path).write_bytes(pdf_bytes)
    return pdf_bytes
