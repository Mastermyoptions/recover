from datetime import datetime, timezone, timedelta
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from .adapters.registry import adapter_for
from .config import get_settings
from .models import Address, Asset, Chain, ChainCursor, IndexedBlock, IndexJob, InternalTransfer, TokenTransfer, Transaction, WatchAddress
from web3 import Web3

ZERO='0x0000000000000000000000000000000000000000'

def ensure_cursor(db, chain_id):
    c=db.get(ChainCursor,chain_id)
    if not c:
        c=ChainCursor(chain_id=chain_id,next_block=0); db.add(c); db.flush()
    return c

def watched(db, chain_id):
    return {x.address.lower() for x in db.query(WatchAddress).filter_by(chain_id=chain_id,active=True).all()}

def mark_reorg_and_rewind(db, chain_id, adapter, cursor):
    if cursor.last_indexed_block is None: return
    chain_block=adapter.get_block(cursor.last_indexed_block)
    if cursor.last_indexed_hash and chain_block['hash'].lower()!=cursor.last_indexed_hash.lower():
        bad=db.query(IndexedBlock).filter(IndexedBlock.chain_id==chain_id,IndexedBlock.block_number>=cursor.last_indexed_block,IndexedBlock.canonical==True).all()
        for b in bad: b.canonical=False
        db.query(Transaction).filter(Transaction.chain_id==chain_id,Transaction.block_number>=cursor.last_indexed_block,Transaction.canonical==True).update({Transaction.canonical:False},synchronize_session=False)
        pivot=max(0,cursor.last_indexed_block-1)
        prev=db.query(IndexedBlock).filter_by(chain_id=chain_id,block_number=pivot,canonical=True).first()
        cursor.next_block=pivot+1; cursor.last_indexed_block=pivot if prev else None; cursor.last_indexed_hash=prev.block_hash if prev else None
        db.commit()

def ingest_block(db, chain_id, number, adapter):
    block=adapter.get_block(number,full_transactions=True)
    watches=watched(db,chain_id)
    receipts=adapter.get_block_receipts(number)
    existing=db.query(IndexedBlock).filter_by(chain_id=chain_id,block_number=number).first()
    if existing and existing.canonical and existing.block_hash.lower()!=block['hash'].lower():
        existing.canonical=False
    ib=existing or IndexedBlock(chain_id=chain_id,block_number=number,block_hash=block['hash'],parent_hash=block['parent_hash'],timestamp=block['timestamp'],canonical=True)
    if not existing: db.add(ib)
    else:
        ib.block_hash=block['hash']; ib.parent_hash=block['parent_hash']; ib.timestamp=block['timestamp']; ib.canonical=True
    for tx,receipt in zip(block['transactions'],receipts):
        sender=Web3.to_checksum_address(tx['from']); recipient=Web3.to_checksum_address(tx['to']) if tx['to'] else None
        decoded=adapter.decode_receipt(receipt)
        internal=adapter.get_internal_transfers(tx['hash'].hex())
        relevant=(not watches) or sender.lower() in watches or (recipient and recipient.lower() in watches) or any(x['sender'].lower() in watches or x['recipient'].lower() in watches for x in decoded) or any(x['sender'].lower() in watches or x['recipient'].lower() in watches for x in internal)
        if not relevant: continue
        h=tx['hash'].hex().lower()
        row=db.query(Transaction).filter_by(chain_id=chain_id,tx_hash=h).first()
        if row and row.canonical and row.block_hash and row.block_hash.lower()!=block['hash'].lower(): row.canonical=False
        if not row: row=Transaction(chain_id=chain_id,tx_hash=h)
        row.block_number=number; row.block_hash=block['hash']; row.sender=sender; row.recipient=recipient; row.native_value=int(tx['value']); row.success=int(receipt['status'])==1; row.timestamp=block['timestamp']; row.canonical=True; row.raw={'gas':int(tx.get('gas',0)),'nonce':int(tx.get('nonce',0))}
        if row.id is None: db.add(row); db.flush()
        for it in internal:
            if watches and it['sender'].lower() not in watches and it['recipient'].lower() not in watches: continue
            tr=db.query(InternalTransfer).filter_by(tx_id=row.id,trace_index=it['trace_index']).first()
            if not tr: db.add(InternalTransfer(tx_id=row.id,sender=it['sender'],recipient=it['recipient'],value_raw=it['value_raw'],trace_index=it['trace_index'],trace_type=it['trace_type']))
        for item in decoded:
            if watches and item['sender'].lower() not in watches and item['recipient'].lower() not in watches: continue
            asset=db.query(Asset).filter_by(chain_id=chain_id,contract_address=item['token']).first()
            if not asset:
                asset=Asset(chain_id=chain_id,contract_address=item['token'],asset_type=item['token_standard']); db.add(asset); db.flush()
            tr=db.query(TokenTransfer).filter_by(tx_id=row.id,log_index=item['log_index']).first()
            if not tr: db.add(TokenTransfer(tx_id=row.id,asset_id=asset.id,sender=item['sender'],recipient=item['recipient'],amount_raw=item['amount_raw'],log_index=item['log_index'],token_standard=item['token_standard'],token_id=item['token_id']))
    db.commit(); return block

def scan_chain_once(db, chain_id):
    s=get_settings(); adapter=adapter_for(chain_id); cursor=ensure_cursor(db,chain_id)
    mark_reorg_and_rewind(db,chain_id,adapter,cursor)
    latest=adapter.latest_block_number(); target=latest-s.index_confirmations
    if target<0 or cursor.next_block>target: db.commit(); return {'indexed':0,'next_block':cursor.next_block,'target':target}
    end=min(target,cursor.next_block+s.index_batch_size-1); count=0
    for n in range(cursor.next_block,end+1):
        b=ingest_block(db,chain_id,n,adapter); cursor.next_block=n+1; cursor.last_indexed_block=n; cursor.last_indexed_hash=b['hash']; count+=1; db.commit()
    return {'indexed':count,'next_block':cursor.next_block,'target':target}

def enqueue_job(db, chain_id, start_block=None, end_block=None, job_type='scan'):
    j=IndexJob(chain_id=chain_id,start_block=start_block,end_block=end_block,job_type=job_type); db.add(j); db.commit(); return j

def claim_job(db):
    now=datetime.now(timezone.utc)
    row=db.execute(select(IndexJob).where(IndexJob.status=='queued',IndexJob.run_after<=now).order_by(IndexJob.created_at).with_for_update(skip_locked=True).limit(1)).scalar_one_or_none()
    if not row: return None
    row.status='running'; row.attempts+=1; row.locked_at=now; db.commit(); return row

def run_job(db, job):
    try:
        if job.job_type=='scan': result=scan_chain_once(db,job.chain_id)
        elif job.job_type=='backfill':
            c=ensure_cursor(db,job.chain_id); c.next_block=job.start_block if job.start_block is not None else c.next_block; db.commit(); result=scan_chain_once(db,job.chain_id)
        else: raise ValueError(f'unknown job type {job.job_type}')
        job.status='done'; job.error=None; db.commit(); return result
    except Exception as e:
        db.rollback(); job=db.get(IndexJob,job.id); job.status='failed' if job.attempts>=5 else 'queued'; job.error=str(e)[:4000]; job.run_after=datetime.now(timezone.utc)+timedelta(seconds=min(300,2**job.attempts)); db.commit(); raise
