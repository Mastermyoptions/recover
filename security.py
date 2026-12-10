import secrets
from datetime import datetime,timedelta,timezone
from .models import OwnershipChallenge
from .config import get_settings
def make_challenge(db,address,chain_id):
 nonce=secrets.token_urlsafe(32); exp=datetime.now(timezone.utc)+timedelta(seconds=get_settings().ownership_challenge_ttl_seconds)
 msg=f'Crypto Recovery Scanner ownership verification\n\nAddress: {address}\nChain ID: {chain_id}\nNonce: {nonce}\nExpires: {exp.isoformat()}\n\nThis signature proves control of the address. It does not authorize any asset transfer.'
 row=OwnershipChallenge(address=address,chain_id=chain_id,nonce=nonce,message=msg,expires_at=exp); db.add(row); db.commit(); return row
def verify_challenge(db,adapter,address,nonce,signature):
 row=db.query(OwnershipChallenge).filter(OwnershipChallenge.address==address,OwnershipChallenge.nonce==nonce,OwnershipChallenge.used.is_(False)).first()
 if not row or row.expires_at<=datetime.now(timezone.utc): return False
 if not adapter.verify_message(address,row.message,signature): return False
 row.used=True; db.commit(); return True
