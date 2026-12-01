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

ASK_TEXT, ASK_BUTTON, ASK_TIME, ASK_PHOTO = range(4)

async def start(update, context):
    await update.message.reply_text("👋 أهلاً بك في بوت مدير قناة أذكاري\n\n📝 منشور منسق بأزرار وروابط\n⏰ جدولة منشور لوقت معين\n📊 إحصائيات القناة\n\nاختر من القائمة 👇", reply_markup=main_keyboard())

async def help_cmd(update, context):
    await update.message.reply_text("❓ الأوامر:\n\n/post - منشور جديد\n/stats - إحصائيات القناة\n/schedule - جدولة: /schedule 18:00 نص المنشور\n\nلمنشور سريع:\n/post نص المنشور | نص الزر | رابط الزر", reply_markup=main_keyboard())

async def stats(update, context):
    if not CHANNEL_ID:
        await update.message.reply_text("CHANNEL_ID مو مضبوط في Render")
        return
    try:
        chat = await context.bot.get_chat(int(CHANNEL_ID))
        count = await context.bot.get_chat_member_count(int(CHANNEL_ID))
        await update.message.reply_text(f"📊 إحصائيات القناة:\n\n📌 الاسم: {chat.title}\n👥 المشتركين: {count}\n🔗 اليوزر: @{chat.username}\n📝 الوصف: {chat.description or 'ما فيه وصف'}", reply_markup=main_keyboard())
    except Exception as e:
        await update.message.reply_text(f"ما قدرت أجيب الإحصائيات: {e}\nتأكد إن البوت مشرف في القناة")

async def preview_channel(update, context):
    try:
        chat = await context.bot.get_chat(int(CHANNEL_ID))
        await update.message.reply_text(f"👀 القناة: {chat.title}\nالرابط: https://t.me/{chat.username}")
    except Exception as e:
        await update.message.reply_text(f"خطأ: {e}")

async def post_cmd(update, context):
    raw = update.message.text or ""
    content = raw.replace("/post", "", 1).strip()
    if not content:
        await update.message.reply_text("ارسل:\n/post نص المنشور | نص الزر | رابط الزر")
        return
    parts = [p.strip() for p in content.split("|")]
    text = parts[0]
    kb = None
    if len(parts) >= 3:
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(parts[1], url=parts[2])]])
    try:
        await context.bot.send_message(chat_id=int(CHANNEL_ID), text=text, reply_markup=kb)
        await update.message.reply_text("✅ تم النشر في القناة", reply_markup=main_keyboard())
    except Exception as e:
        await update.message.reply_text(f"ما قدرت أنشر: {e}")

async def post_start(update, context):
    await update.message.reply_text("📝 ارسل نص المنشور اللي تبيه ينزل في القناة:")
    return ASK_TEXT

async def ask_text(update, context):
    context.user_data["post_text"] = update.message.text
    await update.message.reply_text("🔘 الحين ارسل زر المنشور:\nنص الزر | رابط الزر\nمثال: جرب بوتنا | https://t.me/Azkary77bot\n\nأو ارسل (بدون) إذا ما تبي زر:")
    return ASK_BUTTON

async def ask_button(update, context):
    t = (update.message.text or "").strip()
    kb = None
    if t.lower() not in ["بدون", "بدون زر", "لا"]:
        if "|" in t:
            bt, url = [x.strip() for x in t.split("|", 1)]
            kb = InlineKeyboardMarkup([[InlineKeyboardButton(bt, url=url)]])
        else:
            kb = InlineKeyboardMarkup([[InlineKeyboardButton(t, url="https://t.me/Azkary77bot")]])
    context.user_data["post_kb"] = kb
    text = context.user_data["post_text"]
    await update.message.reply_text(f"👀 المعاينة:\n\n{text}", reply_markup=kb)
    await update.message.reply_text("تبي أنشره الحين؟ ارسل: نعم / أو ارسل وقت للجدولة مثل: 18:00")
    return ASK_TIME

