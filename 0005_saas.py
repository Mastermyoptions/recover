from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision='0005_saas'; down_revision='0004_indexer'; branch_labels=None; depends_on=None
def upgrade():
 op.create_table('users',
  sa.Column('id',postgresql.UUID(as_uuid=True),primary_key=True),
  sa.Column('email',sa.String(320),nullable=False,unique=True),
  sa.Column('password_hash',sa.String(255),nullable=False),
  sa.Column('is_active',sa.Boolean(),server_default=sa.true(),nullable=False),
  sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
 op.create_index('ix_users_email','users',['email'])
 op.add_column('recovery_cases',sa.Column('user_id',postgresql.UUID(as_uuid=True),sa.ForeignKey('users.id')))
 op.create_index('ix_recovery_cases_user_id','recovery_cases',['user_id'])
 op.add_column('watch_addresses',sa.Column('user_id',postgresql.UUID(as_uuid=True),sa.ForeignKey('users.id')))
 op.create_index('ix_watch_addresses_user_id','watch_addresses',['user_id'])
 op.drop_constraint('uq_watch_chain_address','watch_addresses',type_='unique')
 op.create_unique_constraint('uq_watch_user_chain_address','watch_addresses',['user_id','chain_id','address'])
 op.create_table('payments',
  sa.Column('id',postgresql.UUID(as_uuid=True),primary_key=True),
  sa.Column('user_id',postgresql.UUID(as_uuid=True),sa.ForeignKey('users.id'),nullable=False),
  sa.Column('recovery_case_id',postgresql.UUID(as_uuid=True),sa.ForeignKey('recovery_cases.id'),nullable=False),
  sa.Column('stripe_checkout_session_id',sa.String(255),nullable=False,unique=True),
  sa.Column('stripe_payment_intent_id',sa.String(255),unique=True),
  sa.Column('amount_cents',sa.Integer(),nullable=False),
  sa.Column('currency',sa.String(10),server_default='usd',nullable=False),
  sa.Column('status',sa.String(30),server_default='pending',nullable=False),
  sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),
  sa.Column('paid_at',sa.DateTime(timezone=True)))
 op.create_index('ix_payments_user_id','payments',['user_id']); op.create_index('ix_payments_recovery_case_id','payments',['recovery_case_id'])
 op.create_table('paid_reports',
  sa.Column('id',postgresql.UUID(as_uuid=True),primary_key=True),
  sa.Column('user_id',postgresql.UUID(as_uuid=True),sa.ForeignKey('users.id'),nullable=False),
  sa.Column('recovery_case_id',postgresql.UUID(as_uuid=True),sa.ForeignKey('recovery_cases.id'),nullable=False,unique=True),
  sa.Column('payment_id',postgresql.UUID(as_uuid=True),sa.ForeignKey('payments.id'),nullable=False,unique=True),
  sa.Column('report_json',sa.JSON(),nullable=False),
  sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
 op.create_index('ix_paid_reports_user_id','paid_reports',['user_id']); op.create_index('ix_paid_reports_recovery_case_id','paid_reports',['recovery_case_id'])
def downgrade():
 op.drop_table('paid_reports'); op.drop_table('payments')
 op.drop_constraint('uq_watch_user_chain_address','watch_addresses',type_='unique')
 op.create_unique_constraint('uq_watch_chain_address','watch_addresses',['chain_id','address'])
 op.drop_index('ix_watch_addresses_user_id',table_name='watch_addresses'); op.drop_column('watch_addresses','user_id')
 op.drop_index('ix_recovery_cases_user_id',table_name='recovery_cases'); op.drop_column('recovery_cases','user_id')
 op.drop_index('ix_users_email',table_name='users'); op.drop_table('users')
