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
    "morning": ("أذكار الصباح", "أذكار الصباح كاملة في البوت"),
    "evening": ("أذكار المساء", "أذكار المساء كاملة في البوت"),
    "sleep": ("أذكار النوم", "• باسمك اللهم أموت وأحيا\n• آية الكرسي\n• الإخلاص والفلق والناس\n• سبحان الله 33، الحمد لله 33، الله أكبر 34"),
    "prayer": ("أذكار بعد الصلاة", "• أستغفر الله 3\n• اللهم أنت السلام ومنك السلام\n• سبحان الله 33، الحمد لله 33، الله أكبر 33\n• لا إله إلا الله وحده لا شريك له"),
    "waking": ("أذكار الاستيقاظ", "• الحمد لله الذي أحيانا بعد ما أماتنا وإليه النشور\n• لا إله إلا الله وحده لا شريك له..."),
}
DUAS = ["اللهم إنك عفو تحب العفو فاعف عنا", "ربنا آتنا في الدنيا حسنة وفي الآخرة حسنة وقنا عذاب النار", "اللهم أعنا على ذكرك وشكرك وحسن عبادتك"]
AYAHS = ["﴿أَلَا بِذِكْرِ اللَّهِ تَطْمَئِنُّ الْقُلُوبُ﴾", "﴿فَاذْكُرُونِي أَذْكُرْكُمْ﴾", "﴿وَقُل رَّبِّ زِدْنِي عِلْمًا﴾"]

user_data = {}
tasbeeh = {}

