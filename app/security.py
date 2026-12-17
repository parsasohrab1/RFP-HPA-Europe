import os
from datetime import datetime,timedelta,timezone
from fastapi import APIRouter,Depends,HTTPException
from fastapi.security import OAuth2PasswordBearer,OAuth2PasswordRequestForm
from jose import jwt,JWTError
from pwdlib import PasswordHash
from pydantic import BaseModel,EmailStr
from sqlalchemy import String,DateTime,select
from sqlalchemy.orm import Mapped,mapped_column,Session
from app.database import Base,engine,get_db
SECRET=os.getenv("JWT_SECRET","LOCAL-ONLY-CHANGE-ME");ALG="HS256";ph=PasswordHash.recommended();oauth=OAuth2PasswordBearer(tokenUrl="/api/auth/token")
class User(Base):
 __tablename__="users";id:Mapped[int]=mapped_column(primary_key=True);email:Mapped[str]=mapped_column(String(255),unique=True,index=True);password_hash:Mapped[str]=mapped_column(String(512));role:Mapped[str]=mapped_column(String(30),default="viewer");active:Mapped[bool]=mapped_column(default=True)
class AuditEvent(Base):
 __tablename__="audit_events";id:Mapped[int]=mapped_column(primary_key=True);actor_email:Mapped[str]=mapped_column(String(255));action:Mapped[str]=mapped_column(String(100));created_at:Mapped[datetime]=mapped_column(DateTime(timezone=True),default=lambda:datetime.now(timezone.utc))
Base.metadata.create_all(engine);router=APIRouter(prefix="/api/auth",tags=["authentication"])
class UserIn(BaseModel):email:EmailStr;password:str;role:str="viewer"
def audit(db,user,action):db.add(AuditEvent(actor_email=user,action=action));db.commit()
def current(token:str=Depends(oauth),db:Session=Depends(get_db)):
 try:email=jwt.decode(token,SECRET,algorithms=[ALG]).get("sub")
 except JWTError:raise HTTPException(401,"Invalid token")
 u=db.scalar(select(User).where(User.email==email))
 if not u or not u.active:raise HTTPException(401,"Inactive user")
 return u
def roles(*allowed):
 def check(u:User=Depends(current)):
  if u.role not in allowed:raise HTTPException(403,"Insufficient role")
  return u
 return check
@router.post("/bootstrap")
def bootstrap(b:UserIn,db:Session=Depends(get_db)):
 if os.getenv("ALLOW_BOOTSTRAP_ADMIN")!="true" or db.scalar(select(User.id)) is not None or b.role!="admin":raise HTTPException(403,"Bootstrap unavailable")
 u=User(email=b.email,password_hash=ph.hash(b.password),role="admin");db.add(u);db.commit();audit(db,u.email,"bootstrap_admin");return {"created":True}
@router.post("/token")
def token(f:OAuth2PasswordRequestForm=Depends(),db:Session=Depends(get_db)):
 u=db.scalar(select(User).where(User.email==f.username))
 if not u or not u.active or not ph.verify(f.password,u.password_hash):raise HTTPException(401,"Incorrect credentials")
 t=jwt.encode({"sub":u.email,"role":u.role,"exp":datetime.now(timezone.utc)+timedelta(hours=1)},SECRET,algorithm=ALG);audit(db,u.email,"login");return {"access_token":t,"token_type":"bearer"}
@router.get("/me")
def me(u:User=Depends(current)):return {"email":u.email,"role":u.role}
@router.post("/users")
def create_user(b:UserIn,admin:User=Depends(roles("admin")),db:Session=Depends(get_db)):
 if b.role not in {"admin","local_clinician","diaspora_mentor","coordinator","viewer"}:raise HTTPException(400,"Invalid role")
 if db.scalar(select(User).where(User.email==b.email)):raise HTTPException(409,"User exists")
 u=User(email=b.email,password_hash=ph.hash(b.password),role=b.role);db.add(u);db.commit();audit(db,admin.email,"create_user");return {"created":True,"email":u.email,"role":u.role}
