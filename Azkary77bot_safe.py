
# ============================================================
# بوت أذكاري - Azkary77bot - نسخة مطورة من الصفر
# المميزات:
# - أذكار الصباح / المساء / النوم / بعد الصلاة / الاستيقاظ
# - عداد تسبيح مع حفظ التقدم
# - دعاء اليوم + آية اليوم
# - تخصيص أوقات الأذكار
# - أزرار تفاعلية + لوحة تحكم
# ============================================================

import logging, json, os, random
from datetime import time as dtime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes, MessageHandler, filters

import os
TOKEN = os.getenv("BOT_TOKEN", "")
if not TOKEN:
    print("❌ حط التوكن في متغير BOT_TOKEN")
    exit()
DATA_FILE = "users.json"

logging.basicConfig(level=logging.INFO)

# ---------------- بيانات الأذكار ----------------
AZKAR = {
    "morning": [
        ("آية الكرسي", "اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ... (كاملة في المصحف)"),
        ("سورة الإخلاص - 3 مرات", "قُلْ هُوَ اللَّهُ أَحَدٌ..."),
        ("سورة الفلق - 3 مرات", "قُلْ أَعُوذُ بِرَبِّ الْفَلَقِ..."),
        ("سورة الناس - 3 مرات", "قُلْ أَعُوذُ بِرَبِّ النَّاسِ..."),
        ("أصبحنا وأصبح الملك لله", "أَصْبَحْنَا وَأَصْبَحَ الْمُلْكُ لِلَّهِ، وَالْحَمْدُ لِلَّهِ..."),
        ("سيد الاستغفار", "اللَّهُمَّ أَنْتَ رَبِّي لَا إِلَهَ إِلَّا أَنْتَ، خَلَقْتَنِي وَأَنَا عَبْدُكَ..."),
        ("سبحان الله وبحمده - 100 مرة", "سُبْحَانَ اللَّهِ وَبِحَمْدِهِ"),
    ],
    "evening": [
        ("آية الكرسي", "اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ..."),
        ("سورة الإخلاص - 3 مرات", "قُلْ هُوَ اللَّهُ أَحَدٌ..."),
        ("سورة الفلق - 3 مرات", "قُلْ أَعُوذُ بِرَبِّ الْفَلَقِ..."),
        ("سورة الناس - 3 مرات", "قُلْ أَعُوذُ بِرَبِّ النَّاسِ..."),
        ("أمسينا وأمسى الملك لله", "أَمْسَيْنَا وَأَمْسَى الْمُلْكُ لِلَّهِ، وَالْحَمْدُ لِلَّهِ..."),
        ("أعوذ بكلمات الله التامات - 3 مرات", "أَعُوذُ بِكَلِمَاتِ اللَّهِ التَّامَّاتِ مِنْ شَرِّ مَا خَلَقَ"),
        ("بسم الله الذي لا يضر - 3 مرات", "بِسْمِ اللَّهِ الَّذِي لَا يَضُرُّ مَعَ اسْمِهِ شَيْءٌ فِي الْأَرْضِ وَلَا فِي السَّمَاءِ وَهُوَ السَّمِيعُ الْعَلِيمُ"),
    ],
    "sleep": [
        ("باسمك اللهم أموت وأحيا", "بِاسْمِكَ اللَّهُمَّ أَمُوتُ وَأَحْيَا"),
        ("آية الكرسي", "اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ..."),
        ("سورة الملك", "تَبَارَكَ الَّذِي بِيَدِهِ الْمُلْكُ... (اقرأها كاملة)"),
        ("سبحان الله 33 - الحمد لله 33 - الله أكبر 34", "سُبْحَانَ اللَّهِ، الْحَمْدُ لِلَّهِ، اللَّهُ أَكْبَرُ"),
    ],
    "after_prayer": [
        ("أستغفر الله - 3 مرات", "أَسْتَغْفِرُ اللَّهَ، أَسْتَغْفِرُ اللَّهَ، أَسْتَغْفِرُ اللَّهَ"),
        ("اللهم أنت السلام", "اللَّهُمَّ أَنْتَ السَّلَامُ وَمِنْكَ السَّلَامُ تَبَارَكْتَ يَا ذَا الْجَلَالِ وَالْإِكْرَامِ"),
        ("سبحان الله 33", "سُبْحَانَ اللَّهِ"),
        ("الحمد لله 33", "الْحَمْدُ لِلَّهِ"),
        ("الله أكبر 33", "اللَّهُ أَكْبَرُ"),
        ("لا إله إلا الله وحده لا شريك له", "لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ، لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ"),
    ],
    "wake": [
        ("الحمد لله الذي أحيانا", "الْحَمْدُ لِلَّهِ الَّذِي أَحْيَانَا بَعْدَ مَا أَمَاتَنَا وَإِلَيْهِ النُّشُورُ"),
    ]
}

