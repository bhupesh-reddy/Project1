"""
1_Business_Invoice.py — GST Tax Invoice form.
"""

import sys
from pathlib import Path
from datetime import date, timedelta

import streamlit as st

ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT / "app"))

from core.config import (
    CURRENCIES, GST_RATES, INDIAN_STATES, TRANSACTION_TYPES, UNITS,
    get_invoice_number, peek_invoice_number, load_settings, fmt_currency,
)
from core.tax_engine import (
    gst_on_items, amount_to_words, validate_gstin, validate_pan,
)
from core.pdf_generator import generate_business_invoice

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="Business Invoice", page_icon="🏢", layout="wide")

st.markdown("""
<style>
  .section-hdr { background:#1B3A5C; color:white; padding:6px 14px;
                 border-radius:6px; font-weight:700; font-size:0.95rem; margin-bottom:8px; }
  .tax-preview { background:#EBF4FF; border:1px solid #2D6A9F; border-radius:8px;
                 padding:12px 18px; }
  .grand-total { font-size:1.6rem; font-weight:800; color:#1B3A5C; }
</style>""", unsafe_allow_html=True)

st.title("🏢 Business Tax Invoice")
st.caption("GST-compliant invoice (CGST+SGST / IGST) | Indian Tax System")

settings = load_settings()


# ── Helper: folder picker ──────────────────────────────────────────────────────
def _pick_folder() -> str:
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        folder = filedialog.askdirectory(title="Select folder to save PDF")
        root.destroy()
        return folder or settings.get("output_dir", str(ROOT / "output"))
    except Exception:
        return settings.get("output_dir", str(ROOT / "output"))


# ── Session state: line items ─────────────────────────────────────────────────
if "b_items" not in st.session_state:
    st.session_state.b_items = [
        {"description": "", "hsn_sac": "", "quantity": 1.0,
         "unit": "Nos", "rate": 0.0, "discount_pct": 0.0, "gst_rate": 18}
    ]

# ── Next invoice number ───────────────────────────────────────────────────────
next_inv_no = peek_invoice_number("INV")

# ══════════════════════════════════════════════════════════════════════════════
tab_form, tab_preview = st.tabs(["📝 Fill Invoice", "📊 Live Tax Preview"])

