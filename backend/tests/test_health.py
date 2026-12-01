from app import create_app


def test_health_endpoint():
    app = create_app()
    client = app.test_client()

    response = client.get("/api/v1/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "ok"
    assert payload["service"] == "trustpay-backend"


def test_status_endpoint():
    app = create_app()
    client = app.test_client()

    response = client.get("/api/v1/status")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["api_version"] == "v1"
    assert payload["modules"]["backend"] == "ready"
