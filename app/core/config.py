"""
config.py — Central configuration: paths, currencies, tax tables, invoice counter.
"""

import json
from pathlib import Path
from datetime import datetime

# ── Directory layout ──────────────────────────────────────────────────────────
BASE_DIR      = Path(__file__).parent.parent.parent   # project root
DATA_DIR      = BASE_DIR / "data"
ASSETS_DIR    = BASE_DIR / "assets"
TEMPLATES_DIR = BASE_DIR / "templates"
OUTPUT_DIR    = BASE_DIR / "output"

COUNTER_FILE  = DATA_DIR / "invoice_counter.json"
SETTINGS_FILE = DATA_DIR / "settings.json"

# Ensure all runtime dirs exist
for _d in [DATA_DIR, ASSETS_DIR, TEMPLATES_DIR, OUTPUT_DIR]:
    _d.mkdir(parents=True, exist_ok=True)

# ── Currency catalogue ────────────────────────────────────────────────────────
CURRENCIES: dict[str, dict] = {
    "INR — Indian Rupee (₹)":         {"code": "INR", "symbol": "Rs.", "unicode": "₹"},
    "USD — US Dollar ($)":             {"code": "USD", "symbol": "$",   "unicode": "$"},
    "EUR — Euro (€)":                  {"code": "EUR", "symbol": "EUR", "unicode": "€"},
    "GBP — British Pound (£)":         {"code": "GBP", "symbol": "GBP", "unicode": "£"},
    "AED — UAE Dirham (د.إ)":          {"code": "AED", "symbol": "AED", "unicode": "AED"},
    "SGD — Singapore Dollar (S$)":     {"code": "SGD", "symbol": "SGD", "unicode": "S$"},
    "JPY — Japanese Yen (¥)":          {"code": "JPY", "symbol": "JPY", "unicode": "¥"},
    "CAD — Canadian Dollar (CA$)":     {"code": "CAD", "symbol": "CAD", "unicode": "CA$"},
    "AUD — Australian Dollar (A$)":    {"code": "AUD", "symbol": "AUD", "unicode": "A$"},
    "CHF — Swiss Franc (CHF)":         {"code": "CHF", "symbol": "CHF", "unicode": "CHF"},
}

CURRENCY_KEYS = list(CURRENCIES.keys())

# ── Indian GST ────────────────────────────────────────────────────────────────
GST_RATES     = [0, 5, 12, 18, 28]            # standard slabs
TDS_RATES     = [1, 2, 5, 10, 20, 30]         # common TDS %

TRANSACTION_TYPES = {
    "Intra-State (CGST + SGST)": "intra",
    "Inter-State (IGST)":         "inter",
}

# ── Indian states ─────────────────────────────────────────────────────────────
INDIAN_STATES = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi",
    "Jammu and Kashmir", "Ladakh", "Lakshadweep", "Puducherry",
]

# Annual professional tax (INR) by state — 0 = not applicable
PT_BY_STATE: dict[str, float] = {
    "Maharashtra": 2500, "Karnataka": 2400, "Tamil Nadu": 2400,
    "West Bengal": 2400, "Andhra Pradesh": 2400, "Telangana": 2400,
    "Gujarat": 2400, "Madhya Pradesh": 2400, "Kerala": 1200,
    "Odisha": 2400, "Assam": 2400, "Meghalaya": 2400,
    "Delhi": 0, "Rajasthan": 0, "Uttar Pradesh": 0, "Haryana": 0,
    "Punjab": 0, "Himachal Pradesh": 0, "Uttarakhand": 0,
}

# ── UOM options ───────────────────────────────────────────────────────────────
UNITS = ["Nos", "Hrs", "Days", "Month", "Kg", "Ltrs", "Mtr", "Sqft", "Set", "Lot", "Other"]

# ── Invoice number helpers ────────────────────────────────────────────────────
_PREFIX_KEY = {"INV": "business", "RNT": "rental", "PAY": "paycheck"}


def _load_counter() -> dict:
    _default = {"business": 0, "rental": 0, "paycheck": 0}
    if not COUNTER_FILE.exists():
        return _default
    try:
        with COUNTER_FILE.open() as f:
            data = json.load(f)
        # Ensure all keys exist
        for k in _default:
            data.setdefault(k, 0)
        return data
    except Exception:
        return _default


def _save_counter(data: dict) -> None:
    with COUNTER_FILE.open("w") as f:
        json.dump(data, f, indent=2)


def get_invoice_number(prefix: str = "INV") -> str:
    """Increment and return the next invoice number."""
    data = _load_counter()
    key  = _PREFIX_KEY.get(prefix, "business")
    data[key] = data.get(key, 0) + 1
    _save_counter(data)
    return f"{prefix}-{datetime.now().year}-{data[key]:04d}"


def peek_invoice_number(prefix: str = "INV") -> str:
    """Preview next invoice number WITHOUT incrementing."""
    data = _load_counter()
    key  = _PREFIX_KEY.get(prefix, "business")
    nxt  = data.get(key, 0) + 1
    return f"{prefix}-{datetime.now().year}-{nxt:04d}"


def reset_counter(prefix: str) -> None:
    data = _load_counter()
    data[_PREFIX_KEY.get(prefix, "business")] = 0
    _save_counter(data)


# ── App settings (company profile + prefs) ────────────────────────────────────
DEFAULT_SETTINGS: dict = {
    "company_name":    "",
    "company_address": "",
    "company_city":    "",
    "company_state":   "Maharashtra",
    "company_pincode": "",
    "company_phone":   "",
    "company_email":   "",
    "company_gstin":   "",
    "company_pan":     "",
    "bank_name":       "",
    "account_no":      "",
    "ifsc":            "",
    "default_currency":"INR — Indian Rupee (₹)",
    "default_gst_rate": 18,
    "default_payment_terms": "Payment within 30 days of invoice date.",
    "logo_path":       "",
    "output_dir":      str(OUTPUT_DIR),
}


def load_settings() -> dict:
    if not SETTINGS_FILE.exists():
        return DEFAULT_SETTINGS.copy()
    try:
        with SETTINGS_FILE.open() as f:
            data = json.load(f)
        for k, v in DEFAULT_SETTINGS.items():
            data.setdefault(k, v)
        return data
    except Exception:
        return DEFAULT_SETTINGS.copy()


def save_settings(settings: dict) -> None:
    with SETTINGS_FILE.open("w") as f:
        json.dump(settings, f, indent=2)


def fmt_currency(amount: float, symbol: str) -> str:
    """Format a number as currency with Indian grouping for INR."""
    if symbol in ("Rs.", "₹"):
        # Indian grouping: 1,00,000
        s = f"{amount:,.2f}"
        # Convert standard grouping to Indian grouping
        parts = s.split(".")
        integer = parts[0].replace(",", "")
        if len(integer) > 3:
            last3  = integer[-3:]
            rest   = integer[:-3]
            groups = []
            while len(rest) > 2:
                groups.insert(0, rest[-2:])
                rest = rest[:-2]
            if rest:
                groups.insert(0, rest)
            integer = ",".join(groups) + "," + last3
        return f"{symbol} {integer}.{parts[1]}"
    return f"{symbol} {amount:,.2f}"
