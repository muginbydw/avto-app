// Выполнить на странице лота bid.cars (через 3 секунды после загрузки): заводская комплектация из блока «Спецификация VIN».
// Первая строка для spec.py, остальные: названия опций «код ~ название».
(() => {
  const v = document.getElementById('vin-decoder'), id = location.pathname.split('/')[3];
  if (!v) return ['Нет спецификации: ' + id];
  const own = e => { if (!e) return ''; const k = e.cloneNode(true); k.querySelectorAll('.vd-tip,svg,.vd-count').forEach(x => x.remove()); return k.textContent.replace(/\s+/g, ' ').trim(); };
  const names = {}, key = i => { const c = own(i.querySelector('.vd-code')), n = own(i.querySelector('.vd-name')) || own(i).replace(c, '').trim(); names[c || n] = n; return c || n; };
  const f = {}; v.querySelectorAll('.vd-field').forEach(x => f[own(x.querySelector('dt'))] = own(x.querySelector('dd')));
  const groups = [...v.querySelectorAll('#vin-decoder-groups .vd-group')].map(g => own(g.querySelector('h4'))[0] + ':' + [...g.querySelectorAll('.vd-item')].map(key).join(','));
  const used = groups.join(',').split(/[:,]/), rest = [...v.querySelectorAll('.vd-item')].filter(i => !i.closest('#vin-decoder-groups')).map(key).filter(k => k && !used.includes(k));
  const row = [id, f['Дата производства'], f['Каталожная цена'], f['Привод'], f['Краска'], f['Цвет салона'], groups.join(' '), 'Прочее:' + rest.join(',')].join('|');
  const all = Object.entries(names).filter(([k]) => k).map(([k, n]) => k + ' ~ ' + n), out = [row];
  for (let i = 0; i < all.length; i += 10) out.push(all.slice(i, i + 10).join('; '));
  return out;
})()
