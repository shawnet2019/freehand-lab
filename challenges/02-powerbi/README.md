# Challenge 2: Connect Windows Power BI Desktop to Codespaces PostgreSQL

Learn how to pair **Microsoft FreeHand** (running in Linux Codespaces) with **Power BI Desktop** (running on your Windows PC) using your local PostgreSQL database (`freehand_lab`).

---

## Step 1: Forward PostgreSQL (`5432`) Privately to Your Windows PC

> **Why not use the browser Ports URL?**
> Codespaces' `https://...-5432.app.github.dev` URLs only support HTTP/HTTPS, whereas PostgreSQL speaks raw TCP. To connect from Windows Power BI Desktop, use a **local TCP tunnel** to `localhost:5432`.

Pick **either** method below (both are encrypted and private to your GitHub account):

### Method A — VS Code Desktop (Easiest)
1. Install the **GitHub Codespaces** extension in **VS Code Desktop** on Windows.
2. Open your `freehand-lab` Codespace in VS Code Desktop (**Open in VS Code Desktop** from GitHub).
3. Open the **Ports** tab in VS Code Desktop and confirm port **`5432`** is forwarded to **`localhost:5432`** (and stays **Private**).

### Method B — Browser Codespace + Windows PowerShell (`gh` CLI)
If you prefer using the Codespace in your browser, open **PowerShell on Windows** and run:

```powershell
# 1. Sign in to GitHub CLI once (if not already)
gh auth login

# 2. Find your Codespace name
gh codespace list

# 3. Start a private local tunnel from Windows localhost:5432 -> Codespace 5432
gh codespace ports forward 5432:5432 -c <YOUR_CODESPACE_NAME>
```

Leave that PowerShell window open while Power BI Desktop refreshes data.

---

## Step 2: Connect Power BI Desktop to PostgreSQL

1. Open **Power BI Desktop** on Windows.
2. Click **Home → Get data → More... → Database → PostgreSQL database → Connect**.
3. Enter:
   - **Server**: `localhost:5432`
   - **Database**: `freehand_lab`
   - **Data Connectivity mode**: **Import** *(recommended while learning)*
4. On the credentials screen, select **Database** (left sidebar) and enter:
   - **User name**: `labuser`
   - **Password**: `labpass`
5. Click **Connect**.

### Troubleshooting SSL / Certificate Error in Power BI Desktop
Debian's local PostgreSQL ships with a self-signed certificate by default, so Power BI Desktop may show:
> *"We couldn't authenticate with the credentials provided"* or *"The remote certificate is invalid according to the validation procedure."*

Fix it safely in Power BI Desktop:
1. Go to **File → Options and settings → Data source settings**.
2. Select **`localhost:5432; freehand_lab`** → click **Edit Permissions**.
3. **Uncheck** *"Encrypt connections"* → click **OK** → **Close** → click **Refresh**.
   *(Your traffic is still encrypted end-to-end by the GitHub Codespaces tunnel between Windows and the container.)*

---

## Step 3: Use FreeHand to Build Power BI Star-Schema Views

Raw operational tables (`orders`, `order_items`, `customers`) are messy for BI reporting. Ask FreeHand to build clean analytics views in the `pbi` schema:

### Prompt 1 — Build the Star Schema in Postgres
> "Read `challenges/02-powerbi/sql/starter_views.sql` and the `freehand_lab` database. Create a SQL script `challenges/02-powerbi/sql/star_schema.sql` and apply it to `freehand_lab` so we have four clean Power BI views in schema `pbi`: `pbi.dim_date` (covering 2025-01-01 to 2026-12-31), `pbi.dim_customer` (deduplicated by email), `pbi.dim_product`, and `pbi.fact_sales` (completed orders only, case-insensitive, excluding negative quantities, with `line_revenue`, `line_cost`, and `line_profit`). Verify row counts and total revenue."

### Prompt 2 — Verify Your Numbers Before Importing into Power BI
> "Query `pbi.fact_sales` joined with `pbi.dim_date` to print a validation table of 2025 vs 2026 Revenue, Orders, Profit, and YoY % so I can cross-check my Power BI Desktop visuals against PostgreSQL."

### Prompt 3 — Learn & Debug DAX with FreeHand
> "Read `challenges/02-powerbi/dax/starter_measures.dax`. Explain in beginner-friendly terms how `SAMEPERIODLASTYEAR` works, why `Broken Average Order Value` gives the wrong answer, and suggest two extra DAX measures useful for a retail dashboard."

---

## Step 4: Build Your First Report in Power BI Desktop

1. In Power BI Desktop, click **Get Data → PostgreSQL** (`localhost:5432` / `freehand_lab`) and load:
   - `pbi.dim_date`
   - `pbi.dim_customer`
   - `pbi.dim_product`
   - `pbi.fact_sales`
2. Switch to **Model view** and verify 1-to-many (`1:*`) relationships from each `dim_*` table to `fact_sales`.
3. Right-click `dim_date` → **Mark as date table** (select `full_date`).
4. Add the measures from `challenges/02-powerbi/dax/starter_measures.dax` and verify that your 2025/2026 Revenue cards match the numbers FreeHand calculated in `psql`!

---

## Next Step (Optional): Git-Friendly Power BI (`PBIP` / `TMDL`)
Once you are comfortable with Power BI Desktop, try saving your report in Power BI Desktop as **File → Save as → Power BI Project (`.pbip`)**. That saves your semantic model as plain-text `.tmdl` files so terminal agents like FreeHand can directly read, review, and edit your DAX measures and relationships in Git!
