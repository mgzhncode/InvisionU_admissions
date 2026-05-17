from __future__ import annotations

import logging
import re
from typing import Dict

from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from .config import BOT_TOKEN
from .database import get_candidate, init_db, insert_candidate
from .scoring import score_candidate

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

(
    LANGUAGE,
    STAGE1_CONTINUE,
    FULL_NAME,
    EMAIL,
    PHONE,
    COUNTRY,
    OTHER_COUNTRY,
    CITY,
    OTHER_CITY,
    SCHOOL_TYPE,
    INSTITUTION_NAME,
    STUDY_LEVEL,
    CONSENT,
    STAGE2_CONTINUE,
    ACHIEVEMENTS,
    SKILLS,
    EXPERIENCE,
    TESTS,
    COURSES,
    STAGE2_TO_STAGE3,
    MOTIVATION,
    MOTIVATION_CONFIRM,
    QUIZ,
) = range(23)

LANGUAGE_CHOICES = {
    'Қазақша': 'kk',
    'Русский': 'ru',
    'English': 'en',
}

COUNTRY_CHOICES = {
    'kz': {'ru': 'Казахстан', 'en': 'Kazakhstan', 'kk': 'Қазақстан'},
    'other': {'ru': 'Другое', 'en': 'Other', 'kk': 'Басқа'},
}

SCHOOL_TYPE_CHOICES = {
    'school': {'ru': 'Школа', 'en': 'School', 'kk': 'Мектеп'},
    'college': {'ru': 'Колледж', 'en': 'College', 'kk': 'Колледж'},
}

KAZAKHSTAN_CITIES = {
    'almaty': {'ru': 'Алматы', 'en': 'Almaty', 'kk': 'Алматы'},
    'astana': {'ru': 'Астана', 'en': 'Astana', 'kk': 'Астана'},
    'shymkent': {'ru': 'Шымкент', 'en': 'Shymkent', 'kk': 'Шымкент'},
    'aktobe': {'ru': 'Актобе', 'en': 'Aktobe', 'kk': 'Ақтөбе'},
    'karaganda': {'ru': 'Караганда', 'en': 'Karaganda', 'kk': 'Қарағанды'},
    'taraz': {'ru': 'Тараз', 'en': 'Taraz', 'kk': 'Тараз'},
    'oskemen': {'ru': 'Усть-Каменогорск', 'en': 'Ust-Kamenogorsk', 'kk': 'Өскемен'},
    'pavlodar': {'ru': 'Павлодар', 'en': 'Pavlodar', 'kk': 'Павлодар'},
    'atyrau': {'ru': 'Атырау', 'en': 'Atyrau', 'kk': 'Атырау'},
    'semey': {'ru': 'Семей', 'en': 'Semey', 'kk': 'Семей'},
    'aktau': {'ru': 'Актау', 'en': 'Aktau', 'kk': 'Ақтау'},
    'kyzylorda': {'ru': 'Кызылорда', 'en': 'Kyzylorda', 'kk': 'Қызылорда'},
    'kostanay': {'ru': 'Костанай', 'en': 'Kostanay', 'kk': 'Қостанай'},
    'uralsk': {'ru': 'Уральск', 'en': 'Uralsk', 'kk': 'Орал'},
    'turkistan': {'ru': 'Туркестан', 'en': 'Turkistan', 'kk': 'Түркістан'},
    'petropavlovsk': {'ru': 'Петропавловск', 'en': 'Petropavlovsk', 'kk': 'Петропавл'},
    'kokshetau': {'ru': 'Кокшетау', 'en': 'Kokshetau', 'kk': 'Көкшетау'},
    'temirtau': {'ru': 'Темиртау', 'en': 'Temirtau', 'kk': 'Теміртау'},
    'taldykorgan': {'ru': 'Талдыкорган', 'en': 'Taldykorgan', 'kk': 'Талдықорған'},
    'ekibastuz': {'ru': 'Экибастуз', 'en': 'Ekibastuz', 'kk': 'Екібастұз'},
    'rudny': {'ru': 'Рудный', 'en': 'Rudny', 'kk': 'Рудный'},
    'other': {'ru': 'Другое', 'en': 'Other', 'kk': 'Басқа'},
}

QUIZ_OPTIONS = {
    1: {
        'ru': 'A. Сразу начинаю действовать',
        'kk': 'A. Бірден әрекетке көшемін',
        'en': 'A. I start acting immediately',
    },
    2: {
        'ru': 'B. Думаю, как сделать лучше и интереснее',
        'kk': 'B. Қалай жақсы әрі қызық жасауға болатынын ойлаймын',
        'en': 'B. I think how to make it better and more creative',
    },
    3: {
        'ru': 'C. Слежу, чтобы всем было комфортно',
        'kk': 'C. Барлығына ыңғайлы болуын қадағалаймын',
        'en': 'C. I make sure everyone feels comfortable',
    },
    4: {
        'ru': 'D. Анализирую план и риски',
        'kk': 'D. Жоспар мен тәуекелдерді талдаймын',
        'en': 'D. I analyze the plan and risks',
    },
}

