from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, DateTime, Integer, JSON, String, select
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.database import Base, engine, get_db
from app.matching import rank_mentors
from app.security import User, audit, current, roles, router as auth_router

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
app = FastAPI(title="CareBridge Commons", version="0.4.0",
              description="Non-clinical cross-border peer-learning prototype.")


class MentorProfile(Base):
    __tablename__ = "mentor_profiles"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(120))
    specialty: Mapped[str] = mapped_column(String(120), index=True)
    languages: Mapped[list] = mapped_column(JSON, default=list)
    professional_region: Mapped[str | None] = mapped_column(String(120), nullable=True)
    short_bio: Mapped[str | None] = mapped_column(String(500), nullable=True)
    opt_in: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    availability: Mapped[str] = mapped_column(String(20), default="unavailable", index=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class MentorshipRequest(Base):
    __tablename__ = "mentorship_requests"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_email: Mapped[str] = mapped_column(String(255), index=True)
    institution: Mapped[str] = mapped_column(String(160))
    country: Mapped[str] = mapped_column(String(80))
    title: Mapped[str] = mapped_column(String(160))
    specialty: Mapped[str] = mapped_column(String(120), index=True)
    languages: Mapped[list] = mapped_column(JSON, default=list)
    goals: Mapped[str] = mapped_column(String(1200))
    duration_weeks: Mapped[int] = mapped_column(Integer, default=8)
    status: Mapped[str] = mapped_column(String(20), default="open", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class MentorInvitation(Base):
    __tablename__ = "mentor_invitations"
    id: Mapped[int] = mapped_column(primary_key=True)
    mentorship_request_id: Mapped[int] = mapped_column(Integer, index=True)
    mentor_profile_id: Mapped[int] = mapped_column(Integer, index=True)
    created_by: Mapped[str] = mapped_column(String(255), index=True)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


Base.metadata.create_all(engine)
app.include_router(auth_router)
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")


class MentorProfileIn(BaseModel):
    display_name: str = Field(min_length=2, max_length=120)
    specialty: str = Field(min_length=2, max_length=120)
    languages: list[str] = Field(min_length=1, max_length=10)
    professional_region: str | None = Field(default=None, max_length=120)
    short_bio: str | None = Field(default=None, max_length=500)
    opt_in: bool = False
    availability: Literal["available", "unavailable", "paused"] = "unavailable"


class MatchRequest(BaseModel):
    specialty: str = Field(min_length=2, max_length=120)
    languages: list[str] = Field(default_factory=list, max_length=10)
    limit: int = Field(default=10, ge=1, le=50)


class MentorshipRequestIn(BaseModel):
    institution: str = Field(min_length=2, max_length=160)
    country: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=5, max_length=160)
    specialty: str = Field(min_length=2, max_length=120)
    languages: list[str] = Field(min_length=1, max_length=10)
    goals: str = Field(min_length=20, max_length=1200)
    duration_weeks: int = Field(default=8, ge=1, le=52)


class MentorshipRequestStatusIn(BaseModel):
    status: Literal["open", "under_review", "closed"]



class MentorInvitationIn(BaseModel):
    mentor_profile_id: int = Field(gt=0)


class MentorInvitationStatusIn(BaseModel):
    status: Literal["accepted", "declined", "cancelled"]


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    return {"status": "ok", "purpose": "peer-learning prototype", "clinical_decisions": False}


@app.get("/api/overview")
def overview():
    path = DATA / "synthetic" / "case_requests.csv"
    if not path.exists():
        return {"synthetic_cases": 0, "message": "Run scripts/generate_synthetic.py"}
    data = pd.read_csv(path)
    return {"synthetic_cases": len(data), "countries": sorted(data.country.unique().tolist()),
            "specialties": sorted(data.specialty.unique().tolist()), "synthetic_only": True}


@app.get("/api/open-indicators")
def indicators():
    path = DATA / "open" / "world_bank_health_indicators.csv"
    if not path.exists():
        return {"records": 0, "message": "Run scripts/fetch_open_indicators.py"}
    data = pd.read_csv(path)
    return {"records": len(data), "columns": data.columns.tolist(),
            "source": "World Bank API", "patient_data": False}


@app.post("/api/mentorship-requests")
def create_mentorship_request(body: MentorshipRequestIn,
        user: User = Depends(roles("admin", "coordinator", "local_clinician")),
        db: Session = Depends(get_db)):
    request = MentorshipRequest(owner_email=user.email, **body.model_dump())
    db.add(request)
    db.commit()
    db.refresh(request)
    audit(db, user.email, "mentorship_request_created")
    return {"id": request.id, "status": request.status, "created": True}


@app.get("/api/mentorship-requests")
def list_mentorship_requests(user: User = Depends(roles("admin", "coordinator", "local_clinician")),
                             db: Session = Depends(get_db)):
    query = select(MentorshipRequest)
    if user.role != "admin":
        query = query.where(MentorshipRequest.owner_email == user.email)
    rows = db.scalars(query.order_by(MentorshipRequest.updated_at.desc())).all()
    return {"requests": [{
        "id": r.id, "institution": r.institution, "country": r.country,
        "title": r.title, "specialty": r.specialty, "languages": r.languages,
        "goals": r.goals, "duration_weeks": r.duration_weeks,
        "status": r.status, "created_at": r.created_at.isoformat()
    } for r in rows], "count": len(rows)}


@app.patch("/api/mentorship-requests/{request_id}")
def update_mentorship_request(request_id: int, body: MentorshipRequestStatusIn,
        user: User = Depends(roles("admin", "coordinator", "local_clinician")),
        db: Session = Depends(get_db)):
    request = db.get(MentorshipRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Mentorship request not found")
    if user.role != "admin" and request.owner_email != user.email:
        raise HTTPException(status_code=404, detail="Mentorship request not found")
    if request.status == "closed" and body.status != "closed":
        raise HTTPException(status_code=409, detail="Closed requests are terminal; create a new request")
    if request.status == body.status:
        return {"id": request.id, "status": request.status}
    request.status = body.status
    request.updated_at = datetime.now(timezone.utc)
    db.commit()
    audit(db, user.email, "mentorship_request_status_updated")
    return {"id": request.id, "status": request.status}


@app.post("/api/mentorship-requests/{request_id}/invitations")
def invite_mentor(request_id: int, body: MentorInvitationIn,
        user: User = Depends(roles("admin", "coordinator", "local_clinician")),
        db: Session = Depends(get_db)):
    request = db.get(MentorshipRequest, request_id)
    if request is None or (user.role != "admin" and request.owner_email != user.email):
        raise HTTPException(status_code=404, detail="Mentorship request not found")
    if request.status == "closed":
        raise HTTPException(status_code=409, detail="Cannot invite mentors to a closed request")
    mentor = db.get(MentorProfile, body.mentor_profile_id)
    if mentor is None or not mentor.opt_in or mentor.availability != "available":
        raise HTTPException(status_code=409, detail="Mentor is not eligible for invitation")
    existing = db.scalar(select(MentorInvitation).where(
        MentorInvitation.mentorship_request_id == request_id,
        MentorInvitation.mentor_profile_id == mentor.id,
        MentorInvitation.status == "pending"))
    if existing is not None:
        raise HTTPException(status_code=409, detail="A pending invitation already exists")
    invitation = MentorInvitation(mentorship_request_id=request_id,
        mentor_profile_id=mentor.id, created_by=user.email)
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    audit(db, user.email, "mentor_invitation_created")
    return {"id": invitation.id, "status": invitation.status}


@app.get("/api/mentor-invitations")
def list_mentor_invitations(
        user: User = Depends(roles("admin", "coordinator", "local_clinician", "diaspora_mentor")),
        db: Session = Depends(get_db)):
    query = select(MentorInvitation)
    if user.role == "diaspora_mentor":
        profile = db.scalar(select(MentorProfile).where(MentorProfile.owner_email == user.email))
        if profile is None:
            return {"invitations": [], "count": 0}
        query = query.where(MentorInvitation.mentor_profile_id == profile.id)
    elif user.role != "admin":
        query = query.where(MentorInvitation.created_by == user.email)
    rows = db.scalars(query.order_by(MentorInvitation.created_at.desc())).all()
    return {"invitations": [{
        "id": item.id, "mentorship_request_id": item.mentorship_request_id,
        "mentor_profile_id": item.mentor_profile_id, "status": item.status,
        "created_at": item.created_at.isoformat()
    } for item in rows], "count": len(rows)}


@app.patch("/api/mentor-invitations/{invitation_id}")
def respond_to_mentor_invitation(invitation_id: int, body: MentorInvitationStatusIn,
        user: User = Depends(roles("admin", "coordinator", "local_clinician", "diaspora_mentor")),
        db: Session = Depends(get_db)):
    invitation = db.get(MentorInvitation, invitation_id)
    if invitation is None:
        raise HTTPException(status_code=404, detail="Invitation not found")
    if user.role == "diaspora_mentor":
        profile = db.scalar(select(MentorProfile).where(MentorProfile.owner_email == user.email))
        if profile is None or profile.id != invitation.mentor_profile_id:
            raise HTTPException(status_code=404, detail="Invitation not found")
        if body.status == "cancelled":
            raise HTTPException(status_code=403, detail="Mentors may accept or decline invitations only")
        if body.status == "accepted":
            if not profile.opt_in or profile.availability != "available":
                raise HTTPException(status_code=409, detail="Mentor consent or availability has changed")
            request = db.get(MentorshipRequest, invitation.mentorship_request_id)
            if request is None or request.status == "closed":
                raise HTTPException(status_code=409, detail="The mentorship request is no longer open")
    elif user.role != "admin":
        if invitation.created_by != user.email:
            raise HTTPException(status_code=404, detail="Invitation not found")
        if body.status != "cancelled":
            raise HTTPException(status_code=403, detail="Only the invited mentor may accept or decline")
    if invitation.status != "pending":
        raise HTTPException(status_code=409, detail="Invitation is no longer pending")
    invitation.status = body.status
    invitation.updated_at = datetime.now(timezone.utc)
    db.commit()
    audit(db, user.email, "mentor_invitation_status_updated")
    return {"id": invitation.id, "status": invitation.status}


@app.put("/api/mentors/me")
def upsert_my_mentor_profile(body: MentorProfileIn,
        user: User = Depends(roles("admin", "diaspora_mentor")),
        db: Session = Depends(get_db)):
    """Create/update only the authenticated mentor's own profile and consent state."""
    profile = db.scalar(select(MentorProfile).where(MentorProfile.owner_email == user.email))
    values = body.model_dump()
    if profile is None:
        profile = MentorProfile(owner_email=user.email, **values)
        db.add(profile)
        action = "mentor_profile_created"
    else:
        for key, value in values.items():
            setattr(profile, key, value)
        profile.updated_at = datetime.now(timezone.utc)
        action = "mentor_profile_updated"
    db.commit()
    db.refresh(profile)
    audit(db, user.email, action)
    return {"profile_id": profile.id, "opt_in": profile.opt_in,
            "availability": profile.availability,
            "discoverable": profile.opt_in and profile.availability == "available"}


@app.get("/api/mentors/me")
def get_my_mentor_profile(user: User = Depends(roles("admin", "diaspora_mentor")),
                          db: Session = Depends(get_db)):
    profile = db.scalar(select(MentorProfile).where(MentorProfile.owner_email == user.email))
    if profile is None:
        raise HTTPException(status_code=404, detail="Mentor profile not found")
    return {"display_name": profile.display_name, "specialty": profile.specialty,
            "languages": profile.languages, "professional_region": profile.professional_region,
            "short_bio": profile.short_bio, "opt_in": profile.opt_in,
            "availability": profile.availability}


@app.get("/api/mentors/eligible")
def eligible_mentors(_user: User = Depends(current), db: Session = Depends(get_db)):
    profiles = db.scalars(select(MentorProfile).where(
        MentorProfile.opt_in.is_(True), MentorProfile.availability == "available"
    ).order_by(MentorProfile.specialty, MentorProfile.display_name)).all()
    return {"mentors": [{"id": str(p.id), "display_name": p.display_name,
            "specialty": p.specialty, "languages": p.languages,
            "professional_region": p.professional_region} for p in profiles],
            "count": len(profiles), "clinical_triage": False}


@app.post("/api/match")
def match_mentors_endpoint(request: MatchRequest,
        user: User = Depends(roles("admin", "coordinator", "local_clinician")),
        db: Session = Depends(get_db)):
    profiles = db.scalars(select(MentorProfile).where(
        MentorProfile.opt_in.is_(True), MentorProfile.availability == "available"
    )).all()
    mentors = [{"id": str(p.id), "specialty": p.specialty, "languages": p.languages or [],
                "opt_in": p.opt_in, "availability": p.availability} for p in profiles]
    matches = rank_mentors({"specialty": request.specialty, "languages": request.languages},
                           mentors, limit=request.limit)
    audit(db, user.email, "mentor_match_requested")
    return {"matches": matches, "requires_local_approval": True, "clinical_triage": False,
            "notice": "Peer-learning suggestions only; no care assignment or clinical decisions."}
