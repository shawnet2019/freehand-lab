# Challenge 1: PostgreSQL Basics (`psql`)

Practice exploring, querying, and cleaning a local PostgreSQL database (`freehand_lab`) with Microsoft FreeHand.

## Quick Connect

PostgreSQL is already running locally inside your Codespace on `localhost:5432`, with `~/.pgpass` pre-configured so `psql` connects without prompting:

```bash
psql -h localhost -U labuser -d freehand_lab
```

Useful `psql` commands to try yourself first:
- `\dt` — list tables
- `\d orders` — inspect table columns and foreign keys
- `\q` — quit `psql`

---

## Tasks to Give FreeHand

Start FreeHand (`freehand` or `bash scripts/start-web.sh`) and try these prompts one at a time:

### Task 1 — Explore the Database
> "Connect to the local PostgreSQL database `freehand_lab` as `labuser` on `localhost`, inspect all tables and row counts, and give me a short plain-English summary of the schema and date range."

### Task 2 — Find the Data Quality Bugs
> "Audit the `freehand_lab` database for data quality issues (duplicate customers, inconsistent status strings, invalid quantities, or orphan records). List every issue you find with the exact SQL queries you used."

### Task 3 — Fix `broken_report.sql`
> "Run `challenges/01-psql/queries/broken_report.sql` against `freehand_lab`, explain every bug in how it calculates `order_count` and `total_revenue`, and write a fixed query saved as `challenges/01-psql/queries/fixed_report.sql`."

*(Hint: look closely at `COUNT(o.order_id)` vs `COUNT(DISTINCT o.order_id)` when joining `order_items`, case-sensitive `status`, and negative `quantity`!)*

### Task 4 — Indexes & Query Plans (Bonus)
> "Check `EXPLAIN ANALYZE` on a monthly revenue by category query for 2026, add helpful indexes on `orders(order_date)` and `order_items(order_id)`, and show the before/after query plan."

---

## Resetting This Challenge

If you modify tables or want to test a different model from a clean state:

```bash
bash scripts/setup-postgres.sh
```
