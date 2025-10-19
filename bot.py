import os
import time
import random
import secrets
import aiosqlite
from typing import Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes, MessageHandler, filters
)
from aiocryptopay import AioCryptoPay, Networks

# ====================== CONFIG ======================

BOT_NAME = "Sianana Signal Bot"

# Менеджеры (можно добавлять потом)
ADMIN_IDS = {8369996046}

DB_PATH = os.getenv("DB_PATH", "bot.db")

# Цены (отображение; автоплатеж подключим позже server.py)
PRICE_ONE = 1.99
PRICE_PACK5 = 7.49
PRICE_PACK7 = 9.79
PRICE_PACK10 = 10.99

# CryptoBot configuration
CRYPTOBOT_TOKEN = os.getenv("CRYPTOBOT_API_TOKEN", "")
CRYPTOBOT_TESTNET = os.getenv("CRYPTOBOT_TESTNET", "false").lower() == "true"

# Global CryptoPay client instance (initialized in main)
crypto_client: Optional[AioCryptoPay] = None

# NPC
ENABLE_NPC = True
NPC_COUNT = 25
NPC_NAMES = [
    "Nexoro","Vyntrix","Aelth","Rovien","Zerfane","Luntyx","Calmere","Opheos","Tarnel",
    "Vireon","Kedrix","Lowen","Quenor","Reltan","Sylven","Hovix","Mindra","Pelgar","Wenox",
    "Durin","Yavren","Elkan","Froven","Sarnix","Torvel"
][:NPC_COUNT]

# Языки
LANGS = ("ru","en")
DEFAULT_LANG = "ru"
I18N = {
    "start": {
        "ru": (
            "Привет! Я {bot}.\n"
            "Как устроено:\n"
            "• Первый сигнал — бесплатный (trial).\n"
            "• За каждый LOSS получаешь +1 бесплатных сигнала.\n"
            "• Пакеты: 1 шт = $1.99, 5 шт (−25%) = $7.49, 7 шт (−30%) = $9.79, 10 шт (−45%) = $10.99.\n"
            "• Сигналы приходят только по твоей кнопке.\n\n"
            "Нажми «Запрос на сигнал 🎯». Посмотреть баланс — «🧮 Баланс», магазин — «🛒 Купить пакет»."
        ),
        "en": (
            "Hi! I’m {bot}.\n"
            "How it works:\n"
            "• First signal is free (trial).\n"
            "• Every LOSS grants +1 free signals.\n"
            "• Packs: 1 pc = $1.99, 5 pcs (−25%) = $7.49, 7 pcs (−30%) = $9.79, 10 pcs (−45%) = $10.99.\n"
            "• Signals arrive only when you press the button.\n\n"
            "Tap “Request signal🎯”. Check balance — “🧮 Balance”, shop — “🛒 Buy pack”."
        ),
    },
    "waiting": {
        "ru": "Запрос принят. Это может занять немного времени — пожалуйста, ожидайте.",
        "en": "Request accepted. This may take a little time — please wait."
    },
    "no_entitlement": {
        "ru": "Нет доступных сигналов. Используй trial/free или открой «🛒 Купить пакет».",
        "en": "No available signals. Use trial/free or open “🛒 Buy pack”."
    },
    "signal_template_header": {"ru": "📊 Сигнал {uid}", "en": "📊 Signal {uid}"},
    "result_win": {
        "ru": "Решение по сигналу {uid}: ✅ WIN",
        "en": "Decision for signal {uid}: ✅ WIN"
    },
    "btn_monthly_free": {
        "ru": "🎁 Получить бесплатно",
        "en": "🎁 Get free"
    },
    "free_claim_ok": {
        "ru": "✅ Начислено: 1 бесплатный сигнал. Возвращайся через 30 дней.",
        "en": "✅ Added: 1 free signal. Come back in 30 days."
    },
    "free_claim_too_soon": {
        "ru": "⏳ Ещё рано. Бесплатный сигнал доступен раз в 30 дней.",
        "en": "⏳ Too soon. The free signal is available once every 30 days."
    },
    "result_loss": {
        "ru": "Решение по сигналу {uid}: ❌ LOSS\nНачислено +1 бесплатных сигнала.",
        "en": "Decision for signal {uid}: ❌ LOSS\nYou received +1 free signals."
    },
    "dispute_sent": {
        "ru": "Запрос отправлен на проверку. Пожалуйста, ожидайте.",
        "en": "Your review request has been submitted. Please wait."
    },
    "balance": {
        "ru": "Твой баланс:\n• Бесплатные: {free} шт\n• Платные: {paid} шт\n• Очки: {pts}\n\nКоманды:\n• Запрос на сигнал 🎯\n• 🛒 Купить пакет\n• 🎁 Купить 1 шт за 20 очков (/redeem)",
        "en": "Your balance:\n• Free: {free} pcs\n• Paid: {paid} pcs\n• Points: {pts}\n\nCommands:\n• Request signal🎯\n• 🛒 Buy pack\n• 🎁 Buy 1 pc for 20 points (/redeem)"
    },
    "shop": {
        "ru": "Магазин сигналов (USDT):\n• 1 шт — ${p1}\n• 5 шт (−25%) — ${p5}\n• 7 шт (−30%) — ${p7}\n• 10 шт (−45%) — ${p10}\nВыберите пакет ниже.",
        "en": "Signals shop (USDT):\n• 1 pc — ${p1}\n• 5 pcs (−25%) — ${p5}\n• 7 pcs (−30%) — ${p7}\n• 10 pcs (−45%) — ${p10}\nChoose a pack below."
    },
    "redeem_ok": {"ru": "Ура! 20 очков обменяны на 1 сигнал. Баланс обновлён.", "en": "Great! 20 points redeemed for 1 signal. Balance updated."},
    "redeem_no": {"ru": "Недостаточно очков: {pts}/20.", "en": "Not enough points: {pts}/20."},
    "not_manager": {"ru": "Эта команда только для менеджеров.", "en": "This command is for managers only."},
    "lang_set": {"ru": "Язык установлен: Русский.", "en": "Language set: English."},
    "name_usage": {"ru": "Использование: /name Ваше_Имя\n\nПример: /name Александр", "en": "Usage: /name Your_Name\n\nExample: /name Alexander"},
    "name_set": {"ru": "✅ Имя установлено: {name}", "en": "✅ Name set: {name}"},
    "name_too_long": {"ru": "❌ Имя слишком длинное. Максимум 30 символов.", "en": "❌ Name too long. Maximum 30 characters."},
    "name_prompt": {"ru": "✏️ Для смены имени используйте команду:\n\n/name Ваше_Имя\n\nПример: /name Александр", "en": "✏️ To change your name, use the command:\n\n/name Your_Name\n\nExample: /name Alexander"},
}

# ====================== DB ======================

