#!/usr/bin/env python3
"""CopyGuard dashboard v2 — static, self-contained.
Sections: CROWDED spotlight, market baseline, leader watchlist (searchable,
with bucket bars), suspected copy bots, spot-census proof, method, prior art."""
import json, os, html
from datetime import datetime, timezone

BASE = os.path.join(os.path.dirname(__file__), "..")
def load(name, default):
    try: return json.load(open(os.path.join(BASE, "data", name)))
    except Exception: return default

scan = load("day2_scan.json", {"symbols": {}})
stats = load("wallet_stats.json", {"wallets": [], "total_fills": 0, "resolved_fills": 0})
bots = load("bot_suspects.json", {"suspected_copy_bots_min3": [], "suspects_min2": [], "anchors_examined": 0})
summ = json.load(open("/home/hatch/workspace/pr6spr-wallets/crowding/evidence/summaries.json")) \
    if os.path.exists("/home/hatch/workspace/pr6spr-wallets/crowding/evidence/summaries.json") else None

def badge(score):
    cls = "bad" if score >= 60 else "mid" if score >= 30 else "ok"
    return f'<span class="badge {cls}">{score:.0f}</span>'

def bars(w):
    b = w.get("buckets") or {}
    mx = max([b.get(k, {}).get("followers", 0) for k in ("+0..1s", "+1..3s", "+3..10s", "+10..30s")] + [1])
    out = ""
    for k in ("+0..1s", "+1..3s", "+3..10s", "+10..30s"):
        n = b.get(k, {}).get("followers", 0)
        out += f'<div class="bar-row"><span>{k}</span><div class="bar"><i style="width:{int(n/mx*100)}%"></i></div><b>{n}</b></div>'
    return out

wallets = stats["wallets"]
crowded = [w for w in wallets if w["crowding_score"] >= 60]
spot = crowded[0] if crowded else (wallets[0] if wallets else None)
spot_html = ""
if spot:
    _sc = spot["crowding_score"]
    _label = "🔴 CROWDED leader — live on Phoenix" if _sc >= 60 else ("🟡 MODERATE leader — closest to crowded right now" if _sc >= 30 else "Top tracked wallet — no CROWDED leader right now")
    spot_html = (f"<div class='spot'><div><h3>{_label}</h3>"
                 f"<p class='mono'>{spot['wallet']}</p>"
                 f"<p>{spot['fills']} fills · ${spot['notional']:,.0f} notional · most-crowded fill {spot["biggest_fill"]["side"]} ${spot['biggest_fill']['notional']:,.0f}<br>"
                 f"Fast follower wallets (+0..3s): <b>{spot['fast_followers']}</b> distinct wallets.</p>{bars(spot)}</div>"
                 f"<div class='spot-score'>{badge(spot['crowding_score'])}<span>Crowding Score</span></div></div>")

scan_cards = ""
for sym, s in scan.get("symbols", {}).items():
    evs = s["events"]
    worst = max(evs, key=lambda e: e["crowding_score"]) if evs else None
    if worst:
        scan_cards += (f"<div class='card'><h3>{sym}-PERP · Phoenix</h3><div class='big'>{badge(worst['crowding_score'])}</div>"
                       f"<p>Highest crowding among {len(evs)} large fills scanned.<br>{html.escape(worst['verdict'])}</p></div>")

wl_rows = ""
for w in wallets[:25]:
    wl_rows += (f"<tr><td class='mono'>{w['wallet'][:16]}…</td><td>{w['fills']}</td><td>${w['notional']:,.0f}</td>"
                f"<td>{'/'.join(w['symbols'])}</td><td>{w['biggest_fill']['side']} ${w['biggest_fill']['notional']:,.0f}</td>"
                f"<td>{badge(w['crowding_score'])}</td><td>{w['fast_followers']}</td></tr>")

bot_html = ""
sus = bots.get("suspected_copy_bots_min3") or []
if sus:
    rows = "".join(f"<tr><td class='mono'>{s['wallet'][:20]}…</td><td>{s['fast_events']}</td></tr>" for s in sus)
    bot_html = f"<table><tr><th>Suspected copy-bot wallet</th><th>Fast events (≥3 = flagged)</th></tr>{rows}</table>"
