// Сборы должны совпадать с калькулятором bid.cars (снято со страниц лотов 28.12.2026)
const assert = require('assert');
const c = require('../tesla/calc.js');
const fee = (b, a, d) => c.auctionFee(b, a, d);
[[3960, 945], [5900, 1055]].forEach(([b, f]) => assert.strictEqual(fee(b, 'Copart', true), f));
[[2600, 700], [4650, 880], [6650, 995], [9740, 1110], [10570, 1140], [14490, 1180]]
  .forEach(([b, f]) => assert.strictEqual(fee(b, 'Copart', false), f));
[[5610, 950], [8850, 1130]].forEach(([b, f]) => assert.strictEqual(fee(b, 'IAAI', false), f));
const stats = require('../tesla/stats.json');
assert.strictEqual(c.similar(stats, { year: 2018, cls: 'F', runs: true }).mean, 8219);
assert.ok(c.similar(stats, { year: 2020, cls: 'W', runs: false }).n >= 8);
assert.notStrictEqual(c.similar(stats, { model: 'X', year: 2018, cls: 'F', runs: true }).mean, 8219);
assert.strictEqual(c.value({ year: 2017, model: 'X' }, [1, 2, 3].map(acv => ({ year: 2017, acv }))), null);
// Model X едет через Поти в Минск
assert.strictEqual(c.total({ model: 'X', auction: 'Copart', fees: { tow: 280, sea: 1195 } }, 2600, 0.9).landed, 2600 + 700 + 280 + 1495 + 760 + 1800);
// Сбор bid.cars в сумму до Клайпеды не входит
assert.strictEqual(c.total({ auction: 'Copart', fees: { tow: 280, sea: 1195, service: 450 } }, 2600, 0.9).landed, 2600 + 700 + 280 + 1195);
// Правила оценщика: запас от суммы страховой, предел 75 %, утопленник всегда невыгоден
const lot = { auction: 'Copart', erc: 15000, fees: { tow: 280, sea: 1195 }, ai: { repair_eur: [1000, 2000] } };
const a = c.appraise(lot, 2600, 1, 20000);
assert.strictEqual(a.reserve, 3000);
assert.strictEqual(a.sum, 2600 + 700 + 280 + 1195 + 5000);
assert.strictEqual(a.level, 1);
assert.ok(c.appraise(lot, a.max, 1, 20000).share <= 0.75 && c.appraise(lot, a.max + 100, 1, 20000).share > 0.75);
assert.strictEqual(c.appraise(Object.assign({ flood: true }, lot), 2600, 1, 20000).level, 3);
assert.strictEqual(c.value({ year: 2017 }, [{ year: 2017, acv: 1 }]), null);
console.log('tesla: ok');
// У каждой опции в комплектации есть название
const names = require('../tesla/options.json');
require('../tesla/data.json').lots.filter(l => l.spec).forEach(l => Object.values(l.spec.opts).flat()
  .forEach(k => assert.ok(names[k] || !/^[A-Z0-9/]+$/.test(k), l.id + ': нет названия ' + k)));