MORNING_FULL = """أذكار الصباح
• آية الكرسي (مرة واحدة): اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ لَا تَأْخُذُهُ سِنَةٌ وَلَا نَوْمٌ لَّهُ مَا فِي السَّمَاوَاتِ وَمَا فِي الْأَرْضِ مَن ذَا الَّذِي يَشْفَعُ عِندَهُ إِلَّا بِإِذْنِهِ يَعْلَمُ مَا بَيْنَ أَيْدِيهِمْ وَمَا خَلْفَهُمْ وَلَا يُحِيطُونَ بِشَيْءٍ مِّنْ عِلْمِهِ إِلَّا بِمَا شَاءَ وَسِعَ كُرْسِيُّهُ السَّمَاوَاتِ وَالْأَرْضَ وَلَا يَئُودُهُ حِفْظُهُمَا وَهُوَ الْعَلِيُّ الْعَظِيمُ.
• سورة الإخلاص والمعوذتان (3 مرات): قُلْ هُوَ اللَّهُ أَحَدٌ، قُلْ أَعُوذُ بِرَبِّ الْفَلَقِ، قُلْ أَعُوذُ بِرَبِّ النَّاسِ.
• سيد الاستغفار (مرة واحدة): اللَّهُمَّ أَنْتَ رَبِّي لَا إِلَهَ إِلَّا أَنْتَ، خَلَقْتَنِي وَأَنَا عَبْدُكَ، وَأَنَا عَلَى عَهْدِكَ وَوَعْدِكَ مَا اسْتَطَعْتُ، أَعُوذُ بِكَ مِنْ شَرِّ مَا صَنَعْتُ، أَبُوءُ لَكَ بِنِعْمَتِكَ عَلَيَّ، وَأَبُوءُ بِذَنْبِي فَاغْفِرْ لِي فَإِنَّهُ لَا يَغْفِرُ الذُّنُوبَ إِلَّا أَنْتَ.
• أصبحنا وأصبح الملك لله (مرة واحدة): أَصْبَحْنَا وَأَصْبَحَ الْمُلْكُ لِلَّهِ، وَالْحَمْدُ لِلَّهِ، لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ، لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ، رَبِّ أَسْأَلُكَ خَيْرَ مَا فِي هَذَا الْيَوْمِ وَخَيْرَ مَا بَعْدَهُ، وَأَعُوذُ بِكَ مِنْ شَرِّ مَا فِي هَذَا الْيَوْمِ وَشَرِّ مَا بَعْدَهُ، رَبِّ أَعُوذُ بِكَ مِنَ الْكَسَلِ وَسُوءِ الْكِبَرِ، رَبِّ أَعُوذُ بِكَ مِنْ عَذَابٍ فِي النَّارِ وَعَذَابٍ فِي الْقَبْرِ.
• اللهم بك أصبحنا (مرة واحدة): اللَّهُمَّ بِكَ أَصْبَحْنَا، وَبِكَ أَمْسَيْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ النُّشُورُ.
• دعاء العافية (3 مرات): اللَّهُمَّ عَافِنِي فِي بَدَنِي، اللَّهُمَّ عَافِنِي فِي سَمْعِي، اللَّهُمَّ عَافِنِي فِي بَصَرِي، لَا إِلَهَ إِلَّا أَنْتَ. اللَّهُمَّ إِنِّي أَعُوذُ بِكَ مِنَ الْكُفْرِ وَالْفَقْرِ، وَأَعُوذُ بِكَ مِنْ عَذَابِ الْقَبْرِ، لَا إِلَهَ إِلَّا أَنْتَ.
• رضيت بالله ربا (3 مرات): رَضِيتُ بِاللَّهِ رَبًّا، وَبِالْإِسْلَامِ دِينًا، وَبِمُحَمَّدٍ نَبِيًّا.
• بسم الله الذي لا يضر (3 مرات): بِسْمِ اللَّهِ الَّذِي لَا يَضُرُّ مَعَ اسْمِهِ شَيْءٌ فِي الْأَرْضِ وَلَا فِي السَّمَاءِ وَهُوَ السَّمِيعُ الْعَلِيمُ.
• حسبي الله (7 مرات): حَسْبِيَ اللَّهُ لَا إِلَهَ إِلَّا هُوَ عَلَيْهِ تَوَكَّلْتُ وَهُوَ رَبُّ الْعَرْشِ الْعَظِيمِ.
• يا حي يا قيوم (مرة واحدة): يَا حَيُّ يَا قَيُّومُ بِرَحْمَتِكَ أَسْتَغِيثُ أَصْلِحْ لِي شَأْنِي كُلَّهُ وَلَا تَكِلْنِي إِلَى نَفْسِي طَرْفَةَ عَيْنٍ.
• التسبيح والتهليل: سُبْحَانَ اللَّهِ وَبِحَمْدِهِ (100 مرة)، لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ، لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ (10 مرات أو 100 مرة).
"""
EVENING_FULL = """أذكار المساء
• آية الكرسي (مرة واحدة): اللَّهُ لَا إِلَٰهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ لَا تَأْخُذُهُ سِنَةٌ وَلَا نَوْمٌ لَّهُ مَا فِي السَّمَاوَاتِ وَمَا فِي الْأَرْضِ مَن ذَا الَّذِي يَشْفَعُ عِندَهُ إِلَّا بِإِذْنِهِ يَعْلَمُ مَا بَيْنَ أَيْدِيهِمْ وَمَا خَلْفَهُمْ وَلَا يُحِيطُونَ بِشَيْءٍ مِّنْ عِلْمِهِ إِلَّا بِمَا شَاءَ وَسِعَ كُرْسِيُّهُ السَّمَاوَاتِ وَالْأَرْضَ وَلَا يَئُودُهُ حِفْظُهُمَا وَهُوَ الْعَلِيُّ الْعَظِيمُ.
• سورة الإخلاص (3 مرات): قُلْ هُوَ اللَّهُ أَحَدٌ اللَّهُ الصَّمَدُ لَمْ يَلِدْ وَلَمْ يُولَدْ وَلَمْ يَكُن لَّهُ كُفُوًا أَحَدٌ.
• سورة الفلق (3 مرات): قُلْ أَعُوذُ بِرَبِّ الْفَلَقِ مِن شَرِّ مَا خَلَقَ وَمِن شَرِّ غَاسِقٍ إِذَا وَقَبَ وَمِن شَرِّ النَّفَّاثَاتِ فِي الْعُقَدِ وَمِن شَرِّ حَاسِدٍ إِذَا حَسَدَ.
• سورة الناس (3 مرات): قُلْ أَعُوذُ بِرَبِّ النَّاسِ مَلِكِ النَّاسِ إِلَٰهِ النَّاسِ مِن شَرِّ الْوَسْوَاسِ الْخَنَّاسِ الَّذِي يُوَسْوِسُ فِي صُدُورِ النَّاسِ مِنَ الْجِنَّةِ وَالنَّاسِ.
• أمسينا وأمسى الملك لله (مرة واحدة): أَمْسَيْنَا وَأَمْسَى الْمُلْكُ لِلَّهِ، وَالْحَمْدُ لِلَّهِ، لَا إِلَهَ إِلَّا اللَّهُ وَحْدَهُ لَا شَرِيكَ لَهُ، لَهُ الْمُلْكُ وَلَهُ الْحَمْدُ وَهُوَ عَلَى كُلِّ شَيْءٍ قَدِيرٌ، رَبِّ أَسْأَلُكَ خَيْرَ مَا فِي هَذِهِ اللَّيْلَةِ وَخَيْرَ مَا بَعْدَهَا، وَأَعُوذُ بِكَ مِنْ شَرِّ مَا فِي هَذِهِ اللَّيْلَةِ وَشَرِّ مَا بَعْدَهَا، رَبِّ أَعُوذُ بِكَ مِنَ الْكَسَلِ وَسُوءِ الْكِبَرِ، رَبِّ أَعُوذُ بِكَ مِنْ عَذَابٍ فِي النَّارِ وَعَذَابٍ فِي الْقَبْرِ.
• اللهم بك أمسينا (مرة واحدة): اللَّهُمَّ بِكَ أَمْسَيْنَا، وَبِكَ أَصْبَحْنَا، وَبِكَ نَحْيَا، وَبِكَ نَمُوتُ، وَإِلَيْكَ الْمَصِيرُ.
• سيد الاستغفار (مرة واحدة): اللَّهُمَّ أَنْتَ رَبِّي لَا إِلَهَ إِلَّا أَنْتَ، خَلَقْتَنِي وَأَنَا عَبْدُكَ، وَأَنَا عَلَى عَهْدِكَ وَوَعْدِكَ مَا اسْتَطَعْتُ، أَعُوذُ بِكَ مِنْ شَرِّ مَا صَنَعْتُ، أَبُوءُ لَكَ بِنِعْمَتِكَ عَلَيَّ، وَأَبُوءُ بِذَنْبِي فَاغْفِرْ لِي فَإِنَّهُ لَا يَغْفِرُ الذُّنُوبَ إِلَّا أَنْتَ.
• اللهم عالم الغيب (مرة واحدة): اللَّهُمَّ عَالِمَ الْغَيْبِ وَالشَّهَادَةِ، فَاطِرَ السَّمَاوَاتِ وَالْأَرْضِ، رَبَّ كُلِّ شَيْءٍ وَمَلِيكَهُ، أَشْهَدُ أَنْ لَا إِلَهَ إِلَّا أَنْتَ، أَعُوذُ بِكَ مِنْ شَرِّ نَفْسِي، وَمِنْ شَرِّ الشَّيْطَانِ وَشِرْكِهِ، وَأَنْ أَقْتَرِفَ عَلَى نَفْسِي سُوءًا أَوْ أَجُرَّهُ إِلَى مُسْلِمٍ.
• بسم الله الذي لا يضر (3 مرات): بِسْمِ اللَّهِ الَّذِي لَا يَضُرُّ مَعَ اسْمِهِ شَيْءٌ فِي الْأَرْضِ وَلَا فِي السَّمَاءِ وَهُوَ السَّمِيعُ الْعَلِيمُ.
• رضيت بالله ربا (3 مرات): رَضِيتُ بِاللَّهِ رَبًّا، وَبِالْإِسْلَامِ دِينًا، وَبِمُحَمَّدٍ صَلَّى اللَّهُ عَلَيْهِ وَسَلَّمَ نَبِيًّا.
• أعوذ بكلمات الله التامات (3 مرات): أَعُوذُ بِكَلِمَاتِ اللَّهِ التَّامَّاتِ مِنْ شَرِّ مَا خَلَقَ.
• اللهم إني أمسيت أشهدك (4 مرات): اللَّهُمَّ إِنِّي أَمْسَيْتُ أُشْهِدُكَ، وَأُشْهِدُ حَمَلَةَ عَرْشِكَ، وَمَلَائِكَتَكَ، وَجَمِيعَ خَلْقِكَ، أَنَّكَ أَنْتَ اللَّهُ لَا إِلَهَ إِلَّا أَنْتَ وَحْدَكَ لَا شَرِيكَ لَكَ، وَأَنَّ مُحَمَّدًا عَبْدُكَ وَرَسُولُكَ.
• اللهم ما أمسى بي من نعمة (مرة واحدة): اللَّهُمَّ مَا أَمْسَى بِي مِنْ نِعْمَةٍ أَوْ بِأَحَدٍ مِنْ خَلْقِكَ فَمِنْكَ وَحْدَكَ لَا شَرِيكَ لَكَ، فَلَكَ الْحَمْدُ وَلَكَ الشُّكْرُ.
• حسبي الله (7 مرات): حَسْبِيَ اللَّهُ لَا إِلَهَ إِلَّا هُوَ عَلَيْهِ تَوَكَّلْتُ وَهُوَ رَبُّ الْعَرْشِ الْعَظِيمِ.
• اللهم إني أسألك العفو والعافية (مرة واحدة): اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ وَالْعَافِيَةَ فِي الدُّنْيَا وَالْآخِرَةِ، اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَفْوَ وَالْعَافِيَةَ فِي دِينِي وَدُنْيَايَ وَأَهْلِي وَمَالِي، اللَّهُمَّ اسْتُرْ عَوْرَاتِي وَآمِنْ رَوْعَاتِي، اللَّهُمَّ احْفَظْنِي مِنْ بَيْنِ يَدَيَّ وَمِنْ خَلْفِي وَعَنْ يَمِينِي وَعَنْ شِمَالِي وَمِنْ فَوْقِي وَأَعُوذُ بِعَظَمَتِكَ أَنْ أُغْتَالَ مِنْ تَحْتِي.
• يا حي يا قيوم (مرة واحدة): يَا حَيُّ يَا قَيُّومُ بِرَحْمَتِكَ أَسْتَغِيثُ أَصْلِحْ لِي شَأْنِي كُلَّهُ وَلَا تَكِلْنِي إِلَى نَفْسِي طَرْفَةَ عَيْنٍ.
• الصلاة على النبي (10 مرات): اللَّهُمَّ صَلِّ وَسَلِّمْ عَلَى نَبِيِّنَا مُحَمَّدٍ.
• سبحان الله وبحمده (100 مرة): سُبْحَانَ اللَّهِ وَبِحَمْدِهِ.
"""
def parse_duas(full):
    out = []
    for part in full.split('•'):
        p = part.strip()
        if not p or p.startswith('أذكار'): continue
        bits = p.split(':', 1)
        title = bits[0].strip()
        body = bits[1].strip() if len(bits) > 1 else p
        out.append((title, body))
    return out
