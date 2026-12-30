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
print("all tests passed")
