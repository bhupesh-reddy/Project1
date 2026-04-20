"""
4_Bulk_Upload.py — Upload filled Excel template → Generate all PDFs → Download ZIP.
"""

import io
import sys
import zipfile
from pathlib import Path
from datetime import date

import streamlit as st

ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT / "app"))

from core.config import load_settings, OUTPUT_DIR
from core.template_builder import (
    create_business_template,
    create_rental_template,
    create_paycheck_template,
)
from core.excel_reader import (
    read_business_invoices,
    read_rental_invoices,
    read_paychecks,
    ValidationError,
)
from core.pdf_generator import (
    generate_business_invoice,
    generate_rental_invoice,
    generate_paycheck,
)

st.set_page_config(page_title="Bulk Upload", page_icon="📦", layout="wide")

st.markdown("""
<style>
  .section-hdr  { background:#1B3A5C; color:white; padding:6px 14px;
                  border-radius:6px; font-weight:700; font-size:0.95rem; margin-bottom:8px; }
  .step-card    { background:#F5F9FF; border:1.5px solid #C8D6E2; border-radius:10px;
                  padding:1rem 1.2rem; margin-bottom:1rem; }
  .step-card h4 { color:#1B3A5C; margin-bottom:0.3rem; }
  .badge-green  { background:#E8F5E9; color:#1A7A4A; padding:3px 12px;
                  border-radius:20px; font-weight:700; font-size:0.85rem; }
  .badge-red    { background:#FFEBEE; color:#C62828; padding:3px 12px;
                  border-radius:20px; font-weight:700; font-size:0.85rem; }
</style>""", unsafe_allow_html=True)

st.title("📦 Bulk Invoice Generator")
st.caption("Upload a filled Excel template → validate → generate all PDFs → download as ZIP")

settings = load_settings()

# ── Step 1: Choose invoice type ───────────────────────────────────────────────
st.markdown('<div class="section-hdr">Step 1 — Choose Invoice Type</div>', unsafe_allow_html=True)

inv_type = st.radio(
    "Invoice type to process:",
    ["🏢 Business Invoice", "🏠 Rental Invoice", "💰 Paycheck / Salary Slip"],
    horizontal=True, key="bulk_type",
)

# ── Step 2: Download template ─────────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="section-hdr">Step 2 — Download Blank Template</div>', unsafe_allow_html=True)
st.caption("Download the Excel template, fill it in, then upload it in Step 3.")

type_map = {
    "🏢 Business Invoice":         ("business",  create_business_template,
                                     "business_invoice_template.xlsx"),
    "🏠 Rental Invoice":            ("rental",    create_rental_template,
                                     "rental_invoice_template.xlsx"),
    "💰 Paycheck / Salary Slip":   ("paycheck",  create_paycheck_template,
                                     "paycheck_template.xlsx"),
}

inv_key, template_fn, template_filename = type_map[inv_type]

