"""
2_Rental_Invoice.py — Rental Invoice (Commercial & Residential)
"""

import sys
from pathlib import Path
from datetime import date, timedelta

import streamlit as st

ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT / "app"))

from core.config import (
    CURRENCIES, GST_RATES, INDIAN_STATES, TRANSACTION_TYPES,
    get_invoice_number, peek_invoice_number, load_settings,
)
from core.tax_engine import calculate_gst, amount_to_words
from core.pdf_generator import generate_rental_invoice

st.set_page_config(page_title="Rental Invoice", page_icon="🏠", layout="wide")

st.markdown("""
<style>
  .section-hdr { background:#1B3A5C; color:white; padding:6px 14px;
                 border-radius:6px; font-weight:700; font-size:0.95rem; margin-bottom:8px; }
  .charge-box  { background:#F5F9FF; border:1px solid #C8D6E2; border-radius:8px; padding:14px; }
  .grand-total { font-size:1.5rem; font-weight:800; color:#1B3A5C; }
</style>""", unsafe_allow_html=True)

st.title("🏠 Rental Invoice")
st.caption("For commercial and residential properties | GST auto-calculation")

settings = load_settings()

def _pick_folder() -> str:
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
        folder = filedialog.askdirectory(title="Select folder to save PDF")
        root.destroy()
        return folder or settings.get("output_dir", str(ROOT / "output"))
    except Exception:
        return settings.get("output_dir", str(ROOT / "output"))

# ══════════════════════════════════════════════════════════════════════════════
tab_form, tab_preview = st.tabs(["📝 Fill Invoice", "💰 Charges Preview"])

