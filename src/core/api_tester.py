# Copyright © 2026 Devin B. Royal. All Rights Reserved.
"""
JAVA1KIND™ API Testing & Debugging Desktop Application
Product ID: J1K-ATD-008
Version: 1.0.0

Professional local-first API testing tool. Affordable alternative
to expensive cloud-based API platforms.

Features: HTTP requests, collections, environments, assertions,
OpenAPI import, collection runner, and (library-only) encrypted credential
storage. There is no mock server.
"""

import base64
import hashlib
import hmac
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Optional


# ─────────────────────────────────────────────────────────────────── #
# DATA MODELS
# ─────────────────────────────────────────────────────────────────── #

@dataclass
class RequestParam:
    key: str
    value: str
    enabled: bool = True
    description: str = ""


@dataclass
class RequestHeader:
    key: str
    value: str
    enabled: bool = True


@dataclass
class AuthConfig:
    type: str = "none"   # none | api_key | bearer | basic | oauth2
    api_key: str = ""
    api_key_header: str = "X-API-Key"
    bearer_token: str = ""
    basic_username: str = ""
    basic_password: str = ""
    oauth2_token: str = ""


@dataclass
class APIRequest:
    id: str
    name: str
    method: str           # GET POST PUT DELETE PATCH OPTIONS HEAD
    url: str
    headers: list[RequestHeader] = field(default_factory=list)
    params: list[RequestParam] = field(default_factory=list)
    body: str = ""
    body_type: str = "none"   # none | json | form | multipart | text | binary
    auth: AuthConfig = field(default_factory=AuthConfig)
    description: str = ""
    assertions: list = field(default_factory=list)  # list[TestAssertion]
    created_at: int = field(default_factory=lambda: int(time.time()))
    updated_at: int = field(default_factory=lambda: int(time.time()))


@dataclass
class APIResponse:
    status_code: int
    status_text: str
    headers: dict[str, str]
    body: str
    body_bytes: int
    elapsed_ms: float
    timestamp: int = field(default_factory=lambda: int(time.time()))
    error: Optional[str] = None


@dataclass
class TestAssertion:
    __test__ = False  # not a pytest test class
    type: str           # status_code | json_path | header | response_time | body_contains
    target: str         # e.g. "$.data.id" or "Content-Type"
    operator: str       # eq | ne | gt | lt | gte | lte | contains | exists
    expected: Any = None


@dataclass
class AssertionResult:
    assertion: TestAssertion
    passed: bool
    actual: Any
    message: str


@dataclass
class RequestResult:
    request: APIRequest
    response: Optional[APIResponse]
    assertions: list[AssertionResult] = field(default_factory=list)
    all_assertions_passed: bool = True


@dataclass
class Collection:
    id: str
    name: str
    description: str = ""
    requests: list[APIRequest] = field(default_factory=list)
    created_at: int = field(default_factory=lambda: int(time.time()))


@dataclass
class Environment:
    id: str
    name: str
    variables: dict[str, str] = field(default_factory=dict)
    secrets: dict[str, str] = field(default_factory=dict)   # NOTE: workspace.json is plaintext; protect the file


# ─────────────────────────────────────────────────────────────────── #
# HTTP CLIENT
# ─────────────────────────────────────────────────────────────────── #

