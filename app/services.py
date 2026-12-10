from decimal import Decimal
from web3 import Web3
from .adapters.registry import adapter_for
from .classifier import classify
from .models import Address,Asset,Chain,Custodian,CustodianSupport,Evidence,RecoveryCase,TokenTransfer,Transaction
SUPPORTED_EVM=[1,10,56,137,8453,42161]
def seed_chains(db):
 rows={1:('Ethereum','evm','ETH'),10:('Optimism','evm','ETH'),56:('BNB Smart Chain','evm','BNB'),137:('Polygon','evm','POL'),8453:('Base','evm','ETH'),42161:('Arbitrum One','evm','ETH')}
 for cid,(name,fam,native) in rows.items():
  if not db.get(Chain,cid): db.add(Chain(chain_id=cid,name=name,family=fam,native_symbol=native,enabled=True))
 db.commit()
def get_or_create_address(db,cid,address,atype='unknown'):
 address=Web3.to_checksum_address(address); row=db.query(Address).filter(Address.chain_id==cid,Address.address==address).first()
 if not row: row=Address(chain_id=cid,address=address,address_type=atype); db.add(row); db.flush()
 return row
def get_or_create_asset(db,cid,contract):
 contract=Web3.to_checksum_address(contract); row=db.query(Asset).filter(Asset.chain_id==cid,Asset.contract_address==contract).first()
 if not row: row=Asset(chain_id=cid,contract_address=contract,asset_type='erc20'); db.add(row); db.flush()
 return row
def custodian_for(db,cid,address):
 row=db.query(Address).filter(Address.chain_id==cid,Address.address==Web3.to_checksum_address(address)).first()
 if not row or not row.custodian_id:return None,False
 c=db.get(Custodian,row.custodian_id)
 if not c:return None,False
 support=db.query(CustodianSupport).filter(CustodianSupport.custodian_id==c.id,CustodianSupport.chain_id==cid).first()
 return c.name,bool(support and support.recovery_supported)
def analyze(db,cid,tx_hash,claimant,expected_chain=None):
 adapter=adapter_for(cid); b=adapter.get_transaction(tx_hash); dest=b['to']
 tx=db.query(Transaction).filter(Transaction.chain_id==cid,Transaction.tx_hash==b['hash'].lower()).first()
 if not tx:
  tx=Transaction(chain_id=cid,tx_hash=b['hash'].lower(),block_number=b['block_number'],sender=b['from'],recipient=dest,native_value=b['value'],success=b['success'],timestamp=b['timestamp'],raw={'from':b['from'],'to':dest,'value':str(b['value'])}); db.add(tx); db.flush()
 get_or_create_address(db,cid,b['from'],'eoa')
 contract=False
 if dest:
  contract=adapter.is_contract(dest); get_or_create_address(db,cid,dest,'contract' if contract else 'unknown')
 transfers=adapter.get_transfers(tx_hash); norm=[]
 for x in transfers:
  asset=get_or_create_asset(db,cid,x['token'])
  if not db.query(TokenTransfer).filter_by(tx_id=tx.id,log_index=x['log_index']).first(): db.add(TokenTransfer(tx_id=tx.id,asset_id=asset.id,sender=x['sender'],recipient=x['recipient'],amount_raw=x['amount_raw'],log_index=x['log_index']))
  norm.append(x)
 custodian,recovery=custodian_for(db,cid,dest) if dest else (None,False)
 result=classify(source_chain=cid,expected_chain=expected_chain,destination=dest,claimant=claimant,destination_is_contract=contract,custodian=custodian,custodian_recovery=recovery,successful=b['success'])
 case=RecoveryCase(tx_id=tx.id,claimant_address=Web3.to_checksum_address(claimant),destination_address=dest or '0x0000000000000000000000000000000000000000',expected_chain_id=expected_chain,classification=result['classification'],confidence=Decimal(str(result['confidence'])),recovery_method=result['recovery_method'],next_action=result['next_action']); db.add(case); db.flush()
 for statement in result['evidence']: db.add(Evidence(recovery_case_id=case.id,kind='classifier',statement=statement,source='local_chain_analysis',confidence=result['confidence']))
 db.commit(); return tx,case,norm,result

from .models import WatchAddress, ChainCursor, IndexJob
from .indexer import enqueue_job

def add_watch_address(db, chain_id, address, label=None):
    address=Web3.to_checksum_address(address)
    row=db.query(WatchAddress).filter_by(chain_id=chain_id,address=address,user_id=None).first()
    if not row:
        row=WatchAddress(chain_id=chain_id,address=address,label=label); db.add(row)
    else:
        row.active=True; row.label=label or row.label
    db.commit(); return row

def list_watch_addresses(db, chain_id=None):
    q=db.query(WatchAddress).filter_by(active=True)
    if chain_id: q=q.filter_by(chain_id=chain_id)
    return q.order_by(WatchAddress.chain_id,WatchAddress.address).all()
