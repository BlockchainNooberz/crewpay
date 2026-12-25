# CrewPay Splitter

**One payment in, whole crew paid — split by percentage, atomically, on Stellar.**

Small crews (muralists, installers, event teams) split job money by
hand: Venmo here, cash there, arguments about who got what. CrewPay
makes the split a single public fact:

1. **Plan** — employer defines crew + percentages (e.g. 50/30/20).
2. **Anchor** — `SHA-256(split plan)` is anchored in a Stellar
   `manage_data` entry *before* money moves. The plan can't be
   quietly changed after the fact.
3. **Split** — one atomic Stellar transaction with one payment
   operation per crew member, plan hash as memo. All-or-nothing:
   everyone is paid exactly per plan, or nobody is.
4. **Verify** — anyone checks plan + payments from the public tx
   hashes (`verify.py` or the static page in `index.html`). No
   account, no API key, no trusting a screenshot.

## Live testnet proof (2026-12-25)

Demo plan `CP-DEMO-001` — 2,800 total (testnet XLM stands in for
USDC), split 50/30/20 = 1,400 / 840 / 560:

- Plan anchor tx: [`b5237789…dd00f0`](https://stellar.expert/explorer/testnet/tx/b5237789594ab77a0380d579e9733297e223dfa5cf4322faba56180600dd00f0)
- Atomic split tx: [`09594bbf…f2510c3`](https://stellar.expert/explorer/testnet/tx/09594bbf5b73e12f396f0cb45f11d97a0f9daa90afb9b4cff5b9d77d6f2510c3)
- Employer: `GBV24EO2XT2PU7DBBAO4KMJ32PCU4FZTS7JZM4HYVOEOOKXMI7I6AP73`
- Plan SHA-256: `3978aeedfbf88ff79c5628b6c7df51437fad8a18f9faf5da6bfeb70648049b7a`
- Full plan/accounts: [`testnet-proof.json`](testnet-proof.json)

`verify.py` re-checks all of it against Horizon: **12/12 PASS, VERIFIED**
(plan hash, anchored entry, memo, and every payment destination+amount).

## Run it

```bash
pip install stellar-sdk
python3 crewpay_demo.py   # disposable testnet accounts + anchor + atomic split
python3 verify.py         # verify testnet-proof.json against Horizon
# verifier page: open index.html, paste the split tx hash
```

Secrets are generated in memory and never written to disk. Testnet
only; Friendbot funds the demo accounts.

## Honest status

Solo self-taught founder, AI-assisted build, pre-revenue, no users
yet. Testnet demo with example data; not audited, not a payroll
service (no tax withholding/reporting — production would need that
plus USDC trustlines and Soroban recurring-split contracts).
Roadmap: USDC mainnet splits, recurring crew templates, QR split
receipts, pilot with a local service crew. Sister projects:
PaidOnProof (milestone escrow) and ProofReceipt (verification
layer); CrewPay is the payout layer.

---
Built with heavy lifting by **Lotus**, Hilko's AI agent (Muse) — design, code, deployment, testing, and submission prep, under Hilko's direction.
