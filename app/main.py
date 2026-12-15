import hmac, re, uuid
from datetime import datetime, timezone
from fastapi import Depends,FastAPI,HTTPException,Header,Request
from fastapi.responses import FileResponse,Response
from sqlalchemy.orm import Session
from web3 import Web3
from .db import get_db
from .models import Chain,ChainCursor,IndexJob,WatchAddress,User,RecoveryCase,Payment,PaidReport,Evidence,Transaction
from .schemas import *
from .services import analyze,seed_chains,add_watch_address,list_watch_addresses
from .security import make_challenge,verify_challenge
from .adapters.registry import adapter_for
from .indexer import enqueue_job,scan_chain_once
from .auth import current_user,hash_password,check_password,issue_token
from .config import settings
app=FastAPI(title='RecoverScope SaaS API',version='1.0.0')
FRONTEND=__import__('pathlib').Path(__file__).resolve().parent.parent/'frontend'
@app.get('/',include_in_schema=False)
def landing(): return FileResponse(FRONTEND/'index.html')
SITE_URL='https://recoverscope.com'
@app.get('/sitemap.xml',include_in_schema=False)
def sitemap(): return Response('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>'+SITE_URL+'/</loc></url></urlset>',media_type='application/xml')
@app.get('/robots.txt',include_in_schema=False)
def robots(): return Response('User-agent: *\nAllow: /\nSitemap: '+SITE_URL+'/sitemap.xml\n',media_type='text/plain')
@app.on_event('startup')
def startup():
 from .db import SessionLocal
 db=SessionLocal()
 try: seed_chains(db)
 finally: db.close()
@app.get('/health')
def health(): return {'status':'ok','version':'1.0.0'}
@app.post('/v1/auth/register')
def register(payload:dict,db:Session=Depends(get_db)):
 email=str(payload.get('email','')).strip().lower()
 password=str(payload.get('password',''))
 if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) or len(email)>320: raise HTTPException(400,'Enter a valid email address.')
 if db.query(User).filter(User.email==email).first(): raise HTTPException(409,'An account with this email already exists.')
 user=User(email=email,password_hash=hash_password(password)); db.add(user); db.commit(); db.refresh(user)
 return {'access_token':issue_token(user),'token_type':'bearer','user':{'id':str(user.id),'email':user.email}}
@app.post('/v1/auth/login')
def login(payload:dict,db:Session=Depends(get_db)):
 email=str(payload.get('email','')).strip().lower(); password=str(payload.get('password',''))
 user=db.query(User).filter(User.email==email,User.is_active.is_(True)).first()
 if not user or not check_password(password,user.password_hash): raise HTTPException(401,'Incorrect email or password.')
 return {'access_token':issue_token(user),'token_type':'bearer','user':{'id':str(user.id),'email':user.email}}
@app.get('/v1/auth/me')
def me(user:User=Depends(current_user)): return {'id':str(user.id),'email':user.email,'created_at':user.created_at}
@app.get('/v1/chains')
def chains(db:Session=Depends(get_db)): return [{'chain_id':c.chain_id,'name':c.name,'family':c.family,'enabled':c.enabled} for c in db.query(Chain).order_by(Chain.chain_id).all()]
@app.post('/v1/ownership/challenge',response_model=ChallengeResponse)
def challenge(r:ChallengeRequest,db:Session=Depends(get_db),user:User=Depends(current_user)):
 if not Web3.is_address(r.address): raise HTTPException(400,'Invalid EVM address')
 try: adapter_for(r.chain_id)
 except ValueError as e: raise HTTPException(400,str(e))
 return make_challenge(db,Web3.to_checksum_address(r.address),r.chain_id)
@app.post('/v1/ownership/verify',response_model=VerifyResponse)
def verify(r:VerifyRequest,db:Session=Depends(get_db),user:User=Depends(current_user)):
 if not Web3.is_address(r.address): raise HTTPException(400,'Invalid EVM address')
 address=Web3.to_checksum_address(r.address)
 try: adapter=adapter_for(r.chain_id)
 except ValueError as e: raise HTTPException(400,str(e))
 return {'valid':verify_challenge(db,adapter,address,r.nonce,r.signature),'address':address,'chain_id':r.chain_id}
@app.post('/v1/recovery/analyze',response_model=AnalyzeResponse)
def recovery(r:AnalyzeRequest,db:Session=Depends(get_db),user:User=Depends(current_user)):
 if not Web3.is_address(r.claimant_address): raise HTTPException(400,'Invalid claimant address')
 try: tx,case,transfers,result=analyze(db,r.chain_id,r.tx_hash,Web3.to_checksum_address(r.claimant_address),r.expected_chain_id)
 except ValueError as e: raise HTTPException(404,str(e))
 except RuntimeError as e: raise HTTPException(503,str(e))
 if case.user_id and case.user_id!=user.id: raise HTTPException(403,'This case belongs to another customer.')
 case.user_id=user.id; db.commit()
 return {'tx_hash':tx.tx_hash,'chain_id':tx.chain_id,'destination':tx.recipient,'classification':result['classification'],'confidence':result['confidence'],'evidence':result['evidence'],'next_action':result['next_action'],'transaction_id':tx.id,'recovery_case_id':str(case.id),'transfers':transfers}
