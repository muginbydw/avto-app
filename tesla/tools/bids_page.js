// Выполняется в Chrome на странице списка bid.cars. Отдаёт строки для bids.py:
// лот|дата|время|сдвиг GMT|now, last или end|ставка|купить сейчас
// now: торги впереди, ставка текущая; last: торги впереди, ставка с прошлых торгов; end: торги закончены
[...document.querySelectorAll('.item-horizontal')].map(e => {
  const id = (e.innerText.match(/\b[01]-\d{8}\b/) || [])[0], t = (e.querySelector('.item-price') || e).innerText.replace(/\s+/g, ' ');
  const d = t.match(/(\d{1,2} [а-я]{3})[а-я]*\.?, (\d\d:\d\d) GMT([+-]\d+)/), b = t.match(/(Текущая|Финальная) ставка: \$([\d,]+)/), buy = t.match(/Купить сейчас: \$([\d,]+)/);
  const kind = /аукцион завершен/.test(t) ? 'end' : b && b[1] === 'Финальная' ? 'last' : 'now';
  return id && d && b ? [id, d[1], d[2], d[3], kind, b[2].replace(/,/g, ''), buy ? buy[1].replace(/,/g, '') : ''].join('|') : 'не разобрано: ' + id + ' ' + t.slice(0, 80);
});
