import json, re, secrets
from datetime import datetime, timezone
from html import escape
from fastapi import APIRouter, Depends, HTTPException, Request, Header
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from sqlalchemy import func
from sqlalchemy.orm import Session
from .db import get_db
from .models import MarketingLead, MarketingEvent
from .config import settings
import hmac

router = APIRouter()
GUIDES = {
 'sent-usdt-wrong-network': ('Sent USDT to the Wrong Network? What to Check First', 'A practical checklist for identifying the sending network, destination address and possible custodian support route.', ['Find the transaction hash in the sending wallet or exchange.','Identify the exact network used for the transfer.','Check the destination address and token contract on the relevant block explorer.','If the address belongs to an exchange or custodian, contact its official support team with the transaction hash.','If it is a self-custody address, confirm whether the wallet can display or access that network.'], 'usdt wrong network'),
 'crypto-sent-wrong-wallet': ('Crypto Sent to the Wrong Wallet: Investigation Steps', 'A mistaken destination does not automatically mean funds can be recovered. Start with verifiable on-chain facts.', ['Confirm the transaction status and destination address.','Determine whether the destination is controlled by you, a custodian, a smart contract or an unknown party.','Do not share a seed phrase or private key with anyone offering help.','If a custodian controls the address, use only its official support channel.','Preserve the transaction hash and all support correspondence.'], 'crypto sent wrong wallet'),
 'trace-ethereum-transaction': ('How to Trace an Ethereum Transaction', 'Use public blockchain data to understand where a transaction went and what happened on-chain.', ['Copy the transaction hash from your wallet.','Open a trusted Ethereum block explorer and paste the hash.','Review status, sender, recipient, block, gas and token transfer events.','Check whether the destination is a contract or externally owned account.','Do not share wallet secrets.'], 'trace ethereum transaction'),
 'reverse-crypto-transaction': ('Can You Reverse a Cryptocurrency Transaction?', 'Most confirmed blockchain transfers cannot be reversed by a central authority. Some receiving custodians may have support procedures.', ['Check whether the transaction is pending or confirmed.','If pending, consult the sending wallet or exchange documentation.','If confirmed, identify the receiving address owner if possible.','Contact an exchange or custodian through its official website.','Treat any guaranteed-recovery or upfront-release-fee offer as a warning sign.'], 'reverse crypto transaction'),
 'find-crypto-transaction-hash': ('How to Find a Crypto Transaction Hash', 'A transaction hash (also called a transaction ID) lets you inspect a transfer on a blockchain explorer.', ['Open the wallet or exchange used to send the funds.','Open transaction history and select the transfer.','Look for Transaction ID, TxID or Hash.','Copy the full identifier and confirm the network.','Never confuse a transaction hash with a password, seed phrase or private key.'], 'find crypto transaction hash'),
 'missing-crypto-transfer': ('How to Investigate a Missing Crypto Transfer', 'A missing balance can result from network selection, token display settings, confirmations or a failed transaction.', ['Check the transaction status on the correct network.','Confirm the receiving address character by character.','Check whether the token needs to be added to the wallet display.','Review confirmations and any exchange deposit requirements.','If the destination is a custodian, provide its official support team with the hash.'], 'missing crypto transfer'),
 'bnb-sent-to-ethereum-address': ('BNB Sent to an Ethereum-Format Address: What It Means', 'An address format alone does not identify which network processed a transfer. Verify the chain before taking action.', ['Find the transaction in the sending app.','Confirm whether the transfer used BNB Smart Chain or another network.','Inspect the transaction on the matching block explorer.','Determine whether the receiving address is controlled by your wallet or a custodian.','Ask the custodian or wallet provider about supported network access.'], 'bnb wrong network'),
 'tokens-sent-to-smart-contract': ('Tokens Sent to a Smart Contract: What to Investigate', 'Tokens sent to a contract may be recoverable only if the contract or its operators provide a supported method.', ['Inspect the destination address and contract verification status.','Review the transaction input and token transfer events.','Read the contract documentation and verified source code where available.','Identify the project or operator using independently verified channels.','Never pay a stranger to unlock tokens or share wallet credentials.'], 'tokens sent to smart contract'),
 'mistaken-crypto-transfer-checklist': ('Mistaken Crypto Transfer: A Safe Action Checklist', 'The first priority is to preserve evidence and avoid making a second costly mistake.', ['Stop sending additional funds to the same destination.','Save the transaction hash, network, amount and timestamp.','Identify whether the destination is a wallet, exchange or contract.','Use official support channels only.','Avoid recovery agents who promise certainty, demand seed phrases or request upfront release fees.'], 'mistaken crypto transfer'),
 'failed-crypto-transfer': ('How to Investigate a Failed Crypto Transfer', 'A failed transaction can still consume a network fee, but usually does not transfer the intended token value.', ['Check the transaction receipt on the correct chain.','Confirm the execution status and revert reason if available.','Review wallet activity and token balances after the transaction.','If sent through an exchange, check its deposit/withdrawal history.','Keep the transaction hash for support or further investigation.'], 'failed crypto transfer'),
}
SOCIAL_CONTENT = [
 {'channel':'TikTok / Reels / Shorts','hook':'Sent USDT to the wrong network? Start here.','script':'First, find the transaction hash. Next, confirm the network that actually processed it. Then identify whether the destination is your wallet or a custodian. Do not share your seed phrase with anyone. RecoverScope helps organize the on-chain evidence. Start with a free diagnosis at RecoverScope.com.','cta':'Try the free transaction diagnosis.'},
 {'channel':'TikTok / Reels / Shorts','hook':'Can a crypto transaction be reversed?','script':'Most confirmed blockchain transfers cannot simply be reversed. But the receiving address may belong to an exchange or wallet provider with a support process. Verify the facts before paying anyone who promises recovery.','cta':'Learn the next steps at RecoverScope.com.'},
 {'channel':'LinkedIn / X','hook':'A transaction hash is the starting point—not a recovery guarantee.','script':'When a transfer goes wrong, preserve the transaction hash, identify the exact network, inspect the destination and contact any custodian through official support. Evidence first. No seed phrases. No guaranteed outcomes.','cta':'RecoverScope.com'},
 {'channel':'Reddit educational reply','hook':'What information should I collect after a mistaken transfer?','script':'Collect the transaction hash, sending network, destination address, timestamp and any exchange ticket number. Do not post private account information, seed phrases or keys. Whether anything can be done depends heavily on who controls the receiving address.','cta':'Share a tool link only when community rules allow.'},
 {'channel':'TikTok / Reels / Shorts','hook':'Three crypto recovery scam warning signs','script':'One: guaranteed recovery. Two: an upfront release or unlock fee. Three: someone asking for your seed phrase or private key. Stop and verify support channels independently.','cta':'RecoverScope provides evidence-based investigation, not guaranteed recovery.'},
 {'channel':'YouTube','hook':'How to read an Ethereum transaction hash','script':'Show viewers where to find a transaction hash, how to select the correct network, and how to inspect status, sender, recipient and token transfer events using a public block explorer.','cta':'Link to the free RecoverScope diagnosis.'},
 {'channel':'TikTok / Reels / Shorts','hook':'Your wallet says the transfer is missing. Now what?','script':'Check the network first. Then verify the transaction status and destination. Sometimes the token is on-chain but not displayed in the wallet. Use the transaction hash to investigate before sending again.','cta':'Start with a free diagnosis.'},
 {'channel':'X / LinkedIn','hook':'Not every wrong-network transfer has the same recovery path.','script':'A self-custody wallet, exchange deposit address and smart contract are three very different situations. Identify who controls the destination before choosing your next step.','cta':'Investigate with RecoverScope.'},
]

