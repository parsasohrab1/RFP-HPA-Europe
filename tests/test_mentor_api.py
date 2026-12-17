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

def test_mentor_invitation_acceptance_and_access_control(client):
    coordinator = auth("coordinator@example.test")
    mentor_headers = auth("mentor@example.test")
    profile = client.put("/api/mentors/me", json={
        "display_name": "Dr Invitation",
        "specialty": "Ophthalmology",
        "languages": ["English"],
        "opt_in": True,
        "availability": "available",
    }, headers=mentor_headers)
    profile_id = profile.json()["profile_id"]
    request_body = {
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Mentor invitation lifecycle",
        "specialty": "Ophthalmology",
        "languages": ["English"],
        "goals": "Establish structured peer learning and supervised knowledge exchange.",
        "duration_weeks": 8,
    }
    request = client.post("/api/mentorship-requests", json=request_body, headers=coordinator)
    request_id = request.json()["id"]
    invited = client.post(f"/api/mentorship-requests/{request_id}/invitations",
                          json={"mentor_profile_id": profile_id}, headers=coordinator)
    assert invited.status_code == 200
    invitation_id = invited.json()["id"]
    assert client.get("/api/mentor-invitations", headers=mentor_headers).json()["count"] == 1

    duplicate = client.post(f"/api/mentorship-requests/{request_id}/invitations",
                            json={"mentor_profile_id": profile_id}, headers=coordinator)
    assert duplicate.status_code == 409

    denied = client.patch(f"/api/mentor-invitations/{invitation_id}",
                          json={"status": "accepted"}, headers=auth("viewer@example.test"))
    assert denied.status_code == 403
    accepted = client.patch(f"/api/mentor-invitations/{invitation_id}",
                            json={"status": "accepted"}, headers=mentor_headers)
    assert accepted.status_code == 200
    assert accepted.json()["status"] == "accepted"
    repeated = client.patch(f"/api/mentor-invitations/{invitation_id}",
                            json={"status": "declined"}, headers=mentor_headers)
    assert repeated.status_code == 409


def test_ineligible_mentor_cannot_be_invited(client):
    coordinator = auth("coordinator@example.test")
    profile = client.put("/api/mentors/me", json={
        "display_name": "Dr Not Available",
        "specialty": "Cardiology",
        "languages": ["English"],
        "opt_in": False,
        "availability": "available",
    }, headers=auth("mentor@example.test"))
    request_body = {
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Eligibility guard test",
        "specialty": "Cardiology",
        "languages": ["English"],
        "goals": "Validate that only opted-in mentors can receive invitations.",
        "duration_weeks": 8,
    }
    request = client.post("/api/mentorship-requests", json=request_body, headers=coordinator)
    response = client.post(
        f"/api/mentorship-requests/{request.json()['id']}/invitations",
        json={"mentor_profile_id": profile.json()["profile_id"]}, headers=coordinator)
    assert response.status_code == 409

def test_mentor_cannot_accept_after_withdrawing_consent(client):
    mentor_headers = auth("mentor@example.test")
    profile = {
        "display_name": "Dr Consent Withdrawal",
        "specialty": "Ophthalmology",
        "languages": ["English"],
        "opt_in": True,
        "availability": "available",
    }
    saved = client.put("/api/mentors/me", json=profile, headers=mentor_headers)
    request_body = {
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Consent withdrawal invitation test",
        "specialty": "Ophthalmology",
        "languages": ["English"],
        "goals": "Ensure withdrawn mentor consent blocks invitation acceptance.",
        "duration_weeks": 8,
    }
    coordinator = auth("coordinator@example.test")
    request = client.post("/api/mentorship-requests", json=request_body, headers=coordinator)
    invitation = client.post(
        f"/api/mentorship-requests/{request.json()['id']}/invitations",
        json={"mentor_profile_id": saved.json()["profile_id"]}, headers=coordinator)
    profile["opt_in"] = False
    client.put("/api/mentors/me", json=profile, headers=mentor_headers)
    response = client.patch(f"/api/mentor-invitations/{invitation.json()['id']}",
                            json={"status": "accepted"}, headers=mentor_headers)
    assert response.status_code == 409


def test_mentor_cannot_accept_invitation_for_closed_request(client):
    mentor_headers = auth("mentor@example.test")
    saved = client.put("/api/mentors/me", json={
        "display_name": "Dr Closed Request",
        "specialty": "Neurology",
        "languages": ["English"],
        "opt_in": True,
        "availability": "available",
    }, headers=mentor_headers)
    coordinator = auth("coordinator@example.test")
    body = {
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Closed request invitation test",
        "specialty": "Neurology",
        "languages": ["English"],
        "goals": "Ensure invitations cannot be accepted after the request closes.",
        "duration_weeks": 8,
    }
    request = client.post("/api/mentorship-requests", json=body, headers=coordinator)
    invitation = client.post(
        f"/api/mentorship-requests/{request.json()['id']}/invitations",
        json={"mentor_profile_id": saved.json()["profile_id"]}, headers=coordinator)
    client.patch(f"/api/mentorship-requests/{request.json()['id']}",
                 json={"status": "closed"}, headers=coordinator)
    response = client.patch(f"/api/mentor-invitations/{invitation.json()['id']}",
                            json={"status": "accepted"}, headers=mentor_headers)
    assert response.status_code == 409


