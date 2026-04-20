"""
excel_reader.py — Read bulk invoice data from Excel templates.

Each function parses a specific template sheet and returns a list of
invoice data dicts ready to be passed to pdf_generator functions.
"""

from __future__ import annotations

import pandas as pd
from pathlib import Path
from datetime import datetime


# ── Helpers ───────────────────────────────────────────────────────────────────

def _safe(val, default=""):
    """Convert NaN / None to a safe default."""
    if val is None:
        return default
    try:
        import math
        if math.isnan(float(val)):
            return default
    except (TypeError, ValueError):
        pass
    return val


def _safe_float(val, default=0.0) -> float:
    try:
        v = float(val)
        import math
        return default if math.isnan(v) else v
    except (TypeError, ValueError):
        return default


def _fmt_date(val) -> str:
    """Return date as DD/MM/YYYY string."""
    if pd.isna(val) if hasattr(pd, "isna") else val is None:
        return ""
    try:
        if isinstance(val, (datetime,)):
            return val.strftime("%d/%m/%Y")
        return str(val)
    except Exception:
        return str(val) if val else ""


def _read_sheet(file_bytes: bytes, sheet_name: str) -> pd.DataFrame:
    """Read one sheet from an Excel file (bytes)."""
    import io
    df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=sheet_name,
                       header=0, dtype=str)
    # Drop fully empty rows
    df = df.dropna(how="all")
    return df


# ── Validation helpers ────────────────────────────────────────────────────────

class ValidationError(Exception):
    pass


def validate_bulk_df(df: pd.DataFrame, required_cols: list[str], sheet: str):
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValidationError(
            f"Sheet '{sheet}' is missing columns: {', '.join(missing)}\n"
            "Please use the official template downloaded from the app."
        )


# ── Business Invoice ──────────────────────────────────────────────────────────

BUSINESS_REQUIRED = [
    "invoice_date", "due_date", "client_name",
    "item1_description", "item1_qty", "item1_rate",
]

ITEM_COLS = 5   # up to 5 line items per row in bulk template


def read_business_invoices(file_bytes: bytes, company_defaults: dict) -> list[dict]:
    """
    Parse the Business Invoice bulk template.
    Returns list of invoice data dicts.
    """
    df = _read_sheet(file_bytes, "Business_Invoices")
    # Skip rows that start with '#' (comment/sample rows)
    df = df[~df.iloc[:, 0].astype(str).str.startswith("#")]
    df = df.reset_index(drop=True)

    results = []
    from .config import get_invoice_number, CURRENCIES
    from .tax_engine import gst_on_items, amount_to_words

    for _, row in df.iterrows():
        def r(col, default=""):
            return _safe(row.get(col, default), default)

        def rf(col, default=0.0):
            return _safe_float(row.get(col, default), default)

        # Currency
        currency_key = r("currency", "INR — Indian Rupee (₹)")
        # try to match by code
        curr_info = {"code": "INR", "symbol": "Rs.", "unicode": "₹"}
        for k, v in CURRENCIES.items():
            if v["code"] == currency_key or k == currency_key:
                curr_info = v
                break

        # Line items
        items_raw = []
        for i in range(1, ITEM_COLS + 1):
            desc = r(f"item{i}_description")
            if not desc:
                continue
            items_raw.append({
                "description":  desc,
                "hsn_sac":      r(f"item{i}_hsn_sac"),
                "quantity":     rf(f"item{i}_qty", 1),
                "unit":         r(f"item{i}_unit", "Nos"),
                "rate":         rf(f"item{i}_rate"),
                "discount_pct": rf(f"item{i}_discount_pct"),
                "gst_rate":     rf(f"item{i}_gst_rate", 18),
            })

        trans_type = r("transaction_type", "intra")
        if "inter" in trans_type.lower():
            trans_type = "inter"
        else:
            trans_type = "intra"

        totals_raw = gst_on_items(items_raw, trans_type)
        totals_raw["amount_in_words"] = amount_to_words(
            totals_raw["grand_total"], curr_info["code"]
        )

        inv_number = get_invoice_number("INV")

        invoice = {
            "company": {
                "name":       r("company_name")    or company_defaults.get("company_name",""),
                "address":    r("company_address") or company_defaults.get("company_address",""),
                "city":       r("company_city")    or company_defaults.get("company_city",""),
                "state":      r("company_state")   or company_defaults.get("company_state",""),
                "pincode":    r("company_pincode") or company_defaults.get("company_pincode",""),
                "phone":      r("company_phone")   or company_defaults.get("company_phone",""),
                "email":      r("company_email")   or company_defaults.get("company_email",""),
                "gstin":      r("company_gstin")   or company_defaults.get("company_gstin",""),
                "pan":        r("company_pan")     or company_defaults.get("company_pan",""),
                "bank_name":  r("bank_name")       or company_defaults.get("bank_name",""),
                "account_no": r("account_no")      or company_defaults.get("account_no",""),
                "ifsc":       r("ifsc")            or company_defaults.get("ifsc",""),
                "logo_path":  company_defaults.get("logo_path",""),
            },
            "invoice": {
                "number":           inv_number,
                "date":             _fmt_date(row.get("invoice_date","")),
                "due_date":         _fmt_date(row.get("due_date","")),
                "po_number":        r("po_number"),
                "currency":         curr_info["code"],
                "currency_symbol":  curr_info["symbol"],
                "transaction_type": trans_type,
                "place_of_supply":  r("place_of_supply"),
            },
            "client": {
                "name":     r("client_name"),
                "company":  r("client_company"),
                "address":  r("client_address"),
                "city":     r("client_city"),
                "state":    r("client_state"),
                "pincode":  r("client_pincode"),
                "gstin":    r("client_gstin"),
                "email":    r("client_email"),
                "phone":    r("client_phone"),
            },
            "items":   totals_raw["items"],
            "totals":  totals_raw,
            "payment": {
                "terms": r("payment_terms", company_defaults.get("default_payment_terms","")),
                "notes": r("notes"),
            },
        }
        results.append(invoice)

    return results


