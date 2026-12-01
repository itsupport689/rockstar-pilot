"""Render the frozen inputs and expected results into standalone SQL for a fresh DB."""
import json
from pathlib import Path

here = Path(__file__).resolve().parent
deals = json.loads((here.parent / "fixtures/deals.json").read_text())
expected = json.loads((here / "deals_expected.json").read_text())
assert len(deals) == len(expected) == 10 and {d["id"] for d in deals} == set(expected)

def lit(x):
    if x is None: return "NULL"
    if isinstance(x, bool): return "TRUE" if x else "FALSE"
    if isinstance(x, int): return str(x)
    return "'" + x.replace("'", "''") + "'"

def insert(table, vals):
    print("INSERT INTO " + table + " VALUES (" + ",".join(map(lit, vals)) + ");")

print("BEGIN; SET LOCAL TIME ZONE 'UTC';")
print("CREATE TEMP TABLE oracle (id text PRIMARY KEY, at_time timestamptz, deposit bigint, rent bigint, may_sign boolean, historic text);")
for d in deals:
    key = d["id"]
    insert("pilot.deals", [key] + [d[col] for col in ("deposit_due_cents", "rent_due_cents", "deal_outcome", "collection_status", "payout_status", "commission_owed_cents")])
    for n,p in enumerate(d["payments"]):
        insert("pilot.receipts", [key, n, p["kind"], p["cents"], p["received_at"]])
    if d["archived_signed_at"]:
        insert("pilot.archived_signings", [key, d["archived_signed_at"]])
    insert("oracle", [key, d["check_at"], *expected[key]])

print((here / "assert_deals.sql").read_text())
print("ROLLBACK;")