DUAS = [
    "اللهم إنك عفو تحب العفو فاعف عني",
    "اللهم ارزقني راحة البال وطمأنينة القلب",
    "اللهم اجعل هذا اليوم خيراً من أمسه",
    "يا رب، اكتب لي في هذا اليوم توفيقاً وتيسيراً",
    "اللهم إني أسألك الجنة وما قرب إليها من قول وعمل",
    "اللهم اشفِ مرضانا وارحم موتانا واغفر لنا",
    "اللهم ارزقني من حيث لا أحتسب وبارك لي فيما رزقتني",
]

AYAT = [
    ("أَلَا بِذِكْرِ اللَّهِ تَطْمَئِنُّ الْقُلُوبُ", "الرعد - 28"),
    ("وَقُل رَّبِّ زِدْنِي عِلْمًا", "طه - 114"),
    ("إِنَّ مَعَ الْعُسْرِ يُسْرًا", "الشرح - 6"),
    ("وَمَن يَتَّقِ اللَّهَ يَجْعَل لَّهُ مَخْرَجًا", "الطلاق - 2"),
    ("رَبِّ اشْرَحْ لِي صَدْرِي", "طه - 25"),
]

TASBEEH = {
    "subhan": "سُبْحَانَ اللَّهِ",
    "hamd": "الْحَمْدُ لِلَّهِ",
    "akbar": "اللَّهُ أَكْبَرُ",
    "istighfar": "أَسْتَغْفِرُ اللَّهَ",
    "salawat": "اللَّهُمَّ صَلِّ عَلَى مُحَمَّدٍ",
}

# ---------------- حفظ المستخدمين ----------------
def load_users():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f: return json.load(f)
    return {}

def save_users(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=2)

def get_user(uid):
    users = load_users()
    uid = str(uid)
    if uid not in users:
        users[uid] = {"morning_time": "06:00", "evening_time": "17:00", "active": True, "mode": "full", "tasbeeh": {k:0 for k in TASBEEH}, "total": 0}
        save_users(users)
    return users[uid]

def update_user(uid, data):
    users = load_users(); users[str(uid)] = data; save_users(users)

# ---------------- لوحات الأزرار ----------------
def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌅 أذكار الصباح", callback_data="azkar_morning"), InlineKeyboardButton("🌙 أذكار المساء", callback_data="azkar_evening")],
        [InlineKeyboardButton("🛏️ أذكار النوم", callback_data="azkar_sleep"), InlineKeyboardButton("🕌 بعد الصلاة", callback_data="azkar_after_prayer")],
        [InlineKeyboardButton("🌞 أذكار الاستيقاظ", callback_data="azkar_wake"), InlineKeyboardButton("📿 عداد التسبيح", callback_data="tasbeeh_menu")],
        [InlineKeyboardButton("🤲 دعاء اليوم", callback_data="dua_today"), InlineKeyboardButton("📖 آية اليوم", callback_data="aya_today")],
        [InlineKeyboardButton("⚙️ الإعدادات", callback_data="settings"), InlineKeyboardButton("📊 إحصائياتي", callback_data="stats")],
    ])

