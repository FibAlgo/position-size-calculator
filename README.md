# Position size calculator

**English** · [简体中文](README.zh-CN.md)

**1 lot of NAS100 is $1 a point at FTMO and $100 a point on [IG’s MetaTrader 5](https://www.ig.com/ae/help-and-support/articles/759967-what-are-ig-s-indices-mt5-product-details) (from the companies’ own pages, December 2026). Get that wrong and your lot size is wrong too.**

We typed the same gold trade ($10,000 account, 1% risk, 50-pip stop, 1 lot = 100 oz) into 10 lot size calculators that ask for pips: 4 said 0.20 lots, 6 said 2.00. This one asks for entry and stop prices, so there is no pip size to get wrong. One HTML file for your browser, nothing to install, plus a Python version for your own code.

> **Example:** $10,000 account, 1% risk, gold (1 lot = 100 oz) bought at 3600, stop at 3588 → **0.08 lots** (0.083 before rounding down to steps of 0.01). The stop would cost $96.00.

[**Download the calculator**](https://github.com/FibAlgo/position-size-calculator/releases/latest/download/position-size-calculator.html) and open it with a double click, or use the [online version](https://fibalgo.com/tools/position-size-calculator?utm_source=github&utm_medium=referral&utm_campaign=position-size-calculator&utm_content=readme) for accounts in USD.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/page-dark.png">
  <img src="images/page.png" width="720" alt="The calculator: gold, a balance of 10,000 dollars, 1% risk, entry 3600, stop 3588. Result 0.083 lots, loss at the stop 99.60 dollars.">
</picture>

The same account and the same 1% on five markets:

| Symbol | Entry | Stop | Lots | Loss at the stop |
|---|---:|---:|---:|---:|
| XAUUSD | 3600.00 | 3588.00 | **0.083** | $99.60 |
| EURUSD | 1.0700 | 1.0670 | **0.333** | $99.90 |
| USDJPY | 150.00 | 149.60 | **0.374** | $100.00 |
| BTCUSD | 47000 | 45300 | **0.0588** | $99.96 |
| NAS100 | 27500 | 27440 | **1.6666** | $100.00 |

## How is it calculated?

```text
lots = risk ÷ (distance from entry to stop × units in 1 lot)
```

For the gold example that is `100 ÷ (12 × 100) = 0.0833`, rounded down to 0.083.

The loss has to be in the currency of your account:

- **Gold and EURUSD, account in USD:** it already is.
- **USDJPY, account in USD:** the loss is in yen, and the stop price turns it into dollars: `100 × 149.6 ÷ (0.4 × 100000) = 0.374`.
- **EURGBP, account in USD:** the loss is in pounds. The calculator asks for the price of GBPUSD. With a stop 0.003 away and GBPUSD at 1.34 it is `100 ÷ (0.003 × 100000 × 1.34) = 0.2487`, rounded down to 0.248.

The size is always rounded down: to 0.001 lots, and from 1 lot on to 0.01. Where the contract size is 1, such as 1 BTC or $1 a point of NAS100, it is 0.0001 lots, and from 10 lots on 0.01. Below it stands the size in the steps of your broker.

### Why not ordinary floats?

They can lose a step. $5 of risk on EURUSD with entry 1.07 and stop 1.069 is exactly 0.05 lots. In floating point, `1.07 - 1.069` is `0.001000000000000112`, so rounding down gives 0.04 lots. We tried 2,520 EURUSD plans with common balances, risks, prices and stops. Most of their answers fall exactly on a step of 0.01 lot, and there floats go wrong: 1,272 plans came out 0.01 lot too small. This calculator uses whole numbers (BigInt) and fractions instead. [The count is in the tests.](tests/test_position_size.py)

## 1 lot is not the same everywhere

1 lot of NAS100 is $1 a point at one company and $100 a point at another. This is from the companies' own pages, read in December 2026. Where a company is missing, we have no figure:

| Symbol | 1 lot in this calculator | Other sizes |
|---|---|---|
| XAUUSD | 100 oz: TMGM, BlackBull | none found |
| XAGUSD | 5,000 oz: FTMO, Capital.com, RoboMarkets, IG, BlackBull | 1,000 oz: TMGM |
| USOIL | 1,000 barrels: Capital.com, RoboMarkets, IG | 100 barrels: FTMO, TMGM, BlackBull |
| BTCUSD | 1 BTC: FTMO, Pepperstone, Capital.com, TMGM, IG, BlackBull | none found |
| NAS100 | $1 a point: FTMO, Pepperstone, Capital.com, RoboMarkets, BlackBull | $10 a point: TMGM<br>$100 a point: [IG](https://www.ig.com/ae/help-and-support/articles/759967-what-are-ig-s-indices-mt5-product-details) |
| US30 | $1 a point: FTMO, Pepperstone, Capital.com, RoboMarkets, BlackBull | $10 a point: TMGM, IG |
| Forex pairs | 100,000 units of the first currency | we did not compare |

For IG and Capital.com these are their MetaTrader 5 contracts.

**Check yours before you trade.** In MetaTrader 5, right-click the symbol in Market Watch, then Specification, Contract size. If it differs, change the box “1 lot” on the page (it remembers your number for that symbol), add `--contract` on the command line, or edit [`contracts.json`](contracts.json). After an edit, `python3 update_page.py` brings it into the page.

## Python

Put `position_size.py` and `contracts.json` in the same folder. Python 3.10 or newer, no packages. On Windows, write `python` if `python3` is not found.

```text
$ python3 position_size.py XAUUSD --balance 10000 --risk 1 --entry 3600 --stop 3588 --target 3630
XAUUSD long, 1 lot = 100 oz

Size                  0.083 lots (8.3 oz)
Loss at the stop      99.60 USD of the 100.00 USD you allow
Profit at the target  249.00 USD, reward : risk 2.5
In steps of 0.01      0.08 lots, loss 96.00 USD, profit 240.00 USD

Spread, fees and slippage are not included. Compare the contract size with your platform.
```

In your own code:

```python
from position_size import position_size

plan = position_size("USDJPY", balance=10_000, risk=1, entry=150, stop=149.6)
plan.lots  # Decimal('0.374')
plan.loss  # Decimal('100')

# Gold, an account in euros, steps of 0.01 lot
position_size("XAUUSD", account="EUR", convert={"EURUSD": 1.08}, balance=10_000, risk=1, entry=3600, stop=3588, step=0.01)

# A symbol that is not in contracts.json: say what 1 lot is and in which currency the price is
position_size("GER40", contract=1, quote="EUR", convert={"EURUSD": 1.07}, balance=10_000, risk=1, entry=24000, stop=23900)
```

Every option also works on the command line (`--help`), and `--json` prints JSON.

## What it does not know

- Spread, commission, swap and slippage. After a gap the real loss can be larger than planned.
- Whether your margin is enough, and the smallest and largest size your broker accepts.
- Symbols that MetaTrader calculates by tick value instead of contract size, such as many futures.
- The current price. You enter the prices yourself.

The downloaded page sends nothing: its Content-Security-Policy blocks every request. Your last entries are kept only in your own browser. The online version is another page, on our website, with its own privacy policy.

## Tests

```text
python3 -m unittest discover tests
node --test tests/test_page.mjs
```

The page and the Python file get the same 34 cases and the same 3,000 random plans, and every answer has to match. For 3,000 more plans the loss has to stay within the risk, and one step more has to pass it.

This is a calculation, not investment advice. Found a wrong number? Please open an issue. [MIT license](LICENSE).

---

More open code from FibAlgo: [prop firm challenge simulator](https://github.com/FibAlgo/prop-firm-simulator) · [COT index of 40 futures markets](https://github.com/FibAlgo/cot-index) · [technical analysis against a coin flip](https://github.com/FibAlgo/technical-analysis-vs-coin-flip)

[35 free TradingView indicators](https://fibalgo.com/library?utm_source=github&utm_medium=referral&utm_campaign=position-size-calculator&utm_content=readme) (order blocks, fair value gaps, liquidity, Wyckoff) open with a [free FibAlgo account](https://fibalgo.com/signup?plan=basic&utm_source=github&utm_medium=referral&utm_campaign=position-size-calculator&utm_content=readme-signup).
