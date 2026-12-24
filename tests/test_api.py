import pytest
from fastapi.testclient import TestClient

from api.main import app
from api.utils import auth
from database.database import get_database

USER = {"email": "Ali@Example.com", "password": "correct horse"}


@pytest.fixture
def client():
    with TestClient(app) as client:
        yield client


def login(client, user=USER):
    client.post("/auth/register", json=user)
    return {"Authorization": f"Bearer {client.post('/auth/login', json=user).json()['access_token']}"}


def test_register_and_login(client):
    assert client.post("/auth/register", json=USER).status_code == 201
    assert "already" in client.post("/auth/register", json={**USER, "email": "ali@example.com"}).json()["detail"]
    headers = login(client)
    assert client.get("/auth/me", headers=headers).json()["email"] == "ali@example.com"
    assert get_database().find_account(email="ali@example.com")["password_hash"] != USER["password"]


@pytest.mark.parametrize("change", [{"email": "nobody"}, {"password": "short"}, {"password": "ü" * 40}])
def test_wrong_registration(client, change):
    assert client.post("/auth/register", json={**USER, **change}).status_code == 400


def test_login_is_needed(client):
    for path in ("/auth/me", "/research/history", "/research/x", "/research/x/status", "/research/x/report.pdf"):
        assert client.get(path).status_code == 401
        assert client.get(path, headers={"Authorization": "Bearer test_token_123"}).status_code == 401
    assert client.post("/research/start", json={"topic": "solar power"}).status_code == 401
    assert client.post("/auth/login", json={"email": "admin@airesearch.com", "password": "admin123"}).status_code == 401


def test_wrong_passwords_lock_the_login(client):
    client.post("/auth/register", json=USER)
    for _ in range(auth.MAX_FAILED_LOGINS):
        assert "wrong" in client.post("/auth/login", json={**USER, "password": "guess"}).json()["detail"]
    assert "Too many" in client.post("/auth/login", json=USER).json()["detail"]


def test_research(client):
    headers = login(client)
    answer = client.post("/research/start", json={"topic": "solar power in Pakistan", "depth": "Quick"}, headers=headers)
    assert answer.status_code == 202
    path = f"/research/{answer.json()['id']}"
    assert client.get(f"{path}/status", headers=headers).json()["status"] == "completed"
    result = client.get(path, headers=headers).json()["result"]
    assert len(result["sources"]) == 3 and "folder" not in result
    assert client.get(f"{path}/report", headers=headers).text.startswith("# Research report")
    assert client.get(f"{path}/report.pdf", headers=headers).content.startswith(b"%PDF")
    assert [run["topic"] for run in client.get("/research/history", headers=headers).json()] == ["solar power in Pakistan"]

    other = login(client, {"email": "b@example.com", "password": "another one"})
    assert client.get(path, headers=other).status_code == client.delete(path, headers=other).status_code == 404
    assert client.get("/research/history", headers=other).json() == []
    assert client.delete(path, headers=headers).status_code == 204
    assert client.get(path, headers=headers).status_code == 404


def test_research_that_cannot_work(client, monkeypatch):
    headers = login(client)
    assert client.post("/research/start", json={"topic": "???"}, headers=headers).status_code == 422
    run = client.post("/research/start", json={"topic": "asdfgh zxcvbn"}, headers=headers).json()["id"]
    assert client.get(f"/research/{run}/status", headers=headers).json()["status"] == "no_sources"
    assert client.get(f"/research/{run}/report", headers=headers).status_code == 409
    monkeypatch.setattr("api.main.Orchestrator.run", None)
    run = client.post("/research/start", json={"topic": "solar power"}, headers=headers).json()["id"]
    assert client.get(f"/research/{run}/status", headers=headers).json()["status"] == "failed"


def test_cut_off_runs_are_closed_at_the_start():
    database = get_database()
    account = auth.register(database, USER["email"], USER["password"])["id"]
    database.save_run("old", account, "solar", "running")
    with TestClient(app):
        assert database.get_run("old", account)["status"] == "failed"


def test_health_and_agents(client):
    assert client.get("/health").json() == {"status": "healthy", "database": "SQLite", "cache": "Memory"}
    answer = client.get("/agents").json()
    assert len(answer["agents"]) == 5 and answer["ai"] is None
