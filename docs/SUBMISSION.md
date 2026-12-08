# CopyGuard — submission draft (GitHub + demo filled 3 Dec; video Day 6)

**Project name:** CopyGuard
**Tagline:** Before you copy a perps leader, measure how crowded they already are.
**Track/theme:** Copy trading + trading terminal — Perps (Phoenix, Solana)

**Description:**
Copy trading has a measurement problem. When a leader's wallet is public, copy
bots pile in within 0–1 seconds and manual followers enter last — on perps,
that late entry comes with leverage and liquidation risk. Nobody measures the
crowding before following.

CopyGuard does. For any leader fill on Phoenix Perps it buckets same-direction
fills at +0..1s / +1..3s / +3..10s / +10..30s, counts distinct follower wallets and their
notional, measures the direction-aware median price penalty followers paid,
and outputs a Crowding Score (0–100) with a CLEAN / MODERATE / CROWDED verdict.
Wallets that appear fast in ≥3 distinct events are flagged as suspected
dedicated copy bots. A collector accumulates fills around the clock and builds
a leader watchlist; a dashboard shows market baseline vs watched leaders.

This is not a theory. We first ran this measurement on Solana spot: a full
census around a public trader's wallet group found 6–22 foreign wallets buying
within 0–3s of each leader buy, copy bots firing in 0–1s on buys and sells,
and manual followers paying +26% to +153% over the leader's entry — while the
group's satellite wallets were completely clean. CopyGuard's engine reproduces
that census exactly (validation: ALL PASS) and ports the identical method to
perps fills.

CopyGuard is read-only. It never trades, never custodies, and never tells you
to copy anyone — it tells you what copying will cost. First real users: the
MEMEBADI trading community.

**Live results (4 Dec, after a counting correction — see below):** 24,732 Phoenix fills accumulated; 47 wallets tracked; top crowding score 48 (4 distinct fast wallets), 12 MODERATE, 0 CROWDED right now — crowding on perps is rarer than the raw fill count suggested, which is itself a finding. *Correction, 4 Dec:* the first scoring pass counted fills instead of distinct wallets, so one wallet firing 17 fills in 3s scored 100. The engine now counts distinct wallets, the same unit as the spot census — validation still ALL PASS.

**Built during the hackathon:** Phoenix fills collector + wallet resolution,
crowding engine (perps port), validation harness vs the Nov spot census,
leader watchlist, static dashboard, Telegram alert format.
**Pre-existing (disclosed):** the Nov 2026 spot crowding study and dataset,
used as the validation anchor and research basis.

**Links (fill in):**
- GitHub: https://github.com/badidoyoclipper/copyguard
- Live demo: https://badidoyoclipper.github.io/copyguard/dashboard/
- Video: <demo video URL — Day 6>

---
**SUBMITTED 9 Dec 2026 03:22 WIB** (38 min before the 04:00 WIB close), as @badidoyo, solo, via the user's laptop Chrome + MetaMask wallet link. Confirmation on site: "Project submitted — CopyGuard is in for Perps and Prediction Markets" + green "Submitted" badge on the project page.
- Project page: https://hackathons.solana.com/hackathons/perps-and-prediction-markets/projects/ab6f3341-37c6-4ba3-b791-c24f51ec9c4b
- Description submitted = this draft with the live-results paragraph updated to 9 Dec (95,337 fills, 53 wallets, CUJAyy CROWDED 62.2, H9x CLEAN 12).
- Video fields left EMPTY by the user's decision (5 Dec plan was video-first; reversed 9 Dec 03:13 WIB under deadline pressure — submit with repo + demo only).
- Bounty tracks: none selected (SPARK/PREDICT pm-AMM requires pm-AMM as a core part — does not fit; ORBITFLARE and HELIUS are infra offers).
- Edits remain possible until submissions close 9 Dec 04:00 WIB.
