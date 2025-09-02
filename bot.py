import asyncio
import logging

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types.message import Message

from config import BOT_TOKEN
from models import TgUserData
from questions import questions
from llm_utils import (
    determine_position_from_greeting,
    generate_technology_question,
    check_answer_and_determine_position
)

users: dict[int, TgUserData] = {}

async def main():
    storage = MemoryStorage()  # хранилище состояний
    dp = Dispatcher(storage=storage)  # диспетчер: управление маршрутизацией сообщений
    bot = Bot(token=BOT_TOKEN, parse_mode=None)
    logging.basicConfig(level=logging.INFO)

    @dp.channel_post(Command(commands=["start"]))
    async def start(message: Message) -> None:
        """
        Этот обработчик вызывается, когда пользователь отправляет команду /start.
        Он инициализирует данные пользователя в словаре users с начальным состоянием waiting_for_greeting.
        """
        try:
            logging.info(f"Received start command from chat {message.chat.id}")
            users[message.chat.id] = TgUserData(
                num_message=0,
                state="waiting_for_greeting",
                position=None,
                answers=[]
            )
            logging.info(f"User {message.chat.id} initialized with state: {users[message.chat.id]}")
        except Exception as e:
            logging.error(f"Error in start command: {e}")

    @dp.channel_post(F.text)
    async def repl(message: Message) -> None:
        """
        Этот обработчик вызывается при получении текстовых сообщений.
        Он проверяет, существует ли пользователь в словаре users, и если нет, просит начать с команды /start.
        """
        try:
            cid = message.chat.id
            logging.info(f"Received text message from chat {cid}: {message.text}")
            if cid not in users:
                logging.info(f"User {cid} not found in users dict")
                await message.answer("Пожалуйста, начните с команды /start")
                return

            if users[cid]["state"] == "waiting_for_greeting":
                position = await determine_position_from_greeting(message.text)
                if position:
                    position = position.strip('[]')
                    if position in questions:
                        users[cid]["position"] = position
                        users[cid]["state"] = "active"
                        await message.answer(questions[position][users[cid]["num_message"]])
                        users[cid]["num_message"] += 1
                    else:
                        await message.answer("Пожалуйста, укажите корректную вакансию.")
                else:
                    await message.answer("Пожалуйста, укажите, на какую вакансию вы претендуете.")

            elif users[cid]["state"] == "active":
                if users[cid]["num_message"] < len(questions[users[cid]["position"]]):
                    users[cid]["answers"].append(message.text)
                    await message.answer(questions[users[cid]["position"]][users[cid]["num_message"]])
                    users[cid]["num_message"] += 1
                else:
                    technology_question = await generate_technology_question(users[cid]["answers"])
                    if technology_question.startswith("Вы подходите на позицию: [Некомпетентный соискатель]"):
                        await message.answer(technology_question)
                        users[cid] = TgUserData(
                            num_message=0,
                            state="finished",
                            position=technology_question,
                            answers=[]
                        )
                    else:
                        await message.answer(technology_question)
                        users[cid]["state"] = "waiting_for_technology_answer"

            elif users[cid]["state"] == "waiting_for_technology_answer":
                position = await check_answer_and_determine_position(users[cid]["answers"], message.text)
                users[cid] = TgUserData(
                    num_message=0,
                    state="finished",
                    position=position,
                    answers=[]
                )
                await message.answer(position)
        except Exception as e:
            logging.error(f"Error in repl function: {e}")

    @dp.channel_post(~F.text)
    async def empty(message: Message) -> None:
        """
        Этот обработчик вызывается при получении нетекстовых сообщений
        и просит пользователя отправлять только текстовые сообщения.
        """
        try:
            logging.info(f"Received non-text message from chat {message.chat.id}")
            await message.answer("Бот принимает только текст")
        except Exception as e:
            logging.error(f"Error in empty function: {e}")


    # Запуск бота: удаляется вебхук и запускается опрос сервера Telegram на наличие новых сообщений.
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("Webhook deleted and polling started")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
