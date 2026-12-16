import os, random
from flask import Flask, request
import requests

app = Flask(__name__)
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
CHAT_ID = os.environ.get("CHAT_ID", "")

games = {}
puzzle_active = {}
fast_active = {}

def send_msg(chat_id, text, reply_to=None):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": chat_id, "text": text}
    if reply_to: data["reply_to_message_id"] = reply_to
    try: requests.post(url, json=data, timeout=10)
    except: pass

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
    if "message" in data:
        msg = data["message"]
        chat_id = str(msg.get("chat", {}).get("id", ""))
        text = msg.get("text", "").strip()
        msg_id = msg.get("message_id")
        user = msg.get("from", {})
        if user.get("is_bot"): return "ok", 200
        username = user.get("username") or user.get("first_name", "صديقي")
        low = text.lower()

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
            send_msg(chat_id, f"هلا @{username} 👑\nانا ريمي، بوت الألعاب\n\nاكتب:\n`اختبار` - سؤال تداول\n`اكس او` - لعبة XO\n`منو اسرع` - سباق سرعة ⚡", reply_to=msg_id)
            return "ok", 200
    return "ok", 200

@app.route("/", methods=["GET"])
def home():
    return "Reme Games Bot Live 👑"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
