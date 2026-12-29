/* Расчёт стоимости лота. Работает и в браузере, и в node (для проверки). */
(function (root) {
  // Сборы Copart и IAAI по таблицам калькулятора bid.cars: [ставка от, сбор], $
  var USUAL = [[100,25],[200,60],[300,85],[350,100],[400,125],[450,135],[500,145],[550,155],[600,170],[700,195],[800,215],[900,230],[1000,250],[1200,270],[1300,285],[1400,300],[1500,315],[1600,330],[1700,350],[1800,370],[2000,390],[2400,425],[2500,460],[3000,505],[3500,555],[4000,600],[4500,625],[5000,650],[5500,675],[6000,700],[6500,720],[7000,755],[7500,775],[8000,800],[8500,820],[10000,850],[11500,860],[12000,875],[12500,890]];
  // Лоты с ограничением «только для дилеров»
  var DEALER = [[0,25],[50,45],[100,80],[200,130],[300,137.5],[350,145],[400,175],[450,185],[500,205],[550,210],[600,240],[700,270],[800,295],[900,320],[1000,375],[1200,395],[1300,410],[1400,430],[1500,445],[1600,465],[1700,485],[1800,510],[2000,535],[2400,570],[2500,610],[3000,655],[3500,705],[4000,725],[4500,750],[5000,775],[5500,800],[6000,825],[6500,845],[7000,880],[7500,900],[8000,925],[8500,945],[10000,1000]];
  var ONLINE = [[100,50],[500,65],[1000,85],[1500,95],[2000,110],[4000,125],[6000,145],[8000,160]];
  var FIXED = { Copart: 130, IAAI: 150 }; // въезд, документы, экология, обслуживание
  function step(table, bid) {
    var v = 0;
    for (var i = 0; i < table.length; i++) if (bid >= table[i][0]) v = table[i][1];
    return v;
  }
  function auctionFee(bid, auction, dealer) {
    if (!(bid > 0)) return 0;
    var buyer = bid >= 15000 ? bid * (dealer ? 0.075 : 0.06) : step(dealer ? DEALER : USUAL, bid);
    return buyer + step(ONLINE, bid) + FIXED[auction];
  }
  // Куда везём. Model S: море до Клайпеды, цена bid.cars. Model X: море до Поти и автовоз до Минска.
  // Поти дороже Клайпеды примерно на 300 $ (solutionauto.by, nashaniva.com), автовоз от 1800 $ (driveship.by, 12.2026).
  // Реэкспорт из Грузии: 450 лари с 16.11.2026 и около 610 лари агентству МВД (bizzone.info), курс 2,5863: 410 $.
  // Порт и экспедирование в Поти около 350 $ (carselect.ge; prime-cars.org: 150–400 $).
  var ROUTES = {
    S: { city: 'Клайпеда', at: 'В Клайпеде', to: 'до Клайпеды', port: 'Клайпеды', extra: 0, road: 0, reexport: 0, terminal: 0 },
    X: { city: 'Минск', at: 'В Минске', to: 'до Минска', port: 'Поти', extra: 300, road: 1800, reexport: 410, terminal: 350 }
  };
  function model(lot) { return lot.model || 'S'; }
  function route(lot) { return ROUTES[model(lot)]; }
  function mid(r) { return (r[0] + r[1]) / 2; }
  function total(lot, bid, rate) {
    var f = lot.fees, r = lot.ai ? lot.ai.repair_eur : null;
    var fee = auctionFee(bid, lot.auction, lot.dealer);
    var way = route(lot), sea = f.sea + way.extra, abroad = way.reexport + way.terminal;
    var landed = bid + fee + f.tow + sea + abroad + way.road;
    var out = { bid: bid, fee: fee, tow: f.tow, sea: sea, abroad: abroad, road: way.road, landed: landed };
    if (r) { out.repair = [r[0] / rate, r[1] / rate]; out.all = [landed + out.repair[0], landed + out.repair[1]]; }
    return out;
  }
  // Проверка по правилам оценщика страховых США: запас на скрытые повреждения и сравнение
  // полной стоимости с ценой целой машины. INSURER: страховая считает новые детали и работу в США,
  // по нашим лотам это примерно втрое больше верхней оценки в Литве.
  var HIDDEN = 0.3, INSURER = 3, LIMIT = 0.75;
  function worst(lot, bid, rate) {
    var t = total(lot, bid, rate), hi = t.repair[1];
    var reserve = Math.max(hi * HIDDEN, (lot.erc || 0) / INSURER - hi);
    return { landed: t.landed, repair: hi, reserve: reserve, sum: t.landed + hi + reserve };
  }
  function appraise(lot, bid, rate, value) {
    var w = worst(lot, bid, rate), risky = !!lot.ai.battery_eur, share = w.sum / value;
    var level = lot.flood || share > 1 ? 3 : share > LIMIT || risky ? 2 : 1, max = 0;
    for (var b = 100; b <= 60000 && worst(lot, b, rate).sum <= value * LIMIT; b += 100) max = b;
    return { repair: w.repair, reserve: w.reserve, sum: w.sum, share: share, level: level, max: lot.flood ? 0 : max,
      insurerSeesMore: (lot.erc || 0) / w.repair > INSURER * 1.5 };
  }
  // Цена целой машины: с аукциона, иначе медиана по лотам того же года (не меньше трёх)
  function value(lot, lots) {
    if (lot.acv) return { usd: lot.acv, n: 0 };
    var v = lots.filter(function (x) { return x.acv && x.year === lot.year && model(x) === model(lot); }).map(function (x) { return x.acv; }).sort(function (a, b) { return a - b; });
    if (v.length < 3) return null;
    var m = v.length >> 1;
    return { usd: v.length % 2 ? v[m] : (v[m - 1] + v[m]) / 2, n: v.length };
  }
  // Самая близкая группа продаж, где не меньше 8 машин
  function similar(stats, lot) {
    var groups = model(lot) === 'X' ? stats.groupsX || {} : stats.groups;
    var y = lot.year % 100, pair = y < 19 ? '17-18' : '19-20', c = lot.cls || 'O', r = lot.runs ? '1' : '0';
    var tries = [[y, c, r], [y, c, '*'], [pair, c, r], [pair, c, '*'], [y, '*', r]];
    for (var i = 0; i < tries.length; i++) {
      var g = groups[tries[i].join('')];
      if (g && g[0] >= 8) return { n: g[0], mean: g[1], median: g[2], q25: g[3], q75: g[4],
        years: tries[i][0] === pair ? '20' + pair.replace('-', '–20') : String(lot.year),
        sameDamage: tries[i][1] !== '*', runs: tries[i][2] };
    }
    return null;
  }
  var api = { auctionFee: auctionFee, total: total, route: route, similar: similar, appraise: appraise, value: value, mid: mid };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.Calc = api;
})(this);
