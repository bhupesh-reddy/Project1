"""
tax_engine.py — Indian tax calculations: GST (CGST/SGST/IGST), TDS, PF, ESI,
Professional Tax, and amount-to-words (Indian numbering: lakh, crore).
All fields are user-editable; this module only computes defaults.
"""

from __future__ import annotations
import re


# ── GST ───────────────────────────────────────────────────────────────────────

def calculate_gst(
    taxable_amount: float,
    gst_rate: float,
    transaction_type: str = "intra",   # "intra" | "inter"
) -> dict:
    """
    Return a breakdown of CGST/SGST (intra-state) or IGST (inter-state).

    Returned keys
    -------------
    taxable_amount, gst_rate,
    cgst_rate, sgst_rate, igst_rate,
    cgst_amount, sgst_amount, igst_amount,
    total_tax, total_with_tax
    """
    gst_amount = taxable_amount * gst_rate / 100

    if transaction_type == "intra":
        half      = round(gst_amount / 2, 2)
        cgst      = half
        sgst      = round(gst_amount - half, 2)   # handles odd paise
        igst      = 0.0
        c_rate    = gst_rate / 2
        s_rate    = gst_rate / 2
        i_rate    = 0.0
    else:
        cgst, sgst = 0.0, 0.0
        igst       = round(gst_amount, 2)
        c_rate = s_rate = 0.0
        i_rate = gst_rate

    return {
        "taxable_amount": round(taxable_amount, 2),
        "gst_rate":       gst_rate,
        "cgst_rate":      c_rate,
        "sgst_rate":      s_rate,
        "igst_rate":      i_rate,
        "cgst_amount":    cgst,
        "sgst_amount":    sgst,
        "igst_amount":    igst,
        "total_tax":      round(cgst + sgst + igst, 2),
        "total_with_tax": round(taxable_amount + cgst + sgst + igst, 2),
    }


def gst_on_items(items: list[dict], transaction_type: str = "intra") -> dict:
    """
    Aggregate GST totals across all line items.

    Each item dict must have:
        taxable_value, gst_rate
    Returns: subtotal, total_discount, taxable_amount,
             cgst, sgst, igst, total_tax, grand_total
    """
    subtotal        = 0.0
    total_discount  = 0.0
    taxable_total   = 0.0
    cgst_total      = 0.0
    sgst_total      = 0.0
    igst_total      = 0.0

    processed = []
    for item in items:
        qty      = float(item.get("quantity", 0))
        rate     = float(item.get("rate", 0))
        disc_pct = float(item.get("discount_pct", 0))
        gst_rate = float(item.get("gst_rate", 0))

        gross        = qty * rate
        disc_amt     = round(gross * disc_pct / 100, 2)
        taxable_val  = round(gross - disc_amt, 2)
        gst_detail   = calculate_gst(taxable_val, gst_rate, transaction_type)

        subtotal       += gross
        total_discount += disc_amt
        taxable_total  += taxable_val
        cgst_total     += gst_detail["cgst_amount"]
        sgst_total     += gst_detail["sgst_amount"]
        igst_total     += gst_detail["igst_amount"]

        processed.append({**item,
            "gross":          round(gross, 2),
            "discount_amount": disc_amt,
            "taxable_value":  taxable_val,
            **{k: gst_detail[k] for k in
               ("cgst_rate","sgst_rate","igst_rate",
                "cgst_amount","sgst_amount","igst_amount","total_tax")},
            "line_total":     gst_detail["total_with_tax"],
        })

    total_tax  = round(cgst_total + sgst_total + igst_total, 2)
    grand_total = round(taxable_total + total_tax, 2)

    return {
        "items":          processed,
        "subtotal":       round(subtotal, 2),
        "total_discount": round(total_discount, 2),
        "taxable_amount": round(taxable_total, 2),
        "cgst":           round(cgst_total, 2),
        "sgst":           round(sgst_total, 2),
        "igst":           round(igst_total, 2),
        "total_tax":      total_tax,
        "grand_total":    grand_total,
    }


# ── TDS ───────────────────────────────────────────────────────────────────────

def calculate_tds(gross_amount: float, tds_rate: float) -> dict:
    tds_amount = round(gross_amount * tds_rate / 100, 2)
    return {
        "gross_amount": round(gross_amount, 2),
        "tds_rate":     tds_rate,
        "tds_amount":   tds_amount,
        "net_amount":   round(gross_amount - tds_amount, 2),
    }


# ── Payroll ───────────────────────────────────────────────────────────────────

PF_WAGE_CEILING   = 15_000   # PF applicable on basic up to this limit
ESI_GROSS_CEILING = 21_000   # ESI applicable if gross salary <= this limit
PF_RATE           = 0.12     # 12 % employee + 12 % employer
ESI_EE_RATE       = 0.0075   # 0.75 % employee
ESI_ER_RATE       = 0.0325   # 3.25 % employer


