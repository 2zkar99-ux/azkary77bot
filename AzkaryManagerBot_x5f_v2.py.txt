import os
import asyncio
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import logging
from datetime import time as dtime
try:
    from zoneinfo import ZoneInfo
    RIYADH = ZoneInfo("Asia/Riyadh")
except Exception:
    RIYADH = None
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters, ConversationHandler

logging.basicConfig(level=logging.INFO)
TOKEN = os.environ.get("MANAGER_BOT_TOKEN")
CHANNEL_ID = os.environ.get("CHANNEL_ID")

def riyadh_time(h, m=0):
    return dtime(hour=h, minute=m, tzinfo=RIYADH) if RIYADH else dtime(hour=h, minute=m)

def main_keyboard():
    return ReplyKeyboardMarkup([
        ["📝 منشور جديد", "📊 إحصائيات القناة"],
        ["⏰ جدولة منشور", "👀 معاينة القناة"],
        ["❓ مساعدة"],
    ], resize_keyboard=True)

ASK_TEXT, ASK_PHOTO, ASK_BUTTONS, ASK_TIME = range(4)

def parse_buttons(text):
    """صيغة الأزرار:
    كل سطر = صف أزرار
    داخل السطر: زر1 | رابط1 ; زر2 | رابط2
    مثال:
    🌹 أذكار الصباح | https://t.me/Azkary77bot ; 🌙 أذكار المساء | https://t.me/Azkary77bot
    💚 انضمام | https://t.me/Azkary77bot
    """
    if not text or text.strip().lower() in ["بدون","بدون زر","لا","بدون ازرار"]:
        return None
    rows=[]
    for line in text.strip().splitlines():
        line=line.strip()
        if not line: continue
        row=[]
        for part in line.split(";"):
            part=part.strip()
            if not part: continue
            if "|" in part:
                bt, url = [x.strip() for x in part.split("|",1)]
                row.append(InlineKeyboardButton(bt, url=url))
            else:
                row.append(InlineKeyboardButton(part, url="https://t.me/Azkary77bot"))
        if row: rows.append(row)
    return InlineKeyboardMarkup(rows) if rows else None

async def start(update, context):
    await update.message.reply_text("👋 أهلاً بك في بوت مدير قناة أذكاري\n\n📝 منشور منسق: صورة + نص + 3 أزرار\n⏰ جدولة منشور لوقت معين\n📊 إحصائيات القناة\n\nاختر من القائمة 👇", reply_markup=main_keyboard())

async def help_cmd(update, context):
    await update.message.reply_text("❓ الأوامر:\n\n/post - منشور جديد (صورة + نص + أزرار)\n/stats - إحصائيات القناة\n/schedule - جدولة: /schedule 18:00 نص المنشور\n\nصيغة الأزرار:\nكل سطر = صف\nافصل الزرين بنفس السطر بـ ;\nمثال:\n🌹 أذكار الصباح | https://t.me/Azkary77bot ; 🌙 أذكار المساء | https://t.me/Azkary77bot\n💚 انضمام | https://t.me/Azkary77bot", reply_markup=main_keyboard())

async def stats(update, context):
    if not CHANNEL_ID:
        await update.message.reply_text("CHANNEL_ID مو مضبوط في Render"); return
    try:
        chat = await context.bot.get_chat(int(CHANNEL_ID))
        count = await context.bot.get_chat_member_count(int(CHANNEL_ID))
        await update.message.reply_text(f"📊 إحصائيات القناة:\n\n📌 الاسم: {chat.title}\n👥 المشتركين: {count}\n🔗 اليوزر: @{chat.username}", reply_markup=main_keyboard())
    except Exception as e:
        await update.message.reply_text(f"ما قدرت أجيب الإحصائيات: {e}")

async def preview_channel(update, context):
    try:
        chat = await context.bot.get_chat(int(CHANNEL_ID))
        await update.message.reply_text(f"👀 القناة: {chat.title}\nالرابط: https://t.me/{chat.username}")
    except Exception as e:
        await update.message.reply_text(f"خطأ: {e}")

async def post_start(update, context):
    context.user_data.clear()
    await update.message.reply_text("📝 الخطوة 1/4: ارسل نص المنشور اللي تبيه ينزل في القناة:")
    return ASK_TEXT

async def ask_text(update, context):
    context.user_data["post_text"] = update.message.text
    await update.message.reply_text("🖼️ الخطوة 2/4: ارسل صورة المنشور الحين\n\nأو ارسل (بدون) إذا ما تبي صورة:")
    return ASK_PHOTO

async def ask_photo(update, context):
    if update.message.photo:
        context.user_data["post_photo"] = update.message.photo[-1].file_id
        # لو ارسل صورة مع كابشن، خذ الكابشن كنص إذا ما فيه نص
        if update.message.caption and not context.user_data.get("post_text"):
            context.user_data["post_text"] = update.message.caption
    else:
        t=(update.message.text or "").strip()
        if t.lower() not in ["بدون","بدون صورة","لا"]:
            # إذا ارسل نص بدل صورة، اعتبره أنه ما يبي صورة وكمّل
            pass
        context.user_data["post_photo"] = None
    await update.message.reply_text("🔘 الخطوة 3/4: ارسل أزرار المنشور\n\nكل سطر = صف أزرار\nافصل الزرين بنفس السطر بـ ;\n\nانسخ هذا المثال والصقه وعدّل الروابط:\n🌹 أذكار الصباح | https://t.me/Azkary77bot ; 🌙 أذكار المساء | https://t.me/Azkary77bot\n💚 انضمام | https://t.me/Azkary77bot\n\nأو ارسل (بدون) إذا ما تبي أزرار:")
    return ASK_BUTTONS

