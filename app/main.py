from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import Boolean, DateTime, Integer, JSON, String, func, select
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


class MentorshipSession(Base):
    __tablename__ = "mentorship_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    invitation_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    mentorship_request_id: Mapped[int] = mapped_column(Integer, index=True)
    mentor_profile_id: Mapped[int] = mapped_column(Integer, index=True)
    created_by: Mapped[str] = mapped_column(String(255), index=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=60)
    agenda: Mapped[str] = mapped_column(String(1200))
    meeting_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="planned", index=True)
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


class MentorshipSessionIn(BaseModel):
    scheduled_at: datetime
    duration_minutes: int = Field(default=60, ge=15, le=240)
    agenda: str = Field(min_length=10, max_length=1200)
    meeting_url: str | None = Field(default=None, max_length=500)


class MentorshipSessionStatusIn(BaseModel):
    status: Literal["completed", "cancelled"]


@app.get("/", response_class=HTMLResponse)
def home():
    return (ROOT / "static" / "index.html").read_text(encoding="utf-8")


@app.get("/api/health")
def health():
    return {"status": "ok", "purpose": "peer-learning prototype", "clinical_decisions": False}


@app.get("/api/metrics/summary")
def metrics_summary(
        user: User = Depends(roles("admin", "coordinator", "local_clinician")),
        db: Session = Depends(get_db)):
    """Return aggregate peer-learning workflow counts without exposing participant data."""
    request_scope = [] if user.role == "admin" else [MentorshipRequest.owner_email == user.email]
    invitation_scope = [] if user.role == "admin" else [MentorInvitation.created_by == user.email]
    session_scope = [] if user.role == "admin" else [MentorshipSession.created_by == user.email]

    def count(model, *conditions):
        statement = select(func.count()).select_from(model)
        if conditions:
            statement = statement.where(*conditions)
        return int(db.scalar(statement) or 0)

    return {
        "scope": "all" if user.role == "admin" else "own_workspace",
        "requests": {
            "total": count(MentorshipRequest, *request_scope),
            "open": count(MentorshipRequest, *request_scope, MentorshipRequest.status == "open"),
            "under_review": count(MentorshipRequest, *request_scope, MentorshipRequest.status == "under_review"),
            "closed": count(MentorshipRequest, *request_scope, MentorshipRequest.status == "closed"),
        },
        "invitations": {
            "total": count(MentorInvitation, *invitation_scope),
            "pending": count(MentorInvitation, *invitation_scope, MentorInvitation.status == "pending"),
            "accepted": count(MentorInvitation, *invitation_scope, MentorInvitation.status == "accepted"),
            "declined": count(MentorInvitation, *invitation_scope, MentorInvitation.status == "declined"),
            "cancelled": count(MentorInvitation, *invitation_scope, MentorInvitation.status == "cancelled"),
        },
        "sessions": {
            "total": count(MentorshipSession, *session_scope),
            "planned": count(MentorshipSession, *session_scope, MentorshipSession.status == "planned"),
            "completed": count(MentorshipSession, *session_scope, MentorshipSession.status == "completed"),
            "cancelled": count(MentorshipSession, *session_scope, MentorshipSession.status == "cancelled"),
        },
        "contains_patient_data": False,
        "clinical_outcomes_measured": False,
    }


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


def _session_time_iso(value: datetime) -> str:
    """Serialize database datetimes consistently as timezone-aware UTC."""
    if value.tzinfo is None or value.utcoffset() is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.isoformat()


