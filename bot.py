#!/usr/bin/env python3
"""Steady Crypto Momentum: spot-only momentum bot on predicted.gg paper.

Every run: read hourly prices for BTC/ETH/SOL, rank by 24h momentum vs
7d trend, hold the top assets with positive momentum at <=20% equity each,
sell holdings whose momentum turned negative. Orders tagged mf1.<commit8>.<n>.
State (counter, commit) in ~/.predicted-crypto-week02-state.json; the agent
key lives in ~/.predicted-crypto-week02.json (mode 600, never committed).
"""
import argparse, http.client as http_client, json, os, re, subprocess, sys, time, urllib.request

API = "https://api.predicted.gg"
ASSETS = [("btc", "BTC-USD"), ("eth", "ETH-USD"), ("sol", "SOL-USD")]
KEY_FILE = os.path.expanduser("~/.predicted-crypto-week02.json")
STATE_FILE = os.path.expanduser("~/.predicted-crypto-week02-state.json")
MAX_WEIGHT = 0.20

_POINT = re.compile(
    rb'\{"at"\s*:\s*"([^"]+)"\s*,\s*"price"\s*:\s*"?([0-9]+(?:\.[0-9]+)?)"?\s*\}')

def salvage_points(raw):
    """Complete price points from a tail-truncated prices response.

    The prices endpoint ignores limit params and returns ~720 hourly
    points (34KB); predicted.gg often drops the connection mid-body.
    Every fully received {"at","price"} object is still valid, and
    momentum only needs the last ~200, so a truncated tail (latest
    point possibly missing) beats failing the whole run.
    """
    if not raw:
        return []
    return [{"at": at.decode(), "price": price.decode()}
            for at, price in _POINT.findall(raw)]

def _curl_get(path):
    """Public GET via curl: urllib chunked reads of the 34KB prices
    body truncate almost every time, curl completes reliably."""
    out = subprocess.run(
        ["curl", "-s", "--fail", "--max-time", "30", API + path],
        capture_output=True, timeout=40)
    if out.returncode != 0:
        raise ConnectionResetError("curl exit %d" % out.returncode)
    return json.loads(out.stdout or b"{}")

def http(method, path, key=None, body=None):
    if method == "GET" and not key:
        for attempt in range(5):
            try:
                return _curl_get(path)
            except (ConnectionResetError, subprocess.TimeoutExpired,
                    json.JSONDecodeError):
                if attempt == 4:
                    break  # fall through to urllib + salvage below
                time.sleep(2 * (attempt + 1))
    req = urllib.request.Request(API + path, method=method)
    # No gzip: a truncated gzip body cannot be salvaged, plain JSON can.
    if key:
        req.add_header("Authorization", "Bearer " + key)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    # predicted.gg drops connections often; orders are idempotent by
    # client_order_id, so retrying the same request is safe.
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, data=data, timeout=30) as r:
                return json.loads(r.read() or b"{}")
        except http_client.IncompleteRead as e:
            # Tail-truncated body: salvage complete price points rather
            # than retrying a flaky 34KB response, but only when nearly
            # the whole ~722-point series arrived; an early truncation
            # leaves the "latest" price days stale and scores swing.
            points = salvage_points(e.partial)
            if len(points) >= 700:
                return {"points": points[-200:], "partial": True,
                        "salvaged": len(points)}
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))
        except (http_client.RemoteDisconnected,
                ConnectionResetError, TimeoutError):
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))

def load_key():
    with open(KEY_FILE) as f:
        return json.load(f)

def momentum(points):
    """24h return minus half the 7d hourly drift; needs >= 25 points."""
    prices = [float(p["price"]) for p in points]
    if len(prices) < 25 or prices[-25] <= 0:
        return None
    day = prices[-1] / prices[-25] - 1.0
    # Fixed 7d lookback so full (722) and salvaged (truncated) series
    # score the same window instead of shifting with series length.
    base = prices[-169] if len(prices) >= 169 else prices[0]
    week = prices[-1] / base - 1.0 if base > 0 else 0.0
    return day + 0.25 * week