with tab_form:

    # ── Property Type toggle ──────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">🏗️ Property Type</div>', unsafe_allow_html=True)
    prop_type = st.radio("Property Type", ["🏢 Commercial", "🏡 Residential"],
                          horizontal=True, key="r_prop_type")
    is_commercial = "Commercial" in prop_type

    # ── Landlord / Property Manager ───────────────────────────────────────────
    with st.expander("👤 Landlord / Property Manager Details",
                      expanded=not bool(settings.get("company_name"))):
        ll1, ll2 = st.columns(2)
        with ll1:
            ll_name  = st.text_input("Name / Organisation *",  value=settings.get("company_name",""), key="r_ll_name")
            ll_co    = st.text_input("Company Name",            value=settings.get("company_name",""), key="r_ll_co")
            ll_addr  = st.text_area( "Address",                 value=settings.get("company_address",""), key="r_ll_addr", height=70)
            ll_phone = st.text_input("Phone",                   value=settings.get("company_phone",""), key="r_ll_phone")
        with ll2:
            ll_email = st.text_input("Email",                   value=settings.get("company_email",""), key="r_ll_email")
            ll_pan   = st.text_input("PAN",                     value=settings.get("company_pan",""),   key="r_ll_pan")
            ll_logo  = st.text_input("Logo path (PNG/JPG)",     value=settings.get("logo_path",""),     key="r_ll_logo")
        bk1, bk2, bk3 = st.columns(3)
        with bk1: ll_bank = st.text_input("Bank Name",   value=settings.get("bank_name",""),  key="r_bank")
        with bk2: ll_acc  = st.text_input("Account No",  value=settings.get("account_no",""), key="r_acc")
        with bk3: ll_ifsc = st.text_input("IFSC Code",   value=settings.get("ifsc",""),        key="r_ifsc")

    st.markdown("---")

    # ── Invoice meta ──────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">📋 Invoice Details</div>', unsafe_allow_html=True)
    m1, m2, m3 = st.columns(3)
    with m1:
        inv_no   = st.text_input("Invoice Number", value=peek_invoice_number("RNT"), key="r_inv_no")
        inv_date = st.date_input("Invoice Date",   value=date.today(), key="r_inv_date")
    with m2:
        due_date = st.date_input("Due Date",       value=date.today() + timedelta(days=5), key="r_due_date")
        pf_from  = st.date_input("Period From",    value=date.today().replace(day=1), key="r_pf")
    with m3:
        pf_to    = st.date_input("Period To",      value=date.today(), key="r_pt")
        currency_lbl = st.selectbox("Currency", list(CURRENCIES.keys()),
                                     index=list(CURRENCIES.keys()).index(settings.get("default_currency","INR — Indian Rupee (₹)"))
                                     if settings.get("default_currency") in CURRENCIES else 0,
                                     key="r_currency")
    curr_info = CURRENCIES[currency_lbl]
    sym       = curr_info["symbol"]

    st.markdown("---")

    # ── Property Details ──────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">🏗️ Property Details</div>', unsafe_allow_html=True)
    pr1, pr2, pr3 = st.columns([3,1,2])
    with pr1: prop_addr  = st.text_input("Property Address *", key="r_prop_addr")
    with pr2: unit_no    = st.text_input("Unit / Flat No",     key="r_unit_no")
    with pr3: prop_state = st.selectbox("State", INDIAN_STATES,
                                          index=INDIAN_STATES.index(settings.get("company_state","Maharashtra"))
                                          if settings.get("company_state") in INDIAN_STATES else 0,
                                          key="r_prop_state")
    prop_city = st.text_input("City", key="r_prop_city")

    st.markdown("---")

    # ── Tenant Details ────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">🧑‍💼 Tenant Details</div>', unsafe_allow_html=True)
    t1, t2 = st.columns(2)
    with t1:
        t_name  = st.text_input("Tenant Name *",     key="r_t_name")
        t_co    = st.text_input("Tenant Company",     key="r_t_co")
        t_addr  = st.text_area( "Tenant Address",     key="r_t_addr", height=60)
    with t2:
        t_city  = st.text_input("City",               key="r_t_city")
        t_state = st.selectbox("State", INDIAN_STATES,key="r_t_state")
        t_phone = st.text_input("Phone",              key="r_t_phone")
        t_email = st.text_input("Email",              key="r_t_email")
        if is_commercial:
            t_gstin = st.text_input("Tenant GSTIN (commercial)", key="r_t_gstin")
        else:
            t_gstin = ""

    st.markdown("---")

    # ── Charges ───────────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">💵 Charges</div>', unsafe_allow_html=True)
    st.caption("Enter amounts in selected currency. Leave unused fields as 0.")

    ch1, ch2, ch3 = st.columns(3)
    with ch1:
        rent         = st.number_input(f"Rent ({sym})",          min_value=0.0, step=500.0, key="r_rent")
        electricity  = st.number_input(f"Electricity ({sym})",   min_value=0.0, step=100.0, key="r_elec")
        water        = st.number_input(f"Water Charges ({sym})", min_value=0.0, step=50.0,  key="r_water")
    with ch2:
        gas          = st.number_input(f"Gas Charges ({sym})",   min_value=0.0, step=50.0,  key="r_gas")
        maintenance  = st.number_input(f"Maintenance ({sym})",   min_value=0.0, step=100.0, key="r_maint")
        parking      = st.number_input(f"Parking ({sym})",       min_value=0.0, step=100.0, key="r_park")
    with ch3:
        late_fees    = st.number_input(f"Late Payment Fees ({sym})", min_value=0.0, step=100.0, key="r_late")
        other_lbl    = st.text_input("Other Charge Label",        value="Other Charges",     key="r_olbl")
        other_amt    = st.number_input(f"Other Amount ({sym})",   min_value=0.0, step=100.0, key="r_oamt")

    subtotal = rent + electricity + water + gas + maintenance + parking + late_fees + other_amt

    # ── GST ───────────────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-hdr">🧾 GST (if applicable)</div>', unsafe_allow_html=True)

    gst_note = "Commercial property rental: GST @ 18% generally applicable." \
               " Residential rental: exempt (RCM may apply for GST-registered landlords)."
    st.caption(gst_note)

    g1, g2, g3 = st.columns(3)
    with g1:
        gst_applicable = st.checkbox("GST Applicable?",
                                      value=is_commercial, key="r_gst_app")
    with g2:
        gst_rate_val   = st.selectbox("GST Rate %", GST_RATES,
                                       index=GST_RATES.index(18), key="r_gst_rate",
                                       disabled=not gst_applicable)
    with g3:
        gst_trans_lbl  = st.selectbox("Transaction Type", list(TRANSACTION_TYPES.keys()),
                                       key="r_gst_trans", disabled=not gst_applicable)
    gst_trans_type = TRANSACTION_TYPES[gst_trans_lbl]

    cgst_amt = sgst_amt = igst_amt = total_tax = 0.0
    if gst_applicable and gst_rate_val:
        gd = calculate_gst(subtotal, gst_rate_val, gst_trans_type)
        cgst_amt  = gd["cgst_amount"]
        sgst_amt  = gd["sgst_amount"]
        igst_amt  = gd["igst_amount"]
        total_tax = gd["total_tax"]

    # User-editable GST override
    if gst_applicable:
        st.markdown("*You may manually edit the auto-calculated GST amounts below:*")
        go1, go2, go3 = st.columns(3)
        if gst_trans_type == "intra":
            with go1: cgst_amt = st.number_input(f"CGST ({sym})", value=cgst_amt, min_value=0.0, key="r_cgst", step=0.01)
            with go2: sgst_amt = st.number_input(f"SGST ({sym})", value=sgst_amt, min_value=0.0, key="r_sgst", step=0.01)
        else:
            with go1: igst_amt = st.number_input(f"IGST ({sym})", value=igst_amt, min_value=0.0, key="r_igst", step=0.01)
        total_tax = cgst_amt + sgst_amt + igst_amt

    grand_total = round(subtotal + total_tax, 2)

    st.markdown("---")

    # ── Notes ─────────────────────────────────────────────────────────────────
    notes = st.text_area("Notes", placeholder="e.g. Please pay via NEFT by due date.", key="r_notes")

    # ── Save location ─────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">📁 Save Location</div>', unsafe_allow_html=True)
    sl1, sl2 = st.columns([4,1])
    with sl1:
        save_path = st.text_input("Folder to save PDF",
                                   value=settings.get("output_dir", str(ROOT / "output")), key="r_save")
    with sl2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📂 Browse", key="r_browse"):
            picked = _pick_folder()
            if picked:
                st.session_state["r_save"] = picked
                st.rerun()

    st.markdown("---")
    generate = st.button("🖨️ Generate Rental Invoice PDF", type="primary",
                          use_container_width=False, key="r_generate")

