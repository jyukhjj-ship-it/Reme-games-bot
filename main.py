import os, random, threading, time, json
from flask import Flask, request
import requests
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET

app = Flask(__name__)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_IDS = list(dict.fromkeys([c.strip() for c in os.environ.get("CHAT_ID", "").split(",") if c.strip()]))
if not CHAT_IDS and os.environ.get("CHAT_ID", ""):
    CHAT_IDS = [os.environ.get("CHAT_ID", "")]
CHAT_ID = CHAT_IDS[0] if CHAT_IDS else ""
CHANNEL_LINK = "https://t.me/Hjjhhhbk"
PRIVATE_LINK = "https://t.me/Hjjhhhbk"
MAKKAH_TZ = timezone(timedelta(hours=3))
sent_today = set()
games = {}
puzzle_active = {}
fast_active = {}
last_gold_price = {"price": 3623.00}

def send_msg(chat_id, text, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": chat_id, "text": text}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=10)
    except: pass
def send_to_all(text):
    for cid in CHAT_IDS: send_msg(cid, text)

def parse_event_time(raw):
    raw = (raw or "").strip()
    if not raw or "All" in raw or "Tentative" in raw or ":" not in raw: return None
    try: return datetime.strptime(raw, "%I:%M%p")
    except: return None
EXCLUDE_NEWS = ["eia", "bond auction", "tips auction", "cftc", "positions", "gasoline stocks", "heating oil", "distillate", "crude oil inventories", "natural gas", "baker hughes", "api weekly"]
def translate_news(title, country=""):
    t = (title or "").lower().strip()
    if any(k in t for k in EXCLUDE_NEWS):
        return None
    suffix = ""
    if "m/m" in t: suffix = " - شهري"
    elif "y/y" in t or "yoy" in t: suffix = " - سنوي"
    elif "q/q" in t: suffix = " - ربع سنوي"
    elif "annualized" in t: suffix = " - سنوي"
    base = title
    if "continued jobless" in t or "continuing jobless" in t: base = "طلبات البطالة المستمرة"
    elif "initial jobless" in t or "initial claims" in t: base = "طلبات البطالة الجديدة"
    elif "unemployment claims" in t: base = "طلبات البطالة"
    elif "jobless claims" in t: base = "طلبات البطالة"
    elif "unemployment rate" in t: base = "معدل البطالة"
    elif "employment change" in t: base = "تغير التوظيف"
    elif "non-farm" in t or "nonfarm" in t: base = "الوظائف - NFP"
    elif "core pce" in t and "price index" in t: base = "التضخم PCE الاساسي"
    elif "pce price index" in t: base = "التضخم PCE"
    elif "core cpi" in t: base = "التضخم الاساسي"
    elif "cpi" in t: base = "التضخم"
    elif "core ppi" in t: base = "اسعار المنتجين الاساسي"
    elif "ppi" in t: base = "اسعار المنتجين"
    elif "gdp price index" in t: base = "الناتج المحلي - مؤشر الاسعار"
    elif "gdp" in t: base = "الناتج المحلي"
    elif "retail sales" in t: base = "مبيعات التجزئة"
    elif "philly fed" in t or "philadelphia fed" in t: base = "مؤشر فيلادلفيا الصناعي"
    elif "pending home sales" in t: base = "مبيعات المنازل المعلقة"
    elif "existing home sales" in t: base = "مبيعات المنازل القائمة"
    elif "new home sales" in t: base = "مبيعات المنازل الجديدة"
    elif "personal income" in t: base = "الدخل الشخصي"
    elif "personal spending" in t: base = "الانفاق الشخصي"
    elif "personal consumption" in t: base = "الاستهلاك الشخصي"
    elif "building permits" in t: base = "تصاريح البناء"
    elif "housing starts" in t: base = "بدء بناء المنازل"
    elif "core durable" in t: base = "طلبات السلع المعمرة الاساسية"
    elif "durable goods" in t: base = "طلبات السلع المعمرة"
    elif "trade balance" in t: base = "الميزان التجاري"
    elif "current account" in t: base = "الحساب الجاري"
    elif "industrial production" in t: base = "الانتاج الصناعي"
    elif "consumer confidence" in t: base = "ثقة المستهلك"
    elif "uom consumer sentiment" in t or "michigan consumer sentiment" in t: base = "ثقة المستهلك - ميشيغان"
    elif "uom inflation" in t or "michigan inflation" in t: base = "توقعات التضخم - ميشيغان"
    elif "ism manufacturing" in t: base = "مؤشر مديري المشتريات الصناعي"
    elif "ism services" in t: base = "مؤشر مديري المشتريات الخدمي"
    elif "services pmi" in t: base = "مؤشر مديري المشتريات الخدمي"
    elif "manufacturing pmi" in t: base = "مؤشر مديري المشتريات الصناعي"
    elif "composite pmi" in t: base = "مؤشر مديري المشتريات المركب"
    elif "federal funds" in t: base = "الفيدرالي - قرار الفائدة"
    elif "fomc" in t: base = "اجتماع الفيدرالي"
    elif "official bank rate" in t: base = "قرار الفائدة البريطاني"
    elif "boj policy rate" in t or "boj interest rate" in t: base = "قرار الفائدة الياباني"
    elif "boj press conference" in t: base = "مؤتمر بنك اليابان"
    elif "boj monetary policy meeting minutes" in t: base = "محضر اجتماع بنك اليابان"
    elif "main refinancing rate" in t: base = "سعر إعادة التمويل - الأوروبي"
    elif "ecb press conference" in t: base = "مؤتمر البنك الأوروبي"
    elif "ecb monetary policy statement" in t: base = "بيان السياسة النقدية - الأوروبي"
    elif "monetary policy summary" in t: base = "ملخص السياسة النقدية"
    elif "monetary policy statement" in t: base = "بيان السياسة النقدية"
    elif "flash manufacturing" in t: base = "مؤشر مديري المشتريات - الصناعي"
    elif "flash services" in t: base = "مؤشر مديري المشتريات - الخدمي"
    elif "average earnings" in t: base = "متوسط الأجور"
    elif "pmi" in t: base = "مؤشر مديري المشتريات"
    if country: return f"{country} - {base}{suffix}"
    return f"{base}{suffix}"
def parse_num(v):
    try:
        s = str(v).strip().replace("%","").replace(",","").replace("K","").replace("M","")
        if s == "" or s.lower() in ["-","n/a","na"]: return None
        return float(s)
    except: return None
def get_news_result_text(title, actual, forecast, previous):
    a = parse_num(actual); f = parse_num(forecast)
    lines = []
    if previous not in [None, ""]:
        lines.append(f"السابق: {previous}")
    if forecast not in [None, ""]:
        lines.append(f"التقدير: {forecast}")
    if actual not in [None, ""]:
        lines.append(f"الحالي: {actual}")
    if a is None or f is None:
        return "\n".join(lines) if lines else ""
    tl = (title or "").lower()
    inverse = any(k in tl for k in ["unemployment", "jobless", "claims", "البطالة"])
    diff = a - f
    if abs(diff) < 0.0001:
        res = "النتيجة: مثل التقدير ⚪\nيعني محايد للدولار"
    else:
        is_positive = (diff > 0) if not inverse else (diff < 0)
        if is_positive: res = "النتيجة: إيجابي للدولار 🟢\nيعني سلبي للذهب 🔴"
        else: res = "النتيجة: سلبي للدولار 🔴\nيعني إيجابي للذهب 🟢"
    if lines: return "\n".join(lines) + "\n\n" + res
    return res

# ========== حماية الحظر - كاش 3 دقايق ==========
_ff_cache = {"time": None, "raw": []}
def parse_ff_datetime(e):
    for key in ["datetimeUtc", "datetime", "dateTime", "date", "dateUtc"]:
        v = e.get(key)
        if not v: continue
        s = str(v).strip()
        if not s or "T" not in s: continue
        try:
            dt_raw = datetime.fromisoformat(s.replace("Z", "+00:00"))
            if dt_raw.tzinfo is None: dt_raw = dt_raw.replace(tzinfo=timezone.utc)
            return dt_raw.astimezone(MAKKAH_TZ).replace(tzinfo=None)
        except: continue
    du = e.get("dateUtc"); tu = e.get("timeUtc")
    if du and tu:
        try:
            d = datetime.strptime(str(du), "%Y-%m-%d").date()
            ts = str(tu).strip()
            hh, mm = int(ts.split(":")[0]), int(ts.split(":")[1])
            dt_utc = datetime.combine(d, datetime.min.time().replace(hour=hh, minute=mm)).replace(tzinfo=timezone.utc)
            return dt_utc.astimezone(MAKKAH_TZ).replace(tzinfo=None)
        except: pass
    d_raw = e.get("date")
    t_raw = e.get("time") or e.get("timeUtc") or ""
    if d_raw and t_raw:
        try:
            try: d = datetime.strptime(str(d_raw).strip(), "%m-%d-%Y").date()
            except: d = datetime.strptime(str(d_raw).strip(), "%Y-%m-%d").date()
            ts = str(t_raw).strip()
            if "am" in ts.lower() or "pm" in ts.lower():
                tt = datetime.strptime(ts.lower(), "%I:%M%p").time() if ":" in ts else datetime.strptime(ts.lower(), "%I%p").time()
                dt_utc = datetime.combine(d, tt).replace(tzinfo=timezone.utc)
                return dt_utc.astimezone(MAKKAH_TZ).replace(tzinfo=None)
            else:
                parts = ts.split(":")
                hh = int(parts[0]); mm = int(parts[1]) if len(parts) > 1 else 0
                dt_utc = datetime.combine(d, datetime.min.time().replace(hour=hh, minute=mm)).replace(tzinfo=timezone.utc)
                return dt_utc.astimezone(MAKKAH_TZ).replace(tzinfo=None)
        except: pass
    return None
def get_all_news(force_fresh=False):
    global _ff_cache
    now_utc = datetime.utcnow()
    if _ff_cache["time"] and _ff_cache["raw"]:
        elapsed = (now_utc - _ff_cache["time"]).total_seconds()
        if not force_fresh and elapsed < 180:
            return _parse_news_list(_ff_cache["raw"])
        if force_fresh and elapsed < 60:
            return _parse_news_list(_ff_cache["raw"])
    raw_all = []
    for url in ["https://nfs.faireconomy.media/ff_calendar_thisweek.json", "https://nfs.faireconomy.media/ff_calendar_nextweek.json"]:
        try:
            r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 200 and isinstance(r.json(), list): raw_all.extend(r.json())
        except: pass
    if not raw_all:
        for url in ["https://nfs.faireconomy.media/ff_calendar_thisweek.xml", "https://nfs.faireconomy.media/ff_calendar_nextweek.xml"]:
            try:
                r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
                if r.status_code != 200: continue
                root = ET.fromstring(r.content)
                for ev in root.findall("event"):
                    try:
                        t_us = parse_event_time(ev.findtext("time"))
                        if t_us is None: continue
                        d = datetime.strptime(ev.findtext("date"), "%m-%d-%Y").date()
                        dt_makkah = datetime.combine(d, t_us.time()).replace(tzinfo=timezone.utc).astimezone(MAKKAH_TZ).replace(tzinfo=None)
                        raw_all.append({"country": ev.findtext("country"), "impact": ev.findtext("impact"), "title": ev.findtext("title"), "_dt_makkah": dt_makkah, "actual": ev.findtext("actual"), "forecast": ev.findtext("forecast"), "previous": ev.findtext("previous")})
                    except: continue
            except: pass
    if raw_all:
        _ff_cache = {"time": now_utc, "raw": raw_all}
        return _parse_news_list(raw_all)
    elif _ff_cache["raw"]:
        return _parse_news_list(_ff_cache["raw"])
    return []
def _parse_news_list(raw_all):
    days_ar = {"Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الاربعاء","Thursday":"الخميس","Friday":"الجمعة","Saturday":"السبت","Sunday":"الاحد"}
    months_ar = {1:"يناير",2:"فبراير",3:"مارس",4:"ابريل",5:"مايو",6:"يونيو",7:"يوليو",8:"اغسطس",9:"سبتمبر",10:"اكتوبر",11:"نوفمبر",12:"ديسمبر"}
    out = []
    seen = set()
    for e in raw_all:
        try:
            country = (e.get("country") or e.get("currency") or "").strip().upper()
            raw_imp = e.get("impact") or e.get("impactRank") or ""
            if isinstance(raw_imp, int):
                impact = "High" if raw_imp >= 3 else "Medium" if raw_imp == 2 else "Low"
            else:
                imp_s = str(raw_imp).strip().lower()
                if imp_s in ["high", "3", "h"]: impact = "High"
                elif imp_s in ["medium", "med", "2", "m"]: impact = "Medium"
                else: impact = "Low"
            if impact not in ["High","Medium"]: continue
            orig = (e.get("title") or e.get("event") or "").strip()
            if not orig: continue
            orig_low = orig.lower()
            if country != "USD":
                if country not in ["GBP","EUR","JPY"]: continue
                if not any(k in orig_low for k in ["bank rate","refinancing rate","policy rate","press conference","monetary policy","interest rate decision","official bank rate"]): continue
            if "_dt_makkah" in e:
                dt_makkah = e["_dt_makkah"]
            else:
                dt_makkah = parse_ff_datetime(e)
                if dt_makkah is None: continue
            d_makkah = dt_makkah.date()
            norm_title = " ".join(orig.lower().split())
            key = (country, norm_title, str(dt_makkah))
            if key in seen: continue
            seen.add(key)
            day = days_ar.get(d_makkah.strftime("%A"), d_makkah.strftime("%A"))
            date_str = f"{day} {d_makkah.day} {months_ar[d_makkah.month]}"
            h = dt_makkah.hour
            period = "صباحا" if h < 12 else "عصرا" if h < 15 else "مساء"
            time_str = dt_makkah.strftime("%I:%M") + f" {period}"
            title = translate_news(orig, country)
            if title is None: continue
            stars = "⭐⭐⭐" if impact == "High" else "⭐⭐"
            out.append({"date_str": date_str, "title": title, "time_str": time_str, "stars": stars, "dt": dt_makkah, "country": country, "date_key": str(d_makkah), "actual": e.get("actual") or "", "forecast": e.get("forecast") or e.get("forecastValue") or "", "previous": e.get("previous") or ""})
        except: continue
    out.sort(key=lambda x: x["dt"])
    return out
def get_today_news(force_fresh=False):
    now = datetime.utcnow() + timedelta(hours=3)
    out = []
    for x in get_all_news(force_fresh=force_fresh):
        if x["dt"].date() != now.date(): continue
        out.append((x["dt"], x["title"], x["stars"], x.get("actual",""), x.get("forecast",""), x.get("previous","")))
    return out
def build_news_text(items):
    grouped = {}
    for x in items:
        k = (x["date_key"], x["date_str"])
        if k not in grouped:
            grouped[k] = []
        if any(y["time_str"] == x["time_str"] and y["title"] == x["title"] for y in grouped[k]):
            continue
        grouped[k].append(x)
    lines = []
    for k in sorted(grouped.keys(), key=lambda z: z[0]):
        lines.append(f"📅 {k[1]}")
        day_items = sorted(grouped[k], key=lambda y: y["dt"])
        for x in [y for y in day_items if y["stars"] == "⭐⭐⭐"]:
            lines.append(f"{x['stars']} | {x['time_str']}")
            lines.append(f"{x['title']}")
            lines.append("")
        for x in [y for y in day_items if y["stars"] == "⭐⭐"]:
            lines.append(f"{x['stars']} | {x['time_str']}")
            lines.append(f"{x['title']}")
            lines.append("")
    return "\n".join(lines) if lines else "ما فيه اخبار\n"
def check_news_alert():
    now = datetime.utcnow() + timedelta(hours=3)
    news_cached = get_today_news(force_fresh=False)
    need_fresh = False
    for dt, title, stars, actual, forecast, previous in news_cached:
        diff = (dt - now).total_seconds() / 60
        if -3 <= diff <= 35:
            need_fresh = True
            break
    news = get_today_news(force_fresh=True) if need_fresh else news_cached
    for dt, title, stars, actual, forecast, previous in news:
        diff = (dt - now).total_seconds() / 60
        label = "قوي" if stars == "⭐⭐⭐" else "وسط"
        if 25 <= diff <= 35 and f"news-{dt}-{title}" not in sent_today:
            send_to_all(f"حبيبي يا عائلة، اسمعوني زين 👑❤️\n\nباقي نص ساعة بس على خبر {label}\n\n{stars} | الخبر: {title}\nالوقت: اليوم الساعة {dt.strftime('%I:%M %p')}\n\nلا تدخلون الحين، انتظروا، انا معكم ❤️\nريمي معكم 👑")
            sent_today.add(f"news-{dt}-{title}")
        if -2 <= diff <= 0.5 and f"news-result-{dt}-{title}" not in sent_today:
            if not actual: continue
            sent_today.add(f"news-result-{dt}-{title}")
            res_txt = get_news_result_text(title, actual, forecast, previous)
            send_to_all(f"👑 نتيجة الخبر - بنفس الدقيقة 👑\n\n{stars} | {title}\n\n{res_txt}")
        if -15 <= diff <= -5 and f"news-after-{dt}-{title}" not in sent_today:
            send_to_all(f"خلص الخبر يا عائلتي الحلوة 👑❤️\n\n{title} خلص\n\nشفتوا؟ انا قلت لكم انتظروا، عشان احبكم\nالحين السوق بيهدى، تعالوا نحلل مع بعض بهدوء\n\nريمي معكم دايم ❤️👑")
            sent_today.add(f"news-after-{dt}-{title}")
def send_weekly_report_to(chat_id):
    all_n = get_all_news(force_fresh=False)
    if not all_n:
        all_n = get_all_news(force_fresh=True)
    try:
        now = datetime.utcnow() + timedelta(hours=3)
        today = now.date()
        end = today + timedelta(days=7)
        all_n = [x for x in all_n if today <= x["dt"].date() <= end]
    except: pass
    if not all_n:
        txt = "عائلة ريمي - التقرير الأسبوعي الملكي\n\nبتوقيت مكة المكرمة\n----------------\n\nهالاسبوع ما توجد اخبار قوية ولا وسط يا عائلة\n\nالسوق هادي هالاسبوع، حلل وتوكل على ربنا\nلا تستعجل، ولا تتهور، ريمي معكم\n\nانت بعائلة ريمي، انت بامان\n@Hjjhhhbk\n" + CHANNEL_LINK
        send_msg(chat_id, txt); return
    txt = "عائلة ريمي - التقرير الأسبوعي الملكي\nأهم أخبار الدولار لهذا الأسبوع\nبتوقيت مكة المكرمة\n----------------\n" + build_news_text(all_n) + "\n----------------\nلا تدخل وقت الخبر القوي\nانتظر السوق يهدى، بعدين حلل وادخل نظيف\nالوسط يأثر بس خفيف، تداول بحذر\nانت بعائلة ريمي، انت بأمان\nعائلتك معك، ريمي معك\n@Hjjhhhbk\n" + CHANNEL_LINK
    send_msg(chat_id, txt)
def send_weekly_report():
    for cid in CHAT_IDS: send_weekly_report_to(cid); time.sleep(1)
def send_daily_report_to(chat_id):
    try:
        now = datetime.utcnow() + timedelta(hours=3)
        days_ar = {"Monday":"الاثنين","Tuesday":"الثلاثاء","Wednesday":"الاربعاء","Thursday":"الخميس","Friday":"الجمعة","Saturday":"السبت","Sunday":"الاحد"}
        months_ar = {1:"يناير",2:"فبراير",3:"مارس",4:"ابريل",5:"مايو",6:"يونيو",7:"يوليو",8:"اغسطس",9:"سبتمبر",10:"اكتوبر",11:"نوفمبر",12:"ديسمبر"}
        day = days_ar.get(now.strftime("%A"), now.strftime("%A"))
        date_str = f"{day} {now.day} {months_ar[now.month]}"
        all_n = get_all_news(force_fresh=False)
        if not all_n:
            all_n = get_all_news(force_fresh=True)
        today_list = [x for x in all_n if x["dt"].date() == now.date()][:12]
        if not today_list:
            txt = f"عائلة ريمي - التقرير اليومي\n\n{date_str}\nبتوقيت مكة\n----------------\n\nاليوم ما توجد اخبار قوية ولا وسط يا عائلة\n\nالسوق هادي اليوم، حلل وتوكل على ربنا\nلا تستعجل، ولا تتهور\nرزقك مكتوب، وربنا معك\n\nريمي معكم، وعائلة ريمي معكم\n\nانت بعائلة ريمي، انت بامان\n@Hjjhhhbk"
            send_msg(chat_id, txt); return
        txt = f"عائلة ريمي - التقرير اليومي\n\n{date_str}\nبتوقيت مكة\n----------------\n" + build_news_text(today_list) + "\n----------------\nلا تدخل وقت الخبر القوي\nانتظر السوق يهدى، بعدين حلل وادخل نظيف\n\nانت بعائلة ريمي، انت بامان\n@Hjjhhhbk"
        send_msg(chat_id, txt)
    except Exception as e:
        print(f"daily error: {e}")
        send_msg(chat_id, "عائلة ريمي - التقرير اليومي\n\nاليوم ما توجد اخبار قوية ولا وسط يا عائلة\n\nالسوق هادي اليوم، حلل وتوكل على ربنا\nلا تستعجل، ولا تتهور\n\nريمي معكم")
def send_daily_report():
    for cid in CHAT_IDS: send_daily_report_to(cid); time.sleep(1)
def get_gold_price():
    try:
        r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/XAUUSD=X", timeout=5, headers={"User-Agent": "Mozilla/5.0"})
        p = float(r.json()["chart"]["result"][0]["meta"]["regularMarketPrice"])
        if 3000 < p < 5000:
            last_gold_price["price"] = p
            return p
    except: pass
    try:
        r = requests.get("https://api.gold-api.com/price/XAU", timeout=5)
        p = float(r.json().get("price", 0))
        if 3000 < p < 5000:
            last_gold_price["price"] = p
            return p
    except: pass
    return last_gold_price["price"]
def fmt_price(p):
    if p is None: p = last_gold_price["price"]
    return f"{p:,.2f}"
def send_gold_analysis(chat_id):
    try:
        price = get_gold_price()
        r2 = round(price + 30, 2); r1 = round(price + 15, 2); s1 = round(price - 15, 2); s2 = round(price - 30, 2)
        send_msg(chat_id, f"👑 تحليل ريمي 👑\n\nالذهب الحين: {fmt_price(price)}\nالترند: عرضي ⚪\n\n🔴 مقاومة 2: {fmt_price(r2)}\n🔴 مقاومة 1: {fmt_price(r1)}\n\n🟢 دعم 1: {fmt_price(s1)}\n🟢 دعم 2: {fmt_price(s2)}\n\nراقبوا المستويات، لا تستعجلون ❤️\nريمي معكم 👑")
    except: pass
def plan_loop():
    while True:
        try:
            now = datetime.utcnow() + timedelta(hours=3)
            if now.weekday() in [0,1,2,3,4] and now.hour == 7 and now.minute == 0 and f"{now.date()}-daily" not in sent_today:
                send_daily_report()
                sent_today.add(f"{now.date()}-daily")
            if now.weekday() == 6 and now.hour == 9 and now.minute == 30 and f"{now.date()}-weekly" not in sent_today:
                send_weekly_report()
                sent_today.add(f"{now.date()}-weekly")
            check_news_alert()
        except: pass
        time.sleep(10)
threading.Thread(target=plan_loop, daemon=True).start()
PUZZLES = [
    {"q": "حزورة ريمي 👑\nشي اذا ما حطيته، ممكن تخسر كل فلوسك بصفقة وحدة؟ وش هو؟", "a": ["ستوب", "ستوب لوز", "وقف الخسارة", "وقف", "الستوب"]},
    {"q": "حزورة ريمي 👑\nشي اخضر معناه صعد، واحمر معناه نزل؟ وش هو؟", "a": ["شمعة", "الشمعة", "شموع", "الشموع"]},
    {"q": "حزورة ريمي 👑\nتشتري رخيص وتبيع غالي، وش اسم هالشغلة؟", "a": ["تداول", "التداول", "صفقة", "تجارة"]},
    {"q": "حزورة ريمي 👑\nشي لازم يكون عندك قبل ما تدخل صفقة، ولا تدخل وانت معصب؟", "a": ["صبر", "الصبر", "خطة", "ادارة", "ادارة راس المال"]},
    {"q": "حزورة ريمي 👑\nاذا السعر كسره لفوق، نقول راح يصعد اكثر؟ وش اسمه؟", "a": ["مقاومة", "المقاومة", "كسر", "اختراق"]},
    {"q": "حزورة ريمي 👑\nاذا السعر نزل له ورد، نقول هذا...؟", "a": ["دعم", "الدعم"]},
    {"q": "حزورة ريمي 👑\nشي يخليك تربح كثير، بس يخليك تخسر كثير بعد، وش هو؟", "a": ["رافعة", "الرافعة", "لوت", "ليفرج"]},
    {"q": "حزورة ريمي 👑\nافضل معدن يتداوله ريمي؟", "a": ["ذهب", "الذهب"]},
    {"q": "حزورة ريمي 👑\nاذا دخلت صفقة وربحت، وش نقول لك؟", "a": ["مبروك", "ربحت", "كفو", "بطل"]},
    {"q": "حزورة ريمي 👑\nشي تسويه قبل ما تدخل صفقة، تشوف الشارت وتفكر؟", "a": ["تحليل", "التحليل", "دراسة"]},
]
FAST_WORDS = ["ذهب", "ريمي", "عائلة", "صفقة", "بطل", "صبر", "ربح", "تداول", "قمر", "اسد"]
def xo_board(b):
    em = {" ": "⬜", "X": "❌", "O": "⭕"}
    return f"{em[b[0]]} {em[b[1]]} {em[b[2]]}\n{em[b[3]]} {em[b[4]]} {em[b[5]]}\n{em[b[6]]} {em[b[7]]} {em[b[8]]}\n\nاكتب رقم 1-9 عشان تلعب"
def xo_check(b):
    wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    for a,c,d in wins:
        if b[a] != " " and b[a]==b[c]==b[d]:
            return b[a]
    if " " not in b: return "تعادل"
    return None
@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.get_json(force=True, silent=True) or {}
    # يقبل message و channel_post - مخفي + غير مخفي
    msg = data.get("message") or data.get("channel_post") or data.get("edited_message") or {}
    if msg:
        chat_id = str(msg.get("chat", {}).get("id", ""))
        text = msg.get("text", "").strip()
        msg_id = msg.get("message_id")
        user = msg.get("from", {}) or msg.get("sender_chat", {}) or {}
        if isinstance(user, dict) and user.get("is_bot"): return "ok", 200
        if isinstance(user, dict):
            username = user.get("username") or user.get("title") or user.get("first_name", "صديقي")
        else:
            username = str(user)
        low = text.lower()
        if low in ["تقرير", "التقرير", "التقرير الاسبوعي", "تقرير الاسبوعي", "تقرير اخبار", "تقرير الاسبوع"]:
            send_weekly_report_to(chat_id); return "ok", 200
        if low in ["تقرير يومي", "التقرير اليومي", "تقرير اليوم"]:
            send_daily_report_to(chat_id); return "ok", 200
        if low in ["تحليل", "التحليل", "تحليل الذهب", "تحليل اليوم"]:
            send_msg(chat_id, "جاري التحليل... 👑")
            send_gold_analysis(chat_id); return "ok", 200
        if low in ["حزورة", "حزوره", "/حزورة", "لغز", "اختبار", "اسئلة", "سؤال", "تداول"]:
            pz = random.choice(PUZZLES)
            puzzle_active[chat_id] = pz
            send_msg(chat_id, pz["q"] + "\n\nيلا يا عائلة، منو يعرف؟", reply_to=msg_id)
            return "ok", 200
        if low in ["اكس او", "xo", "/xo", "اكس", "لعبة"]:
            games[chat_id] = {"board": [" "]*9, "turn": "X"}
            send_msg(chat_id, "لعبة اكس او بدت 👑🔥\nانتو فريق ❌ وفريق ⭕\nاكتب رقم 1-9 عشان تلعب\n\n" + xo_board(games[chat_id]["board"]), reply_to=msg_id)
            return "ok", 200
        if low in ["منو اسرع", "اسرع", "/اسرع", "سرعة"]:
            w = random.choice(FAST_WORDS)
            fast_active[chat_id] = w
            send_msg(chat_id, f"منو اسرع ⚡🔥\nاول واحد يكتب `{w}` يفوز!\nيلا بسرعة", reply_to=msg_id)
            return "ok", 200
        if chat_id in fast_active and text == fast_active[chat_id]:
            send_msg(chat_id, f"اسرع واحد 👑⚡\n@{username} انت الاسرع، انت بطل السرعة!\nكفووو 🔥", reply_to=msg_id)
            del fast_active[chat_id]
            return "ok", 200
        if chat_id in puzzle_active:
            pz = puzzle_active[chat_id]
            if any(a in low for a in [x.lower() for x in pz["a"]]):
                send_msg(chat_id, f"صحححح 👑🔥🔥\n@{username} انت بطل اليوم!\nحليت سؤال التداول، انت ذكي", reply_to=msg_id)
                del puzzle_active[chat_id]
                return "ok", 200
        if chat_id in games and text.isdigit() and 1 <= int(text) <= 9:
            g = games[chat_id]
            idx = int(text)-1
            if g["board"][idx] == " ":
                g["board"][idx] = g["turn"]
                winner = xo_check(g["board"])
                if winner:
                    if winner == "تعادل":
                        send_msg(chat_id, "تعادل! 👑\nكلكم ابطال، يلا لعبة ثانية؟ اكتب `اكس او`", reply_to=msg_id)
                    else:
                        send_msg(chat_id, f"فاز فريق {winner} 👑🔥\n@{username} هو اللي جاب الفوز!\n\n" + xo_board(g["board"]), reply_to=msg_id)
                    del games[chat_id]
                else:
                    g["turn"] = "O" if g["turn"]=="X" else "X"
                    send_msg(chat_id, f"دور فريق {g['turn']} الحين\n@{username} لعب صح 🔥\n\n" + xo_board(g["board"]), reply_to=msg_id)
                return "ok", 200
        if low in ["/start", "هلا", "السلام عليكم"]:
            send_msg(chat_id, f"هلا @{username} 👑\nانا ريمي، بوت الألعاب\n\nاكتب:\n`اختبار` - سؤال تداول\n`اكس او` - لعبة XO\n`منو اسرع` - سباق سرعة ⚡\n`تقرير` - التقرير الاسبوعي\n`تقرير يومي` - تقرير اليوم\n`تحليل` - تحليل الذهب", reply_to=msg_id)
            return "ok", 200
    return "ok", 200
@app.route("/", methods=["GET"])
def home():
    return "Reme Games Bot Live 👑"
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