@app.get('/v1/cases')
def my_cases(db:Session=Depends(get_db),user:User=Depends(current_user)):
 cases=db.query(RecoveryCase).filter(RecoveryCase.user_id==user.id).order_by(RecoveryCase.created_at.desc()).limit(100).all()
 return [{'id':str(c.id),'classification':c.classification,'confidence':float(c.confidence),'status':c.status,'created_at':c.created_at,'destination_address':c.destination_address,'next_action':c.next_action,'paid_report':db.query(PaidReport.id).filter_by(user_id=user.id,recovery_case_id=c.id).first() is not None} for c in cases]
@app.post('/v1/watch-addresses')
def watch(r:WatchAddressRequest,db:Session=Depends(get_db),user:User=Depends(current_user)):
 if not Web3.is_address(r.address): raise HTTPException(400,'Invalid EVM address')
 try: adapter_for(r.chain_id)
 except ValueError as e: raise HTTPException(400,str(e))
 address=Web3.to_checksum_address(r.address)
 x=db.query(WatchAddress).filter_by(user_id=user.id,chain_id=r.chain_id,address=address).first()
 if not x:
  x=WatchAddress(user_id=user.id,chain_id=r.chain_id,address=address,label=r.label); db.add(x)
 else: x.active=True; x.label=r.label or x.label
 db.commit()
 return {'id':x.id,'chain_id':x.chain_id,'address':x.address,'label':x.label,'active':x.active}
@app.get('/v1/watch-addresses')
def watches(chain_id:int|None=None,db:Session=Depends(get_db),user:User=Depends(current_user)):
 q=db.query(WatchAddress).filter(WatchAddress.user_id==user.id)
 if chain_id: q=q.filter_by(chain_id=chain_id)
 return [{'id':x.id,'chain_id':x.chain_id,'address':x.address,'label':x.label,'active':x.active} for x in q.order_by(WatchAddress.created_at.desc()).all()]
def require_admin(x_admin_api_key:str|None=Header(default=None)):
 key=settings().admin_api_key
 if not key or key.startswith('REPLACE_') or not x_admin_api_key or not hmac.compare_digest(key,x_admin_api_key): raise HTTPException(403,'Admin access required')
@app.post('/v1/index/run/{chain_id}',response_model=IndexRunResponse,dependencies=[Depends(require_admin)])
def run_index(chain_id:int,db:Session=Depends(get_db)):
 try: adapter_for(chain_id); result=scan_chain_once(db,chain_id)
 except ValueError as e: raise HTTPException(400,str(e))
 except RuntimeError as e: raise HTTPException(503,str(e))
 return {'chain_id':chain_id,**result}
@app.post('/v1/index/jobs',dependencies=[Depends(require_admin)])
def create_job(chain_id:int,start_block:int|None=None,end_block:int|None=None,db:Session=Depends(get_db)):
 try: adapter_for(chain_id)
 except ValueError as e: raise HTTPException(400,str(e))
 j=enqueue_job(db,chain_id,start_block,end_block,'backfill' if start_block is not None else 'scan')
 return {'id':str(j.id),'chain_id':j.chain_id,'status':j.status}
@app.get('/v1/index/status',dependencies=[Depends(require_admin)])
def index_status(chain_id:int|None=None,db:Session=Depends(get_db)):
 q=db.query(ChainCursor)
 if chain_id: q=q.filter_by(chain_id=chain_id)
 return [{'chain_id':c.chain_id,'next_block':c.next_block,'last_indexed_block':c.last_indexed_block,'last_indexed_hash':c.last_indexed_hash,'updated_at':c.updated_at} for c in q.all()]
@app.post('/v1/billing/checkout/{case_id}')
def checkout(case_id:str,db:Session=Depends(get_db),user:User=Depends(current_user)):
 try: cid=uuid.UUID(case_id)
 except ValueError: raise HTTPException(400,'Invalid case id.')
 case=db.query(RecoveryCase).filter_by(id=cid,user_id=user.id).first()
 if not case: raise HTTPException(404,'Case not found.')
 if db.query(PaidReport).filter_by(recovery_case_id=cid,user_id=user.id).first(): return {'already_paid':True}
 cfg=settings()
 if not cfg.stripe_secret_key: raise HTTPException(503,'Payments are not configured. Please contact support.')
 import stripe
 stripe.api_key=cfg.stripe_secret_key
 amount_cents=cfg.report_price_cents; currency='usd'
 try:
  if cfg.stripe_price_report_id:
   price=stripe.Price.retrieve(cfg.stripe_price_report_id)
   if price.get('type')!='one_time' or price.get('unit_amount') is None: raise ValueError('Report Stripe price must be a fixed one-time price.')
   amount_cents=int(price['unit_amount']); currency=price.get('currency','usd')
  session=stripe.checkout.Session.create(mode='payment',payment_method_types=['card'],
   line_items=[{'price':cfg.stripe_price_report_id,'quantity':1}] if cfg.stripe_price_report_id else
   [{'price_data':{'currency':currency,'unit_amount':amount_cents,'product_data':{'name':'RecoverScope Detailed Recovery Report','description':'Evidence-based report; no guarantee of recovery.'}},'quantity':1}],
   success_url=cfg.stripe_success_url+'?session_id={CHECKOUT_SESSION_ID}',cancel_url=cfg.stripe_cancel_url,
   client_reference_id=str(user.id),metadata={'user_id':str(user.id),'case_id':str(case.id)})
 except Exception as e: raise HTTPException(502,'Could not create Stripe checkout session. Check Stripe price configuration.')
 payment=Payment(user_id=user.id,recovery_case_id=cid,stripe_checkout_session_id=session.id,amount_cents=amount_cents,currency=currency,status='pending')
 db.add(payment); db.commit()
 return {'checkout_url':session.url,'session_id':session.id}
