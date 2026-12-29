// Дополняет итоги торгов в data.json: цена в Клайпеде (Model S) или Минске (Model X), средняя за похожие лоты, предельная ставка.
// Запускается из merge.py. Поле лота: "sale": {"state": "sold" | "pending" | "unsold", "usd": 7200}
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), read = f => JSON.parse(fs.readFileSync(path.join(root, f), 'utf8'));
const calc = require('../calc.js'), data = read('data.json'), stats = read('stats.json'), parts = read('prices.json').parts;
for (const lot of data.lots) {
  if (!lot.sale || !(lot.sale.usd > 0)) continue;
  const repair = [1, 2].map(k => lot.ai.items.reduce((sum, [code, n]) => sum + parts[code][k] * n, 0));
  const full = { ...lot, ai: { ...lot.ai, repair_eur: repair } };
  const value = calc.value(lot, data.lots), same = calc.similar(stats, lot);
  lot.sale.landed = Math.round(calc.total(full, lot.sale.usd, data.rate).landed);
  if (same) lot.sale.mean = same.mean;
  if (value) lot.sale.max = calc.appraise(full, lot.sale.usd, data.rate, value.usd).max;
}
fs.writeFileSync(path.join(root, 'data.json'), JSON.stringify(data, null, 1) + '\n');