async def ask_buttons(update, context):
    t=(update.message.text or "").strip()
    kb = parse_buttons(t)
    context.user_data["post_kb"] = kb
    text = context.user_data.get("post_text","")
    photo = context.user_data.get("post_photo")
    await update.message.reply_text("👀 المعاينة:")
    try:
        if photo:
            await update.message.reply_photo(photo=photo, caption=text, reply_markup=kb)
        else:
            await update.message.reply_text(text, reply_markup=kb)
    except Exception as e:
        await update.message.reply_text(f"خطأ في المعاينة: {e}")
    await update.message.reply_text("تبي أنشره الحين؟ ارسل: نعم\nأو ارسل وقت للجدولة مثل: 18:00")
    return ASK_TIME

async def do_publish(context, text, photo, kb):
    if photo:
        await context.bot.send_photo(chat_id=int(CHANNEL_ID), photo=photo, caption=text, reply_markup=kb)
    else:
        await context.bot.send_message(chat_id=int(CHANNEL_ID), text=text, reply_markup=kb)

async def ask_time(update, context):
    t=(update.message.text or "").strip()
    text=context.user_data.get("post_text","")
    photo=context.user_data.get("post_photo")
    kb=context.user_data.get("post_kb")
    if t in ["نعم","ايه","yes","انشر"]:
        try:
            await do_publish(context, text, photo, kb)
            await update.message.reply_text("✅ تم النشر في القناة", reply_markup=main_keyboard())
        except Exception as e:
            await update.message.reply_text(f"خطأ: {e}")
        return ConversationHandler.END
    try:
        hh, mm = [int(x) for x in t.split(":")]
        async def job_send(ctx):
            await do_publish(ctx, text, photo, kb)
        context.application.job_queue.run_daily(job_send, time=riyadh_time(hh, mm), chat_id=int(CHANNEL_ID), name=f"sched-{hh}-{mm}")
        await update.message.reply_text(f"⏰ تمت الجدولة كل يوم الساعة {hh:02d}:{mm:02d} بتوقيت الرياض", reply_markup=main_keyboard())
    except Exception:
        await update.message.reply_text("اكتب (نعم) للنشر الحين، أو وقت مثل 18:00 للجدولة")
        return ASK_TIME
    return ConversationHandler.END

async def schedule_cmd(update, context):
    raw=(update.message.text or "").replace("/schedule","",1).strip()
    if not raw or ":" not in raw:
        await update.message.reply_text("اكتب:\n/schedule 18:00 نص المنشور"); return
    try:
        time_part, text = raw.split(" ",1)
        hh, mm = [int(x) for x in time_part.split(":")]
        async def job_send(ctx):
            await ctx.bot.send_message(chat_id=int(CHANNEL_ID), text=text)
        context.application.job_queue.run_daily(job_send, time=riyadh_time(hh, mm), chat_id=int(CHANNEL_ID), name=f"sched-{hh}-{mm}")
        await update.message.reply_text(f"⏰ تمت الجدولة كل يوم {hh:02d}:{mm:02d} بتوقيت الرياض")
    except Exception as e:
        await update.message.reply_text(f"خطأ: {e}")

async def handle_text(update, context):
    t=update.message.text or ""
    if "منشور" in t:
        return await post_start(update, context)
    if "إحصائيات" in t:
        await stats(update, context)
    elif "جدولة" in t:
        await update.message.reply_text("اكتب:\n/schedule 18:00 نص المنشور")
    elif "معاينة" in t:
        await preview_channel(update, context)
    elif "مساعدة" in t:
        await help_cmd(update, context)
    else:
        await update.message.reply_text("اختر من القائمة 👇", reply_markup=main_keyboard())
    return ConversationHandler.END

async def cancel(update, context):
    await update.message.reply_text("تم الإلغاء ❌", reply_markup=main_keyboard())
    return ConversationHandler.END

async def main():
    if not TOKEN:
        print("ERROR: MANAGER_BOT_TOKEN not set"); return
    app = ApplicationBuilder().token(TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("post", post_start), MessageHandler(filters.Regex("منشور جديد"), post_start)],
        states={
            ASK_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_text)],
            ASK_PHOTO: [MessageHandler(filters.PHOTO | (filters.TEXT & ~filters.COMMAND), ask_photo)],
            ASK_BUTTONS: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_buttons)],
            ASK_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_time)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    app.add_handler(conv)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("schedule", schedule_cmd))
    app.add_handler(CommandHandler("channel", preview_channel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("Manager Bot v2 started...")
    await app.initialize(); await app.start(); await app.updater.start_polling()
    await asyncio.Event().wait()

def _start_web_server():
    port=int(os.environ.get("PORT","10000"))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.send_header("Content-Type","text/plain"); self.end_headers()
            self.wfile.write(b"Manager Bot is running")
        def log_message(self,*a): pass
    try:
        ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
    except Exception as e:
        print("web server error:", e)

if __name__=="__main__":
    threading.Thread(target=_start_web_server, daemon=True).start()
    asyncio.run(main())