t1, t2, t3 = st.columns([2, 2, 3])
with t1:
    if st.button("📥 Generate & Download Template", use_container_width=True):
        with st.spinner("Building template…"):
            tpl_bytes = template_fn()
        st.download_button(
            label     = f"⬇️ {template_filename}",
            data      = tpl_bytes,
            file_name = template_filename,
            mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

with t2:
    # If template already exists locally, offer it directly
    local_tpl = ROOT / "templates" / template_filename
    if not local_tpl.exists():
        try:
            local_tpl.write_bytes(template_fn())
        except Exception:
            pass
    if local_tpl.exists():
        st.download_button(
            label     = f"⬇️ Download Cached Template",
            data      = local_tpl.read_bytes(),
            file_name = template_filename,
            mime      = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

with t3:
    st.info("""
    **Template tips:**
    - 🟡 Yellow cells = fill these in
    - 🟢 Green row = sample data (replace/delete it)
    - 🔵 Navy headers = do not edit
    - Up to 50 rows per file
    - For Business: up to 5 line items per invoice
    """)

# ── Step 3: Upload ────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown('<div class="section-hdr">Step 3 — Upload Your Filled Template</div>', unsafe_allow_html=True)

uploaded_file = st.file_uploader(
    f"Upload filled {template_filename}",
    type=["xlsx"],
    key="bulk_upload",
    help="Upload the Excel file you downloaded and filled in Step 2.",
)

# ── Step 4: Validate & Preview ────────────────────────────────────────────────
if uploaded_file:
    st.markdown("---")
    st.markdown('<div class="section-hdr">Step 4 — Validate & Preview</div>', unsafe_allow_html=True)

    file_bytes = uploaded_file.read()
    parsed     = None
    parse_error = None

    try:
        company_defaults = {
            "company_name":    settings.get("company_name",""),
            "company_address": settings.get("company_address",""),
            "company_city":    settings.get("company_city",""),
            "company_state":   settings.get("company_state",""),
            "company_pincode": settings.get("company_pincode",""),
            "company_phone":   settings.get("company_phone",""),
            "company_email":   settings.get("company_email",""),
            "company_gstin":   settings.get("company_gstin",""),
            "company_pan":     settings.get("company_pan",""),
            "bank_name":       settings.get("bank_name",""),
            "account_no":      settings.get("account_no",""),
            "ifsc":            settings.get("ifsc",""),
            "logo_path":       settings.get("logo_path",""),
            "default_payment_terms": settings.get("default_payment_terms",""),
            "output_dir":      settings.get("output_dir",""),
        }
        if inv_key == "business":
            parsed = read_business_invoices(file_bytes, company_defaults)
        elif inv_key == "rental":
            parsed = read_rental_invoices(file_bytes, company_defaults)
        else:
            parsed = read_paychecks(file_bytes, company_defaults)

    except ValidationError as ve:
        parse_error = str(ve)
    except Exception as ex:
        parse_error = f"Error reading file: {ex}"

    if parse_error:
        st.error(parse_error)
        st.stop()

    if not parsed:
        st.warning("No data rows found. Make sure you filled data starting from Row 4 in the template.")
        st.stop()

    st.success(f"✅ Found **{len(parsed)}** invoice(s) ready to generate.")

    # Preview table
    import pandas as pd
    if inv_key == "business":
        preview_rows = [{
            "Invoice #":  d["invoice"]["number"],
            "Date":       d["invoice"]["date"],
            "Client":     d["client"]["name"],
            "Currency":   d["invoice"]["currency"],
            "Grand Total":f"{d['invoice']['currency_symbol']} {d['totals']['grand_total']:,.2f}",
            "Items":      len(d["items"]),
        } for d in parsed]
    elif inv_key == "rental":
        preview_rows = [{
            "Invoice #":  d["invoice"]["number"],
            "Date":       d["invoice"]["date"],
            "Tenant":     d["tenant"]["name"],
            "Property":   d["property"]["address"][:30],
            "Type":       d["property"]["type"].title(),
            "Total":      f"{d['invoice']['currency_symbol']} {d['totals']['total']:,.2f}",
        } for d in parsed]
    else:
        preview_rows = [{
            "Ref #":      d["invoice"]["number"],
            "Employee":   d["employee"]["name"],
            "Period":     f"{d['pay_period']['start']} – {d['pay_period']['end']}",
            "Gross":      f"{d['invoice']['currency_symbol']} {d['earnings']['gross']:,.2f}",
            "Net Pay":    f"{d['invoice']['currency_symbol']} {d['totals']['net_pay']:,.2f}",
        } for d in parsed]

    st.dataframe(pd.DataFrame(preview_rows), use_container_width=True, hide_index=True)

    # ── Step 5: Generate ──────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown('<div class="section-hdr">Step 5 — Generate All PDFs</div>', unsafe_allow_html=True)

    def _pick_folder() -> str:
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk(); root.withdraw(); root.attributes("-topmost", True)
            folder = filedialog.askdirectory(title="Select save folder")
            root.destroy()
            return folder or settings.get("output_dir", str(OUTPUT_DIR))
        except Exception:
            return settings.get("output_dir", str(OUTPUT_DIR))

    sl1, sl2 = st.columns([4, 1])
    with sl1:
        save_path = st.text_input("Save all PDFs to folder",
                                   value=settings.get("output_dir", str(OUTPUT_DIR)),
                                   key="bulk_save_path")
    with sl2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📂 Browse", key="bulk_browse"):
            picked = _pick_folder()
            if picked:
                st.session_state["bulk_save_path"] = picked
                st.rerun()

    also_zip = st.checkbox("Also create a ZIP of all PDFs (for easy download)", value=True)

    generate_all = st.button("🚀 Generate All PDFs", type="primary", use_container_width=False)

    if generate_all:
        progress = st.progress(0, text="Starting…")
        status   = st.empty()
        errors   = []
        pdf_files= {}   # filename → bytes

        generator_fn = {
            "business": generate_business_invoice,
            "rental":   generate_rental_invoice,
            "paycheck": generate_paycheck,
        }[inv_key]

        save_dir = Path(st.session_state.get("bulk_save_path") or settings.get("output_dir", str(OUTPUT_DIR)))
        save_dir.mkdir(parents=True, exist_ok=True)

        for i, inv_data in enumerate(parsed):
            # Filename from invoice number
            if inv_key == "business":
                ref = inv_data["invoice"]["number"]
                lbl = inv_data["client"]["name"]
            elif inv_key == "rental":
                ref = inv_data["invoice"]["number"]
                lbl = inv_data["tenant"]["name"]
            else:
                ref = inv_data["invoice"]["number"]
                lbl = inv_data["employee"]["name"]

            filename = f"{ref.replace('/', '_')}_{lbl[:20].replace(' ','_')}.pdf"
            status.markdown(f"Generating: **{filename}**")

            try:
                pdf_bytes = generator_fn(inv_data)
                out_path  = save_dir / filename
                out_path.write_bytes(pdf_bytes)
                pdf_files[filename] = pdf_bytes
            except Exception as ex:
                errors.append(f"Row {i+1} ({lbl}): {ex}")

            progress.progress((i + 1) / len(parsed), text=f"{i+1}/{len(parsed)} done")

        status.empty()
        progress.empty()

        if errors:
            st.error(f"⚠️ {len(errors)} invoice(s) failed:")
            for e in errors:
                st.warning(e)

        success_count = len(pdf_files)
        st.success(f"✅ {success_count} PDF(s) generated and saved to `{save_dir}`")

        # ZIP download
        if also_zip and pdf_files:
            zip_buf = io.BytesIO()
            with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for fname, fbytes in pdf_files.items():
                    zf.writestr(fname, fbytes)
            zip_name = f"invoices_{date.today().strftime('%Y%m%d')}_{inv_key}.zip"
            st.download_button(
                label     = f"⬇️ Download All as ZIP ({success_count} files)",
                data      = zip_buf.getvalue(),
                file_name = zip_name,
                mime      = "application/zip",
                use_container_width=True,
            )

        if success_count:
            st.balloons()

# ── Quick How-To section ───────────────────────────────────────────────────────
with st.expander("ℹ️ How Bulk Upload Works", expanded=not bool(uploaded_file)):
    st.markdown("""
    ### Bulk Invoice Generation — 5 Simple Steps

    | Step | What you do |
    |------|-------------|
    | **1** | Choose the invoice type (Business / Rental / Paycheck) |
    | **2** | Click **Generate & Download Template** to get the Excel template |
    | **3** | Open the Excel file. The **green row** shows example data — replace it or add below it |
    | **4** | Upload your filled file here — the app validates and shows a preview table |
    | **5** | Click **Generate All PDFs** — download as a ZIP or find files in the save folder |

    ### Tips
    - Yellow cells = mandatory fields. Orange cells = optional.
    - Up to **50 invoices per file** supported.
    - For **Business invoices**, up to **5 line items** per invoice row.
    - Your **Company Settings** (from the Home page sidebar) are used as defaults.
      If a company column is blank, settings fill in the gap.
    - The invoice number is **auto-incremented** for each generated invoice.
    """)