@app.post("/api/mentor-invitations/{invitation_id}/sessions")
def create_mentorship_session(invitation_id: int, body: MentorshipSessionIn,
        user: User = Depends(roles("admin", "coordinator", "local_clinician")),
        db: Session = Depends(get_db)):
    invitation = db.get(MentorInvitation, invitation_id)
    if invitation is None:
        raise HTTPException(status_code=404, detail="Invitation not found")
    request = db.get(MentorshipRequest, invitation.mentorship_request_id)
    if request is None or (user.role != "admin" and request.owner_email != user.email):
        raise HTTPException(status_code=404, detail="Invitation not found")
    if invitation.status != "accepted":
        raise HTTPException(status_code=409, detail="A session requires an accepted mentor invitation")
    if request.status == "closed":
        raise HTTPException(status_code=409, detail="Cannot schedule a session for a closed request")
    if db.scalar(select(MentorshipSession).where(MentorshipSession.invitation_id == invitation.id)):
        raise HTTPException(status_code=409, detail="A session already exists for this invitation")
    if body.scheduled_at.tzinfo is None or body.scheduled_at.utcoffset() is None:
        raise HTTPException(status_code=422, detail="scheduled_at must include a timezone offset")
    meeting_url = body.meeting_url.strip() if body.meeting_url else None
    if meeting_url:
        parsed_url = urlsplit(meeting_url)
        if (parsed_url.scheme != "https" or not parsed_url.hostname
                or parsed_url.username is not None or parsed_url.password is not None):
            raise HTTPException(status_code=422, detail="meeting_url must be a valid HTTPS URL")
    session = MentorshipSession(
        invitation_id=invitation.id,
        mentorship_request_id=request.id,
        mentor_profile_id=invitation.mentor_profile_id,
        created_by=user.email,
        scheduled_at=body.scheduled_at.astimezone(timezone.utc),
        duration_minutes=body.duration_minutes,
        agenda=body.agenda,
        meeting_url=meeting_url,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    audit(db, user.email, "mentorship_session_scheduled")
    return {"id": session.id, "status": session.status,
            "scheduled_at": _session_time_iso(session.scheduled_at),
            "duration_minutes": session.duration_minutes}


@app.get("/api/mentorship-sessions")
def list_mentorship_sessions(
        user: User = Depends(roles("admin", "coordinator", "local_clinician", "diaspora_mentor")),
        db: Session = Depends(get_db)):
    query = select(MentorshipSession)
    if user.role != "admin":
        profile = db.scalar(select(MentorProfile).where(MentorProfile.owner_email == user.email))
        if user.role == "diaspora_mentor":
            if profile is None:
                return {"sessions": [], "count": 0}
            query = query.where(MentorshipSession.mentor_profile_id == profile.id)
        else:
            query = query.where(MentorshipSession.created_by == user.email)
    rows = db.scalars(query.order_by(MentorshipSession.scheduled_at)).all()
    return {"sessions": [{
        "id": item.id, "invitation_id": item.invitation_id,
        "mentorship_request_id": item.mentorship_request_id,
        "scheduled_at": _session_time_iso(item.scheduled_at),
        "duration_minutes": item.duration_minutes, "agenda": item.agenda,
        "meeting_url": item.meeting_url, "status": item.status
    } for item in rows], "count": len(rows)}


@app.patch("/api/mentorship-sessions/{session_id}")
def update_mentorship_session(session_id: int, body: MentorshipSessionStatusIn,
        user: User = Depends(roles("admin", "coordinator", "local_clinician", "diaspora_mentor")),
        db: Session = Depends(get_db)):
    session = db.get(MentorshipSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    invitation = db.get(MentorInvitation, session.invitation_id)
    request = db.get(MentorshipRequest, session.mentorship_request_id)
    profile = db.scalar(select(MentorProfile).where(MentorProfile.owner_email == user.email)) if user.role == "diaspora_mentor" else None
    is_mentor = profile is not None and profile.id == session.mentor_profile_id
    is_owner = request is not None and request.owner_email == user.email
    if user.role != "admin" and not is_mentor and not is_owner:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.status in {"completed", "cancelled"}:
        raise HTTPException(status_code=409, detail="Session is already in a terminal state")
    session.status = body.status
    session.updated_at = datetime.now(timezone.utc)
    db.commit()
    audit(db, user.email, "mentorship_session_status_updated")
    return {"id": session.id, "status": session.status}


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
