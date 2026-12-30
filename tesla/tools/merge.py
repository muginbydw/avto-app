"""Добавляет или обновляет лоты в data.json.

python3 tools/merge.py новые.json [--alert "текст" | --clear-alert]
Файл: {"rate": 0.9361, "lots": [{"id": ..., поля лота}]}. Лоты с тем же id дополняются.
Дата торгов "at" всегда в UTC. Коды деталей в ai.items должны быть в prices.json.
Итог торгов: "sale": {"state": "sold" | "pending" | "unsold", "usd": 7200}, остальное допишет sale.js.
pending: ставка известна, решение продавца ещё нет. При новой дате торгов итог уходит в "history".
У нового лота с непустой «Историей продаж» на bid.cars заполнить "history": [{"at", "state": "unsold", "usd"}],
старые первыми: по ней приложение ставит пометку «Повторная продажа».
В приложении только лоты страховых. Лот с "insurer": false убирается, его номер попадает в "skip",
чтобы больше не считаться новым. Достаточно передать {"id": ..., "insurer": false}.
"""
import datetime as dt
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"


def main(argv):
    now = dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    data = json.loads(DATA.read_text("utf-8")) if DATA.exists() else {"lots": []}
    parts = json.loads((ROOT / "prices.json").read_text("utf-8"))["parts"]
    lots = {x["id"]: x for x in data["lots"]}
    if argv and not argv[0].startswith("--"):
        new = json.loads(pathlib.Path(argv[0]).read_text("utf-8"))
        data["rate"] = new.get("rate", data.get("rate"))
        skip = set(data.get("skip", []))
        for lot in new["lots"]:
            if lot.get("insurer") is False:
                lots.pop(lot["id"], None)
                skip.add(lot["id"])
                continue
            for code, count in lot.get("ai", {}).get("items", []):
                if code not in parts or count < 1:
                    raise SystemExit(f"{lot['id']}: неизвестная деталь {code}")
            if "sale" in lot and lot["sale"].get("state") not in ("sold", "pending", "unsold"):
                raise SystemExit(f"{lot['id']}: неизвестный итог торгов")
            old = lots.setdefault(lot["id"], {"added": stamp})
            if "sale" in old and lot.get("at", old["at"]) > old["at"]:
                # лот выставлен заново: прошлый итог уходит в историю
                past = old.pop("sale")
                if past["state"] == "pending":
                    past["state"] = "unsold"    # выставлен снова, значит продавец не согласился
                old.setdefault("history", []).append(
                    {"at": old["at"], "state": past["state"], "usd": past.get("usd")})
            old.update(lot)
        data["skip"] = sorted(skip)
        data["checked"] = stamp
    if "--alert" in argv:
        data["alert"] = {"id": stamp, "text": argv[argv.index("--alert") + 1]}
    if "--clear-alert" in argv:
        data.pop("alert", None)
    data["lots"] = sorted(lots.values(), key=lambda x: x["at"])
    data["updated"] = stamp
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    subprocess.run(["node", str(ROOT / "tools" / "sale.js")], check=True)
    print(len(data["lots"]), "лотов")


if __name__ == "__main__":
    main(sys.argv[1:])
