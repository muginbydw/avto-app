// Проверка красных меток карточки: отрицания и слова продавца не должны давать «УТОПЛЕНА», «БЫЛА БИТА», «ПРОБЕГ СМОТАН».
// Запуск: node tests/badges.test.js
const fs = require('fs'), path = require('path'), assert = require('assert');
const html = fs.readFileSync(path.join(__dirname, '..', 'app.html'), 'utf8');
const src = html.slice(html.indexOf('function hasYes'), html.indexOf('var FLOOD_BADGE'));
const { flooded, kmRolled, crashed } = new Function(src + '; return { flooded, kmRolled, crashed };')();
const cases = [
  // [поля машины, утоплена, пробег смотан, была бита]
  [{ comment: 'не бит не крашен, не утопленник' }, false, false, false],
  [{ comment: 'не утопленный, родной окрас' }, false, false, false],
  [{ note: 'не утопленный, родной окрас' }, false, false, false],
  [{ note: 'без ДТП, не утоплен, не бита' }, false, false, false],
  [{ note: 'пробег не смотан, не скручен' }, false, false, false],
  [{ note: 'пробег при вывозе 92 005 км (в объявлении 120 000, не смотан)' }, false, false, false],
  [{ comment: 'была бита!' }, false, false, false],
  [{ comment: 'пробег смотан' }, false, false, false],
  [{ comment: 'утоплена' }, false, false, false],
  [{ note: 'не была бита' }, false, false, false],
  [{ note: '! УТОПЛЕНА ! по данным korea-cars' }, true, false, false],
  [{ kc: 'flood damage' }, true, false, false],
  [{ note: '! БЫЛА БИТА, ИЗ США: IAAI 09.07.2024' }, false, false, true],
  [{ note: 'ПРОБЕГ СМОТАН: при вывозе 200 000 км' }, false, true, false],
  [{ note: 'битый!' }, false, false, true],
];
let fail = 0;
cases.forEach(([c, f, k, b]) => {
  const got = [flooded(c), kmRolled(c), crashed(c)];
  try { assert.deepStrictEqual(got, [f, k, b]); } catch (e) { fail++; console.error('FAIL', JSON.stringify(c), 'получили', got, 'ждали', [f, k, b]); }
});
if (fail) { console.error(fail + ' из ' + cases.length + ' проверок не прошли'); process.exit(1); }
console.log('OK: все ' + cases.length + ' проверок меток прошли');
