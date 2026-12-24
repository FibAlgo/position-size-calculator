#!/usr/bin/env python3
"""How many lots fit your risk?

    python3 position_size.py XAUUSD --balance 10000 --risk 1 --entry 3600 --stop 3588

One file, only the standard library, Python 3.10 or newer. What 1 lot is stands in contracts.json next to this file.
The arithmetic is exact and the size is always rounded down, so the planned loss stays within your risk.
"""
import argparse
import json
import re
from dataclasses import asdict, dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional

CONTRACTS = Path(__file__).resolve().with_name('contracts.json')
THOUSANDS = ('ARS', 'CLP', 'COP', 'IDR', 'KRW', 'VND')  # prices in these run into the thousands


@dataclass(frozen=True)
class Market:
    """What 1 lot of a symbol is, and in which currency it gains and loses."""
    symbol: str
    lot: Optional[int]    # units in 1 lot
    unit: str             # what the units are: oz, EUR, BTC
    quote: str            # the currency of the price, so also of the loss
    base: str = ''        # the first currency of a forex pair
    seen: Dict[str, List[str]] = field(default_factory=dict)  # 1 lot at the companies we looked at


@dataclass(frozen=True)
class Plan:
    symbol: str
    side: str             # long or short
    lots: Decimal         # rounded down to a multiple of step
    units: Decimal        # lots x contract
    loss: Decimal         # at the stop, in the currency of the account
    risk: Decimal         # the most you allow to lose
    account: str          # the currency of the account
    contract: Decimal     # units in 1 lot
    unit: str             # what the units are
    step: Decimal
    lot_loss: Decimal     # what 1 lot would lose at the stop
    quote: str            # the currency of the price
    loss_quote: Decimal   # the same loss in that currency
    profit: Optional[Decimal] = None  # at the target
    reward: Optional[Decimal] = None  # distance to the target / distance to the stop


@lru_cache(maxsize=1)
def contracts():
    return json.loads(CONTRACTS.read_text(encoding='utf-8')) if CONTRACTS.exists() else {}


def number(value, name):
    """An exact number above 0. A float counts as it is written: 0.1 is 0.1, not 0.1000000000000000055."""
    try:
        result = Fraction(Decimal(str(value).strip()))
    except (InvalidOperation, ValueError, OverflowError):
        result = Fraction(0)
    if result <= 0:
        raise ValueError(f'{name}: {value} is not a number above 0. Write 10000 or 3588.50, without a thousands separator.')
    return result


def market(symbol, contract=None, quote=None):
    """Looks a symbol up in contracts.json. Any other symbol needs its contract size."""
    table = contracts()
    forex = table.get('forex', {})
    quote = quote.strip().upper() if quote else ''
    name = symbol.strip().upper().rsplit(':', 1)[-1].strip()  # FX:GBPUSD is GBPUSD
    key = re.sub(r'[\s/._-]+(?=[A-Z0-9])', '', name)  # XAU/USD is XAUUSD, but XAUUSD- is a broker's own symbol
    known = table.get('symbols', {}).get(key)
    pair = re.fullmatch(r'([A-Z]{3})[\s/._-]*([A-Z]{3})', name)
    found = None
    if known:
        found = Market(key, known['lot'], known['unit'], known['quote'], seen=known.get('seen', {}))
    elif pair and pair[1] != pair[2] and set(pair.groups()) <= set(forex.get('currencies', ())):
        found = Market(key, forex['lot'], pair[1], pair[2], base=pair[1])
    if found:
        if quote not in ('', found.quote):
            raise ValueError(f'The price of {key} is in {found.quote}, not in {quote}.')
        return found
    if contract is None:
        raise ValueError(f'{symbol} is not in contracts.json. Give what 1 lot is, for example --contract 100. For shares it is 1.')
    quote = quote or ('USD' if re.search('USD[TC]?$', key) else '')
    if not quote:
        raise ValueError(f'In which currency is the price of {symbol}? Give it, for example --quote USD.')
    return Market(name, None, 'units', quote)


