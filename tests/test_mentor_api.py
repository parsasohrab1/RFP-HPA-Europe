from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from jose import jwt
from pwdlib import PasswordHash
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.security import User

SECRET = "test-only-secret-key-that-is-at-least-32-chars"
HASHER = PasswordHash.recommended()


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("JWT_SECRET", SECRET)
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(engine)
    with TestingSession() as db:
        db.add_all([
            User(email="mentor@example.test", password_hash=HASHER.hash("test-password-123"), role="diaspora_mentor"),
            User(email="coordinator@example.test", password_hash=HASHER.hash("test-password-123"), role="coordinator"),
            User(email="viewer@example.test", password_hash=HASHER.hash("test-password-123"), role="viewer"),
        ])
        db.commit()

    def override_db():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def auth(email):
    token = jwt.encode(
        {"sub": email, "exp": datetime.now(timezone.utc) + timedelta(minutes=10)},
        SECRET,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}


def test_mentor_profile_requires_explicit_opt_in_before_discovery(client):
    headers = auth("mentor@example.test")
    profile = {
        "display_name": "Dr Example",
        "specialty": "Ophthalmology",
        "languages": ["English", "German"],
        "professional_region": "Europe",
        "short_bio": "Peer learning mentor",
        "opt_in": False,
        "availability": "available",
    }
    response = client.put("/api/mentors/me", json=profile, headers=headers)
    assert response.status_code == 200
    assert response.json()["discoverable"] is False
    assert client.get("/api/mentors/eligible", headers=headers).json()["count"] == 0

    profile["opt_in"] = True
    response = client.put("/api/mentors/me", json=profile, headers=headers)
    assert response.status_code == 200
    assert response.json()["discoverable"] is True
    eligible = client.get("/api/mentors/eligible", headers=headers)
    assert eligible.status_code == 200
    assert eligible.json()["count"] == 1
    assert eligible.json()["mentors"][0]["display_name"] == "Dr Example"
    assert "owner_email" not in eligible.json()["mentors"][0]


def test_coordinator_can_request_match_and_viewer_cannot(client):
    headers = auth("mentor@example.test")
    client.put("/api/mentors/me", json={
        "display_name": "Dr Example",
        "specialty": "Ophthalmology",
        "languages": ["English"],
        "opt_in": True,
        "availability": "available",
    }, headers=headers)

    request = {"specialty": "Ophthalmology", "languages": ["English"], "limit": 5}
    response = client.post("/api/match", json=request, headers=auth("coordinator@example.test"))
    assert response.status_code == 200
    assert len(response.json()["matches"]) == 1
    assert response.json()["requires_local_approval"] is True
    assert response.json()["clinical_triage"] is False

    denied = client.post("/api/match", json=request, headers=auth("viewer@example.test"))
    assert denied.status_code == 403


def test_mentor_can_only_read_own_profile(client):
    headers = auth("mentor@example.test")
    missing = client.get("/api/mentors/me", headers=headers)
    assert missing.status_code == 404
    client.put("/api/mentors/me", json={
        "display_name": "Dr Example",
        "specialty": "Neurology",
        "languages": ["French"],
        "opt_in": False,
        "availability": "paused",
    }, headers=headers)
    own = client.get("/api/mentors/me", headers=headers)
    assert own.status_code == 200
    assert own.json()["specialty"] == "Neurology"
    assert own.json()["opt_in"] is False


def test_eligible_endpoint_requires_authentication(client):
    response = client.get("/api/mentors/eligible")
    assert response.status_code == 401


def test_unavailable_or_paused_mentor_is_not_discoverable(client):
    headers = auth("mentor@example.test")
    profile = {
        "display_name": "Dr Example",
        "specialty": "Cardiology",
        "languages": ["English"],
        "opt_in": True,
        "availability": "paused",
    }
    saved = client.put("/api/mentors/me", json=profile, headers=headers)
    assert saved.status_code == 200
    assert saved.json()["discoverable"] is False
    assert client.get("/api/mentors/eligible", headers=headers).json()["count"] == 0

    profile["availability"] = "unavailable"
    saved = client.put("/api/mentors/me", json=profile, headers=headers)
    assert saved.status_code == 200
    assert saved.json()["discoverable"] is False
    assert client.get("/api/mentors/eligible", headers=headers).json()["count"] == 0


def test_mentorship_request_lifecycle_and_owner_isolation(client):
    coordinator = auth("coordinator@example.test")
    body = {
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Ophthalmology peer mentorship",
        "specialty": "Ophthalmology",
        "languages": ["English", "German"],
        "goals": "Build local capacity for structured retinal image review.",
        "duration_weeks": 12,
    }
    created = client.post("/api/mentorship-requests", json=body, headers=coordinator)
    assert created.status_code == 200
    request_id = created.json()["id"]

    own = client.get("/api/mentorship-requests", headers=coordinator)
    assert own.status_code == 200
    assert own.json()["count"] == 1
    assert own.json()["requests"][0]["status"] == "open"

    denied = client.patch(f"/api/mentorship-requests/{request_id}",
                          json={"status": "closed"}, headers=auth("viewer@example.test"))
    assert denied.status_code == 403

    closed = client.patch(f"/api/mentorship-requests/{request_id}",
                          json={"status": "under_review"}, headers=coordinator)
    assert closed.status_code == 200
    assert closed.json()["status"] == "under_review"


def test_mentorship_requests_are_private_to_requesting_coordinator(client):
    body = {
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Neurology peer mentorship",
        "specialty": "Neurology",
        "languages": ["French"],
        "goals": "Improve structured peer-to-peer learning in neurology.",
        "duration_weeks": 6,
    }
    client.post("/api/mentorship-requests", json=body, headers=auth("coordinator@example.test"))
    assert client.get("/api/mentorship-requests", headers=auth("coordinator@example.test")).json()["count"] == 1
    assert client.get("/api/mentorship-requests", headers=auth("viewer@example.test")).status_code == 403

def test_closed_mentorship_request_cannot_be_reopened(client):
    headers = auth("coordinator@example.test")
    body = {
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Closed request transition test",
        "specialty": "Neurology",
        "languages": ["English"],
        "goals": "Validate terminal closure of an outdated peer-learning request.",
        "duration_weeks": 8,
    }
    created = client.post("/api/mentorship-requests", json=body, headers=headers)
    request_id = created.json()["id"]
    closed = client.patch(f"/api/mentorship-requests/{request_id}",
                          json={"status": "closed"}, headers=headers)
    assert closed.status_code == 200
    repeated = client.patch(f"/api/mentorship-requests/{request_id}",
                            json={"status": "closed"}, headers=headers)
    assert repeated.status_code == 200
    reopened = client.patch(f"/api/mentorship-requests/{request_id}",
                            json={"status": "open"}, headers=headers)
    assert reopened.status_code == 409


def test_invalid_mentorship_status_is_rejected(client):
    headers = auth("coordinator@example.test")
    body = {
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Invalid status test request",
        "specialty": "Neurology",
        "languages": ["English"],
        "goals": "Validate that unsupported workflow states are rejected by the API.",
        "duration_weeks": 8,
    }
    created = client.post("/api/mentorship-requests", json=body, headers=headers)
    response = client.patch(f"/api/mentorship-requests/{created.json()['id']}",
                            json={"status": "approved"}, headers=headers)
    assert response.status_code == 422
