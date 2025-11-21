import logging
import os
from datetime import datetime

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

# ---------- ЛОГІНГ ----------
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ---------- КОНФІГ ----------
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("TELEGRAM_BOT_TOKEN not set in environment variables")

# опційно: ID чату/користувача, куди відправляти службові повідомлення
ADMIN_CHAT_ID = os.environ.get("ADMIN_CHAT_ID")  # наприклад: "123456789"

# список піцематів (поки статично, потім можна винести в БД)
PIZZAMATS = [
    {
        "id": 1,
        "name": "Dream Town 1",
        "address": "ТРЦ «Dream Town 1», Оболонський проспект, 1-Б, 1 поверх",
        "description": "Біля фудкорт-зони",
    },
    {
        "id": 2,
        "name": "Варшавський мікрорайон",
        "address": "ЖК «Варшавський мікрорайон», вул. Семена Скляренка, 17, лобі",
        "description": "У лобі житлового комплексу",
    },
    {
        "id": 3,
        "name": "Поділ",
        "address": "Поділ, вул. Верхній Вал, 10, біля входу в супермаркет",
        "description": "Біля входу в супермаркет",
    },
]

# ---------- КОНСТАНТИ СТАНІВ ДЛЯ CONVERSATIONHANDLER ----------
(
    MAIN_MENU,
    REPORT_LOCATION,
    REPORT_PROBLEM,
    REPORT_WHEN,
    REPORT_PHOTO,
    REPORT_CONTACT,
    IDEA_TEXT,
    IDEA_CONTACT,
) = range(8)

# ---------- КЛАВІАТУРИ ----------
MAIN_MENU_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["📍 Адреси піцематів"],
        ["🚧 Піцемат не працює"],
        ["🍕 Хочу нову піцу в меню"],
    ],
    resize_keyboard=True,
)

PIZZAMAT_CHOICES = [p["name"] for p in PIZZAMATS] + ["Інша адреса (напишу сам)"]
PIZZAMAT_KEYBOARD = ReplyKeyboardMarkup(
    [PIZZAMAT_CHOICES[i : i + 2] for i in range(0, len(PIZZAMAT_CHOICES), 2)],
    resize_keyboard=True,
)


def find_pizzamat_by_name(name: str):
    for p in PIZZAMATS:
        if p["name"] == name:
            return p
    return None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    await update.message.reply_text(
        f"Вітаю, {user.first_name or 'друже'}! 👋\n"
        "Я бот сервісу піци з автоматів 🍕\n\n"
        "Обери потрібний пункт меню:",
        reply_markup=MAIN_MENU_KEYBOARD,
    )
    return MAIN_MENU


# ====== 1. АДРЕСИ ПІЦЕМАТІВ ======
async def show_pizzamats(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text_lines = ["Наші піцемати в Києві:"]
    for p in PIZZAMATS:
        text_lines.append(
            f"• {p['name']}\n  Адреса: {p['address']}\n  Опис: {p['description']}"
        )
    text_lines.append("\nМожеш обрати піцемат, щоб використати його в інших запитах.")
    await update.message.reply_text("\n\n".join(text_lines))
    return MAIN_MENU


# ====== 2. ПІЦЕМАТ НЕ ПРАЦЮЄ ======
async def report_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "Дуже шкода, що виникла проблема 😔\n"
        "1️⃣ Обери піцемат, де сталася проблема, або вибери «Інша адреса (напишу сам)».",
        reply_markup=PIZZAMAT_KEYBOARD,
    )
    return REPORT_LOCATION