def tasbeeh_keyboard():
    rows = []
    for key, name in TASBEEH.items():
        rows.append([InlineKeyboardButton(f"{name} +1", callback_data=f"tasbeeh_{key}")])
    rows.append([InlineKeyboardButton("🔄 تصفير الكل", callback_data="tasbeeh_reset")])
    rows.append([InlineKeyboardButton("🏠 الرئيسية", callback_data="home")])
    return InlineKeyboardMarkup(rows)

def settings_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⏰ وقت الصباح: 06:00", callback_data="set_morning"), InlineKeyboardButton("🌙 وقت المساء: 17:00", callback_data="set_evening")],
        [InlineKeyboardButton("📖 الوضع: كامل / مختصر", callback_data="toggle_mode")],
        [InlineKeyboardButton("⏸️ إيقاف التذكير اليوم", callback_data="pause_today"), InlineKeyboardButton("▶️ تشغيل التذكير", callback_data="resume")],
        [InlineKeyboardButton("🏠 الرئيسية", callback_data="home")],
    ])

# ---------------- الأوامر ----------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    get_user(update.effective_user.id)
    text = """🌿 **أهلاً بك في بوت أذكاري المطور**

📿 أذكار يومية تريح القلب وتُنير الطريق

اختر من القائمة 👇
صباحًا ومساءً | بعد الصلاة | النوم | تسبيح

🕊️ #أذكاري"""
    await update.message.reply_text(text, reply_markup=main_keyboard(), parse_mode="Markdown")

async def settings_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⚙️ **الإعدادات**\nتحكم في أوقات الأذكار والوضع:", reply_markup=settings_keyboard(), parse_mode="Markdown")

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = get_user(update.effective_user.id)
    total = u.get("total", 0)
    tas = "\n".join([f"{TASBEEH[k]}: {v}" for k,v in u.get("tasbeeh", {}).items()])
    await update.message.reply_text(f"📊 **إحصائياتك**\n\nمجموع التسبيحات: {total}\n\n{tas}", parse_mode="Markdown", reply_markup=main_keyboard())