MORNING_DUAS = parse_duas(MORNING_FULL)
EVENING_DUAS = parse_duas(EVENING_FULL)
def morning_menu_keyboard():
    kb = [[InlineKeyboardButton(t, callback_data=f'm_{i}')] for i, (t, _) in enumerate(MORNING_DUAS)]
    kb.append([InlineKeyboardButton('📜 عرض الكل', callback_data='m_all')])
    kb.append([InlineKeyboardButton('🔙 رجوع', callback_data='back')])
    return InlineKeyboardMarkup(kb)
def evening_menu_keyboard():
    kb = [[InlineKeyboardButton(t, callback_data=f'e_{i}')] for i, (t, _) in enumerate(EVENING_DUAS)]
    kb.append([InlineKeyboardButton('📜 عرض الكل', callback_data='e_all')])
    kb.append([InlineKeyboardButton('🔙 رجوع', callback_data='back')])
    return InlineKeyboardMarkup(kb)

SLEEP_FULL = """أذكار النوم
• جمع الكفين والنفث فيهما: قراءة سورة الإخلاص، وسورة الفلق، وسورة الناس 3 مرات ثم مسح ما استطاع من الجسد بدءا بالرأس والوجه وما أقبل من الجسد.
• آية الكرسي (مرة واحدة): اللَّهُ لَا إِلَهَ إِلَّا هُوَ الْحَيُّ الْقَيُّومُ لَا تَأْخُذُهُ سِنَةٌ وَلَا نَوْمٌ لَّهُ مَا فِي السَّمَاوَاتِ وَمَا فِي الْأَرْضِ مَن ذَا الَّذِي يَشْفَعُ عِندَهُ إِلَّا بِإِذْنِهِ يَعْلَمُ مَا بَيْنَ أَيْدِيهِمْ وَمَا خَلْفَهُمْ وَلَا يُحِيطُونَ بِشَيْءٍ مِّنْ عِلْمِهِ إِلَّا بِمَا شَاءَ وَسِعَ كُرْسِيُّهُ السَّمَاوَاتِ وَالْأَرْضَ وَلَا يَئُودُهُ حِفْظُهُمَا وَهُوَ الْعَلِيُّ الْعَظِيمُ.
• خواتيم سورة البقرة (مرة واحدة): آمَنَ الرَّسُولُ بِمَا أُنْزِلَ إِلَيْهِ مِنْ رَبِّهِ وَالْمُؤْمِنُونَ كُلٌّ آمَنَ بِاللَّهِ وَمَلَائِكَتِهِ وَكُتُبِهِ وَرُسُلِهِ لَا نُفَرِّقُ بَيْنَ أَحَدٍ مِنْ رُسُلِهِ وَقَالُوا سَمِعْنَا وَأَطَعْنَا غُفْرَانَكَ رَبَّنَا وَإِلَيْكَ الْمَصِيرُ.
• باسمك اللهم أموت وأحيا: بِاسْمِكَ اللَّهُمَّ أَمُوتُ وَأَحْيَا.
• باسمك ربي وضعت جنبي: بِاسْمِكَ رَبِّي وَضَعْتُ جَنْبِي، وَبِكَ أَرْفَعُهُ، فَإِنْ أَمْسَكْتَ نَفْسِي فَارْحَمْهَا، وَإِنْ أَرْسَلْتَهَا فَاحْفَظْهَا بِمَا تَحْفَظُ بِهِ عِبَادَكَ الصَّالِحِينَ.
• اللهم إنك خلقت نفسي: اللَّهُمَّ إِنَّكَ خَلَقْتَ نَفْسِي وَأَنْتَ تَوَفَّاهَا، لَكَ مَمَاتُهَا وَمَحْيَاهَا، إِنْ أَحْيَيْتَهَا فَاحْفَظْهَا، وَإِنْ أَمَتَّهَا فَاغْفِرْ لَهَا، اللَّهُمَّ إِنِّي أَسْأَلُكَ الْعَافِيَةَ.
• اللهم قني عذابك (3 مرات): اللَّهُمَّ قِنِي عَذَابَكَ يَوْمَ تَبْعَثُ عِبَادَكَ.
• الحمد لله الذي أطعمنا: الْحَمْدُ لِلَّهِ الَّذِي أَطْعَمَنَا وَسَقَانَا، وَكَفَانَا وَآوَانَا، فَكَمْ مِمَّنْ لَا كَافِيَ لَهُ وَلَا مُؤْوِيَ.
• التسبيح والتحميد والتكبير: سُبْحَانَ اللَّهِ (33 مرة)، الْحَمْدُ لِلَّهِ (33 مرة)، اللَّهُ أَكْبَرُ (34 مرة).
• دعاء البراء بن عازب: اللَّهُمَّ أَسْلَمْتُ نَفْسِي إِلَيْكَ، وَفَوَّضْتُ أَمْرِي إِلَيْكَ، وَوَجَّهْتُ وَجْهِي إِلَيْكَ، وَأَلْجَأْتُ ظَهْرِي إِلَيْكَ، رَغْبَةً وَرَهْبَةً إِلَيْكَ، لَا مَلْجَأَ وَلَا مَنْجَا مِنْكَ إِلَّا إِلَيْكَ، آمَنْتُ بِكِتَابِكَ الَّذِي أَنْزَلْتَ، وَبِنَبِيِّكَ الَّذِي أَرْسَلْتَ.
"""
SLEEP_DUAS = parse_duas(SLEEP_FULL)
def sleep_menu_keyboard():
    kb = [[InlineKeyboardButton(t, callback_data=f"s_{i}")] for i, (t, _) in enumerate(SLEEP_DUAS)]
    kb.append([InlineKeyboardButton("📜 عرض الكل", callback_data="s_all")])
    kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
    return InlineKeyboardMarkup(kb)

