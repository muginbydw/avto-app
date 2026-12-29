"""Бот аукционов Tesla Model S и Model X. Только стандартная библиотека Python 3.9+.

Рядом лежат token.txt (токен от BotFather) и state.json (создаётся сам).
Проверка без отправки сообщений: python bot.py --check
"""
import html
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

DIR = os.path.dirname(os.path.abspath(__file__))
APP = "https://muginbydw.github.io/avto-app/tesla/"
DATA_EVERY = 300          # как часто смотреть новые данные, секунд
REMIND_BEFORE = 3600      # напоминание перед торгами, секунд
SEVERITY = ["", "Мелочи", "Лёгкие", "Средние", "Серьёзные", "Тяжёлые"]


def path(name):
    return os.path.join(DIR, name)


def log(text):
    line = f"{datetime.now():%Y-%m-%d %H:%M:%S} {text}\n"
    name = path("bot.log")
    if os.path.exists(name) and os.path.getsize(name) > 500_000:
        os.replace(name, path("bot.old.log"))
    with open(name, "a", encoding="utf-8") as f:
        f.write(line)


def read_token():
    try:
        with open(path("token.txt"), encoding="utf-8-sig") as f:
            return f.read().strip()
    except FileNotFoundError:
        return ""


def load_state():
    try:
        with open(path("state.json"), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"owner": None, "offset": 0, "seen": None, "reminded": [], "alert": None}


def save_state(state):
    with open(path("state.tmp"), "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    os.replace(path("state.tmp"), path("state.json"))


class TelegramError(Exception):
    def __init__(self, code, text):
        super().__init__(f"Telegram {code}: {text}")
        self.code = code


def call(token, method, **params):
    """Вызов Telegram. Адрес с токеном никогда не попадает в журнал."""
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        json.dumps(params).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=params.get("timeout", 0) + 20) as r:
            return json.load(r)["result"]
    except urllib.error.HTTPError as e:
        try:
            body = json.load(e)
        except ValueError:
            body = {}
        if e.code == 429:
            time.sleep(body.get("parameters", {}).get("retry_after", 5))
        raise TelegramError(e.code, body.get("description", "")) from None


def fetch(name):
    url = f"{APP}{name}?t={int(time.time())}"
    with urllib.request.urlopen(url, timeout=30) as r:
        return json.load(r)


def when(lot):
    return datetime.fromisoformat(lot["at"].replace("Z", "+00:00"))


def local(t):
    """Время в Германии. Базы часовых поясов в Windows нет, поэтому считаем сами."""
    def last_sunday(month):
        d = datetime(t.year, month, 31, 1, tzinfo=timezone.utc)
        return d - timedelta(days=(d.weekday() + 1) % 7)
    return t + timedelta(hours=2 if last_sunday(3) <= t < last_sunday(10) else 1)


def money(v):
    return f"{round(v / 10) * 10:,}".replace(",", "\u00a0")


def repair(lot, parts, rate):
    lo = sum(parts[c][1] * n for c, n in lot["ai"]["items"]) / rate
    hi = sum(parts[c][2] * n for c, n in lot["ai"]["items"]) / rate
    return f"${money(lo)}–{money(hi)}"


def lot_text(lot, parts, rate, head):
    ai = lot["ai"]
    km = f"{lot['km']:,} км".replace(",", "\u00a0") if lot.get("km") else "пробег неизвестен"
    kwh = " или ".join(map(str, lot.get("kwh") or [])) or "?"
    flood = "🔴 <b>УТОПЛЕННИК: машина после наводнения</b>\n" if lot.get("flood") else ""
    who = "страховая" if lot.get("insurer") else "не страховая"
    text = (f"<b>{html.escape(head)}</b>\n{flood}"
            f"{lot['year']} Model {lot.get('model', 'S')}, {html.escape(lot['trim'])}, батарея {kwh} кВт·ч\n"
            f"{lot['auction']}, {html.escape(lot['loc'])}, {km}\n"
            f"Продавец: {who}\n"
            f"Торги: {local(when(lot)):%d.%m в %H:%M}\n\n"
            f"<b>{SEVERITY[ai['severity']]} повреждения.</b> {html.escape(ai['summary'])}\n"
            f"Ремонт: {repair(lot, parts, rate)}")
    if ai.get("risk"):
        text += f"\n\n{html.escape(ai['risk'])}"
    return text


