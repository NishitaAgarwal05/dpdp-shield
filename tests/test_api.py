from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoints():
    assert client.get("/health/live").status_code == 200
    assert client.get("/health/ready").json() == {"status": "ready"}


def test_redacts_pii():
    response = client.post(
        "/api/v1/shield",
        json={"text": "mera PAN ABCDE1234F hai", "policy": "redact"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "redact"
    assert body["safe_text"] == "mera PAN [REDACTED] hai"
    assert body["findings"][0]["entity"] == "pan"


def test_validation_rejects_extra_fields():
    response = client.post(
        "/api/v1/shield",
        json={"text": "hello", "unknown": True},
    )
    assert response.status_code == 422
