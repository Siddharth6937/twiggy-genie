from datetime import datetime,timedelta,timezone
from jose import jwt,JWTError
from passlib.context import CryptContext
from fastapi import Depends,HTTPException
from fastapi.security import HTTPBearer,HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .database import get_db
from .models import User
from .config import settings
pwd=CryptContext(schemes=["bcrypt"],deprecated="auto")
bearer=HTTPBearer(auto_error=False)
def hash_password(s): return pwd.hash(s)
def verify_password(s,h): return pwd.verify(s,h)
def make_token(uid): return jwt.encode({"sub":str(uid),"exp":datetime.now(timezone.utc)+timedelta(days=1)},settings.jwt_secret,algorithm="HS256")
def current_user(c:HTTPAuthorizationCredentials=Depends(bearer),db:Session=Depends(get_db)):
    if not c: raise HTTPException(401,"Bearer token required")
    try: uid=int(jwt.decode(c.credentials,settings.jwt_secret,algorithms=["HS256"])["sub"])
    except (JWTError,ValueError,KeyError): raise HTTPException(401,"Invalid token")
    u=db.get(User,uid)
    if not u: raise HTTPException(401,"User not found")
    return u