QUIZ_QUESTIONS = {
    'ru': [
        {'question': 'Когда в команде появляется новая задача, что ты делаешь первым?', 'options': {'A': 'Сразу начинаю действовать', 'B': 'Думаю, как сделать лучше и интереснее', 'C': 'Слежу, чтобы всем было комфортно', 'D': 'Анализирую план и риски'}},
        {'question': 'Что чаще всего замечают в тебе люди?', 'options': {'A': 'Энергичность', 'B': 'Необычные идеи', 'C': 'Поддержку и доброту', 'D': 'Ум и продуманность'}},
        {'question': 'Если проект идёт плохо, ты обычно…', 'options': {'A': 'Берёшь ситуацию в руки', 'B': 'Ищешь новый подход', 'C': 'Успокаиваешь команду', 'D': 'Пытаешься понять причину'}},
        {'question': 'Что тебе нравится больше всего?', 'options': {'A': 'Добиваться результата', 'B': 'Придумывать новое', 'C': 'Помогать людям', 'D': 'Разбираться в сложном'}},
        {'question': 'На собрании ты чаще…', 'options': {'A': 'Ведёшь обсуждение', 'B': 'Предлагаешь идеи', 'C': 'Слушаешь и объединяешь людей', 'D': 'Задаёшь точные вопросы'}},
        {'question': 'Если времени мало, ты…', 'options': {'A': 'Быстро принимаешь решение', 'B': 'Импровизируешь', 'C': 'Договариваешься с людьми', 'D': 'Выбираешь самый логичный путь'}},
        {'question': 'Твоя сильная сторона — это…', 'options': {'A': 'Уверенность', 'B': 'Воображение', 'C': 'Эмпатия', 'D': 'Аналитика'}},
        {'question': 'Когда ты работаешь над чем-то важным, тебе важнее…', 'options': {'A': 'Чтобы всё двигалось', 'B': 'Чтобы это было оригинально', 'C': 'Чтобы всем было понятно и удобно', 'D': 'Чтобы всё было правильно'}},
        {'question': 'Как ты чаще решаешь проблемы?', 'options': {'A': 'Через действие', 'B': 'Через нестандартную идею', 'C': 'Через разговор с людьми', 'D': 'Через анализ фактов'}},
        {'question': 'Какой стиль тебе ближе?', 'options': {'A': 'Лидер-двигатель', 'B': 'Лидер-вдохновитель', 'C': 'Лидер-наставник', 'D': 'Лидер-стратег'}},
        {'question': 'Если в группе конфликт, ты…', 'options': {'A': 'Жёстко предлагаешь решение', 'B': 'Предлагаешь новый взгляд', 'C': 'Стараешься примирить всех', 'D': 'Смотришь на причины конфликта'}},
        {'question': 'Что тебя больше мотивирует?', 'options': {'A': 'Победа и результат', 'B': 'Свобода создавать', 'C': 'Благодарность людей', 'D': 'Понимание и смысл'}},
        {'question': 'В новой среде ты обычно…', 'options': {'A': 'Быстро проявляешь себя', 'B': 'Замечаешь возможности', 'C': 'Находишь общий язык с людьми', 'D': 'Наблюдаешь и изучаешь'}},
        {'question': 'Что тебе легче всего?', 'options': {'A': 'Мотивировать на действие', 'B': 'Видеть необычные решения', 'C': 'Поддерживать командный дух', 'D': 'Строить чёткую систему'}},
        {'question': 'Какой отзыв тебе подходит больше?', 'options': {'A': 'Он ведёт за собой', 'B': 'У него сильные идеи', 'C': 'С ним легко работать', 'D': 'Он всё хорошо продумывает'}},
        {'question': 'В сложной ситуации ты больше доверяешь…', 'options': {'A': 'Смелости', 'B': 'Интуиции', 'C': 'Людям', 'D': 'Логике'}},
        {'question': 'Что ты обычно приносишь в команду?', 'options': {'A': 'Напор и движение', 'B': 'Свежие идеи', 'C': 'Поддержку и сплочённость', 'D': 'Порядок и понимание'}},
        {'question': 'Если тебе нужно выступить, ты…', 'options': {'A': 'Уверенно убеждаешь', 'B': 'Рассказываешь ярко и интересно', 'C': 'Стараешься быть ближе к людям', 'D': 'Говоришь чётко и по делу'}},
        {'question': 'Для тебя успех — это…', 'options': {'A': 'Когда есть сильный результат', 'B': 'Когда создано что-то новое', 'C': 'Когда люди довольны', 'D': 'Когда всё работает правильно'}},
        {'question': 'Что тебе ближе всего по характеру?', 'options': {'A': 'Решительный', 'B': 'Творческий', 'C': 'Чуткий', 'D': 'Рассудительный'}},
    ],
    'kk': [
        {'question': 'Топта жаңа тапсырма пайда болса, сен ең алдымен не істейсің?', 'options': {'A': 'Бірден әрекетке көшемін', 'B': 'Қалай жақсы әрі қызық жасауға болатынын ойлаймын', 'C': 'Барлығына ыңғайлы болуын қадағалаймын', 'D': 'Жоспар мен тәуекелдерді талдаймын'}},
        {'question': 'Адамдар сенен нені жиі байқайды?', 'options': {'A': 'Белсенділік', 'B': 'Ерекше идеялар', 'C': 'Қолдау мен мейірімділік', 'D': 'Ақыл мен ойлылық'}},
        {'question': 'Егер жоба нашар жүрсе, сен әдетте…', 'options': {'A': 'Жағдайды өз қолыңа аласың', 'B': 'Жаңа тәсіл іздейсің', 'C': 'Команданы тыныштандырасың', 'D': 'Себебін түсінуге тырысасың'}},
        {'question': 'Саған ең көп не ұнайды?', 'options': {'A': 'Нәтижеге жету', 'B': 'Жаңа нәрсе ойлап табу', 'C': 'Адамдарға көмектесу', 'D': 'Күрделі нәрсені түсіну'}},
        {'question': 'Жиналыста сен көбіне…', 'options': {'A': 'Талқылауды жүргізесің', 'B': 'Идеялар ұсынасың', 'C': 'Тыңдап, адамдарды біріктіресің', 'D': 'Нақты сұрақтар қоясың'}},
        {'question': 'Уақыт аз болса, сен…', 'options': {'A': 'Тез шешім қабылдайсың', 'B': 'Импровизация жасайсың', 'C': 'Адамдармен келісесің', 'D': 'Ең логикалық жолды таңдайсың'}},
        {'question': 'Сенің күшті жағың — …', 'options': {'A': 'Сенімділік', 'B': 'Қиял', 'C': 'Эмпатия', 'D': 'Талдау'}},
        {'question': 'Маңызды нәрсемен жұмыс істегенде, саған маңыздысы…', 'options': {'A': 'Істің алға жылжуы', 'B': 'Оның ерекше болуы', 'C': 'Барлығына түсінікті әрі ыңғайлы болуы', 'D': 'Барлығы дұрыс болуы'}},
        {'question': 'Мәселелерді қалай жиі шешесің?', 'options': {'A': 'Әрекет арқылы', 'B': 'Ерекше идея арқылы', 'C': 'Адамдармен сөйлесу арқылы', 'D': 'Фактілерді талдау арқылы'}},
        {'question': 'Қай стиль саған жақын?', 'options': {'A': 'Іске итермелейтін лидер', 'B': 'Шабыт беретін лидер', 'C': 'Қолдаушы лидер', 'D': 'Стратег лидер'}},
        {'question': 'Топта келіспеушілік болса, сен…', 'options': {'A': 'Нақты шешім ұсынасың', 'B': 'Жаңа көзқарас ұсынасың', 'C': 'Барлығын татуластыруға тырысасың', 'D': 'Қақтығыстың себептерін қарайсың'}},
        {'question': 'Сені не көбірек ынталандырады?', 'options': {'A': 'Жеңіс пен нәтиже', 'B': 'Жасау еркіндігі', 'C': 'Адамдардың алғысы', 'D': 'Түсіну мен мағына'}},
        {'question': 'Жаңа ортада сен әдетте…', 'options': {'A': 'Өзіңді тез көрсетесің', 'B': 'Мүмкіндіктерді байқайсың', 'C': 'Адамдармен тез тіл табысасың', 'D': 'Бақылайсың және зерттейсің'}},
        {'question': 'Саған не оңайырақ?', 'options': {'A': 'Әрекетке ынталандыру', 'B': 'Ерекше шешімдерді көру', 'C': 'Командалық рухты сақтау', 'D': 'Нақты жүйе құру'}},
        {'question': 'Қай пікір саған көбірек сай келеді?', 'options': {'A': 'Ол соңынан ертеді', 'B': 'Оның идеялары мықты', 'C': 'Онымен жұмыс істеу оңай', 'D': 'Ол бәрін жақсы ойластырады'}},
        {'question': 'Қиын жағдайда сен көбірек неге сенесің?', 'options': {'A': 'Батылдыққа', 'B': 'Интуицияға', 'C': 'Адамдарға', 'D': 'Логикаға'}},
        {'question': 'Сен командаға әдетте не алып келесің?', 'options': {'A': 'Қуат пен қозғалыс', 'B': 'Жаңа идеялар', 'C': 'Қолдау мен бірлік', 'D': 'Тәртіп пен түсінік'}},
        {'question': 'Егер саған сөйлеу керек болса, сен…', 'options': {'A': 'Сенімді түрде иландырасың', 'B': 'Қызықты және жарқын айтып бересің', 'C': 'Адамдарға жақын болуға тырысасың', 'D': 'Нақты әрі мәнді сөйлейсің'}},
        {'question': 'Сен үшін жетістік — бұл…', 'options': {'A': 'Күшті нәтиже болғанда', 'B': 'Жаңа нәрсе жасалғанда', 'C': 'Адамдар риза болғанда', 'D': 'Барлығы дұрыс жұмыс істегенде'}},
        {'question': 'Мінезіңе не көбірек жақын?', 'options': {'A': 'Батыл, шешімді', 'B': 'Шығармашыл', 'C': 'Сезімтал', 'D': 'Парасатты'}},
    ],
    'en': [
        {'question': 'When a new task appears in a team, what do you do first?', 'options': {'A': 'I start acting immediately', 'B': 'I think how to make it better and more creative', 'C': 'I make sure everyone feels comfortable', 'D': 'I analyze the plan and risks'}},
        {'question': 'What do people notice about you most often?', 'options': {'A': 'Energy', 'B': 'Original ideas', 'C': 'Support and kindness', 'D': 'Thoughtfulness and intelligence'}},
        {'question': 'If a project is going badly, you usually…', 'options': {'A': 'Take control', 'B': 'Look for a new approach', 'C': 'Calm the team', 'D': 'Try to understand the cause'}},
        {'question': 'What do you enjoy the most?', 'options': {'A': 'Achieving results', 'B': 'Creating something new', 'C': 'Helping people', 'D': 'Understanding complex things'}},
        {'question': 'In a meeting, you usually…', 'options': {'A': 'Lead the discussion', 'B': 'Offer ideas', 'C': 'Listen and connect people', 'D': 'Ask precise questions'}},
        {'question': 'If there is little time, you…', 'options': {'A': 'Make a quick decision', 'B': 'Improvise', 'C': 'Coordinate with people', 'D': 'Choose the most logical path'}},
        {'question': 'Your strong side is…', 'options': {'A': 'Confidence', 'B': 'Imagination', 'C': 'Empathy', 'D': 'Analysis'}},
        {'question': 'When working on something important, what matters more to you?', 'options': {'A': 'Progress', 'B': 'Originality', 'C': 'Clarity and comfort for everyone', 'D': 'Correctness'}},
        {'question': 'How do you usually solve problems?', 'options': {'A': 'Through action', 'B': 'Through a creative idea', 'C': 'Through conversation with people', 'D': 'Through analyzing facts'}},
        {'question': 'Which style is closer to you?', 'options': {'A': 'Driving leader', 'B': 'Inspiring leader', 'C': 'Supportive leader', 'D': 'Strategic leader'}},
        {'question': 'If there is a conflict in a group, you…', 'options': {'A': 'Firmly suggest a solution', 'B': 'Offer a fresh perspective', 'C': 'Try to reconcile everyone', 'D': 'Look at the reasons behind it'}},
        {'question': 'What motivates you most?', 'options': {'A': 'Winning and results', 'B': 'Freedom to create', 'C': 'People’s appreciation', 'D': 'Understanding and meaning'}},
        {'question': 'In a new environment, you usually…', 'options': {'A': 'Show yourself quickly', 'B': 'Notice opportunities', 'C': 'Build rapport with people', 'D': 'Observe and study'}},
        {'question': 'What is easiest for you?', 'options': {'A': 'Motivate people to act', 'B': 'See unusual solutions', 'C': 'Maintain team spirit', 'D': 'Build a clear system'}},
        {'question': 'Which feedback suits you best?', 'options': {'A': 'This person leads others', 'B': 'This person has strong ideas', 'C': 'It is easy to work with this person', 'D': 'This person thinks everything through well'}},
        {'question': 'In a difficult situation, you trust more in…', 'options': {'A': 'Courage', 'B': 'Intuition', 'C': 'People', 'D': 'Logic'}},
        {'question': 'What do you usually bring to a team?', 'options': {'A': 'Drive and momentum', 'B': 'Fresh ideas', 'C': 'Support and unity', 'D': 'Structure and understanding'}},
        {'question': 'If you need to speak publicly, you…', 'options': {'A': 'Persuade confidently', 'B': 'Make it vivid and interesting', 'C': 'Try to connect with people', 'D': 'Speak clearly and logically'}},
        {'question': 'Success for you is…', 'options': {'A': 'When there is a strong result', 'B': 'When something new is created', 'C': 'When people are satisfied', 'D': 'When everything works correctly'}},
        {'question': 'What fits your character best?', 'options': {'A': 'Decisive', 'B': 'Creative', 'C': 'Caring', 'D': 'Thoughtful'}},
    ],
}


