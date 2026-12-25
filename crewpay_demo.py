#!/usr/bin/env python3
"""CrewPay Splitter — one payment, split to the whole crew, on Stellar.

Flow:
 1. Employer defines a split plan (crew members + percentages).
 2. Employer anchors SHA-256(split plan) in a manage_data entry —
    the plan is committed on-chain before money moves.
 3. One atomic Stellar transaction pays every crew member their share
    (3 payment operations, plan hash as memo). All-or-nothing: either
    everyone gets paid exactly per plan, or nobody does.
 4. Anyone verifies plan + payments from public tx hashes (verify.py,
    index.html).

Disposable Friendbot-funded TESTNET accounts; secrets generated in
memory, never written to disk. Testnet XLM stands in for USDC.
No mainnet funds, no real payroll data.
"""
import hashlib, json, urllib.request
from decimal import Decimal
from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

server = Server("https://horizon-testnet.stellar.org")

def friendbot(pub):
    import time
    for attempt in range(5):
        try:
            req = urllib.request.Request(f"https://friendbot.stellar.org/?addr={pub}",
                                         headers={"User-Agent": "CrewPay-demo/0.1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            try: body = e.read()
            except Exception: body = b"already funded"  # truncated body; account check below is authoritative
            if b"already funded" in body:
                try:
                    server.load_account(pub); return "already-funded"
                except Exception: pass
            if attempt == 4: raise
            time.sleep(3)
        except Exception:
            if attempt == 4: raise
            time.sleep(3)

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

employer = Keypair.random()
crew_keys = [Keypair.random() for _ in range(3)]
roles = [("Lead operator", 50), ("Artist / outreach", 30), ("Driver / prep", 20)]
total = Decimal("2800")  # demo job payout; testnet XLM stands in for USDC

plan = {
    "id": "CP-DEMO-001", "job": "80 sq ft wall mural (example)",
    "total": str(total), "asset": "XLM (testnet stand-in for USDC)",
    "splits": [{"role": r, "percent": p, "account": k.public_key,
                "amount": str(total * p / 100)}
               for (r, p), k in zip(roles, crew_keys)],
}
assert sum(p for _, p in roles) == 100
plan_hash = sha(json.dumps(plan, sort_keys=True))
print("plan_hash", plan_hash)
print("employer", employer.public_key)
for s in plan["splits"]: print(s["role"], s["percent"], "% ->", s["amount"], s["account"])
print("friendbot employer", friendbot(employer.public_key))
for k in crew_keys: print("friendbot crew", friendbot(k.public_key))

# 1) Anchor the split plan before money moves
acct = server.load_account(employer.public_key)
tx = (TransactionBuilder(acct, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
      .append_manage_data_op(f"cp_plan_{plan['id']}", bytes.fromhex(plan_hash))
      .add_text_memo(f"CrewPay plan {plan['id']}")
      .set_timeout(60).build())
tx.sign(employer)
anchor_tx = server.submit_transaction(tx)["hash"]
print("anchor_tx", anchor_tx)

# 2) Atomic split: one tx, one payment op per crew member
acct = server.load_account(employer.public_key)
builder = TransactionBuilder(acct, Network.TESTNET_NETWORK_PASSPHRASE, base_fee=100)
for s in plan["splits"]:
    builder.append_payment_op(s["account"], Asset.native(), s["amount"])
tx = builder.add_hash_memo(bytes.fromhex(plan_hash)).set_timeout(60).build()
tx.sign(employer)
split_tx = server.submit_transaction(tx)["hash"]
print("split_tx", split_tx)

out = {"network": "stellar-testnet", "plan": plan, "plan_sha256": plan_hash,
       "employer_account": employer.public_key,
       "anchor_tx": anchor_tx, "split_tx": split_tx,
       "explorer": [f"https://stellar.expert/explorer/testnet/tx/{anchor_tx}",
                    f"https://stellar.expert/explorer/testnet/tx/{split_tx}"]}
with open("testnet-proof.json", "w") as f: json.dump(out, f, indent=2)
print(json.dumps(out, indent=2))