@router.post('/v1/marketing/events')
def marketing_event(payload: dict, request: Request, db: Session = Depends(get_db)):
    allowed = {'page_view','guide_view','scan_cta_click','signup_started','scan_completed','referral_visit'}
    event = str(payload.get('event_type',''))[:40]
    if event not in allowed: raise HTTPException(400, 'Unsupported analytics event.')
    def clean(key, limit):
        value = payload.get(key)
        return str(value)[:limit] if value is not None and str(value).strip() else None
    db.add(MarketingEvent(event_type=event, path=clean('path',500), source=clean('source',120), medium=clean('medium',120), campaign=clean('campaign',160), referral_code=clean('referral_code',24), visitor_id=clean('visitor_id',64)))
    db.commit()
    return {'recorded': True}

@router.post('/v1/marketing/subscribe')
def marketing_subscribe(payload: dict, db: Session = Depends(get_db)):
    email = str(payload.get('email','')).strip().lower()
    if not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+', email) or len(email) > 320: raise HTTPException(400, 'Enter a valid email address.')
    if payload.get('consent') is not True: raise HTTPException(400, 'Please confirm email updates consent.')
    source = str(payload.get('source','website'))[:120]
    lead = db.query(MarketingLead).filter(func.lower(MarketingLead.email) == email).first()
    if lead:
        lead.consent = True; lead.source = source
    else:
        code = secrets.token_urlsafe(7).replace('-','').replace('_','')[:12].upper()
        lead = MarketingLead(email=email, consent=True, source=source, referral_code=code); db.add(lead)
    db.commit(); db.refresh(lead)
    return {'subscribed':True,'referral_code':lead.referral_code,'referral_url':f'https://recoverscope.com/?ref={lead.referral_code}'}