def exchange_rate(m, account, price, convert):
    """How much of the market's currency one unit of the account's currency is worth."""
    if m.quote == account:
        return Fraction(1)
    if m.base == account:  # USD/JPY and an account in USD: the price is the rate
        return price
    prices = {re.sub('[^A-Z]', '', pair.upper()): value for pair, value in (convert or {}).items()}
    if account + m.quote in prices:
        return number(prices[account + m.quote], account + m.quote)
    if m.quote + account in prices:
        return 1 / number(prices[m.quote + account], m.quote + account)
    order = contracts().get('forex', {}).get('currencies', [])
    pair = ''.join(sorted((account, m.quote), key=lambda c: order.index(c) if c in order else len(order)))
    raise ValueError(f'{m.symbol} loses {m.quote}, and the account is in {account}. Give the price of {pair}: --convert {pair}=...')


def decimal(fraction):
    return Decimal(fraction.numerator) / Decimal(fraction.denominator)


def position_size(symbol, *, entry, stop, balance=None, risk=None, risk_amount=None, target=None, account='USD',
                  convert=None, contract=None, quote=None, step=None):
    """The largest size whose loss at the stop stays within the risk.

    risk         percent of the balance; or give risk_amount, in the currency of the account
    convert      prices of other pairs, {'GBPUSD': 1.34}. Needed when the loss is neither in the currency of the account
                 nor the account's currency the first one of the pair
    contract     units in 1 lot, when it is not the one in contracts.json
    quote        the currency of the price, for a symbol that is not in contracts.json
    step         your broker's smallest lot step, such as 0.01. Without it: 0.001 below 1 lot, else 0.01. Where 1 lot is
                 1 unit: 0.0001 below 10 units, else 0.01
    """
    m = market(symbol, contract, quote)
    account = account.strip().upper()
    entry, stop = number(entry, 'entry'), number(stop, 'stop')
    if entry == stop:
        raise ValueError('Entry and stop are the same price.')
    side = 'long' if stop < entry else 'short'

    if risk is not None and risk_amount is not None:
        raise ValueError('Give risk or risk_amount, not both.')
    if risk_amount is not None:
        budget = number(risk_amount, 'risk amount')
    else:
        share = number(risk, 'risk')
        if share > 100:
            raise ValueError('The risk is in percent of the balance and cannot be above 100.')
        budget = number(balance, 'balance') * share / 100

    lot = number(contract if contract is not None else m.lot, 'contract')
    lot_loss = abs(entry - stop) * lot / exchange_rate(m, account, stop, convert)
    exact = budget / lot_loss
    if step is not None:
        step = number(step, 'step')
    elif lot == 1:
        step = Fraction(1, 10000) if exact < 10 else Fraction(1, 100)
    else:
        step = Fraction(1, 1000) if exact < 1 else Fraction(1, 100)
    lots = exact // step * step  # rounded down

    profit = reward = None
    if target is not None:
        target = number(target, 'target')
        if target == entry or (target > entry) != (side == 'long'):
            raise ValueError(f'This is a {side} trade, so the target has to be {"above" if side == "long" else "below"} the entry.')
        reward = abs(target - entry) / abs(entry - stop)
        profit = lots * abs(target - entry) * lot / exchange_rate(m, account, target, convert)

    return Plan(m.symbol, side, decimal(lots), decimal(lots * lot), decimal(lots * lot_loss), decimal(budget), account, decimal(lot),
                m.unit, decimal(step), decimal(lot_loss), m.quote, decimal(lots * abs(entry - stop) * lot), *(None if x is None else decimal(x) for x in (profit, reward)))


# ---- Command line ----
def short(value):
    """0.0830 is written 0.083"""
    text = f'{value:f}'
    return text.rstrip('0').rstrip('.') if '.' in text else text


def cents(value):
    return value.quantize(Decimal('0.01'), ROUND_HALF_UP)