# ── Preview tab ───────────────────────────────────────────────────────────────
with tab_preview:
    st.markdown("#### Charges Breakdown")
    items_view = {
        "Rent":           rent        if "rent"        in dir() else 0,
        "Electricity":    electricity if "electricity" in dir() else 0,
        "Water":          water       if "water"       in dir() else 0,
        "Gas":            gas         if "gas"         in dir() else 0,
        "Maintenance":    maintenance if "maintenance" in dir() else 0,
        "Parking":        parking     if "parking"     in dir() else 0,
        "Late Fees":      late_fees   if "late_fees"   in dir() else 0,
    }
    sym_v = CURRENCIES.get(st.session_state.get("r_currency",list(CURRENCIES.keys())[0]),
                            list(CURRENCIES.values())[0])["symbol"]

    import pandas as pd
    rows = [{"Charge": k, "Amount": f"{sym_v} {v:,.2f}"}
            for k,v in items_view.items() if v]
    if other_amt if "other_amt" in dir() else 0:
        rows.append({"Charge": other_lbl if "other_lbl" in dir() else "Other", "Amount": f"{sym_v} {other_amt:,.2f}"})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)

    st.metric("Subtotal",    f"{sym_v} {subtotal if 'subtotal' in dir() else 0:,.2f}")
    if gst_applicable if "gst_applicable" in dir() else False:
        st.metric("Total GST", f"{sym_v} {total_tax if 'total_tax' in dir() else 0:,.2f}")
    st.markdown(f'<p class="grand-total">Total Payable: {sym_v} {grand_total if "grand_total" in dir() else 0:,.2f}</p>',
                unsafe_allow_html=True)
    st.caption(amount_to_words(grand_total if "grand_total" in dir() else 0, curr_info["code"] if "curr_info" in dir() else "INR"))