def _create_accepted_invitation(client):
    mentor_headers = auth("mentor@example.test")
    profile = client.put("/api/mentors/me", json={
        "display_name": "Dr Session Mentor",
        "specialty": "Ophthalmology",
        "languages": ["English"],
        "opt_in": True,
        "availability": "available",
    }, headers=mentor_headers).json()
    coordinator = auth("coordinator@example.test")
    request = client.post("/api/mentorship-requests", json={
        "institution": "Regional Teaching Hospital",
        "country": "Exampleland",
        "title": "Session scheduling test",
        "specialty": "Ophthalmology",
        "languages": ["English"],
        "goals": "Schedule structured peer learning with an opted-in mentor.",
        "duration_weeks": 8,
    }, headers=coordinator).json()
    invitation = client.post(
        f"/api/mentorship-requests/{request['id']}/invitations",
        json={"mentor_profile_id": profile["profile_id"]}, headers=coordinator).json()
    return request["id"], invitation["id"], coordinator, mentor_headers


def test_session_requires_accepted_invitation_and_owner_scope(client):
    request_id, invitation_id, coordinator, mentor_headers = _create_accepted_invitation(client)
    body = {
        "scheduled_at": "2027-02-01T10:00:00+01:00",
        "duration_minutes": 60,
        "agenda": "Discuss local training priorities and peer-learning objectives.",
    }
    pending = client.post(f"/api/mentor-invitations/{invitation_id}/sessions",
                          json=body, headers=coordinator)
    assert pending.status_code == 409
    accepted = client.patch(f"/api/mentor-invitations/{invitation_id}",
                            json={"status": "accepted"}, headers=mentor_headers)
    assert accepted.status_code == 200
    created = client.post(f"/api/mentor-invitations/{invitation_id}/sessions",
                          json=body, headers=coordinator)
    assert created.status_code == 200
    assert created.json()["status"] == "planned"
    assert created.json()["scheduled_at"].endswith("+00:00")
    duplicate = client.post(f"/api/mentor-invitations/{invitation_id}/sessions",
                            json=body, headers=coordinator)
    assert duplicate.status_code == 409
    denied = client.get("/api/mentorship-sessions", headers=auth("viewer@example.test"))
    assert denied.status_code == 403
    assert client.get("/api/mentorship-sessions", headers=coordinator).json()["count"] == 1
    mentor_sessions = client.get("/api/mentorship-sessions", headers=mentor_headers).json()
    assert mentor_sessions["count"] == 1
    assert mentor_sessions["sessions"][0]["scheduled_at"].endswith("+00:00")


def test_session_timezone_https_and_participant_status_rules(client):
    _, invitation_id, coordinator, mentor_headers = _create_accepted_invitation(client)
    client.patch(f"/api/mentor-invitations/{invitation_id}",
                 json={"status": "accepted"}, headers=mentor_headers)
    no_timezone = client.post(f"/api/mentor-invitations/{invitation_id}/sessions", json={
        "scheduled_at": "2027-02-01T10:00:00",
        "agenda": "Review peer-learning objectives and next steps.",
    }, headers=coordinator)
    assert no_timezone.status_code == 422
    insecure_link = client.post(f"/api/mentor-invitations/{invitation_id}/sessions", json={
        "scheduled_at": "2027-02-01T10:00:00+01:00",
        "agenda": "Review peer-learning objectives and next steps.",
        "meeting_url": "http://example.test/meeting",
    }, headers=coordinator)
    assert insecure_link.status_code == 422
    malformed_link = client.post(f"/api/mentor-invitations/{invitation_id}/sessions", json={
        "scheduled_at": "2027-02-01T10:00:00+01:00",
        "agenda": "Review peer-learning objectives and next steps.",
        "meeting_url": "https://",
    }, headers=coordinator)
    assert malformed_link.status_code == 422
    created = client.post(f"/api/mentor-invitations/{invitation_id}/sessions", json={
        "scheduled_at": "2027-02-01T10:00:00+01:00",
        "agenda": "Review peer-learning objectives and next steps.",
    }, headers=coordinator)
    session_id = created.json()["id"]
    outsider = client.patch(f"/api/mentorship-sessions/{session_id}",
                            json={"status": "completed"}, headers=auth("viewer@example.test"))
    assert outsider.status_code == 403
    completed = client.patch(f"/api/mentorship-sessions/{session_id}",
                             json={"status": "completed"}, headers=mentor_headers)
    assert completed.status_code == 200
    terminal = client.patch(f"/api/mentorship-sessions/{session_id}",
                            json={"status": "cancelled"}, headers=coordinator)
    assert terminal.status_code == 409



def test_aggregate_metrics_are_scoped_and_exclude_personal_data(client):
    coordinator = auth("coordinator@example.test")
    other_coordinator = auth("other@example.test")
    # Add a second authorized coordinator directly to the isolated test database.
    from app.main import engine
    # The test fixture uses a separate in-memory engine; create the second account via
    # the test token helper's normal role claims instead of relying on persisted users.
    body = {
        "institution": "Metrics Teaching Hospital",
        "country": "Exampleland",
        "title": "Aggregate metrics test",
        "specialty": "Ophthalmology",
        "languages": ["English"],
        "goals": "Measure aggregate peer-learning workflow progress only.",
        "duration_weeks": 8,
    }
    created = client.post("/api/mentorship-requests", json=body, headers=coordinator)
    assert created.status_code == 200
    summary = client.get("/api/metrics/summary", headers=coordinator)
    assert summary.status_code == 200
    data = summary.json()
    assert data["scope"] == "own_workspace"
    assert data["requests"]["total"] == 1
    assert data["requests"]["open"] == 1
    assert data["invitations"]["total"] == 0
    assert data["sessions"]["total"] == 0
    assert data["contains_patient_data"] is False
    assert data["clinical_outcomes_measured"] is False
    assert "owner_email" not in str(data)
    forbidden = client.get("/api/metrics/summary", headers=auth("viewer@example.test"))
    assert forbidden.status_code == 403
