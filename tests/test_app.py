import importlib

from fastapi.testclient import TestClient


def make_client(monkeypatch, sha="abc1234def"):
    monkeypatch.setenv("GIT_SHA", sha)
    monkeypatch.setenv("APP_ENV", "test")
    from app import main

    importlib.reload(main)
    return TestClient(main.app)


def test_health(monkeypatch):
    r = make_client(monkeypatch).get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_version_reports_commit(monkeypatch):
    r = make_client(monkeypatch, sha="deadbeefcafe").get("/version")
    assert r.status_code == 200
    assert r.json()["git_sha"] == "deadbeefcafe"
    assert r.json()["env"] == "test"


def test_root_short_sha(monkeypatch):
    r = make_client(monkeypatch, sha="0123456789").get("/")
    assert r.json()["version"] == "0123456"
