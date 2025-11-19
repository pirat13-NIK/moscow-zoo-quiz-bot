import telebot
from telebot.types import ReplyKeyboardMarkup, KeyboardButton
from quiz_logic import QuizLogic
from config import TOKEN

# Создание бота
bot = telebot.TeleBot(TOKEN)

# Хранилище состояния пользователей
user_states = {}

# Инициализация логики викторины
quiz_logic = QuizLogic()

def create_keyboard(buttons):
    """Создать клавиатуру с кнопками"""
    keyboard = ReplyKeyboardMarkup(resize_keyboard=True)
    for row in buttons:
        keyboard.row(*[KeyboardButton(btn) for btn in row])
    return keyboard

@bot.message_handler(commands=['start', 'help'])
def handle_start_help(message):
    """Обработка команд /start и /help"""
    user_id = message.from_user.id

    # Инициализация состояния пользователя
    user_states[user_id] = {
        "current_question": 0,
        "scores": {},
        "quiz_completed": False
    }

    text = """
*Кто ты в царстве зверей? Найди своего двойника в Московском зоопарке!*

В лабиринтах столицы скрывается целый мир. Мир, где правят когти, клювы и инстинкты.
Готов узнать, какое могучее сердце бьётся в унисон с твоим? 
Сверни с асфальтовой тропы на звериную — и мы откроем твоего тотемного зверя!

*Доступные команды:*
/start, /help - показать эту инструкцию
/quiz - начать викторину
    """

    keyboard = create_keyboard([["Начать викторину!"]])
    bot.send_message(message.chat.id, text, reply_markup=keyboard, parse_mode='Markdown')

@bot.message_handler(commands=['quiz'])
def handle_quiz_start(message):
    """Обработка команды /quiz - начало викторины"""
    user_id = message.from_user.id

    # Сброс состояния
    user_states[user_id] = {
        "current_question": 0,
        "scores": {},
        "quiz_completed": False
    }

    ask_question(message.chat.id, user_id)

def ask_question(chat_id, user_id):
    """Задать вопрос пользователю"""
    user_state = user_states.get(user_id)
    if not user_state:
        return

    current_q = user_state["current_question"]

    # Проверка завершения викторины
    if current_q >= quiz_logic.get_total_questions():
        show_result(chat_id, user_id)
        return

    # Получение вопроса
    question = quiz_logic.get_question(current_q)
    if not question:
        bot.send_message(chat_id, "Произошла ошибка при загрузке вопросов")
        return

    # Создание клавиатуры с вариантами ответов
    answers = [answer["text"] for answer in question["answers"]]
    keyboard = create_keyboard([answers])

    text = f"*Вопрос {current_q + 1}/{quiz_logic.get_total_questions()}:*\n\n{question['text']}"
    bot.send_message(chat_id, text, reply_markup=keyboard, parse_mode='Markdown')

def show_result(chat_id, user_id):
    """Показать результат викторины"""
    user_state = user_states.get(user_id)
    if not user_state:
        return

    scores = user_state["scores"]

    # Расчет результата
    result_animal = quiz_logic.calculate_result(scores)
    if not result_animal:
        bot.send_message(chat_id, "Не удалось определить результат. Попробуйте еще раз!")
        return

    result_info = quiz_logic.get_result_info(result_animal)
    if not result_info:
        bot.send_message(chat_id, "Информация о результате не найдена!")
        return

    # Формирование текста результата
    result_text = f"*Вердикт: твой дух родственен {result_animal}.*\n\n"
    result_text += f"{result_info['description']}\n\n"
    result_text += f"*Знай своего тотема:* {result_info['fact']}\n\n"
    result_text += f"*Готов подтвердить свою связь?* Стань опекуном {result_animal} в Московском зоопарке."

    keyboard = create_keyboard([["Узнать об опеке"], ["Пройти еще раз"]])

    # Отправка только текстового результата
    bot.send_message(chat_id, result_text, reply_markup=keyboard, parse_mode='Markdown')

    user_state["quiz_completed"] = True

@bot.message_handler(func=lambda message: message.text == "Начать викторину!")
def handle_start_quiz(message):
    """Обработка кнопки 'Начать викторину!'"""
    handle_quiz_start(message)

@bot.message_handler(func=lambda message: message.text == "Пройти еще раз")
def handle_restart_quiz(message):
    """Обработка кнопки 'Пройти еще раз'"""
    handle_start_help(message)

@bot.message_handler(func=lambda message: message.text == "Узнать об опеке")
def handle_adoption_info(message):
    """Обработка кнопки 'Узнать об опеке'"""
    adoption_text = """
*🏹 Прими вызов судьбы: Стань Защитником своего тотема!*

Твое тотемное животное ждет не только духовной, но и реальной поддержки. Вступи в ряды Хранителей Московского зоопарка и возьми своего зверя под персональную опеку.

*Твоя миссия:*
• Обеспечить лучшие условия жизни
• Участвовать в судьбе своего подопечного
• Положить начало легенде о великом Хранителе

*Карта к цели:*
🗺️ https://moscowzoo.ru/my-zoo/become-a-guardian
📯 +7 (499) 255-53-75

*Прими вызов и оставь свой след в истории!*
    """

    keyboard = create_keyboard([["Пройти еще раз"]])
    bot.send_message(message.chat.id, adoption_text, reply_markup=keyboard, parse_mode='Markdown')

@bot.message_handler(func=lambda message: message.text == "Найти нового союзника")
def handle_new_ally(message):
    """Обработка кнопки 'Найти нового союзника'"""
    handle_start_help(message)

@bot.message_handler(content_types=['text'])
def handle_quiz_answers(message):
    """Обработка ответов на вопросы викторины"""
    user_id = message.from_user.id
    user_state = user_states.get(user_id)

    if not user_state or user_state["quiz_completed"]:
        return

    current_q = user_state["current_question"]
    question = quiz_logic.get_question(current_q)

    if not question:
        return

    # Проверка валидности ответа
    valid_answers = [answer["text"] for answer in question["answers"]]
    if message.text not in valid_answers:
        bot.send_message(message.chat.id, "Пожалуйста, выбери ответ из предложенных вариантов")
        return

    # Обработка ответа
    user_state["scores"] = quiz_logic.process_answer(
        current_q, message.text, user_state["scores"]
    )

    # Переход к следующему вопросу
    user_state["current_question"] += 1
    ask_question(message.chat.id, user_id)



