import json
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from local_db import url
from survey import questions


class Store:
    def __init__(self):
        self.engine = create_engine(url(), pool_pre_ping=True, hide_parameters=True)

    def migrate(self):
        cfg = Config()
        cfg.set_main_option('script_location', str(Path(__file__).parent / 'migrations'))
        with self.engine.begin() as db:
            cfg.attributes['connection'] = db
            command.upgrade(cfg, 'head')
            for key, (names, multi, options) in questions.items():
                db.execute(text('INSERT INTO questions VALUES (:k,:r,:q,:m) ON CONFLICT DO NOTHING'),
                           dict(k=key,r=names[0],q=names[1],m=multi))
                for i,(ru,kk) in enumerate(zip(*options)):
                    db.execute(text('INSERT INTO question_options VALUES (:k,:i,:r,:q) ON CONFLICT DO NOTHING'),
                               dict(k=key,i=i,r=ru,q=kk))

    def save(self, uid, s, result=None):
        with self.engine.begin() as db:
            user = db.scalar(text("""INSERT INTO users(telegram_id,lang) VALUES (:uid,:lang)
                ON CONFLICT(telegram_id) DO UPDATE SET lang=excluded.lang RETURNING id"""),
                dict(uid=uid, lang=s.lang))
            sid = db.scalar(text("""INSERT INTO surveys(user_id,lang,stage,picks,token)
                VALUES (:user,:lang,:stage,CAST(:picks AS jsonb),:token)
                ON CONFLICT(user_id) WHERE completed_at IS NULL DO UPDATE SET
                stage=excluded.stage, picks=excluded.picks, token=excluded.token, updated_at=now()
                RETURNING id"""), dict(user=user,lang=s.lang,stage=s.stage,
                                       picks=json.dumps(sorted(s.picks)),token=s.token))
            db.execute(text('INSERT INTO consents(survey_id) VALUES (:sid) ON CONFLICT DO NOTHING'),dict(sid=sid))
            db.execute(text('DELETE FROM answers WHERE survey_id=:sid'), dict(sid=sid))
            if s.answers:
                db.execute(text('INSERT INTO answers VALUES (:sid,:key,:pos,CAST(:v AS jsonb))'),
                           [dict(sid=sid,key=k,pos=i,v=json.dumps(v)) for i,(k,v) in enumerate(s.answers.items())])
            if result is not None:
                db.execute(text('UPDATE consents SET ai_granted_at=now() WHERE survey_id=:sid'), dict(sid=sid))
                db.execute(text('INSERT INTO recommendations(survey_id,body) VALUES (:sid,:body)'),
                           dict(sid=sid,body=result))
                db.execute(text('UPDATE surveys SET completed_at=now() WHERE id=:sid'),dict(sid=sid))

    def load(self, uid, s):
        with self.engine.connect() as db:
            row = db.execute(text("""SELECT s.* FROM surveys s JOIN users u ON u.id=s.user_id
                WHERE u.telegram_id=:uid AND completed_at IS NULL
                AND updated_at > now()-interval '30 minutes'"""),dict(uid=uid)).first()
            if not row:
                return None
            s.stage, s.lang, s.token, s.picks = row.stage,row.lang,row.token,set(row.picks)
            s.answers = dict(db.execute(text("""SELECT question_id,value FROM answers
                WHERE survey_id=:sid ORDER BY position"""),dict(sid=row.id)).all())
            s.answers = {k: v for k, v in s.answers.items() if k in questions}
            return s

    def last(self, uid):
        with self.engine.connect() as db:
            return db.scalar(text("""SELECT r.body FROM recommendations r
                JOIN surveys s ON s.id=r.survey_id JOIN users u ON u.id=s.user_id
                WHERE u.telegram_id=:uid AND completed_at > now()-interval '30 days'
                ORDER BY completed_at DESC LIMIT 1"""),dict(uid=uid))

    def clear(self, uid, everything=False):
        with self.engine.begin() as db:
            if not everything:
                db.execute(text("""DELETE FROM surveys USING users WHERE surveys.user_id=users.id
                    AND telegram_id=:uid AND completed_at IS NULL"""),dict(uid=uid))
            db.execute(text("""DELETE FROM users WHERE telegram_id=:uid AND
                (:all OR NOT EXISTS(SELECT FROM surveys WHERE user_id=users.id))"""),
                {'uid':uid,'all':everything})

    def expire(self):
        with self.engine.begin() as db:
            db.execute(text("""DELETE FROM surveys WHERE
                (completed_at IS NULL AND updated_at <= now()-interval '30 minutes')
                OR completed_at <= now()-interval '30 days'"""))
            db.execute(text('DELETE FROM users WHERE NOT EXISTS(SELECT FROM surveys WHERE user_id=users.id)'))
