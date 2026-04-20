"""
3_Paycheck.py — Employee Salary Slip / Paycheck generator.
"""

import sys
from pathlib import Path
from datetime import date

import streamlit as st

ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT / "app"))

from core.config import (
    CURRENCIES, INDIAN_STATES, PT_BY_STATE,
    get_invoice_number, peek_invoice_number, load_settings,
)
from core.tax_engine import calculate_payroll, amount_to_words
from core.pdf_generator import generate_paycheck

st.set_page_config(page_title="Paycheck / Salary Slip", page_icon="💰", layout="wide")

st.markdown("""
<style>
  .section-hdr { background:#1B3A5C; color:white; padding:6px 14px;
                 border-radius:6px; font-weight:700; font-size:0.95rem; margin-bottom:8px; }
  .earn-box    { background:#E8F5E9; border:1px solid #4CAF50; border-radius:8px; padding:14px; }
  .ded-box     { background:#FFEBEE; border:1px solid #EF9A9A; border-radius:8px; padding:14px; }
  .net-box     { background:#1B3A5C; color:white; border-radius:10px;
                 padding:18px; text-align:center; }
  .net-val     { font-size:2rem; font-weight:800; color:#F4A024; }
  .net-sub     { font-size:0.88rem; color:#adc8e6; }
</style>""", unsafe_allow_html=True)

st.title("💰 Paycheck / Salary Slip")
st.caption("Generate a formal salary slip with PF, ESI, TDS and Professional Tax — all editable")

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
tab_form, tab_live = st.tabs(["📝 Fill Details", "📊 Live Pay Calculation"])

