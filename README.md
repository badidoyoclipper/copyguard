# 🛡️ CopyGuard — Crowding-Risk Terminal for Solana Perps Copy Trading

**Before you copy a leader, measure how crowded they already are.**

Copy trading has a hidden tax: by the time a public leader is worth copying,
their wallet is watched by bots. When the leader fills, the swarm fires within
seconds — and a human copying manually enters late, at a worse price. On
perps, that late entry carries leverage and liquidation risk.

CopyGuard measures the crowd around a leader's fills on **Phoenix Perps**
(Solana mainnet) and turns it into one number:

- **Crowding Score 0–100** — from fast-follower counts (+0..1s / +1..3s /
  +3..10s / +10..30s buckets) and the direction-aware median price penalty
  followers pay vs the leader's fill price.
- **Verdict** — CLEAN (<30) · MODERATE (30–60) · CROWDED (≥60).
- **Suspected copy-bot flagging** — a wallet that appears fast (+0..3s) in
  ≥3 distinct leader events is flagged as a suspected dedicated copy bot.

**Read-only by design.** CopyGuard never trades, never custodies funds, and
never issues buy/sell recommendations. It measures; the trader decides.

## Live results (collector running since 3 Dec 2026)

- **CROWDED leader found live:** `HjWoAyZGTbPZ…` — 78 fills, $2.32M notional,
  Crowding Score **72.2**, 6 fast followers.
- A second CROWDED wallet at 72.0; most high-volume wallets score CLEAN —
  crowding is a property of a *watched* leader, not of the market.
- Dashboard: `dashboard/index.html` (static, regenerated every collector run).

## Why this exists — the measurement that started it

In Nov 2026 we ran a full census of every trade in ±30s windows around a
public Solana spot trader's buys (report + evidence in the author's research
archive). Findings: **6–22 foreign wallets piled in within 0–3s** of each
leader buy; dedicated copy bots fired within **0–1s on buys and sells**;
manual followers reacting in 5–15s paid **+26% to +153%** over the leader's
entry; the same trader's satellite wallets were completely clean.
CopyGuard ports that exact measurement to perps.

## Proof the engine is the same measurement

`src/validate_spot.py` replays the engine over the spot census events and
reproduces the report exactly — **ALL PASS**: fast-follower counts
11 / 22 / 15 / 9 / 6 across the five events; copy-bot wallet flagged in
6 of 9 events; satellite wallets clean.

## How it works

1. `src/collector.py` — pulls Phoenix fills for SOL/BTC/ETH-PERP, stores
   them, resolves each fill's trader wallet (fee-payer of the transaction,
   via Solana RPC, cached), and scores every tracked wallet by its
   **most crowded event**.
2. `src/engine.py` / `src/crowding.py` — the bucketing + scoring engine.
3. `src/botscan.py` — targeted resolution of fast-follower wallets around
   the biggest leader events; hunts the ≥3-event bot signature.
4. `src/alert.py` — formats CROWDED/MODERATE alerts (Telegram-ready).
5. `src/build_dashboard.py` — renders the static dashboard.

## Run it

```bash
python3 src/collector.py        # one collection + scoring pass
python3 src/botscan.py          # copy-bot recurrence scan
python3 src/build_dashboard.py  # regenerate dashboard/index.html
python3 src/validate_spot.py    # replay the spot-census validation
```

Optional: set `SOLANA_RPC` to a private RPC endpoint for faster wallet
resolution (defaults to public endpoints with rotation).

## How this differs from what exists

Copy-trading bots *create* the crowd — they execute copies. Wallet trackers
show a leader's PnL, not what following them costs. Data APIs sell raw
follow-graphs to builders. CopyGuard is the finished product for the copier:
one score, one verdict, and the measured penalty — for Solana perps, where a
late entry can be liquidated.

## Origin & disclosure

Built during the Solana "Perps and Prediction Markets" hackathon
(Dec 2026). The Nov 2026 spot crowding census predates the hackathon and is
disclosed as the research basis; everything in this repository — the perps
engine, collector, bot-scan, alerts, and dashboard — was built during the
hackathon period. First users: the MEMEBADI trading community.
