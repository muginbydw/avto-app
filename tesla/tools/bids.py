"""Обновляет ставки, даты и итоги известных лотов по одной странице списка bid.cars.

python3 tools/bids.py строки.txt      (строки отдаёт bids_page.js)
"""
import datetime as dt
import json
import pathlib
import sys
import tempfile

import merge

MONTHS = "янв фев мар апр мая июн июл авг сен окт ноя дек".split()


def when(day, time, gmt, now):
    number, month = day.split()
    month = MONTHS.index("мая" if month == "май" else month) + 1
    hour, minute = map(int, time.split(":"))
    zone = dt.timezone(dt.timedelta(hours=int(gmt)))
    found = [dt.datetime(now.year + k, month, int(number), hour, minute, tzinfo=zone) for k in (-1, 0, 1)]
    return min(found, key=lambda x: abs(x - now)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def updates(lines, lots, now, skip=()):
    out, new, relisted = [], [], []
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    for line in lines:
        if line.count("|") != 6:
            print("Пропущена строка:", line)
            continue
        key, day, time, gmt, kind, bid, buy = line.split("|")
        if key in skip:
            continue
        if key not in lots:
            if kind != "end":
                new.append(key)
            continue
        lot, at = lots[key], when(day, time, gmt, now)
        fresh = {"id": key, "at": at}
        if kind == "end":
            if not lot.get("sale") and int(bid):
                fresh["sale"] = {"state": "pending", "usd": int(bid)}
        else:
            # торги прошли, а лот уже выставлен на новую дату: прошлая ставка не принята
            if kind == "last" and lot["at"] < stamp and at > lot["at"] and not lot.get("sale"):
                relisted.append({"id": key, "sale": {"state": "unsold", "usd": int(bid)}})
            fresh.update(bid=int(bid), buy=int(buy) if buy else None, bid_old=kind == "last")
        out.append(fresh)
    return out, new, relisted


def main(path):
    now = dt.datetime.now(dt.timezone.utc)
    data = json.loads(merge.DATA.read_text("utf-8"))
    lots = {x["id"]: x for x in data["lots"]}
    lines = [x.strip() for x in pathlib.Path(path).read_text("utf-8").splitlines() if x.strip()]
    out, new, relisted = updates(lines, lots, now, data.get("skip", []))
    if not out:
        raise SystemExit("Нет ни одного известного лота, данные не тронуты")
    with tempfile.TemporaryDirectory() as folder:
        file = pathlib.Path(folder) / "lots.json"
        for part in filter(None, (relisted, out)):
            file.write_text(json.dumps({"lots": part}), "utf-8")
            merge.main([str(file)])
    print("Обновлено:", len(out))
    print("Не проданы и выставлены снова:", ", ".join(x["id"] for x in relisted) or "нет")
    print("Новые лоты для полной проверки:", ", ".join(new) or "нет")
    seen = {x["id"] for x in out}
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    print("Торги прошли, итога нет:", ", ".join(k for k, x in lots.items() if x["at"] < stamp and not x.get("sale") and k not in seen) or "нет")


if __name__ == "__main__":
    main(sys.argv[1])