HISN_LINK = "https://share.google/0zxEumvumTtsKN3vu"

def main_keyboard():
    return ReplyKeyboardMarkup([
        ["🌅 أذكار الصباح", "🌙 أذكار المساء"],
        ["😴 أذكار النوم", "🕌 بعد الصلاة"],
        ["⏰ الاستيقاظ", "📿 السبحة"],
        ["🤲 دعاء اليوم", "📖 آية اليوم", "📊 إحصائياتي"],
        ["📚 حصن المسلم"],
    ], resize_keyboard=True)

HISN_SECTIONS = [
    ("⏰ أذكار الاستيقاظ", "الحمد لله الذي أحيانا بعد ما أماتنا وإليه النشور.\n\nلا إله إلا الله وحده لا شريك له، له الملك وله الحمد، وهو على كل شيء قدير، سبحان الله، والحمد لله، ولا إله إلا الله، والله أكبر، ولا حول ولا قوة إلا بالله العلي العظيم، رب اغفر لي."),
    ("👕 دعاء لبس الثوب", "الحمد لله الذي كساني هذا الثوب ورزقنيه من غير حول مني ولا قوة."),
    ("👕 دعاء لبس الثوب الجديد", "اللهم لك الحمد أنت كسوتنيه، أسألك من خيره وخير ما صنع له، وأعوذ بك من شره وشر ما صنع له."),
    ("🤲 الدعاء لمن لبس ثوبا جديدا", "تبلي ويخلف الله تعالى."),
    ("👕 ما يقول إذا وضع ثوبه", "بسم الله."),
    ("🚪 دعاء دخول الخلاء", "[بسم الله] اللهم إني أعوذ بك من الخبث والخبائث."),
    ("🚪 دعاء الخروج من الخلاء", "غفرانك."),
    ("💧 الذكر قبل الوضوء", "بسم الله."),
    ("💧 الذكر بعد الوضوء", "أشهد أن لا إله إلا الله وحده لا شريك له وأشهد أن محمدا عبده ورسوله.\n\nاللهم اجعلني من التوابين واجعلني من المتطهرين.\n\nسبحانك اللهم وبحمدك، أشهد أن لا إله إلا أنت، أستغفرك وأتوب إليك."),
    ("🏠 الذكر عند الخروج من المنزل", "بسم الله، توكلت على الله، ولا حول ولا قوة إلا بالله.\n\nاللهم إني أعوذ بك أن أضل أو أضل، أو أزل أو أزل، أو أظلم أو أظلم، أو أجهل أو يجهل علي."),
    ("📖 افتح كتاب حصن المسلم كامل PDF", "LINK"),
]

