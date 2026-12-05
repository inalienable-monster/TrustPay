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
def app_and_client(tmp_path: Path):
    db_file = tmp_path / "qa_trustpay.db"
    app = create_app(
        config_overrides={
            "TESTING": True,
            "DATABASE_URL": f"sqlite:///{db_file.as_posix()}",
            "DEFAULT_ADMIN_USERNAME": "admin",
            "DEFAULT_ADMIN_EMAIL": "admin@trustpay.local",
            "DEFAULT_ADMIN_PASSWORD": "QAStrongPassword#99",
        }
    )
    return app, app.test_client()


def test_password_is_hashed_and_never_stored_plaintext(app_and_client):
    app, _ = app_and_client
    db = app.extensions["db"]
    row = db.fetch_one("SELECT password_hash FROM admin_users WHERE username = ?", ("admin",))
    assert row is not None
    assert row["password_hash"] != "QAStrongPassword#99"
    assert ":" in row["password_hash"]  # werkzeug hash format (scrypt:... or pbkdf2:...)


def test_sql_injection_attempts_blocked_by_parameterization(app_and_client):
    _, client = app_and_client

    # SQLi on login
    sqli_login = client.post(
        "/api/v1/auth/login",
        json={"username": "admin' OR '1'='1", "password": "wrong"},
    )
    assert sqli_login.status_code == 401

    # Valid login
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin@trustpay.local", "password": "QAStrongPassword#99"},
    )
    assert login_resp.status_code == 200
    headers = {"Authorization": f"Bearer {login_resp.get_json()['access_token']}"}

    # SQLi on search parameter
    sqli_search = client.get(
        "/api/v1/transactions?search=' OR 1=1 --", headers=headers
    )
    assert sqli_search.status_code == 200
    assert sqli_search.get_json()["total"] == 0


def test_all_protected_endpoints_reject_unauthenticated_requests(app_and_client):
    _, client = app_and_client
    protected = [
        ("GET", "/api/v1/auth/me"),
        ("POST", "/api/v1/auth/logout"),
        ("POST", "/api/v1/transactions/predict"),
        ("GET", "/api/v1/transactions"),
        ("GET", "/api/v1/transactions/1"),
        ("GET", "/api/v1/analytics/dashboard"),
        ("GET", "/api/v1/analytics/models"),
        ("GET", "/api/v1/alerts"),
        ("PATCH", "/api/v1/alerts/1/review"),
        ("GET", "/api/v1/reports/export"),
    ]
    for method, path in protected:
        resp = client.open(path, method=method)
        assert resp.status_code == 401, f"{method} {path} returned {resp.status_code}"


def test_error_handlers_and_sensitive_data_not_logged(app_and_client):
    app, client = app_and_client
    assert client.get("/api/v1/nonexistent").status_code == 404
    assert client.delete("/api/v1/health").status_code == 405

    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username": "admin", "password": "QAStrongPassword#99"},
    )
    headers = {"Authorization": f"Bearer {login_resp.get_json()['access_token']}"}

    payload = {col: 0.0 for col in FEATURE_COLUMNS}
    payload["Time"] = 100.0
    payload["Amount"] = 50.0
    payload["cvv"] = "999"

    bad = client.post("/api/v1/transactions/predict", json=payload, headers=headers)
    assert bad.status_code == 400

    db = app.extensions["db"]
    logs = db.fetch_all("SELECT details_json FROM audit_logs")
    joined_logs = " ".join(str(r["details_json"] or "") for r in logs)
    assert "999" not in joined_logs
    assert "QAStrongPassword#99" not in joined_logs
