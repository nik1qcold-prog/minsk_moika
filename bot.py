import asyncio
import json
import os
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import (
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
)

# Вставь сюда токен из @BotFather или задай переменную окружения BOT_TOKEN
BOT_TOKEN = os.getenv("BOT_TOKEN", "ВАШ_ТОКЕН_ИЗ_BOTFATHER")

# Ссылка на твой задеплоенный index.html (GitHub Pages / HTTPS)
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://ваш-логин.github.io/carwash-miniapp/")

# Telegram ID владельца / управляющего автомойки для перехвата низких оценок (1-3★)
OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID", "0"))

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Простая база в памяти: {user_id: {"balance": 15, "ref_by": None, "referrals": []}}
users_db: dict[int, dict] = {}


def get_user(user_id: int) -> dict:
    if user_id not in users_db:
        users_db[user_id] = {
            "balance": 15,
            "ref_by": None,
            "referrals": [],
        }
    return users_db[user_id]


def main_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="Открыть Клуб водителей",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ],
            [
                KeyboardButton(text="/spin"),
                KeyboardButton(text="/packs"),
            ],
            [
                KeyboardButton(text="/rate"),
                KeyboardButton(text="/balance"),
            ],
            [
                KeyboardButton(text="/ref"),
                KeyboardButton(text="/help"),
            ],
        ],
        resize_keyboard=True,
    )


@dp.message(Command("start"))
async def cmd_start(message: Message):
    user_id = message.from_user.id
    user = get_user(user_id)

    parts = (message.text or "").split(maxsplit=1)
    if len(parts) == 2 and parts[1].startswith("ref_"):
        ref_raw = parts[1].replace("ref_", "").strip()
        if ref_raw.isdigit():
            inviter_id = int(ref_raw)
            if inviter_id != user_id and user["ref_by"] is None:
                user["ref_by"] = inviter_id
                user["balance"] += 10
                inviter = get_user(inviter_id)
                inviter["balance"] += 10
                inviter["referrals"].append(user_id)
                try:
                    await bot.send_message(
                        inviter_id,
                        "По вашей реферальной ссылке зарегистрировался водитель! Вам начислено +10 BYN.",
                    )
                except Exception:
                    pass

    await message.answer(
        "Добро пожаловать в Клуб водителей автомойки.

"
        f"На вашем бонусном счёте: {user['balance']} BYN.
"
        "Жми кнопку ниже, чтобы открыть колесо бонусов и пакеты, или используй команды:
"
        "/spin — рулетка бонусов
"
        "/packs — выгодные пакеты и допы
"
        "/rate — оценить визит
"
        "/balance — проверить баланс
"
        "/ref — реферальная ссылка",
        reply_markup=main_keyboard(),
    )


@dp.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(
        "Доступные команды бота:
"
        "/start — запуск и приветствие
"
        "/spin — крутить колесо бонусов на мойку
"
        "/packs — абонементы и пакеты доп. услуг
"
        "/rate — оценка мойки (1–3★ уходит управляющему, 4–5★ — на Карты)
"
        "/balance — текущий бонусный баланс в BYN
"
        "/ref — ссылка для приглашения друзей (+10 BYN обоим)",
        reply_markup=main_keyboard(),
    )


@dp.message(Command("balance"))
async def cmd_balance(message: Message):
    user = get_user(message.from_user.id)
    await message.answer(
        f"Ваш текущий баланс: {user['balance']} BYN.
"
        f"Приглашено друзей: {len(user['referrals'])}.",
        reply_markup=main_keyboard(),
    )


@dp.message(Command("spin"))
async def cmd_spin(message: Message):
    await message.answer(
        "Откройте мини-приложение и крутите колесо бонусов на следующий заезд:",
        reply_markup=main_keyboard(),
    )


@dp.message(Command("packs"))
async def cmd_packs(message: Message):
    await message.answer(
        "Выгодные предложения для водителей:
"
        "• Абонемент «4 мойки по цене 3» — экономия до 25 BYN
"
        "• Пакет «Антидождь + чернение шин» — экономия 12 BYN
"
        "• Озонация салона + уход за кожей — экономия 15 BYN

"
        "Выберите нужные позиции внутри приложения по кнопке «Открыть Клуб водителей».",
        reply_markup=main_keyboard(),
    )


@dp.message(Command("rate"))
async def cmd_rate(message: Message):
    await message.answer(
        "Оцените качество мойки от 1 до 5 звёзд в мини-приложении.
"
        "Оценки 1–3★ передаются лично управляющему, а за 4–5★ начисляется +10 BYN.",
        reply_markup=main_keyboard(),
    )


@dp.message(Command("ref"))
async def cmd_ref(message: Message):
    me = await bot.get_me()
    user_id = message.from_user.id
    link = f"https://t.me/{me.username}?start=ref_{user_id}"
    await message.answer(
        "Ваша реферальная ссылка для друзей-водителей:
"
        f"{link}

"
        "За каждого друга по ссылке — +10 BYN вам и +10 BYN другу на мойку.",
        reply_markup=main_keyboard(),
    )


@dp.message(F.web_app_data)
async def handle_webapp_data(message: Message):
    raw = message.web_app_data.data
    user = get_user(message.from_user.id)

    try:
        data = json.loads(raw)
    except Exception:
        await message.answer(f"Получены данные из приложения: {raw}")
        return

    action = data.get("action")

    if action == "wheel_prize":
        prize = data.get("prize", "Бонус")
        await message.answer(f"Приз зафиксирован за вашим профилем: {prize}")

    elif action == "book_perks":
        items = data.get("items", [])
        joined = ", ".join(items) if items else "выбранные услуги"
        await message.answer(
            f"Заявка на пакеты передана на мойку: {joined}. Покажите экран на боксе."
        )

    elif action == "rating":
        stars = data.get("stars", 5)
        if isinstance(stars, int) and stars <= 3:
            await message.answer(
                "Спасибо за обратную связь. Передали сигнал управляющему мойки для разбора."
            )
            if OWNER_CHAT_ID:
                who = message.from_user.username or message.from_user.full_name
                await bot.send_message(
                    OWNER_CHAT_ID,
                    f"ВНИМАНИЕ: низкая оценка {stars}★ от клиента @{who} (ID: {message.from_user.id}).",
                )
        else:
            user["balance"] += 10
            await message.answer(
                f"Спасибо за {stars}★! Начислили +10 BYN на счёт. Текущий баланс: {user['balance']} BYN."
            )
    else:
        await message.answer(f"Событие из приложения обработано: {action}")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