def sale_text(lot, s):
    price = f"${s['usd']:,}".replace(",", "\u00a0") if s.get("usd") else ""
    head = {"sold": f"Продан за {price}", "pending": f"Ставка {price}, решение продавца пока неизвестно",
            "unsold": "Не продан" + (f", ставка {price} не принята" if price else "")}[s["state"]]
    kwh = " или ".join(map(str, lot.get("kwh") or [])) or "?"
    km = f"{lot['km']:,} км".replace(",", "\u00a0") if lot.get("km") else "пробег неизвестен"
    text = (f"<b>{html.escape(head)}</b>\n" + ("🔴 <b>УТОПЛЕННИК</b>\n" if lot.get("flood") else "") +
            f"{lot['year']} Model {lot.get('model', 'S')}, {html.escape(lot['trim'])}, батарея {kwh} кВт·ч\n"
            f"{lot['auction']}, {html.escape(lot['loc'])}, {km}\n\n{html.escape(lot['ai']['summary'])}\n")
    if s.get("landed") and s["state"] != "unsold":
        text += f"\nВ {'Минске' if lot.get('model') == 'X' else 'Клайпеде'} без ремонта: ${money(s['landed'])}"
    if s.get("mean"):
        text += f"\nСредняя за похожие в 2026: ${money(s['mean'])}"
    if s.get("max"):
        text += f"\nПредельная ставка по оценке: ${money(s['max'])}"
    return text


def photo(lot):
    if not lot.get("imgs"):
        return None
    first = lot["imgs"][0]
    if lot.get("iaai"):
        return f"https://vis.iaai.com/resizer?imageKeys={lot['iaai']}~SID~I{first}&width=845&height=633"
    return f"https://cs.copart.com/v1/AUTH_svc.pdoc00001/ids-c-prod-lpp/{first}_ful.jpg"


def button(text, lot=None):
    url = f"{APP}?lot={lot['id']}" if lot else APP
    return {"inline_keyboard": [[{"text": text, "web_app": {"url": url}}]]}


