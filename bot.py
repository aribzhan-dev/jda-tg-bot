import os
import secrets
import time
from settings import load_env
from gemini_help import help_text
from urllib.error import HTTPError

from storage import Store
from local_db import start, managed
from sqlalchemy.exc import SQLAlchemyError
from advice import post, report, warning, URGENT
from survey import questions, applicable

LANG = 'Тілді таңдаңыз · Выберите язык'
CANCEL = 'Анкета тоқтатылды · Анкета отменена\n/start'
sessions = {}


class Survey:
    def __init__(self):
        self.lang = None
        self.answers = {}
        self.picks = set()
        self.stage = 'language'
        self.touch()

    def touch(self):
        self.token = secrets.token_hex(5)
        self.updated = time.monotonic()

    def t(self, ru, kk):
        return (ru, kk)[self.lang]

    def next_key(self):
        return next((k for k in questions if k not in self.answers and applicable(k, self.answers)), 'finish')

    def screen(self, notice=''):
        rows = []
        def button(label, action):
            return {'text': label, 'callback_data': self.token + ':' + action}

        if self.stage == 'language':
            return LANG, [[button('Қазақша','kk'), button('Русский','ru')]]
        t = self.t
        if self.stage == 'consent':
            text = t(
                'Анкета о дефиците железа\n\nУчастие добровольное. Нажимая кнопку согласия, вы разрешаете хранить в локальной базе ваш Telegram ID, язык, ответы о здоровье и рекомендации. Черновик доступен 30 минут после ответа (/resume), результат — 30 дней (/last). /cancel удаляет черновик, /delete — все ваши анкеты и профиль. Очистка при работе и запуске бота. История чата остаётся в Telegram. Не вводите имя и адрес. Только для совершеннолетних. В конце можно отдельно разрешить отправку ответов Google Gemini для подготовки к разговору с врачом. Анкета не заменяет врача.',
                'Темір тапшылығы туралы сауалнама\n\nҚатысу ерікті. Келісім беру арқылы Telegram ID, тіл, денсаулық туралы жауаптар мен ұсыныстарды жергілікті базада сақтауға рұқсат бересіз. Аяқталмаған сауалнама соңғы жауаптан кейін 30 минут (/resume), нәтиже 30 күн сақталады (/last). /cancel аяқталмаған сауалнаманы, /delete барлық сауалнамалар мен профильді жояды. Бот іске қосылғанда және жұмыс істегенде ескі деректер жойылады. Чат тарихы Telegram-да қалады. Аты-жөніңіз бен мекенжайыңызды жазбаңыз. Тек 18 жастан асқан ересектерге арналған. Соңында дәрігермен әңгімеге дайындалу үшін жауаптарды Google Gemini қызметіне жіберуге бөлек келісім бере аласыз. Сауалнама дәрігер кеңесін алмастырмайды.')
            text += '\n\n' + URGENT[self.lang]
            rows.append([button(t('Согласен(-на), начать','Келісемін, бастау'),'begin')])
            rows.append([button(t('Отмена','Бас тарту'),'stop')])
        elif self.stage == 'finish':
            if (self.answers.get('3') or 0) < 18:
                text = t('Для участия нужно подтвердить возраст 18+. /start',
                         'Қатысу үшін 18 жасқа толғаныңызды растаңыз. /start')
            elif not self.has_data():
                text = t('Нет ответов для анализа. Вернитесь к вопросам.',
                         'Талдау үшін жауаптар жоқ. Сұрақтарға оралыңыз.')
            else:
                text = t(
                    'Отправить Google Gemini ответы о здоровье, питании и поле без Telegram ID и точного возраста? ИИ составит краткое резюме и подскажет, как подготовиться к беседе с врачом. Это не медицинская консультация. /delete не удаляет данные у Google.',
                    'Денсаулық, тамақтану және жыныс туралы жауаптарды Telegram ID мен нақты жасыңызсыз Google Gemini қызметіне жібересіз бе? ЖИ қысқаша қорытынды жасап, дәрігермен әңгімеге дайындалуға көмектеседі. Бұл медициналық кеңес емес. /delete Google деректерін жоймайды.')
                rows.append([button(t('Согласен, получить ответ ИИ','Келісемін, ЖИ жауабын алу'),'gemini')])
            rows.append([button(t('Отменить и удалить черновик','Бас тарту және жауаптарды өшіру'),'stop')])
        else:
            title, multi, choices = questions[self.stage]
            text = self.t('Вопрос ', 'Сұрақ ') + str(len(self.answers)+1) + '\n\n' + title[self.lang]
            if multi:
                text += '\n' + t('Можно выбрать несколько вариантов. Затем нажмите «Готово».',
                                 'Бірнеше нұсқаны таңдап, «Дайын» түймесін басыңыз.')
            if not choices[0]:
                lo, hi = self.bounds()
                text += '\n' + t('Введите целое число','Бүтін сан енгізіңіз') + f' ({lo}–{hi})'
            for i, label in enumerate(choices[self.lang]):
                rows.append([button(('✓ ' if i in self.picks else '') + label, str(i))])
            if multi and self.picks:
                rows.append([button(t('Готово','Дайын'),'done')])
            if self.stage == '3':
                rows.append([button(t('Отмена','Бас тарту'),'stop')])
            else:
                rows.append([button(t('Пропустить','Өткізу'),'skip')])
        if self.answers:
            rows.append([button(t('← Назад','← Артқа'),'back')])
        return (notice + '\n\n' if notice else '') + text, rows

    def has_data(self):
        return any(v is not None and not k.startswith('10') and k not in ('3','4') for k,v in self.answers.items())

    def bounds(self):
        if self.stage == '3':
            return 18, 120
        if self.stage == '10b':
            return 1, self.answers.get('10a') or 100
        if self.stage == '10a':
            return 1, 100
        if self.stage in ('12','13','14') and self.answers.get('11') is not None:
            return 0, self.answers['11'] - sum(self.answers.get(k) or 0 for k in ('12','13','14'))
        return 0, 100

    def save(self, value):
        self.answers[self.stage] = value
        notice = warning(self.answers, self.lang) if self.stage in ('21','28') else ''
        self.stage = self.next_key()
        self.picks.clear()
        return self.screen(notice)

    def step(self, action='', typed=None):
        self.touch()
        if typed is not None:
            if self.stage in questions and not questions[self.stage][2][0]:
                lo, hi = self.bounds()
                if len(typed) <= 3 and typed.isdecimal() and lo <= int(typed) <= hi:
                    return self.save(int(typed))
            return self.screen()
        if self.stage == 'language' and action in ('ru','kk'):
            self.lang = int(action == 'kk')
            self.stage = 'consent'
        elif action == 'stop':
            return CANCEL, []
        elif action == 'begin' and self.stage == 'consent':
            self.stage = self.next_key()
        elif action == 'back' and self.answers:
            self.stage, old = self.answers.popitem()
            self.picks = set(old or []) if questions[self.stage][1] else set()
        elif self.stage == 'finish' and action == 'gemini':
            if (self.answers.get('3') or 0) < 18 or not self.has_data():
                return self.screen()
            try:
                return report(self.answers, self.lang), []
            except (OSError, KeyError, ValueError, IndexError, TypeError) as exc:
                print('Gemini:', getattr(exc, 'code', type(exc).__name__), flush=True)
                return self.screen(self.t(
                    'Не удалось получить ответ ИИ. Ответы сохранены. Попробуйте ещё раз.',
                    'ЖИ жауабы алынбады. Жауаптарыңыз сақталды. Қайталап көріңіз.'))
        elif self.stage in questions:
            _, multi, choices = questions[self.stage]
            if action == 'skip' and self.stage != '3':
                return self.save(None)
            if multi and action == 'done' and self.picks:
                return self.save(sorted(self.picks))
            if action.isdecimal() and int(action) < len(choices[0]):
                i = int(action)
                if not multi:
                    return self.save([i])
                if i in self.picks:
                    self.picks.remove(i)
                elif i == 0:
                    self.picks = {0}
                else:
                    self.picks.discard(0)
                    self.picks.add(i)
                if self.stage in ('21','28'):
                    return self.screen(warning({self.stage:list(self.picks)}, self.lang))
        return self.screen()


