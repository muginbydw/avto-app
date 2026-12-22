// Постоянная проверка рынка VIN: какая кнопка проверки показывается (Google — США/Европа, korea-cars — Корея).
// Запуск: node tests/market.test.js
const fs = require('fs'), path = require('path');
const html = fs.readFileSync(path.join(__dirname, '..', 'app.html'), 'utf8');
function grab(name) {
  const i = html.indexOf('function ' + name + '(');
  if (i < 0) throw new Error('нет функции ' + name);
  let d = 0, j = html.indexOf('{', i);
  for (let k = j; k < html.length; k++) { if (html[k] === '{') d++; else if (html[k] === '}' && --d === 0) return html.slice(i, k + 1); }
}
eval(['hasYes', 'vinCheckOk', 'vinMarket'].map(grab).join('\n'));
const cases = [
  [{ vin: '2T2YZMDA4MC292973' }, 'us', 'Lexus RX из Канады (VIN на 2)'],
  [{ vin: '3GNAXUEV0KL123456', note: 'продана в США 29.07.2024 (Google, bid.cars)' }, 'us', 'продана в США'],
  [{ vin: 'JTJBARBZ0K2000000', note: 'машина американского рынка' }, 'us', 'американский рынок'],
  [{ vin: 'WBA00000000000000', passText: 'источник проходной: Google (аукцион США)' }, 'us', 'источник Google = США'],
  [{ vin: 'WBA00000000000000', note: '🇺🇸 VIN США, на аукционах не найдена' }, 'us', 'VIN США'],
  [{ vin: 'X', note: 'в корейской базе нет' }, '', 'отрицание: в корейской базе нет'],
  [{ vin: 'X', note: 'корейская база: нет данных' }, '', 'отрицание: корейская база: нет данных'],
  [{ vin: 'X', note: 'страховой аукцион Кореи 13.01.2026' }, 'kr', 'аукцион Кореи'],
  [{ vin: 'X', note: 'была на продаже в Корее (Encar)' }, 'kr', 'Encar'],
  [{ vin: 'X', note: 'вывоз из Кореи подтверждён' }, 'kr', 'вывоз из Кореи'],
  [{ vin: 'X', note: 'не из США' }, '', 'отрицание: не из США'],
  [{ vin: 'X', note: '🇪🇺 европейский VIN, проверить' }, 'eu', 'европейский VIN'],
  [{ vin: 'X', comment: 'машина из Кореи', note: '' }, '', 'слова продавца не решают'],
  [{ market: 'Канада' }, 'us', 'колонка Рынок: Канада'],
  [{ market: 'Корея', note: 'продана в США' }, 'kr', 'колонка Рынок важнее примечания'],
];
let bad = 0;
for (const [c, want, name] of cases) {
  const got = vinMarket(c);
  if (got !== want) { bad++; console.log('ОШИБКА:', name, '— ждали', JSON.stringify(want), 'получили', JSON.stringify(got)); }
}
if (bad) { console.log('Провалено проверок:', bad); process.exit(1); }
console.log('OK: все ' + cases.length + ' проверок рынка прошли');