@router.get('/v1/marketing/content')
def marketing_content():
    return {'social_posts':SOCIAL_CONTENT,'seo_guides':[{'slug':s,'title':d[0],'description':d[1],'keyword':d[3]} for s,d in GUIDES.items()]}

@router.get('/v1/marketing/admin/overview')
def marketing_overview(x_admin_api_key: str | None = Header(default=None), db: Session = Depends(get_db)):
    key = settings().admin_api_key
    if not key or key.startswith('REPLACE_') or not x_admin_api_key or not hmac.compare_digest(key, x_admin_api_key):
        raise HTTPException(403, 'Admin access required.')
    since = datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0)
    totals = {r[0]:r[1] for r in db.query(MarketingEvent.event_type,func.count(MarketingEvent.id)).filter(MarketingEvent.created_at>=since).group_by(MarketingEvent.event_type).all()}
    sources = [{'source':r[0] or 'direct','events':r[1]} for r in db.query(MarketingEvent.source,func.count(MarketingEvent.id)).filter(MarketingEvent.created_at>=since).group_by(MarketingEvent.source).order_by(func.count(MarketingEvent.id).desc()).limit(10).all()]
    return {'today':totals,'total_subscribers':db.query(func.count(MarketingLead.id)).filter(MarketingLead.consent.is_(True)).scalar() or 0,'top_sources_today':sources,'guides_published':len(GUIDES),'social_posts_ready':len(SOCIAL_CONTENT)}

@router.get('/guides/{slug}', include_in_schema=False)
def seo_guide(slug: str):
    data = GUIDES.get(slug)
    if not data: raise HTTPException(404,'Guide not found.')
    title, description, steps, keyword = data
    items = ''.join(f'<li>{escape(step)}</li>' for step in steps)
    canonical = f'https://recoverscope.com/guides/{escape(slug)}'
    structured = json.dumps({'@context':'https://schema.org','@type':'Article','headline':title,'description':description,'mainEntityOfPage':canonical,'publisher':{'@type':'Organization','name':'RecoverScope'}})
    html = '''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'''+escape(title)+''' | RecoverScope</title><meta name="description" content="'''+escape(description)+'''"><link rel="canonical" href="'''+canonical+'''"><meta property="og:title" content="'''+escape(title)+'''"><meta property="og:description" content="'''+escape(description)+'''"><meta property="og:type" content="article"><script type="application/ld+json">'''+structured+'''</script><style>body{font:17px/1.7 system-ui;max-width:820px;margin:40px auto;padding:0 22px;color:#172235}a{color:#087f63}h1{line-height:1.15}.note{background:#f1f6f7;padding:16px;border-radius:10px}.cta{display:inline-block;background:#087f63;color:white;padding:12px 18px;border-radius:8px;text-decoration:none}footer{margin-top:50px;color:#536174;font-size:14px}</style></head><body><p><a href="/">RecoverScope</a> / Guides</p><main><h1>'''+escape(title)+'''</h1><p>'''+escape(description)+'''</p><h2>What to check</h2><ol>'''+items+'''</ol><div class="note"><b>Important:</b> Confirmed blockchain transfers are often irreversible. These steps help you investigate; they do not guarantee recovery. Never share seed phrases or private keys, and beware of upfront-fee recovery offers.</div><h2>Need help organizing the evidence?</h2><p>RecoverScope provides an evidence-based transaction diagnosis and practical next steps for supported networks.</p><a class="cta" href="/#analyze">Start a free diagnosis</a></main><script>fetch('/v1/marketing/events',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({event_type:'guide_view',path:location.pathname,source:new URLSearchParams(location.search).get('utm_source')||'organic'})}).catch(()=>{});</script><footer>Educational information only. RecoverScope is not a custodian, law firm or recovery guarantee.</footer></body></html>'''
    return HTMLResponse(html)

@router.get('/robots.txt', include_in_schema=False)
def robots():
    return PlainTextResponse('User-agent: *\nAllow: /\nSitemap: https://recoverscope.com/sitemap.xml\n')

@router.get('/sitemap.xml', include_in_schema=False)
def sitemap():
    urls = ['https://recoverscope.com/'] + [f'https://recoverscope.com/guides/{slug}' for slug in GUIDES]
    xml = '<?xml version="1.0" encoding="UTF-8"?>' + '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{u}</loc></url>' for u in urls) + '</urlset>'
    return Response(xml, media_type='application/xml')

@router.post('/v1/marketing/unsubscribe/{referral_code}')
def marketing_unsubscribe(referral_code: str, db: Session = Depends(get_db)):
    lead = db.query(MarketingLead).filter_by(referral_code=referral_code.upper()).first()
    if lead:
        lead.consent = False
        db.commit()
    return {'unsubscribed': True}
