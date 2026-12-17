import os
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import DateTime, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.database import Base, engine, get_db

ALG = "HS256"
ph = PasswordHash.recommended()
oauth = OAuth2PasswordBearer(tokenUrl="/api/auth/token")


def jwt_secret() -> str:
    secret = os.getenv("JWT_SECRET", "")
    if len(secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="JWT_SECRET must be configured with at least 32 characters",
        )
    return secret


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(512))
    role: Mapped[str] = mapped_column(String(30), default="viewer")
    active: Mapped[bool] = mapped_column(default=True)


class AuditEvent(Base):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_email: Mapped[str] = mapped_column(String(255))
    action: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


Base.metadata.create_all(engine)
router = APIRouter(prefix="/api/auth", tags=["authentication"])


class UserIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    role: str = "viewer"


def audit(db: Session, user: str, action: str) -> None:
    db.add(AuditEvent(actor_email=user, action=action))
    db.commit()


def current(token: str = Depends(oauth), db: Session = Depends(get_db)) -> User:
    try:
        email = jwt.decode(token, jwt_secret(), algorithms=[ALG]).get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.scalar(select(User).where(User.email == email))
    if not user or not user.active:
        raise HTTPException(status_code=401, detail="Inactive user")
    return user


def roles(*allowed: str):
    def check(user: User = Depends(current)) -> User:
        if user.role not in allowed:
            raise HTTPException(status_code=403, detail="Insufficient role")
        return user
    return check


@router.post("/bootstrap")
def bootstrap(body: UserIn, db: Session = Depends(get_db)):
    if (
        os.getenv("ALLOW_BOOTSTRAP_ADMIN") != "true"
        or db.scalar(select(User.id)) is not None
        or body.role != "admin"
    ):
        raise HTTPException(status_code=403, detail="Bootstrap unavailable")
    user = User(
        email=body.email,
        password_hash=ph.hash(body.password),
        role="admin",
    )
    db.add(user)
    db.commit()
    audit(db, user.email, "bootstrap_admin")
    return {"created": True}


@router.post("/token")
def token(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username))
    if not user or not user.active or not ph.verify(form.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect credentials")
    encoded = jwt.encode(
        {
            "sub": user.email,
            "role": user.role,
            "exp": datetime.now(timezone.utc) + timedelta(hours=1),
        },
        jwt_secret(),
        algorithm=ALG,
    )
    audit(db, user.email, "login")
    return {"access_token": encoded, "token_type": "bearer"}


@router.get("/me")
def me(user: User = Depends(current)):
    return {"email": user.email, "role": user.role}


@router.post("/users")
def create_user(
    body: UserIn,
    admin: User = Depends(roles("admin")),
    db: Session = Depends(get_db),
):
    allowed_roles = {"admin", "local_clinician", "diaspora_mentor", "coordinator", "viewer"}
    if body.role not in allowed_roles:
        raise HTTPException(status_code=400, detail="Invalid role")
    if db.scalar(select(User).where(User.email == body.email)):
        raise HTTPException(status_code=409, detail="User exists")
    user = User(
        email=body.email,
        password_hash=ph.hash(body.password),
        role=body.role,
    )
    db.add(user)
    db.commit()
    audit(db, admin.email, "create_user")
    return {"created": True, "email": user.email, "role": user.role}
