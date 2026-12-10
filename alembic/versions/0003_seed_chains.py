from alembic import op
import sqlalchemy as sa
revision='0003_seed_chains'; down_revision='0002_major_upgrades'; branch_labels=None; depends_on=None
def upgrade():
    t=sa.table('chains',sa.column('chain_id',sa.BigInteger),sa.column('name',sa.String),sa.column('family',sa.String),sa.column('native_symbol',sa.String))
    op.bulk_insert(t,[{'chain_id':1,'name':'Ethereum','family':'evm','native_symbol':'ETH'},{'chain_id':10,'name':'Optimism','family':'evm','native_symbol':'ETH'},{'chain_id':56,'name':'BNB Smart Chain','family':'evm','native_symbol':'BNB'},{'chain_id':137,'name':'Polygon','family':'evm','native_symbol':'POL'},{'chain_id':8453,'name':'Base','family':'evm','native_symbol':'ETH'},{'chain_id':42161,'name':'Arbitrum One','family':'evm','native_symbol':'ETH'}])
def downgrade(): op.execute('DELETE FROM chains WHERE chain_id IN (1,10,56,137,8453,42161)')
