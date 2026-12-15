import uuid
from datetime import datetime,timezone
from sqlalchemy import BigInteger,Boolean,DateTime,ForeignKey,Integer,JSON,Numeric,String,Text,UniqueConstraint,Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped,mapped_column,relationship
from .db import Base
def now(): return datetime.now(timezone.utc)
class Chain(Base):
 __tablename__='chains'; chain_id:Mapped[int]=mapped_column(BigInteger,primary_key=True); name:Mapped[str]=mapped_column(String(120)); family:Mapped[str]=mapped_column(String(30)); native_symbol:Mapped[str]=mapped_column(String(30)); rpc_url:Mapped[str|None]=mapped_column(Text); explorer_url:Mapped[str|None]=mapped_column(Text); enabled:Mapped[bool]=mapped_column(Boolean,default=True)
class Custodian(Base):
 __tablename__='custodians'; id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); name:Mapped[str]=mapped_column(String(255),unique=True); website:Mapped[str|None]=mapped_column(Text); recovery_url:Mapped[str|None]=mapped_column(Text); recovery_policy:Mapped[dict|None]=mapped_column(JSON); active:Mapped[bool]=mapped_column(Boolean,default=True)
class Address(Base):
 __tablename__='addresses'; __table_args__=(UniqueConstraint('chain_id','address',name='uq_address_chain'),Index('ix_addresses_address','address'))
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); chain_id:Mapped[int]=mapped_column(ForeignKey('chains.chain_id')); address:Mapped[str]=mapped_column(String(100)); address_type:Mapped[str]=mapped_column(String(40),default='unknown'); label:Mapped[str|None]=mapped_column(String(255)); custodian_id:Mapped[int|None]=mapped_column(ForeignKey('custodians.id')); first_seen:Mapped[datetime|None]=mapped_column(DateTime(timezone=True)); last_seen:Mapped[datetime|None]=mapped_column(DateTime(timezone=True))
class CustodianSupport(Base):
 __tablename__='custodian_support'; __table_args__=(UniqueConstraint('custodian_id','chain_id','asset_key',name='uq_custodian_support'),)
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); custodian_id:Mapped[int]=mapped_column(ForeignKey('custodians.id')); chain_id:Mapped[int]=mapped_column(ForeignKey('chains.chain_id')); asset_key:Mapped[str]=mapped_column(String(255)); supported:Mapped[bool]=mapped_column(Boolean,default=True); recovery_supported:Mapped[bool]=mapped_column(Boolean,default=False); notes:Mapped[str|None]=mapped_column(Text)
class Asset(Base):
 __tablename__='assets'; __table_args__=(UniqueConstraint('chain_id','contract_address',name='uq_asset_chain_contract'),)
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); chain_id:Mapped[int]=mapped_column(ForeignKey('chains.chain_id')); contract_address:Mapped[str|None]=mapped_column(String(100)); symbol:Mapped[str|None]=mapped_column(String(80)); name:Mapped[str|None]=mapped_column(String(255)); decimals:Mapped[int|None]=mapped_column(Integer); asset_type:Mapped[str]=mapped_column(String(30)); verified:Mapped[bool]=mapped_column(Boolean,default=False)
class Transaction(Base):
 __tablename__='transactions'; __table_args__=(UniqueConstraint('chain_id','tx_hash',name='uq_tx_chain_hash'),Index('ix_tx_recipient','recipient'),Index('ix_tx_canonical_block','chain_id','canonical','block_number'))
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); chain_id:Mapped[int]=mapped_column(ForeignKey('chains.chain_id')); tx_hash:Mapped[str]=mapped_column(String(100)); block_number:Mapped[int|None]=mapped_column(BigInteger); block_hash:Mapped[str|None]=mapped_column(String(100)); sender:Mapped[str]=mapped_column(String(100)); recipient:Mapped[str|None]=mapped_column(String(100)); native_value:Mapped[int]=mapped_column(Numeric(78,0),default=0); success:Mapped[bool|None]=mapped_column(Boolean); timestamp:Mapped[datetime|None]=mapped_column(DateTime(timezone=True)); canonical:Mapped[bool]=mapped_column(Boolean,default=True); raw:Mapped[dict|None]=mapped_column(JSON); transfers=relationship('TokenTransfer',back_populates='transaction',cascade='all, delete-orphan')
class TokenTransfer(Base):
 __tablename__='token_transfers'; __table_args__=(UniqueConstraint('tx_id','log_index',name='uq_transfer_tx_log'),Index('ix_transfer_recipient','recipient'))
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); tx_id:Mapped[int]=mapped_column(ForeignKey('transactions.id')); asset_id:Mapped[int]=mapped_column(ForeignKey('assets.id')); sender:Mapped[str]=mapped_column(String(100)); recipient:Mapped[str]=mapped_column(String(100)); amount_raw:Mapped[int]=mapped_column(Numeric(78,0)); log_index:Mapped[int]=mapped_column(Integer); token_standard:Mapped[str]=mapped_column(String(20),default='erc20'); token_id:Mapped[int|None]=mapped_column(Numeric(78,0)); transaction=relationship('Transaction',back_populates='transfers')
class RecoveryCase(Base):
 __tablename__='recovery_cases'; id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4); user_id:Mapped[uuid.UUID|None]=mapped_column(UUID(as_uuid=True),ForeignKey('users.id'),index=True); tx_id:Mapped[int|None]=mapped_column(ForeignKey('transactions.id')); claimant_address:Mapped[str]=mapped_column(String(100)); destination_address:Mapped[str]=mapped_column(String(100)); expected_chain_id:Mapped[int|None]=mapped_column(BigInteger); classification:Mapped[str]=mapped_column(String(80)); confidence:Mapped[float]=mapped_column(Numeric(5,4)); recovery_method:Mapped[str|None]=mapped_column(String(120)); next_action:Mapped[str|None]=mapped_column(Text); status:Mapped[str]=mapped_column(String(30),default='identified'); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now); updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)