def telegram(method, **data):
    url = 'https://api.telegram.org/bot' + os.environ['BOT_TOKEN'] + '/' + method
    return post(url, data)['result']


def handle(update, store=None):
    cb = update.get('callback_query')
    message = (cb or update).get('message') or {}
    chat = message.get('chat', {})
    if chat.get('type') != 'private':
        return
    uid = chat['id']
    typed = message.get('text','').strip()
    session = sessions.get(uid)
    if store and session is None:
        session = store.load(uid, Survey())
        # A draft may still be waiting for a question removed in a new release.
        if session and session.stage not in questions and session.stage != 'finish':
            session.stage = session.next_key()
            session.picks.clear()
            session.touch()
            store.save(uid, session)
            if not typed.startswith('/'):
                typed = '/resume'
    if cb:
        token, _, action = cb.get('data','').partition(':')
        valid = session and token == session.token
        try:
            telegram('answerCallbackQuery', callback_query_id=cb['id'],
                     text='' if valid else 'Старая кнопка · Ескі түйме. /resume')
        except OSError:
            pass
        if not valid:
            return
        text, rows = session.step(action)
        if store and action == 'stop':
            store.clear(uid)
        elif store and session.stage in (*questions, 'finish'):
            store.save(uid, session, None if rows else text)
    elif typed == '/help':
        telegram('sendMessage', chat_id=uid, text=help_text(session.lang if session else None))
        return
    elif typed == '/last' and store:
        telegram('sendMessage', chat_id=uid, text=store.last(uid) or 'Нет результатов · Нәтиже жоқ. /start')
        return
    elif typed in ('/cancel','/delete'):
        if store:
            store.clear(uid, everything=typed == '/delete')
        text, rows = (CANCEL if typed == '/cancel' else 'Данные удалены · Деректер жойылды. /start'), []
    elif typed == '/resume' and session:
        text, rows = session.screen()
    elif not session or typed in ('/start','/language'):
        if store and session:
            store.clear(uid)
        session = Survey()
        text, rows = session.screen()
    else:
        text, rows = session.step(typed=typed)
        if store and session.stage in (*questions, 'finish'):
            store.save(uid, session)
    # Only pre-consent screens live in RAM when PostgreSQL is active.
    if rows and (not store or session.stage in ('language','consent')):
        sessions[uid] = session
    else:
        sessions.pop(uid, None)
    data = dict(chat_id=uid, text=text, reply_markup={'inline_keyboard':rows})
    if cb:
        try:
            telegram('editMessageText', message_id=message['message_id'], **data)
            return
        except HTTPError:
            pass
    telegram('sendMessage', **data)


