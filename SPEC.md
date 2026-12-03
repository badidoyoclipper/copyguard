# CopyGuard — Spec v1 (locked 3 Dec 2026)
Hackathon: Solana "Perps and Prediction Markets" — submit closes 9 Dec 2026 04:00 WIB.

## One-liner
CopyGuard measures how crowded a Solana perps leader really is — before you copy them.
It counts fast followers around a leader's fills and the price penalty they pay,
then gives a Crowding Score + verdict. Read-only. It never trades.

## Problem (measured, not hypothetical)
Spot measurement on pr6spr (27 Nov 2026, full census, ~/workspace/pr6spr-wallets/crowding/REPORT.md):
- 6–22 foreign wallets bought within 0–3s of the leader group, 2.6–15.5 SOL per event.
- At least 1–2 dedicated copy bots fired within 0–1s on buys AND sells (6 of 9 events).
- Manual followers (5–15s reaction) paid +26% to +153% over the leader's entry.
- Satellite wallets were clean: no reaction above baseline. Crowding is per-wallet, not per-trader.
Perps make this worse: same late entry + leverage + liquidation.

## Product (MVP, 6 days)
1. Engine: for any leader fill on Phoenix Perps, bucket same-direction fills at
   +0..1s / +1..3s / +3..10s / +10..30s; count followers, notional, median price penalty
   (direction-aware). Output: Crowding Score 0–100 + verdict CLEAN / MODERATE / CROWDED.
2. Leader view: paste a wallet/tx → recent fills analysed, recurring fast-follower
   wallets flagged as suspected copy bots (appear in >=3 events, same rule as spot study).
3. Dashboard: static web page (GitHub Pages) — leader table, score, bucket chart, penalty.
4. Telegram alert format (MEMEBADI-ready): one message per analysed leader event.
Out of scope: execution, custody, auto-copy, paid signals. Decision stays with the trader.

## Data sources (verified live 3 Dec 2026)
- PRIMARY Phoenix Perps REST (judge venue): https://perp-api.phoenix.trade
  GET /v1/view/exchange/status (active), /v1/view/exchange/markets,
  /v1/trades/{symbol}/fills (public, 1s timestamps — matches bucket resolution),
  /v1/view/trader/{pubkey}. WS wss://perp-api.phoenix.trade/v1/ws for later.
- SECONDARY Drift Data API: https://data.api.drift.trade /trades?marketIndex&marketType=perp.
- Solana RPC (Helius free participant plan, to claim) only to resolve trader from tx sig when needed.

## Validation anchor
Spot dataset (5 buy events, full census) must reproduce known results through the same
bucket code path (adapted) — Day 2 gate. Perps sample: engine v0.1 already runs on live
Phoenix SOL fills (3 Dec, largest-fill anchor test produced a scored verdict).

## Build plan
D1 3 Dec: spec lock, API recon (DONE), engine v0.1 on live fills (DONE), repo scaffold.
D2 4 Dec: engine v1 (leader-by-tx/wallet, bot flagging), validate vs spot dataset.
D3 5 Dec: dashboard.
D4 6 Dec: Telegram alert + small test (MEMEBADI internal).
D5 7 Dec: polish, worked examples (2–3 real leaders), README, submission draft.
D6 8 Dec: demo video 2–3 min, submit afternoon/evening WIB. Hard deadline 9 Dec 04:00 WIB.

## Submission needs
>=1 of: GitHub repo, live demo, video. We ship all three.
