from unittest.mock import patch

from django.test import SimpleTestCase

from apps.proof_engine.http import FetchError, FetchResponse, _public_ip, safe_get


class HttpGuardTests(SimpleTestCase):
    def test_httpx_logger_does_not_log_request_urls(self):
        from django.conf import settings

        self.assertEqual(settings.LOGGING["loggers"]["httpx"]["level"], "WARNING")
        self.assertEqual(settings.LOGGING["loggers"]["httpcore"]["level"], "WARNING")

    def test_rejects_non_http_scheme(self):
        with self.assertRaises(FetchError) as caught:
            safe_get("file:///etc/passwd")
        self.assertEqual(caught.exception.code, "invalid_scheme")

    def test_rejects_credentials(self):
        with self.assertRaises(FetchError) as caught:
            safe_get("https://user:pass@example.com/doc")
        self.assertEqual(caught.exception.code, "credentials")

    def test_rejects_disallowed_port(self):
        with self.assertRaises(FetchError) as caught:
            safe_get("http://example.com:8080/doc")
        self.assertEqual(caught.exception.code, "port")

    def test_rejects_private_dns_resolution(self):
        with patch(
            "apps.proof_engine.http.socket.getaddrinfo",
            return_value=[(2, 1, 6, "", ("127.0.0.1", 443))],
        ):
            with self.assertRaises(FetchError) as caught:
                safe_get("https://internal.example/doc")
        self.assertEqual(caught.exception.code, "private_address")

    def test_rejects_private_ip_literal(self):
        with self.assertRaises(FetchError) as caught:
            safe_get("http://10.0.0.5/doc")
        self.assertEqual(caught.exception.code, "private_address")

    def test_public_ip_classification(self):
        self.assertTrue(_public_ip("8.8.8.8"))
        self.assertFalse(_public_ip("127.0.0.1"))
        self.assertFalse(_public_ip("192.168.1.1"))
        self.assertFalse(_public_ip("169.254.1.1"))

    def test_body_digest_is_sha256(self):
        response = FetchResponse(
            url="https://example.com",
            status_code=200,
            content_type="text/plain",
            content=b"hello",
            headers={},
        )
        self.assertEqual(
            response.body_sha256,
            "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824",
        )