async def db_init():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users(
            user_id INTEGER PRIMARY KEY,
            lang TEXT DEFAULT NULL,
            paid_credits INTEGER DEFAULT 0,
            free_credits INTEGER DEFAULT 0,
            trial_free INTEGER DEFAULT 0,
            points INTEGER DEFAULT 0,
            is_frozen INTEGER DEFAULT 0,
            is_npc INTEGER DEFAULT 0,
            nickname TEXT DEFAULT NULL,
            auto_receive INTEGER DEFAULT 0
        )""")

        await db.execute("""
        CREATE TABLE IF NOT EXISTS deliveries(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            uid TEXT,
            symbol TEXT,
            side TEXT,
            entry_low REAL,
            entry_high REAL,
            sl REAL,
            tp1 REAL,
            note TEXT,
            sent_ts INTEGER,
            status TEXT DEFAULT 'pending',  -- pending|win|loss
            source TEXT,                    -- trial|free|paid
            message_id INTEGER,
            chat_id INTEGER
        )""")

        await db.execute("""
        CREATE TABLE IF NOT EXISTS waits(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            created_ts INTEGER
        )""")
        
        await db.execute("""
        CREATE TABLE IF NOT EXISTS invoices(
            invoice_id INTEGER PRIMARY KEY,
            user_id INTEGER,
            quantity INTEGER,
            amount REAL,
            status TEXT DEFAULT 'pending',
            created_ts INTEGER
        )""")

        # 👇 вот это добавь:
        # add reserved_source to waits (paid|free|trial), если нет
        try:
            await db.execute("ALTER TABLE waits ADD COLUMN reserved_source TEXT DEFAULT NULL")
        except Exception:
            pass
        
        # add auto_receive to users if not exists
        try:
            await db.execute("ALTER TABLE users ADD COLUMN auto_receive INTEGER DEFAULT 0")
        except Exception:
            pass

        # monthly free claim timestamp
        try:
            await db.execute("ALTER TABLE users ADD COLUMN last_free_claim_ts INTEGER DEFAULT 0")
        except Exception:
            pass


        await db.commit()


async def db_get_user(user_id:int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id, lang, paid_credits, free_credits, trial_free, points, is_frozen, is_npc, nickname FROM users WHERE user_id=?", (user_id,))
        return await cur.fetchone()

async def db_ensure_user(user_id:int, lang:Optional[str]=None):
    u = await db_get_user(user_id)
    if u:
        if lang and u[1] is None:
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, user_id))
                await db.commit()
        return
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO users(user_id, lang) VALUES(?,?)", (user_id, lang))
        await db.commit()

async def db_change_credits(user_id:int, paid:int=0, free:int=0, trial:int=0):
    async with aiosqlite.connect(DB_PATH) as db:
        if trial != 0:
            await db.execute("UPDATE users SET trial_free = MAX(0, trial_free + ?) WHERE user_id=?", (trial, user_id))
        if paid != 0:
            await db.execute("UPDATE users SET paid_credits = MAX(0, paid_credits + ?) WHERE user_id=?", (paid, user_id))
        if free != 0:
            await db.execute("UPDATE users SET free_credits = MAX(0, free_credits + ?) WHERE user_id=?", (free, user_id))
        await db.commit()

async def db_add_points(user_id:int, delta:int):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET points = MAX(0, points + ?) WHERE user_id=?", (delta, user_id))
        await db.commit()

async def set_frozen(user_id:int, frozen:bool):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET is_frozen=? WHERE user_id=?", (1 if frozen else 0, user_id))
        await db.commit()

async def get_auto_receive(user_id:int) -> bool:
    row = await db_get_user(user_id)
    # row индекс: user_id, lang, paid, free, trial, points, frozen, is_npc, nick, [auto_receive?]
    # если столбец только что добавлен — достанем явно
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COALESCE(auto_receive,0) FROM users WHERE user_id=?", (user_id,))
        r = await cur.fetchone()
    return bool(r[0]) if r else False

async def set_auto_receive(user_id:int, flag:bool):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET auto_receive=? WHERE user_id=?", (1 if flag else 0, user_id))
        await db.commit()

async def reserve_one_credit(user_id:int) -> Optional[str]:
    """Списывает 1 кредит с приоритетом paid>free>trial и возвращает источник ('paid'|'free'|'trial').
       Если кредитов нет — возвращает None и ничего не списывает."""
    row = await db_get_user(user_id)
    if not row: 
        await db_ensure_user(user_id)
        row = await db_get_user(user_id)
    paid, free, trial = row[2], row[3], row[4]
    if paid > 0:
        await db_change_credits(user_id, paid=-1); return "paid"
    if free > 0:
        await db_change_credits(user_id, free=-1); return "free"
    if trial > 0:
        await db_change_credits(user_id, trial=-1); return "trial"
    return None

async def refund_reserved(user_id:int, source:Optional[str]):
    if not source: 
        return
    if source == "paid":
        await db_change_credits(user_id, paid=+1)
    elif source == "free":
        await db_change_credits(user_id, free=+1)
    elif source == "trial":
        await db_change_credits(user_id, trial=+1)



# ====================== Helpers ======================

def now_ts() -> int: return int(time.time())
def uid_for(user_id:int) -> str: return f"{user_id}-{now_ts()}-{secrets.token_hex(3)}"
ZW = "\u200b"
def zwstamp(word:str) -> str: return ZW.join(list(word))
def is_manager(user_id:int) -> bool: return user_id in ADMIN_IDS

def user_lang_row(row) -> str:
    if row and row[1] in LANGS: return row[1]
    return DEFAULT_LANG

def t(key:str, lang:str, **kwargs) -> str: return I18N[key][lang].format(**kwargs)
def log(msg:str): print(f"INFO: {msg}")

# ====================== Keyboards ======================

def main_menu_kb(lang:str, auto:bool=False):
        toggle_ru = f"{'🟢' if auto else '🔴'} Запрос на сигнал 🎯: {'Ожидание' if auto else '~30-60мин'}"
        toggle_en = f"{'🟢' if auto else '🔴'} Request signal🎯: {'Wait' if auto else '~30-60min'}"
        if lang == "en":
            return InlineKeyboardMarkup([
                [InlineKeyboardButton("Сменить язык 🇷🇺", callback_data="lang")],
                [InlineKeyboardButton("🧮 Balance", callback_data="me"),
                 InlineKeyboardButton("🛒 Buy pack", callback_data="shop")],
                [InlineKeyboardButton("Buy Signal for 20 points", callback_data="on_redeem")],
                [InlineKeyboardButton(toggle_en, callback_data="toggle_auto")],
                [InlineKeyboardButton("🏆 Top-7", callback_data="top:7"),
                 InlineKeyboardButton("🏆 Top-20", callback_data="top:20")],
                [InlineKeyboardButton("🎁 Get free", callback_data="free_monthly")],
                [InlineKeyboardButton("✏️ Change name", callback_data="change_name")],
                ])
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("Change Language 🇺🇸", callback_data="lang")],
            [InlineKeyboardButton("🧮 Баланс", callback_data="me"),
             InlineKeyboardButton("🛒 Купить пакет", callback_data="shop")],
            [InlineKeyboardButton("Купить Сигнал за 20 очков", callback_data="on_redeem")],
            [InlineKeyboardButton(toggle_ru, callback_data="toggle_auto")],
            [InlineKeyboardButton("🏆 Топ-7", callback_data="top:7"),
             InlineKeyboardButton("🏆 Топ-20", callback_data="top:20")],
            [InlineKeyboardButton("🎁 Получить бесплатно", callback_data="free_monthly")],
            [InlineKeyboardButton("✏️ Сменить имя", callback_data="change_name")],
                ])


def decision_kb(uid_hash:str, lang:str):
    if lang == "en":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton("💬 Dispute", callback_data=f"dispute:{uid_hash}")],
            [InlineKeyboardButton("🧮 Balance", callback_data="me"),
             InlineKeyboardButton("🛒 Buy pack", callback_data="shop")],
        ])
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💬 Оспорить", callback_data=f"dispute:{uid_hash}")],
        [InlineKeyboardButton("🧮 Баланс", callback_data="me"),
         InlineKeyboardButton("🛒 Купить пакет", callback_data="shop")],
    ])

def shop_kb(lang:str):
    if lang == "en":
        return InlineKeyboardMarkup([
            [InlineKeyboardButton(f"Buy 1 pc — ${PRICE_ONE:.2f}", callback_data="buy:1")],
            [InlineKeyboardButton(f"Buy 5 pcs (−25%) — ${PRICE_PACK5:.2f}", callback_data="buy:5")],
            [InlineKeyboardButton(f"Buy 7 pcs (−30%) — ${PRICE_PACK7:.2f}", callback_data="buy:7")],
            [InlineKeyboardButton(f"Buy 10 pcs (−45%) — ${PRICE_PACK10:.2f}", callback_data="buy:10")],
        ])
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"Купить 1 шт — ${PRICE_ONE:.2f}", callback_data="buy:1")],
        [InlineKeyboardButton(f"Купить 5 шт (−25%) — ${PRICE_PACK5:.2f}", callback_data="buy:5")],
        [InlineKeyboardButton(f"Купить 7 шт (−30%) — ${PRICE_PACK7:.2f}", callback_data="buy:7")],
        [InlineKeyboardButton(f"Купить 10 шт (−45%) — ${PRICE_PACK10:.2f}", callback_data="buy:10")],
    ])

def manager_wait_kb(user_id:int):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(f"Отправить сигнал {user_id}", callback_data=f"mgr_send:{user_id}")
    ]])

def manager_judge_kb(delivery_id:int):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("WIN ✅", callback_data=f"judge:{delivery_id}:win")],
        [InlineKeyboardButton("LOSS ❌", callback_data=f"judge:{delivery_id}:loss")],
        [InlineKeyboardButton("Показать вердикт пользователю", callback_data=f"notify:{delivery_id}")]
    ])

# ====================== Core Flow ======================

async def choose_lang(update: Update) -> str:
    lang_code = (update.effective_user.language_code or "ru")[:2].lower()
    return lang_code if lang_code in LANGS else DEFAULT_LANG

def render_signal_text(symbol:str, side:str, entry_low:float, entry_high:float, sl:float, tp1:float, note:str, uid_hash:str, lang:str) -> str:
    header = t("signal_template_header", lang, uid=uid_hash)
    symbol_stamped = zwstamp(symbol)
    side_stamped = zwstamp(side.upper())
    if lang == "ru":
        return "\n".join([
            f"{header}",
            f"{ZW}Тикер: {symbol_stamped}",
            f"{ZW}Сторона: {side_stamped}",
            f"{ZW}SL: {sl}",
            f"{ZW}TP: {tp1}",
            f"{ZW}Комментарий: {note or '—'}",
            f"UID#{uid_hash}"
        ])
    else:
        return "\n".join([
            f"{header}",
            f"{ZW}Symbol: {symbol_stamped}",
            f"{ZW}Side: {side_stamped}",
            f"{ZW}SL: {sl}",
            f"{ZW}TP: {tp1}",
            f"{ZW}Note: {note or '—'}",
            f"UID#{uid_hash}"
        ])


async def user_entitlement(user_id:int) -> Optional[str]:
    # returns 'trial' | 'free' | 'paid' | None
    row = await db_get_user(user_id)
    if not row: return 'trial'
    _, _, paid, free, trial, *_ = row
    if paid>0: return 'paid'
    if free>0: return 'free'
    if trial>0: return 'trial'
    return 

# -------------------- Handlers --------------------

async def on_start(update, context):
    lang = await choose_lang(update)
    await db_ensure_user(update.effective_user.id, lang)
    auto = await get_auto_receive(update.effective_user.id)
    await update.message.reply_text(t("start", lang, bot=BOT_NAME), reply_markup=main_menu_kb(lang, auto))


async def on_lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # /lang ru  or  /lang en
    if not context.args:
        return await update.message.reply_text("Use: /lang ru or /lang en\nИспользуй: /lang ru или /lang en")
    lang = context.args[0].lower()
    if lang not in LANGS:
        return await update.message.reply_text("Only ru/en supported.")
    await db_ensure_user(update.effective_user.id, lang)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET lang=? WHERE user_id=?", (lang, update.effective_user.id))
        await db.commit()
    await update.message.reply_text(t("lang_set", lang))
    log(f"lang set {lang}")

async def on_me(update, context):
    await db_ensure_user(update.effective_user.id)
    row = await db_get_user(update.effective_user.id)
    lang = user_lang_row(row)
    _, _, paid, free, trial, pts, *_ = row
    free_total = free + (1 if trial else 0)
    auto = await get_auto_receive(update.effective_user.id)
    await update.message.reply_text(
        t("balance", lang, free=free_total, paid=paid, pts=pts),
        reply_markup=main_menu_kb(lang, auto)
    )

async def on_shop(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await db_ensure_user(update.effective_user.id)
    row = await db_get_user(update.effective_user.id)
    lang = user_lang_row(row)
    await update.message.reply_text(t("shop", lang, p1=f"{PRICE_ONE:.2f}", p5=f"{PRICE_PACK5:.2f}", p7=f"{PRICE_PACK7:.2f}", p10=f"{PRICE_PACK10:.2f}"), reply_markup=shop_kb(lang))

async def on_redeem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await db_ensure_user(update.effective_user.id)
    row = await db_get_user(update.effective_user.id)
    lang = user_lang_row(row)
    pts = row[5]
    if pts >= 20:
        await db_add_points(update.effective_user.id, -20)
        await db_change_credits(update.effective_user.id, free=1)
        await update.message.reply_text(t("redeem_ok", lang))
    else:
        await update.message.reply_text(t("redeem_no", lang, pts=pts))

async def on_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await db_ensure_user(update.effective_user.id)
    row = await db_get_user(update.effective_user.id)
    lang = user_lang_row(row)
    
    if not context.args:
        return await update.message.reply_text(t("name_usage", lang))
    
    name = " ".join(context.args)
    
    if len(name) > 30:
        return await update.message.reply_text(t("name_too_long", lang))
    
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE users SET nickname=? WHERE user_id=?", (name, update.effective_user.id))
        await db.commit()
    
    await update.message.reply_text(t("name_set", lang, name=name))
    log(f"User {update.effective_user.id} set name to: {name}")

async def on_signal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await db_ensure_user(update.effective_user.id)
    row = await db_get_user(update.effective_user.id)
    lang = user_lang_row(row)
    _, _, _, _, _, _, frozen, *_ = row
    if frozen:
        return await update.message.reply_text("Выдача временно приостановлена (идёт проверка). / Issuance paused (under review).")
    ent = await user_entitlement(update.effective_user.id)
    if ent is None:
        # зарегистрировать ожидание (единожды)
        created = False
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute("SELECT 1 FROM waits WHERE user_id=? LIMIT 1", (update.effective_user.id,))
            exists = await cur.fetchone()
            if not exists:
                await db.execute("INSERT INTO waits(user_id, created_ts) VALUES(?,?)", (update.effective_user.id, now_ts()))
                await db.commit()
                created = True

        await update.message.reply_text(t("waiting", lang))

        # уведомить менеджеров (если запись новая — всегда; если старая — можно напомнить)
        note = f"🟡 WAIT: user {update.effective_user.id} is waiting for a signal"
        if created:
            for admin in ADMIN_IDS:
                try:
                    await context.bot.send_message(chat_id=admin, text=note, reply_markup=manager_wait_kb(update.effective_user.id))
                except Exception:
                    pass
        log(f"WAIT request from {update.effective_user.id} (created={created})")

        return await update.message.reply_text(t("no_entitlement", lang), reply_markup=main_menu_kb(lang))
    # зарегистрировать ожидание
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT INTO waits(user_id, created_ts) VALUES(?,?)", (update.effective_user.id, now_ts()))
        await db.commit()
    await update.message.reply_text(t("waiting", lang))
    # уведомить менеджеров
    note = f"🟡 WAIT: user {update.effective_user.id} is waiting for a signal"
    for admin in ADMIN_IDS:
        try:
            await context.bot.send_message(chat_id=admin, text=note, reply_markup=manager_wait_kb(update.effective_user.id))
        except Exception:
            pass
    log(f"WAIT request from {update.effective_user.id}")

async def cb_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    data = q.data
    user_id = q.from_user.id

    row = await db_get_user(user_id)
    lang = user_lang_row(row) if row else DEFAULT_LANG

    if data == "lang":
        new_lang = "en" if lang == "ru" else "ru"
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE users SET lang=? WHERE user_id=?", (new_lang, user_id))
            await db.commit()

        try:
            await q.answer(I18N["lang_switched"][new_lang], show_alert=False)
        except Exception:
            pass

        auto = await get_auto_receive(user_id)
        try:
            await q.message.edit_reply_markup(reply_markup=main_menu_kb(new_lang, auto))
        except Exception:
            pass
        return


    if data == "me":
        await db_ensure_user(user_id)
        row_user = await db_get_user(user_id)
        lang_u = user_lang_row(row_user) if row_user else DEFAULT_LANG
        _, _, paid, free, trial, pts, *_ = row_user
        free_total = free + (1 if trial else 0)
        auto = await get_auto_receive(user_id)
        await q.message.reply_text(
            I18N["balance"][lang_u].format(free=free_total, paid=paid, pts=pts),
            reply_markup=main_menu_kb(lang_u, auto)
        )
        await q.answer(); return

    if data == "change_name":
        await db_ensure_user(user_id)
        row_user = await db_get_user(user_id)
        lang_u = user_lang_row(row_user) if row_user else DEFAULT_LANG
        await q.message.reply_text(t("name_prompt", lang_u))
        await q.answer(); return

    if data == "shop":
        row_user = await db_get_user(user_id)
        lang_u = user_lang_row(row_user) if row_user else DEFAULT_LANG
        auto = await get_auto_receive(user_id)
        await q.message.reply_text(
            I18N["shop"][lang_u].format(
                p1=f"{PRICE_ONE:.2f}", p5=f"{PRICE_PACK5:.2f}",
                p7=f"{PRICE_PACK7:.2f}", p10=f"{PRICE_PACK10:.2f}"
            ),
            reply_markup=shop_kb(lang_u)
        )
        await q.answer(); return

    if data == "on_redeem":
        await db_ensure_user(user_id)
        row_user = await db_get_user(user_id)
        lang_u = user_lang_row(row_user) if row_user else DEFAULT_LANG
        _, _, paid, free, trial, pts, *_ = row_user
        auto = await get_auto_receive(user_id)
        if pts >= 20:
            await db_add_points(user_id, -20)
            await db_change_credits(user_id, free=1)
            await q.message.reply_text(t("redeem_ok", lang_u))
        else:
            await q.message.reply_text(t("redeem_no", lang_u, pts=pts))

        await q.answer(); return

    # ---- Ежемесячный бесплатный сигнал (раз в 30 дней) ----
    if data == "free_monthly":
        await db_ensure_user(user_id)
        # достаём язык и last_free_claim_ts
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute("SELECT lang, COALESCE(last_free_claim_ts,0) FROM users WHERE user_id=?", (user_id,))
            rowu = await cur.fetchone()
        lang_u = (rowu[0] if rowu and rowu[0] in LANGS else DEFAULT_LANG)
        last_ts = rowu[1] if rowu else 0

        COOL = 30*24*60*60  # 30 дней; можно заменить на календарный месяц
        now = now_ts()
        if last_ts and (now - last_ts) < COOL:
            await q.answer(I18N["free_claim_too_soon"][lang_u], show_alert=True)
            return

        # начисляем 1 free и фиксируем время
        await db_change_credits(user_id, free=+1)
        async with aiosqlite.connect(DB_PATH) as db:
            await db.execute("UPDATE users SET last_free_claim_ts=? WHERE user_id=?", (now, user_id))
            await db.commit()

        await q.answer()  # закрыть спиннер
        await q.message.reply_text(I18N["free_claim_ok"][lang_u])

        # перерисуем меню (на всякий)
        auto = await get_auto_receive(user_id)
        try:
            await q.message.reply_markup  # если есть сообщение, просто обновим клаву
            await q.message.edit_reply_markup(reply_markup=main_menu_kb(lang_u, auto))
        except Exception:
            pass
        return


    if data == "toggle_auto":
        # 🔒 2) Если уже есть активный WAIT — не дублируем запрос
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute("SELECT 1 FROM waits WHERE user_id=? LIMIT 1", (user_id,))
            w_exists = await cur.fetchone()
        if w_exists:
            await q.answer(
                "Ваш запрос уже на обработке. Пожалуйста, ожидайте." if lang == "ru"
                else "Your request is already being processed. Please wait.",
                show_alert=True
            )
            return
        # 🔒 1) Блокируем любые переключения, если есть активный WAIT
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute(
                "SELECT 1 FROM waits WHERE user_id=? LIMIT 1",
                (user_id,)
            )
            w_exists = await cur.fetchone()

        if w_exists:
            await q.answer(
                "Запрос уже отправлен. Дождитесь ответа менеджера." if lang == "ru"
                else "Request already sent. Please wait for the manager’s response.",
                show_alert=True
            )
            return
        # гарантируем, что юзер есть в БД
        if row is None:
            await db_ensure_user(user_id)
            row = await db_get_user(user_id)

        current = await get_auto_receive(user_id)
        new_flag = not current
        await set_auto_receive(user_id, new_flag)

        lang_u = user_lang_row(row)
        auto = await get_auto_receive(user_id)

        if new_flag:
            # если уже есть ожидание — просто подтверждаем и ничего не меняем
            async with aiosqlite.connect(DB_PATH) as db:
                cur = await db.execute("SELECT reserved_source FROM waits WHERE user_id=? LIMIT 1", (user_id,))
                exist = await cur.fetchone()

            if not exist:
                # пробуем списать 1 кредит
                src = await reserve_one_credit(user_id)
                if not src:
                    await q.answer("Нет кредитов! Not have a credits!", show_alert=True)
                    # перерисуем меню и выходим
                    await q.message.reply_text("Пополните Баланс / Can add credits", reply_markup=main_menu_kb(lang_u, False))
                    await set_auto_receive(user_id, False)  # откатить флаг
                    return

                # создаём ожидание с пометкой, откуда списали
                async with aiosqlite.connect(DB_PATH) as db:
                    await db.execute(
                        "INSERT INTO waits(user_id, created_ts, reserved_source) VALUES(?,?,?)",
                        (user_id, now_ts(), src)
                    )
                    await db.commit()

            # сообщаем пользователю
            await q.message.reply_text(
                "Запрос принят. Ожидайте выдачи сигнала (до 30 минут)." if lang_u=="ru"
                else "Request accepted. Please wait for a signal (up to 30 minutes)."
            )
            # уведомляем менеджеров
            note = f"🟢 AUTO: user {user_id} is ready to receive a signal"
            for admin in ADMIN_IDS:
                try:
                    await context.bot.send_message(chat_id=admin, text=note, reply_markup=manager_wait_kb(user_id))
                except Exception:
                    pass
            await q.answer("ON")

        else:
            # снять ожидание и вернуть ровно зарезервированный кредит (если был)
            async with aiosqlite.connect(DB_PATH) as db:
                cur = await db.execute(
                    "SELECT id, reserved_source FROM waits WHERE user_id=? ORDER BY id DESC LIMIT 1",
                    (user_id,)
                )
                r = await cur.fetchone()
                if r:
                    wid, rsrc = r[0], r[1]
                    if rsrc:  # был резерв при AUTO
                        await refund_reserved(user_id, rsrc)
                    # удаляем только этот wait
                    await db.execute("DELETE FROM waits WHERE id=?", (wid,))
                    await db.commit()
            await q.answer("OFF")


        # показать новое меню (без edit для надёжности)
        try:
            await q.message.reply_text("Готово.", reply_markup=main_menu_kb(lang_u, new_flag))
        except Exception:
            pass
        return



    if data.startswith("top:"):
        n = int(data.split(":")[1])
        # переиспользуем твой on_top
        fake_update = Update(update.update_id, message=q.message)
        await on_top(fake_update, context, n)
        await q.answer()
        return
#
    ##if data == "get_signal":
        # вызовем on_signal, но сообщать будем через q.message.chat_id
        # переиспользуем логику on_signal без «подделки» update.message
        ##fake_update = Update(update.update_id, message=q.message)  # переиспользуем message из колбэка
        ##return await on_signal(fake_update, context)//
#
    if data.startswith("buy:"):
        qty = int(data.split(":")[1])
        
        # Определяем цену
        price_map = {1: PRICE_ONE, 5: PRICE_PACK5, 7: PRICE_PACK7, 10: PRICE_PACK10}
        price = price_map.get(qty)
        if not price:
            return await q.answer("Invalid package", show_alert=True)
        
        # Создаем invoice через CryptoBot
        if not crypto_client:
            await q.answer("Payment system not configured. Contact admin.", show_alert=True)
            return
        
        try:
            # Создаем инвойс
            description_text = {
                "ru": f"{qty} сигнал{'ов' if qty > 1 else ''}",
                "en": f"{qty} signal{'s' if qty > 1 else ''}"
            }
            
            invoice = await crypto_client.create_invoice(
                asset="USDT",
                amount=price,
                description=description_text.get(lang, description_text["en"]),
                payload=f"{user_id}:{qty}",
                expires_in=3600
            )
            
            # Сохраняем инвойс в БД
            async with aiosqlite.connect(DB_PATH) as db:
                await db.execute(
                    "INSERT INTO invoices(invoice_id, user_id, quantity, amount, status, created_ts) VALUES(?,?,?,?,?,?)",
                    (invoice.invoice_id, user_id, qty, price, 'pending', now_ts())
                )
                await db.commit()
            
            # Отправляем ссылку на оплату
            pay_text = {
                "ru": f"💳 Оплата {qty} сигнал{'ов' if qty > 1 else ''} — ${price:.2f} USDT\n\n"
                      f"Нажмите кнопку ниже для оплаты через CryptoBot:",
                "en": f"💳 Payment for {qty} signal{'s' if qty > 1 else ''} — ${price:.2f} USDT\n\n"
                      f"Click the button below to pay via CryptoBot:"
            }
            
            pay_kb = InlineKeyboardMarkup([[
                InlineKeyboardButton("💳 Pay with CryptoBot" if lang == "en" else "💳 Оплатить через CryptoBot", 
                                   url=invoice.pay_url)
            ]])
            
            await q.message.reply_text(pay_text.get(lang, pay_text["en"]), reply_markup=pay_kb)
            await q.answer()
            
        except Exception as e:
            log(f"CryptoBot error: {e}")
            await q.answer("Payment error. Please try again later.", show_alert=True)
        
        return

    if data.startswith("mgr_send:"):
        if not is_manager(user_id):
            return await q.answer(t("not_manager", lang), show_alert=True)
        target = int(data.split(":")[1])
        context.user_data["mgr_target"] = target
        await q.message.reply_text(
            "✅ Введите сигнал в формате:\n"
            "SYMBOL SIDE SL TP\n\n"
            "Примеры:\n"
            "• Sol Long 182.5 184\n"
            "• BTCUSDT Short 95000 92000\n"
            "• ETH L 3200 3350"
        )


    if data.startswith("judge:"):
        if not is_manager(user_id):
            return await q.answer(t("not_manager", lang), show_alert=True)
        _, did, dec = data.split(":")
        await judge_decision(update, context, int(did), dec)
        return

    if data.startswith("notify:"):
        if not is_manager(user_id):
            return await q.answer(t("not_manager", lang), show_alert=True)
        _, did = data.split(":")
        await notify_user_verdict(update, context, int(did))
        return

    if data.startswith("dispute:"):
        uid_hash = data.split(":")[1]
        d = await find_delivery_by_uid_hash(uid_hash, user_id)
        if not d:
            return await q.answer("Сигнал не найден / Not found", show_alert=True)
        await set_frozen(user_id, True)
        for admin in ADMIN_IDS:
            try:
                kb = InlineKeyboardMarkup([
                    [InlineKeyboardButton("Оставить WIN", callback_data=f"review:{d['id']}:win"),
                     InlineKeyboardButton("Изменить на LOSS", callback_data=f"review:{d['id']}:loss")],
                    [InlineKeyboardButton("Снять фриз и уведомить", callback_data=f"unfreeze:{d['id']}")]
                ])
                await context.bot.send_message(admin, f"СПОР d#{d['id']} u{user_id} ({d['symbol']} {d['side']})", reply_markup=kb)
            except Exception:
                pass
        await q.answer()
        await q.edit_message_reply_markup(reply_markup=None)
        await q.message.reply_text(I18N["dispute_sent"][lang])
        return

    if data.startswith("review:"):
        if not is_manager(user_id):
            return await q.answer(t("not_manager", lang), show_alert=True)
        _, did, dec = data.split(":")
        await review_adjust(update, context, int(did), dec)
        return

    if data.startswith("unfreeze:"):
        if not is_manager(user_id):
            return await q.answer(t("not_manager", lang), show_alert=True)
        _, did = data.split(":")
        await unfreeze_and_notify(update, context, int(did))
        return

async def on_manager_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    import re
    from telegram.error import Forbidden, BadRequest

    # только менеджеры
    if update.effective_user.id not in ADMIN_IDS:
        return
    target = context.user_data.get("mgr_target")
    if not target:
        return

    def parse_signal_line(text: str):
        """
        Простой формат: SYMBOL SIDE SL TP
        Пример: Sol Long 182.5 184
        """
        parts = text.strip().split()
        if len(parts) != 4:
            raise ValueError("Нужно ровно 4 значения: SYMBOL SIDE SL TP")
        
        symbol = parts[0].upper()
        side = parts[1].upper()
        
        # Нормализуем side (поддержка L/S/LONG/SHORT/BUY/SELL)
        if side in ("L", "LONG", "BUY"):
            side = "LONG"
        elif side in ("S", "SHORT", "SELL"):
            side = "SHORT"
        else:
            raise ValueError("SIDE должен быть LONG/SHORT (или L/S)")
        
        # Парсим числа (поддержка запятой и точки)
        try:
            sl = float(parts[2].replace(",", "."))
            tp = float(parts[3].replace(",", "."))
        except ValueError:
            raise ValueError("SL и TP должны быть числами")
        
        return symbol, side, sl, tp, ""

    text = update.message.text

    # Парсим сигнал
    try:
        symbol, side, sl, tp1, note = parse_signal_line(text)
    except Exception as e:
        return await update.message.reply_text(
            f"❌ Формат не распознан: {str(e)}\n\n"
            "✅ Правильный формат:\n"
            "SYMBOL SIDE SL TP\n\n"
            "Примеры:\n"
            "• Sol Long 182.5 184\n"
            "• BTCUSDT Short 95000 92000\n"
            "• ETH L 3200 3350"
        )

    # 2) резервируем кредит у пользователя
    ent = await reserve_one_credit(target)
    #if ent is None:
    #    await update.message.reply_text(f"У пользователя {target} нет доступных сигналов.")
    #    return
    
    # 3) записываем в БД (entry_* не используем)
    uid = uid_for(target)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO deliveries(user_id, uid, symbol, side, entry_low, entry_high, sl, tp1, note, sent_ts, status, source)
            VALUES(?,?,?,?,?,?,?,?,?,?, 'pending', ?)
        """, (target, uid, symbol, side, 0.0, 0.0, sl, tp1, note, now_ts(), ent))
        await db.execute("DELETE FROM waits WHERE user_id=?", (target,))
        await db.commit()

    # 4) отправляем пользователю с защитой и понятной диагностикой
    row = await db_get_user(target); lang = user_lang_row(row)
    uid_hash = uid[-6:]
    payload = render_signal_text(symbol, side, 0.0, 0.0, sl, tp1, note, uid_hash, lang)

    try:
        await update.get_bot().send_message(chat_id=target, text=payload, protect_content=True)
        await update.message.reply_text(
            f"Отправлено пользователю {target}. Теперь выбери вердикт:",
            reply_markup=manager_judge_kb(await latest_delivery_id(target))
        )
        log(f"Signal sent to {target}")
    except Forbidden as e:
        # пользователь ни разу не писал боту / заблокировал
        await update.message.reply_text(
            f"Не удалось отправить пользователю {target}: нет диалога с ботом (blocked/never started). "
            f"Попросите пользователя написать боту /start."
        )
    except BadRequest as e:
        await update.message.reply_text(f"BadRequest при доставке: {e.message}")
    except Exception as e:
        await update.message.reply_text(f"Ошибка при доставке: {e}")
    finally:
        context.user_data["mgr_target"] = None