class Evidence(Base):
 __tablename__='evidence'; id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); recovery_case_id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),ForeignKey('recovery_cases.id')); kind:Mapped[str]=mapped_column(String(80)); statement:Mapped[str]=mapped_column(Text); source:Mapped[str|None]=mapped_column(Text); confidence:Mapped[float]=mapped_column(Numeric(5,4))
class OwnershipChallenge(Base):
 __tablename__='ownership_challenges'; id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4); address:Mapped[str]=mapped_column(String(100)); chain_id:Mapped[int]=mapped_column(BigInteger); nonce:Mapped[str]=mapped_column(String(100),unique=True); message:Mapped[str]=mapped_column(Text); expires_at:Mapped[datetime]=mapped_column(DateTime(timezone=True)); used:Mapped[bool]=mapped_column(Boolean,default=False)

class WatchAddress(Base):
 __tablename__='watch_addresses'; __table_args__=(UniqueConstraint('user_id','chain_id','address',name='uq_watch_user_chain_address'),)
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); user_id:Mapped[uuid.UUID|None]=mapped_column(UUID(as_uuid=True),ForeignKey('users.id'),index=True); chain_id:Mapped[int]=mapped_column(ForeignKey('chains.chain_id')); address:Mapped[str]=mapped_column(String(100)); label:Mapped[str|None]=mapped_column(String(255)); active:Mapped[bool]=mapped_column(Boolean,default=True); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class ChainCursor(Base):
 __tablename__='chain_cursors'; chain_id:Mapped[int]=mapped_column(ForeignKey('chains.chain_id'),primary_key=True); next_block:Mapped[int]=mapped_column(BigInteger,default=0); last_indexed_block:Mapped[int|None]=mapped_column(BigInteger); last_indexed_hash:Mapped[str|None]=mapped_column(String(100)); updated_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,onupdate=now)

