# 仓位计算器（手数计算器）

[English](README.md) · **简体中文**

**同样是 1 手 NAS100，在 FTMO 每点 1 美元，在 [IG 的 MetaTrader 5](https://www.ig.com/ae/help-and-support/articles/759967-what-are-ig-s-indices-mt5-product-details) 上每点 100 美元（数字来自两家公司自己的页面，2026 年 12 月）。合约大小搞错，手数也会跟着错。**

我们把同一笔黄金交易（账户 10,000 美元，单笔风险 1%，50 点止损，1 手 = 100 盎司）输进 10 个按点数（pip）填止损的手数计算器：4 个算出 0.20 手，6 个算出 2.00 手。这个计算器直接填入场价和止损价，不用猜 1 个点是多少。网页版只有一个 HTML 文件，双击即可使用，无需安装；另有 Python 版，可以在自己的代码里调用。

> 例如：账户 10,000 美元，单笔风险 1%，在 3600 买入黄金（1 手 = 100 盎司），止损 3588 → **0.08 手**（按 0.01 手数步长向下取整前 0.083），触发止损时亏损 96.00 美元。

[**下载计算器**](https://github.com/FibAlgo/position-size-calculator/releases/latest/download/position-size-calculator.html)，双击即可打开；也可以使用[在线版](https://fibalgo.com/zh/tools/position-size-calculator?utm_source=github&utm_medium=referral&utm_campaign=position-size-calculator&utm_content=readme-zh)（仅限美元账户）。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/page-zh-dark.png">
  <img src="images/page-zh.png" width="720" alt="计算器界面：黄金，账户余额 10,000 美元，单笔风险 1%，入场价 3600，止损价 3588。结果为 0.083 手，触发止损时亏损 99.60 美元。">
</picture>

同样的账户、同样的 1%，五个品种的结果：

| 品种 | 入场价 | 止损价 | 手数 | 触发止损时的亏损 |
|---|---:|---:|---:|---:|
| XAUUSD（黄金） | 3600.00 | 3588.00 | **0.083** | $99.60 |
| EURUSD | 1.0700 | 1.0670 | **0.333** | $99.90 |
| USDJPY | 150.00 | 149.60 | **0.374** | $100.00 |
| BTCUSD（比特币） | 47000 | 45300 | **0.0588** | $99.96 |
| NAS100（纳斯达克100） | 27500 | 27440 | **1.6666** | $100.00 |

## 怎么算

```text
手数 = 风险金额 ÷（止损距离 × 合约大小）
```

止损距离是入场价与止损价之差；合约大小是 1 手包含的数量，例如黄金为 100 盎司。

黄金的例子：`100 ÷ (12 × 100) = 0.0833`，只舍不入，得 0.083。

亏损要换算成账户货币：

- **黄金和 EURUSD，美元账户**：亏损本来就以美元计。
- **USDJPY，美元账户**：亏损以日元计，所以先按止损价把 100 美元的风险折算成日元：`100 × 149.6 ÷ (0.4 × 100000) = 0.374`。
- **EURGBP，美元账户**：亏损以英镑计，需要您填写 GBPUSD 的当前价格。例如止损距离 0.003、GBPUSD 为 1.34：`100 ÷ (0.003 × 100000 × 1.34) = 0.2487`，只舍不入，得 0.248。

手数只舍不入：不到 1 手时保留到 0.001 手，1 手及以上保留到 0.01 手。如果合约大小是 1（例如 1 手 = 1 枚比特币，或 1 手 NAS100 = 每点 1 美元），不到 10 手时保留到 0.0001 手，10 手及以上保留到 0.01 手。结果下方还会列出按经纪商手数步长计算的数值。

### 为什么不用普通的浮点数

因为可能少算一个步长。EURUSD 入场价 1.07、止损价 1.069、风险 5 美元，正好是 0.05 手。而在浮点数里，`1.07 - 1.069` 等于 `0.001000000000000112`，舍去尾数后就成了 0.04 手。我们用常见的余额、风险比例、入场价和止损距离组合出 2,520 个 EURUSD 交易计划，其中大多数的结果正好是 0.01 手的整数倍，浮点数正是在这种情况下出错：有 1,272 个少算了 0.01 手。因此这个计算器改用整数（BigInt）和分数计算。[统计过程见测试代码](tests/test_position_size.py)。

## 各家的 1 手并不相同

同样是 1 手 NAS100，指数每变动 1 点（即价格变动 1.00），有的公司盈亏 1 美元，有的盈亏 100 美元。下表来自各公司官网，2026 年 12 月查阅。没有列出的公司，是我们没有查到数据：

| 品种 | 本计算器的 1 手 | 其他公司的合约大小 |
|---|---|---|
| XAUUSD（黄金） | 100 盎司：TMGM、BlackBull | 未发现 |
| XAGUSD（白银） | 5,000 盎司：FTMO、Capital.com、RoboMarkets、IG、BlackBull | 1,000 盎司：TMGM |
| USOIL（WTI 原油） | 1,000 桶：Capital.com、RoboMarkets、IG | 100 桶：FTMO、TMGM、BlackBull |
| BTCUSD（比特币） | 1 枚：FTMO、Pepperstone、Capital.com、TMGM、IG、BlackBull | 未发现 |
| NAS100（纳斯达克100） | 每点 1 美元：FTMO、Pepperstone、Capital.com、RoboMarkets、BlackBull | 每点 10 美元：TMGM<br>每点 100 美元：[IG](https://www.ig.com/ae/help-and-support/articles/759967-what-are-ig-s-indices-mt5-product-details) |
| US30（道琼斯） | 每点 1 美元：FTMO、Pepperstone、Capital.com、RoboMarkets、BlackBull | 每点 10 美元：TMGM、IG |
| 外汇货币对 | 100,000 单位基础货币（货币对中的前一个） | 未作比较 |

IG 和 Capital.com 的数据是它们 MetaTrader 5 账户的合约。

**下单前请核对。** 在 MetaTrader 5 的“市场报价”窗口（Ctrl+M）里右键点击品种，选择“规格”，查看“合约大小”。如果不一样，任选一种方法：在网页上修改“1手”一栏，网页会为这个品种记住您填的数字；在命令行里加上 `--contract`；或者修改 [`contracts.json`](contracts.json)。只有修改 `contracts.json` 后，才需要运行 `python3 update_page.py` 来更新网页。

## Python

把 `position_size.py` 和 `contracts.json` 放在同一个文件夹里。需要 Python 3.10 或更高版本，不需要第三方库。在 Windows 上如果 `python3` 无法运行，请改用 `python`。

```text
$ python3 position_size.py XAUUSD --balance 10000 --risk 1 --entry 3600 --stop 3588 --target 3630
XAUUSD long, 1 lot = 100 oz

Size                  0.083 lots (8.3 oz)
Loss at the stop      99.60 USD of the 100.00 USD you allow
Profit at the target  249.00 USD, reward : risk 2.5
In steps of 0.01      0.08 lots, loss 96.00 USD, profit 240.00 USD

Spread, fees and slippage are not included. Compare the contract size with your platform.
```

输出为英文。第一行是方向和合约大小，下面依次是：手数、触发止损时的亏损、到达止盈价时的盈利和风险回报比、按 0.01 手步长的结果。

在自己的代码里使用：

```python
from position_size import position_size

plan = position_size("USDJPY", balance=10_000, risk=1, entry=150, stop=149.6)
plan.lots  # Decimal('0.374')
plan.loss  # Decimal('100')

# 黄金，欧元账户，手数步长 0.01
position_size("XAUUSD", account="EUR", convert={"EURUSD": 1.08}, balance=10_000, risk=1, entry=3600, stop=3588, step=0.01)

# contracts.json 里没有的品种：写明 1 手是多少，以及报价货币
position_size("GER40", contract=1, quote="EUR", convert={"EURUSD": 1.07}, balance=10_000, risk=1, entry=24000, stop=23900)
```

这些参数在命令行里也都能用（见 `--help`），加上 `--json` 则输出 JSON。

## 没有考虑的因素

- 点差、手续费、隔夜利息和滑点。行情跳空时，实际亏损可能大于计划。
- 保证金是否足够，以及经纪商允许的最小和最大手数。
- 在 MetaTrader 里按“tick value”（最小变动价值）而不是合约大小计算盈亏的品种，例如许多期货。
- 当前行情。计算器不会获取报价，价格需要您自己填写。

下载的网页文件不会发送任何数据：文件里的 Content-Security-Policy 禁止页面发起网络请求。您上次填写的内容只保存在您自己的浏览器里。在线版是我们网站上的另一个页面，以网站的隐私政策为准。

## 测试

```text
python3 -m unittest discover tests
node --test tests/test_page.mjs
```

网页和 Python 文件使用同样的 34 个用例和同样的 3,000 个随机交易计划，每个结果都必须一致。另外 3,000 个计划用来验证：亏损不超过设定的风险，而再加一个步长就会超过。

仅供计算，不构成投资建议。发现数字有误，欢迎提 Issue，中文、英文都可以。[MIT 许可证](LICENSE)。

---

FibAlgo 的其他开源项目：[自营交易公司考核模拟器](https://github.com/FibAlgo/prop-firm-simulator/blob/main/README.zh-CN.md) · [40 个期货市场的 COT 指数](https://github.com/FibAlgo/cot-index/blob/main/README.zh-CN.md) · [技术分析 vs 抛硬币](https://github.com/FibAlgo/technical-analysis-vs-coin-flip/blob/main/README.zh-CN.md)

注册[免费的 FibAlgo 账号](https://fibalgo.com/zh/signup?plan=basic&utm_source=github&utm_medium=referral&utm_campaign=position-size-calculator&utm_content=readme-zh-signup)，即可使用 [35 个免费的 TradingView 指标](https://fibalgo.com/zh/library?utm_source=github&utm_medium=referral&utm_campaign=position-size-calculator&utm_content=readme-zh)（订单块、公允价值缺口、流动性、威科夫等）。