def report(plan, broker, m, share):
    def money(value, currency=plan.account):
        return f'under 0.01 {currency}' if 0 < value < Decimal('0.005') else f'{cents(value):,} {currency}'

    def lots(value):
        return f'{short(value)} lot' + ('' if value == 1 else 's')

    other = '' if plan.quote == plan.account else f' ({money(plan.loss_quote, plan.quote)})'
    rows = [('Size', f'{lots(plan.lots)} ({short(plan.units)} {plan.unit})'),
            ('Loss at the stop', f'{money(plan.loss)}{other} of the {money(plan.risk)} you allow')]
    if plan.profit is not None and broker.lots:
        rows.append(('Profit at the target', f'{money(plan.profit)}, reward : risk {short(cents(plan.reward))}'))
    steps = f'In steps of {short(broker.step)}'
    if not broker.lots:
        rows.append((steps, f'no size fits, {lots(broker.step)} would lose {money(broker.step * plan.lot_loss)}'))
    elif broker.lots != plan.lots:
        profit = '' if broker.profit is None else f', profit {money(broker.profit)}'
        rows.append((steps, f'{lots(broker.lots)}, loss {money(broker.loss)}{profit}'))

    width = max(len(name) for name, _ in rows)
    unit = 'unit' if plan.unit == 'units' and plan.contract == 1 else plan.unit
    lines = [f'{plan.symbol} {plan.side}, 1 lot = {plan.contract.normalize():,f} {unit}', '']
    lines += [f'{name:<{width}}  {text}' for name, text in rows] + ['']
    if share > 10:
        lines.append(f'This risks {short(cents(share))}% of the balance in one trade.')
    lines.append('Spread, fees and slippage are not included. Compare the contract size with your platform.')
    if len(m.seen) > 1:
        lines.append(f'1 lot of {m.symbol} is not the same everywhere: ' + '; '.join(f'{size} at {", ".join(names)}' for size, names in m.seen.items()) + '.')
    return '\n'.join(lines)


def refuse_unclear(name, text, clear=False):
    """3.600 typed by a person can be 3600 or 3.6. Only the price of a forex pair is clear: 149.250 yen."""
    if not clear and re.fullmatch(r'0*[1-9]\d*\.\d{3}', (text or '').strip()):
        raise ValueError(f'{name}: {text} can be {text.replace(".", "")} or {short(Decimal(text))}. For the second, write {text}0.')


def main():
    p = argparse.ArgumentParser(description='How many lots fit your risk?')
    p.add_argument('symbol', help='XAUUSD, EURUSD, USDJPY, BTCUSD, NAS100 and so on')
    p.add_argument('--entry', required=True, help='price at which you get in')
    p.add_argument('--stop', required=True, help='price at which you take the loss')
    p.add_argument('--balance', help='money in the account')
    p.add_argument('--risk', help='percent of the balance: 1 is 1%%')
    p.add_argument('--risk-amount', help='or the risk as an amount of money')
    p.add_argument('--target', help='shows the profit there')
    p.add_argument('--account', default='USD', help='currency of the account (USD)')
    p.add_argument('--convert', action='append', default=[], metavar='PAIR=PRICE', help='GBPUSD=1.34, when the loss is in a third currency')
    p.add_argument('--contract', help='units in 1 lot at your broker')
    p.add_argument('--quote', help='currency of the price, for a symbol that is not in contracts.json')
    p.add_argument('--step', default='0.01', help="your broker's smallest lot step (0.01)")
    p.add_argument('--json', action='store_true', help='print JSON')
    a = p.parse_args()
    if a.risk_amount is None and (a.balance is None or a.risk is None):
        p.error('give --balance and --risk, or --risk-amount')
    try:
        if not all('=' in pair for pair in a.convert):
            raise ValueError('Write --convert GBPUSD=1.34')
        convert = dict(pair.split('=', 1) for pair in a.convert)
        m = market(a.symbol, a.contract, a.quote)
        for name in ('entry', 'stop', 'target'):
            refuse_unclear(name, getattr(a, name), clear=m.base and m.quote not in THOUSANDS)
        for name in ('balance', 'risk', 'risk_amount', 'contract', 'step'):
            refuse_unclear(name, getattr(a, name))
        for pair, price in convert.items():
            refuse_unclear(pair, price, clear=not any(currency in pair.upper() for currency in THOUSANDS))
        given = dict(entry=a.entry, stop=a.stop, balance=a.balance, risk=a.risk, risk_amount=a.risk_amount, target=a.target, account=a.account,
                     convert=convert, contract=a.contract, quote=a.quote)
        plan, broker = position_size(a.symbol, **given), position_size(a.symbol, **given, step=a.step)
        share = plan.risk / decimal(number(a.balance, 'balance')) * 100 if a.balance else Decimal(0)
    except ValueError as error:
        raise SystemExit(f'{p.prog}: {error}')
    if a.json:
        def numbers(x):
            return {k: float(v) if isinstance(v, Decimal) else v for k, v in asdict(x).items()}
        print(json.dumps({**numbers(plan), 'in_steps': {k: v for k, v in numbers(broker).items() if k in ('step', 'lots', 'units', 'loss', 'profit')}}, indent=2))
    else:
        print(report(plan, broker, m, share))


if __name__ == '__main__':
    main()