async def latest_delivery_id(user_id:int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT id FROM deliveries WHERE user_id=? ORDER BY id DESC LIMIT 1", (user_id,))
        r = await cur.fetchone()
        return r[0] if r else 0

async def find_delivery_by_uid_hash(uid_hash:str, user_id:int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT id, uid, symbol, side FROM deliveries WHERE user_id=? ORDER BY id DESC LIMIT 20", (user_id,))
        rows = await cur.fetchall()
        for r in rows:
            if r[1].endswith(uid_hash):
                return {"id": r[0], "uid": r[1], "symbol": r[2], "side": r[3]}
    return None

async def judge_decision(update: Update, context: ContextTypes.DEFAULT_TYPE, delivery_id:int, decision:str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id, status, source FROM deliveries WHERE id=?", (delivery_id,))
        row = await cur.fetchone()
        if not row:
            return await update.callback_query.answer("delivery not found", show_alert=True)
        user_id, status, source = row
        if status != "pending":
            return await update.callback_query.answer("already decided", show_alert=True)
        await db.execute("UPDATE deliveries SET status=? WHERE id=?", (decision, delivery_id))
        await db.commit()

    if decision == "loss":
        await db_change_credits(user_id, free=+1)
        await db_add_points(user_id, +3)
    else:
        # WIN: НИЧЕГО НЕ СПИСЫВАЕМ — кнопка уже списала
        await db_add_points(user_id, +2)


    await update.callback_query.edit_message_text(
        f"d#{delivery_id}: решение {decision.upper()} сохранено. Нажми «Показать вердикт пользователю».",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("Показать вердикт пользователю", callback_data=f"notify:{delivery_id}")]
        ])
    )

    log(f"DECISION {decision} for user {user_id}")

