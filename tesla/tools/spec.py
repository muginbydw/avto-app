"""Записывает заводскую комплектацию лотов: python3 tesla/tools/spec.py строки.txt [названия.txt]

строки.txt: первые строки из spec_page.js, по одной на лот. названия.txt: «код ~ название; ...», нужны только новые коды.
Комплектация ложится в data.json (поле spec), названия опций в options.json. Ёмкость батареи сверяется с заводской.
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
OPTS = ROOT / "options.json"
KWH = {"BTX5": 75, "BTX6": 100, "MT75A": 75, "MT75R": 75, "MT10A": 100, "MT10L": 100,
       "MTS03": 100, "MTS04": 100, "MTS05": 100, "MTS08": 100,
       "BTX4": 90, "MT90A": 90, "MTX03": 100, "MTX05": 100, "MTX06": 100, "MTX07": 100}


def main(argv):
    names = json.loads(OPTS.read_text("utf-8")) if OPTS.exists() else {}
    if len(argv) > 1:
        for part in re.split(r"[;\n]", pathlib.Path(argv[1]).read_text("utf-8")):
            if " ~ " in part:
                code, name = part.split(" ~ ", 1)
                names[code.strip()] = name.strip()
    known = {x["id"]: x for x in json.loads((ROOT / "data.json").read_text("utf-8"))["lots"]}
    lots = []
    for line in pathlib.Path(argv[0]).read_text("utf-8").splitlines():
        if not line.strip():
            continue
        lot, built, price, drive, paint, inside, groups, rest = line.split("|")
        if lot not in known:
            raise SystemExit(f"{lot}: нет в data.json")
        opts = {m[0]: [x for x in m[1].split(",") if x]
                for m in re.findall(r"([СКПЭ]):(.*?)(?= [СКПЭ]:|$)", groups)}
        opts["О"] = [x for x in rest.split(":", 1)[1].split(",") if x]
        codes = [c for g in opts.values() for c in g]
        unknown = [c for c in codes if c not in names and re.fullmatch(r"[A-Z0-9/]+", c)]
        if unknown:
            raise SystemExit(f"{lot}: нет названий для {', '.join(unknown)}")
        clean = lambda s: "" if s == "undefined" else re.sub(r" \([A-Z0-9/]+\)$", "", s)
        spec = {"built": clean(built), "msrp": int(re.sub(r"\D", "", price) or 0), "drive": clean(drive),
                "paint": clean(paint), "interior": clean(inside), "opts": opts}
        new = {"id": lot, "spec": spec}
        kwh = sorted({KWH[c] for c in codes if c in KWH})
        if "BX60" in codes and 75 in kwh:
            kwh = [60]      # батарея 75, но Tesla программно ограничила её до 60
        if len(kwh) == 1 and known[lot].get("kwh") != kwh:
            print(f"{lot}: батарея {known[lot].get('kwh')} исправлена на {kwh}, проверить trim: {known[lot]['trim']}")
            new["kwh"] = kwh
        lots.append(new)
    OPTS.write_text(json.dumps(names, ensure_ascii=False, indent=1, sort_keys=True) + "\n", "utf-8")
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8") as f:
        json.dump({"lots": lots}, f, ensure_ascii=False)
        f.flush()
        subprocess.run([sys.executable, str(ROOT / "tools" / "merge.py"), f.name], check=True)
    print("Комплектация записана:", len(lots))


if __name__ == "__main__":
    main(sys.argv[1:])