class IndexedBlock(Base):
 __tablename__='indexed_blocks'; __table_args__=(UniqueConstraint('chain_id','block_number',name='uq_indexed_chain_block'),Index('ix_indexed_canonical','chain_id','canonical','block_number'))
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); chain_id:Mapped[int]=mapped_column(ForeignKey('chains.chain_id')); block_number:Mapped[int]=mapped_column(BigInteger); block_hash:Mapped[str]=mapped_column(String(100)); parent_hash:Mapped[str|None]=mapped_column(String(100)); timestamp:Mapped[datetime|None]=mapped_column(DateTime(timezone=True)); canonical:Mapped[bool]=mapped_column(Boolean,default=True); indexed_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class IndexJob(Base):
 __tablename__='index_jobs'; __table_args__=(Index('ix_index_jobs_claim','status','run_after'),)
 id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4); chain_id:Mapped[int]=mapped_column(ForeignKey('chains.chain_id')); job_type:Mapped[str]=mapped_column(String(40)); start_block:Mapped[int|None]=mapped_column(BigInteger); end_block:Mapped[int|None]=mapped_column(BigInteger); status:Mapped[str]=mapped_column(String(20),default='queued'); attempts:Mapped[int]=mapped_column(Integer,default=0); error:Mapped[str|None]=mapped_column(Text); run_after:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now); locked_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True)); created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class InternalTransfer(Base):
 __tablename__='internal_transfers'; __table_args__=(UniqueConstraint('tx_id','trace_index',name='uq_internal_tx_trace'),Index('ix_internal_recipient','recipient'))
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True); tx_id:Mapped[int]=mapped_column(ForeignKey('transactions.id')); sender:Mapped[str]=mapped_column(String(100)); recipient:Mapped[str]=mapped_column(String(100)); value_raw:Mapped[int]=mapped_column(Numeric(78,0)); trace_index:Mapped[int]=mapped_column(Integer); trace_type:Mapped[str]=mapped_column(String(30),default='call')


class User(Base):
 __tablename__='users'
 id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
 email:Mapped[str]=mapped_column(String(320),unique=True,index=True)
 password_hash:Mapped[str]=mapped_column(String(255))
 is_active:Mapped[bool]=mapped_column(Boolean,default=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class Payment(Base):
 __tablename__='payments'
 id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
 user_id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),ForeignKey('users.id'),index=True)
 recovery_case_id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),ForeignKey('recovery_cases.id'),index=True)
 stripe_checkout_session_id:Mapped[str]=mapped_column(String(255),unique=True,index=True)
 stripe_payment_intent_id:Mapped[str|None]=mapped_column(String(255),unique=True)
 amount_cents:Mapped[int]=mapped_column(Integer)
 currency:Mapped[str]=mapped_column(String(10),default='usd')
 status:Mapped[str]=mapped_column(String(30),default='pending')
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
 paid_at:Mapped[datetime|None]=mapped_column(DateTime(timezone=True))

class PaidReport(Base):
 __tablename__='paid_reports'
 id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
 user_id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),ForeignKey('users.id'),index=True)
 recovery_case_id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),ForeignKey('recovery_cases.id'),unique=True,index=True)
 payment_id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),ForeignKey('payments.id'),unique=True)
 report_json:Mapped[dict]=mapped_column(JSON)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class MarketingLead(Base):
 __tablename__='marketing_leads'
 id:Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True),primary_key=True,default=uuid.uuid4)
 email:Mapped[str]=mapped_column(String(320),unique=True,index=True)
 consent:Mapped[bool]=mapped_column(Boolean,default=False)
 source:Mapped[str|None]=mapped_column(String(120))
 referral_code:Mapped[str]=mapped_column(String(24),unique=True,index=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)

class MarketingEvent(Base):
 __tablename__='marketing_events'
 id:Mapped[int]=mapped_column(BigInteger,primary_key=True,autoincrement=True)
 event_type:Mapped[str]=mapped_column(String(40),index=True)
 path:Mapped[str|None]=mapped_column(String(500))
 source:Mapped[str|None]=mapped_column(String(120),index=True)
 medium:Mapped[str|None]=mapped_column(String(120))
 campaign:Mapped[str|None]=mapped_column(String(160))
 referral_code:Mapped[str|None]=mapped_column(String(24),index=True)
 visitor_id:Mapped[str|None]=mapped_column(String(64),index=True)
 created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now,index=True)
