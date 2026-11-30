import os
import asyncio
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import logging
from datetime import time as dtime
try:
    import pytz
    RIYADH = pytz.timezone("Asia/Riyadh")
except Exception:
    RIYADH = None
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO)
TOKEN = os.environ.get("BOT_TOKEN")
CHANNEL_ID = os.environ.get("CHANNEL_ID")
# CHANNEL_ID must be like -100xxxxxxxxxx

# --- Data ---
AZKAR = {
    "morning": ("أذكار الصباح", "• آية الكرسي\n• الإخلاص 3\n• الفلق 3\n• الناس 3\n• أصبحنا وأصبح الملك لله...\n• سبحان الله وبحمده 100"),
    "evening": ("أذكار المساء", "• آية الكرسي\n• الإخلاص 3\n• الفلق 3\n• الناس 3\n• أمسينا وأمسى الملك لله...\n• سبحان الله وبحمده 100"),
    "sleep": ("أذكار النوم", "• باسمك اللهم أموت وأحيا\n• آية الكرسي\n• الإخلاص والفلق والناس\n• سبحان الله 33، الحمد لله 33، الله أكبر 34"),
    "prayer": ("أذكار بعد الصلاة", "• أستغفر الله 3\n• اللهم أنت السلام ومنك السلام\n• سبحان الله 33، الحمد لله 33، الله أكبر 33\n• لا إله إلا الله وحده لا شريك له"),
    "waking": ("أذكار الاستيقاظ", "• الحمد لله الذي أحيانا بعد ما أماتنا وإليه النشور\n• لا إله إلا الله وحده لا شريك له..."),
}
DUAS = ["اللهم إنك عفو تحب العفو فاعف عنا", "ربنا آتنا في الدنيا حسنة وفي الآخرة حسنة وقنا عذاب النار", "اللهم أعنا على ذكرك وشكرك وحسن عبادتك"]
AYAHS = ["﴿أَلَا بِذِكْرِ اللَّهِ تَطْمَئِنُّ الْقُلُوبُ﴾", "﴿فَاذْكُرُونِي أَذْكُرْكُمْ﴾", "﴿وَقُل رَّبِّ زِدْنِي عِلْمًا﴾"]

user_data = {}
tasbeeh = {}

def main_keyboard():
    return ReplyKeyboardMarkup([
        ["🌅 أذكار الصباح", "🌙 أذكار المساء"],
        ["😴 أذكار النوم", "🕌 بعد الصلاة"],
        ["⏰ الاستيقاظ", "📿 السبحة"],
        ["🤲 دعاء اليوم", "📖 آية اليوم", "📊 إحصائياتي"],
    ], resize_keyboard=True)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user_data.setdefault(uid, {"count": 0})
    await update.message.reply_text("🤲 أهلاً بك في بوت الأذكار\nاختر من القائمة 👇", reply_markup=main_keyboard())

async def send_azkar(update, key):
    title, text = AZKAR[key]
    uid = update.effective_user.id
    user_data.setdefault(uid, {"count": 0})
    user_data[uid]["count"] += 1
    kb = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 رجوع", callback_data="back")]])
    await update.message.reply_text(f"*{title}*\n\n{text}", parse_mode="Markdown", reply_markup=kb)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type in ("group", "supergroup"):
        await start_group_mode(update, context)
        return
    t = update.message.text or ""
    uid = update.effective_user.id
    if "الصباح" in t: await send_azkar(update, "morning")
    elif "المساء" in t: await send_azkar(update, "evening")
    elif "النوم" in t: await send_azkar(update, "sleep")
    elif "بعد الصلاة" in t: await send_azkar(update, "prayer")
    elif "الاستيقاظ" in t: await send_azkar(update, "waking")
    elif "السبحة" in t:
        tasbeeh[uid] = tasbeeh.get(uid, 0) + 1
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"📿 سبّح ({tasbeeh[uid]})", callback_data="tasbeeh")],[InlineKeyboardButton("تصفير", callback_data="reset_tasbeeh")]])
        await update.message.reply_text(f"سبحان الله وبحمده\nعددك: {tasbeeh[uid]}", reply_markup=kb)
    elif "دعاء" in t:
        import random; await update.message.reply_text("🤲 دعاء اليوم:\n\n" + random.choice(DUAS))
    elif "آية" in t:
        import random; await update.message.reply_text("📖 آية اليوم:\n\n" + random.choice(AYAHS))
    elif "إحصائيات" in t:
        c = user_data.get(uid, {"count":0})["count"]
        await update.message.reply_text(f"📊 إحصائياتك:\n• أذكار قرأتها: {c}\n• تسبيحات: {tasbeeh.get(uid,0)}")
    else:
        await update.message.reply_text("اختر من القائمة 👇", reply_markup=main_keyboard())

