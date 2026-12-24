"""python3 -m unittest discover tests"""
import itertools
import json
import math
import random
import re
import shutil
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from position_size import cents, position_size, short  # noqa: E402

CASES = json.loads((HERE / 'cases.json').read_text(encoding='utf-8'))
PRICES = {'XAUUSD': 3600, 'EURUSD': 1.07, 'GBPUSD': 1.3, 'USDJPY': 150, 'USDCHF': 0.8, 'USDMXN': 19, 'BTCUSD': 47000, 'NAS100': 27500, 'US30': 50050,
          'XAGUSD': 42, 'USOIL': 82, 'EURJPY': 160, 'EURGBP': 0.87}
RATES = {'EURUSD': '1.07', 'GBPUSD': '1.34', 'USDJPY': '149.873', 'EURGBP': '0.871', 'EURJPY': '160.4', 'GBPJPY': '200.83',
         'EURCHF': '0.93', 'GBPCHF': '1.0712', 'CHFJPY': '187.3', 'EURMXN': '20.1', 'GBPMXN': '25.46', 'MXNJPY': '7.89'}


def answer(plan):
    try:
        p = position_size(**plan)
    except ValueError:
        return 'error'
    return {'side': p.side, 'lots': short(p.lots), 'units': short(p.units), 'loss': str(cents(p.loss)), 'risk': str(cents(p.risk)),
            'profit': None if p.profit is None else str(cents(p.profit)), 'reward': None if p.reward is None else short(cents(p.reward))}


def run(*words):
    return subprocess.run([sys.executable, str(HERE.parent / 'position_size.py'), *words], capture_output=True, text=True)


def random_plan(r):
    symbol = r.choice(list(PRICES))
    price, places = PRICES[symbol], r.choice((2, 4, 5)) if PRICES[symbol] < 30 else r.choice((0, 1, 2))
    entry = price * r.uniform(0.8, 1.2)
    distance = max(entry * 10 ** r.uniform(-4, -1), 2 * 10 ** -places) * r.choice((-1, 1))
    plan = {'symbol': symbol, 'balance': f'{10 ** r.uniform(2, 6):.2f}', 'risk': r.choice(('0.25', '0.5', '1', '2', '3.7')),
            'entry': f'{entry:.{places}f}', 'stop': f'{entry - distance:.{places}f}', 'account': r.choice(('USD', 'USD', 'EUR', 'GBP', 'JPY')), 'convert': RATES}
    if r.random() < 0.5:
        plan['target'] = f'{entry + distance * r.uniform(1, 4):.{places}f}'
    if r.random() < 0.3:
        plan['step'] = r.choice(('0.01', '0.1', '1', '0.001'))
    return plan


class Tests(unittest.TestCase):
    def test_cases(self):
        for case in CASES:
            with self.subTest(case['name']):
                self.assertEqual(answer(case['plan']), case['want'])

    def test_the_loss_stays_within_the_risk_and_one_step_more_would_pass_it(self):
        r = random.Random(1)
        for _ in range(3000):
            plan = random_plan(r)
            p = position_size(**plan)
            slack = Fraction(1, 10 ** 15)  # Decimal keeps 28 digits
            self.assertLessEqual(Fraction(p.loss), Fraction(p.risk) * (1 + slack), plan)
            self.assertGreater(Fraction(p.loss) + Fraction(p.step) * Fraction(p.lot_loss), Fraction(p.risk) * (1 - slack), plan)

    @unittest.skipUnless(shutil.which('node'), 'needs Node.js')
    def test_the_page_gives_the_same_answers(self):
        r = random.Random(2)
        plans = [random_plan(r) for _ in range(3000)]
        done = subprocess.run([shutil.which('node'), str(HERE / 'page.mjs'), 'answer'], input=json.dumps(plans), capture_output=True, text=True, check=True)
        for plan, theirs in zip(plans, json.loads(done.stdout)):
            self.assertEqual(answer(plan), theirs, plan)

    def test_numbers_of_every_kind(self):
        self.assertEqual(short(position_size('EURUSD', balance=1000, risk=0.5, entry=1.07, stop=1.069).lots), '0.05')
        for wrong in ('10,000', '', 'nan', 'inf', None, -1, 0):
            with self.assertRaises(ValueError):
                position_size('XAUUSD', balance=wrong, risk=1, entry=3600, stop=3588)

    def test_ordinary_floats_lose_a_step(self):
        plans = lost = 0
        for balance, risk, entry, pips in itertools.product((1000, 2000, 5000, 10000, 25000, 50000, 100000), (0.5, 1, 2),
                                                            range(10500, 11500, 50), (5, 10, 20, 25, 40, 50)):
            entry, stop = entry / 10000, (entry - pips) / 10000
            floats = math.floor(balance * risk / 100 / (abs(entry - stop) * 100000) * 100) / 100
            exact = float(position_size('EURUSD', balance=balance, risk=risk, entry=entry, stop=stop, step=0.01).lots)
            self.assertIn(round(exact - floats, 2), (0, 0.01))
            plans, lost = plans + 1, lost + (floats < exact)
        self.assertEqual((plans, lost), (2520, 1272))  # the numbers in the README

    def test_the_readme_shows_what_the_command_prints(self):
        for name in ('README.md', 'README.zh-CN.md'):
            text = (HERE.parent / name).read_text(encoding='utf-8')
            words, shown = re.search(r'```text\n\$ python3 position_size\.py (.*)\n([^`]*)```', text).groups()
            self.assertEqual(run(*words.split()).stdout, shown)
            self.assertRegex(text, rf'\b{len(CASES)} (cases|个用例)')

    def test_command_line(self):
        gold = ['XAUUSD', '--balance', '10000', '--risk', '1', '--entry', '3600', '--stop', '3588']
        done = run(*gold)
        self.assertIn('0.083 lots (8.3 oz)', done.stdout)
        self.assertIn('0.08 lots, loss 96.00 USD', done.stdout)
        self.assertEqual(json.loads(run(*gold, '--json').stdout)['in_steps']['lots'], 0.08)
        self.assertIn('This risks 100% of the balance', run('XAUUSD', '--balance', '10000', '--risk', '100', '--entry', '3600', '--stop', '3588').stdout)
        self.assertIn('0.374 lots', run('USDJPY', '--balance', '10000', '--risk', '1', '--entry', '150.000', '--stop', '149.600').stdout)
        self.assertIn('(14,960.00 JPY)', run('USDJPY', '--balance', '10000', '--risk', '1', '--entry', '150', '--stop', '149.6').stdout)
        self.assertIn('3.600 can be 3600 or 3.6', run('XAUUSD', '--balance', '10000', '--risk', '1', '--entry', '3.600', '--stop', '3.588').stderr)
        self.assertIn('not both', run(*gold, '--risk-amount', '100').stderr)
        self.assertIn('is in USD, not in EUR', run(*gold, '--quote', 'EUR').stderr)
        self.assertIn('--convert GBPUSD=', run('EURGBP', '--balance', '10000', '--risk', '1', '--entry', '0.87', '--stop', '0.867').stderr)


if __name__ == '__main__':
    unittest.main()
