import os
import secrets
import unittest
from unittest.mock import patch

from sqlalchemy import text
import bot
from storage import Store


@unittest.skipUnless(os.getenv('JDA_DB_TEST') == '1', 'local PostgreSQL integration')
class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.uid = -secrets.randbits(52) - 1
        self.db = Store()
        self.db.migrate()
        self.addCleanup(self.db.clear, self.uid, True)
        self.msg = {'chat':{'type':'private','id':self.uid},'message_id':5}

    def send(self, value):
        with patch('bot.telegram') as api:
            if isinstance(value,dict):
                event = {'callback_query':{'message':self.msg,'id':'mock','data':value['callback_data']}}
            else:
                event = {'message':dict(self.msg,text=value)}
            bot.handle(event,self.db)
            out = api.call_args.kwargs
            self.buttons = out.get('reply_markup',{}).get('inline_keyboard',[])
            return out['text']

    def begin(self):
        self.send('/start')
        self.send(self.buttons[0][0])
        self.assertIsNone(self.db.load(self.uid,bot.Survey()))
        self.send(self.buttons[0][0])
        self.send('24')

    @patch('bot.report',side_effect=[TimeoutError(), 'Gemini test response'])
    def test_round_trip(self, generate):
        self.begin()
        self.send(self.buttons[0][0])
        self.db.engine.dispose()
        self.db = Store()
        self.assertIn('тағам',self.send('/resume'))
        self.send(self.buttons[-1][0])
        self.send(self.buttons[1][0])
        self.send(self.buttons[0][0])
        for _ in range(40):
            if self.buttons[0][0]['callback_data'].endswith(':gemini'):
                break
            self.send(self.buttons[-2][0])
        generate.assert_not_called()
        self.send(self.buttons[0][0])
        self.assertIsNone(self.db.last(self.uid))
        self.assertEqual(self.db.load(self.uid,bot.Survey()).stage,'finish')
        result = self.send(self.buttons[0][0])
        with self.db.engine.connect() as db:
            self.assertTrue(db.scalar(text('''SELECT ai_granted_at IS NOT NULL FROM consents c
                JOIN surveys s ON s.id=c.survey_id JOIN users u ON u.id=s.user_id
                WHERE u.telegram_id=:uid'''),dict(uid=self.uid)))
        self.assertEqual(result,'Gemini test response')
        self.assertEqual(self.send('/last'), result)
        self.assertIsNone(self.db.last(self.uid-1))
        self.assertIsNone(self.db.load(self.uid,bot.Survey()))
        self.begin()
        self.send('/cancel')
        self.assertIsNone(self.db.load(self.uid,bot.Survey()))
        self.assertEqual(self.db.last(self.uid),result)
        self.send('/delete')
        self.assertIsNone(self.db.last(self.uid))

    def test_timeout(self):
        self.begin()
        with self.db.engine.begin() as db:
            db.execute(text("""UPDATE surveys SET updated_at=now()-interval '31 minutes'
                 WHERE user_id=(SELECT id FROM users WHERE telegram_id=:uid)"""),dict(uid=self.uid))
        self.db.expire()
        self.assertIsNone(self.db.load(self.uid,bot.Survey()))

    def test_removed_question_draft(self):
        self.begin()
        draft = self.db.load(self.uid, bot.Survey())
        draft.stage = 'retired'
        draft.picks = {1}
        self.db.save(self.uid, draft)
        self.send('2')
        updated = self.db.load(self.uid, bot.Survey())
        self.assertEqual(updated.stage, '4')
        self.assertEqual(updated.answers, {'3': 24})
        self.assertEqual(updated.picks, set())
        self.assertNotEqual(updated.token, draft.token)
