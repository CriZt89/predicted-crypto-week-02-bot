import bot

def pts(prices):
    return [{"price": str(p)} for p in prices]

# momentum: flat series -> 0, rising last day -> positive
assert abs(bot.momentum(pts([100.0] * 30))) < 1e-9
rising = [100.0] * 6 + [100.0 + i for i in range(24)]
assert bot.momentum(pts(rising)) > 0
assert bot.momentum(pts([100.0] * 10)) is None

# decide: buy positive momentum not held, sell negative held
buys, sells = bot.decide(
    {"BTC-USD": 0.05, "ETH-USD": -0.03, "SOL-USD": 0.001},
    {"ETH-USD": 1.0})
assert buys == ["BTC-USD"], buys
assert sells == ["ETH-USD"], sells

# tag format
state = {"commit8": "abcd1234", "n": 0}
assert bot.next_tag(state) == "mf1.abcd1234.1"
assert bot.next_tag(state) == "mf1.abcd1234.2"
# risk report: exposure, concentration flag, stale holding flag
risk = bot.risk_report(100000.0,
                       {"BTC-USD": 20000.0, "ETH-USD": 30000.0},
                       {"BTC-USD": 0.04, "ETH-USD": -0.01})
assert risk["exposure"] == 0.5, risk
assert risk["cash_buffer"] == 0.5, risk
assert risk["max_weight"] == 0.3, risk
assert risk["overweight"] == ["ETH-USD"], risk
assert risk["stale"] == ["ETH-USD"], risk
empty = bot.risk_report(100000.0, {}, {})
assert empty["exposure"] == 0.0 and empty["overweight"] == [], empty
# http retry: IncompleteRead on first attempt, success on second
import http.client as _hc, io, json as _json
_calls = {"n": 0}
class _Resp:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return _json.dumps({"ok": True}).encode()
def _fake_urlopen(req, data=None, timeout=None):
    _calls["n"] += 1
    if _calls["n"] == 1:
        raise _hc.IncompleteRead(b"partial")
    return _Resp()
_orig_urlopen, _orig_sleep = bot.urllib.request.urlopen, bot.time.sleep
bot.urllib.request.urlopen = _fake_urlopen
bot.time.sleep = lambda s: None
try:
    assert bot.http("GET", "/v1/account", "k") == {"ok": True}
    assert _calls["n"] == 2, _calls
finally:
    bot.urllib.request.urlopen, bot.time.sleep = _orig_urlopen, _orig_sleep
print("all tests passed")
