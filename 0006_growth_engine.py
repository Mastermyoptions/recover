"""Add consent-based marketing leads and acquisition analytics."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0006_growth_engine'
down_revision = '0005_saas'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table(
        'marketing_leads',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(320), nullable=False),
        sa.Column('consent', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('source', sa.String(120)),
        sa.Column('referral_code', sa.String(24), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index('ix_marketing_leads_email', 'marketing_leads', ['email'], unique=True)
    op.create_index('ix_marketing_leads_referral_code', 'marketing_leads', ['referral_code'], unique=True)
    op.create_table(
        'marketing_events',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('event_type', sa.String(40), nullable=False),
        sa.Column('path', sa.String(500)),
        sa.Column('source', sa.String(120)),
        sa.Column('medium', sa.String(120)),
        sa.Column('campaign', sa.String(160)),
        sa.Column('referral_code', sa.String(24)),
        sa.Column('visitor_id', sa.String(64)),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )
    for col in ('event_type', 'source', 'referral_code', 'visitor_id', 'created_at'):
        op.create_index(f'ix_marketing_events_{col}', 'marketing_events', [col])

def downgrade():
    op.drop_table('marketing_events')
    op.drop_table('marketing_leads')
