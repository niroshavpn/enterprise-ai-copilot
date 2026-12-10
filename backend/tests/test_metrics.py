from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_metrics_endpoint_counts_requests():
    client.get("/health")
    body = client.get("/metrics").json()
    assert body["requests"] >= 1
    assert "latency_ms_p50" in body


def test_response_has_request_id_header():
    r = client.get("/health")
    assert r.headers.get("x-request-id")