def hisn_keyboard():
    kb = []
    for i, (t, _) in enumerate(HISN_SECTIONS):
        if t.startswith("📖"):
            kb.append([InlineKeyboardButton(t, url=HISN_LINK)])
        else:
            kb.append([InlineKeyboardButton(t, callback_data=f"hisn_{i}")])
    kb.append([InlineKeyboardButton("🌅 أذكار الصباح", callback_data="open_morning")])
    kb.append([InlineKeyboardButton("🌙 أذكار المساء", callback_data="open_evening")])
    kb.append([InlineKeyboardButton("😴 أذكار النوم", callback_data="open_sleep")])
    kb.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
    return InlineKeyboardMarkup(kb)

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
    uid = update.effective_user.id
    user_data.setdefault(uid, {"count": 0})
    user_data[uid]["count"] += 1
    if key == "morning":
        await update.message.reply_text("🌅 *أذكار الصباح*\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=morning_menu_keyboard())
        return
    if key == "sleep":
        await update.message.reply_text("😴 *أذكار النوم*\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=sleep_menu_keyboard())
        return
    if key == "evening":
        await update.message.reply_text("🌙 *أذكار المساء*\n\nتقال من بعد العصر حتى غروب الشمس\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=evening_menu_keyboard())
        return
    title, text = AZKAR[key]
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
    elif "حصن المسلم" in t:
        kb = hisn_keyboard()
        await update.message.reply_text("📚 *حصن المسلم*\n\nكتابك اليومي للأذكار والأدعية الصحيحة - 158 صفحة\n\nاضغط الزر وافتح الكتاب كامل 👇\n\nأو اختر قسم من الأقسام تحت:", parse_mode="Markdown", reply_markup=kb)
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
    if q.data.startswith("m_") and q.data != "m_all":
        try:
            idx = int(q.data.split("_")[1])
            title, text = MORNING_DUAS[idx]
            kb2 = []
            if idx > 0: kb2.append([InlineKeyboardButton("⬅️ اللي قبله", callback_data=f"m_{idx-1}")])
            if idx < len(MORNING_DUAS)-1: kb2.append([InlineKeyboardButton("اللي بعده ➡️", callback_data=f"m_{idx+1}")])
            kb2.append([InlineKeyboardButton("📋 كل أذكار الصباح", callback_data="morning_menu")])
            kb2.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
            await q.edit_message_text(f"*{title}*\n\n{text}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb2))
            return
        except Exception as e:
            print(e)
    if q.data.startswith("s_") and q.data != "s_all":
        try:
            idx = int(q.data.split("_")[1])
            title, text = SLEEP_DUAS[idx]
            kb2 = []
            if idx > 0: kb2.append([InlineKeyboardButton("⬅️ اللي قبله", callback_data=f"s_{idx-1}")])
            if idx < len(SLEEP_DUAS)-1: kb2.append([InlineKeyboardButton("اللي بعده ➡️", callback_data=f"s_{idx+1}")])
            kb2.append([InlineKeyboardButton("📋 كل أذكار النوم", callback_data="sleep_menu")])
            kb2.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
            await q.edit_message_text(f"*{title}*\n\n{text}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb2))
            return
        except Exception as e:
            print(e)
    if q.data == "sleep_menu":
        await q.edit_message_text("😴 *أذكار النوم*\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=sleep_menu_keyboard())
        return
    if q.data == "s_all":
        await q.edit_message_text("😴 *أذكار النوم كاملة*\n\n" + "\n\n".join([f"*{t}*\n{b}" for t, b in SLEEP_DUAS]), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📋 رجوع للأزرار", callback_data="sleep_menu")]]))
        return
    if q.data == "open_morning":
        await q.edit_message_text("🌅 *أذكار الصباح*\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=morning_menu_keyboard())
        return
    if q.data == "open_evening":
        await q.edit_message_text("🌙 *أذكار المساء*\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=evening_menu_keyboard())
        return
    if q.data == "open_sleep":
        await q.edit_message_text("😴 *أذكار النوم*\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=sleep_menu_keyboard())
        return
    if q.data.startswith("hisn_"):
        try:
            idx = int(q.data.split("_")[1])
            title, text = HISN_SECTIONS[idx]
            kb2 = [[InlineKeyboardButton("📚 كل أقسام حصن المسلم", callback_data="open_hisn")], [InlineKeyboardButton("🔙 رجوع", callback_data="back")]]
            await q.edit_message_text(f"*{title}*\n\n{text}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb2))
            return
        except Exception as e:
            print(e)
    if q.data == "open_hisn":
        await q.edit_message_text("📚 *حصن المسلم*\n\nاختر القسم 👇", parse_mode="Markdown", reply_markup=hisn_keyboard())
        return
    if q.data == "morning_menu":
        await q.edit_message_text("🌅 *أذكار الصباح*\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=morning_menu_keyboard())
        return
    if q.data == "m_all":
        await q.edit_message_text("🌅 *أذكار الصباح كاملة - 1*\n\n" + "\n\n".join([f"*{t}*\n{b}" for t, b in MORNING_DUAS[:6]]), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📋 رجوع للأزرار", callback_data="morning_menu")]]))
        await context.bot.send_message(chat_id=q.message.chat_id, text="🌅 *أذكار الصباح كاملة - 2*\n\n" + "\n\n".join([f"*{t}*\n{b}" for t, b in MORNING_DUAS[6:]]), parse_mode="Markdown")
        return
    if q.data.startswith("e_") and q.data != "e_all":
        try:
            idx = int(q.data.split("_")[1])
            title, text = EVENING_DUAS[idx]
            kb2 = []
            if idx > 0: kb2.append([InlineKeyboardButton("⬅️ اللي قبله", callback_data=f"e_{idx-1}")])
            if idx < len(EVENING_DUAS)-1: kb2.append([InlineKeyboardButton("اللي بعده ➡️", callback_data=f"e_{idx+1}")])
            kb2.append([InlineKeyboardButton("📋 كل أذكار المساء", callback_data="evening_menu")])
            kb2.append([InlineKeyboardButton("🔙 رجوع", callback_data="back")])
            await q.edit_message_text(f"*{title}*\n\n{text}", parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(kb2))
            return
        except Exception as e:
            print(e)
    if q.data == "evening_menu":
        await q.edit_message_text("🌙 *أذكار المساء*\n\nاختر الدعاء واضغط عليه 👇", parse_mode="Markdown", reply_markup=evening_menu_keyboard())
        return
    if q.data == "e_all":
        await q.edit_message_text("🌙 *أذكار المساء كاملة - 1*\n\n" + "\n\n".join([f"*{t}*\n{b}" for t, b in EVENING_DUAS[:9]]), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📋 رجوع للأزرار", callback_data="evening_menu")]]))
        await context.bot.send_message(chat_id=q.message.chat_id, text="🌙 *أذكار المساء كاملة - 2*\n\n" + "\n\n".join([f"*{t}*\n{b}" for t, b in EVENING_DUAS[9:]]), parse_mode="Markdown")
        return
    if q.data == "tasbeeh":
        tasbeeh[uid] = tasbeeh.get(uid, 0) + 1
        kb = InlineKeyboardMarkup([[InlineKeyboardButton(f"📿 سبّح ({tasbeeh[uid]})", callback_data="tasbeeh")],[InlineKeyboardButton("تصفير", callback_data="reset_tasbeeh")]])
        await q.edit_message_text(f"سبحان الله وبحمده\nعددك: {tasbeeh[uid]}", reply_markup=kb)
    elif q.data == "reset_tasbeeh":
        tasbeeh[uid] = 0; await q.edit_message_text("تم تصفير السبحة ✅")
    elif q.data == "back":
        await q.edit_message_text("اختر من القائمة 👇")

# ===== النشر التلقائي للقناة - توقيت الرياض =====
async def job_channel_morning(context):
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text="🌅 أذكار الصباح\n\nاضغط الزر واقرأ كل دعاء بزر لحاله", parse_mode="Markdown", reply_markup=channel_keyboard())
    except Exception as e:
        print(e)

async def job_channel_noon(context):
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text="🤲 دعاء اليوم\n\nاللهم أعنا على ذكرك وشكرك وحسن عبادتك", parse_mode="Markdown", reply_markup=channel_keyboard())
    except Exception as e:
        print(e)

async def job_channel_evening(context):
    try:
        await context.bot.send_message(chat_id=CHANNEL_ID, text="🌙 أذكار المساء\n\nتقال من بعد العصر حتى غروب الشمس\n\nاضغط الزر واقرأ كل دعاء بزر لحاله", parse_mode="Markdown", reply_markup=channel_keyboard())
    except Exception as e:
        print(e)

async def job_morning(context):
    await context.bot.send_message(chat_id=context.job.chat_id, text="🌅 حان وقت أذكار الصباح")
async def job_evening(context):
    await context.bot.send_message(chat_id=context.job.chat_id, text="🌙 حان وقت أذكار المساء")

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
