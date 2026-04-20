# Invoice Generator Pro — Installation & User Guide

**Version 1.0 | Indian Tax System (GST / TDS / PF / ESI)**

---

## Table of Contents

1. [What Is This App?](#1-what-is-this-app)
2. [System Requirements](#2-system-requirements)
3. [Windows Installation](#3-windows-installation-step-by-step)
4. [macOS Installation](#4-macos-installation-step-by-step)
5. [First Launch & Setup](#5-first-launch--company-setup)
6. [Creating a Business Invoice](#6-creating-a-business-invoice)
7. [Creating a Rental Invoice](#7-creating-a-rental-invoice)
8. [Creating a Paycheck / Salary Slip](#8-creating-a-paycheck--salary-slip)
9. [Bulk Generation from Excel](#9-bulk-generation-from-excel)
10. [Understanding Indian Tax Fields](#10-understanding-indian-tax-fields)
11. [Troubleshooting](#11-troubleshooting)
12. [FAQ](#12-faq)

---

## 1. What Is This App?

**Invoice Generator Pro** is a local desktop application that generates professional PDF invoices for:

| Invoice Type | Use Case |
|---|---|
| **Business Invoice** | GST Tax Invoice for client billing (products / services) |
| **Rental Invoice** | Monthly rent receipts for commercial or residential property |
| **Paycheck / Salary Slip** | Employee pay slips with PF, ESI, TDS, Professional Tax |

The app runs entirely on your local computer — **no internet required after install**, no cloud account, no subscription.

---

## 2. System Requirements

| Component | Requirement |
|---|---|
| Operating System | Windows 10/11 (64-bit) or macOS 11+ |
| Python | 3.9 or higher (auto-installed on Windows) |
| RAM | 4 GB minimum |
| Disk Space | ~500 MB (including Python and packages) |
| Browser | Chrome, Edge, Firefox, or Safari (any modern browser) |

---

## 3. Windows Installation (Step-by-Step)

### Option A — One-Click Installer (Recommended for non-technical users)

> Use this if someone sent you `InvoiceGeneratorPro_Setup.exe`

1. Double-click **`InvoiceGeneratorPro_Setup.exe`**
2. Click **Next** through the setup wizard
3. Choose your installation folder (default is fine)
4. Check **"Create a desktop shortcut"**
5. Click **Install**
6. Click **Finish** — the app opens in your browser automatically

**To open the app next time:** Double-click **"Invoice Generator Pro"** on your Desktop.

---

### Option B — From Source (If you have the project folder)

> Use this if you downloaded or received the `InvoiceGenerator` folder

**Step 1 — Run the installer**

```
Double-click:  install.bat
```

> If Windows shows a security warning, click **"More info"** → **"Run anyway"**

This will:
- Check if Python is installed (and install it if not)
- Install all required packages automatically
- Create a **"Invoice Generator Pro"** shortcut on your Desktop

**Step 2 — Launch the app**

```
Double-click:  "Invoice Generator Pro"  (Desktop shortcut)
       OR
Double-click:  launch.bat
```

The app opens in your default browser at `http://localhost:8501`.

---

## 4. macOS Installation (Step-by-Step)

### Prerequisites
Open **Terminal** (press `Cmd + Space`, type `Terminal`).

**Install Homebrew** (if not already installed):
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

**Install Python 3:**
```bash
brew install python3
```

### Install the App

1. Copy the `InvoiceGenerator` folder to your preferred location (e.g. `/Applications/InvoiceGenerator` or `~/Documents/InvoiceGenerator`)

2. Open **Terminal** and navigate to the folder:
```bash
cd ~/Documents/InvoiceGenerator
```

3. Run the installer:
```bash
bash install.sh
```

4. The installer will:
   - Install all Python dependencies
   - Create a **"Invoice Generator Pro.command"** file on your Desktop

5. **To launch the app:** Double-click **"Invoice Generator Pro.command"** on Desktop.

   > macOS may ask: *"Do you want to open this file?"* — click **Open**.

---

## 5. First Launch & Company Setup

When the app opens in your browser for the first time:

### Step 1: Fill in Company Settings (Sidebar)

Look for the **⚙️ Company Settings** panel in the **left sidebar**. Fill in:

| Field | Example | Notes |
|---|---|---|
| Company Name | ABC Pvt Ltd | Appears on all invoices |
| Address | 123 MG Road | Multi-line OK |
| City | Mumbai | |
| State | Maharashtra | Dropdown — select your state |
| GSTIN | 27AABCU9603R1ZX | 15-character GST number |
| PAN | AABCU9603R | 10-character PAN |
| Bank Name | HDFC Bank | For payment details on invoice |
| Account No | 1234567890 | |
| IFSC Code | HDFC0001234 | |
| Logo path | C:\logo.png | Optional — leave blank to skip |

Click **💾 Save Settings** when done. These details are used on every invoice.

### Step 2: Choose Default Currency

Select `INR — Indian Rupee (₹)` as default (or any other currency you primarily bill in).

---

## 6. Creating a Business Invoice

1. Click **🏢 Business Invoice** on the home page (or in the left sidebar)

2. **Your Company Details** — pre-filled from Settings. Edit if needed for this invoice.

3. **Invoice Details:**
   - Invoice Number: auto-generated (e.g. `INV-2026-0001`). You can edit it.
   - Invoice Date and Due Date
   - Currency (multi-currency supported)
   - Transaction Type: choose **Intra-State** (CGST+SGST) for same-state, **Inter-State** (IGST) for different states

4. **Bill To (Client Details):**
   - Client name, company, address, GSTIN
   - The app validates the GSTIN format automatically

5. **Line Items:**
   - Click **➕ Add Item** to add more rows (up to 10)
   - Each row: Description, HSN/SAC code, Quantity, Unit, Rate, Discount %, GST %
   - GST rates: 0%, 5%, 12%, 18%, 28%

6. **Live Tax Preview tab** — switch to this tab to see real-time GST breakdown before generating

7. **Payment Terms & Notes** — optional

8. **Save Location** — choose where to save the PDF, or click **📂 Browse**

9. Click **🖨️ Generate Invoice PDF**

   → PDF is saved to the chosen folder AND a **Download** button appears

---

## 7. Creating a Rental Invoice

1. Click **🏠 Rental Invoice**

2. Choose **Property Type:** Commercial or Residential
   - Commercial: GST (18%) is auto-suggested
   - Residential: GST exempt by default (but editable)

3. Fill **Landlord / Property Manager Details** (pre-filled from Settings)

4. Fill **Invoice Details** including rental period (From / To dates)

5. Fill **Property Details** and **Tenant Details**

6. **Charges section:**
   - Rent (mandatory)
   - Electricity, Water, Gas, Maintenance, Parking (optional)
   - Late Payment Fees, Other Charges (optional with custom label)

7. **GST section:**
   - Check/uncheck "GST Applicable?"
   - Select GST rate and Transaction Type
   - Auto-computed values are editable — override CGST/SGST/IGST manually if needed

8. Click **🖨️ Generate Rental Invoice PDF**

---

## 8. Creating a Paycheck / Salary Slip

1. Click **💰 Paycheck / Salary Slip**

2. Fill **Pay Period** (start, end, pay date, working days, paid days)

3. Fill **Employee Details** (name, ID, department, bank details, PAN)

4. **Earnings:**
   - Basic Pay (mandatory)
   - HRA (auto-fills at 40% of Basic — editable)
   - DA, Transport Allowance (auto-filled at ₹1,600 — editable)
   - Special Allowance, Bonus, Other

5. **Deductions (all auto-calculated, all editable):**
   | Deduction | Calculation |
   |---|---|
   | PF (Employee) | 12% of Basic (capped at ₹15,000 Basic) |
   | PF (Employer) | Same as employee (shown in CTC only) |
   | ESI (Employee) | 0.75% of Gross if Gross ≤ ₹21,000 |
   | ESI (Employer) | 3.25% of Gross (shown in CTC) |
   | Professional Tax | Auto-filled from state (e.g. Maharashtra: ₹200/month) |
   | TDS | Enter monthly TDS deduction |
   | Advance | Any salary advance recovery |

6. **Live Pay Calculation tab** — see Gross → Deductions → Net Pay in real time

7. Click **🖨️ Generate Salary Slip PDF**

---

## 9. Bulk Generation from Excel

Use this when you need to generate **multiple invoices at once**.

### Step-by-Step

1. Go to **📦 Bulk Generate** page

2. Choose invoice type (Business / Rental / Paycheck)

3. Click **📥 Generate & Download Template** to get the Excel file

4. Open the Excel file:
   - **Row 2**: Column headers (navy blue — do not edit)
   - **Row 3**: Sample data (green) — replace with your data or delete
   - **Rows 4+**: Fill in one invoice per row

   | Cell colour | Meaning |
   |---|---|
   | 🟡 Yellow | Required — you must fill in |
   | 🟢 Green | Sample data — replace with yours |
   | 🟠 Orange | Optional field |
   | ⬜ Grey | Auto-calculated — leave blank |

5. Save the Excel file

6. Upload it back in the app (Step 3 — Upload)

7. The app shows a **preview table** with all detected invoices

8. Choose save folder, click **🚀 Generate All PDFs**

9. Download as a **ZIP file** containing all PDFs

### Business Template — Line Items

The Business template supports up to **5 line items per invoice row** (columns: `item1_*`, `item2_*`, etc.).

For more than 5 items, generate separate invoices per client.

---

## 10. Understanding Indian Tax Fields

### GSTIN
- **Format:** 22 AAAAA 0000 A 1 Z 5 (15 characters)
- First 2 digits = State code (e.g. 27 = Maharashtra, 29 = Karnataka)
- The app validates format automatically

### GST Types

| Scenario | Tax Type |
|---|---|
| Supplier and buyer in the **same state** | CGST + SGST (split equally) |
| Supplier and buyer in **different states** | IGST (single tax) |

### GST Rates

| Rate | Common Use |
|---|---|
| 0% | Essential goods, healthcare |
| 5% | Basic goods, restaurants |
| 12% | Processed food, textiles |
| 18% | IT services, consulting, most services |
| 28% | Luxury goods, automobiles |

### PF (Provident Fund)
- Employee: 12% of basic pay
- Employer: 12% of basic pay (3.67% to EPF + 8.33% to EPS)
- PF is calculated on basic pay up to ₹15,000/month

### ESI (Employee State Insurance)
- Applicable if gross salary ≤ ₹21,000/month
- Employee: 0.75% of gross
- Employer: 3.25% of gross

### Professional Tax
Auto-filled by state:

| State | Annual PT | Monthly |
|---|---|---|
| Maharashtra | ₹2,500 | ~₹200 |
| Karnataka | ₹2,400 | ₹200 |
| Tamil Nadu | ₹2,400 | ₹200 |
| West Bengal | ₹2,400 | ₹200 |
| Delhi | ₹0 | ₹0 |

---

## 11. Troubleshooting

### App won't start

**Windows:** Right-click `launch.bat` → **Run as Administrator**

**Mac:** Open Terminal and run:
```bash
cd ~/Documents/InvoiceGenerator && bash launch.sh
```

### "Python not found" error

Run `install.bat` (Windows) or `install.sh` (Mac) to install Python automatically.

### "Module not found" error

Open a terminal in the project folder and run:
```bash
pip install -r requirements.txt
```

### Browser shows "This site can't be reached"

Wait 10 seconds after launch, then manually open: `http://localhost:8501`

### PDF opens blank / logo missing

- Check the logo path in Settings — it must be an **absolute path** (e.g. `C:\Users\You\logo.png`)
- The logo must be PNG or JPG format

### GST calculation seems wrong

- Check **Transaction Type**: same-state = Intra (CGST+SGST), different state = Inter (IGST)
- All GST values are editable — click the field and type the correct amount

### Invoice counter reset needed

Delete or edit `data/invoice_counter.json` and set the number to your starting point.
```json
{"business": 100, "rental": 50, "paycheck": 200}
```

---

## 12. FAQ

**Q: Can I use this offline?**
A: Yes! Once installed, no internet connection is needed.

**Q: Where are my invoices saved?**
A: Default: the `output/` folder inside the app directory. You can change this in Settings or per-invoice.

**Q: Can I change the invoice number format?**
A: Yes — just edit the Invoice Number field before generating. The format `INV-YYYY-NNNN` is a suggestion.

**Q: How do I add my company logo?**
A: In Settings → "Logo path (PNG/JPG)", enter the full path to your logo file. Example: `C:\Users\Ramesh\Desktop\mylogo.png`

**Q: Can I generate invoices in USD for export clients?**
A: Yes — select the currency on each invoice. The system supports INR, USD, EUR, GBP, AED, SGD, JPY, CAD, AUD, CHF.

**Q: The app is slow to start. Is that normal?**
A: First launch takes 5-10 seconds to start Streamlit. Subsequent launches are faster.

**Q: Can I run this on multiple computers?**
A: Yes — copy the entire project folder to another computer and run `install.bat`/`install.sh`.

**Q: Is my data safe / private?**
A: All data stays on your computer. Nothing is sent to any server.

---

*Invoice Generator Pro v1.0 | Developed for Indian Businesses*
*For support: open an issue or contact your system administrator.*