with tab_form:

    # ── Company Details ───────────────────────────────────────────────────────
    with st.expander("🏢 Company Details", expanded=not bool(settings.get("company_name"))):
        co1, co2 = st.columns(2)
        with co1:
            co_name  = st.text_input("Company Name *",  value=settings.get("company_name",""),    key="p_co_name")
            co_addr  = st.text_area( "Address",         value=settings.get("company_address",""), key="p_co_addr", height=70)
            co_city  = st.text_input("City",            value=settings.get("company_city",""),    key="p_co_city")
        with co2:
            co_state = st.selectbox("State", INDIAN_STATES,
                                     index=INDIAN_STATES.index(settings.get("company_state","Maharashtra"))
                                     if settings.get("company_state") in INDIAN_STATES else 0,
                                     key="p_co_state")
            co_pin   = st.text_input("Pincode",         value=settings.get("company_pincode",""), key="p_co_pin")
            co_pan   = st.text_input("Company PAN",     value=settings.get("company_pan",""),     key="p_co_pan")
            co_logo  = st.text_input("Logo path",       value=settings.get("logo_path",""),       key="p_co_logo")

    st.markdown("---")

    # ── Invoice & Pay Period ──────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">📋 Pay Period</div>', unsafe_allow_html=True)
    pp1, pp2, pp3, pp4 = st.columns(4)
    with pp1: inv_no    = st.text_input("Slip Reference",  value=peek_invoice_number("PAY"), key="p_inv_no")
    with pp2: pay_start = st.date_input("Pay Period Start",value=date.today().replace(day=1), key="p_start")
    with pp3: pay_end   = st.date_input("Pay Period End",  value=date.today(), key="p_end")
    with pp4: pay_date  = st.date_input("Pay Date",        value=date.today(), key="p_pay_date")

    d1, d2, d3 = st.columns(3)
    with d1: working_days = st.number_input("Working Days in Month", value=26, min_value=1, max_value=31, key="p_wdays")
    with d2: paid_days    = st.number_input("Paid Days",             value=26, min_value=0, max_value=31, key="p_pdays")
    with d3:
        currency_lbl = st.selectbox("Currency", list(CURRENCIES.keys()),
                                     index=list(CURRENCIES.keys()).index(settings.get("default_currency","INR — Indian Rupee (₹)"))
                                     if settings.get("default_currency") in CURRENCIES else 0,
                                     key="p_currency")
    curr_info = CURRENCIES[currency_lbl]
    sym       = curr_info["symbol"]

    st.markdown("---")

    # ── Employee Details ──────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">👤 Employee Details</div>', unsafe_allow_html=True)
    e1, e2 = st.columns(2)
    with e1:
        emp_name  = st.text_input("Employee Name *",    key="p_emp_name")
        emp_id    = st.text_input("Employee ID",        key="p_emp_id")
        emp_dept  = st.text_input("Department",         key="p_emp_dept")
        emp_desig = st.text_input("Designation",        key="p_emp_desig")
        emp_doj   = st.date_input("Date of Joining",    value=date.today(), key="p_emp_doj")
    with e2:
        emp_pan   = st.text_input("Employee PAN",       key="p_emp_pan")
        emp_loc   = st.text_input("Work Location",      key="p_emp_loc")
        emp_bank  = st.text_input("Bank Name",          key="p_emp_bank")
        emp_acc   = st.text_input("Account No",         key="p_emp_acc")
        emp_ifsc  = st.text_input("IFSC Code",          key="p_emp_ifsc")
        emp_email = st.text_input("Email",              key="p_emp_email")
        emp_phone = st.text_input("Phone",              key="p_emp_phone")

    st.markdown("---")

    # ── Earnings ──────────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">💵 Earnings</div>', unsafe_allow_html=True)
    st.caption(f"All amounts in {curr_info['code']} per month")

    er1, er2, er3 = st.columns(3)
    with er1:
        basic  = st.number_input(f"Basic Pay ({sym})",           min_value=0.0, step=1000.0, key="p_basic")
        hra    = st.number_input(f"HRA ({sym})",                 min_value=0.0, step=500.0,  key="p_hra",
                                  help="Typically 40-50% of Basic. Auto-fill = 40%.",
                                  value=round(st.session_state.get("p_basic",0) * 0.4, 2)
                                  if st.session_state.get("p_basic") else 0.0)
        da     = st.number_input(f"Dearness Allowance ({sym})",  min_value=0.0, step=100.0,  key="p_da")
    with er2:
        ta     = st.number_input(f"Transport Allowance ({sym})", min_value=0.0, step=100.0,
                                  value=1600.0, key="p_ta",
                                  help="Exempt up to Rs.1,600/month from income tax.")
        spec   = st.number_input(f"Special Allowance ({sym})",   min_value=0.0, step=500.0,  key="p_spec")
        bonus  = st.number_input(f"Bonus / Incentive ({sym})",   min_value=0.0, step=100.0,  key="p_bonus")
    with er3:
        other_earn_lbl = st.text_input("Other Earnings Label",   value="Other", key="p_o_earn_lbl")
        other_earn     = st.number_input(f"Other Earnings ({sym})", min_value=0.0, step=100.0, key="p_o_earn")

    gross = basic + hra + da + ta + spec + bonus + other_earn

    st.markdown("---")

    # ── Deductions ────────────────────────────────────────────────────────────
    st.markdown('<div class="section-hdr">🔻 Deductions</div>', unsafe_allow_html=True)
    st.caption("Auto-calculated values are editable. Override freely.")

    # PF / ESI flags
    dfl1, dfl2 = st.columns(2)
    with dfl1: pf_app  = st.checkbox("PF Applicable  (12% of basic, capped at ₹15,000)",
                                      value=True, key="p_pf_app")
    with dfl2: esi_app = st.checkbox("ESI Applicable (0.75% employee if gross ≤ ₹21,000)",
                                      value=(gross <= 21000), key="p_esi_app")

    # Auto-compute defaults
    payroll_auto = calculate_payroll(
        basic=basic, hra=hra, da=da, ta=ta,
        special_allowance=spec, bonus=bonus, other_earnings=other_earn,
        pf_applicable=pf_app, esi_applicable=esi_app,
    )

    # State-based professional tax default
    state_key = st.session_state.get("p_co_state", "Maharashtra")
    if isinstance(state_key, int):
        state_key = INDIAN_STATES[state_key]
    pt_annual  = PT_BY_STATE.get(state_key, 0)
    pt_monthly = round(pt_annual / 12, 2)

    d1, d2, d3 = st.columns(3)
    with d1:
        pf_ee  = st.number_input(f"PF (Employee 12%) ({sym})",
                                  value=payroll_auto["pf_employee"], min_value=0.0,
                                  step=0.01, key="p_pf_ee",
                                  help="Auto-computed. Editable.")
        pf_er  = st.number_input(f"PF (Employer 12%) ({sym})",
                                  value=payroll_auto["pf_employer"], min_value=0.0,
                                  step=0.01, key="p_pf_er",
                                  help="Employer contribution — shown in CTC only.")
    with d2:
        esi_ee = st.number_input(f"ESI (Employee 0.75%) ({sym})",
                                  value=payroll_auto["esi_employee"], min_value=0.0,
                                  step=0.01, key="p_esi_ee")
        esi_er = st.number_input(f"ESI (Employer 3.25%) ({sym})",
                                  value=payroll_auto["esi_employer"], min_value=0.0,
                                  step=0.01, key="p_esi_er",
                                  help="Employer contribution — shown in CTC only.")
    with d3:
        pt_amt = st.number_input(f"Professional Tax ({sym})",
                                  value=pt_monthly, min_value=0.0, step=0.01, key="p_pt",
                                  help=f"Auto-filled from {state_key} PT schedule.")
        tds    = st.number_input(f"TDS (monthly) ({sym})",
                                  min_value=0.0, step=100.0, key="p_tds",
                                  help="Monthly TDS as per income-tax computation.")

    d4, d5 = st.columns(2)
    with d4:
        advance  = st.number_input(f"Advance Deduction ({sym})", min_value=0.0, step=100.0, key="p_advance")
    with d5:
        other_ded_lbl = st.text_input("Other Deductions Label", value="Other", key="p_o_ded_lbl")
        other_ded     = st.number_input(f"Other Deductions ({sym})", min_value=0.0, step=100.0, key="p_o_ded")

    total_deductions = pf_ee + esi_ee + pt_amt + tds + advance + other_ded
    net_pay          = round(gross - total_deductions, 2)
    ctc              = round(gross + pf_er + esi_er, 2)

    st.markdown("---")

    # ── Save location ─────────────────────────────────────────────────────────
    sl1, sl2 = st.columns([4, 1])
    with sl1:
        save_path = st.text_input("Folder to save PDF",
                                   value=settings.get("output_dir", str(ROOT / "output")),
                                   key="p_save")
    with sl2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("📂 Browse", key="p_browse"):
            picked = _pick_folder()
            if picked:
                st.session_state["p_save"] = picked
                st.rerun()

    st.markdown("---")
    generate = st.button("🖨️ Generate Salary Slip PDF", type="primary",
                          use_container_width=False, key="p_generate")

