#!/usr/bin/env python3
"""
CopyGuard alert formatter (Day 4 prep): turns a wallet_stats entry into one
Telegram-ready message in the MEMEBADI house style — short, numbers first,
no buy recommendation, decision stays with the trader.
Sending is a separate, user-approved step (helper: tg.py / @badidogbot);
this module only formats. Run: python3 src/alert.py [score_threshold]
"""
import json, os, sys
BASE = os.path.join(os.path.dirname(__file__), "..")

def format_alert(w):
    score = w["crowding_score"]
    level = "🔴 CROWDED" if score >= 60 else "🟡 MODERATE"
    return (
        f"🛡️ CopyGuard — {level} leader on Phoenix Perps\n"
        f"Wallet: <code>{w['wallet']}</code>\n"
        f"Crowding Score: {score:.0f}/100 · Fast followers (+0..3s): {w['fast_followers']}\n"
        f"Activity: {w['fills']} fills · ${w['notional']:,.0f} notional · "
        f"most-crowded fill {w['biggest_fill']['side']} ${w['biggest_fill']['notional']:,.0f}\n"
        f"Verdict: {w['verdict']}\n"
        f"Copying this wallet means entering after the swarm — on perps, "
        f"that late entry carries leverage and liquidation risk. "
        f"Read-only signal, not a buy/sell recommendation."
    )

def main():
    threshold = float(sys.argv[1]) if len(sys.argv) > 1 else 30
    stats = json.load(open(os.path.join(BASE, "data", "wallet_stats.json")))
    hits = [w for w in stats["wallets"] if w["crowding_score"] >= threshold]
    hits.sort(key=lambda x: -x["crowding_score"])
    out = []
    for w in hits:
        out.append(format_alert(w))
    os.makedirs(os.path.join(BASE, "docs"), exist_ok=True)
    open(os.path.join(BASE, "docs", "sample-alerts.md"), "w").write(
        "\n\n---\n\n".join(out) or "No wallets above threshold yet.\n")
    print(f"{len(hits)} alerts at threshold >= {threshold:.0f}")
    for a in out:
        print("\n" + a)

if __name__ == "__main__":
    main()