TEXTS = {
    'ru': {
        'greeting': 'Сәлем! inVision U-ға өтініш беру ботына қош келдіңіз.\nЗдравствуйте! Добро пожаловать в бот подачи заявки inVision U.\nHello! Welcome to the inVision U application bot.',
        'choose_language': 'Тілді таңдаңыз.\nПожалуйста, выберите язык.\nPlease choose a language.',
        'lang_invalid': 'Пожалуйста, выберите язык кнопкой ниже.',
        'continue': 'Продолжить',
        'invalid_continue': 'Пожалуйста, нажмите кнопку «Продолжить».',
        'stage1_intro': 'Здравствуйте! Вас приветствует приёмная комиссия inVision U.\nДля рассмотрения вашей заявки необходимо пройти 4 этапа отбора.\nПожалуйста, внимательно заполните данные и ответьте на вопросы каждого этапа.\nПосле успешного завершения всех этапов ваша анкета будет передана на рассмотрение приёмной комиссии.',
        'stage1_continue_prompt': 'Нажмите «Продолжить», чтобы перейти к заполнению.',
        'stage1_fill_intro': 'Хорошо, начнём с основной информации.\nПожалуйста, отвечайте внимательно и указывайте только достоверные данные.',
        'ask_full_name': 'Укажите ваше имя и фамилию.',
        'invalid_full_name': 'Пожалуйста, укажите имя и фамилию текстом.',
        'ask_email': 'Укажите вашу электронную почту.',
        'invalid_email': 'Пожалуйста, введите корректный email, например name@example.com.',
        'ask_phone': 'Укажите ваш номер телефона.',
        'invalid_phone': 'Пожалуйста, введите корректный номер телефона цифрами, можно с + в начале.',
        'ask_country': 'Выберите страну.',
        'invalid_country': 'Пожалуйста, выберите страну кнопкой ниже.',
        'ask_other_country': 'Укажите вашу страну.',
        'invalid_other_country': 'Пожалуйста, укажите страну текстом, без цифр.',
        'ask_city_kz': 'Выберите ваш город из списка ниже. Если вашего города нет, нажмите «Другое».',
        'invalid_city_kz': 'Пожалуйста, выберите город кнопкой ниже.',
        'ask_other_city': 'Укажите ваш город.',
        'invalid_other_city': 'Пожалуйста, укажите город текстом.',
        'ask_school_type': 'Выберите тип вашего учебного заведения.',
        'invalid_school_type': 'Пожалуйста, выберите тип учебного заведения кнопкой ниже.',
        'ask_institution_name': 'Укажите полное название вашего учебного заведения.',
        'invalid_institution_name': 'Пожалуйста, укажите полное название учебного заведения текстом.',
        'ask_study_level': 'Укажите, в каком классе или на каком курсе вы обучаетесь.\nНапример: 10 класс, 11 класс, 1 курс, 2 курс',
        'invalid_study_level': 'Пожалуйста, укажите класс или курс текстом.',
        'consent_question': 'Подтверждаете ли вы согласие на обработку персональных данных для рассмотрения вашей заявки?',
        'consent_declined': 'Без согласия на обработку персональных данных мы не можем продолжить рассмотрение заявки.',
        'yes': 'Да',
        'no': 'Нет',
        'stage2_intro': 'Этап 2 из 4.\nНа этом этапе мы хотим лучше понять ваши навыки, опыт, достижения и академическую подготовку.\nПожалуйста, отвечайте внимательно и указывайте только достоверную информацию.\n\nНажмите «Продолжить», чтобы перейти к вопросам.',
        'ask_achievements': '1. Укажите ваши основные достижения.\n\nНапример: олимпиады, конкурсы, проекты, награды, сертификаты.',
        'invalid_achievements': 'Пожалуйста, укажите ваши достижения. Если достижений пока нет, напишите: Нет.',
        'ask_skills': '2. Укажите ваши ключевые навыки.\n\nНапример: English, Python, Java, Public Speaking, Leadership, Communication, Teamwork.',
        'invalid_skills': 'Пожалуйста, укажите ваши навыки. Если навыков пока нет, напишите: Нет.',
        'ask_experience': '3. Расскажите о вашем опыте участия в проектах, волонтёрстве, клубах, стажировках или лабораториях.\n\nНапример: волонтёрство, AI lab, школьные проекты, дебатный клуб, стартап, стажировка.',
        'invalid_experience': 'Пожалуйста, кратко опишите ваш опыт. Если опыта пока нет, напишите: Нет.',
        'ask_tests': '4. Укажите, какие академические или международные тесты вы сдавали, и напишите ваши результаты.\n\nНапример: SAT, IELTS, UBT, TOEFL.',
        'invalid_tests': 'Пожалуйста, укажите название теста и результат. Если вы не сдавали тесты, напишите: Не сдавал(а).',
        'ask_courses': '5. Проходили ли вы дополнительные курсы, программы, лагеря или образовательные проекты?\n\nЕсли да, укажите их название.',
        'invalid_courses': 'Пожалуйста, укажите название курсов или программ. Если не проходили, напишите: Нет.',
        'stage2_done': 'Спасибо! Этап 2 из 4 успешно завершён.\nТеперь перейдём к следующему этапу — мотивация и личный потенциал.',
        'stage3_intro': 'Этап 3 из 4. Напишите мотивационное письмо: почему вы хотите обучаться в inVision U и почему хотите поступить именно сюда. Вы можете отправить текст или PDF-файл.',
        'ask_motivation': 'Пожалуйста, отправьте мотивационное письмо текстом или PDF-файлом.',
        'invalid_motivation': 'Пожалуйста, отправьте осмысленный текст без цифр или PDF-файл.',
        'invalid_pdf': 'Подходит только PDF-файл.',
        'confirm_answer': 'Ваше мотивационное письмо получено.',
        'confirm_next_stage': 'Перейти к следующему этапу?',
        'confirm_invalid': 'Пожалуйста, ответьте кнопкой Да или Нет.',
        'rewrite_motivation': 'Хорошо, напишите или отправьте мотивационное письмо заново.',
        'stage4_intro': 'Этап 4 из 4. Мини-тест талантов и лидерских качеств. Для каждого вопроса выберите один вариант ответа: A, B, C или D.',
        'quiz_select_option': 'Пожалуйста, выберите один вариант ответа с помощью кнопок ниже.',
        'final_message': 'Спасибо за ваши ответы.\nВы успешно прошли все этапы приемной комиссии.\nВаша заявка отправлена на рассмотрение.',
        'score': 'Общий score',
        'baseline': 'Baseline score',
        'recommendation': 'Recommendation',
        'ai_risk': 'AI-writing risk',
        'strengths': 'Сильные стороны',
        'checks': 'Что комиссия проверит вручную',
        'cancelled': 'Анкета отменена.',
        'recommendation_map': {
            'High priority for committee review': 'Высокий приоритет для комиссии',
            'Recommend interview / shortlist review': 'Рекомендуется интервью / shortlist review',
            'Manual review required': 'Требуется ручная проверка',
            'Low priority for current shortlist': 'Низкий приоритет для текущего shortlist',
        },
    },
    'en': {
        'greeting': 'Сәлем! inVision U-ға өтініш беру ботына қош келдіңіз.\nЗдравствуйте! Добро пожаловать в бот подачи заявки inVision U.\nHello! Welcome to the inVision U application bot.',
        'choose_language': 'Тілді таңдаңыз.\nПожалуйста, выберите язык.\nPlease choose a language.',
        'lang_invalid': 'Please choose a language using the buttons below.',
        'continue': 'Continue',
        'invalid_continue': 'Please press the “Continue” button.',
        'stage1_intro': 'Hello! You are welcomed by the inVision U admissions committee.\nTo review your application, you need to complete 4 selection stages.\nPlease fill in your information carefully and answer the questions at each stage.\nAfter successfully completing all stages, your application will be submitted to the admissions committee for review.',
        'stage1_continue_prompt': 'Press “Continue” to proceed to the application form.',
        'stage1_fill_intro': 'Great, let us start with your basic information.\nPlease answer carefully and provide only accurate information.',
        'ask_full_name': 'Please enter your full name.',
        'invalid_full_name': 'Please enter your full name as text.',
        'ask_email': 'Please enter your email address.',
        'invalid_email': 'Please enter a valid email, for example name@example.com.',
        'ask_phone': 'Please enter your phone number.',
        'invalid_phone': 'Please enter a valid phone number using digits, optionally with + at the beginning.',
        'ask_country': 'Please choose your country.',
        'invalid_country': 'Please choose your country using the buttons below.',
        'ask_other_country': 'Please type your country.',
        'invalid_other_country': 'Please enter your country as text without digits.',
        'ask_city_kz': 'Choose your city from the list below. If your city is not listed, press “Other”.',
        'invalid_city_kz': 'Please choose your city using the buttons below.',
        'ask_other_city': 'Please type your city.',
        'invalid_other_city': 'Please enter your city as text.',
        'ask_school_type': 'Choose the type of your educational institution.',
        'invalid_school_type': 'Please choose the institution type using the buttons below.',
        'ask_institution_name': 'Please enter the full name of your educational institution.',
        'invalid_institution_name': 'Please enter the full name of the institution as text.',
        'ask_study_level': 'Please indicate what grade or year you are currently studying in.\nFor example: Grade 10, Grade 11, Year 1, Year 2',
        'invalid_study_level': 'Please indicate your current grade or year as text.',
        'consent_question': 'Do you confirm your consent to the processing of personal data for the review of your application?',
        'consent_declined': 'Without consent to the processing of personal data, we cannot continue reviewing your application.',
        'yes': 'Yes',
        'no': 'No',
        'stage2_intro': 'Stage 2 of 4.\nAt this stage, we want to better understand your skills, experience, achievements, and academic preparation.\nPlease answer carefully and provide only accurate information.\n\nPress “Continue” to move to the questions.',
        'ask_achievements': '1. Please describe your main achievements.\n\nFor example: olympiads, competitions, projects, awards, certificates.',
        'invalid_achievements': 'Please describe your achievements. If you do not have any yet, write: No.',
        'ask_skills': '2. Please list your key skills.\n\nFor example: English, Python, Java, Public Speaking, Leadership, Communication, Teamwork.',
        'invalid_skills': 'Please list your skills. If you do not have any yet, write: No.',
        'ask_experience': '3. Tell us about your experience in projects, volunteering, clubs, internships, or laboratories.\n\nFor example: volunteering, AI lab, school projects, debate club, startup, internship.',
        'invalid_experience': 'Please briefly describe your experience. If you do not have any yet, write: No.',
        'ask_tests': '4. Please indicate which academic or international tests you have taken and write your results.\n\nFor example: SAT, IELTS, UBT, TOEFL.',
        'invalid_tests': 'Please provide the test name and result. If you have not taken any tests, write: Not taken.',
        'ask_courses': '5. Have you completed any additional courses, programs, camps, or educational projects?\n\nIf yes, please write their name.',
        'invalid_courses': 'Please provide the course or program name. If you have not completed any, write: No.',
        'stage2_done': 'Thank you! Stage 2 of 4 has been completed successfully.\nNow let us move to the next stage — motivation and personal potential.',
        'stage3_intro': 'Stage 3 of 4. Write a motivation letter explaining why you want to study at inVision U and why you want to join this program. You may send text or a PDF file.',
        'ask_motivation': 'Please send your motivation letter as text or PDF.',
        'invalid_motivation': 'Please send meaningful text without digits or a PDF file.',
        'invalid_pdf': 'Only PDF files are supported here.',
        'confirm_answer': 'Your motivation letter has been received.',
        'confirm_next_stage': 'Move to the next stage?',
        'confirm_invalid': 'Please answer using the Yes or No buttons.',
        'rewrite_motivation': 'Okay, please write or send your motivation letter again.',
        'stage4_intro': 'Stage 4 of 4. Mini talent and leadership test. Please choose one answer option for each question: A, B, C, or D.',
        'quiz_select_option': 'Please choose one answer option using the buttons below.',
        'final_message': 'Thank you for your answers.\nYou have successfully completed all stages of the admissions process.\nYour application has been submitted for review.',
        'score': 'Total score',
        'baseline': 'Baseline score',
        'recommendation': 'Recommendation',
        'ai_risk': 'AI-writing risk',
        'strengths': 'Strengths',
        'checks': 'What the committee will check manually',
        'cancelled': 'Application cancelled.',
        'recommendation_map': {
            'High priority for committee review': 'High priority for committee review',
            'Recommend interview / shortlist review': 'Recommend interview / shortlist review',
            'Manual review required': 'Manual review required',
            'Low priority for current shortlist': 'Low priority for current shortlist',
        },
    },
    'kk': {
        'greeting': 'Сәлем! inVision U-ға өтініш беру ботына қош келдіңіз.\nЗдравствуйте! Добро пожаловать в бот подачи заявки inVision U.\nHello! Welcome to the inVision U application bot.',
        'choose_language': 'Тілді таңдаңыз.\nПожалуйста, выберите язык.\nPlease choose a language.',
        'lang_invalid': 'Тілді төмендегі батырмалар арқылы таңдаңыз.',
        'continue': 'Жалғастыру',
        'invalid_continue': 'Өтінеміз, «Жалғастыру» батырмасын басыңыз.',
        'stage1_intro': 'Сәлеметсіз бе! Сізді inVision U қабылдау комиссиясы қарсы алады.\nӨтінішіңізді қарастыру үшін іріктеудің 4 кезеңінен өтуіңіз қажет.\nӨтінеміз, мәліметтерді мұқият толтырып, әр кезеңдегі сұрақтарға жауап беріңіз.\nБарлық кезеңдер сәтті аяқталғаннан кейін сіздің анкетаңыз қабылдау комиссиясының қарауына жіберіледі.',
        'stage1_continue_prompt': 'Толтыруға өту үшін «Жалғастыру» батырмасын басыңыз.',
        'stage1_fill_intro': 'Жақсы, енді негізгі ақпараттан бастайық.\nӨтінеміз, мұқият жауап беріп, тек шынайы деректерді көрсетіңіз.',
        'ask_full_name': 'Аты-жөніңізді көрсетіңіз.',
        'invalid_full_name': 'Өтінеміз, аты-жөніңізді мәтінмен жазыңыз.',
        'ask_email': 'Электрондық поштаңызды көрсетіңіз.',
        'invalid_email': 'Дұрыс email енгізіңіз, мысалы name@example.com.',
        'ask_phone': 'Телефон нөміріңізді көрсетіңіз.',
        'invalid_phone': 'Телефон нөмірін дұрыс енгізіңіз, цифрлармен, қажет болса басында + белгісімен.',
        'ask_country': 'Елді таңдаңыз.',
        'invalid_country': 'Елді төмендегі батырмалар арқылы таңдаңыз.',
        'ask_other_country': 'Еліңізді жазыңыз.',
        'invalid_other_country': 'Ел атауын цифрсыз мәтінмен енгізіңіз.',
        'ask_city_kz': 'Төмендегі тізімнен қалаңызды таңдаңыз. Егер қалаңыз тізімде болмаса, «Басқа» батырмасын басыңыз.',
        'invalid_city_kz': 'Қаланы төмендегі батырмалар арқылы таңдаңыз.',
        'ask_other_city': 'Қалаңызды жазыңыз.',
        'invalid_other_city': 'Қаланы мәтінмен енгізіңіз.',
        'ask_school_type': 'Оқу орныңыздың түрін таңдаңыз.',
        'invalid_school_type': 'Оқу орнының түрін төмендегі батырмалар арқылы таңдаңыз.',
        'ask_institution_name': 'Оқу орныңыздың толық атауын көрсетіңіз.',
        'invalid_institution_name': 'Өтінеміз, оқу орнының толық атауын мәтінмен жазыңыз.',
        'ask_study_level': 'Қазір қай сыныпта немесе қай курста оқитыныңызды көрсетіңіз.\nМысалы: 10 сынып, 11 сынып, 1 курс, 2 курс',
        'invalid_study_level': 'Өтінеміз, сыныпты немесе курсты мәтінмен жазыңыз.',
        'consent_question': 'Өтінішіңізді қарастыру үшін жеке деректеріңізді өңдеуге келісетініңізді растайсыз ба?',
        'consent_declined': 'Жеке деректерді өңдеуге келісімсіз біз өтінішіңізді қарастыруды жалғастыра алмаймыз.',
        'yes': 'Иә',
        'no': 'Жоқ',
        'stage2_intro': '2 / 4-кезең.\nБұл кезеңде біз сіздің дағдыларыңызды, тәжірибеңізді, жетістіктеріңізді және академиялық дайындығыңызды жақсырақ түсінгіміз келеді.\nӨтінеміз, мұқият жауап беріп, тек шынайы ақпарат беріңіз.\n\nСұрақтарға өту үшін «Жалғастыру» батырмасын басыңыз.',
        'ask_achievements': '1. Негізгі жетістіктеріңізді көрсетіңіз.\n\nМысалы: олимпиадалар, конкурстар, жобалар, марапаттар, сертификаттар.',
        'invalid_achievements': 'Өтінеміз, жетістіктеріңізді көрсетіңіз. Егер әзірге жетістіктеріңіз болмаса, былай жазыңыз: Жоқ.',
        'ask_skills': '2. Негізгі дағдыларыңызды көрсетіңіз.\n\nМысалы: English, Python, Java, Public Speaking, Leadership, Communication, Teamwork.',
        'invalid_skills': 'Өтінеміз, дағдыларыңызды көрсетіңіз. Егер әзірге дағдыларыңыз болмаса, былай жазыңыз: Жоқ.',
        'ask_experience': '3. Жобаларға, еріктілікке, клубтарға, тағылымдамаларға немесе зертханаларға қатысу тәжірибеңіз туралы жазыңыз.\n\nМысалы: еріктілік, AI lab, мектеп жобалары, дебат клубы, стартап, тағылымдама.',
        'invalid_experience': 'Өтінеміз, тәжірибеңізді қысқаша сипаттаңыз. Егер әзірге тәжірибеңіз болмаса, былай жазыңыз: Жоқ.',
        'ask_tests': '4. Қандай академиялық немесе халықаралық тесттер тапсырғаныңызды және нәтижелеріңізді көрсетіңіз.\n\nМысалы: SAT, IELTS, UBT, TOEFL.',
        'invalid_tests': 'Өтінеміз, тест атауын және нәтижеңізді көрсетіңіз. Егер тест тапсырмаған болсаңыз, былай жазыңыз: Тапсырмадым.',
        'ask_courses': '5. Қосымша курстардан, бағдарламалардан, лагерьлерден немесе білім беру жобаларынан өттіңіз бе?\n\nЕгер иә болса, олардың атауын көрсетіңіз.',
        'invalid_courses': 'Өтінеміз, курс немесе бағдарлама атауын көрсетіңіз. Егер өтпеген болсаңыз, былай жазыңыз: Жоқ.',
        'stage2_done': 'Рақмет! 2 / 4-кезең сәтті аяқталды.\nЕнді келесі кезеңге — мотивация және жеке әлеуетке өтеміз.',
        'stage3_intro': '3 / 4-кезең. Неліктен inVision U-да оқығыңыз келетінін және неге дәл осы бағдарламаға түскіңіз келетінін түсіндіретін мотивациялық хат жазыңыз. Мәтін немесе PDF файл жіберуге болады.',
        'ask_motivation': 'Мотивациялық хатыңызды мәтін немесе PDF түрінде жіберіңіз.',
        'invalid_motivation': 'Өтінеміз, цифрсыз мағыналы мәтін немесе PDF файл жіберіңіз.',
        'invalid_pdf': 'Мұнда тек PDF файл қабылданады.',
        'confirm_answer': 'Сіздің мотивациялық хатыңыз қабылданды.',
        'confirm_next_stage': 'Келесі кезеңге өтейік пе?',
        'confirm_invalid': 'Иә немесе Жоқ батырмаларымен жауап беріңіз.',
        'rewrite_motivation': 'Жақсы, мотивациялық хатыңызды қайта жазыңыз немесе қайта жіберіңіз.',
        'stage4_intro': '4 / 4-кезең. Мини таланттар мен лидерлік қасиеттер тесті. Әр сұраққа A, B, C немесе D жауаптарының бірін таңдаңыз.',
        'quiz_select_option': 'Төмендегі батырмалар арқылы бір жауап нұсқасын таңдаңыз.',
        'final_message': 'Жауаптарыңызға рақмет.\nСіз қабылдау комиссиясының барлық кезеңдерінен сәтті өттіңіз.\nСіздің өтінішіңіз қарауға жіберілді.',
        'score': 'Жалпы score',
        'baseline': 'Baseline score',
        'recommendation': 'Recommendation',
        'ai_risk': 'AI-writing risk',
        'strengths': 'Күшті жақтары',
        'checks': 'Комиссия қолмен тексеретін нәрселер',
        'cancelled': 'Анкета тоқтатылды.',
        'recommendation_map': {
            'High priority for committee review': 'Комиссия үшін жоғары басымдық',
            'Recommend interview / shortlist review': 'Сұхбат / shortlist review ұсынылады',
            'Manual review required': 'Қолмен тексеру қажет',
            'Low priority for current shortlist': 'Ағымдағы shortlist үшін төмен басымдық',
        },
    },
}

