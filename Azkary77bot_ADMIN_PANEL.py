import os
import asyncio
import threading
import logging
from functools import wraps
from datetime import datetime, timedelta, time as dtime
from urllib.parse import urlparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    ConversationHandler,
    CallbackQueryHandler,
    filters,
)

try:
    from zoneinfo import ZoneInfo
    RIYADH = ZoneInfo("Asia/Riyadh")
except Exception:
    RIYADH = None


# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("MANAGER_BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()

# الحساب الوحيد المصرح له بإدارة البوت
ADMIN_USER_ID = int(os.getenv("ADMIN_USER_ID", "717268233"))


def admin_only(func):
    """Block every command/message handler unless it comes from the admin."""
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user = update.effective_user
        if user is None or user.id != ADMIN_USER_ID:
            message = update.effective_message
            if message:
                await message.reply_text("⛔ هذا البوت مخصص للمدير فقط.")
            return ConversationHandler.END
        return await func(update, context, *args, **kwargs)
    return wrapper


ASK_TEXT, ASK_BUTTON, ASK_TIME = range(3)


def channel_target():
    """Return the configured channel ID or @username as Telegram expects."""
    if not CHANNEL_ID:
        raise RuntimeError("متغير CHANNEL_ID غير مضبوط في إعدادات الاستضافة")
    return int(CHANNEL_ID) if CHANNEL_ID.lstrip("-").isdigit() else CHANNEL_ID


def main_keyboard():
    return ReplyKeyboardMarkup(
        [
            ["📝 منشور جديد", "📊 إحصائيات القناة"],
            ["⏰ جدولة منشور", "👀 معاينة القناة"],
            ["🛠 لوحة التحكم", "❓ مساعدة"],
        ],
        resize_keyboard=True,
    )


def parse_button(value):
    """Parse 'button text | https://...' and validate the URL."""
    value = (value or "").strip()
    if value.lower() in {"بدون", "بدون زر", "لا"}:
        return None

    if "|" not in value:
        raise ValueError("اكتب نص الزر ثم | ثم الرابط، أو اكتب (بدون)")

    button_text, url = [part.strip() for part in value.split("|", 1)]
    parsed = urlparse(url)

    if not button_text:
        raise ValueError("نص الزر فارغ")
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("الرابط غير صحيح. استخدم رابطاً يبدأ بـ https:// أو http://")

    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(button_text, url=url)]]
    )


def parse_hhmm(value):
    try:
        hour_text, minute_text = value.strip().split(":", 1)
        hour, minute = int(hour_text), int(minute_text)
    except (ValueError, AttributeError):
        raise ValueError("صيغة الوقت غير صحيحة. استخدم مثلاً 18:00")

    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        raise ValueError("الوقت يجب أن يكون بين 00:00 و23:59")
    return hour, minute


def schedule_post(application, text, keyboard=None, photo_id=None, hhmm=None):
    """Schedule a one-time post using the Riyadh timezone."""
    if application.job_queue is None:
        raise RuntimeError(
            "ميزة الجدولة غير مفعّلة. أضف python-telegram-bot[job-queue] إلى requirements.txt"
        )

    hour, minute = parse_hhmm(hhmm)
    now = datetime.now(RIYADH) if RIYADH else datetime.now()
    target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= now:
        target += timedelta(days=1)

    job_data = {
        "text": text,
        "keyboard": keyboard,
        "photo_id": photo_id,
    }

    async def send_scheduled(context: ContextTypes.DEFAULT_TYPE):
        data = context.job.data
        destination = channel_target()
        if data.get("photo_id"):
            await context.bot.send_photo(
                chat_id=destination,
                photo=data["photo_id"],
                caption=data["text"],
                reply_markup=data.get("keyboard"),
            )
        else:
            await context.bot.send_message(
                chat_id=destination,
                text=data["text"],
                reply_markup=data.get("keyboard"),
            )

    application.job_queue.run_once(
        send_scheduled,
        when=(target - now).total_seconds(),
        data=job_data,
        name=f"post-{target.strftime('%Y%m%d-%H%M')}",
    )
    return target


