# Copyright © Devin B. Royal. All Rights Reserved.
"""
JAVA1KIND™ API Testing & Debugging Desktop Application — Test Suite
Product ID: J1K-ATD-008
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from core.api_tester import (
    APIRequest,
    AssertionEngine,
    AuthConfig,
    Collection,
    CollectionRunner,
    CurlConverter,
    Environment,
    HTTPClient,
    OpenAPIImporter,
    RequestHeader,
    RequestParam,
    TestAssertion,
    Workspace,
)


class TestHTTPClient(unittest.TestCase):

    def test_variable_substitution(self):
        c = HTTPClient()
        result = c._substitute("https://{{base_url}}/api/{{version}}", {"base_url": "example.com", "version": "v2"})
        self.assertEqual(result, "https://example.com/api/v2")

    def test_variable_substitution_missing_key(self):
        c = HTTPClient()
        result = c._substitute("https://{{base_url}}/path", {})
        self.assertEqual(result, "https://{{base_url}}/path")

    def test_apply_auth_bearer(self):
        c = HTTPClient()
        auth = AuthConfig(type="bearer", bearer_token="mytoken123")
        headers = {}
        c._apply_auth(auth, headers, {})
        self.assertIn("Authorization", headers)
        self.assertEqual(headers["Authorization"], "Bearer mytoken123")

    def test_apply_auth_api_key(self):
        c = HTTPClient()
        auth = AuthConfig(type="api_key", api_key="key-abc", api_key_header="X-Custom-Key")
        headers = {}
        c._apply_auth(auth, headers, {})
        self.assertIn("X-Custom-Key", headers)
        self.assertEqual(headers["X-Custom-Key"], "key-abc")

    def test_apply_auth_basic(self):
        import base64
        c = HTTPClient()
        auth = AuthConfig(type="basic", basic_username="user", basic_password="pass")
        headers = {}
        c._apply_auth(auth, headers, {})
        self.assertIn("Authorization", headers)
        expected = "Basic " + base64.b64encode(b"user:pass").decode()
        self.assertEqual(headers["Authorization"], expected)

    def test_apply_auth_none_adds_no_header(self):
        c = HTTPClient()
        auth = AuthConfig(type="none")
        headers = {}
        c._apply_auth(auth, headers, {})
        self.assertNotIn("Authorization", headers)


class TestAssertionEngine(unittest.TestCase):

    def _make_response(self, status=200, body='{"id": 42, "name": "test"}', elapsed=150.0):
        from core.api_tester import APIResponse
        return APIResponse(
            status_code=status,
            status_text="OK",
            headers={"Content-Type": "application/json"},
            body=body,
            body_bytes=len(body),
            elapsed_ms=elapsed,
        )

    def test_status_code_eq_pass(self):
        engine = AssertionEngine()
        resp = self._make_response(200)
        result = engine.run(resp, [TestAssertion(type="status_code", target="", operator="eq", expected=200)])
        self.assertEqual(len(result), 1)
        self.assertTrue(result[0].passed)

    def test_status_code_eq_fail(self):
        engine = AssertionEngine()
        resp = self._make_response(404)
        result = engine.run(resp, [TestAssertion(type="status_code", target="", operator="eq", expected=200)])
        self.assertFalse(result[0].passed)

    def test_json_path_eq(self):
        engine = AssertionEngine()
        resp = self._make_response(body='{"data": {"id": 42}}')
        result = engine.run(resp, [TestAssertion(type="json_path", target="$.data.id", operator="eq", expected=42)])
        self.assertTrue(result[0].passed)

    def test_response_time_lt(self):
        engine = AssertionEngine()
        resp = self._make_response(elapsed=150.0)
        result = engine.run(resp, [TestAssertion(type="response_time", target="", operator="lt", expected=500)])
        self.assertTrue(result[0].passed)

    def test_body_contains(self):
        engine = AssertionEngine()
        resp = self._make_response(body="hello world")
        result = engine.run(resp, [TestAssertion(type="body_contains", target="hello", operator="eq", expected=True)])
        self.assertTrue(result[0].passed)

    def test_header_eq(self):
        engine = AssertionEngine()
        resp = self._make_response()
        result = engine.run(resp, [TestAssertion(type="header", target="Content-Type", operator="contains", expected="application/json")])
        self.assertTrue(result[0].passed)

    def test_multiple_assertions_mixed(self):
        engine = AssertionEngine()
        resp = self._make_response(200)
        assertions = [
            TestAssertion(type="status_code", target="", operator="eq", expected=200),
            TestAssertion(type="status_code", target="", operator="eq", expected=404),  # will fail
        ]
        results = engine.run(resp, assertions)
        self.assertTrue(results[0].passed)
        self.assertFalse(results[1].passed)


class TestCurlConverter(unittest.TestCase):

    def test_import_simple_get(self):
        converter = CurlConverter()
        req = converter.import_curl('curl -X GET "https://api.example.com/users"')
        self.assertIsNotNone(req)
        self.assertEqual(req.method, "GET")
        self.assertIn("api.example.com", req.url)

    def test_import_post_with_body(self):
        converter = CurlConverter()
        req = converter.import_curl('curl -X POST "https://api.example.com/data" -d \'{"name": "test"}\'')
        self.assertIsNotNone(req)
        self.assertEqual(req.method, "POST")
        self.assertIn("name", req.body)

    def test_import_with_header(self):
        converter = CurlConverter()
        req = converter.import_curl('curl "https://api.example.com/" -H "Authorization: Bearer tok123"')
        self.assertIsNotNone(req)
        self.assertTrue(any(h.key == "Authorization" for h in req.headers))

    def test_export_redacts_auth_header(self):
        converter = CurlConverter()
        req = APIRequest(
            id="test", name="Test", method="GET", url="https://example.com",
            headers=[RequestHeader(key="Authorization", value="Bearer secret-token")],
        )
        curl_cmd = converter.export_curl(req)
        self.assertNotIn("secret-token", curl_cmd)
        self.assertIn("REDACTED", curl_cmd)

    def test_import_invalid_returns_none(self):
        converter = CurlConverter()
        result = converter.import_curl("not a curl command")
        self.assertIsNone(result)


class TestOpenAPIImporter(unittest.TestCase):

    def _make_spec(self):
        return {
            "openapi": "3.0.0",
            "info": {"title": "Test API", "version": "1.0.0"},
            "servers": [{"url": "https://api.example.com"}],
            "paths": {
                "/users": {
                    "get": {"summary": "List users", "parameters": [{"in": "query", "name": "limit"}]},
                    "post": {"summary": "Create user", "requestBody": {
                        "content": {"application/json": {"example": {"name": "Alice"}}}
                    }},
                },
                "/users/{id}": {
                    "get": {"summary": "Get user by ID"},
                    "delete": {"summary": "Delete user"},
                },
            }
        }

    def test_imports_collection(self):
        importer = OpenAPIImporter()
        col = importer.import_spec(self._make_spec())
        self.assertEqual(col.name, "Test API")
        self.assertGreater(len(col.requests), 0)

    def test_correct_methods_imported(self):
        importer = OpenAPIImporter()
        col = importer.import_spec(self._make_spec())
        methods = [r.method for r in col.requests]
        self.assertIn("GET", methods)
        self.assertIn("POST", methods)
        self.assertIn("DELETE", methods)

    def test_base_url_applied(self):
        importer = OpenAPIImporter()
        col = importer.import_spec(self._make_spec())
        for req in col.requests:
            self.assertTrue(req.url.startswith("https://api.example.com"))


class TestWorkspace(unittest.TestCase):

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.workspace = Workspace(self.tmpdir)

    def test_save_and_list_collection(self):
        col = Collection(id="col1", name="My Collection")
        col.requests.append(APIRequest(id="req1", name="Test", method="GET", url="https://example.com"))
        self.workspace.save_collection(col)
        collections = self.workspace.list_collections()
        self.assertEqual(len(collections), 1)
        self.assertEqual(collections[0]["name"], "My Collection")
        self.assertEqual(collections[0]["request_count"], 1)

    def test_save_and_retrieve_environment(self):
        env = Environment(id="env1", name="Production", variables={"base_url": "https://api.prod.com"})
        self.workspace.save_environment(env)
        envs = self.workspace.list_environments()
        self.assertEqual(len(envs), 1)
        self.assertEqual(envs[0]["name"], "Production")

    def test_history_records_requests(self):
        from core.api_tester import APIResponse
        req = APIRequest(id="r1", name="Test", method="GET", url="https://example.com")
        resp = APIResponse(status_code=200, status_text="OK", headers={}, body="ok", body_bytes=2, elapsed_ms=55.0)
        self.workspace.add_to_history(req, resp)
        history = self.workspace.get_history(10)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status_code"], 200)

    def test_history_capped_at_500(self):
        from core.api_tester import APIResponse, APIRequest
        for i in range(510):
            req = APIRequest(id=str(i), name=f"R{i}", method="GET", url=f"https://example.com/{i}")
            resp = APIResponse(200, "OK", {}, "", 0, 10.0)
            self.workspace.add_to_history(req, resp)
        history = self.workspace.get_history(1000)
        self.assertLessEqual(len(history), 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)

# Copyright © Devin B. Royal. All Rights Reserved.
