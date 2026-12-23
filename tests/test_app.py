from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_create_list_and_delete_todo():
    created = client.post("/todos", json={"title": "Write the report"})
    assert created.status_code == 201
    todo_id = created.json()["id"]

    titles = [t["title"] for t in client.get("/todos").json()]
    assert "Write the report" in titles

    assert client.delete(f"/todos/{todo_id}").status_code == 204


def test_delete_missing_todo_returns_404():
    assert client.delete("/todos/99999").status_code == 404


def test_empty_title_is_rejected():
    assert client.post("/todos", json={"title": ""}).status_code == 422


def test_metrics_endpoint_exposes_request_counter():
    client.get("/health")
    body = client.get("/metrics").text
    assert "http_requests_total" in body


def test_too_long_title_is_rejected():
    assert client.post("/todos", json={"title": "x" * 201}).status_code == 422


def test_new_todo_is_not_done():
    created = client.post("/todos", json={"title": "Prepare the presentation"})
    assert created.status_code == 201
    assert created.json()["done"] is False


