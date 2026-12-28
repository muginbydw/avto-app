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
// Сбор bid.cars в сумму до Клайпеды не входит
assert.strictEqual(c.total({ auction: 'Copart', fees: { tow: 280, sea: 1195, service: 450 } }, 2600, 0.9).landed, 2600 + 700 + 280 + 1195);
console.log('tesla: ok');
