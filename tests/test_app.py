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
    assert r.json()["version"] == "abc1234"


def test_version_reports_commit(monkeypatch):
    r = make_client(monkeypatch, sha="deadbeefcafe").get("/version")
    assert r.status_code == 200
    assert r.json()["git_sha"] == "deadbeefcafe"
    assert r.json()["env"] == "test"


def test_root_short_sha(monkeypatch):
    r = make_client(monkeypatch, sha="0123456789").get("/")
    assert r.json()["version"] == "0123456"


def test_build_info_file(monkeypatch, tmp_path):
    from app import main

    info = main._BUILD_INFO
    monkeypatch.delenv("GIT_SHA", raising=False)
    info.write_text("GIT_SHA=feedface1234\nBUILD_TIME=2026-01-01T00:00:00Z\n")
    try:
        importlib.reload(main)
        r = TestClient(main.app).get("/version").json()
        assert r["git_sha"] == "feedface1234"
        assert r["build_time"] == "2026-01-01T00:00:00Z"
    finally:
        info.unlink()


def test_probes_are_not_cached(monkeypatch):
    client = make_client(monkeypatch)
    assert client.get("/version").headers["cache-control"] == "no-store"
    assert client.get("/health").headers["cache-control"] == "no-store"


def test_version_header_on_every_response(monkeypatch):
    client = make_client(monkeypatch, sha="cafebabe99")
    assert client.get("/").headers["x-app-version"] == "cafebab"


def test_root_lists_endpoints(monkeypatch):
    links = make_client(monkeypatch).get("/").json()["links"]
    assert set(links) == {"health", "version", "docs"}
