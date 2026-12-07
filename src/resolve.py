#!/usr/bin/env python3
"""Wallet resolver v2: curl-based (proxy-safe), endpoint rotation, largest-first.
Fee-payer = accountKeys[0] of the fill transaction. Cached on disk."""
import json, os, subprocess, time

ENDPOINTS = ["https://api.mainnet-beta.solana.com",
             "https://solana-rpc.publicnode.com",
             "https://rpc.ankr.com/solana"]
CACHE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "wallet_cache.json")

def load_cache():
    try: return json.load(open(CACHE_PATH))
    except Exception: return {}

def save_cache(c): json.dump(c, open(CACHE_PATH, "w"), indent=1)

def resolve_one(sig, cache, ep_offset=0):
    if sig in cache and cache[sig]:
        return cache[sig]
    payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "getTransaction",
                          "params": [sig, {"encoding": "jsonParsed",
                                           "maxSupportedTransactionVersion": 0}]})
    for i in range(len(ENDPOINTS)):
        ep = ENDPOINTS[(ep_offset + i) % len(ENDPOINTS)]
        try:
            out = subprocess.run(["curl", "-s", "-m", "25", "-X", "POST", ep,
                                  "-H", "Content-Type: application/json", "-d", payload],
                                 capture_output=True, text=True, timeout=40)
            d = json.loads(out.stdout)
            keys = (d.get("result") or {}).get("transaction", {}).get("message", {}).get("accountKeys", [])
            if keys:
                k = keys[0]
                w = k.get("pubkey") if isinstance(k, dict) else k
                cache[sig] = w
                return w
        except Exception:
            pass
        time.sleep(0.4)
    return cache.get(sig)

HELIUS_HELPER = os.path.expanduser(
    "~/workspace/custom-connectors/custom.helius/bin/helius_resolve.py")

def _helius_batch(sigs):
    """Batch-resolve via Helius (key lives in the vault, never here)."""
    out = {}
    for i in range(0, len(sigs), 50):
        chunk = sigs[i:i + 50]
        try:
            r = subprocess.run(["python3", HELIUS_HELPER] + chunk,
                               capture_output=True, text=True, timeout=90)
            out.update(json.loads(r.stdout))
        except Exception:
            pass
    return out

def resolve_many(fills, cache, limit=20):
    """fills sorted by caller priority; returns count newly resolved."""
    if os.environ.get("CG_USE_HELIUS") == "1":
        todo = [f for f in fills[:limit] if not cache.get(f["id"])]
        if todo:
            res = _helius_batch([f["id"] for f in todo])
            n = 0
            for f in todo:
                w = res.get(f["id"])
                if w:
                    cache[f["id"]] = w
                    f["wallet"] = w
                    n += 1
            if n:
                return n
            # Helius ran but resolved nothing (e.g. transient outage):
            # do NOT fall through to the public endpoints — that loop is
            # up to 300 sequential RPC calls (~76s worst case each) and
            # hangs the whole collector past its 900s window, losing the
            # freshly fetched fills too. Retry next run instead (15 min).
            return 0
        # fall through to public endpoints for anything Helius missed
    n = 0
    for i, f in enumerate(fills[:limit]):
        before = cache.get(f["id"])
        w = resolve_one(f["id"], cache, ep_offset=i)
        if w and not before:
            n += 1
        if w:
            f["wallet"] = w
        time.sleep(0.25)
    return n