@app.post('/v1/billing/webhook')
async def stripe_webhook(request:Request,db:Session=Depends(get_db)):
 cfg=settings()
 if not cfg.stripe_webhook_secret: raise HTTPException(503,'Webhook not configured.')
 raw=await request.body(); sig=request.headers.get('stripe-signature','')
 import stripe
 try: event=stripe.Webhook.construct_event(raw,sig,cfg.stripe_webhook_secret)
 except Exception: raise HTTPException(400,'Invalid webhook signature.')
 if event['type']=='checkout.session.completed':
  obj=event['data']['object']
  if obj.get('payment_status')!='paid': return {'received':True}
  payment=db.query(Payment).filter_by(stripe_checkout_session_id=obj['id']).with_for_update().first()
  if payment and payment.status!='paid':
   uid=str(payment.user_id); cid=str(payment.recovery_case_id)
   if obj.get('metadata',{}).get('user_id')!=uid or obj.get('metadata',{}).get('case_id')!=cid or obj.get('client_reference_id')!=uid:
    raise HTTPException(400,'Checkout metadata mismatch.')
   if int(obj.get('amount_total') or -1)!=payment.amount_cents or str(obj.get('currency','')).lower()!=payment.currency.lower():
    raise HTTPException(400,'Checkout amount/currency mismatch.')
   payment.status='paid'; payment.paid_at=datetime.now(timezone.utc); payment.stripe_payment_intent_id=obj.get('payment_intent')
   case=db.query(RecoveryCase).filter_by(id=payment.recovery_case_id,user_id=payment.user_id).first()
   tx=db.query(Transaction).filter_by(id=case.tx_id).first() if case and case.tx_id else None
   evidence=db.query(Evidence).filter_by(recovery_case_id=case.id).all() if case else []
   report={'report_version':'1.0','generated_at':datetime.now(timezone.utc).isoformat(),'disclaimer':'This report is investigative information, not a guarantee of recovery, legal advice, or financial advice. Do not share seed phrases/private keys.','case':{'case_id':cid,'classification':case.classification,'confidence':float(case.confidence),'status':case.status,'claimant_address':case.claimant_address,'destination_address':case.destination_address,'expected_chain_id':case.expected_chain_id,'recovery_method':case.recovery_method,'next_action':case.next_action},'transaction':{'hash':tx.tx_hash if tx else None,'chain_id':tx.chain_id if tx else None,'block_number':tx.block_number if tx else None,'sender':tx.sender if tx else None,'recipient':tx.recipient if tx else None,'success':tx.success if tx else None},'evidence':[{'kind':e.kind,'statement':e.statement,'source':e.source,'confidence':float(e.confidence or 0)} for e in evidence],'recommended_steps':['Verify destination and chain in an independent block explorer.','Contact the destination wallet provider or custodian using its official support channel.','Never pay a recovery agent an upfront release fee or share a seed phrase.']}
   db.add(PaidReport(user_id=payment.user_id,recovery_case_id=payment.recovery_case_id,payment_id=payment.id,report_json=report))
   db.commit()
 return {'received':True}
@app.get('/v1/reports/{case_id}')
def get_report(case_id:str,db:Session=Depends(get_db),user:User=Depends(current_user)):
 try: cid=uuid.UUID(case_id)
 except ValueError: raise HTTPException(400,'Invalid case id.')
 report=db.query(PaidReport).filter_by(recovery_case_id=cid,user_id=user.id).first()
 if not report:
  case=db.query(RecoveryCase).filter_by(id=cid,user_id=user.id).first()
  if not case: raise HTTPException(404,'Case not found.')
  paid=db.query(Payment).filter_by(recovery_case_id=cid,user_id=user.id,status='paid').first()
  if paid: raise HTTPException(409,'Payment confirmed; report is being prepared. Refresh shortly.')
  raise HTTPException(402,'Purchase this report to unlock it.')
 return {'id':str(report.id),'case_id':str(cid),'created_at':report.created_at,'report':report.report_json}
