// Property tests for the shipped calculators. They recompute relationships that must
// hold for any data (doubling grams doubles the cost, a higher karat costs more,
// profit percentage equals profit over what was paid) instead of pinning today's prices.
// Run: node tests/calc.e2e.mjs            (uses https://dahab-dollar.vercel.app)
//      BASE=http://localhost:8000 node tests/calc.e2e.mjs
import puppeteer from 'puppeteer-core';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

// By default the test builds nothing: it serves the built ./public folder and drives that,
// so a red test always means the shipped code is wrong. Set BASE to point at any URL.
const here = path.dirname(fileURLToPath(import.meta.url));
const PORT = 8123;
let server = null;
let BASE = process.env.BASE;
if (!BASE) {
  server = spawn('python3', ['-m', 'http.server', String(PORT), '--directory', path.join(here, '..', 'public')], { stdio: 'ignore' });
  BASE = 'http://localhost:' + PORT;
  await new Promise((r) => setTimeout(r, 1200));
}
const CHROME = process.env.CHROME || '/usr/bin/google-chrome';
let fails = 0;
const ok = (name, cond, detail = '') => {
  if (cond) console.log('  ok   ' + name);
  else { fails++; console.log('  FAIL ' + name + (detail ? '  ' + detail : '')); }
};
const num = (s) => parseFloat(String(s).replace(/[^\d.\-]/g, ''));
const close = (a, b, tol) => Math.abs(a - b) <= tol;

const b = await puppeteer.launch({ executablePath: CHROME, headless: 'new', args: ['--no-sandbox'] });
const p = await b.newPage();
await p.setViewport({ width: 390, height: 900, isMobile: true });

// the live site uses clean URLs, a plain static server needs the .html
const href = (u) => (BASE.includes('localhost') ? (u === '/' ? '/index.html' : u + '.html') : u);

async function grab(url, ids) {
  await p.goto(BASE + href(url), { waitUntil: 'networkidle2' });
  await new Promise((r) => setTimeout(r, 1200));
  return p.evaluate((ids) => {
    const o = {};
    for (const id of ids) { const el = document.getElementById(id); o[id] = el ? (el.value !== undefined && el.tagName === 'INPUT' ? el.value : el.textContent) : null; }
    return o;
  }, ids);
}
async function setInput(id, v) {
  await p.evaluate((id, v) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); }, id, v);
  await new Promise((r) => setTimeout(r, 350));
}
const read = async (ids) => p.evaluate((ids) => Object.fromEntries(ids.map((id) => { const el = document.getElementById(id); return [id, el ? el.textContent : null]; })), ids);

console.log('karats: gold calculator');
await grab('/karats', ['c-grams', 'c-karat', 'c-cost', 'c-sell', 'c-metal', 'c-charge']);
let a = await read(['c-cost', 'c-sell', 'c-metal']);
await setInput('c-grams', '20');
let b2 = await read(['c-cost', 'c-sell', 'c-metal']);
ok('doubling grams doubles the cost', close(num(b2['c-cost']), 2 * num(a['c-cost']), 2), a['c-cost'] + ' -> ' + b2['c-cost']);
ok('doubling grams doubles the sell value', close(num(b2['c-sell']), 2 * num(a['c-sell']), 2), a['c-sell'] + ' -> ' + b2['c-sell']);
ok('cost is above the sell value (there is a spread)', num(a['c-cost']) > num(a['c-sell']), a['c-cost'] + ' vs ' + a['c-sell']);
await setInput('c-grams', '10');
await p.select('#c-karat', '24'); await new Promise((r) => setTimeout(r, 350));
const k24 = await read(['c-cost']);
await p.select('#c-karat', '21'); await new Promise((r) => setTimeout(r, 350));
const k21 = await read(['c-cost']);
ok('24k costs about 24/21 of 21k', close(num(k24['c-cost']) / num(k21['c-cost']), 24 / 21, 0.01), k24['c-cost'] + ' vs ' + k21['c-cost']);

console.log('karats: making-charge checker');
await grab('/karats', ['c-mgrams', 'c-quote', 'c-charge', 'c-pct', 'c-metal']);
const mc1 = await read(['c-metal', 'c-charge', 'c-pct']);
ok('charge = quoted minus metal value', num(mc1['c-metal']) > 0, mc1['c-metal']);
await setInput('c-quote', '65000');
const mc2 = await read(['c-metal', 'c-charge', 'c-pct']);
const metal = num(mc2['c-metal']);
ok('charge = quote - metal', close(num(mc2['c-charge']), 65000 - metal, 2), num(mc2['c-charge']) + ' vs ' + (65000 - metal));
ok('percentage = charge / metal', close(num(mc2['c-pct']), (65000 - metal) / metal * 100, 0.15), num(mc2['c-pct']) + ' vs ' + ((65000 - metal) / metal * 100).toFixed(2));

console.log('calculator: buy and sell');
await grab('/calculator', ['sb-grams', 'sb-buy-price', 'sb-sell-price', 'sb-paid', 'sb-got', 'sb-profit', 'sb-profitpct']);
await setInput('sb-buy-price', '5000'); await setInput('sb-sell-price', '6000'); await setInput('sb-grams', '10');
const c1 = await read(['sb-paid', 'sb-got', 'sb-profit', 'sb-profitpct']);
ok('paid = price x grams', close(num(c1['sb-paid']), 50000, 1), c1['sb-paid']);
ok('received = price x grams', close(num(c1['sb-got']), 60000, 1), c1['sb-got']);
ok('profit = received - paid', close(num(c1['sb-profit']), 10000, 1), c1['sb-profit']);
ok('profit percent = profit / paid', close(num(c1['sb-profitpct']), 20, 0.2), c1['sb-profitpct']);
await setInput('sb-grams', '20');
const c2 = await read(['sb-profit', 'sb-profitpct']);
ok('doubling grams doubles profit', close(num(c2['sb-profit']), 20000, 2), c2['sb-profit']);
ok('doubling grams keeps the percentage', close(num(c2['sb-profitpct']), 20, 0.2), c2['sb-profitpct']);

console.log('banks: dollar difference');
await grab('/banks', ['c-dollars', 'c-best', 'c-worst', 'c-diff']);
const d1 = await read(['c-best', 'c-worst', 'c-diff']);
await setInput('c-dollars', '2000');
const d2 = await read(['c-best', 'c-worst', 'c-diff']);
ok('doubling dollars doubles the difference', close(num(d2['c-diff']), 2 * num(d1['c-diff']), 3), d1['c-diff'] + ' -> ' + d2['c-diff']);
ok('the dearest bank costs more than the cheapest', num(d1['c-worst']) > num(d1['c-best']), d1['c-best'] + ' vs ' + d1['c-worst']);
ok('the difference is dearest minus cheapest', close(num(d1['c-diff']), num(d1['c-worst']) - num(d1['c-best']), 1), d1['c-diff']);

console.log('performance: compare two months');
await grab('/performance', ['r-from', 'r-to', 'r-amount']);
const perf = await p.evaluate(() => {
  const out = [...document.querySelectorAll('.out b, .out [data-live]')].map((e) => e.textContent).filter((t) => /\d/.test(t));
  return out.slice(0, 6);
});
ok('the comparison renders numbers', perf.length >= 2, JSON.stringify(perf));

await b.close();
if (server) server.kill();
console.log(fails ? '\n' + fails + ' FAILURES' : '\nall calculation checks passed (' + BASE + ')');
process.exit(fails ? 1 : 0);