async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    uid = q.from_user.id
    if q.data == "tasbeeh":
        tasbeeh[uid] = tasbeeh.get(uid, 0) + 1
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"📿 سبّح ({tasbeeh[uid]})", callback_data="tasbeeh")],[InlineKeyboardButton("تصفير", callback_data="reset_tasbeeh")]])
        await q.edit_message_text(f"سبحان الله وبحمده\nعددك: {tasbeeh[uid]}", reply_markup=kb)
    elif q.data == "reset_tasbeeh":
        tasbeeh[uid] = 0; await q.edit_message_text("تم تصفير السبحة ✅")
    elif q.data == "back":
        await q.edit_message_text("اختر من القائمة 👇")

# Reminders using JobQueue - no threading, no get_event_loop
async def reminder_morning(context: ContextTypes.DEFAULT_TYPE):
    # JobQueue sends to all known users is not possible without storing chat ids, so we keep jobs per user on start
    pass

async def job_morning(context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=context.job.chat_id, text="🌅 حان وقت أذكار الصباح\nارسل /start واختر أذكار الصباح")
async def job_evening(context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=context.job.chat_id, text="🌙 حان وقت أذكار المساء\nارسل /start واختر أذكار المساء")

async def start_with_jobs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await start_group_mode(update, context):
        return
    await start(update, context)
    chat_id = update.effective_chat.id
    # remove old jobs for this chat
    for job in context.application.job_queue.jobs():
        if job.chat_id == chat_id:
            job.schedule_removal()
    context.application.job_queue.run_daily(job_morning, time=_t(6,0), chat_id=chat_id, name=f"morning-{chat_id}")
    context.application.job_queue.run_daily(job_evening, time=_t(17,0), chat_id=chat_id, name=f"evening-{chat_id}")
    # Channel jobs now scheduled in main() on startup, not here


async def check_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not CHANNEL_ID:
        await update.message.reply_text("❌ CHANNEL_ID مو موجود في Render\nروح Environment وحطه مثل:\nCHANNEL_ID = -100xxxxxxxxxx")
        return
    try:
        await context.bot.send_message(chat_id=int(CHANNEL_ID), text="✅ اختبار - البوت مربوط بالقناة صح\nالنشر التلقائي بيشتغل 6 صباحا و 12 ظهرا و 5 عصرا بتوقيت الرياض")
        await update.message.reply_text(f"✅ نجح الفحص!\nوصل منشور اختبار للقناة\nCHANNEL_ID = {CHANNEL_ID}")
    except Exception as e:
        await update.message.reply_text(f"❌ فشل الفحص\nالسبب: {e}\n\nتأكد من:\n1- CHANNEL_ID يبدأ بـ -100\n2- البوت مشرف في القناة وله صلاحية نشر الرسائل")

async def post_to_channel(context: ContextTypes.DEFAULT_TYPE, text: str):
    if not CHANNEL_ID:
        return
    try:
        await context.bot.send_message(chat_id=int(CHANNEL_ID), text=text)
    except Exception as e:
        print(f"channel post failed: {e}")

def _t(h, m=0):
    return dtime(hour=h, minute=m, tzinfo=RIYADH) if RIYADH else dtime(hour=h, minute=m)