# ---------------- أزرار ----------------
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    data = q.data; uid = q.from_user.id; user = get_user(uid)

    if data == "home":
        await q.edit_message_text("🌿 **أذكاري - القائمة الرئيسية**", reply_markup=main_keyboard(), parse_mode="Markdown"); return

    if data.startswith("azkar_"):
        key = data.replace("azkar_", "")
        titles = {"morning":"🌅 أذكار الصباح","evening":"🌙 أذكار المساء","sleep":"🛏️ أذكار النوم","after_prayer":"🕌 أذكار بعد الصلاة","wake":"🌞 أذكار الاستيقاظ"}
        items = AZKAR.get(key, [])
        if user.get("mode") == "short": items = items[:3]
        txt = f"{titles.get(key,'')}\n\n"
        for i,(t, body) in enumerate(items, 1):
            txt += f"**{i}. {t}**\n{body}\n\n"
        txt += "✅ تم - اضغط تم إذا قرأتها"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("✅ تم، جزاك الله خير", callback_data="done")],[InlineKeyboardButton("🏠 الرئيسية", callback_data="home")]])
        await q.edit_message_text(txt, reply_markup=kb, parse_mode="Markdown"); return

    if data == "done":
        await q.edit_message_text("🤲 تقبل الله منك، وجعل يومك مباركاً 🌿\n\nهل تريد دعاءً آخر؟", reply_markup=main_keyboard()); return

    if data == "tasbeeh_menu":
        tas = user.get("tasbeeh", {})
        txt = "📿 **عداد التسبيح**\n\n" + "\n".join([f"{TASBEEH[k]}: {v}" for k,v in tas.items()])
        await q.edit_message_text(txt, reply_markup=tasbeeh_keyboard(), parse_mode="Markdown"); return

    if data.startswith("tasbeeh_"):
        key = data.replace("tasbeeh_", "")
        if key == "reset":
            user["tasbeeh"] = {k:0 for k in TASBEEH}; update_user(uid, user)
            await q.edit_message_text("🔄 تم تصفير العداد", reply_markup=tasbeeh_keyboard()); return
        user["tasbeeh"][key] = user["tasbeeh"].get(key,0)+1; user["total"] = user.get("total",0)+1; update_user(uid, user)
        tas = user["tasbeeh"]
        txt = f"📿 **{TASBEEH[key]}**\n\nعددك الآن: {tas[key]}\nمجموعك الكلي: {user['total']}\n\nاستمر، فكل تسبيحة نور ✨"
        await q.edit_message_text(txt, reply_markup=tasbeeh_keyboard(), parse_mode="Markdown"); return

    if data == "dua_today":
        await q.edit_message_text(f"🤲 **دعاء اليوم**\n\n{random.choice(DUAS)}\n\nاللهم آمين 🤲", reply_markup=main_keyboard(), parse_mode="Markdown"); return

    if data == "aya_today":
        aya, src = random.choice(AYAT)
        await q.edit_message_text(f"📖 **آية اليوم**\n\n{aya}\n\n— {src}", reply_markup=main_keyboard(), parse_mode="Markdown"); return

    if data == "settings":
        await q.edit_message_text("⚙️ **الإعدادات**", reply_markup=settings_keyboard(), parse_mode="Markdown"); return

    if data == "stats":
        total = user.get("total",0)
        tas = "\n".join([f"{TASBEEH[k]}: {v}" for k,v in user.get("tasbeeh",{}).items()])
        await q.edit_message_text(f"📊 **إحصائياتك**\n\nمجموع التسبيحات: {total}\n\n{tas}", reply_markup=main_keyboard(), parse_mode="Markdown"); return

    if data == "toggle_mode":
        user["mode"] = "short" if user.get("mode")=="full" else "full"; update_user(uid, user)
        await q.edit_message_text(f"تم التغيير ✅ الوضع الحالي: {'مختصر' if user['mode']=='short' else 'كامل'}", reply_markup=settings_keyboard()); return

    if data == "pause_today":
        user["active"] = False; update_user(uid, user)
        await q.edit_message_text("⏸️ تم إيقاف تذكير اليوم، بكرا نرجع نذكرك إن شاء الله 🌿", reply_markup=main_keyboard()); return
    if data == "resume":
        user["active"] = True; update_user(uid, user)
        await q.edit_message_text("▶️ تم تشغيل التذكير من جديد ✅", reply_markup=main_keyboard()); return

# ---------------- تذكير تلقائي ----------------
async def send_auto(context: ContextTypes.DEFAULT_TYPE):
    users = load_users()
    for uid, u in users.items():
        if not u.get("active", True): continue
        # يرسل صباح ومساء - التوقيت يضبط من JobQueue
        try:
            await context.bot.send_message(chat_id=int(uid), text="🌿 حان وقت أذكارك\nافتح البوت وابدأ يومك بذكر الله", reply_markup=main_keyboard())
        except: pass

async def morning_job(context: ContextTypes.DEFAULT_TYPE):
    await send_auto(context)
async def evening_job(context: ContextTypes.DEFAULT_TYPE):
    await send_auto(context)

# ---------------- تشغيل ----------------
def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("settings", settings_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    # وظائف مجدولة - بتوقيت السعودية
    # ملاحظة: غير الوقت هنا حسب ما تبي
    if app.job_queue:
        app.job_queue.run_daily(morning_job, time=dtime(hour=6, minute=0))
        app.job_queue.run_daily(evening_job, time=dtime(hour=17, minute=0))
    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