def calculate_payroll(
    basic:              float,
    hra:                float = 0.0,
    da:                 float = 0.0,
    ta:                 float = 0.0,
    special_allowance:  float = 0.0,
    bonus:              float = 0.0,
    other_earnings:     float = 0.0,
    # Deduction switches
    pf_applicable:      bool  = True,
    esi_applicable:     bool  = True,
    professional_tax:   float = 0.0,   # annual PT / 12
    tds_monthly:        float = 0.0,
    advance:            float = 0.0,
    other_deductions:   float = 0.0,
    # Overrides (user-editable)
    pf_employee_override:  float | None = None,
    esi_employee_override: float | None = None,
) -> dict:
    """
    Compute gross pay, statutory deductions and net pay.
    Any computed value can be overridden by the caller.
    """
    gross = basic + hra + da + ta + special_allowance + bonus + other_earnings

    # PF
    pf_wage       = min(basic, PF_WAGE_CEILING)
    pf_employee   = round(pf_wage * PF_RATE, 2) if pf_applicable else 0.0
    pf_employer   = round(pf_wage * PF_RATE, 2) if pf_applicable else 0.0
    if pf_employee_override is not None:
        pf_employee = pf_employee_override

    # ESI
    esi_employee  = round(gross * ESI_EE_RATE, 2) if (esi_applicable and gross <= ESI_GROSS_CEILING) else 0.0
    esi_employer  = round(gross * ESI_ER_RATE, 2) if (esi_applicable and gross <= ESI_GROSS_CEILING) else 0.0
    if esi_employee_override is not None:
        esi_employee = esi_employee_override

    total_deductions = round(
        pf_employee + esi_employee + professional_tax
        + tds_monthly + advance + other_deductions, 2
    )
    net_pay = round(gross - total_deductions, 2)
    ctc     = round(gross + pf_employer + esi_employer, 2)

    return {
        # Earnings
        "basic": basic, "hra": hra, "da": da, "ta": ta,
        "special_allowance": special_allowance, "bonus": bonus,
        "other_earnings": other_earnings,
        "gross": round(gross, 2),
        # Deductions
        "pf_employee":     pf_employee,
        "pf_employer":     pf_employer,
        "esi_employee":    esi_employee,
        "esi_employer":    esi_employer,
        "professional_tax": professional_tax,
        "tds_monthly":     tds_monthly,
        "advance":         advance,
        "other_deductions":other_deductions,
        "total_deductions":total_deductions,
        # Summary
        "net_pay": net_pay,
        "ctc":     ctc,
    }


# ── Amount in words (Indian system) ──────────────────────────────────────────

_ONES = [
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen",
]
_TENS = ["", "", "Twenty", "Thirty", "Forty",
         "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"]

_CURRENCY_NAMES: dict[str, tuple[str, str]] = {
    "INR": ("Rupees", "Paise"),
    "USD": ("Dollars", "Cents"),
    "EUR": ("Euros",   "Cents"),
    "GBP": ("Pounds",  "Pence"),
    "AED": ("Dirhams", "Fils"),
    "SGD": ("Dollars", "Cents"),
    "JPY": ("Yen",     "Sen"),
    "CAD": ("Dollars", "Cents"),
    "AUD": ("Dollars", "Cents"),
    "CHF": ("Francs",  "Centimes"),
}


def _below_hundred(n: int) -> str:
    if n < 20:
        return _ONES[n]
    t = _TENS[n // 10]
    o = _ONES[n % 10]
    return t + (" " + o if o else "")


def _below_thousand(n: int) -> str:
    if n >= 100:
        h   = _ONES[n // 100] + " Hundred"
        rem = n % 100
        return h + (" " + _below_hundred(rem) if rem else "")
    return _below_hundred(n)


def _to_words(n: int) -> str:
    if n == 0:
        return "Zero"
    parts: list[str] = []
    if n >= 1_00_00_00_000:                                # Arab
        parts.append(_below_thousand(n // 1_00_00_00_000) + " Arab")
        n %= 1_00_00_00_000
    if n >= 1_00_00_000:                                   # Crore
        parts.append(_below_hundred(n // 1_00_00_000) + " Crore")
        n %= 1_00_00_000
    if n >= 1_00_000:                                      # Lakh
        parts.append(_below_hundred(n // 1_00_000) + " Lakh")
        n %= 1_00_000
    if n >= 1_000:                                         # Thousand
        parts.append(_below_hundred(n // 1_000) + " Thousand")
        n %= 1_000
    if n > 0:
        parts.append(_below_thousand(n))
    return " ".join(parts)


def amount_to_words(amount: float, currency_code: str = "INR") -> str:
    """
    Convert a monetary amount to Indian-style words.

    Examples
    --------
    118000   → "Rupees One Lakh Eighteen Thousand Only"
    1234.50  → "Rupees One Thousand Two Hundred Thirty Four and Fifty Paise Only"
    """
    amount  = round(float(amount), 2)
    major_n = int(amount)
    minor_n = round((amount - major_n) * 100)

    major_w, minor_w = _CURRENCY_NAMES.get(currency_code, ("Units", "Subunits"))

    result = _to_words(major_n) + f" {major_w}"
    if minor_n > 0:
        result += f" and {_to_words(minor_n)} {minor_w}"
    return result + " Only"


# ── Validators ────────────────────────────────────────────────────────────────

def validate_gstin(gstin: str) -> bool:
    """Validate 15-character GSTIN."""
    pattern = r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$"
    return bool(re.match(pattern, gstin.strip().upper()))


def validate_pan(pan: str) -> bool:
    """Validate 10-character PAN."""
    pattern = r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$"
    return bool(re.match(pattern, pan.strip().upper()))
