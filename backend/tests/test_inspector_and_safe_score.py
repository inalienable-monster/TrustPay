import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend"))

from app import create_app  # noqa: E402
from ml.preprocess import FEATURE_COLUMNS  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_inspector.db"
    app = create_app(
        config_overrides={
            "TESTING": True,
            "DATABASE_URL": f"sqlite:///{db_file.as_posix()}",
            "DEFAULT_ADMIN_USERNAME": "admin",
            "DEFAULT_ADMIN_EMAIL": "admin@trustpay.local",
            "DEFAULT_ADMIN_PASSWORD": "TestPassword#123",
        }
    )
    return app.test_client()


def _login_headers(client) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "TestPassword#123"},
    )
    assert resp.status_code == 200
    token = resp.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_predict_returns_safe_payment_score(client):
    headers = _login_headers(client)
    payload = {col: 0.0 for col in FEATURE_COLUMNS}
    payload.update({"Time": 84723.5, "Amount": 25.0, "merchant_name": "Safe Cafe"})

    resp = client.post("/api/v1/transactions/predict", json=payload, headers=headers)
    assert resp.status_code == 201
    body = resp.get_json()
    assert "safe_payment_score" in body
    assert 0.0 <= body["safe_payment_score"] <= 100.0
    assert body["safety_verdict"] in {"SAFE", "CAUTION", "UNSAFE"}

    list_resp = client.get("/api/v1/transactions", headers=headers)
    assert list_resp.status_code == 200
    items = list_resp.get_json()["items"]
    assert len(items) == 1
    assert "safe_payment_score" in items[0]


def test_qr_inspector_safe_and_violating(client):
    headers = _login_headers(client)

    safe_resp = client.post(
        "/api/v1/inspector/qr",
        json={
            "qr_payload": "upi://pay?pa=northstar@okicici&pn=Northstar%20Cloud&am=149.62&cu=USD&mc=5734&tr=TXN123",
            "expected_merchant": "Northstar Cloud",
            "expected_amount": 149.62,
            "expected_currency": "USD",
        },
        headers=headers,
    )
    assert safe_resp.status_code == 201
    safe_body = safe_resp.get_json()
    assert safe_body["safe_score"] == 100.0
    assert safe_body["verdict"] == "SAFE"
    assert safe_body["violation_count"] == 0

    bad_resp = client.post(
        "/api/v1/inspector/qr",
        json={
            "qr_payload": "http://bit.ly/urgent-refund-claim",
            "expected_merchant": "Northstar Cloud",
            "expected_amount": 149.62,
        },
        headers=headers,
    )
    assert bad_resp.status_code == 201
    bad_body = bad_resp.get_json()
    assert bad_body["verdict"] == "UNSAFE"
    assert bad_body["safe_score"] < 45.0
    codes = {v["code"] for v in bad_body["violations"]}
    assert {"QR_INSECURE_HTTP", "QR_URL_SHORTENER", "QR_SUSPICIOUS_SOCIAL_ENGINEERING"} <= codes
    assert len(bad_body["predicted_issues"]) >= 1


def test_server_inspector_and_history(client):
    headers = _login_headers(client)

    healthy_resp = client.post(
        "/api/v1/inspector/server",
        json={
            "server_url": "https://api.trustpay.example/v1/charge",
            "tls_version": "TLSv1.3",
            "latency_ms": 120,
            "error_rate_percent": 0.1,
            "pci_dss_compliant": True,
            "security_headers_present": True,
            "live_probe": False,
        },
        headers=headers,
    )
    assert healthy_resp.status_code == 201
    assert healthy_resp.get_json()["verdict"] == "SAFE"

    bad_resp = client.post(
        "/api/v1/inspector/server",
        json={
            "server_url": "http://192.168.1.50:8080/sandbox/v0/pay",
            "tls_version": "TLSv1.0",
            "latency_ms": 3500,
            "error_rate_percent": 6.0,
            "pci_dss_compliant": False,
            "security_headers_present": False,
            "live_probe": False,
        },
        headers=headers,
    )
    assert bad_resp.status_code == 201
    bad_body = bad_resp.get_json()
    assert bad_body["verdict"] == "UNSAFE"
    assert bad_body["violation_count"] >= 6
    assert any(p["likelihood"] == "HIGH" for p in bad_body["predicted_issues"])

    hist_resp = client.get("/api/v1/inspector/history", headers=headers)
    assert hist_resp.status_code == 200
    hist_body = hist_resp.get_json()
    assert hist_body["summary"]["total_inspections"] == 2
    assert hist_body["summary"]["unsafe_count"] == 1
