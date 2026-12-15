from alembic import op
import sqlalchemy as sa
revision='0004_indexer'; down_revision='0003_seed_chains'; branch_labels=None; depends_on=None

def upgrade():
    op.add_column('transactions',sa.Column('block_hash',sa.String(100)))
    op.add_column('transactions',sa.Column('canonical',sa.Boolean(),server_default=sa.true(),nullable=False))
    op.add_column('token_transfers',sa.Column('token_standard',sa.String(20),server_default='erc20',nullable=False))
    op.add_column('token_transfers',sa.Column('token_id',sa.Numeric(78,0)))
    op.create_index('ix_tx_canonical_block','transactions',['chain_id','canonical','block_number'])
    op.create_index('ix_transfer_recipient','token_transfers',['recipient'])
    op.create_table('watch_addresses',sa.Column('id',sa.BigInteger(),primary_key=True,autoincrement=True),sa.Column('chain_id',sa.BigInteger(),sa.ForeignKey('chains.chain_id'),nullable=False),sa.Column('address',sa.String(100),nullable=False),sa.Column('label',sa.String(255)),sa.Column('active',sa.Boolean(),server_default=sa.true(),nullable=False),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False),sa.UniqueConstraint('chain_id','address',name='uq_watch_chain_address'))
    op.create_table('chain_cursors',sa.Column('chain_id',sa.BigInteger(),sa.ForeignKey('chains.chain_id'),primary_key=True),sa.Column('next_block',sa.BigInteger(),server_default='0',nullable=False),sa.Column('last_indexed_block',sa.BigInteger()),sa.Column('last_indexed_hash',sa.String(100)),sa.Column('updated_at',sa.DateTime(timezone=True),nullable=False))
    op.create_table('indexed_blocks',sa.Column('id',sa.BigInteger(),primary_key=True,autoincrement=True),sa.Column('chain_id',sa.BigInteger(),sa.ForeignKey('chains.chain_id'),nullable=False),sa.Column('block_number',sa.BigInteger(),nullable=False),sa.Column('block_hash',sa.String(100),nullable=False),sa.Column('parent_hash',sa.String(100)),sa.Column('timestamp',sa.DateTime(timezone=True)),sa.Column('canonical',sa.Boolean(),server_default=sa.true(),nullable=False),sa.Column('indexed_at',sa.DateTime(timezone=True),nullable=False),sa.UniqueConstraint('chain_id','block_number',name='uq_indexed_chain_block'))
    op.create_index('ix_indexed_canonical','indexed_blocks',['chain_id','canonical','block_number'])
    op.create_table('index_jobs',sa.Column('id',sa.UUID(),primary_key=True),sa.Column('chain_id',sa.BigInteger(),sa.ForeignKey('chains.chain_id'),nullable=False),sa.Column('job_type',sa.String(40),nullable=False),sa.Column('start_block',sa.BigInteger()),sa.Column('end_block',sa.BigInteger()),sa.Column('status',sa.String(20),server_default='queued',nullable=False),sa.Column('attempts',sa.Integer(),server_default='0',nullable=False),sa.Column('error',sa.Text()),sa.Column('run_after',sa.DateTime(timezone=True),nullable=False),sa.Column('locked_at',sa.DateTime(timezone=True)),sa.Column('created_at',sa.DateTime(timezone=True),nullable=False))
    op.create_index('ix_index_jobs_claim','index_jobs',['status','run_after'])
    op.create_table('internal_transfers',sa.Column('id',sa.BigInteger(),primary_key=True,autoincrement=True),sa.Column('tx_id',sa.BigInteger(),sa.ForeignKey('transactions.id'),nullable=False),sa.Column('sender',sa.String(100),nullable=False),sa.Column('recipient',sa.String(100),nullable=False),sa.Column('value_raw',sa.Numeric(78,0),nullable=False),sa.Column('trace_index',sa.Integer(),nullable=False),sa.Column('trace_type',sa.String(30),server_default='call',nullable=False),sa.UniqueConstraint('tx_id','trace_index',name='uq_internal_tx_trace'))
    op.create_index('ix_internal_recipient','internal_transfers',['recipient'])

def downgrade():
    op.drop_index('ix_internal_recipient',table_name='internal_transfers'); op.drop_table('internal_transfers'); op.drop_table('index_jobs'); op.drop_index('ix_indexed_canonical',table_name='indexed_blocks'); op.drop_table('indexed_blocks'); op.drop_table('chain_cursors'); op.drop_table('watch_addresses'); op.drop_index('ix_transfer_recipient',table_name='token_transfers'); op.drop_index('ix_tx_canonical_block',table_name='transactions'); op.drop_column('token_transfers','token_id'); op.drop_column('token_transfers','token_standard'); op.drop_column('transactions','canonical'); op.drop_column('transactions','block_hash')