async def report_location(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    choice = update.message.text.strip()
    if choice in [p["name"] for p in PIZZAMATS]:
        pizzamat = find_pizzamat_by_name(choice)
        context.user_data["pizzamat"] = pizzamat["name"]
        context.user_data["pizzamat_address"] = pizzamat["address"]
    else:
        context.user_data["pizzamat"] = "Інша"
        await update.message.reply_text(
            "Напиши, будь ласка, адресу або максимально детальний опис місця, "
            "де стоїть піцемат."
        )
        return REPORT_LOCATION + 100

    await update.message.reply_text(
        "2️⃣ Опиши, будь ласка, коротко проблему.\n"
        "Наприклад:\n"
        "– Не приймає оплату\n"
        "– Не видала піцу\n"
        "– Завис екран\n"
        "– Піца була зіпсована\n"
        "– Щось інше",
        reply_markup=ReplyKeyboardRemove(),
    )
    return REPORT_PROBLEM


async def report_custom_address(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    addr = update.message.text.strip()
    context.user_data["pizzamat_address"] = addr
    await update.message.reply_text(
        "2️⃣ Опиши, будь ласка, коротко проблему.\n"
        "Наприклад:\n"
        "– Не приймає оплату\n"
        "– Не видала піцу\n"
        "– Завис екран\n"
        "– Піца була зіпсована\n"
        "– Щось інше",
        reply_markup=ReplyKeyboardRemove(),
    )
    return REPORT_PROBLEM


async def report_problem(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["problem"] = update.message.text.strip()
    await update.message.reply_text(
        "3️⃣ Коли це сталося?\n"
        "Напиши, будь ласка, наприклад: «сьогодні о 14:30» або «вчора ввечері».",
    )
    return REPORT_WHEN


async def report_when(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["when"] = update.message.text.strip()
    await update.message.reply_text(
        "4️⃣ Якщо є фото/відео проблеми – надішли, будь ласка.\n"
        "Якщо немає – просто напиши «Без фото».",
    )
    return REPORT_PHOTO


async def report_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    if update.message.photo:
        photo = update.message.photo[-1]
        context.user_data["photo_file_id"] = photo.file_id
    else:
        context.user_data["photo_file_id"] = None

    await update.message.reply_text(
        "5️⃣ Залиш, будь ласка, контакт для зворотного зв’язку "
        "(телефон або нік у Telegram). Якщо не хочеш – напиши «Без контакту».",
    )
    return REPORT_CONTACT


async def report_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    contact = update.message.text.strip()
    if contact.lower() == "без контакту":
        contact = None
    context.user_data["contact"] = contact

    ud = context.user_data
    report_text = (
        "⚠️ НОВЕ ЗВЕРНЕННЯ: ПІЦЕМАТ НЕ ПРАЦЮЄ\n\n"
        f"📍 Локація: {ud.get('pizzamat_address', 'не вказано')}\n"
        f"📝 Опис проблеми: {ud.get('problem', 'не вказано')}\n"
        f"🕒 Коли сталося: {ud.get('when', 'не вказано')}\n"
        f"👤 Контакт клієнта: {ud.get('contact', 'не вказано')}\n"
        f"🕰 Час звернення (бот): {datetime.utcnow().isoformat()} UTC\n"
    )

    if ADMIN_CHAT_ID:
        try:
            await context.bot.send_message(chat_id=int(ADMIN_CHAT_ID), text=report_text)
            if ud.get("photo_file_id"):
                await context.bot.send_photo(
                    chat_id=int(ADMIN_CHAT_ID),
                    photo=ud["photo_file_id"],
                    caption="Фото від клієнта",
                )
        except Exception as e:
            logger.error("Не вдалося надіслати звернення в ADMIN_CHAT_ID: %s", e)

    await update.message.reply_text(
        "✅ Дякуємо! Звернення зафіксовано.\n"
        "Наші технічні спеціалісти перевірять піцемат якнайшвидше.\n\n"
        "Повертаю в головне меню 👇",
        reply_markup=MAIN_MENU_KEYBOARD,
    )

    context.user_data.clear()
    return MAIN_MENU


# ====== 3. НОВА ПІЦА В МЕНЮ ======
async def idea_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(
        "Ми постійно працюємо над новими смаками 🤤\n\n"
        "Напиши, будь ласка, яку нову піцу ти хотів би побачити в асортименті.\n"
        "Можеш описати:\n"
        "– назву або тип (наприклад, «4 сири», «дуже гостра»)\n"
        "– бажані інгредієнти\n"
        "– тип тіста (тонке / пухке)",
        reply_markup=ReplyKeyboardRemove(),
    )
    return IDEA_TEXT


async def idea_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data["idea"] = update.message.text.strip()
    await update.message.reply_text(
        "Дякуємо за ідею! 🙌\n\n"
        "Якщо хочеш, залиш контакт (телефон або нік у Telegram), "
        "і ми повідомимо, коли з’являться нові види піци.\n"
        "Якщо не хочеш — напиши «Без контакту».",
    )
    return IDEA_CONTACT


async def idea_contact(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    contact = update.message.text.strip()
    if contact.lower() == "без контакту":
        contact = None
    context.user_data["contact"] = contact

    ud = context.user_data
    idea_text_admin = (
        "💡 НОВА ІДЕЯ ПІЦИ\n\n"
        f"🍕 Опис: {ud.get('idea', 'не вказано')}\n"
        f"👤 Контакт: {ud.get('contact', 'не вказано')}\n"
        f"🕰 Час (бот): {datetime.utcnow().isoformat()} UTC\n"
    )

    if ADMIN_CHAT_ID:
        try:
            await context.bot.send_message(
                chat_id=int(ADMIN_CHAT_ID),
                text=idea_text_admin,
            )
        except Exception as e:
            logger.error("Не вдалося надіслати ідею в ADMIN_CHAT_ID: %s", e)

    await update.message.reply_text(
        "Дякуємо! Твою пропозицію збережено 🙏\n\n"
        "Повертаю в головне меню 👇",
        reply_markup=MAIN_MENU_KEYBOARD,
    )
    context.user_data.clear()
    return MAIN_MENU


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(
        "Дію скасовано. Повертаю в головне меню 👇",
        reply_markup=MAIN_MENU_KEYBOARD,
    )
    context.user_data.clear()
    return MAIN_MENU


def main() -> None:
    application = ApplicationBuilder().token(BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MAIN_MENU: [
                MessageHandler(
                    filters.Regex("^📍 Адреси піцематів$"),
                    show_pizzamats,
                ),
                MessageHandler(
                    filters.Regex("^🚧 Піцемат не працює$"),
                    report_start,
                ),
                MessageHandler(
                    filters.Regex("^🍕 Хочу нову піцу в меню$"),
                    idea_start,
                ),
            ],
            REPORT_LOCATION: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, report_location),
            ],
            REPORT_LOCATION + 100: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, report_custom_address),
            ],
            REPORT_PROBLEM: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, report_problem),
            ],
            REPORT_WHEN: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, report_when),
            ],
            REPORT_PHOTO: [
                MessageHandler(
                    (filters.PHOTO | filters.TEXT) & ~filters.COMMAND,
                    report_photo,
                ),
            ],
            REPORT_CONTACT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, report_contact),
            ],
            IDEA_TEXT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, idea_text),
            ],
            IDEA_CONTACT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, idea_contact),
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel), CommandHandler("start", start)],
    )

    application.add_handler(conv_handler)

    logger.info("Bot started. Running polling...")
    application.run_polling()


if __name__ == "__main__":
    main()