# ── Live calculation tab ───────────────────────────────────────────────────────
with tab_live:
    sym_v = CURRENCIES.get(st.session_state.get("p_currency", list(CURRENCIES.keys())[0]),
                            list(CURRENCIES.values())[0])["symbol"]

    # Earnings breakdown
    st.markdown("#### Earnings")
    earn_items = {
        "Basic Pay": basic if "basic" in dir() else 0,
        "HRA":       hra   if "hra"   in dir() else 0,
        "DA":        da    if "da"    in dir() else 0,
        "Transport Allowance": ta if "ta" in dir() else 0,
        "Special Allowance": spec if "spec" in dir() else 0,
        "Bonus":     bonus if "bonus" in dir() else 0,
    }
    import pandas as pd
    earn_df = pd.DataFrame([{"Component": k, "Amount": f"{sym_v} {v:,.2f}"}
                             for k,v in earn_items.items() if v])
    earn_df.loc[len(earn_df)] = {"Component": "**Gross Earnings**",
                                  "Amount": f"**{sym_v} {gross if 'gross' in dir() else 0:,.2f}**"}
    st.dataframe(earn_df, hide_index=True, use_container_width=True)

    # Deductions breakdown
    st.markdown("#### Deductions")
    ded_items = {
        "PF (Employee)":       pf_ee  if "pf_ee"  in dir() else 0,
        "ESI (Employee)":      esi_ee if "esi_ee" in dir() else 0,
        "Professional Tax":    pt_amt if "pt_amt" in dir() else 0,
        "TDS":                 tds    if "tds"    in dir() else 0,
        "Advance Deduction":   advance if "advance" in dir() else 0,
    }
    ded_df = pd.DataFrame([{"Deduction": k, "Amount": f"{sym_v} {v:,.2f}"}
                            for k,v in ded_items.items() if v])
    st.dataframe(ded_df, hide_index=True, use_container_width=True)

    # Net pay card
    st.markdown(f"""
    <div class="net-box">
      <div class="net-val">{sym_v} {net_pay if "net_pay" in dir() else 0:,.2f}</div>
      <div>Net Pay (Take Home)</div>
      <div class="net-sub">CTC: {sym_v} {ctc if "ctc" in dir() else 0:,.2f}  |
           Employer PF: {sym_v} {pf_er if "pf_er" in dir() else 0:,.2f}  |
           Employer ESI: {sym_v} {esi_er if "esi_er" in dir() else 0:,.2f}</div>
    </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.caption(amount_to_words(net_pay if "net_pay" in dir() else 0,
               curr_info["code"] if "curr_info" in dir() else "INR"))

# ── Generate PDF ───────────────────────────────────────────────────────────────
if generate:
    errors = []
    if not (st.session_state.get("p_co_name") or settings.get("company_name")):
        errors.append("Company Name is required.")
    if not st.session_state.get("p_emp_name"):
        errors.append("Employee Name is required.")
    if basic <= 0:
        errors.append("Basic Pay must be greater than 0.")

    if errors:
        for e in errors: st.error(e)
    else:
        with st.spinner("Generating salary slip…"):
            curr    = CURRENCIES[st.session_state.get("p_currency", list(CURRENCIES.keys())[0])]
            inv_num = get_invoice_number("PAY")

            # Resolve state
            state_val = st.session_state.get("p_co_state", "Maharashtra")
            if isinstance(state_val, int):
                state_val = INDIAN_STATES[state_val]

            invoice_data = {
                "company": {
                    "name":    st.session_state.get("p_co_name","")   or settings.get("company_name",""),
                    "address": st.session_state.get("p_co_addr","")   or settings.get("company_address",""),
                    "city":    st.session_state.get("p_co_city","")   or settings.get("company_city",""),
                    "state":   state_val                               or settings.get("company_state",""),
                    "pincode": st.session_state.get("p_co_pin","")    or settings.get("company_pincode",""),
                    "pan":     st.session_state.get("p_co_pan","")    or settings.get("company_pan",""),
                    "logo_path": st.session_state.get("p_co_logo","") or settings.get("logo_path",""),
                },
                "employee": {
                    "name":           st.session_state.get("p_emp_name",""),
                    "id":             st.session_state.get("p_emp_id",""),
                    "department":     st.session_state.get("p_emp_dept",""),
                    "designation":    st.session_state.get("p_emp_desig",""),
                    "pan":            st.session_state.get("p_emp_pan",""),
                    "bank_name":      st.session_state.get("p_emp_bank",""),
                    "account_no":     st.session_state.get("p_emp_acc",""),
                    "ifsc":           st.session_state.get("p_emp_ifsc",""),
                    "email":          st.session_state.get("p_emp_email",""),
                    "phone":          st.session_state.get("p_emp_phone",""),
                    "date_of_joining":st.session_state.get("p_emp_doj", date.today()).strftime("%d/%m/%Y"),
                    "location":       st.session_state.get("p_emp_loc",""),
                },
                "pay_period": {
                    "start":        st.session_state.get("p_start", date.today()).strftime("%d/%m/%Y"),
                    "end":          st.session_state.get("p_end",   date.today()).strftime("%d/%m/%Y"),
                    "pay_date":     st.session_state.get("p_pay_date", date.today()).strftime("%d/%m/%Y"),
                    "working_days": int(st.session_state.get("p_wdays", 26)),
                    "paid_days":    int(st.session_state.get("p_pdays", 26)),
                },
                "invoice": {
                    "number":          st.session_state.get("p_inv_no", inv_num),
                    "currency":        curr["code"],
                    "currency_symbol": curr["symbol"],
                },
                "earnings": {
                    "basic": basic, "hra": hra, "da": da, "ta": ta,
                    "special_allowance": spec, "bonus": bonus,
                    "other_earnings": other_earn, "other_earnings_label": other_earn_lbl,
                    "gross": gross,
                },
                "deductions": {
                    "pf_employee":       pf_ee,
                    "pf_employer":       pf_er,
                    "esi_employee":      esi_ee,
                    "esi_employer":      esi_er,
                    "professional_tax":  pt_amt,
                    "tds_monthly":       tds,
                    "advance":           advance,
                    "other_deductions":  other_ded,
                    "other_deductions_label": other_ded_lbl,
                    "total_deductions":  total_deductions,
                },
                "totals": {
                    "gross":           gross,
                    "total_deductions":total_deductions,
                    "net_pay":         net_pay,
                    "ctc":             ctc,
                    "amount_in_words": amount_to_words(net_pay, curr["code"]),
                },
            }

            pdf_bytes = generate_paycheck(invoice_data)
            save_dir  = Path(st.session_state.get("p_save") or settings.get("output_dir", str(ROOT/"output")))
            save_dir.mkdir(parents=True, exist_ok=True)
            filename  = f"{invoice_data['invoice']['number'].replace('/','_')}.pdf"
            out_path  = save_dir / filename
            out_path.write_bytes(pdf_bytes)

        st.success(f"✅ Salary slip saved to: `{out_path}`")
        st.download_button(
            label=f"⬇️ Download {filename}",
            data=pdf_bytes, file_name=filename,
            mime="application/pdf", use_container_width=True,
        )
        st.balloons()