with tab_form:

    # ── Company details (collapsible, pre-filled from settings) ───────────────
    with st.expander("🏢 Your Company Details", expanded=not bool(settings.get("company_name"))):
        co1, co2 = st.columns(2)
        with co1:
            c_name   = st.text_input("Company Name *",  value=settings.get("company_name",""),  key="b_c_name")
            c_addr   = st.text_area( "Address *",       value=settings.get("company_address",""), key="b_c_addr", height=70)
            c_city   = st.text_input("City",            value=settings.get("company_city",""),   key="b_c_city")
            c_state  = st.selectbox("State",            INDIAN_STATES,
                                     index=INDIAN_STATES.index(settings.get("company_state","Maharashtra"))
                                     if settings.get("company_state") in INDIAN_STATES else 0,
                                     key="b_c_state")
            c_pin    = st.text_input("Pincode",         value=settings.get("company_pincode",""),key="b_c_pin")
        with co2:
            c_phone  = st.text_input("Phone",           value=settings.get("company_phone",""), key="b_c_phone")
            c_email  = st.text_input("Email",           value=settings.get("company_email",""), key="b_c_email")
            c_gstin  = st.text_input("GSTIN",           value=settings.get("company_gstin",""), key="b_c_gstin")
            c_pan    = st.text_input("PAN",             value=settings.get("company_pan",""),   key="b_c_pan")
            c_logo   = st.text_input("Logo path (PNG/JPG)", value=settings.get("logo_path",""), key="b_c_logo",
                                      help="Absolute path to your logo image.")
        co3, co4, co5 = st.columns(3)
        with co3: c_bank = st.text_input("Bank Name",    value=settings.get("bank_name",""),   key="b_bank")
        with co4: c_acc  = st.text_input("Account No",   value=settings.get("account_no",""),  key="b_acc")
        with co5: c_ifsc = st.text_input("IFSC Code",    value=settings.get("ifsc",""),         key="b_ifsc")

    st.markdown("---")

    # ── Invoice meta ──────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">📋 Invoice Details</div>', unsafe_allow_html=True)
    m1, m2, m3, m4 = st.columns(4)
    with m1:
        inv_no   = st.text_input("Invoice Number", value=next_inv_no, key="b_inv_no",
                                   help="Auto-generated. You may edit it.")
    with m2:
        inv_date = st.date_input("Invoice Date", value=date.today(), key="b_inv_date")
    with m3:
        due_date = st.date_input("Due Date",     value=date.today() + timedelta(days=30), key="b_due_date")
    with m4:
        po_num   = st.text_input("PO / Reference Number", value="", key="b_po")

    m5, m6, m7 = st.columns(3)
    with m5:
        currency_label = st.selectbox(
            "Currency", list(CURRENCIES.keys()),
            index=list(CURRENCIES.keys()).index(settings.get("default_currency","INR — Indian Rupee (₹)"))
            if settings.get("default_currency") in CURRENCIES else 0,
            key="b_currency",
        )
        curr_info  = CURRENCIES[currency_label]
        sym        = curr_info["symbol"]
    with m6:
        trans_label = st.selectbox("Transaction Type", list(TRANSACTION_TYPES.keys()), key="b_trans")
        trans_type  = TRANSACTION_TYPES[trans_label]
    with m7:
        place_supply= st.selectbox("Place of Supply", INDIAN_STATES,
                                    index=INDIAN_STATES.index(settings.get("company_state","Maharashtra"))
                                    if settings.get("company_state") in INDIAN_STATES else 0,
                                    key="b_pos")

    st.markdown("---")

    # ── Bill To ───────────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">👤 Bill To (Client Details)</div>', unsafe_allow_html=True)
    bi1, bi2 = st.columns(2)
    with bi1:
        cl_name  = st.text_input("Client Name *",    key="b_cl_name")
        cl_co    = st.text_input("Company Name",      key="b_cl_co")
        cl_addr  = st.text_area( "Address",           key="b_cl_addr", height=70)
        cl_city  = st.text_input("City",              key="b_cl_city")
    with bi2:
        cl_state = st.selectbox("State", INDIAN_STATES, key="b_cl_state")
        cl_pin   = st.text_input("Pincode",           key="b_cl_pin")
        cl_gstin = st.text_input("GSTIN (if registered)", key="b_cl_gstin")
        cl_email = st.text_input("Email",             key="b_cl_email")
        cl_phone = st.text_input("Phone",             key="b_cl_phone")

    # GSTIN validation indicator
    if cl_gstin and len(cl_gstin) == 15:
        if validate_gstin(cl_gstin):
            st.success("✅ Valid GSTIN format")
        else:
            st.error("❌ GSTIN format invalid. Expected: 22AAAAA0000A1Z5")

    st.markdown("---")

    # ── Line Items ────────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">📦 Line Items</div>', unsafe_allow_html=True)
    st.caption("Yellow rows = your items. Click **+ Add Item** to add more.")

    add_col, rem_col, _ = st.columns([1, 1, 4])
    with add_col:
        if st.button("➕ Add Item", key="b_add"):
            st.session_state.b_items.append(
                {"description":"","hsn_sac":"","quantity":1.0,
                 "unit":"Nos","rate":0.0,"discount_pct":0.0,
                 "gst_rate": int(settings.get("default_gst_rate",18))}
            )
            st.rerun()
    with rem_col:
        if st.button("➖ Remove Last", key="b_rem") and len(st.session_state.b_items) > 1:
            st.session_state.b_items.pop()
            st.rerun()

    # Render item rows
    col_headers = st.columns([4, 2, 1.5, 1.5, 2, 1.5, 1.5])
    for hdr, c in zip(["Description *","HSN/SAC","Qty","Unit","Rate (excl. GST)","Disc%","GST%"],
                       col_headers):
        c.markdown(f"**{hdr}**")

    for idx, item in enumerate(st.session_state.b_items):
        c1, c2, c3, c4, c5, c6, c7 = st.columns([4, 2, 1.5, 1.5, 2, 1.5, 1.5])
        item["description"]  = c1.text_input("", value=item["description"],  key=f"b_desc_{idx}",   label_visibility="collapsed")
        item["hsn_sac"]      = c2.text_input("", value=item["hsn_sac"],      key=f"b_hsn_{idx}",    label_visibility="collapsed")
        item["quantity"]     = c3.number_input("", value=float(item["quantity"]), min_value=0.0,
                                                key=f"b_qty_{idx}",   label_visibility="collapsed", step=1.0)
        item["unit"]         = c4.selectbox("",  UNITS,
                                             index=UNITS.index(item["unit"]) if item["unit"] in UNITS else 0,
                                             key=f"b_unit_{idx}",  label_visibility="collapsed")
        item["rate"]         = c5.number_input("", value=float(item["rate"]),    min_value=0.0,
                                                key=f"b_rate_{idx}",  label_visibility="collapsed", step=100.0)
        item["discount_pct"] = c6.number_input("", value=float(item["discount_pct"]),
                                                min_value=0.0, max_value=100.0,
                                                key=f"b_disc_{idx}",  label_visibility="collapsed", step=0.5)
        item["gst_rate"]     = c7.selectbox("",  GST_RATES,
                                             index=GST_RATES.index(int(item.get("gst_rate",18)))
                                             if int(item.get("gst_rate",18)) in GST_RATES else 3,
                                             key=f"b_gst_{idx}",   label_visibility="collapsed")

    st.markdown("---")

    # ── Payment & Notes ───────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">💬 Payment Terms & Notes</div>', unsafe_allow_html=True)
    p1, p2 = st.columns(2)
    with p1:
        pay_terms = st.text_area("Payment Terms", value=settings.get("default_payment_terms",""), key="b_terms")
    with p2:
        notes     = st.text_area("Notes / Additional Info", key="b_notes")

    st.markdown("---")

    # ── Save location ─────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">📁 Save Location</div>', unsafe_allow_html=True)
    sl1, sl2 = st.columns([4, 1])
    with sl1:
        save_path = st.text_input("Folder to save PDF",
                                   value=settings.get("output_dir", str(ROOT / "output")),
                                   key="b_save_path")
    with sl2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📂 Browse", key="b_browse"):
            picked = _pick_folder()
            if picked:
                st.session_state["b_save_path"] = picked
                st.rerun()

    st.markdown("---")

    # ── Generate button ───────────────────────────────────────────────────────
    gen_col, _ = st.columns([2, 3])
    with gen_col:
        generate = st.button("🖨️ Generate Invoice PDF", type="primary",
                              use_container_width=True, key="b_generate")

