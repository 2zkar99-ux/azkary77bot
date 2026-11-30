import os
import asyncio
import threading
import random
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import time as dtime
from zoneinfo import ZoneInfo
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

logging.basicConfig(level=logging.INFO)
TOKEN = os.environ.get("BOT_TOKEN")
CHANNEL_ID = os.environ.get("CHANNEL_ID", "@Azkary77bot_channel")
# ضع هنا ايدي القناة الصحيح اذا ما كان في Render
# مثال: CHANNEL_ID = "-1001234567890"
RIYADH = ZoneInfo("Asia/Riyadh")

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

def channel_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🌹 أذكار الصباح", url="https://t.me/Azkary77bot"),
         InlineKeyboardButton("🌙 أذكار المساء", url="https://t.me/Azkary77bot")],
        [InlineKeyboardButton("💚 انضمام للقناة", url="https://t.me/Azkary77bot_channel")],
    ])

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
        await update.message.reply_text("🤲 دعاء اليوم:\n\n" + random.choice(DUAS))
    elif "آية" in t:
        await update.message.reply_text("📖 آية اليوم:\n\n" + random.choice(AYAHS))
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

# ===== النشر التلقائي للقناة - توقيت الرياض =====
async def job_channel_morning(context: ContextTypes.DEFAULT_TYPE):
    try:
        title, text = AZKAR["morning"]
        await context.bot.send_message(chat_id=CHANNEL_ID, text=f"🌅 *{title}*\n\n{text}\n\n🕌 أذكاري 💚", parse_mode="Markdown", reply_markup=channel_keyboard())
        print("✅ نشر صباحي في القناة")
    except Exception as e:
        print(f"❌ خطأ نشر صباحي: {e}")

async def job_channel_noon(context: ContextTypes.DEFAULT_TYPE):
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text=f"🤲 *دعاء اليوم*\n\n{random.choice(DUAS)}\n\n📖 *آية اليوم*\n\n{random.choice(AYAHS)}\n\n🕌 أذكاري 💚", parse_mode="Markdown", reply_markup=channel_keyboard())
        print("✅ نشر ظهر في القناة")
    except Exception as e:
        print(f"❌ خطأ نشر ظهر: {e}")

async def job_channel_evening(context: ContextTypes.DEFAULT_TYPE):
    try:
        title, text = AZKAR["evening"]
        await context.bot.send_message(chat_id=CHANNEL_ID, text=f"🌙 *{title}*\n\n{text}\n\n🕌 أذكاري 💚", parse_mode="Markdown", reply_markup=channel_keyboard())
        print("✅ نشر مسائي في القناة")
    except Exception as e:
        print(f"❌ خطأ نشر مسائي: {e}")

async def job_morning(context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=context.job.chat_id, text="🌅 حان وقت أذكار الصباح\nارسل /start واختر أذكار الصباح")
async def job_evening(context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=context.job.chat_id, text="🌙 حان وقت أذكار المساء\nارسل /start واختر أذكار المساء")

async def start_with_jobs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)
    chat_id = update.effective_chat.id
    for job in context.application.job_queue.jobs():
        if job.chat_id == chat_id:
            job.schedule_removal()
    context.application.job_queue.run_daily(job_morning, time=dtime(hour=6, minute=0, tzinfo=RIYADH), chat_id=chat_id, name=f"morning-{chat_id}")
    context.application.job_queue.run_daily(job_evening, time=dtime(hour=17, minute=0, tzinfo=RIYADH), chat_id=chat_id, name=f"evening-{chat_id}")

async def test_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # امر للتجربة فقط: /test_channel يرسل منشور تجريبي للقناة الحين
    await job_channel_morning(context)
    await update.message.reply_text("تم ارسال منشور تجريبي للقناة ✅ افتح القناة وشوفه")

async def main():
    if not TOKEN:
        print("ERROR: BOT_TOKEN not set")
        return
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start_with_jobs))
    app.add_handler(CommandHandler("test_channel", test_channel))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    # جدولة النشر التلقائي للقناة - توقيت الرياض
    jq = app.job_queue
    jq.run_daily(job_channel_morning, time=dtime(hour=6, minute=0, tzinfo=RIYADH), name="channel-morning")
    jq.run_daily(job_channel_noon, time=dtime(hour=12, minute=0, tzinfo=RIYADH), name="channel-noon")
    jq.run_daily(job_channel_evening, time=dtime(hour=17, minute=0, tzinfo=RIYADH), name="channel-evening")
    print("Bot started... channel auto-post: 06:00 / 12:00 / 17:00 Riyadh")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

def _start_web_server():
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
    asyncio.run(main())