EMAIL_RE = re.compile(r'^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$', re.IGNORECASE)
PHONE_RE = re.compile(r'^\+?[0-9\-\s()]{7,20}$')


def tr(context: ContextTypes.DEFAULT_TYPE, key: str) -> str:
    lang = context.user_data.get('language', 'ru')
    return TEXTS.get(lang, TEXTS['ru']).get(key, key)


def continue_keyboard(context: ContextTypes.DEFAULT_TYPE) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([[tr(context, 'continue')]], resize_keyboard=True, one_time_keyboard=True)


def localize(context: ContextTypes.DEFAULT_TYPE, mapping: Dict[str, Dict[str, str]], code: str) -> str:
    lang = context.user_data.get('language', 'ru')
    return mapping[code][lang]


def localized_yes_no(context: ContextTypes.DEFAULT_TYPE) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup([[tr(context, 'yes'), tr(context, 'no')]], resize_keyboard=True, one_time_keyboard=True)


def school_type_keyboard(context: ContextTypes.DEFAULT_TYPE) -> ReplyKeyboardMarkup:
    lang = context.user_data.get('language', 'ru')
    return ReplyKeyboardMarkup(
        [[SCHOOL_TYPE_CHOICES['school'][lang], SCHOOL_TYPE_CHOICES['college'][lang]]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def is_valid_name(text: str) -> bool:
    cleaned = (text or '').strip()
    if len(cleaned) < 4 or len(cleaned.split()) < 2:
        return False
    return bool(re.fullmatch(r"[A-Za-zА-Яа-яӘәҒғҚқҢңӨөҰұҮүІіЁё\-\s']+", cleaned))


def is_valid_email(text: str) -> bool:
    email = (text or '').strip()
    if not email or ' ' in email or email.count('@') != 1:
        return False
    return bool(EMAIL_RE.fullmatch(email))


def is_valid_phone(text: str) -> bool:
    phone = (text or '').strip()
    if not PHONE_RE.fullmatch(phone):
        return False
    digits = re.sub(r'\D', '', phone)
    return 7 <= len(digits) <= 15


def is_city_or_country_text(text: str) -> bool:
    cleaned = (text or '').strip()
    if not cleaned or re.search(r'\d', cleaned):
        return False
    return bool(re.fullmatch(r"[A-Za-zА-Яа-яӘәҒғҚқҢңӨөҰұҮүІіЁё\-\s']+", cleaned))


def is_meaningful_text(text: str, allow_none: bool = True, allow_digits: bool = False, min_len: int = 2) -> bool:
    cleaned = (text or '').strip()
    if not cleaned or len(cleaned) < min_len:
        return False
    low = cleaned.lower()
    if allow_none and low in {'no', 'нет', 'жоқ', 'not taken', 'не сдавал(а)', 'тапсырмадым'}:
        return True
    if not allow_digits and re.search(r'\d', cleaned):
        return False
    if not re.search(r'[A-Za-zА-Яа-яӘәҒғҚқҢңӨөҰұҮүІіЁё]', cleaned):
        return False
    if re.fullmatch(r'[^A-Za-zА-Яа-яӘәҒғҚқҢңӨөҰұҮүІіЁё]+', cleaned):
        return False
    return True


def motivation_text_valid(text: str) -> bool:
    cleaned = (text or '').strip()
    if len(cleaned) < 60:
        return False
    if re.search(r'\d', cleaned):
        return False
    return bool(re.search(r'[A-Za-zА-Яа-яӘәҒғҚқҢңӨөҰұҮүІіЁё]', cleaned))


def city_keyboard(context: ContextTypes.DEFAULT_TYPE) -> ReplyKeyboardMarkup:
    lang = context.user_data.get('language', 'ru')
    city_values = [item[lang] for item in KAZAKHSTAN_CITIES.values()]
    rows = [city_values[i:i + 3] for i in range(0, len(city_values), 3)]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=True)


def quiz_keyboard(context: ContextTypes.DEFAULT_TYPE) -> ReplyKeyboardMarkup:
    lang = context.user_data.get('language', 'ru')
    idx = context.user_data.get('quiz_index', 0)
    question_pack = QUIZ_QUESTIONS[lang][idx]
    rows = [[f"{letter}. {label}"] for letter, label in question_pack['options'].items()]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=True)