# ══════════════════════════════════════════════════════════════════════════════
# Live Tax Preview tab
with tab_preview:
    st.markdown("#### Live Tax Calculation")
    items_for_calc = [i for i in st.session_state.b_items if i.get("description") or i.get("rate")]
    if not items_for_calc:
        st.info("Add items in the **Fill Invoice** tab to see a live preview here.")
    else:
        result = gst_on_items(items_for_calc, trans_type if "trans_type" in dir() else "intra")

        sym_used = CURRENCIES.get(
            st.session_state.get("b_currency", list(CURRENCIES.keys())[0]),
            list(CURRENCIES.values())[0]
        )["symbol"]

        # Items summary table
        preview_rows = []
        for it in result["items"]:
            preview_rows.append({
                "Description":    it.get("description",""),
                "Taxable Value":  f"{sym_used} {it['taxable_value']:,.2f}",
                "GST%":           f"{it['gst_rate']}%",
                "Tax Amount":     f"{sym_used} {it['total_tax']:,.2f}",
                "Line Total":     f"{sym_used} {it['line_total']:,.2f}",
            })
        import pandas as pd
        st.dataframe(pd.DataFrame(preview_rows), use_container_width=True, hide_index=True)

        # Summary
        st.markdown('<div class="tax-preview">', unsafe_allow_html=True)
        s1, s2 = st.columns(2)
        with s1:
            st.metric("Subtotal",       f"{sym_used} {result['subtotal']:,.2f}")
            st.metric("Total Discount", f"{sym_used} {result['total_discount']:,.2f}")
            st.metric("Taxable Amount", f"{sym_used} {result['taxable_amount']:,.2f}")
        with s2:
            if (trans_type if "trans_type" in dir() else "intra") == "intra":
                st.metric("CGST", f"{sym_used} {result['cgst']:,.2f}")
                st.metric("SGST", f"{sym_used} {result['sgst']:,.2f}")
            else:
                st.metric("IGST", f"{sym_used} {result['igst']:,.2f}")
            st.metric("Total Tax",      f"{sym_used} {result['total_tax']:,.2f}")
        st.markdown(f'<p class="grand-total">Grand Total: {sym_used} {result["grand_total"]:,.2f}</p>',
                    unsafe_allow_html=True)
        st.caption(amount_to_words(result["grand_total"],
                   CURRENCIES.get(st.session_state.get("b_currency",""), {}).get("code","INR")))
        st.markdown('</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# PDF Generation logic
# ══════════════════════════════════════════════════════════════════════════════
if generate:
    # Validate
    errors = []
    if not st.session_state.get("b_c_name") and not settings.get("company_name"):
        errors.append("Company Name is required (set in Settings or fill above).")
    if not st.session_state.get("b_cl_name"):
        errors.append("Client Name is required.")
    valid_items = [i for i in st.session_state.b_items
                   if i.get("description") and i.get("rate",0) > 0]
    if not valid_items:
        errors.append("At least one line item with Description and Rate is required.")

    if errors:
        for e in errors:
            st.error(e)
    else:
        with st.spinner("Generating invoice PDF…"):
            # Resolve values from session state
            currency_key = st.session_state.get("b_currency", list(CURRENCIES.keys())[0])
            curr         = CURRENCIES[currency_key]
            t_type       = TRANSACTION_TYPES.get(
                st.session_state.get("b_trans","Intra-State (CGST + SGST)"), "intra")

            result = gst_on_items(valid_items, t_type)
            result["amount_in_words"] = amount_to_words(result["grand_total"], curr["code"])

            inv_num = get_invoice_number("INV")

            invoice_data = {
                "company": {
                    "name":       st.session_state.get("b_c_name")   or settings.get("company_name",""),
                    "address":    st.session_state.get("b_c_addr")   or settings.get("company_address",""),
                    "city":       st.session_state.get("b_c_city")   or settings.get("company_city",""),
                    "state":      (INDIAN_STATES[st.session_state.get("b_c_state_index",0)]
                                   if isinstance(st.session_state.get("b_c_state"),int)
                                   else st.session_state.get("b_c_state",""))
                                  or settings.get("company_state",""),
                    "pincode":    st.session_state.get("b_c_pin")    or settings.get("company_pincode",""),
                    "phone":      st.session_state.get("b_c_phone")  or settings.get("company_phone",""),
                    "email":      st.session_state.get("b_c_email")  or settings.get("company_email",""),
                    "gstin":      st.session_state.get("b_c_gstin")  or settings.get("company_gstin",""),
                    "pan":        st.session_state.get("b_c_pan")    or settings.get("company_pan",""),
                    "bank_name":  st.session_state.get("b_bank")     or settings.get("bank_name",""),
                    "account_no": st.session_state.get("b_acc")      or settings.get("account_no",""),
                    "ifsc":       st.session_state.get("b_ifsc")     or settings.get("ifsc",""),
                    "logo_path":  st.session_state.get("b_c_logo")   or settings.get("logo_path",""),
                },
                "invoice": {
                    "number":           st.session_state.get("b_inv_no", inv_num),
                    "date":             st.session_state.get("b_inv_date", date.today()).strftime("%d/%m/%Y"),
                    "due_date":         st.session_state.get("b_due_date", date.today()).strftime("%d/%m/%Y"),
                    "po_number":        st.session_state.get("b_po",""),
                    "currency":         curr["code"],
                    "currency_symbol":  curr["symbol"],
                    "transaction_type": t_type,
                    "place_of_supply":  st.session_state.get("b_pos", INDIAN_STATES[0]),
                },
                "client": {
                    "name":    st.session_state.get("b_cl_name",""),
                    "company": st.session_state.get("b_cl_co",""),
                    "address": st.session_state.get("b_cl_addr",""),
                    "city":    st.session_state.get("b_cl_city",""),
                    "state":   st.session_state.get("b_cl_state", INDIAN_STATES[0]),
                    "pincode": st.session_state.get("b_cl_pin",""),
                    "gstin":   st.session_state.get("b_cl_gstin",""),
                    "email":   st.session_state.get("b_cl_email",""),
                    "phone":   st.session_state.get("b_cl_phone",""),
                },
                "items":   result["items"],
                "totals":  result,
                "payment": {
                    "terms": st.session_state.get("b_terms",""),
                    "notes": st.session_state.get("b_notes",""),
                },
            }

            pdf_bytes = generate_business_invoice(invoice_data)

            # Save to file
            save_dir = Path(st.session_state.get("b_save_path") or settings.get("output_dir", str(ROOT / "output")))
            save_dir.mkdir(parents=True, exist_ok=True)
            filename  = f"{invoice_data['invoice']['number'].replace('/','_')}.pdf"
            out_path  = save_dir / filename
            out_path.write_bytes(pdf_bytes)

        st.success(f"✅ Invoice generated! Saved to: `{out_path}`")
        st.download_button(
            label     = f"⬇️ Download {filename}",
            data      = pdf_bytes,
            file_name = filename,
            mime      = "application/pdf",
            use_container_width=True,
        )
        st.balloons()