class HTTPClient:
    """
    Secure HTTP client for API testing.
    Secrets are never logged or included in exported artifacts by default.
    """

    DEFAULT_TIMEOUT = 30

    def execute(self, request: APIRequest, variables: dict[str, str] = None) -> APIResponse:
        variables = variables or {}
        url = self._substitute(request.url, variables)
        # Append query parameters
        if request.params:
            enabled_params = {p.key: self._substitute(p.value, variables)
                              for p in request.params if p.enabled}
            if enabled_params:
                sep = "&" if "?" in url else "?"
                url += sep + urllib.parse.urlencode(enabled_params)

        # Build headers
        headers = {}
        for h in request.headers:
            if h.enabled:
                headers[h.key] = self._substitute(h.value, variables)

        # Apply authentication (secrets not logged)
        self._apply_auth(request.auth, headers, variables)

        # Prepare body
        body_data = None
        if request.body_type == "json" and request.body:
            body_data = self._substitute(request.body, variables).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")
        elif request.body_type == "form" and request.body:
            body_data = request.body.encode("utf-8")
            headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        elif request.body_type == "text" and request.body:
            body_data = request.body.encode("utf-8")

        req = urllib.request.Request(url, data=body_data, headers=headers, method=request.method)

        start = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=self.DEFAULT_TIMEOUT) as resp:
                raw_body = resp.read()
                elapsed_ms = (time.monotonic() - start) * 1000
                resp_headers = dict(resp.getheaders())
                try:
                    body_str = raw_body.decode("utf-8", errors="replace")
                except Exception:
                    body_str = ""
                return APIResponse(
                    status_code=resp.status,
                    status_text=resp.reason or "",
                    headers=resp_headers,
                    body=body_str,
                    body_bytes=len(raw_body),
                    elapsed_ms=round(elapsed_ms, 2),
                )
        except urllib.error.HTTPError as e:
            elapsed_ms = (time.monotonic() - start) * 1000
            try:
                error_body = e.read().decode("utf-8", errors="replace")
            except Exception:
                error_body = ""
            return APIResponse(
                status_code=e.code,
                status_text=e.reason or "",
                headers=dict(e.headers.items()) if e.headers else {},
                body=error_body,
                body_bytes=len(error_body),
                elapsed_ms=round(elapsed_ms, 2),
            )
        except urllib.error.URLError as e:
            return APIResponse(
                status_code=0,
                status_text="Connection Error",
                headers={},
                body="",
                body_bytes=0,
                elapsed_ms=round((time.monotonic() - start) * 1000, 2),
                error=str(e.reason),
            )

    def _substitute(self, text: str, variables: dict[str, str]) -> str:
        """Replace {{variable}} placeholders."""
        def replacer(m):
            key = m.group(1).strip()
            return variables.get(key, m.group(0))
        return re.sub(r"\{\{([^}]+)\}\}", replacer, text)

    def _apply_auth(self, auth: AuthConfig, headers: dict, variables: dict):
        """Apply authentication headers. Secrets are not logged."""
        if auth.type == "api_key" and auth.api_key:
            key = self._substitute(auth.api_key, variables)
            headers[auth.api_key_header] = key
        elif auth.type == "bearer" and auth.bearer_token:
            token = self._substitute(auth.bearer_token, variables)
            headers["Authorization"] = f"Bearer {token}"
        elif auth.type == "basic" and auth.basic_username:
            credentials = f"{auth.basic_username}:{auth.basic_password}"
            encoded = base64.b64encode(credentials.encode()).decode()
            headers["Authorization"] = f"Basic {encoded}"
        elif auth.type == "oauth2" and auth.oauth2_token:
            headers["Authorization"] = f"Bearer {auth.oauth2_token}"


# ─────────────────────────────────────────────────────────────────── #
# ASSERTION ENGINE
# ─────────────────────────────────────────────────────────────────── #

class AssertionEngine:
    """Evaluates test assertions against API responses."""

    def run(self, response: APIResponse, assertions: list[TestAssertion]) -> list[AssertionResult]:
        return [self._check(response, a) for a in assertions]

    def _check(self, response: APIResponse, assertion: TestAssertion) -> AssertionResult:
        try:
            actual = self._extract(response, assertion)
            passed = self._compare(actual, assertion.operator, assertion.expected)
            msg = f"{'✓' if passed else '✗'} {assertion.type}.{assertion.target} {assertion.operator} {assertion.expected!r} — actual: {actual!r}"
            return AssertionResult(assertion=assertion, passed=passed, actual=actual, message=msg)
        except Exception as e:
            return AssertionResult(assertion=assertion, passed=False, actual=None, message=f"Error evaluating assertion: {e}")

    def _extract(self, response: APIResponse, assertion: TestAssertion) -> Any:
        if assertion.type == "status_code":
            return response.status_code
        elif assertion.type == "response_time":
            return response.elapsed_ms
        elif assertion.type == "body_contains":
            return assertion.target in response.body
        elif assertion.type == "header":
            return response.headers.get(assertion.target, "")
        elif assertion.type == "json_path":
            try:
                body = json.loads(response.body)
                return self._json_path_get(body, assertion.target)
            except json.JSONDecodeError:
                raise ValueError("Response body is not valid JSON")
        return None

    def _json_path_get(self, data: Any, path: str) -> Any:
        """Simple JSONPath subset: $.key.nested.path and $.array[0].key"""
        if path.startswith("$"):
            path = path[1:]
        for segment in re.split(r"[.\[\]]", path):
            if not segment:
                continue
            if isinstance(data, dict):
                data = data.get(segment)
            elif isinstance(data, list):
                try:
                    data = data[int(segment)]
                except (ValueError, IndexError):
                    return None
            else:
                return None
        return data

    def _compare(self, actual: Any, operator: str, expected: Any) -> bool:
        try:
            if operator == "eq":
                return actual == expected or str(actual) == str(expected)
            elif operator == "ne":
                return actual != expected
            elif operator == "gt":
                return float(actual) > float(expected)
            elif operator == "lt":
                return float(actual) < float(expected)
            elif operator == "gte":
                return float(actual) >= float(expected)
            elif operator == "lte":
                return float(actual) <= float(expected)
            elif operator == "contains":
                return expected in str(actual)
            elif operator == "exists":
                return actual is not None
            elif operator == "is_true":
                return actual is True
            return False
        except (TypeError, ValueError):
            return False