def option_text_to_score(context: ContextTypes.DEFAULT_TYPE, text: str) -> str | None:
    lang = context.user_data.get('language', 'ru')
    idx = context.user_data.get('quiz_index', 0)
    if idx >= len(QUIZ_QUESTIONS[lang]):
        return None
    option_labels = QUIZ_QUESTIONS[lang][idx]['options']
    for letter, label in option_labels.items():
        if text == f"{letter}. {label}" or text == letter:
            return letter
    return None


def localized_recommendation(context: ContextTypes.DEFAULT_TYPE, value: str) -> str:
    lang = context.user_data.get('language', 'ru')
    mapping = TEXTS.get(lang, TEXTS['ru']).get('recommendation_map', {})
    return mapping.get(value, value)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.clear()
    await update.message.reply_text(TEXTS['ru']['greeting'])
    await update.message.reply_text(
        TEXTS['ru']['choose_language'],
        reply_markup=ReplyKeyboardMarkup([['Қазақша', 'Русский', 'English']], resize_keyboard=True, one_time_keyboard=True),
    )
    return LANGUAGE


async def choose_language(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if text not in LANGUAGE_CHOICES:
        await update.message.reply_text(
            TEXTS['ru']['lang_invalid'],
            reply_markup=ReplyKeyboardMarkup([['Қазақша', 'Русский', 'English']], resize_keyboard=True, one_time_keyboard=True),
        )
        return LANGUAGE
    context.user_data['language'] = LANGUAGE_CHOICES[text]
    context.user_data['preferred_language'] = context.user_data['language']
    await update.message.reply_text(tr(context, 'stage1_intro'))
    await update.message.reply_text(tr(context, 'stage1_continue_prompt'), reply_markup=continue_keyboard(context))
    return STAGE1_CONTINUE


async def stage1_continue(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if text != tr(context, 'continue'):
        await update.message.reply_text(tr(context, 'invalid_continue'), reply_markup=continue_keyboard(context))
        return STAGE1_CONTINUE
    await update.message.reply_text(tr(context, 'stage1_fill_intro'), reply_markup=ReplyKeyboardRemove())
    await update.message.reply_text(tr(context, 'ask_full_name'))
    return FULL_NAME


async def full_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_valid_name(text):
        await update.message.reply_text(tr(context, 'invalid_full_name'))
        return FULL_NAME
    context.user_data['full_name'] = text
    await update.message.reply_text(tr(context, 'ask_email'))
    return EMAIL


async def email(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_valid_email(text):
        await update.message.reply_text(tr(context, 'invalid_email'))
        return EMAIL
    context.user_data['email'] = text
    await update.message.reply_text(tr(context, 'ask_phone'))
    return PHONE


async def phone(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_valid_phone(text):
        await update.message.reply_text(tr(context, 'invalid_phone'))
        return PHONE
    context.user_data['phone'] = text
    lang = context.user_data.get('language', 'ru')
    keyboard = [[COUNTRY_CHOICES['kz'][lang], COUNTRY_CHOICES['other'][lang]]]
    await update.message.reply_text(tr(context, 'ask_country'), reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True, one_time_keyboard=True))
    return COUNTRY


async def country(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    lang = context.user_data.get('language', 'ru')
    kz_text = COUNTRY_CHOICES['kz'][lang]
    other_text = COUNTRY_CHOICES['other'][lang]
    if text == kz_text:
        context.user_data['country'] = kz_text
        context.user_data['country_code'] = 'kz'
        await update.message.reply_text(tr(context, 'ask_city_kz'), reply_markup=city_keyboard(context))
        return CITY
    if text == other_text:
        context.user_data['country_code'] = 'other'
        await update.message.reply_text(tr(context, 'ask_other_country'), reply_markup=ReplyKeyboardRemove())
        return OTHER_COUNTRY
    await update.message.reply_text(tr(context, 'invalid_country'))
    return COUNTRY


async def other_country(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_city_or_country_text(text):
        await update.message.reply_text(tr(context, 'invalid_other_country'))
        return OTHER_COUNTRY
    context.user_data['country'] = text
    await update.message.reply_text(tr(context, 'ask_other_city'))
    return OTHER_CITY


async def city(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    lang = context.user_data.get('language', 'ru')
    valid = {item[lang] for item in KAZAKHSTAN_CITIES.values()}
    if text not in valid:
        await update.message.reply_text(tr(context, 'invalid_city_kz'), reply_markup=city_keyboard(context))
        return CITY
    if text == KAZAKHSTAN_CITIES['other'][lang]:
        await update.message.reply_text(tr(context, 'ask_other_city'), reply_markup=ReplyKeyboardRemove())
        return OTHER_CITY
    context.user_data['city'] = text
    await update.message.reply_text(tr(context, 'ask_school_type'), reply_markup=school_type_keyboard(context))
    return SCHOOL_TYPE


async def other_city(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_city_or_country_text(text):
        await update.message.reply_text(tr(context, 'invalid_other_city'))
        return OTHER_CITY
    context.user_data['city'] = text
    await update.message.reply_text(tr(context, 'ask_school_type'), reply_markup=school_type_keyboard(context))
    return SCHOOL_TYPE


async def school_type(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    lang = context.user_data.get('language', 'ru')
    school = SCHOOL_TYPE_CHOICES['school'][lang]
    college = SCHOOL_TYPE_CHOICES['college'][lang]
    if text not in {school, college}:
        await update.message.reply_text(tr(context, 'invalid_school_type'), reply_markup=school_type_keyboard(context))
        return SCHOOL_TYPE
    context.user_data['school_type'] = text
    await update.message.reply_text(tr(context, 'ask_institution_name'), reply_markup=ReplyKeyboardRemove())
    return INSTITUTION_NAME


async def institution_name(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_meaningful_text(text, allow_none=False, allow_digits=True, min_len=3):
        await update.message.reply_text(tr(context, 'invalid_institution_name'))
        return INSTITUTION_NAME
    context.user_data['institution_name'] = text
    await update.message.reply_text(tr(context, 'ask_study_level'))
    return STUDY_LEVEL


async def study_level(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_meaningful_text(text, allow_none=False, allow_digits=True, min_len=3):
        await update.message.reply_text(tr(context, 'invalid_study_level'))
        return STUDY_LEVEL
    context.user_data['study_level'] = text
    await update.message.reply_text(tr(context, 'consent_question'), reply_markup=localized_yes_no(context))
    return CONSENT


async def consent(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip().lower()
    yes_values = {TEXTS['ru']['yes'].lower(), TEXTS['en']['yes'].lower(), TEXTS['kk']['yes'].lower()}
    no_values = {TEXTS['ru']['no'].lower(), TEXTS['en']['no'].lower(), TEXTS['kk']['no'].lower()}
    if text in no_values:
        await update.message.reply_text(tr(context, 'consent_declined'), reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END
    if text not in yes_values:
        await update.message.reply_text(tr(context, 'confirm_invalid'), reply_markup=localized_yes_no(context))
        return CONSENT
    context.user_data['consent'] = True
    await update.message.reply_text(tr(context, 'stage2_intro'), reply_markup=continue_keyboard(context))
    return STAGE2_CONTINUE


async def stage2_continue(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if text != tr(context, 'continue'):
        await update.message.reply_text(tr(context, 'invalid_continue'), reply_markup=continue_keyboard(context))
        return STAGE2_CONTINUE
    await update.message.reply_text(tr(context, 'ask_achievements'), reply_markup=ReplyKeyboardRemove())
    return ACHIEVEMENTS


async def achievements(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_meaningful_text(text, allow_none=True, allow_digits=True, min_len=2):
        await update.message.reply_text(tr(context, 'invalid_achievements'))
        return ACHIEVEMENTS
    context.user_data['achievements_text'] = text
    await update.message.reply_text(tr(context, 'ask_skills'))
    return SKILLS


async def skills(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_meaningful_text(text, allow_none=True, allow_digits=False, min_len=2):
        await update.message.reply_text(tr(context, 'invalid_skills'))
        return SKILLS
    context.user_data['skills_text'] = text
    await update.message.reply_text(tr(context, 'ask_experience'))
    return EXPERIENCE


async def experience(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_meaningful_text(text, allow_none=True, allow_digits=False, min_len=2):
        await update.message.reply_text(tr(context, 'invalid_experience'))
        return EXPERIENCE
    context.user_data['experience_text'] = text
    await update.message.reply_text(tr(context, 'ask_tests'))
    return TESTS


async def tests(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_meaningful_text(text, allow_none=True, allow_digits=True, min_len=2):
        await update.message.reply_text(tr(context, 'invalid_tests'))
        return TESTS
    context.user_data['tests_text'] = text
    await update.message.reply_text(tr(context, 'ask_courses'))
    return COURSES


async def courses(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if not is_meaningful_text(text, allow_none=True, allow_digits=True, min_len=2):
        await update.message.reply_text(tr(context, 'invalid_courses'))
        return COURSES
    context.user_data['courses_text'] = text
    await update.message.reply_text(tr(context, 'stage2_done'))
    await update.message.reply_text(tr(context, 'continue'), reply_markup=continue_keyboard(context))
    return STAGE2_TO_STAGE3


async def stage2_to_stage3(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    if text != tr(context, 'continue'):
        await update.message.reply_text(tr(context, 'invalid_continue'), reply_markup=continue_keyboard(context))
        return STAGE2_TO_STAGE3
    await update.message.reply_text(tr(context, 'stage3_intro'), reply_markup=ReplyKeyboardRemove())
    await update.message.reply_text(tr(context, 'ask_motivation'))
    return MOTIVATION


async def motivation(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    message = update.message
    if message.document:
        document = message.document
        file_name = document.file_name or ''
        mime_type = document.mime_type or ''
        if mime_type != 'application/pdf' and not file_name.lower().endswith('.pdf'):
            await update.message.reply_text(tr(context, 'invalid_pdf'))
            return MOTIVATION
        context.user_data['essay_text'] = ''
        context.user_data['essay_file_id'] = document.file_id
        context.user_data['essay_file_name'] = file_name or 'motivation.pdf'
    else:
        text = (message.text or '').strip()
        if not motivation_text_valid(text):
            await update.message.reply_text(tr(context, 'invalid_motivation'))
            return MOTIVATION
        context.user_data['essay_text'] = text
        context.user_data['essay_file_id'] = ''
        context.user_data['essay_file_name'] = ''

    await update.message.reply_text(tr(context, 'confirm_answer'), reply_markup=localized_yes_no(context))
    await update.message.reply_text(tr(context, 'confirm_next_stage'))
    return MOTIVATION_CONFIRM


async def motivation_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip().lower()
    yes = tr(context, 'yes').lower()
    no = tr(context, 'no').lower()
    if text == yes:
        context.user_data['gallup_answers'] = []
        context.user_data['quiz_index'] = 0
        await update.message.reply_text(tr(context, 'stage4_intro'))
        return await ask_quiz_question(update, context)
    if text == no:
        context.user_data['essay_text'] = ''
        context.user_data['essay_file_id'] = ''
        context.user_data['essay_file_name'] = ''
        await update.message.reply_text(tr(context, 'rewrite_motivation'), reply_markup=ReplyKeyboardRemove())
        return MOTIVATION
    await update.message.reply_text(tr(context, 'confirm_invalid'))
    return MOTIVATION_CONFIRM


async def ask_quiz_question(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = context.user_data.get('language', 'ru')
    idx = context.user_data.get('quiz_index', 0)
    questions = QUIZ_QUESTIONS[lang]
    if idx >= len(questions):
        return await finalize_application(update, context)
    pack = questions[idx]
    text = f"{idx + 1}/{len(questions)}\n{pack['question']}"
    await update.message.reply_text(text, reply_markup=quiz_keyboard(context))
    return QUIZ


async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or '').strip()
    answer = option_text_to_score(context, text)
    if answer is None:
        await update.message.reply_text(tr(context, 'quiz_select_option'))
        return QUIZ
    answers = context.user_data.setdefault('gallup_answers', [])
    answers.append(answer)
    context.user_data['quiz_index'] = context.user_data.get('quiz_index', 0) + 1
    return await ask_quiz_question(update, context)


async def finalize_application(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    init_db()
    result = score_candidate(context.user_data)
    insert_candidate({**context.user_data, **result})
    await update.message.reply_text(tr(context, 'final_message'), reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    lang = context.user_data.get('language', 'ru')
    await update.message.reply_text(TEXTS.get(lang, TEXTS['ru'])['cancelled'], reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


def build_application() -> Application:
    if not BOT_TOKEN:
        raise RuntimeError('BOT_TOKEN is empty. Put it into environment variables or .env file.')

    app = Application.builder().token(BOT_TOKEN).build()
    conv = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            LANGUAGE: [MessageHandler(filters.TEXT & ~filters.COMMAND, choose_language)],
            STAGE1_CONTINUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, stage1_continue)],
            FULL_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, full_name)],
            EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, email)],
            PHONE: [MessageHandler(filters.TEXT & ~filters.COMMAND, phone)],
            COUNTRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, country)],
            OTHER_COUNTRY: [MessageHandler(filters.TEXT & ~filters.COMMAND, other_country)],
            CITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, city)],
            OTHER_CITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, other_city)],
            SCHOOL_TYPE: [MessageHandler(filters.TEXT & ~filters.COMMAND, school_type)],
            INSTITUTION_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, institution_name)],
            STUDY_LEVEL: [MessageHandler(filters.TEXT & ~filters.COMMAND, study_level)],
            CONSENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, consent)],
            STAGE2_CONTINUE: [MessageHandler(filters.TEXT & ~filters.COMMAND, stage2_continue)],
            ACHIEVEMENTS: [MessageHandler(filters.TEXT & ~filters.COMMAND, achievements)],
            SKILLS: [MessageHandler(filters.TEXT & ~filters.COMMAND, skills)],
            EXPERIENCE: [MessageHandler(filters.TEXT & ~filters.COMMAND, experience)],
            TESTS: [MessageHandler(filters.TEXT & ~filters.COMMAND, tests)],
            COURSES: [MessageHandler(filters.TEXT & ~filters.COMMAND, courses)],
            STAGE2_TO_STAGE3: [MessageHandler(filters.TEXT & ~filters.COMMAND, stage2_to_stage3)],
            MOTIVATION: [MessageHandler(((filters.TEXT & ~filters.COMMAND) | filters.Document.ALL), motivation)],
            MOTIVATION_CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, motivation_confirm)],
            QUIZ: [MessageHandler(filters.TEXT & ~filters.COMMAND, quiz)],
        },
        fallbacks=[CommandHandler('cancel', cancel), CommandHandler('start', start)],
        allow_reentry=True,
    )
    app.add_handler(conv)
    return app


if __name__ == '__main__':
    init_db()
    application = build_application()
    application.run_polling()
