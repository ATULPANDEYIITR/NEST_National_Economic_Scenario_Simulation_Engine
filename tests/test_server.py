"""HTTP API and security-header integration tests."""

import http.client
import json
import threading
import unittest

from nest.server import create_server


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server("127.0.0.1", 0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.host, cls.port = cls.server.server_address

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection(self.host, self.port, timeout=5)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        result = response.status, response.getheaders(), response.read()
        connection.close()
        return result

    def test_dashboard_assets_are_served(self):
        status, headers, body = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", dict(headers)["Content-Type"])
        self.assertIn(b"National economic", body)
        asset_status, _, asset_body = self.request("GET", "/app.js")
        self.assertEqual(asset_status, 200)
        self.assertIn(b"/api/simulate", asset_body)

    def test_static_path_traversal_is_rejected(self):
        status, _, _ = self.request("GET", "/%2e%2e/README.md")
        self.assertEqual(status, 400)

    def test_oversized_request_is_rejected_before_reading_body(self):
        connection = http.client.HTTPConnection(self.host, self.port, timeout=5)
        connection.putrequest("POST", "/api/simulate")
        connection.putheader("Content-Type", "application/json")
        connection.putheader("Content-Length", "65537")
        connection.endheaders()
        response = connection.getresponse()
        body = response.read()
        connection.close()
        self.assertEqual(response.status, 413)
        self.assertIn("64 KiB", json.loads(body)["error"])

    def test_health_endpoint_and_security_headers(self):
        status, headers, body = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")
        info_status, _, info_body = self.request("GET", "/api/model-info")
        self.assertEqual(info_status, 200)
        self.assertIn("debt-stabilizing fiscal balance diagnostic", json.loads(info_body)["analysis_features"])
        header_map = dict(headers)
        self.assertEqual(header_map["X-Content-Type-Options"], "nosniff")
        self.assertEqual(header_map["X-Frame-Options"], "DENY")
        self.assertIn("Content-Security-Policy", header_map)

    def test_simulation_endpoint(self):
        status, _, body = self.request(
            "POST", "/api/simulate", json.dumps({"horizon_years": 2, "simulation_runs": 100}),
            {"Content-Type": "application/json"},
        )
        self.assertEqual(status, 200)
        result = json.loads(body)
        self.assertEqual(len(result["projection"]), 2)
        self.assertEqual(len(result["sensitivity_analysis"]["drivers"]), 5)
        self.assertIn("debt_sustainability", result)

    def test_rejects_unknown_input(self):
        status, _, body = self.request(
            "POST", "/api/simulate", b'{"unexpected":1}', {"Content-Type": "application/json"}
        )
        self.assertEqual(status, 400)
        self.assertIn("Unknown input", json.loads(body)["error"])

    def test_rejects_wrong_content_type(self):
        status, _, _ = self.request("POST", "/api/simulate", b"{}", {"Content-Type": "text/plain"})
        self.assertEqual(status, 415)

    def test_unknown_api_path_is_not_served_as_static_content(self):
        status, _, _ = self.request("GET", "/api/missing")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
