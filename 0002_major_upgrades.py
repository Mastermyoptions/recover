from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision='0002_major_upgrades'; down_revision='0001_initial'; branch_labels=None; depends_on=None

def upgrade():
    op.create_table('custodians',sa.Column('id',sa.BigInteger(),primary_key=True,autoincrement=True),sa.Column('name',sa.String(255),nullable=False,unique=True),sa.Column('website',sa.Text()),sa.Column('recovery_url',sa.Text()),sa.Column('recovery_policy',sa.JSON()),sa.Column('active',sa.Boolean(),server_default=sa.true()))
    op.add_column('chains',sa.Column('family',sa.String(30),server_default='evm',nullable=False))
    op.add_column('chains',sa.Column('rpc_url',sa.Text()))
    op.add_column('addresses',sa.Column('custodian_id',sa.BigInteger(),sa.ForeignKey('custodians.id')))
    op.create_table('custodian_support',sa.Column('id',sa.BigInteger(),primary_key=True,autoincrement=True),sa.Column('custodian_id',sa.BigInteger(),sa.ForeignKey('custodians.id'),nullable=False),sa.Column('chain_id',sa.BigInteger(),sa.ForeignKey('chains.chain_id'),nullable=False),sa.Column('asset_key',sa.String(255),nullable=False),sa.Column('supported',sa.Boolean(),server_default=sa.true()),sa.Column('recovery_supported',sa.Boolean(),server_default=sa.false()),sa.Column('notes',sa.Text()),sa.UniqueConstraint('custodian_id','chain_id','asset_key',name='uq_custodian_support'))
    op.add_column('recovery_cases',sa.Column('expected_chain_id',sa.BigInteger()))
    op.create_table('evidence',sa.Column('id',sa.BigInteger(),primary_key=True,autoincrement=True),sa.Column('recovery_case_id',postgresql.UUID(as_uuid=True),sa.ForeignKey('recovery_cases.id'),nullable=False),sa.Column('kind',sa.String(80),nullable=False),sa.Column('statement',sa.Text(),nullable=False),sa.Column('source',sa.Text()),sa.Column('confidence',sa.Numeric(5,4)))
    op.add_column('ownership_challenges',sa.Column('chain_id',sa.BigInteger(),server_default='1',nullable=False))

def downgrade():
    op.drop_column('ownership_challenges','chain_id'); op.drop_table('evidence'); op.drop_column('recovery_cases','expected_chain_id'); op.drop_table('custodian_support'); op.drop_column('addresses','custodian_id'); op.drop_column('chains','rpc_url'); op.drop_column('chains','family'); op.drop_table('custodians')