async def job_channel_morning(context: ContextTypes.DEFAULT_TYPE):
    await post_to_channel(context, "🌅 أذكار الصباح\n\nأصبحنا وأصبح الملك لله\n\nافتح الأذكار كاملة من البوت 👇\n@Azkary77bot")
async def job_channel_noon(context: ContextTypes.DEFAULT_TYPE):
    await post_to_channel(context, "☀️ تذكير\n\n﴿أَلَا بِذِكْرِ اللَّهِ تَطْمَئِنُّ الْقُلُوبُ﴾\n\nاذكر الله الآن 👇\n@Azkary77bot")
async def job_channel_evening(context: ContextTypes.DEFAULT_TYPE):
    await post_to_channel(context, "🌙 أذكار المساء\n\nأمسينا وأمسى الملك لله\n\nافتح الأذكار كاملة من البوت 👇\n@Azkary77bot")


# --- Private + Groups mode ---
async def start_group_mode(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_type = update.effective_chat.type
    if chat_type in ("group", "supergroup"):
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🤲 افتح الأذكار في الخاص", url="https://t.me/Azkary77bot?start=group")]])
        await update.message.reply_text(
            "🤲 أهلاً بكم في بوت أذكاري\n\nاضغط الزر تحت وافتح البوت في الخاص، واختار الأذكار اللي تبيها بدون ما تزعج القروب 👇",
            reply_markup=kb
        )
        return True
    return False

async def cmd_sabah(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type in ("group", "supergroup"):
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🌅 افتح أذكار الصباح في الخاص", url="https://t.me/Azkary77bot?start=morning")]])
        await update.message.reply_text("اضغط هنا لأذكار الصباح 👇", reply_markup=kb)
    else:
        await send_azkar(update, "morning")

async def cmd_masa(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.type in ("group", "supergroup"):
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("🌙 افتح أذكار المساء في الخاص", url="https://t.me/Azkary77bot?start=evening")]])
        await update.message.reply_text("اضغط هنا لأذكار المساء 👇", reply_markup=kb)
    else:
        await send_azkar(update, "evening")


async def test_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await post_to_channel(context, "🌙 أذكار المساء (اختبار)\n\nأمسينا وأمسى الملك لله\n\nافتح الأذكار كاملة من البوت 👇\n@Azkary77bot")
    await update.message.reply_text("✅ ارسلت منشور اختبار للقناة، شوف القناة الحين")

async def main():
    if not TOKEN:
        print("ERROR: BOT_TOKEN not set")
        return
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start_with_jobs))
    app.add_handler(CommandHandler("check_channel", check_channel))
    app.add_handler(CommandHandler("sabah", cmd_sabah))
    app.add_handler(CommandHandler("masa", cmd_masa))
    app.add_handler(CommandHandler("azkar", cmd_sabah))
    app.add_handler(CommandHandler("test_post", test_post))
    # FIXED: schedule channel jobs on startup with Riyadh time - no need for /start
    app.job_queue.run_daily(job_channel_morning, time=_t(6,0), name="channel-morning")
    app.job_queue.run_daily(job_channel_noon, time=_t(12,0), name="channel-noon")
    app.job_queue.run_daily(job_channel_evening, time=_t(17,0), name="channel-evening")
    print("Channel jobs scheduled: 6:00, 12:00, 17:00 Asia/Riyadh")
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("Bot started...")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    # keep running forever without get_event_loop in thread
    await asyncio.Event().wait()

def _start_web_server():
    # Render Web Service expects a port - keep-alive server
    port = int(os.environ.get("PORT", "10000"))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.send_header("Content-Type","text/plain"); self.end_headers()
            self.wfile.write(b"Bot is running")
        def log_message(self, *a): pass
    try:
        ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
    except Exception as e:
        print("web server error:", e)

if __name__ == "__main__":
    threading.Thread(target=_start_web_server, daemon=True).start()
    # This is the fix: asyncio.run creates a fresh loop, no get_event_loop() in thread
    asyncio.run(main())