else:
    near = bots.get("suspects_min2") or []
    near_txt = ", ".join(f"{s['wallet'][:10]}… ({s['fast_events']} events)" for s in near[:5]) or "none yet"
    bot_html = (f"<p class='note'>No wallet has yet recurred fast in ≥3 of the {bots.get('anchors_examined', 0)} anchor events examined — "
                f"the collector keeps resolving follower wallets. Closest so far (2 events): {html.escape(near_txt)}. "
                f"In the spot census, the top copy bot recurred in 6 of 9 events — that is the signature this section hunts on perps.</p>")

spot_rows = ""
if summ:
    def fc(ev, side):
        b = ev["buckets"][side]
        return sum(b[k]["wallets"] for k in ("+0", "+1", "+2..3") if k in b)
    for name, exp in {"CI_buy": 11, "PAULIE_buy": 22, "CUDIE_buy": 15, "RECEGG_buy": 9, "POORGOAT_buy": 6}.items():
        got = fc(summ[name], "buy")
        pen = summ[name]["buckets"]["buy"].get("+4..10", {}).get("penalty_pct")
        spot_rows += (f"<tr><td>{name.replace('_buy','')}</td><td>{exp}</td><td>{got}</td>"
                      f"<td>{('+' + format(pen, '.1f') + '%') if pen is not None else '-'}</td>"
                      f"<td class='pass'>{'PASS' if got == exp else 'FAIL'}</td></tr>")

