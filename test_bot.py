import unittest
from unittest.mock import patch
import bot
from advice import report, URGENT
from survey import questions


def start(lang='ru'):
    s = bot.Survey()
    s.step(lang)
    s.step('begin')
    return s


class Tests(unittest.TestCase):
    @patch('bot.report',return_value='AI reply')
    def test_both_languages(self, generate):
        for lang in ('ru','kk'):
            s = start(lang)
            while s.stage != 'finish':
                key = s.stage
                title, multi, choices = questions[key]
                self.assertEqual(len(choices[0]), len(choices[1]))
                self.assertIn(title[s.lang], s.screen()[0])
                if not choices[0]:
                    s.step(typed={'3':'21','11':'3'}.get(key,'1'))
                else:
                    s.step('1')
                    if multi:
                        s.step('done')
                self.assertNotEqual(key,s.stage)
            self.assertEqual(list(s.answers), list(questions))
            text, rows = s.step('gemini')
            self.assertFalse(rows)
            self.assertEqual(text,'AI reply')
            generate.assert_called_with(s.answers,s.lang)

    def test_fasting_removed(self):
        self.assertNotIn('9', questions)
        for language in ('ru','kk'):
            s = start(language)
            s.step(typed='24')
            s.step('1')
            for _ in range(3):
                s.step('skip')
            self.assertEqual(s.stage,'10')
            s.step('skip')
            s.step(typed='2')
            self.assertEqual(s.stage,'10b')
            s.step(typed='3')
            self.assertEqual(s.stage,'10b')
            s.step(typed='1')
            self.assertEqual(s.stage,'11')
            s.step('back')
            self.assertEqual(s.stage,'10b')

    def test_navigation(self):
        s = start()
        s.step(typed='-1')
        self.assertEqual(s.stage,'3')
        s.step(typed='19')
        s.step('0')
        while s.stage != '21':
            self.assertNotEqual(s.stage,'11')
            s.step('skip')
        s.step('2')
        self.assertIn(URGENT[0],s.step('3')[0])
        self.assertEqual(s.picks,{2,3})
        s.step('0')
        self.assertEqual(s.picks,{0})
        s.step('done')
        s.step('back')
        self.assertEqual(s.stage,'21')
        self.assertEqual(s.picks,{0})

    def test_no_pregnancy(self):
        s = start()
        s.step(typed='24')
        while s.stage != '11':
            s.step('skip')
        s.step(typed='0')
        self.assertEqual(s.stage,'19')
        s.step('0')
        self.assertEqual(s.stage,'21')

    @patch.dict('os.environ', {'GEMINI_API_KEY':'mock-secret'},clear=True)
    @patch('advice.post')
    def test_gemini(self, post):
        import json
        part = {'text':'Test AI reply'}
        post.return_value = {'candidates':[{'finishReason':'STOP','content':{'parts':[part]}}]}
        for lang in (0,1):
            result = report({'3':37,'10a':8,'26':[2,4],'12':0,'23':None},lang)
            self.assertIn('Test AI reply',result)
            endpoint, body, headers, _ = post.call_args.args
            self.assertEqual(headers['x-goog-api-key'],'mock-secret')
            self.assertIn('/gemini-3.1-flash-lite:generateContent',endpoint)
            self.assertNotIn('mock-secret',endpoint+str(body))
            facts = json.loads(body['contents'][0]['parts'][0]['text'])
            self.assertEqual(len(facts),2)
            self.assertEqual(facts[0][1],[questions['26'][2][lang][i] for i in (2,4)])
            self.assertEqual(facts[1][1],0)
            self.assertIn('Kazakh' if lang else 'Russian',body['systemInstruction']['parts'][0]['text'])

    @patch('bot.report',side_effect=TimeoutError)
    def test_retry_and_consent(self, generate):
        s = start()
        s.stage = 'finish'
        for age in (None,17,18):
            s.answers = {'3':age,'6':[2]}
            self.assertEqual(':gemini' in str(s.screen()[1]),age==18)
            s.step('local')
            s.step('research')
            generate.assert_not_called()
            if age != 18:
                s.step('gemini')
                generate.assert_not_called()
        msg, buttons = s.step('gemini')
        self.assertIn('ещё раз',msg)
        self.assertIn(':gemini',str(buttons))
        self.assertEqual(s.answers['6'],[2])
        generate.assert_called_once()

    @patch.dict('os.environ', {},clear=True)
    def test_settings(self):
        import os
        from pathlib import Path
        from settings import load_env
        from local_db import managed, url
        load_env(Path(__file__).with_name('.env.example'))
        self.assertEqual(set(os.environ),{'BOT_TOKEN','GEMINI_API_KEY','GEMINI_MODEL','DB_PATH'})
        self.assertTrue(managed())
        self.assertEqual(url().username,'jda_app')
        self.assertIsNone(url().password)
        os.environ['DB_PATH']='/tmp/test-socket'
        self.assertFalse(managed())
        self.assertEqual(url().query['host'],'/tmp/test-socket')
        os.environ['DB_PATH']='example.com'
        with self.assertRaises(ValueError):
            url()

    @patch.dict('os.environ', {'DB_PATH':'/var/run/postgresql','JDA_PG_PORT':'5432'}, clear=True)
    def test_native_pg(self):
        from local_db import url, managed
        self.assertFalse(managed())
        self.assertEqual(url().query['port'], '5432')
        self.assertEqual(url().query['host'], '/var/run/postgresql')
        self.assertEqual((url().username,url().database), ('jda_app','jda_bot'))

    @patch('bot.telegram')
    def test_telegram(self, api):
        msg = {'chat':{'type':'private','id':100},'message_id':1,'text':'/start'}
        bot.handle({'message':msg})
        d = api.call_args.kwargs['reply_markup']['inline_keyboard'][0][0]['callback_data']
        cb = {'callback_query':{'message':msg,'id':'cb','data':d}}
        bot.handle(cb)
        self.assertEqual(bot.sessions[100].lang,1)
        bot.handle(cb)
        self.assertEqual(api.call_args.args[0], 'answerCallbackQuery')
        bot.handle({'message':dict(msg,text='/cancel')})
        self.assertNotIn(100,bot.sessions)
        bot.handle({'message':dict(msg,chat={'type':'group','id':101})})
        self.assertNotIn(101,bot.sessions)


if __name__ == '__main__':
    unittest.main()
