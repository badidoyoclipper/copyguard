# Demo video script (2–3 min) — record Day 6 (8 Dec)
0:00 Hook (spot census slide): "We measured a public Solana trader's wallet
group: 6 to 22 wallets piled in within 3 seconds of every buy, and manual
followers paid up to +153% over his entry. On perps, that late entry can get
you liquidated. CopyGuard measures the crowd before you copy."
0:25 The product tour (dashboard live): collector -> watchlist -> crowding
score & buckets -> CLEAN/MODERATE/CROWDED verdicts -> suspected copy-bot
flagging (>=3 events). Show the live numbers as they stand on recording day.
0:55 The honest engineering beat: "Our first score counted fills, not
wallets — one wallet firing 17 times in 3 seconds scored 100. We fixed it to
count distinct wallets, the same unit as the spot census. The corrected
leaderboard is what you see now." (This is a strength: the tool self-corrects.)
1:25 Proof it is the same engine: validation table — engine reproduces the
spot census exactly (ALL PASS), including the copy bot flagged in 6 of 9
events.
2:00 Who it is for + close: read-only, never trades; first users are the
MEMEBADI trading community. "CopyGuard doesn't tell you who to copy. It tells
you what copying will cost."