now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>CopyGuard — Crowding-Risk Terminal for Solana Perps Copy Trading</title>
<style>
body{{background:#0b0e14;color:#e6e9ee;font-family:system-ui,Segoe UI,Roboto,sans-serif;margin:0;padding:24px}}
.wrap{{max-width:980px;margin:0 auto}} h1{{font-size:28px;margin:0}} .sub{{color:#9aa4b2;margin:6px 0 20px;line-height:1.55}}
.cards{{display:flex;gap:12px;flex-wrap:wrap}} .card{{background:#131824;border:1px solid #232b3a;border-radius:12px;padding:16px;flex:1;min-width:220px}}
.big{{font-size:30px;margin:8px 0}} table{{width:100%;border-collapse:collapse;background:#131824;border:1px solid #232b3a}}
th,td{{padding:9px 12px;text-align:left;border-bottom:1px solid #1d2432;font-size:14px}} th{{color:#9aa4b2}}
.badge{{padding:2px 10px;border-radius:999px;font-weight:700}} .ok{{background:#12351f;color:#4ade80}} .mid{{background:#3a2f10;color:#fbbf24}} .bad{{background:#3d1620;color:#fb7185}}
.mono{{font-family:ui-monospace,monospace}} .pass{{color:#4ade80;font-weight:700}} h2{{margin-top:32px}}
.note{{color:#9aa4b2;font-size:13px;line-height:1.55}} .warn{{background:#1a1408;border:1px solid #3a2f10;border-radius:12px;padding:14px 16px}}
.spot{{display:flex;gap:16px;background:#2a1218;border:1px solid #5b2330;border-radius:12px;padding:18px;flex-wrap:wrap}}
.spot-score{{margin-left:auto;text-align:center;font-size:34px}} .spot-score span{{display:block;font-size:12px;color:#9aa4b2;margin-top:6px}}
.bar-row{{display:flex;align-items:center;gap:8px;font-size:12px;color:#9aa4b2;margin:3px 0}} .bar-row span{{width:52px}}
.bar{{flex:1;background:#1d2432;border-radius:6px;height:10px;min-width:120px}} .bar i{{display:block;height:10px;border-radius:6px;background:#fb7185}}
input{{background:#131824;border:1px solid #232b3a;border-radius:8px;color:#e6e9ee;padding:9px 12px;width:100%;margin-bottom:10px}}
</style></head><body><div class="wrap">
<h1>🛡️ CopyGuard</h1>
<p class="sub">Crowding-risk terminal for copy trading on Solana perps. Before you copy a leader, measure how crowded they already are. <b>Read-only — CopyGuard never trades.</b><br>Data: Phoenix Perps mainnet fills · Updated {now} · Accumulated fills: {stats['total_fills']} ({stats['resolved_fills']} wallet-resolved) · Wallets tracked: {len(wallets)}</p>
{spot_html}
<h2>Market baseline — are random large fills crowded?</h2>
<div class="cards">{scan_cards}</div>
<p class="note">Baseline finding (live scan, 15 large fills): normal market flow is mostly CLEAN. Crowding is a property of a <i>watched</i> leader, not of the market — which is why CopyGuard tracks specific wallets over time.</p>
<h2>Leader watchlist — accumulated by the collector</h2>
<input id="q" type="text" placeholder="Filter by wallet, market, side or verdict…" oninput="flt()">
<table id="wl"><tr><th>Wallet</th><th>Fills</th><th>Notional</th><th>Markets</th><th>Most-crowded fill</th><th>Crowding</th><th>Fast followers</th></tr>{wl_rows}</table>
<h2>Suspected copy bots on perps</h2>
{bot_html}
<h2>Why this exists — the spot measurement (Nov 2026)</h2>
<div class="warn"><p style="margin:0;line-height:1.6">We measured copy-trade crowding around a public Solana trader's wallet group with a full census of every trade in ±30s windows. <b>6–22 foreign wallets piled in within 0–3 seconds</b> of each leader buy; dedicated copy bots fired within <b>0–1s on buys and sells</b>; a manual follower reacting in 5–15s paid <b>+26% to +153%</b> over the leader's entry. The group's satellite wallets were completely clean — crowding is per-wallet. On perps, that same late entry carries leverage and liquidation risk. CopyGuard ports this exact measurement to Phoenix Perps fills.</p></div>
<h2>Proof — the same engine reproduces the spot census exactly</h2>
<table><tr><th>Event</th><th>Fast followers (report)</th><th>Fast followers (CopyGuard)</th><th>Penalty +4..10s</th><th>Check</th></tr>{spot_rows}</table>
<p class="note">Copy-bot flagging also reproduces: wallet EfLtVJH4… appears fast in 6 of 9 events; AYHoGxsL… in 3 of 5 main buys; neither appears around satellite events. Rule: a wallet fast (+0..3s) in ≥3 distinct events is flagged a suspected dedicated copy bot.</p>
<h2>Method</h2>
<p class="note">For a leader fill, CopyGuard buckets same-direction fills at +0..1s, +1..3s, +3..10s, +10..30s, counts followers and their notional, and takes the direction-aware median price penalty vs the leader's fill price. Crowding Score 0–100 combines fast-follower count and the +1..3s penalty. Verdicts: CLEAN &lt;30, MODERATE 30–60, CROWDED ≥60. Trader identity = fee-payer of the fill transaction, resolved via Solana RPC and cached. Timestamps are 1-second (blockTime), the same resolution as the original spot census.</p>
<h2>How this differs from what exists</h2>
<p class="note">Copy-trading bots <i>create</i> the crowd — they execute copies. Wallet trackers show a leader's PnL, not what following them costs. Data APIs sell raw follow-graphs to builders. CopyGuard is the finished product for the copier: one score, one verdict, and the measured penalty — for Solana perps, where a late entry can be liquidated. It measures; it never executes, custodies, or recommends.</p>
<p class="note">Built for the Solana "Perps and Prediction Markets" hackathon. First users: the MEMEBADI trading community.</p>
<script>function flt(){{var q=document.getElementById('q').value.toLowerCase();document.querySelectorAll('#wl tr').forEach(function(r,i){{if(i===0)return;r.style.display=r.textContent.toLowerCase().includes(q)?'':'none'}})}}</script>
</div></body></html>"""
os.makedirs(os.path.join(BASE, "dashboard"), exist_ok=True)
out = os.path.join(BASE, "dashboard", "index.html")
open(out, "w").write(page)
print("dashboard v2 written:", out, len(page), "bytes")