async def ask_time(update, context):
    t = (update.message.text or "").strip()
    text = context.user_data.get("post_text", "")
    kb = context.user_data.get("post_kb")
    if t in ["نعم", "ايه", "yes", "انشر"]:
        try:
            photo_id = context.user_data.get("post_photo")
            if photo_id:
                await context.bot.send_photo(chat_id=int(CHANNEL_ID), photo=photo_id, caption=text, reply_markup=kb)
            else:
                await context.bot.send_message(chat_id=int(CHANNEL_ID), text=text, reply_markup=kb)
            await update.message.reply_text("✅ تم النشر", reply_markup=main_keyboard())
        except Exception as e:
            await update.message.reply_text(f"خطأ: {e}")
        return ConversationHandler.END
    try:
        hh, mm = [int(x) for x in t.split(":")]
        async def job_send(ctx):
            await ctx.bot.send_message(chat_id=int(CHANNEL_ID), text=text, reply_markup=kb)
        context.application.job_queue.run_daily(job_send, time=riyadh_time(hh, mm), chat_id=int(CHANNEL_ID), name=f"sched-{hh}-{mm}")
        context.user_data.pop("post_photo", None)
        await update.message.reply_text(f"⏰ تمت الجدولة كل يوم الساعة {hh:02d}:{mm:02d} بتوقيت الرياض", reply_markup=main_keyboard())
    except Exception:
        await update.message.reply_text("اكتب (نعم) للنشر الحين، أو وقت مثل 18:00 للجدولة")
        return ASK_TIME
    return ConversationHandler.END

async def schedule_cmd(update, context):
    raw = (update.message.text or "").replace("/schedule", "", 1).strip()
    if not raw or ":" not in raw:
        await update.message.reply_text("اكتب:\n/schedule 18:00 نص المنشور")
        return
    try:
        time_part, text = raw.split(" ", 1)
        hh, mm = [int(x) for x in time_part.split(":")]
        async def job_send(ctx):
            await ctx.bot.send_message(chat_id=int(CHANNEL_ID), text=text)
        context.application.job_queue.run_daily(job_send, time=riyadh_time(hh, mm), chat_id=int(CHANNEL_ID), name=f"sched-{hh}-{mm}")
        await update.message.reply_text(f"⏰ تمت الجدولة كل يوم {hh:02d}:{mm:02d} بتوقيت الرياض")
    except Exception as e:
        await update.message.reply_text(f"خطأ: {e}")

async def handle_text(update, context):
    t = update.message.text or ""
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


async def ask_photo(update, context):
    # User sent a photo while starting a post - save it and ask for text
    photo = update.message.photo[-1] if update.message.photo else None
    if photo:
        context.user_data["post_photo"] = photo.file_id
        await update.message.reply_text("📸 وصلت الصورة ✅\n\nالحين ارسل نص المنشور اللي تبيه مع الصورة:")
        return ASK_TEXT
    return ASK_TEXT

async def handle_photo(update, context):
    # Photo sent outside a conversation - start a post with this photo
    photo = update.message.photo[-1] if update.message.photo else None
    if photo:
        context.user_data["post_photo"] = photo.file_id
        # If caption exists, use it as text
        if update.message.caption:
            context.user_data["post_text"] = update.message.caption
            await update.message.reply_text("📸 وصلت الصورة + النص ✅\n\nالحين ارسل زر المنشور:\nنص الزر | رابط الزر\nمثال: جرب بوتنا | https://t.me/Azkary77bot\n\nأو ارسل (بدون) إذا ما تبي زر:")
            return ASK_BUTTON
        await update.message.reply_text("📸 وصلت الصورة ✅\n\nالحين ارسل نص المنشور اللي تبيه مع الصورة:")
        return ASK_TEXT
    return ConversationHandler.END

# Patch ask_time to send photo if exists

async def main():
    if not TOKEN:
        print("ERROR: MANAGER_BOT_TOKEN not set")
        return
    app = ApplicationBuilder().token(TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler("post", post_start), MessageHandler(filters.Regex("منشور جديد"), post_start), MessageHandler(filters.PHOTO, handle_photo)],
        states={
            ASK_TEXT: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_text)],
            ASK_BUTTON: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_button)],
            ASK_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, ask_time)],
        },
        fallbacks=[CommandHandler("cancel", cancel), CommandHandler("start", start), MessageHandler(filters.PHOTO, handle_photo)],
    )
    app.add_handler(conv)
    app.add_handler(MessageHandler(filters.PHOTO & ~filters.COMMAND, handle_photo))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("schedule", schedule_cmd))
    app.add_handler(CommandHandler("channel", preview_channel))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    print("Manager Bot started...")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

def _start_web_server():
    port = int(os.environ.get("PORT", "10000"))
    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200); self.send_header("Content-Type","text/plain"); self.end_headers()
            self.wfile.write(b"Manager Bot is running")
        def log_message(self, *a): pass
    try:
        ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
    except Exception as e:
        print("web server error:", e)

if __name__ == "__main__":
    threading.Thread(target=_start_web_server, daemon=True).start()
    asyncio.run(main())
