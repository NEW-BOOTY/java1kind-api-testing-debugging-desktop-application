# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""App/core regression tests: CSRF, full collections, envs, imports, credentials."""
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

_tmp = tempfile.mkdtemp(prefix="atd-test-")
os.environ["J1K_WORKSPACE"] = _tmp
os.environ["SECRET_KEY"] = "test-secret"
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import app as appmod  # noqa: E402
from core.api_tester import APIResponse, CredentialStore  # noqa: E402

appmod.app.config["TESTING"] = True
client = appmod.app.test_client()


def _csrf():
    html = client.get("/").get_data(as_text=True)
    m = re.search(r'CSRF_TOKEN = "([^"]+)"', html)
    assert m
    return {"X-CSRFToken": m.group(1)}


def test_csrf_required_for_state_changing_api():
    r = client.post("/api/collections/save", json={"collection_name": "X", "request": {}})
    assert r.status_code == 400
    r = client.post("/api/collections/save", headers=_csrf(),
                    json={"collection_name": "X", "request": {"name": "r", "url": "https://example.com"}})
    assert r.status_code == 200 and r.get_json()["ok"]


def test_full_request_saved_and_loaded_and_curl_and_openapi():
    payload = {"collection_name": "Full", "request": {
        "name": "Create <b>thing</b>", "method": "POST",
        "url": "https://api.example.com/items",
        "headers": [{"key": "X-Test", "value": "1"}],
        "params": [{"key": "q", "value": "2"}],
        "body": '{"a": 1}', "body_type": "json",
        "auth": {"type": "bearer", "bearer_token": "tok123"},
        "assertions": [{"type": "status_code", "target": "", "operator": "eq", "expected": "201"}]}}
    r = client.post("/api/collections/save", headers=_csrf(), json=payload)
    col_id = r.get_json()["collection_id"]
    # Load twice: regression for get_collection mutating stored dicts.
    for _ in range(2):
        data = client.get(f"/api/collections/{col_id}").get_json()["collection"]
        req = data["requests"][0]
        assert req["headers"][0]["key"] == "X-Test"
        assert req["params"][0]["value"] == "2"
        assert req["body"] == '{"a": 1}' and req["auth"]["bearer_token"] == "tok123"
        assert req["assertions"][0]["type"] == "status_code"
    # cURL import returns the full request, not just method+URL.
    r = client.post("/api/import-curl", headers=_csrf(), json={
        "curl": "curl -X POST https://api.example.com/x -H 'X-A: b' -d '{\"k\":1}' -u user:pass"})
    req = r.get_json()["request"]
    assert req["method"] == "POST" and req["headers"][0]["key"] == "X-A"
    assert req["body"] == '{"k":1}' and req["auth"]["basic_username"] == "user"
    # OpenAPI import creates a collection.
    spec = {"openapi": "3.0.0", "info": {"title": "Demo"},
            "servers": [{"url": "https://api.example.com"}],
            "paths": {"/items": {"get": {"summary": "List items"}}}}
    r = client.post("/api/import-openapi", headers=_csrf(), json={"spec": spec})
    assert r.get_json()["request_count"] == 1


def test_environment_variables_substituted_and_collection_run(monkeypatch):
    r = client.post("/api/environments", headers=_csrf(),
                    json={"name": "local", "variables": {"base": "https://api.example.com"}})
    env_id = r.get_json()["id"]
    r = client.post(f"/api/environments/{env_id}", headers=_csrf(),
                    json={"variables": {"base": "https://api.example.com", "v": "9"}})
    assert r.get_json()["ok"]
    envs = client.get("/api/environments").get_json()["environments"]
    assert [e for e in envs if e["id"] == env_id][0]["variables"]["v"] == "9"

    seen = {}

    def fake_execute(req, variables=None):
        seen["url"] = req.url
        seen["variables"] = variables
        return APIResponse(200, "OK", {}, "{}", 2, 1.0)

    monkeypatch.setattr(appmod.client, "execute", fake_execute)
    r = client.post("/api/request", headers=_csrf(), json={
        "method": "GET", "url": "{{base}}/items", "environment_id": env_id,
        "assertions": [{"type": "status_code", "target": "", "operator": "eq", "expected": "200"}]})
    assert r.get_json()["assertion_results"][0]["passed"] is True
    assert seen["variables"]["base"] == "https://api.example.com"
    # Collection run executes saved requests with stored assertions.
    cols = client.get("/api/collections").get_json()["collections"]
    full = [c for c in cols if c["name"] == "Full"][0]
    r = client.post(f"/api/collections/{full['id']}/run", headers=_csrf(),
                    json={"environment_id": env_id})
    data = r.get_json()
    assert data["total"] == 1 and data["results"][0]["status_code"] == 200


def test_credential_store_aes_per_store_salt_and_legacy_migration(tmp_path):
    path = tmp_path / "creds.bin"
    store = CredentialStore(str(path), "master-password")
    store.set("api_key", "secret-value")
    raw = path.read_bytes()
    assert b"secret-value" not in raw and raw.startswith(b"J1KCS2")
    assert CredentialStore(str(path), "master-password").get("api_key") == "secret-value"
    # A second store gets a different salt (different header bytes).
    path2 = tmp_path / "creds2.bin"
    CredentialStore(str(path2), "master-password").set("api_key", "secret-value")
    assert path2.read_bytes()[:22] != raw[:22]
    # Legacy XOR-obfuscated file is read and upgraded on next write.
    legacy = tmp_path / "legacy.bin"
    key = hashlib.pbkdf2_hmac("sha256", b"master-password", b"j1k-atd-008-salt", 200_000)
    plain = json.dumps({"old": "value"}).encode()
    legacy.write_bytes(bytes(b ^ key[i % len(key)] for i, b in enumerate(plain)))
    store = CredentialStore(str(legacy), "master-password")
    assert store.get("old") == "value"
    store.set("new", "x")
    assert legacy.read_bytes().startswith(b"J1KCS2")

# Copyright © 2026 Devin B. Royal. All Rights Reserved.