# ── Rental Invoice ────────────────────────────────────────────────────────────

def read_rental_invoices(file_bytes: bytes, company_defaults: dict) -> list[dict]:
    df = _read_sheet(file_bytes, "Rental_Invoices")
    df = df[~df.iloc[:, 0].astype(str).str.startswith("#")].reset_index(drop=True)

    results = []
    from .config import get_invoice_number, CURRENCIES
    from .tax_engine import calculate_gst, amount_to_words

    for _, row in df.iterrows():
        def r(col, default=""):
            return _safe(row.get(col, default), default)

        def rf(col, default=0.0):
            return _safe_float(row.get(col, default), default)

        curr_info = {"code": "INR", "symbol": "Rs."}
        for k, v in CURRENCIES.items():
            if v["code"] == r("currency","INR") or k == r("currency","INR"):
                curr_info = v
                break

        chg = {
            "rent":        rf("rent"),
            "electricity": rf("electricity"),
            "water":       rf("water"),
            "gas":         rf("gas"),
            "maintenance": rf("maintenance"),
            "parking":     rf("parking"),
            "late_fees":   rf("late_fees"),
            "other":       rf("other_charges"),
            "other_label": r("other_label", "Other"),
        }
        subtotal = sum([chg["rent"], chg["electricity"], chg["water"],
                        chg["gas"], chg["maintenance"], chg["parking"],
                        chg["late_fees"], chg["other"]])

        gst_applicable = str(r("gst_applicable","no")).lower() in ("yes","true","1","y")
        gst_rate_val   = rf("gst_rate", 0)
        trans_type     = "inter" if "inter" in r("transaction_type","intra").lower() else "intra"

        gst_detail = {"applicable": gst_applicable, "rate": gst_rate_val,
                      "type": trans_type, "cgst": 0, "sgst": 0, "igst": 0}
        total_tax  = 0.0
        if gst_applicable and gst_rate_val:
            g = calculate_gst(subtotal, gst_rate_val, trans_type)
            gst_detail.update({
                "cgst": g["cgst_amount"], "sgst": g["sgst_amount"],
                "igst": g["igst_amount"],
            })
            total_tax = g["total_tax"]

        grand_total = round(subtotal + total_tax, 2)
        inv_number  = get_invoice_number("RNT")

        invoice = {
            "landlord": {
                "name":       r("landlord_name")    or company_defaults.get("company_name",""),
                "company":    r("landlord_company") or company_defaults.get("company_name",""),
                "address":    r("landlord_address") or company_defaults.get("company_address",""),
                "phone":      r("landlord_phone")   or company_defaults.get("company_phone",""),
                "email":      r("landlord_email")   or company_defaults.get("company_email",""),
                "pan":        r("landlord_pan")     or company_defaults.get("company_pan",""),
                "bank_name":  r("bank_name")        or company_defaults.get("bank_name",""),
                "account_no": r("account_no")       or company_defaults.get("account_no",""),
                "ifsc":       r("ifsc")             or company_defaults.get("ifsc",""),
                "logo_path":  company_defaults.get("logo_path",""),
            },
            "tenant": {
                "name":    r("tenant_name"), "company": r("tenant_company"),
                "address": r("tenant_address"), "city": r("tenant_city"),
                "state":   r("tenant_state"),   "phone": r("tenant_phone"),
                "email":   r("tenant_email"),   "gstin": r("tenant_gstin"),
            },
            "property": {
                "address": r("property_address"), "unit_no": r("unit_no"),
                "type":    r("property_type","residential").lower(),
                "city":    r("property_city"),   "state": r("property_state"),
            },
            "invoice": {
                "number":          inv_number,
                "date":            _fmt_date(row.get("invoice_date","")),
                "due_date":        _fmt_date(row.get("due_date","")),
                "period_from":     _fmt_date(row.get("period_from","")),
                "period_to":       _fmt_date(row.get("period_to","")),
                "currency":        curr_info["code"],
                "currency_symbol": curr_info["symbol"],
            },
            "charges": chg,
            "gst":     gst_detail,
            "totals": {
                "subtotal":        round(subtotal, 2),
                "total_tax":       round(total_tax, 2),
                "total":           grand_total,
                "amount_in_words": amount_to_words(grand_total, curr_info["code"]),
            },
            "notes": r("notes"),
        }
        results.append(invoice)

    return results


