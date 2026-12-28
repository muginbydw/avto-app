"""Добавляет или обновляет лоты в data.json.

python3 tools/merge.py новые.json [--alert "текст" | --clear-alert]
Файл: {"rate": 0.9361, "lots": [{"id": ..., поля лота}]}. Лоты с тем же id дополняются.
Дата торгов "at" всегда в UTC. Коды деталей в ai.items должны быть в prices.json.
"""
import datetime as dt
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
KEEP_DAYS = 14


def main(argv):
    now = dt.datetime.now(dt.timezone.utc)
    stamp = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    data = json.loads(DATA.read_text("utf-8")) if DATA.exists() else {"lots": []}
    parts = json.loads((ROOT / "prices.json").read_text("utf-8"))["parts"]
    lots = {x["id"]: x for x in data["lots"]}
    if argv and not argv[0].startswith("--"):
        new = json.loads(pathlib.Path(argv[0]).read_text("utf-8"))
        data["rate"] = new.get("rate", data.get("rate"))
        for lot in new["lots"]:
            for code, count in lot.get("ai", {}).get("items", []):
                if code not in parts or count < 1:
                    raise SystemExit(f"{lot['id']}: неизвестная деталь {code}")
            old = lots.setdefault(lot["id"], {"added": stamp})
            old.update(lot)
        data["checked"] = stamp
    if "--alert" in argv:
        data["alert"] = {"id": stamp, "text": argv[argv.index("--alert") + 1]}
    if "--clear-alert" in argv:
        data.pop("alert", None)
    limit = (now - dt.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%dT%H:%M:%SZ")
    data["lots"] = sorted((x for x in lots.values() if x["at"] >= limit), key=lambda x: x["at"])
    data["updated"] = stamp
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(len(data["lots"]), "лотов")


if __name__ == "__main__":
    main(sys.argv[1:])