# ── Generate PDF ───────────────────────────────────────────────────────────────
if generate:
    errors = []
    if not (st.session_state.get("r_ll_name") or settings.get("company_name")):
        errors.append("Landlord Name is required.")
    if not st.session_state.get("r_t_name"):
        errors.append("Tenant Name is required.")
    if not st.session_state.get("r_prop_addr"):
        errors.append("Property Address is required.")
    if rent <= 0:
        errors.append("Rent amount must be greater than 0.")

    if errors:
        for e in errors: st.error(e)
    else:
        with st.spinner("Generating rental invoice…"):
            curr = CURRENCIES[st.session_state.get("r_currency", list(CURRENCIES.keys())[0])]
            inv_num = get_invoice_number("RNT")

            gst_data = {
                "applicable": gst_applicable,
                "rate":       gst_rate_val if gst_applicable else 0,
                "type":       gst_trans_type,
                "cgst":       cgst_amt,
                "sgst":       sgst_amt,
                "igst":       igst_amt,
            }
            invoice_data = {
                "landlord": {
                    "name":       st.session_state.get("r_ll_name","")  or settings.get("company_name",""),
                    "company":    st.session_state.get("r_ll_co",""),
                    "address":    st.session_state.get("r_ll_addr","")  or settings.get("company_address",""),
                    "phone":      st.session_state.get("r_ll_phone","") or settings.get("company_phone",""),
                    "email":      st.session_state.get("r_ll_email","") or settings.get("company_email",""),
                    "pan":        st.session_state.get("r_ll_pan","")   or settings.get("company_pan",""),
                    "bank_name":  st.session_state.get("r_bank","")     or settings.get("bank_name",""),
                    "account_no": st.session_state.get("r_acc","")      or settings.get("account_no",""),
                    "ifsc":       st.session_state.get("r_ifsc","")     or settings.get("ifsc",""),
                    "logo_path":  st.session_state.get("r_ll_logo","")  or settings.get("logo_path",""),
                },
                "tenant": {
                    "name":    st.session_state.get("r_t_name",""),
                    "company": st.session_state.get("r_t_co",""),
                    "address": st.session_state.get("r_t_addr",""),
                    "city":    st.session_state.get("r_t_city",""),
                    "state":   st.session_state.get("r_t_state", INDIAN_STATES[0]),
                    "phone":   st.session_state.get("r_t_phone",""),
                    "email":   st.session_state.get("r_t_email",""),
                    "gstin":   st.session_state.get("r_t_gstin","") if is_commercial else "",
                },
                "property": {
                    "address": st.session_state.get("r_prop_addr",""),
                    "unit_no": st.session_state.get("r_unit_no",""),
                    "type":    "commercial" if is_commercial else "residential",
                    "city":    st.session_state.get("r_prop_city",""),
                    "state":   st.session_state.get("r_prop_state", INDIAN_STATES[0]),
                },
                "invoice": {
                    "number":          st.session_state.get("r_inv_no", inv_num),
                    "date":            st.session_state.get("r_inv_date", date.today()).strftime("%d/%m/%Y"),
                    "due_date":        st.session_state.get("r_due_date", date.today()).strftime("%d/%m/%Y"),
                    "period_from":     st.session_state.get("r_pf", date.today()).strftime("%d/%m/%Y"),
                    "period_to":       st.session_state.get("r_pt", date.today()).strftime("%d/%m/%Y"),
                    "currency":        curr["code"],
                    "currency_symbol": curr["symbol"],
                },
                "charges": {
                    "rent": rent, "electricity": electricity, "water": water,
                    "gas": gas, "maintenance": maintenance, "parking": parking,
                    "late_fees": late_fees, "other": other_amt,
                    "other_label": other_lbl,
                },
                "gst": gst_data,
                "totals": {
                    "subtotal":        round(subtotal, 2),
                    "total_tax":       round(total_tax, 2),
                    "total":           grand_total,
                    "amount_in_words": amount_to_words(grand_total, curr["code"]),
                },
                "notes": st.session_state.get("r_notes",""),
            }

            pdf_bytes = generate_rental_invoice(invoice_data)
            save_dir  = Path(st.session_state.get("r_save") or settings.get("output_dir", str(ROOT/"output")))
            save_dir.mkdir(parents=True, exist_ok=True)
            filename  = f"{invoice_data['invoice']['number'].replace('/','_')}.pdf"
            out_path  = save_dir / filename
            out_path.write_bytes(pdf_bytes)

        st.success(f"✅ Invoice saved to: `{out_path}`")
        st.download_button(
            label=f"⬇️ Download {filename}",
            data=pdf_bytes, file_name=filename,
            mime="application/pdf", use_container_width=True,
        )
        st.balloons()