# ---------------------------------------------------------------------
# Private Telegram admin panel
# ---------------------------------------------------------------------
def admin_panel_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton("📝 منشور جديد", callback_data="panel:post"),
            InlineKeyboardButton("⏰ جدولة منشور", callback_data="panel:schedule"),
        ],
        [
            InlineKeyboardButton("📋 المنشورات المجدولة", callback_data="panel:jobs"),
            InlineKeyboardButton("📊 إحصائيات القناة", callback_data="panel:stats"),
        ],
        [
            InlineKeyboardButton("👀 معاينة القناة", callback_data="panel:preview"),
            InlineKeyboardButton("❓ المساعدة", callback_data="panel:help"),
        ],
    ])


@admin_only
async def panel_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "🛠 لوحة التحكم الخاصة — أذكاري\n\n"
        "اختر العملية التي تريد تنفيذها:",
        reply_markup=admin_panel_keyboard(),
    )


async def panel_post_entry(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start the normal post conversation from the inline admin panel."""
    if update.callback_query:
        await update.callback_query.answer()
    return await post_start(update, context)


async def panel_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user = update.effective_user

    # Callback queries require their own authorization check.
    if user is None or user.id != ADMIN_USER_ID:
        await query.answer("غير مصرح لك باستخدام لوحة الإدارة.", show_alert=True)
        return

    await query.answer()
    action = (query.data or "").split(":", 1)[-1]

    if action == "home":
        await query.edit_message_text(
            "🛠 لوحة التحكم الخاصة — أذكاري\n\nاختر العملية:",
            reply_markup=admin_panel_keyboard(),
        )
    elif action == "schedule":
        await query.message.reply_text(
            "⏰ لجدولة منشور نصي استخدم:\n"
            "/schedule 18:00 نص المنشور\n\n"
            "ولجدولة صورة: اختر (منشور جديد) ثم أرسل وقت الجدولة."
        )
    elif action == "stats":
        await stats(update, context)
    elif action == "preview":
        await preview_channel(update, context)
    elif action == "help":
        await help_cmd(update, context)
    elif action == "jobs":
        jobs = context.application.job_queue.jobs() if context.application.job_queue else ()
        scheduled = [job for job in jobs if job.name and job.name.startswith("post-")]
        if not scheduled:
            text = "📋 لا توجد منشورات مجدولة حالياً."
            keyboard = InlineKeyboardMarkup([[
                InlineKeyboardButton("↩️ العودة للوحة التحكم", callback_data="panel:home")
            ]])
        else:
            rows = []
            lines = ["📋 المنشورات المجدولة:"]
            for job in scheduled[:20]:
                label = job.name.replace("post-", "")
                lines.append(f"• {label}")
                rows.append([InlineKeyboardButton(
                    f"❌ إلغاء {label}",
                    callback_data=f"panel:cancel:{job.name}"
                )])
            rows.append([InlineKeyboardButton(
                "↩️ العودة للوحة التحكم", callback_data="panel:home"
            )])
            text = "\n".join(lines)
            keyboard = InlineKeyboardMarkup(rows)
        await query.edit_message_text(text, reply_markup=keyboard)
    elif action.startswith("cancel:"):
        job_name = action.split(":", 1)[1]
        jobs = context.application.job_queue.get_jobs_by_name(job_name) if context.application.job_queue else ()
        if jobs:
            for job in jobs:
                job.schedule_removal()
            result = f"✅ تم إلغاء المنشور المجدول: {job_name.replace('post-', '')}"
        else:
            result = "لم أجد هذه المهمة؛ ربما نُشرت أو أُلغيت سابقاً."
        await query.edit_message_text(
            result,
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("📋 تحديث القائمة", callback_data="panel:jobs"),
                InlineKeyboardButton("🏠 لوحة التحكم", callback_data="panel:home"),
            ]]),
        )


# ---------------------------------------------------------------------
# Commands and menu
# ---------------------------------------------------------------------
@admin_only
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "👋 أهلاً بك في بوت مدير قناة أذكاري\n\n"
        "📝 نشر منشور منسق بأزرار وروابط\n"
        "📸 نشر الصور مع النصوص\n"
        "⏰ جدولة منشور لوقت محدد\n"
        "📊 إحصائيات القناة\n\n"
        "اختر من القائمة 👇",
        reply_markup=main_keyboard(),
    )


@admin_only
async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.effective_message.reply_text(
        "❓ المساعدة والأوامر:\n\n"
        "/post - إنشاء منشور جديد\n"
        "/stats - إحصائيات القناة\n"
        "/channel - معاينة بيانات القناة\n"
        "/schedule 18:00 نص المنشور - جدولة لمرة واحدة\n"
        "/cancel - إلغاء العملية الحالية\n"
        "/panel - فتح لوحة التحكم الخاصة\n\n"
        "لمنشور سريع:\n"
        "/post نص المنشور | نص الزر | https://example.com",
        reply_markup=main_keyboard(),
    )


@admin_only
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        target = channel_target()
        chat = await context.bot.get_chat(target)
        count = await context.bot.get_chat_member_count(target)
        username = f"@{chat.username}" if chat.username else "قناة خاصة أو بلا اسم مستخدم"
        await update.effective_message.reply_text(
            f"📊 إحصائيات القناة:\n\n"
            f"📌 الاسم: {chat.title or 'غير متوفر'}\n"
            f"👥 المشتركين: {count}\n"
            f"🔗 اليوزر: {username}\n"
            f"📝 الوصف: {chat.description or 'ما فيه وصف'}",
            reply_markup=main_keyboard(),
        )
    except Exception:
        logger.exception("Could not retrieve channel statistics")
        await update.effective_message.reply_text(
            "تعذر جلب الإحصائيات. تأكد من CHANNEL_ID ومن إضافة البوت إلى القناة "
            "بالصلاحيات المناسبة."
        )


@admin_only
async def preview_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        chat = await context.bot.get_chat(channel_target())
        if chat.username:
            link = f"https://t.me/{chat.username}"
        else:
            link = "القناة خاصة؛ لا يتوفر رابط عام"
        await update.effective_message.reply_text(
            f"👀 بيانات القناة:\n{chat.title or 'بدون اسم'}\nالرابط: {link}",
            reply_markup=main_keyboard(),
        )
    except Exception:
        logger.exception("Could not preview channel")
        await update.effective_message.reply_text(
            "تعذر الوصول إلى القناة. راجع CHANNEL_ID وصلاحيات البوت."
        )


# ---------------------------------------------------------------------
# Post conversation
# ---------------------------------------------------------------------
@admin_only
async def post_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Support /post with text directly after the command.
    message = update.effective_message
    if message and message.text:
        parts = message.text.split(maxsplit=1)
        if len(parts) > 1 and parts[0].split("@")[0] == "/post":
            context.user_data["post_text"] = parts[1].strip()
            context.user_data.pop("post_photo", None)
            await message.reply_text(
                "🔘 أرسل الزر بهذا الشكل:\nنص الزر | https://example.com\n"
                "أو اكتب (بدون)"
            )
            return ASK_BUTTON

    context.user_data.pop("post_text", None)
    context.user_data.pop("post_photo", None)
    await message.reply_text("📝 أرسل نص المنشور الذي تريد نشره:")
    return ASK_TEXT


@admin_only
async def ask_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (update.effective_message.text or "").strip()
    if not text:
        await update.effective_message.reply_text("النص فارغ. أرسل نص المنشور من فضلك.")
        return ASK_TEXT

    context.user_data["post_text"] = text
    await update.effective_message.reply_text(
        "🔘 أرسل الزر بهذا الشكل:\n"
        "نص الزر | https://example.com\n\n"
        "أو اكتب (بدون) إذا لم ترد زرّاً."
    )
    return ASK_BUTTON


@admin_only
async def ask_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        keyboard = parse_button(update.effective_message.text)
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return ASK_BUTTON

    context.user_data["post_keyboard"] = keyboard
    text = context.user_data.get("post_text", "")
    await update.effective_message.reply_text(
        f"👀 معاينة المنشور:\n\n{text}\n\n"
        "هل تريد نشره الآن؟ أرسل (نعم)، أو اكتب وقتاً مثل 18:00 للجدولة."
    )
    return ASK_TIME


@admin_only
async def ask_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    value = (update.effective_message.text or "").strip()
    text = context.user_data.get("post_text", "").strip()
    keyboard = context.user_data.get("post_keyboard")
    photo_id = context.user_data.get("post_photo")

    if not text:
        await update.effective_message.reply_text("لم أجد نص المنشور. ابدأ من جديد باستخدام /post")
        return ConversationHandler.END

    if value.lower() in {"نعم", "ايه", "أيوه", "yes", "انشر"}:
        try:
            destination = channel_target()
            if photo_id:
                await context.bot.send_photo(
                    chat_id=destination,
                    photo=photo_id,
                    caption=text,
                    reply_markup=keyboard,
                )
            else:
                await context.bot.send_message(
                    chat_id=destination,
                    text=text,
                    reply_markup=keyboard,
                )
            await update.effective_message.reply_text(
                "✅ تم النشر في القناة", reply_markup=main_keyboard()
            )
        except Exception:
            logger.exception("Publishing failed")
            await update.effective_message.reply_text(
                "تعذر النشر. تأكد أن البوت مشرف في القناة ولديه صلاحية النشر."
            )
        finally:
            context.user_data.pop("post_photo", None)
        return ConversationHandler.END

    try:
        target = schedule_post(
            context.application,
            text,
            keyboard=keyboard,
            photo_id=photo_id,
            hhmm=value,
        )
        await update.effective_message.reply_text(
            f"⏰ تمت جدولة المنشور لمرة واحدة بتاريخ "
            f"{target.strftime('%Y-%m-%d')} الساعة {target.strftime('%H:%M')} "
            f"بتوقيت الرياض.",
            reply_markup=main_keyboard(),
        )
        context.user_data.pop("post_photo", None)
        return ConversationHandler.END
    except ValueError as exc:
        await update.effective_message.reply_text(str(exc))
        return ASK_TIME
    except Exception:
        logger.exception("Scheduling failed")
        await update.effective_message.reply_text(
            "تعذرت الجدولة. تحقق من إعداد JobQueue في requirements.txt."
        )
        return ASK_TIME


@admin_only
async def schedule_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    raw = (update.effective_message.text or "").split(maxsplit=1)
    if len(raw) < 2 or " " not in raw[1]:
        await update.effective_message.reply_text(
            "اكتب الأمر بهذا الشكل:\n/schedule 18:00 نص المنشور"
        )
        return

    time_part, text = raw[1].split(maxsplit=1)
    try:
        target = schedule_post(context.application, text.strip(), hhmm=time_part)
        await update.effective_message.reply_text(
            f"⏰ تمت جدولة المنشور لمرة واحدة بتاريخ "
            f"{target.strftime('%Y-%m-%d')} الساعة {target.strftime('%H:%M')} بتوقيت الرياض."
        )
    except Exception as exc:
        logger.exception("Schedule command failed")
        await update.effective_message.reply_text(f"تعذرت الجدولة: {exc}")


@admin_only
async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.effective_message.photo
    if not photo:
        return ConversationHandler.END

    context.user_data["post_photo"] = photo[-1].file_id
    caption = (update.effective_message.caption or "").strip()
    if caption:
        context.user_data["post_text"] = caption
        await update.effective_message.reply_text(
            "📸 وصلت الصورة والنص.\n"
            "أرسل الزر بهذا الشكل: نص الزر | https://example.com\n"
            "أو اكتب (بدون)."
        )
        return ASK_BUTTON

    await update.effective_message.reply_text(
        "📸 وصلت الصورة. أرسل نص المنشور الذي تريد إرفاقه بها:"
    )
    return ASK_TEXT


@admin_only
async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    value = (update.effective_message.text or "").strip()

    if value == "📝 منشور جديد":
        return await post_start(update, context)
    if value == "📊 إحصائيات القناة":
        await stats(update, context)
    elif value == "⏰ جدولة منشور":
        await update.effective_message.reply_text(
            "استخدم الأمر:\n/schedule 18:00 نص المنشور"
        )
    elif value == "👀 معاينة القناة":
        await preview_channel(update, context)
    elif value == "🛠 لوحة التحكم":
        await update.effective_message.reply_text(
            "🛠 لوحة التحكم الخاصة — أذكاري\n\nاختر العملية:",
            reply_markup=admin_panel_keyboard(),
        )
    elif value == "❓ مساعدة":
        await help_cmd(update, context)
    else:
        await update.effective_message.reply_text(
            "اختر من القائمة 👇", reply_markup=main_keyboard()
        )
    return ConversationHandler.END


@admin_only
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("post_text", None)
    context.user_data.pop("post_keyboard", None)
    context.user_data.pop("post_photo", None)
    await update.effective_message.reply_text(
        "تم إلغاء العملية ❌", reply_markup=main_keyboard()
    )
    return ConversationHandler.END


# ---------------------------------------------------------------------
# Render health-check web server
# ---------------------------------------------------------------------
def start_web_server():
    port = int(os.getenv("PORT", "10000"))

    class HealthHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            body = b"Manager Bot is running"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            return

    try:
        server = ThreadingHTTPServer(("0.0.0.0", port), HealthHandler)
        server.serve_forever()
    except Exception:
        logger.exception("Web server failed")


async def main():
    if not TOKEN:
        raise RuntimeError("MANAGER_BOT_TOKEN غير مضبوط في متغيرات البيئة")
    if not CHANNEL_ID:
        logger.warning("CHANNEL_ID غير مضبوط؛ لن تعمل وظائف القناة حتى ضبطه")

    app = (
        ApplicationBuilder()
        .token(TOKEN)
        .build()
    )

    conversation = ConversationHandler(
        entry_points=[
            CommandHandler("post", post_start),
            CallbackQueryHandler(panel_post_entry, pattern=r"^panel:post$"),
            MessageHandler(filters.Regex(r"^📝 منشور جديد$"), post_start),
            MessageHandler(filters.PHOTO, handle_photo),
        ],
        states={
            ASK_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_text),
                MessageHandler(filters.PHOTO, handle_photo),
            ],
            ASK_BUTTON: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_button),
                MessageHandler(filters.PHOTO, handle_photo),
            ],
            ASK_TIME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, ask_time),
                MessageHandler(filters.PHOTO, handle_photo),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            CommandHandler("start", start),
        ],
        allow_reentry=True,
    )

    app.add_handler(conversation)
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("schedule", schedule_cmd))
    app.add_handler(CommandHandler("channel", preview_channel))
    app.add_handler(CommandHandler("panel", panel_command))
    app.add_handler(CallbackQueryHandler(panel_callback, pattern=r"^panel:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    logger.info("Manager Bot starting... Admin user ID: %s", ADMIN_USER_ID)
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    try:
        await asyncio.Event().wait()
    finally:
        await app.updater.stop()
        await app.stop()
        await app.shutdown()


if __name__ == "__main__":
    threading.Thread(target=start_web_server, daemon=True).start()
    asyncio.run(main())
