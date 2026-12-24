// node --test tests/test_page.mjs
import assert from 'node:assert/strict';
import test from 'node:test';
import { answer, cases, contracts, copied, page, positionSize } from './page.mjs';

for (const { name, plan, want } of cases) test(name, () => assert.deepEqual(answer(plan), want));

test('the page has the contracts of contracts.json (python3 update_page.py)', () => assert.equal(copied, contracts));

test('every word of the page is there in both languages', () => {
  const words = new Function(`return ${page.match(/const WORDS = ([^]*?\n\});\n/)[1]}`)();
  assert.deepEqual(Object.keys(words.zh).sort(), Object.keys(words.en).sort());
  const shown = ['other', 'kind', 'fill', ...[...page.matchAll(/data-t="(\w+)"/g)].map((m) => m[1])];
  for (const t of [words.en, words.zh]) for (const word of shown) assert.equal(typeof t[word], 'string', word);
});

test('the page cannot send anything', () => assert.match(page, /Content-Security-Policy" content="default-src 'none';/));

test('numbers as people write them', () => {
  const lots = (balance) => answer({ symbol: 'XAUUSD', balance, risk: '1', entry: '3 600,00', stop: '3588' }).lots;
  for (const text of ['10000', '10 000', '10\u00a0000', '10\u202f000', ' 10000.00 ', '10000,0', '\u0661\u0660\u0660\u0660\u0660']) assert.equal(lots(text), '0.083', text);
  for (const text of ['1,000,000', '10,00,000']) assert.equal(lots(text), '8.33', text);
  for (const text of ['10.000', '10,000', '10 00', '1,00,00', 'abc', '-1', '1e5']) assert.equal(lots(text), undefined, text);
});

test('the price of a pair is clear with three decimals, the price of gold is not', () => {
  assert.equal(answer({ symbol: 'USDJPY', balance: '10000', risk: '1', entry: '150.000', stop: '149.600' }).lots, '0.374');
  assert.equal(answer({ symbol: 'XAUUSD', balance: '10000', risk: '1', entry: '3.600', stop: '3.588' }), 'error');
});

test('the working is shown', () => {
  const { working, lossQuote, quote } = positionSize({ symbol: 'USDJPY', balance: '10000', risk: '1', entry: '150', stop: '149.6' });
  assert.equal(`${lossQuote} ${quote}`, '14960.00 JPY');
  assert.equal(working, '100.00 × 149.6 ÷ (0.4 × 100000) = 0.374');
});