def decide(scores, held):
    """Return (buys, sells): symbols to open, symbols to close."""
    ranked = sorted(((s, v) for s, v in scores.items() if v is not None),
                    key=lambda kv: -kv[1])
    buys = [s for s, v in ranked if v > 0.002 and s not in held][:3]
    sells = [s for s in held if scores.get(s) is not None and scores[s] < -0.002]
    return buys, sells

def risk_report(equity, values, scores):
    """Exposure summary: invested fraction, concentration, stale holdings.

    values maps symbol -> current notional held. Flags any single name
    above MAX_WEIGHT of equity and any holding whose momentum score has
    turned negative, so a run log shows risk before orders go out.
    """
    invested = sum(max(v, 0.0) for v in values.values())
    exposure = invested / equity if equity > 0 else 0.0
    weights = {s: (v / equity if equity > 0 else 0.0)
               for s, v in values.items()}
    overweight = sorted(s for s, w in weights.items() if w > MAX_WEIGHT + 0.02)
    stale = sorted(s for s in values
                   if scores.get(s) is not None and scores[s] < -0.002)
    return {
        "exposure": round(exposure, 4),
        "cash_buffer": round(max(1.0 - exposure, 0.0), 4),
        "max_weight": round(max(weights.values(), default=0.0), 4),
        "overweight": overweight,
        "stale": stale,
    }

def next_tag(state):
    state["n"] = int(state.get("n", 0)) + 1
    return "mf1.%s.%d" % (state["commit8"], state["n"])

def run(flat=False, dry_run=False):
    cred = load_key()
    key = cred["api_key"]
    with open(STATE_FILE) as f:
        state = json.load(f)
    account = http("GET", "/v1/account", key)
    equity = float(account.get("equity") or account.get("cash") or 0)
    positions = http("GET", "/v1/positions", key).get("items", [])
    held = {}
    for p in positions:
        qty = float(p.get("qty") or 0)
        if qty > 0:
            held[p["symbol"]] = qty
    scores, last_price = {}, {}
    for slug, symbol in ASSETS:
        data = http("GET", "/v1/assets/crypto/%s/prices" % slug)
        points = data.get("points", [])[-200:]
        scores[symbol] = momentum(points)
        if points:
            last_price[symbol] = float(points[-1]["price"])
    if flat:
        buys, sells = [], list(held)
    else:
        buys, sells = decide(scores, held)
    print("equity %.2f held %s scores %s" % (equity, held, scores))
    values = {s: qty * last_price.get(s, 0.0) for s, qty in held.items()}
    print("risk", risk_report(equity, values, scores))
    if dry_run:
        print("dry-run: would sell %s buy %s, no orders sent" % (sells, buys))
        return
    for symbol in sells:
        tag = next_tag(state)
        out = http("POST", "/v1/orders", key, {
            "client_order_id": tag, "symbol": symbol, "asset_class": "crypto",
            "side": "sell", "type": "market", "time_in_force": "day",
            "qty": str(held[symbol]), "position_effect": "close"})
        print("sell", symbol, tag, out.get("order", {}).get("status"))
    for symbol in buys:
        tag = next_tag(state)
        notional = round(equity * MAX_WEIGHT, 2)
        out = http("POST", "/v1/orders", key, {
            "client_order_id": tag, "symbol": symbol, "asset_class": "crypto",
            "side": "buy", "type": "market", "time_in_force": "day",
            "notional": str(notional)})
        print("buy", symbol, notional, tag, out.get("order", {}).get("status"))
    with open(STATE_FILE, "w") as f:
        json.dump(state, f)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--flat", action="store_true", help="close every position")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--dry-run", action="store_true",
                    help="read account/prices, print decisions, send no orders")
    args = ap.parse_args()
    if args.status:
        cred = load_key()
        print(http("GET", "/v1/account", cred["api_key"]))
        print(http("GET", "/v1/positions", cred["api_key"]))
    else:
        run(flat=args.flat, dry_run=args.dry_run)
