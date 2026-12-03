#!/usr/bin/env python3
"""
Validation gate: run CopyGuard scoring/flagging over the pr6spr spot census
summaries (27 Nov 2026) and compare against REPORT.md published values.
Expected fast (+0..+3s) buyer wallets per main buy event:
CI 11, PAULIE 22, CUDIE 15, RECEGG 9, POORGOAT 6.
Expected bot flags: EfLtVJH4... in 6 of 9 events; AYHoGxsL... in 3 of 5 main buys.
Satellite events must NOT flag those bots in fast buckets.
"""
import json, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from engine import flag_copy_bots

SUM = "/home/hatch/workspace/pr6spr-wallets/crowding/evidence/summaries.json"
EXPECTED_FAST = {"CI_buy": 11, "PAULIE_buy": 22, "CUDIE_buy": 15, "RECEGG_buy": 9, "POORGOAT_buy": 6}
BOT1 = "EfLtVJH4peDWN62Lionv7vK2XxCqWyL6E3qr5nH4W6xu"
BOT2 = "AYHoGxsLVQaJobtGGxa8sRYQtfnj79t8eB6XdLRr6CFG"

def fast_wallets(ev, side):
    b = ev["buckets"][side]
    ws = set()
    for k in ("+0", "+1", "+2..3"):
        if k in b:
            ws.update(b[k].get("wallet_list", []))
    return ws

def main():
    d = json.load(open(SUM))
    ok = True
    print("== fast-follower counts (main buy events) ==")
    for name, exp in EXPECTED_FAST.items():
        got = len(fast_wallets(d[name], d[name]["anchor_side"]))
        status = "PASS" if got == exp else "FAIL"
        ok &= got == exp
        print(f"  {name:14s} expected {exp:3d}  got {got:3d}  {status}")
    print("== copy-bot flagging across all 9 events (anchor side, +0..3s) ==")
    per_event = [fast_wallets(ev, ev["anchor_side"]) for ev in d.values()]
    flags = {f["wallet"]: f["fast_events"] for f in flag_copy_bots(per_event, min_events=3)}
    for bot, exp in ((BOT1, 6), (BOT2, 3)):
        got = flags.get(bot, 0)
        status = "PASS" if got == exp else "CHECK"
        if bot == BOT1:
            ok &= got == exp
        print(f"  {bot[:12]}... expected {exp}  got {got}  {status}")
    print("== satellite cleanliness ==")
    for name in ("CUDIE_satadd", "PAULIE_scalp_sat"):
        ws = fast_wallets(d[name], "buy")
        clean = BOT1 not in ws and BOT2 not in ws
        ok &= clean
        print(f"  {name:18s} bots absent from fast buckets: {clean}  {'PASS' if clean else 'FAIL'}")
    print("\nVALIDATION:", "ALL PASS" if ok else "MISMATCH - investigate")
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
