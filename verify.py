#!/usr/bin/env python3
"""Verify a CrewPay split from public Stellar testnet data.

Usage: python3 verify.py [testnet-proof.json]
Recomputes the plan hash, checks the anchored manage_data entry, and
checks every payment operation in the split tx matches the plan
(destination + amount). Exit 0 = verified.
"""
import base64, hashlib, json, sys, urllib.request
from decimal import Decimal

HORIZON = "https://horizon-testnet.stellar.org"
def get(path):
    req = urllib.request.Request(HORIZON + path, headers={"User-Agent": "CrewPay-verify/0.1"})
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)
def sha(s): return hashlib.sha256(s.encode()).hexdigest()

p = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "testnet-proof.json"))
checks = []
def check(name, ok): checks.append(ok); print(("PASS" if ok else "FAIL"), name)

check("plan hash recomputes", sha(json.dumps(p["plan"], sort_keys=True)) == p["plan_sha256"])
check("percents sum to 100", sum(s["percent"] for s in p["plan"]["splits"]) == 100)
check("amounts sum to total",
      sum(Decimal(s["amount"]) for s in p["plan"]["splits"]) == Decimal(p["plan"]["total"]))

tx = get(f"/transactions/{p['anchor_tx']}")
check("anchor tx successful", tx.get("successful") is True)
check("anchor tx source is employer", tx.get("source_account") == p["employer_account"])
data = get(f"/accounts/{p['employer_account']}")["data"]
key = f"cp_plan_{p['plan']['id']}"
stored = base64.b64decode(data[key]).hex() if key in data else None
check("anchored plan hash matches", stored == p["plan_sha256"])

tx = get(f"/transactions/{p['split_tx']}")
check("split tx successful", tx.get("successful") is True)
check("split tx source is employer", tx.get("source_account") == p["employer_account"])
memo = base64.b64decode(tx["memo"]).hex() if tx.get("memo_type") == "hash" else None
check("split tx memo is plan hash", memo == p["plan_sha256"])
ops = get(f"/transactions/{p['split_tx']}/operations?limit=200")["_embedded"]["records"]
payments = {(o["to"], Decimal(o["amount"])) for o in ops if o["type"] == "payment"}
for s in p["plan"]["splits"]:
    check(f"paid {s['role']} {s['amount']} ({s['percent']}%)",
          (s["account"], Decimal(s["amount"])) in payments)

print("VERIFIED" if all(checks) else "NOT VERIFIED")
sys.exit(0 if all(checks) else 1)
