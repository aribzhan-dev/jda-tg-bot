from alembic import op

revision = '002'
down_revision = '001'


def upgrade():
    op.execute('ALTER TABLE consents ADD COLUMN research_granted_at timestamptz')


def downgrade():
    op.execute('ALTER TABLE consents DROP COLUMN research_granted_at')