# ── Paycheck ──────────────────────────────────────────────────────────────────

def read_paychecks(file_bytes: bytes, company_defaults: dict) -> list[dict]:
    df = _read_sheet(file_bytes, "Paychecks")
    df = df[~df.iloc[:, 0].astype(str).str.startswith("#")].reset_index(drop=True)

    results = []
    from .config import get_invoice_number, CURRENCIES
    from .tax_engine import calculate_payroll, amount_to_words

    for _, row in df.iterrows():
        def r(col, default=""):
            return _safe(row.get(col, default), default)

        def rf(col, default=0.0):
            return _safe_float(row.get(col, default), default)

        curr_info = {"code": "INR", "symbol": "Rs."}
        for k, v in CURRENCIES.items():
            if v["code"] == r("currency","INR"):
                curr_info = v
                break

        pf_app  = str(r("pf_applicable","yes")).lower() in ("yes","true","1","y")
        esi_app = str(r("esi_applicable","yes")).lower() in ("yes","true","1","y")

        payroll = calculate_payroll(
            basic=rf("basic"),
            hra=rf("hra"), da=rf("da"), ta=rf("ta"),
            special_allowance=rf("special_allowance"),
            bonus=rf("bonus"), other_earnings=rf("other_earnings"),
            pf_applicable=pf_app, esi_applicable=esi_app,
            professional_tax=rf("professional_tax"),
            tds_monthly=rf("tds"),
            advance=rf("advance"),
            other_deductions=rf("other_deductions"),
        )

        inv_number = get_invoice_number("PAY")

        invoice = {
            "company": {
                "name":    r("company_name")    or company_defaults.get("company_name",""),
                "address": r("company_address") or company_defaults.get("company_address",""),
                "city":    r("company_city")    or company_defaults.get("company_city",""),
                "state":   r("company_state")   or company_defaults.get("company_state",""),
                "pincode": r("company_pincode") or company_defaults.get("company_pincode",""),
                "pan":     r("company_pan")     or company_defaults.get("company_pan",""),
                "logo_path": company_defaults.get("logo_path",""),
            },
            "employee": {
                "name":           r("employee_name"),
                "id":             r("employee_id"),
                "department":     r("department"),
                "designation":    r("designation"),
                "pan":            r("employee_pan"),
                "bank_name":      r("bank_name"),
                "account_no":     r("account_no"),
                "ifsc":           r("ifsc"),
                "email":          r("employee_email"),
                "phone":          r("employee_phone"),
                "date_of_joining":_fmt_date(row.get("date_of_joining","")),
                "location":       r("location"),
            },
            "pay_period": {
                "start":        _fmt_date(row.get("pay_period_start","")),
                "end":          _fmt_date(row.get("pay_period_end","")),
                "pay_date":     _fmt_date(row.get("pay_date","")),
                "working_days": int(rf("working_days", 26)),
                "paid_days":    int(rf("paid_days", 26)),
            },
            "invoice": {
                "number":          inv_number,
                "currency":        curr_info["code"],
                "currency_symbol": curr_info["symbol"],
            },
            "earnings": {
                "basic":             payroll["basic"],
                "hra":               payroll["hra"],
                "da":                payroll["da"],
                "ta":                payroll["ta"],
                "special_allowance": payroll["special_allowance"],
                "bonus":             payroll["bonus"],
                "other_earnings":    payroll["other_earnings"],
                "other_earnings_label": r("other_earnings_label","Other"),
                "gross":             payroll["gross"],
            },
            "deductions": {
                "pf_employee":          payroll["pf_employee"],
                "pf_employer":          payroll["pf_employer"],
                "esi_employee":         payroll["esi_employee"],
                "esi_employer":         payroll["esi_employer"],
                "professional_tax":     payroll["professional_tax"],
                "tds_monthly":          payroll["tds_monthly"],
                "advance":              payroll["advance"],
                "other_deductions":     payroll["other_deductions"],
                "other_deductions_label": r("other_deductions_label","Other"),
                "total_deductions":     payroll["total_deductions"],
            },
            "totals": {
                "gross":           payroll["gross"],
                "total_deductions":payroll["total_deductions"],
                "net_pay":         payroll["net_pay"],
                "ctc":             payroll["ctc"],
                "amount_in_words": amount_to_words(payroll["net_pay"], curr_info["code"]),
            },
        }
        results.append(invoice)

    return results