# ─────────────────────────────────────────────────────────────────── #
# ENCRYPTED CREDENTIAL STORAGE
# ─────────────────────────────────────────────────────────────────── #

class CredentialStore:
    """
    AES-256-GCM encrypted credential storage (library API; not wired into
    the web UI). Requires the `cryptography` package (in requirements.txt);
    there is deliberately NO insecure fallback — if cryptography is missing
    this raises instead of silently obfuscating. Each store file carries
    its own random PBKDF2 salt. Legacy files (fixed salt, or XOR-obfuscated
    by old versions without cryptography) are read once and re-saved in the
    current format on the next write.
    """

    _MAGIC = b"J1KCS2\x00"
    _LEGACY_SALT = b"j1k-atd-008-salt"

    def __init__(self, store_path: str, master_password: str):
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: F401
        except ImportError as exc:
            raise RuntimeError(
                "CredentialStore requires the 'cryptography' package; "
                "refusing to store credentials with weak obfuscation.") from exc
        self._path = Path(store_path)
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._password = master_password
        self._salt = os.urandom(16)
        self._data: dict[str, str] = {}
        self._load()

    def _key(self, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", self._password.encode(), salt, 200_000)

    def _load(self):
        if not self._path.exists():
            return
        raw = self._path.read_bytes()
        try:
            self._data = json.loads(self._decrypt(raw))
        except Exception:
            self._data = {}

    def _save(self):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        nonce = os.urandom(12)
        ct = AESGCM(self._key(self._salt)).encrypt(
            nonce, json.dumps(self._data).encode(), None)
        self._path.write_bytes(self._MAGIC + self._salt + nonce + ct)
        try:
            os.chmod(self._path, 0o600)
        except OSError:
            pass

    def _decrypt(self, data: bytes) -> bytes:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        if data.startswith(self._MAGIC):
            rest = data[len(self._MAGIC):]
            self._salt, nonce, ct = rest[:16], rest[16:28], rest[28:]
            return AESGCM(self._key(self._salt)).decrypt(nonce, ct, None)
        # Legacy AES-GCM with the old fixed salt.
        try:
            nonce, ct = data[:12], data[12:]
            return AESGCM(self._key(self._LEGACY_SALT)).decrypt(nonce, ct, None)
        except Exception:
            pass
        # Legacy XOR obfuscation (old no-cryptography fallback).
        key_bytes = self._key(self._LEGACY_SALT)
        result = bytearray(data)
        for i in range(len(result)):
            result[i] ^= key_bytes[i % len(key_bytes)]
        return bytes(result)

    def set(self, key: str, value: str):
        self._data[key] = value
        self._save()

    def get(self, key: str) -> Optional[str]:
        return self._data.get(key)

    def delete(self, key: str):
        self._data.pop(key, None)
        self._save()

    def list_keys(self) -> list[str]:
        return list(self._data.keys())


# ─────────────────────────────────────────────────────────────────── #
# COLLECTION RUNNER
# ─────────────────────────────────────────────────────────────────── #

@dataclass
class CollectionRunResult:
    collection_name: str
    total_requests: int
    passed: int
    failed: int
    request_results: list[RequestResult]
    total_elapsed_ms: float
    ran_at: int = field(default_factory=lambda: int(time.time()))

    @property
    def success_rate(self) -> float:
        if not self.total_requests:
            return 0.0
        return round(self.passed / self.total_requests * 100, 1)


class CollectionRunner:
    """Execute all requests in a collection and return aggregated results."""

    def __init__(self, client: HTTPClient, assertion_engine: AssertionEngine):
        self._client = client
        self._assertions = assertion_engine

    def run(self, collection: Collection, environment: Optional[Environment] = None,
            assertions_map: Optional[dict[str, list[TestAssertion]]] = None) -> CollectionRunResult:
        variables = {}
        if environment:
            variables.update(environment.variables)
            # Note: secrets are substituted but never logged
            variables.update(environment.secrets)

        assertions_map = assertions_map or {}
        results = []
        total_ms = 0.0

        for req in collection.requests:
            response = self._client.execute(req, variables)
            assertion_results = []
            req_assertions = assertions_map.get(req.id) or getattr(req, "assertions", []) or []
            if req_assertions:
                assertion_results = self._assertions.run(response, req_assertions)
            all_passed = all(r.passed for r in assertion_results)
            if assertion_results:
                total_ms += response.elapsed_ms if response else 0
            results.append(RequestResult(
                request=req,
                response=response,
                assertions=assertion_results,
                all_assertions_passed=all_passed,
            ))

        total_ms = sum(r.response.elapsed_ms for r in results if r.response)
        passed = sum(1 for r in results if r.all_assertions_passed)
        failed = len(results) - passed

        return CollectionRunResult(
            collection_name=collection.name,
            total_requests=len(results),
            passed=passed,
            failed=failed,
            request_results=results,
            total_elapsed_ms=round(total_ms, 2),
        )


# ─────────────────────────────────────────────────────────────────── #
# OPENAPI IMPORT
# ─────────────────────────────────────────────────────────────────── #

class OpenAPIImporter:
    """Import a Collection from an OpenAPI 3.x specification."""

    def import_spec(self, spec: dict, base_url: str = "") -> Collection:
        import uuid
        title = spec.get("info", {}).get("title", "Imported API")
        servers = spec.get("servers", [])
        if not base_url and servers:
            base_url = servers[0].get("url", "")

        requests = []
        for path, methods in spec.get("paths", {}).items():
            for method, operation in methods.items():
                if method.upper() not in ("GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS", "HEAD"):
                    continue
                req_id = str(uuid.uuid4())
                name = operation.get("summary") or operation.get("operationId") or f"{method.upper()} {path}"
                description = operation.get("description", "")

                # Extract query parameters
                params = []
                for param in operation.get("parameters", []):
                    if param.get("in") == "query":
                        params.append(RequestParam(
                            key=param.get("name", ""),
                            value=param.get("example", ""),
                            enabled=True,
                            description=param.get("description", ""),
                        ))

                # Extract body schema example
                body = ""
                body_type = "none"
                request_body = operation.get("requestBody", {})
                if request_body:
                    content = request_body.get("content", {})
                    if "application/json" in content:
                        body_type = "json"
                        schema = content["application/json"].get("schema", {})
                        example = content["application/json"].get("example", {})
                        body = json.dumps(example or {}, indent=2)

                requests.append(APIRequest(
                    id=req_id,
                    name=name,
                    method=method.upper(),
                    url=base_url + path,
                    params=params,
                    body=body,
                    body_type=body_type,
                    description=description,
                ))

        return Collection(
            id=str(uuid.uuid4()),
            name=title,
            description=spec.get("info", {}).get("description", ""),
            requests=requests,
        )


# ─────────────────────────────────────────────────────────────────── #
# CURL IMPORT/EXPORT
# ─────────────────────────────────────────────────────────────────── #

class CurlConverter:
    """Convert between cURL commands and APIRequest objects."""

    def import_curl(self, curl_cmd: str) -> Optional[APIRequest]:
        """Parse a cURL command string into an APIRequest."""
        import uuid, shlex
        try:
            tokens = shlex.split(curl_cmd)
        except ValueError:
            return None
        if not tokens or tokens[0].lower() != "curl":
            return None

        url = ""
        method = "GET"
        headers = []
        body = ""
        body_type = "none"
        auth = AuthConfig()
        i = 1
        while i < len(tokens):
            t = tokens[i]
            if t in ("-X", "--request") and i + 1 < len(tokens):
                method = tokens[i + 1].upper()
                i += 2
            elif t in ("-H", "--header") and i + 1 < len(tokens):
                raw = tokens[i + 1]
                if ":" in raw:
                    k, _, v = raw.partition(":")
                    headers.append(RequestHeader(key=k.strip(), value=v.strip()))
                i += 2
            elif t in ("-d", "--data", "--data-raw") and i + 1 < len(tokens):
                body = tokens[i + 1]
                body_type = "json" if body.lstrip().startswith("{") else "text"
                if method == "GET":
                    method = "POST"
                i += 2
            elif t in ("-u", "--user") and i + 1 < len(tokens):
                parts = tokens[i + 1].split(":", 1)
                auth = AuthConfig(type="basic", basic_username=parts[0], basic_password=parts[1] if len(parts) > 1 else "")
                i += 2
            elif not t.startswith("-") and "://" in t:
                url = t
                i += 1
            else:
                i += 1

        if not url:
            return None
        return APIRequest(
            id=str(uuid.uuid4()),
            name=f"{method} {url[:60]}",
            method=method,
            url=url,
            headers=headers,
            body=body,
            body_type=body_type,
            auth=auth,
        )

    def export_curl(self, request: APIRequest) -> str:
        """Export an APIRequest as a cURL command. Secrets are redacted."""
        parts = [f"curl -X {request.method}"]
        for h in request.headers:
            if h.enabled:
                # Redact Authorization headers for safety
                val = "***REDACTED***" if h.key.lower() in ("authorization", "x-api-key") else h.value
                parts.append(f'-H "{h.key}: {val}"')
        if request.body and request.body_type != "none":
            escaped = request.body.replace('"', '\\"')
            parts.append(f'-d "{escaped}"')
        if request.params:
            params = "&".join(f"{p.key}={p.value}" for p in request.params if p.enabled)
            sep = "&" if "?" in request.url else "?"
            url = f"{request.url}{sep}{params}"
        else:
            url = request.url
        parts.append(f'"{url}"')
        return " \\\n  ".join(parts)


# ─────────────────────────────────────────────────────────────────── #
# WORKSPACE (persistence)
# ─────────────────────────────────────────────────────────────────── #

class Workspace:
    """
    Persistent workspace: saves/loads collections, environments, history.
    Data is stored in a local JSON file.
    """

    def __init__(self, workspace_path: str):
        self._path = Path(workspace_path)
        self._path.mkdir(parents=True, exist_ok=True)
        self._data_file = self._path / "workspace.json"
        self._data: dict = self._load()

    def _load(self) -> dict:
        if self._data_file.exists():
            try:
                return json.loads(self._data_file.read_text())
            except Exception:
                pass
        return {"collections": {}, "environments": {}, "history": []}

    def _save(self):
        self._data_file.write_text(json.dumps(self._data, indent=2))

    def save_collection(self, collection: Collection):
        self._data["collections"][collection.id] = asdict(collection)
        self._save()

    def get_collection(self, collection_id: str) -> Optional[Collection]:
        raw = self._data["collections"].get(collection_id)
        if not raw:
            return None
        col = Collection(id=raw["id"], name=raw["name"], description=raw.get("description", ""))
        for raw_req in raw.get("requests", []):
            req = dict(raw_req)  # copy: never mutate the stored dict
            auth = AuthConfig(**req.pop("auth", {})) if isinstance(req.get("auth"), dict) else AuthConfig()
            assertions = [TestAssertion(**a) for a in req.pop("assertions", [])]
            col.requests.append(APIRequest(**{**req, "auth": auth, "assertions": assertions,
                "headers": [RequestHeader(**h) for h in req.get("headers", [])],
                "params": [RequestParam(**p) for p in req.get("params", [])]}))
        return col

    def list_collections(self) -> list[dict]:
        return [{"id": c["id"], "name": c["name"], "request_count": len(c.get("requests", []))}
                for c in self._data["collections"].values()]

    def save_environment(self, env: Environment):
        self._data["environments"][env.id] = asdict(env)
        self._save()

    def get_environment(self, env_id: str) -> Optional[Environment]:
        raw = self._data["environments"].get(env_id)
        if not raw:
            return None
        return Environment(id=raw["id"], name=raw["name"],
                           variables=dict(raw.get("variables", {})),
                           secrets=dict(raw.get("secrets", {})))

    def list_environments(self) -> list[dict]:
        return [{"id": e["id"], "name": e["name"],
                 "variables": dict(e.get("variables", {}))}
                for e in self._data["environments"].values()]

    def add_to_history(self, request: APIRequest, response: Optional[APIResponse]):
        entry = {
            "timestamp": int(time.time()),
            "method": request.method,
            "url": request.url,
            "status_code": response.status_code if response else 0,
            "elapsed_ms": response.elapsed_ms if response else 0,
        }
        self._data["history"].insert(0, entry)
        self._data["history"] = self._data["history"][:500]   # keep last 500
        self._save()

    def get_history(self, limit: int = 50) -> list[dict]:
        return self._data["history"][:limit]


# Copyright © 2026 Devin B. Royal. All Rights Reserved.
