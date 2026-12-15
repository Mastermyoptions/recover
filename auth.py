
import base64, hashlib, hmac, json, secrets, time
from datetime import datetime, timezone
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .config import settings
from .db import get_db
from .models import User

bearer=HTTPBearer(auto_error=False)
def hash_password(password:str)->str:
    if len(password)<12: raise HTTPException(400,"Password must be at least 12 characters.")
    salt=secrets.token_bytes(16)
    digest=hashlib.pbkdf2_hmac('sha256',password.encode(),salt,310000)
    return "pbkdf2_sha256$310000$"+base64.urlsafe_b64encode(salt).decode()+"$"+base64.urlsafe_b64encode(digest).decode()
def check_password(password:str,stored:str)->bool:
    try:
        _,rounds,salt,digest=stored.split('$')
        actual=hashlib.pbkdf2_hmac('sha256',password.encode(),base64.urlsafe_b64decode(salt),int(rounds))
        return hmac.compare_digest(base64.urlsafe_b64encode(actual).decode(),digest)
    except Exception: return False
def _b64(data:bytes)->str: return base64.urlsafe_b64encode(data).rstrip(b'=').decode()
def issue_token(user:User)->str:
    now=int(time.time()); head=_b64(json.dumps({'alg':'HS256','typ':'JWT'}).encode())
    body=_b64(json.dumps({'sub':str(user.id),'iat':now,'exp':now+settings().access_token_minutes*60}).encode())
    msg=f'{head}.{body}'.encode(); sig=_b64(hmac.new(settings().jwt_secret.encode(),msg,hashlib.sha256).digest())
    return f'{head}.{body}.{sig}'
def current_user(creds:HTTPAuthorizationCredentials|None=Depends(bearer),db:Session=Depends(get_db))->User:
    if not creds: raise HTTPException(401,'Sign in required',headers={'WWW-Authenticate':'Bearer'})
    try:
        h,p,s=creds.credentials.split('.'); expected=_b64(hmac.new(settings().jwt_secret.encode(),f'{h}.{p}'.encode(),hashlib.sha256).digest())
        if not hmac.compare_digest(expected,s): raise ValueError()
        payload=json.loads(base64.urlsafe_b64decode(p+'='*((4-len(p)%4)%4)))
        if payload['exp']<time.time(): raise ValueError()
        user=db.query(User).filter(User.id==payload['sub'],User.is_active.is_(True)).first()
        if not user: raise ValueError()
        return user
    except Exception: raise HTTPException(401,'Invalid or expired access token',headers={'WWW-Authenticate':'Bearer'})
def admin_guard(x_admin_key:str|None=None):
    # Use dependency function with Header in main.py to avoid accepting admin credentials in query params.
    if not settings().admin_api_key or not x_admin_key or not hmac.compare_digest(x_admin_key,settings().admin_api_key):
        raise HTTPException(403,'Admin access required')
