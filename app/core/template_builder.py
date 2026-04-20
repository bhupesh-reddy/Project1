"""
template_builder.py — Build downloadable Excel templates (openpyxl).

Each template has:
  • Sheet 1 : Data entry table  (yellow = fill in, grey = auto/note)
  • Sheet 2 : Instructions
  • Sample row pre-filled for reference
Color legend:
  HEADER_FILL  — navy header row
  INPUT_FILL   — yellow = user must fill
  SAMPLE_FILL  — light-green sample / example row
  COMPUTED_FILL— light-grey = auto-calculated (do not edit)
  NOTE_FILL    — light-orange = optional field
"""

from __future__ import annotations

import io
from openpyxl import Workbook
from openpyxl.styles import (
    Alignment, Border, Font, PatternFill, Side,
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

# ── Style constants ────────────────────────────────────────────────────────────
NAVY_HEX    = "1B3A5C"
AMBER_HEX   = "F4A024"
INPUT_HEX   = "FFFDE7"   # pale yellow
SAMPLE_HEX  = "E8F5E9"   # pale green
COMPUTED_HEX= "F0F0F0"   # grey
NOTE_HEX    = "FFF3E0"   # pale orange
HEADER_TXT  = "FFFFFF"

HEADER_FILL   = PatternFill("solid", fgColor=NAVY_HEX)
INPUT_FILL    = PatternFill("solid", fgColor=INPUT_HEX)
SAMPLE_FILL   = PatternFill("solid", fgColor=SAMPLE_HEX)
COMPUTED_FILL = PatternFill("solid", fgColor=COMPUTED_HEX)
NOTE_FILL     = PatternFill("solid", fgColor=NOTE_HEX)

HEADER_FONT   = Font(name="Calibri", bold=True, color=HEADER_TXT, size=10)
BODY_FONT     = Font(name="Calibri", size=10)
SAMPLE_FONT   = Font(name="Calibri", size=10, italic=True, color="2E7D32")
TITLE_FONT    = Font(name="Calibri", bold=True, size=14, color=NAVY_HEX)
INSTR_FONT    = Font(name="Calibri", size=11)

thin  = Side(style="thin",   color="BBBBBB")
thick = Side(style="medium", color=NAVY_HEX)
THIN_BORDER  = Border(left=thin,  right=thin,  top=thin,  bottom=thin)
THICK_BORDER = Border(left=thick, right=thick, top=thick, bottom=thick)

CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT   = Alignment(horizontal="left",   vertical="center", wrap_text=True)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _header(ws, row: int, col: int, value: str, width: int | None = None):
    cell = ws.cell(row=row, column=col, value=value)
    cell.fill   = HEADER_FILL
    cell.font   = HEADER_FONT
    cell.border = THIN_BORDER
    cell.alignment = CENTER
    if width:
        ws.column_dimensions[get_column_letter(col)].width = width


def _input(ws, row: int, col: int, value=""):
    cell = ws.cell(row=row, column=col, value=value)
    cell.fill   = INPUT_FILL
    cell.font   = BODY_FONT
    cell.border = THIN_BORDER
    cell.alignment = LEFT
    return cell


def _sample(ws, row: int, col: int, value=""):
    cell = ws.cell(row=row, column=col, value=value)
    cell.fill   = SAMPLE_FILL
    cell.font   = SAMPLE_FONT
    cell.border = THIN_BORDER
    cell.alignment = LEFT
    return cell


def _computed(ws, row: int, col: int, value=""):
    cell = ws.cell(row=row, column=col, value=value)
    cell.fill   = COMPUTED_FILL
    cell.font   = BODY_FONT
    cell.border = THIN_BORDER
    cell.alignment = LEFT
    return cell


def _note(ws, row: int, col: int, value=""):
    cell = ws.cell(row=row, column=col, value=value)
    cell.fill   = NOTE_FILL
    cell.font   = BODY_FONT
    cell.border = THIN_BORDER
    cell.alignment = LEFT
    return cell


def _add_dropdown(ws, col_letter: str, start_row: int,
                  end_row: int, formula: str, prompt: str = ""):
    dv = DataValidation(
        type="list",
        formula1=formula,
        allow_blank=True,
        showDropDown=False,
    )
    dv.prompt    = prompt
    dv.sqref     = f"{col_letter}{start_row}:{col_letter}{end_row}"
    ws.add_data_validation(dv)


def _instructions_sheet(wb: Workbook, content: list[tuple[str, str]],
                         title: str = "Instructions"):
    ws = wb.create_sheet(title)
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 22
    ws.column_dimensions["B"].width = 80

    ws.cell(1, 1, title).font = TITLE_FONT
    ws.merge_cells("A1:B1")
    ws.row_dimensions[1].height = 30

    ws.cell(2, 1, "Colour Guide").font = Font(name="Calibri", bold=True, size=11, color=NAVY_HEX)

    guide = [
        ("Yellow cells",  "Required — you must fill these in.",        INPUT_FILL),
        ("Green cells",   "Sample data — replace with your own data.", SAMPLE_FILL),
        ("Orange cells",  "Optional — fill if applicable.",            NOTE_FILL),
        ("Grey cells",    "Auto-calculated — do not edit.",            COMPUTED_FILL),
        ("Navy headers",  "Column headers — do not edit.",             HEADER_FILL),
    ]
    for i, (label, desc, fill) in enumerate(guide, start=3):
        ws.cell(i, 1, label).fill = fill
        ws.cell(i, 1).font = Font(name="Calibri", bold=True, size=10,
                                  color=(HEADER_TXT if fill == HEADER_FILL else "000000"))
        ws.cell(i, 1).border = THIN_BORDER
        ws.cell(i, 2, desc).font = INSTR_FONT
        ws.cell(i, 2).border = THIN_BORDER

    ws.cell(9, 1, "Field Guide").font = Font(name="Calibri", bold=True, size=11,
                                             color=NAVY_HEX)
    for i, (field, desc) in enumerate(content, start=10):
        ws.cell(i, 1, field).font  = Font(name="Calibri", bold=True, size=10)
        ws.cell(i, 1).border = THIN_BORDER
        ws.cell(i, 2, desc).font   = INSTR_FONT
        ws.cell(i, 2).border = THIN_BORDER
        ws.row_dimensions[i].height = 20


# ═══════════════════════════════════════════════════════════════════════════════
#  BUSINESS INVOICE TEMPLATE
# ═══════════════════════════════════════════════════════════════════════════════

def create_business_template() -> bytes:
    """Create and return the Business Invoice bulk Excel template as bytes."""
    wb  = Workbook()
    ws  = wb.active
    ws.title = "Business_Invoices"
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A3"
    ws.row_dimensions[1].height = 14
    ws.row_dimensions[2].height = 32

    COLS = [
        # (header_label,            col_width, col_key)
        ("invoice_date",            14, "Invoice Date\n(DD/MM/YYYY)"),
        ("due_date",                14, "Due Date\n(DD/MM/YYYY)"),
        ("currency",                16, "Currency\n(e.g. INR)"),
        ("transaction_type",        16, "Transaction Type\n(intra/inter)"),
        ("place_of_supply",         16, "Place of Supply\n(State)"),
        ("po_number",               14, "PO Number"),
        # Company (optional — overrides settings)
        ("company_name",            22, "Company Name\n(optional override)"),
        ("company_address",         25, "Company Address"),
        ("company_city",            14, "Company City"),
        ("company_state",           16, "Company State"),
        ("company_pincode",         12, "Pincode"),
        ("company_phone",           16, "Company Phone"),
        ("company_email",           22, "Company Email"),
        ("company_gstin",           20, "Company GSTIN"),
        ("company_pan",             14, "Company PAN"),
        ("bank_name",               18, "Bank Name"),
        ("account_no",              18, "Account No"),
        ("ifsc",                    14, "IFSC Code"),
        # Client
        ("client_name",             22, "Client Name"),
        ("client_company",          24, "Client Company"),
        ("client_address",          28, "Client Address"),
        ("client_city",             14, "Client City"),
        ("client_state",            16, "Client State"),
        ("client_pincode",          12, "Client Pincode"),
        ("client_gstin",            20, "Client GSTIN"),
        ("client_email",            22, "Client Email"),
        ("client_phone",            16, "Client Phone"),
        # Items (up to 5)
        *[(f"item{i}_{f}", w, lbl) for i in range(1, 6) for f, w, lbl in [
            ("description",  28, f"Item {i} Description"),
            ("hsn_sac",      14, f"Item {i} HSN/SAC"),
            ("qty",          10, f"Item {i} Qty"),
            ("unit",         10, f"Item {i} Unit"),
            ("rate",         14, f"Item {i} Rate"),
            ("discount_pct", 12, f"Item {i} Disc%"),
            ("gst_rate",     12, f"Item {i} GST%"),
        ]],
        ("payment_terms",           30, "Payment Terms"),
        ("notes",                   30, "Notes"),
    ]

    # Write column headers (row 2 = visible header)
    ws.cell(1, 1, "# BUSINESS INVOICE BULK TEMPLATE — Fill from Row 4 onwards. Row 3 = Sample.").font = \
        Font(name="Calibri", bold=True, color="CC0000", size=10)
    ws.merge_cells(f"A1:{get_column_letter(len(COLS))}1")

    for col_idx, (key, width, label) in enumerate(COLS, start=1):
        _header(ws, 2, col_idx, label, width)

    # Sample row (row 3, green)
    sample_vals = {
        "invoice_date": "14/04/2026",
        "due_date":     "14/05/2026",
        "currency":     "INR",
        "transaction_type": "intra",
        "place_of_supply":  "Maharashtra",
        "po_number":    "PO-2026-001",
        "client_name":  "XYZ Technologies Ltd",
        "client_company":"XYZ Technologies Ltd",
        "client_address":"456 Business Park, Bandra Kurla Complex",
        "client_city":  "Mumbai",
        "client_state": "Maharashtra",
        "client_pincode":"400051",
        "client_gstin": "27AABCX1234H1Z5",
        "client_email": "accounts@xyz.com",
        "client_phone": "9876543210",
        "item1_description": "Software Development Services",
        "item1_hsn_sac":     "998314",
        "item1_qty":         "1",
        "item1_unit":        "Month",
        "item1_rate":        "150000",
        "item1_discount_pct":"0",
        "item1_gst_rate":    "18",
        "item2_description": "Annual Maintenance Contract",
        "item2_hsn_sac":     "998316",
        "item2_qty":         "1",
        "item2_unit":        "Year",
        "item2_rate":        "25000",
        "item2_discount_pct":"10",
        "item2_gst_rate":    "18",
        "payment_terms": "Payment within 30 days of invoice date.",
        "notes":         "GST reverse charge not applicable.",
    }

    for col_idx, (key, _, _) in enumerate(COLS, start=1):
        _sample(ws, 3, col_idx, sample_vals.get(key, ""))

    # Input rows 4–53 (50 rows)
    for data_row in range(4, 54):
        for col_idx in range(1, len(COLS) + 1):
            _input(ws, data_row, col_idx)

    # Dropdowns
    col_map = {key: i + 1 for i, (key, _, _) in enumerate(COLS)}
    _add_dropdown(ws, get_column_letter(col_map["currency"]),    4, 53,
                  '"INR,USD,EUR,GBP,AED,SGD,JPY,CAD,AUD,CHF"', "Select currency")
    _add_dropdown(ws, get_column_letter(col_map["transaction_type"]), 4, 53,
                  '"intra,inter"', "intra = CGST+SGST | inter = IGST")
    for i in range(1, 6):
        _add_dropdown(ws, get_column_letter(col_map[f"item{i}_unit"]), 4, 53,
                      '"Nos,Hrs,Days,Month,Kg,Ltrs,Mtr,Sqft,Set,Lot,Other"', "Unit")
        _add_dropdown(ws, get_column_letter(col_map[f"item{i}_gst_rate"]), 4, 53,
                      '"0,5,12,18,28"', "GST rate %")

    _instructions_sheet(wb, [
        ("invoice_date",      "Invoice date in DD/MM/YYYY format"),
        ("due_date",          "Payment due date in DD/MM/YYYY format"),
        ("currency",          "3-letter currency code: INR, USD, EUR, GBP, AED etc."),
        ("transaction_type",  "'intra' for same-state (CGST+SGST), 'inter' for different state (IGST)"),
        ("place_of_supply",   "Indian state name where goods/services are supplied"),
        ("company_*",         "Optional: overrides your company profile saved in Settings"),
        ("client_gstin",      "15-character GSTIN of the client (if GST registered)"),
        ("item_hsn_sac",      "HSN code for goods, SAC code for services"),
        ("item_discount_pct", "Discount percentage (0-100) applied before GST"),
        ("item_gst_rate",     "GST rate: 0, 5, 12, 18, or 28 percent"),
    ], "Instructions")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════════
#  RENTAL INVOICE TEMPLATE
# ═══════════════════════════════════════════════════════════════════════════════

def create_rental_template() -> bytes:
    wb  = Workbook()
    ws  = wb.active
    ws.title = "Rental_Invoices"
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A3"

    COLS = [
        ("invoice_date",     14, "Invoice Date\n(DD/MM/YYYY)"),
        ("due_date",         14, "Due Date\n(DD/MM/YYYY)"),
        ("period_from",      14, "Period From\n(DD/MM/YYYY)"),
        ("period_to",        14, "Period To\n(DD/MM/YYYY)"),
        ("currency",         12, "Currency"),
        ("property_type",    14, "Property Type\n(commercial/residential)"),
        ("property_address", 28, "Property Address"),
        ("unit_no",          10, "Unit No"),
        ("property_city",    14, "Property City"),
        ("property_state",   16, "Property State"),
        # Landlord
        ("landlord_name",    22, "Landlord / PM Name"),
        ("landlord_company", 22, "Landlord Company"),
        ("landlord_address", 26, "Landlord Address"),
        ("landlord_phone",   16, "Landlord Phone"),
        ("landlord_email",   22, "Landlord Email"),
        ("landlord_pan",     14, "Landlord PAN"),
        ("bank_name",        18, "Bank Name"),
        ("account_no",       18, "Account No"),
        ("ifsc",             14, "IFSC Code"),
        # Tenant
        ("tenant_name",      22, "Tenant Name"),
        ("tenant_company",   22, "Tenant Company"),
        ("tenant_address",   26, "Tenant Address"),
        ("tenant_city",      14, "Tenant City"),
        ("tenant_state",     16, "Tenant State"),
        ("tenant_phone",     16, "Tenant Phone"),
        ("tenant_email",     22, "Tenant Email"),
        ("tenant_gstin",     20, "Tenant GSTIN\n(commercial only)"),
        # Charges
        ("rent",             14, "Rent Amount"),
        ("electricity",      14, "Electricity"),
        ("water",            12, "Water Charges"),
        ("gas",              12, "Gas Charges"),
        ("maintenance",      14, "Maintenance"),
        ("parking",          12, "Parking"),
        ("late_fees",        12, "Late Fees"),
        ("other_charges",    12, "Other Charges"),
        ("other_label",      16, "Other Label"),
        # GST
        ("gst_applicable",   14, "GST Applicable?\n(yes/no)"),
        ("gst_rate",         12, "GST Rate %\n(0,5,12,18,28)"),
        ("transaction_type", 14, "Transaction Type\n(intra/inter)"),
        ("notes",            30, "Notes"),
    ]

    ws.cell(1, 1, "# RENTAL INVOICE BULK TEMPLATE — Fill from Row 4 onwards. Row 3 = Sample.").font = \
        Font(name="Calibri", bold=True, color="CC0000", size=10)
    ws.merge_cells(f"A1:{get_column_letter(len(COLS))}1")
    ws.row_dimensions[2].height = 32

    for col_idx, (key, width, label) in enumerate(COLS, start=1):
        _header(ws, 2, col_idx, label, width)

    sample = {
        "invoice_date": "01/04/2026", "due_date": "05/04/2026",
        "period_from": "01/04/2026",  "period_to": "30/04/2026",
        "currency": "INR", "property_type": "commercial",
        "property_address": "789 MG Road, Floor 3", "unit_no": "3B",
        "property_city": "Bangalore", "property_state": "Karnataka",
        "landlord_name": "Ramesh Kumar", "landlord_company": "Kumar Properties",
        "landlord_address": "12 Park Street, Bangalore",
        "landlord_phone": "9876543210", "landlord_email": "ramesh@kumarprop.com",
        "landlord_pan": "ACDPR1234A",
        "bank_name": "State Bank of India", "account_no": "12345678901234",
        "ifsc": "SBIN0001234",
        "tenant_name": "ABC Corp", "tenant_company": "ABC Corporation Pvt Ltd",
        "tenant_address": "789 MG Road, Floor 3", "tenant_city": "Bangalore",
        "tenant_state": "Karnataka", "tenant_phone": "9988776655",
        "tenant_email": "finance@abccorp.com", "tenant_gstin": "29AABCA1234H1Z5",
        "rent": "50000", "electricity": "3500", "water": "500",
        "maintenance": "2000", "parking": "1000",
        "gst_applicable": "yes", "gst_rate": "18", "transaction_type": "intra",
        "notes": "Rent for April 2026. Please pay by 5th.",
    }
    col_map = {key: i + 1 for i, (key, _, _) in enumerate(COLS)}
    for col_idx, (key, _, _) in enumerate(COLS, start=1):
        _sample(ws, 3, col_idx, sample.get(key, ""))

    for data_row in range(4, 54):
        for col_idx in range(1, len(COLS) + 1):
            _input(ws, data_row, col_idx)

    _add_dropdown(ws, get_column_letter(col_map["currency"]),         4, 53,
                  '"INR,USD,EUR,GBP,AED,SGD"')
    _add_dropdown(ws, get_column_letter(col_map["property_type"]),    4, 53,
                  '"commercial,residential"')
    _add_dropdown(ws, get_column_letter(col_map["gst_applicable"]),   4, 53,
                  '"yes,no"')
    _add_dropdown(ws, get_column_letter(col_map["gst_rate"]),         4, 53,
                  '"0,5,12,18,28"')
    _add_dropdown(ws, get_column_letter(col_map["transaction_type"]), 4, 53,
                  '"intra,inter"')

    _instructions_sheet(wb, [
        ("property_type",   "'commercial' attracts GST (18%). 'residential' is usually exempt."),
        ("gst_applicable",  "Enter 'yes' for commercial, typically 'no' for residential."),
        ("gst_rate",        "Standard rate for commercial property rental: 18%"),
        ("transaction_type","'intra' = same state (CGST+SGST), 'inter' = different state (IGST)"),
        ("tenant_gstin",    "Required for commercial GST invoices. Leave blank for residential."),
        ("late_fees",       "Any late payment fee amount in currency units."),
    ], "Instructions")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════════
#  PAYCHECK TEMPLATE
# ═══════════════════════════════════════════════════════════════════════════════

def create_paycheck_template() -> bytes:
    wb  = Workbook()
    ws  = wb.active
    ws.title = "Paychecks"
    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A3"

    COLS = [
        ("pay_period_start", 14, "Pay Period Start\n(DD/MM/YYYY)"),
        ("pay_period_end",   14, "Pay Period End\n(DD/MM/YYYY)"),
        ("pay_date",         14, "Pay Date\n(DD/MM/YYYY)"),
        ("currency",         12, "Currency"),
        ("working_days",     12, "Working Days"),
        ("paid_days",        10, "Paid Days"),
        # Company
        ("company_name",     24, "Company Name\n(optional override)"),
        ("company_address",  26, "Company Address"),
        ("company_city",     14, "Company City"),
        ("company_state",    16, "Company State"),
        ("company_pincode",  12, "Pincode"),
        ("company_pan",      14, "Company PAN"),
        # Employee
        ("employee_name",    22, "Employee Name"),
        ("employee_id",      14, "Employee ID"),
        ("department",       18, "Department"),
        ("designation",      22, "Designation"),
        ("employee_pan",     14, "Employee PAN"),
        ("bank_name",        18, "Bank Name"),
        ("account_no",       18, "Account No"),
        ("ifsc",             14, "IFSC Code"),
        ("employee_email",   22, "Employee Email"),
        ("employee_phone",   16, "Employee Phone"),
        ("date_of_joining",  14, "Date of Joining\n(DD/MM/YYYY)"),
        ("location",         16, "Work Location"),
        # Earnings
        ("basic",            14, "Basic Pay"),
        ("hra",              14, "HRA"),
        ("da",               14, "Dearness Allowance"),
        ("ta",               14, "Transport Allow."),
        ("special_allowance",16, "Special Allowance"),
        ("bonus",            14, "Bonus"),
        ("other_earnings",   14, "Other Earnings"),
        ("other_earnings_label", 18, "Other Earnings Label"),
        # Deduction flags & overrides
        ("pf_applicable",    12, "PF Applicable?\n(yes/no)"),
        ("esi_applicable",   12, "ESI Applicable?\n(yes/no)"),
        ("professional_tax", 16, "Professional Tax\n(monthly)"),
        ("tds",              14, "TDS (monthly)"),
        ("advance",          14, "Advance Deduction"),
        ("other_deductions", 14, "Other Deductions"),
        ("other_deductions_label", 20, "Other Deductions Label"),
    ]

    ws.cell(1, 1, "# PAYCHECK BULK TEMPLATE — Fill from Row 4 onwards. Row 3 = Sample.").font = \
        Font(name="Calibri", bold=True, color="CC0000", size=10)
    ws.merge_cells(f"A1:{get_column_letter(len(COLS))}1")
    ws.row_dimensions[2].height = 32

    for col_idx, (key, width, label) in enumerate(COLS, start=1):
        _header(ws, 2, col_idx, label, width)

    sample = {
        "pay_period_start": "01/04/2026", "pay_period_end": "30/04/2026",
        "pay_date": "05/05/2026", "currency": "INR",
        "working_days": "26", "paid_days": "26",
        "employee_name": "Priya Sharma", "employee_id": "EMP-0042",
        "department": "Engineering", "designation": "Senior Software Engineer",
        "employee_pan": "ABCDE1234F",
        "bank_name": "ICICI Bank", "account_no": "123456789012",
        "ifsc": "ICIC0001234",
        "employee_email": "priya@company.com", "employee_phone": "9876543210",
        "date_of_joining": "15/07/2020", "location": "Bangalore",
        "basic": "50000", "hra": "20000", "da": "0",
        "ta": "1600", "special_allowance": "8400", "bonus": "0",
        "pf_applicable": "yes", "esi_applicable": "no",
        "professional_tax": "200", "tds": "3500",
    }
    col_map = {key: i + 1 for i, (key, _, _) in enumerate(COLS)}
    for col_idx, (key, _, _) in enumerate(COLS, start=1):
        _sample(ws, 3, col_idx, sample.get(key, ""))

    for data_row in range(4, 54):
        for col_idx in range(1, len(COLS) + 1):
            _input(ws, data_row, col_idx)

    _add_dropdown(ws, get_column_letter(col_map["currency"]),       4, 53,
                  '"INR,USD,EUR,GBP,AED,SGD"')
    _add_dropdown(ws, get_column_letter(col_map["pf_applicable"]),  4, 53,
                  '"yes,no"')
    _add_dropdown(ws, get_column_letter(col_map["esi_applicable"]), 4, 53,
                  '"yes,no"')

    _instructions_sheet(wb, [
        ("basic",             "Basic salary. PF is computed on min(basic, 15,000) at 12%."),
        ("hra",               "House Rent Allowance — typically 40-50% of basic."),
        ("da",                "Dearness Allowance — usually for government / PSU employees."),
        ("ta",                "Transport / Conveyance Allowance (exempt up to Rs.1,600/month)."),
        ("pf_applicable",     "Enter 'yes' to auto-compute 12% PF on basic (capped at 15,000)."),
        ("esi_applicable",    "Enter 'yes' to auto-compute ESI if gross <= Rs.21,000."),
        ("professional_tax",  "Monthly amount. Max Rs.2,500/year. Varies by state."),
        ("tds",               "Monthly TDS deducted as per income-tax slab computation."),
        ("advance",           "Salary advance recovery this month."),
        ("other_deductions",  "Any other deduction; label it in 'Other Deductions Label' column."),
    ], "Instructions")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
