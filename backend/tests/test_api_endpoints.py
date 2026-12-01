import csv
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
    db_file = tmp_path / "test_trustpay.db"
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


def _real_high_risk_payload() -> dict[str, float]:
    raw_csv = REPO_ROOT / "data" / "raw" / "creditcard.csv"
    with raw_csv.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if int(row["Class"]) == 1:
                return {col: float(row[col]) for col in FEATURE_COLUMNS}
    raise RuntimeError("No fraud row found in creditcard.csv")


def _low_risk_payload() -> dict[str, float]:
    payload = {col: 0.0 for col in FEATURE_COLUMNS}
    payload["Time"] = 84723.5
    payload["Amount"] = 25.0
    return payload


def test_auth_login_me_and_logout_revocation(client):
    # Invalid credentials
    bad = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "wrong"},
    )
    assert bad.status_code == 401

    # Valid login
    headers = _login_headers(client)
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.get_json()["username"] == "admin"

    # Logout revokes token
    out = client.post("/api/v1/auth/logout", headers=headers)
    assert out.status_code == 200
    me_after = client.get("/api/v1/auth/me", headers=headers)
    assert me_after.status_code == 401


def test_prediction_alerts_analytics_and_export_flow(client):
    headers = _login_headers(client)

    # Unauthenticated request rejected
    unauth = client.get("/api/v1/transactions")
    assert unauth.status_code == 401

    # Sensitive field rejected
    bad_sensitive = {**_low_risk_payload(), "card_number": "4111111111111111"}
    sens_resp = client.post(
        "/api/v1/transactions/predict", json=bad_sensitive, headers=headers
    )
    assert sens_resp.status_code == 400
    assert sens_resp.get_json()["error"] == "sensitive_data_rejected"

    # Low risk transaction -> no alert created
    low_resp = client.post(
        "/api/v1/transactions/predict",
        json={**_low_risk_payload(), "merchant_name": "Safe Coffee Co"},
        headers=headers,
    )
    assert low_resp.status_code == 201
    low_data = low_resp.get_json()
    assert low_data["risk_level"] == "LOW"
    assert low_data["alert_id"] is None
    assert low_data["auto_decline_enabled"] is False

    # High risk transaction -> alert auto-created
    high_resp = client.post(
        "/api/v1/transactions/predict",
        json={**_real_high_risk_payload(), "merchant_name": "Risky Digital Store"},
        headers=headers,
    )
    assert high_resp.status_code == 201
    high_data = high_resp.get_json()
    assert high_data["risk_level"] == "HIGH"
    assert high_data["alert_id"] is not None

    # History endpoint
    hist = client.get("/api/v1/transactions?risk_level=HIGH", headers=headers)
    assert hist.status_code == 200
    assert hist.get_json()["total"] == 1

    # Alerts list & review
    alerts = client.get("/api/v1/alerts?status=OPEN", headers=headers)
    assert alerts.status_code == 200
    assert alerts.get_json()["total"] == 1

    review = client.patch(
        f"/api/v1/alerts/{high_data['alert_id']}/review",
        json={"status": "ESCALATED", "review_notes": "Confirmed anomalous PCA pattern"},
        headers=headers,
    )
    assert review.status_code == 200
    assert review.get_json()["status"] == "ESCALATED"

    # Dashboard analytics
    dash = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dash.status_code == 200
    dash_data = dash.get_json()
    assert dash_data["total_transactions"] == 2
    assert dash_data["risk_distribution"]["LOW"] == 1
    assert dash_data["risk_distribution"]["HIGH"] == 1
    assert dash_data["alerts"]["open_alerts_count"] == 0

    # Report export (CSV & JSON)
    csv_resp = client.get("/api/v1/reports/export?format=csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type
    assert "Safe Coffee Co" in csv_resp.get_data(as_text=True)

    json_resp = client.get("/api/v1/reports/export?format=json", headers=headers)
    assert json_resp.status_code == 200
    assert json_resp.get_json()["count"] == 2
