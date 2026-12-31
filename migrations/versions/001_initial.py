from alembic import op

revision = '001'
down_revision = None


def upgrade():
    op.execute("""
    CREATE TABLE users (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        telegram_id bigint UNIQUE NOT NULL,
        lang smallint NOT NULL CHECK (lang IN (0,1)),
        created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE questions (id text PRIMARY KEY, ru text NOT NULL, kk text NOT NULL, multiple boolean NOT NULL);
    CREATE TABLE question_options (
        question_id text REFERENCES questions, idx integer, ru text NOT NULL, kk text NOT NULL,
        PRIMARY KEY(question_id,idx)
    );
    CREATE TABLE surveys (
        id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        user_id bigint NOT NULL REFERENCES users ON DELETE CASCADE,
        lang smallint NOT NULL, stage text NOT NULL, picks jsonb NOT NULL,
        token text NOT NULL, started_at timestamptz NOT NULL DEFAULT now(),
        updated_at timestamptz NOT NULL DEFAULT now(), completed_at timestamptz
    );
    CREATE UNIQUE INDEX one_draft ON surveys(user_id) WHERE completed_at IS NULL;
    CREATE INDEX by_time ON surveys(updated_at);
    CREATE TABLE consents (
        survey_id bigint PRIMARY KEY REFERENCES surveys ON DELETE CASCADE,
        granted_at timestamptz NOT NULL DEFAULT now(), ai_granted_at timestamptz
    );
    CREATE TABLE answers (
        survey_id bigint REFERENCES surveys ON DELETE CASCADE,
        question_id text REFERENCES questions, position integer NOT NULL,
        value jsonb NOT NULL, PRIMARY KEY(survey_id,question_id)
    );
    CREATE TABLE recommendations (
        survey_id bigint PRIMARY KEY REFERENCES surveys ON DELETE CASCADE,
        body text NOT NULL, created_at timestamptz NOT NULL DEFAULT now()
    );
    CREATE TABLE admins (telegram_id bigint PRIMARY KEY, created_at timestamptz NOT NULL DEFAULT now());
    """)


def downgrade():
    op.execute('DROP TABLE recommendations, answers, consents, surveys, question_options, questions, users, admins')
