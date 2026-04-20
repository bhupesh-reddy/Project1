"""
main.py — Invoice Generator Pro | Home page & Company Settings
"""

import json
import sys
from pathlib import Path

import streamlit as st

# ── Path bootstrap (works when launched from any CWD) ─────────────────────────
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "app"))

from core.config import (
    CURRENCIES, GST_RATES, INDIAN_STATES, PT_BY_STATE,
    load_settings, save_settings, peek_invoice_number, OUTPUT_DIR,
)

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Invoice Generator Pro",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-title  { font-size:2.4rem; font-weight:800; color:#1B3A5C; margin-bottom:0.2rem; }
    .sub-title   { font-size:1.05rem; color:#5A5A5A; margin-bottom:1.5rem; }
    .card        { background:#F0F6FF; border:1.5px solid #C8D6E2; border-radius:12px;
                   padding:1.4rem 1.6rem; text-align:center; }
    .card h3     { color:#1B3A5C; font-size:1.15rem; margin-bottom:0.3rem; }
    .card p      { color:#5A5A5A; font-size:0.88rem; margin:0; }
    .stat-box    { background:#1B3A5C; border-radius:10px; padding:1rem; text-align:center; }
    .stat-num    { font-size:2rem; font-weight:800; color:#F4A024; }
    .stat-lbl    { font-size:0.82rem; color:#adc8e6; }
    .badge-ok    { background:#E8F5E9; color:#1A7A4A; padding:2px 10px;
                   border-radius:20px; font-size:0.82rem; font-weight:600; }
    .badge-warn  { background:#FFF3E0; color:#E65100; padding:2px 10px;
                   border-radius:20px; font-size:0.82rem; font-weight:600; }
    div[data-testid="stSidebarContent"] { background:#F5F9FF; }
</style>
""", unsafe_allow_html=True)

settings = load_settings()

# ── Sidebar ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Company Settings")
    st.caption("These defaults populate every invoice. You can override per-invoice.")

    with st.form("settings_form"):
        st.markdown("**🏢 Company Identity**")
        c_name    = st.text_input("Company Name *",    value=settings.get("company_name",""))
        c_addr    = st.text_area( "Address *",         value=settings.get("company_address",""), height=70)
        c_city    = st.text_input("City *",            value=settings.get("company_city",""))
        c_state   = st.selectbox("State *",            INDIAN_STATES,
                                  index=INDIAN_STATES.index(settings["company_state"])
                                  if settings.get("company_state") in INDIAN_STATES else 0)
        c_pin     = st.text_input("Pincode",           value=settings.get("company_pincode",""))
        c_phone   = st.text_input("Phone",             value=settings.get("company_phone",""))
        c_email   = st.text_input("Email",             value=settings.get("company_email",""))

        st.markdown("**🏦 Tax & Compliance**")
        c_gstin   = st.text_input("GSTIN",             value=settings.get("company_gstin",""))
        c_pan     = st.text_input("PAN",               value=settings.get("company_pan",""))

        st.markdown("**💳 Bank Details**")
        c_bank    = st.text_input("Bank Name",         value=settings.get("bank_name",""))
        c_acc     = st.text_input("Account Number",    value=settings.get("account_no",""))
        c_ifsc    = st.text_input("IFSC Code",         value=settings.get("ifsc",""))

        st.markdown("**📁 Logo**")
        logo_path = st.text_input("Logo file path (PNG/JPG)",
                                   value=settings.get("logo_path",""),
                                   help="Absolute path to your company logo file.")

        st.markdown("**🔧 Defaults**")
        def_curr  = st.selectbox("Default Currency", list(CURRENCIES.keys()),
                                  index=list(CURRENCIES.keys()).index(settings["default_currency"])
                                  if settings.get("default_currency") in CURRENCIES else 0)
        def_gst   = st.selectbox("Default GST Rate %", GST_RATES,
                                  index=GST_RATES.index(int(settings.get("default_gst_rate",18)))
                                  if int(settings.get("default_gst_rate",18)) in GST_RATES else 3)
        def_terms = st.text_area("Default Payment Terms",
                                  value=settings.get("default_payment_terms",""),
                                  height=60)
        out_dir   = st.text_input("Default Save Location",
                                   value=settings.get("output_dir", str(OUTPUT_DIR)))

        saved = st.form_submit_button("💾 Save Settings", use_container_width=True,
                                       type="primary")
        if saved:
            updated = {
                "company_name":    c_name, "company_address":c_addr,
                "company_city":    c_city,  "company_state": c_state,
                "company_pincode": c_pin,   "company_phone": c_phone,
                "company_email":   c_email,
                "company_gstin":   c_gstin, "company_pan":   c_pan,
                "bank_name":       c_bank,  "account_no":    c_acc,
                "ifsc":            c_ifsc,  "logo_path":     logo_path,
                "default_currency":def_curr,"default_gst_rate": def_gst,
                "default_payment_terms": def_terms,
                "output_dir":      out_dir,
            }
            save_settings(updated)
            st.success("Settings saved!")
            st.rerun()

# ── Main area ─────────────────────────────────────────────────────────────────
st.markdown('<p class="main-title">📄 Invoice Generator Pro</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">Professional invoicing for Indian businesses — GST, Rental & Payroll</p>',
            unsafe_allow_html=True)

# Setup status
profile_complete = all([
    settings.get("company_name"), settings.get("company_address"),
    settings.get("company_gstin") or settings.get("company_pan"),
])
if not profile_complete:
    st.warning("**Quick setup:** Fill in your Company Settings in the left sidebar before generating invoices.")

# ── Stats row ─────────────────────────────────────────────────────────────────
from core.config import DATA_DIR
counter_file = DATA_DIR / "invoice_counter.json"
counter = {"business": 0, "rental": 0, "paycheck": 0}
if counter_file.exists():
    with open(counter_file) as f:
        counter = json.load(f)

col1, col2, col3, col4 = st.columns(4)
for col, (label, val) in zip(
    [col1, col2, col3, col4],
    [("Business Invoices", counter["business"]),
     ("Rental Invoices",   counter["rental"]),
     ("Paychecks",         counter["paycheck"]),
     ("Total Generated",   sum(counter.values()))],
):
    with col:
        st.markdown(f"""
        <div class="stat-box">
          <div class="stat-num">{val}</div>
          <div class="stat-lbl">{label}</div>
        </div>""", unsafe_allow_html=True)

st.markdown("---")

# ── Navigation cards ───────────────────────────────────────────────────────────
st.markdown("### 🚀 Create an Invoice")
c1, c2, c3, c4 = st.columns(4)

with c1:
    st.markdown("""
    <div class="card">
      <h3>🏢 Business Invoice</h3>
      <p>GST-compliant Tax Invoice for clients.<br>
         CGST/SGST or IGST. Multi-currency.</p>
    </div>""", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.page_link("pages/1_Business_Invoice.py", label="Open →", use_container_width=True)

with c2:
    st.markdown("""
    <div class="card">
      <h3>🏠 Rental Invoice</h3>
      <p>Commercial & residential property.<br>
         Rent, utilities, GST breakdown.</p>
    </div>""", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.page_link("pages/2_Rental_Invoice.py", label="Open →", use_container_width=True)

with c3:
    st.markdown("""
    <div class="card">
      <h3>💰 Paycheck / Salary Slip</h3>
      <p>Employee salary slip with PF, ESI,<br>
         TDS, PT auto-calculations.</p>
    </div>""", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.page_link("pages/3_Paycheck.py", label="Open →", use_container_width=True)

with c4:
    st.markdown("""
    <div class="card">
      <h3>📦 Bulk Generate</h3>
      <p>Upload filled Excel template.<br>
         Download all PDFs as a ZIP.</p>
    </div>""", unsafe_allow_html=True)
    st.markdown("<br>", unsafe_allow_html=True)
    st.page_link("pages/4_Bulk_Upload.py", label="Open →", use_container_width=True)

st.markdown("---")

# ── Next invoice numbers preview ──────────────────────────────────────────────
st.markdown("### 📋 Next Invoice Numbers")
n1, n2, n3 = st.columns(3)
with n1:
    st.info(f"**Business:** `{peek_invoice_number('INV')}`")
with n2:
    st.info(f"**Rental:**   `{peek_invoice_number('RNT')}`")
with n3:
    st.info(f"**Paycheck:** `{peek_invoice_number('PAY')}`")

st.markdown("---")
st.caption("Invoice Generator Pro  |  Built with Streamlit & ReportLab  |  Indian Tax System (GST / TDS / PF / ESI)")
