# Day 2 — engine v1 + validation (done early, 3 Dec 04:2x WIB)

## Validation gate: ALL PASS
src/validate_spot.py runs CopyGuard scoring/flagging over the pr6spr spot
census (summaries.json, 27 Nov 2026) and reproduces REPORT.md exactly:
- Fast (+0..3s) buyer wallets: CI 11, PAULIE 22, CUDIE 15, RECEGG 9, POORGOAT 6 — all PASS.
- Copy-bot flagging (>=3 fast events): EfLtVJH4... 6 of 9 events PASS; AYHoGxsL... 3 PASS.
- Satellites clean: neither bot appears in fast buckets of CUDIE_satadd / PAULIE_scalp_sat — PASS.
=> The same code path that scored the spot study now scores perps fills.

## Live Phoenix scan (data/day2_scan.json)
15 anchor events (top fills, >=120s apart) across SOL/BTC/ETH, 100 fills each:
14 CLEAN, 1 MODERATE (SOL 20:54:08Z short, 3 fast followers, score 36.1).
No wallet recurred fast in >=3 events in this short window; 3 fast-follower
wallets resolved via RPC (fee-payer), cached in data/wallet_cache.json.

## Honest finding -> design consequence
Random large fills are mostly NOT crowded. In the spot study, crowding existed
because the leader wallet was publicly watched. So CopyGuard's real mode is a
LEADER WATCHLIST with accumulation over time, not one-shot snapshots:
Day 3 adds a collector that polls Phoenix fills, builds per-wallet history,
and the dashboard ranks watched leaders by crowding. The snapshot scan stays
as the market-baseline view ("normal market = clean; a watched leader lighting
up is the signal").

## Bug found & fixed during Day 2
Anchor de-dup condition always true (`last is None or ...`) let same-second
fills become separate anchors; fixed and re-ran — anchors now >=120s apart,
validation still ALL PASS.