async def notify_user_verdict(update: Update, context: ContextTypes.DEFAULT_TYPE, delivery_id:int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id, uid, status FROM deliveries WHERE id=?", (delivery_id,))
        r = await cur.fetchone()
    if not r:
        return await update.callback_query.answer("not found", show_alert=True)
    user_id, uid, status = r
    row = await db_get_user(user_id); lang = user_lang_row(row)
    text = t("result_win" if status=="win" else "result_loss", lang, uid=uid[-6:])
    try:
        await context.bot.send_message(chat_id=user_id, text=text, reply_markup=decision_kb(uid[-6:], lang))
        await update.callback_query.edit_message_text(f"d#{delivery_id}: вердикт отправлен пользователю.")
    except Exception:
        await update.callback_query.answer("cannot notify", show_alert=True)

async def review_adjust(update: Update, context: ContextTypes.DEFAULT_TYPE, delivery_id:int, decision:str):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id, status, source FROM deliveries WHERE id=?", (delivery_id,))
        row = await cur.fetchone()
        if not row:
            return await update.callback_query.answer("not found", show_alert=True)
        user_id, old_status, source = row
        if old_status == decision:
            return await update.callback_query.answer("no change", show_alert=True)
        # откат старого статуса
        if old_status == "loss":
            await db_change_credits(user_id, free=+1)
            await db_add_points(user_id, +3)
        elif old_status == "win":
            # вернуть списанное — упрощённо вернём paid
            await db_change_credits(user_id, paid=0)
            await db_add_points(user_id, 3)
        await db.execute("UPDATE deliveries SET status=? WHERE id=?", (decision, delivery_id))
        await db.commit()

    # применить новый
    if decision == "loss":
        await db_change_credits(user_id, free=+1)
        await db_add_points(user_id, +3)
    else:
        u = await db_get_user(user_id)
        paid, free, trial = u[2], u[3], u[4]
        if paid > 0:
            await db_change_credits(user_id, paid=-1)
        elif free > 0:
            await db_change_credits(user_id, free=-1)
        elif trial > 0:
            await db_change_credits(user_id, trial=-1)

    await update.callback_query.edit_message_text(f"d#{delivery_id}: спор решён как {decision.upper()}. Теперь «Снять фриз…».")
    log(f"REVIEW set {decision} for {user_id}")

async def unfreeze_and_notify(update: Update, context: ContextTypes.DEFAULT_TYPE, delivery_id:int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT user_id, status, uid FROM deliveries WHERE id=?", (delivery_id,))
        r = await cur.fetchone()
    if not r:
        return await update.callback_query.answer("not found", show_alert=True)
    user_id, status, uid = r
    await set_frozen(user_id, False)
    row = await db_get_user(user_id); lang = user_lang_row(row)
    text = t("result_win" if status=="win" else "result_loss", lang, uid=uid[-6:])
    try:
        await context.bot.send_message(chat_id=user_id, text=f"{text}\n\nСпор завершён. Спасибо за ожидание.")
        await update.callback_query.edit_message_text(f"d#{delivery_id}: фриз снят, пользователь уведомлён.")
    except Exception:
        pass

async def expire_waits(context: ContextTypes.DEFAULT_TYPE):
    ttl = 30 * 60  # 30 минут
    now = now_ts()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM waits WHERE (? - created_ts) > ?", (now, ttl))
        await db.commit()

# --------------------- Admin helpers ---------------------

async def cmd_grant(update, context):
    # Только менеджеры - для ЛЮБЫХ кредитов (paid/free)
    if not is_manager(update.effective_user.id):
        return await update.message.reply_text("Только для менеджеров.")
    # Проверка аргументов
    if len(context.args) < 3:
        return await update.message.reply_text(
            "Формат: /grant <user_id> <paid|free> <qty>\n"
            "Примеры:\n"
            "  /grant userid paid 5   (начислить 5 платных)\n"
            "  /grant userid free 3   (начислить 3 бесплатных)\n"
            "  /grant userid paid -2  (снять 2 платных)"
        )
    try:
        uid = int(context.args[0])
        credit_type = context.args[1].lower()
        qty = int(context.args[2])
    except (ValueError, IndexError):
        return await update.message.reply_text("Проверьте формат: user_id (число), тип (paid/free), qty (число).")

    if credit_type not in ('paid', 'free'):
        return await update.message.reply_text("Тип должен быть 'paid' или 'free'.")

    await db_ensure_user(uid)
    
    if credit_type == 'paid':
        await db_change_credits(uid, paid=qty)
        row = await db_get_user(uid)
        paid_now = row[2] if row else 0
        await update.message.reply_text(f"OK: paid {qty:+d} → теперь у {uid}: {paid_now}")
    else:  # free
        await db_change_credits(uid, free=qty)
        row = await db_get_user(uid)
        free_now = row[3] if row else 0
        await update.message.reply_text(f"OK: free {qty:+d} → теперь у {uid}: {free_now}")


async def cmd_grande(update, context):
    # Только менеджеры - для ПЛАТНЫХ кредитов
    if not is_manager(update.effective_user.id):
        return await update.message.reply_text("Только для менеджеров.")
    # Проверка аргументов
    if len(context.args) < 2:
        return await update.message.reply_text(
            "Формат: /grande <user_id> <qty>\n"
            "Примеры:\n"
            "  /grande userid 5   (начислить 5 платных)\n"
            "  /grande userid -2  (снять 2 платных)"
        )
    try:
        uid = int(context.args[0])
        qty = int(context.args[1])
    except ValueError:
        return await update.message.reply_text("user_id и qty должны быть числами.")

    await db_ensure_user(uid)
    await db_change_credits(uid, paid=qty)

    row = await db_get_user(uid)
    paid_now = row[2] if row else 0
    await update.message.reply_text(f"OK: paid {qty:+d} → теперь у {uid}: {paid_now}")


async def cmd_points(update, context):
    if not is_manager(update.effective_user.id):
        return await update.message.reply_text("Только для менеджеров.")
    if len(context.args) < 2:
        return await update.message.reply_text("Формат: /points <user_id> <delta>")
    uid = int(context.args[0])
    delta = int(context.args[1])
    await db_ensure_user(uid)
    await db_add_points(uid, delta)
    # покажем текущий баланс очков
    row = await db_get_user(uid)
    pts = row[5] if row else 0
    await update.message.reply_text(f"OK: очки {('+', '')[delta<0]}{delta} → теперь у {uid}: {pts}")

# --------------------- NPC ---------------------

async def npc_init():
    if not ENABLE_NPC: return
    async with aiosqlite.connect(DB_PATH) as db:
        for name in NPC_NAMES:
            nid = -abs(secrets.randbelow(10_000_000))
            await db.execute("""
                INSERT OR IGNORE INTO users(user_id, is_npc, nickname, points, paid_credits, free_credits, trial_free)
                VALUES (?,?,?,?,?,?,?)
            """, (nid, 1, name, random.randint(5,50), 0, 0, 0))
        await db.commit()
    log("NPC ready")


async def npc_tick(context: ContextTypes.DEFAULT_TYPE):
    if not ENABLE_NPC: return
    cnt = random.randint(2,4)
    async with aiosqlite.connect(DB_PATH) as db:
        for _ in range(cnt):
            cur = await db.execute("SELECT user_id FROM users WHERE is_npc=1 ORDER BY RANDOM() LIMIT 1")
            r = await cur.fetchone()
            if not r: continue
            nid = r[0]
            delta = random.choice([+3, +3, -1, 0])
            await db.execute("UPDATE users SET points = MAX(0, points + ?) WHERE user_id=?", (delta, nid))
        await db.commit()

async def check_paid_invoices(context: ContextTypes.DEFAULT_TYPE):
    """Проверяет оплаченные инвойсы и начисляет кредиты"""
    if not crypto_client:
        return
    
    try:
        # Получаем pending инвойсы из БД
        async with aiosqlite.connect(DB_PATH) as db:
            cur = await db.execute(
                "SELECT invoice_id, user_id, quantity FROM invoices WHERE status='pending'"
            )
            pending = await cur.fetchall()
        
        if not pending:
            return
        
        # Получаем оплаченные инвойсы от CryptoBot
        paid_invoices = await crypto_client.get_invoices(invoice_ids=",".join(str(inv[0]) for inv in pending))
        
        # Обрабатываем оплаченные инвойсы
        for invoice in paid_invoices:
            if invoice.status == "paid":
                # Находим в нашем списке
                for inv_id, user_id, qty in pending:
                    if invoice.invoice_id == inv_id:
                        # Начисляем кредиты
                        await db_ensure_user(user_id)
                        await db_change_credits(user_id, paid=qty)
                        
                        # Обновляем статус в БД
                        async with aiosqlite.connect(DB_PATH) as db:
                            await db.execute(
                                "UPDATE invoices SET status='paid' WHERE invoice_id=?",
                                (inv_id,)
                            )
                            await db.commit()
                        
                        # Уведомляем пользователя
                        try:
                            row = await db_get_user(user_id)
                            lang = user_lang_row(row) if row else DEFAULT_LANG
                            
                            success_msg = {
                                "ru": f"✅ Оплата получена!\nНачислено {qty} платных сигнал{'ов' if qty > 1 else ''}.\n\n"
                                      f"Используйте команду /me для проверки баланса.",
                                "en": f"✅ Payment received!\n{qty} paid signal{'s' if qty > 1 else ''} added to your account.\n\n"
                                      f"Use /me command to check your balance."
                            }
                            
                            await context.bot.send_message(
                                chat_id=user_id,
                                text=success_msg.get(lang, success_msg["en"])
                            )
                        except Exception as e:
                            log(f"Failed to notify user {user_id}: {e}")
                        
                        log(f"Invoice {inv_id} paid: granted {qty} credits to user {user_id}")
                        break
        
    except Exception as e:
        log(f"Error checking invoices: {e}")

# ====================== Main ======================

def main():
    global crypto_client
    
    token = os.getenv("BOT_TOKEN", "")
    if not token:
        raise RuntimeError("BOT_TOKEN env var is required")

    app = Application.builder().token(token).build()

    # Инициализацию БД/NPC делаем через post_init job
    async def post_init(_: Application):
        global crypto_client
        
        await db_init()
        await npc_init()
        
        # Инициализируем CryptoPay клиент
        if CRYPTOBOT_TOKEN:
            network = Networks.TEST_NET if CRYPTOBOT_TESTNET else Networks.MAIN_NET
            crypto_client = AioCryptoPay(token=CRYPTOBOT_TOKEN, network=network)
            log(f"CryptoBot client initialized ({'testnet' if CRYPTOBOT_TESTNET else 'mainnet'})")
        
        # NPC tick каждые 5 минут
        app.job_queue.run_repeating(npc_tick, interval=300, first=60)
        app.job_queue.run_repeating(expire_waits, interval=120, first=180)  # чистим каждые 2 мин
        # Проверка оплаченных инвойсов каждые 30 секунд
        if crypto_client:
            app.job_queue.run_repeating(check_paid_invoices, interval=30, first=10)
            log("CryptoBot payment checking enabled")
        print("✅ Бот запущен / Bot started")
    
    async def post_shutdown(_: Application):
        global crypto_client
        # Закрываем CryptoPay клиент
        if crypto_client:
            await crypto_client.close()
            log("CryptoBot client closed")

    app.post_init = post_init
    app.post_shutdown = post_shutdown

    # handlers
    app.add_handler(CommandHandler("start", on_start))
    app.add_handler(CommandHandler("lang", on_lang))
    app.add_handler(CommandHandler("me", on_me))
    app.add_handler(CommandHandler("shop", on_shop))
    app.add_handler(CommandHandler("redeem", on_redeem))
    app.add_handler(CommandHandler("name", on_name))
    app.add_handler(CommandHandler("signal", on_signal))
    app.add_handler(CommandHandler("top7", lambda u,c: on_top(u,c,7)))
    app.add_handler(CommandHandler("top25", lambda u,c: on_top(u,c,25)))
    app.add_handler(CommandHandler("grant", cmd_grant))  # бесплатные кредиты
    app.add_handler(CommandHandler("points", cmd_points))

    app.add_handler(CallbackQueryHandler(cb_handler))
    app.add_handler(MessageHandler(filters.TEXT & filters.ChatType.PRIVATE, on_manager_text))
    app.add_handler(CommandHandler("points", cmd_points))
    app.add_handler(CommandHandler("grande", cmd_grande))
    app.add_handler(CommandHandler("grantpaid", cmd_grande))  # синоним


    # Старт: PTB 21.x (без asyncio.run / без updater)
    app.run_polling(allowed_updates=None)

# небольшой хэндлер топа (вынес лениво)
async def on_top(update: Update, context: ContextTypes.DEFAULT_TYPE, limit:int):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COALESCE(nickname, CAST(user_id AS TEXT)), points FROM users WHERE is_npc=1 OR points>0 ORDER BY points DESC LIMIT ?", (limit,))
        rows = await cur.fetchall()
    if not rows:
        return await update.message.reply_text("Таблица пуста.")
    lines = [f"🏆 TOP {limit}"]
    for i,(name, pts) in enumerate(rows,1):
        lines.append(f"{i}. {name}: {pts}")
    await update.message.reply_text("\n".join(lines))

if __name__ == "__main__":
    main()