def main():
    if not os.getenv('JDA_SYSTEMD'):
        load_env()
    if not os.getenv('BOT_TOKEN'):
        raise SystemExit('Заполните BOT_TOKEN в .env · .env файлына BOT_TOKEN енгізіңіз')
    if not os.getenv('GEMINI_API_KEY'):
        raise SystemExit('GEMINI_API_KEY ni .env fayliga kiriting.')
    if managed():
        start()
    store = Store()
    store.migrate()
    store.expire()
    offset = 0
    print('Бот запущен · Бот іске қосылды', flush=True)
    while True:
        try:
            updates = telegram('getUpdates', offset=offset, timeout=20,
                               allowed_updates=['message','callback_query'])
            store.expire()
            for uid,s in list(sessions.items()):
                if time.monotonic() - s.updated >= 1800:
                    del sessions[uid]
            for item in updates:
                try:
                    handle(item, store)
                except (OSError, ValueError, KeyError):
                    print('Ошибка Telegram · Telegram қатесі', flush=True)
                offset = item['update_id'] + 1
        except SQLAlchemyError:
            print('База недоступна · Дерекқор қолжетімсіз', flush=True)
            time.sleep(5)
        except HTTPError as error:
            print('Telegram HTTP', error.code, flush=True)
            if error.code in (401,404,409):
                raise SystemExit('Проверьте BOT_TOKEN и другие запущенные копии бота.')
            time.sleep(3)
        except (OSError, ValueError, KeyError):
            print('Ошибка связи · Байланыс қатесі', flush=True)
            time.sleep(3)


if __name__ == '__main__':
    main()