class Bot:
    def __init__(self, token):
        self.token = token
        self.state = load_state()

    def send(self, text, markup=None):
        params = {"chat_id": self.state["owner"], "text": text, "parse_mode": "HTML",
                  "link_preview_options": {"is_disabled": True}}
        if markup:
            params["reply_markup"] = markup
        call(self.token, "sendMessage", **params)

    def send_card(self, text, lot, markup):
        first = photo(lot)
        # Telegram не всегда может забрать фото прямо с аукциона, вторая попытка через сервис картинок
        via = first and "https://images.weserv.nl/?w=1080&output=jpg&url=" + urllib.parse.quote(first[8:], safe="")
        for url in (first, via) if first else ():
            try:
                call(self.token, "sendPhoto", chat_id=self.state["owner"], photo=url, caption=text,
                     parse_mode="HTML", reply_markup=markup)
                return
            except TelegramError as e:
                if e.code != 400:
                    raise
                log(f"Фото {lot['id']} не принято")
        self.send(text, markup)

    def setup(self):
        call(self.token, "setChatMenuButton",
             menu_button={"type": "web_app", "text": "Аукционы", "web_app": {"url": APP}})
        call(self.token, "setMyCommands", commands=[{"command": "start", "description": "Открыть аукционы"}])

    def on_update(self, upd):
        msg = upd.get("message") or {}
        chat = msg.get("chat") or {}
        if chat.get("type") != "private" or not msg.get("text", "").startswith("/start"):
            return
        if self.state["owner"] is None:
            self.state["owner"] = chat["id"]
            save_state(self.state)
        if chat["id"] == self.state["owner"]:
            self.send("Здесь аукционы Tesla Model S и Model X 2017–2020 с Copart и IAAI. "
                      "Напишу о новых лотах, за час до торгов и когда лот продадут.", button("Открыть аукционы"))

    def check_data(self):
        """Новые лоты, напоминания и сообщения о сбоях. Отмечает отправленное сразу."""
        st = self.state
        if st["owner"] is None:
            return
        data = fetch("data.json")
        parts = fetch("prices.json")["parts"]
        rate, now = data["rate"], datetime.now(timezone.utc)

        alert = data.get("alert")
        key = alert["id"] if alert else None
        if key != st["alert"]:
            if alert:
                self.send(html.escape(alert["text"]))
            st["alert"] = key
            save_state(st)

        future = [l for l in data["lots"] if when(l) > now]
        if st["seen"] is None:      # первый запуск: не присылать весь список
            st["seen"] = [l["id"] for l in data["lots"]]
            save_state(st)
            self.send(f"Сейчас в списке предстоящих лотов: {len(future)}.", button("Открыть аукционы"))
        new = [l for l in future if l["id"] not in st["seen"]]
        if len(new) > 8:
            self.send(f"Новых лотов: {len(new)}. Все с оценкой в приложении.", button("Открыть аукционы"))
            st["seen"] += [l["id"] for l in new]
            save_state(st)
            new = []
        for lot in new:
            self.send(lot_text(lot, parts, rate, "Новый лот"), button("Смотреть расчёт", lot))
            st["seen"].append(lot["id"])
            save_state(st)
        for lot in future:
            mark = f"{lot['id']}|{lot['at']}"
            if (when(lot) - now).total_seconds() <= REMIND_BEFORE and mark not in st["reminded"]:
                self.send(lot_text(lot, parts, rate, "Скоро торги"), button("Смотреть расчёт", lot))
                st["reminded"].append(mark)
                save_state(st)
        # ждущий согласия продавца лот может потом смениться на проданный, поэтому итог входит в отметку
        done = st.setdefault("sales", [])
        for lot in data["lots"]:
            # history: лот не продан и уже выставлен на новую дату
            # торги до того, как лот попал в список, не новость
            past = [x for x in lot.get("history") or [] if (now - when(x)).days < 3 and x["at"] >= lot.get("added", "")]
            for s in past + ([{**lot["sale"], "at": lot["at"]}] if lot.get("sale") else []):
                mark = f"{lot['id']}|{s['at'][:10]}|{s['state']}"
                if mark in done:
                    continue
                text = sale_text(lot, s).rstrip()
                if s in past:
                    text += f"\n\nЛот выставлен снова: {local(when(lot)):%d.%m в %H:%M}"
                self.send_card(text, lot, button("Карточка машины", lot))
                done.append(mark)
                save_state(st)
        del done[:-1000]
        if len(st["seen"]) > 2000 or len(st["reminded"]) > 2000:
            st["seen"], st["reminded"] = st["seen"][-1000:], st["reminded"][-1000:]
            save_state(st)

    def run(self):
        self.setup()
        log("Бот запущен")
        next_data = 0
        while True:
            try:
                for upd in self.updates():
                    self.state["offset"] = upd["update_id"] + 1
                    save_state(self.state)
                    self.on_update(upd)
                    next_data = 0
                if time.time() >= next_data:
                    next_data = time.time() + DATA_EVERY
                    self.check_data()
            except TelegramError as e:
                log(str(e))
                if e.code == 401:
                    raise
                time.sleep(10)
            except (OSError, ValueError, KeyError) as e:
                log(f"Сбой: {type(e).__name__}")
                time.sleep(15)

    def updates(self):
        return call(self.token, "getUpdates", timeout=40, offset=self.state["offset"], allowed_updates=["message"])


def main():
    if "--check" in sys.argv:
        data = fetch("data.json")
        print("лотов:", len(data["lots"]), "| токен:", "есть" if read_token() else "нет")
        return
    lock = socket.socket()          # вторая копия не запустится
    try:
        lock.bind(("127.0.0.1", 47613))
    except OSError:
        return
    log("Жду token.txt" if not read_token() else "Старт")
    while True:
        token = read_token()
        if not token:
            time.sleep(10)
            continue
        try:
            Bot(token).run()
        except TelegramError as e:
            log(f"Не могу войти ({e.code}), проверьте token.txt")
        except OSError as e:
            log(f"Нет связи: {type(e).__name__}")
        time.sleep(30)


if __name__ == "__main__":
    main()
