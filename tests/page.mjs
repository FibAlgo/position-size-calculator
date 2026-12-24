// Takes the calculation out of the page, so the tests run the very code a reader runs.
import { readFileSync } from 'node:fs';

const file = (name) => readFileSync(new URL(`../${name}`, import.meta.url), 'utf8');
export const page = file('position-size-calculator.html');
export const contracts = file('contracts.json');
export const cases = JSON.parse(file('tests/cases.json'));

const script = (id) => page.match(new RegExp(`<script[^>]*id="${id}"[^>]*>\\n([^]*?)</script>`))[1];
export const copied = script('contracts');
export const { market, conversion, positionSize } = new Function(`${script('math')}\nreturn calculator;`)()(JSON.parse(contracts));

export function answer(plan) {
  try {
    const { side, lots, units, loss, risk, profit, reward } = positionSize(plan);
    return { side, lots, units, loss, risk, profit, reward };
  } catch (e) {
    if (!e.code) throw e;
    return 'error';
  }
}

// test_position_size.py sends its plans here and compares the answers
if (process.argv[2] === 'answer') console.log(JSON.stringify(JSON.parse(readFileSync(0, 'utf8')).map(answer)));
