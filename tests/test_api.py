from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database import get_db
from app.main import app
from app.models import ShieldAudit
from app.rate_limit import SlidingWindowRateLimiter

def test_health_endpoints(client: TestClient):
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").json() == {"status": "ready"}


def test_redacts_pii(client: TestClient):
    response = client.post(
        "/api/v1/shield",
        json={"text": "mera PAN ABCDE1234F hai", "policy": "redact"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "redact"
    assert body["safe_text"] == "mera PAN [REDACTED] hai"
    assert body["findings"][0]["entity"] == "pan"
    assert response.headers["x-request-id"] == body["request_id"]


def test_shield_requests_are_rate_limited(client: TestClient, monkeypatch):
    monkeypatch.setattr(
        app.state,
        "rate_limiter",
        SlidingWindowRateLimiter(1, 60),
    )

    first = client.post("/api/v1/shield", json={"text": "first"})
    second = client.post("/api/v1/shield", json={"text": "second"})

    assert first.status_code == 200
    assert second.status_code == 429
    assert 1 <= int(second.headers["retry-after"]) <= 60
    assert second.headers["x-request-id"] == second.json()["request_id"]
    assert second.json()["code"] == "rate_limit_exceeded"
    assert client.get("/health/live").status_code == 200


def test_persists_only_privacy_safe_audit_metadata(client: TestClient, db_session_factory):
    raw_text = "mera PAN ABCDE1234F hai"
    response = client.post(
        "/api/v1/shield",
        json={"text": raw_text, "policy": "redact"},
    )
    request_id = response.json()["request_id"]

    with db_session_factory() as session:
        audit = session.scalar(
            select(ShieldAudit).where(ShieldAudit.request_id == request_id)
        )

    assert audit is not None
    assert audit.policy == "redact"
    assert audit.decision == "redact"
    assert audit.finding_counts == {"pan": 1}
    assert raw_text not in repr(audit)
    assert not {"text", "safe_text"}.intersection(ShieldAudit.__table__.columns.keys())


def test_audit_write_failure_returns_service_unavailable(client: TestClient):
    class FailedSession:
        def add(self, entity):
            pass

        def commit(self):
            raise SQLAlchemyError("database unavailable")

    def failed_db():
        yield FailedSession()

    app.dependency_overrides[get_db] = failed_db
    response = client.post(
        "/api/v1/shield",
        json={"text": "ordinary text", "policy": "redact"},
    )

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "audit_persistence_unavailable"


def test_validation_rejects_extra_fields(client: TestClient):
    response = client.post(
        "/api/v1/shield",
        json={"text": "hello", "unknown": True},
    )
    assert response.status_code == 422
