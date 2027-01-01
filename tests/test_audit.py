import gzip
import io
import json
import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from email.message import Message
import urllib.error
import urllib.request

import netguard
import verifica
import archivio
import esempi


class Response(io.BytesIO):
    status = 200
    def __init__(self, content, mime):
        super().__init__(content)
        self.headers = Message()
        self.headers["Content-Type"] = mime


class AuditTests(unittest.TestCase):
    def test_public_destination(self):
        def dns(host, port, **kwargs):
            return [(socket.AF_INET, 1, 6, "", ("93.184.216.34", port))]
        with patch("netguard.socket.getaddrinfo", side_effect=dns):
            self.assertEqual(netguard.public_url("https://example.com/a"), "https://example.com/a")
            for url in ("file:///etc/passwd", "https://user:pass@example.com/", "http://example.com:8080/"):
                with self.assertRaises(ValueError):
                    netguard.public_url(url)
        with patch("netguard.socket.getaddrinfo", return_value=[(socket.AF_INET, 1, 6, "", ("127.0.0.1", 80))]):
            with self.assertRaises(ValueError):
                netguard.public_url("http://example.com")
            with self.assertRaises(ValueError):
                netguard.PublicRedirect().redirect_request(urllib.request.Request("https://example.org"), None, 302, "", {}, "http://example.com")

    def test_probe_content(self):
        for body, mime, expected in [
            (b'{"items":[1]}', "application/json", "ok"),
            (b'{"success":false}', "application/json", "giu"),
            (b'{"error":"unavailable"}', "application/json", "giu"),
            (b'{invalid', "application/json", "giu"),
            (b'', "application/json", "giu"),
            (b' <html>login</html>', "text/html", "giu"),
            (b'one,two\n1,2', "text/csv", "ok"),
        ]:
            with self.subTest(body=body), patch("verifica.urlopen", return_value=Response(body, mime)):
                self.assertEqual(verifica.prova("https://example.com", "esempio")[0], expected)
        with patch("verifica.urlopen", return_value=Response(b"<html>docs</html>", "text/html")):
            self.assertEqual(verifica.prova("https://example.com", "pagina")[0], "ok")

    def test_auth_and_rate_limit(self):
        for code, expected in [(401, "chiave"), (403, "protetta"), (429, "protetta")]:
            with patch("verifica.urlopen", side_effect=urllib.error.HTTPError("https://example.com", code, "", {}, None)):
                self.assertEqual(verifica.prova("https://example.com", "chiave")[0], expected)

    def test_missing_key_body(self):
        for code, body, expected in [(403, b'{"message":"API key is missing"}', "chiave"), (400, b"Invalid MAP_KEY.", "chiave"),
                                     (403, b"<!DOCTYPE html><p>token</p>", "protetta"), (400, b'{"error":"bad date"}', "giu"), (403, b'{"message":"Forbidden"}', "protetta")]:
            with self.subTest(body=body), patch("verifica.urlopen", side_effect=urllib.error.HTTPError("https://example.com", code, "", {}, io.BytesIO(body))):
                self.assertEqual(verifica.prova("https://example.com", "chiave")[0], expected)

    def test_mcp(self):
        valid = b'{"jsonrpc":"2.0","id":1,"result":{"serverInfo":{"name":"example"},"protocolVersion":"2025-06-18"}}'
        self.assertTrue(verifica.mcp_response_valid(valid))
        self.assertTrue(verifica.mcp_response_valid(b"event: message\ndata: " + valid + b"\n\n"))
        self.assertFalse(verifica.mcp_response_valid(b"<html>serverInfo</html>"))
        self.assertFalse(verifica.mcp_response_valid(b'{"jsonrpc":"2.0","id":2,"result":{"serverInfo":{}}}'))

    def test_sample_policy(self):
        src={"https://example.com/a":{"f":"json","t":"sensitive payload"},"https://example.com/b":{"f":"json","t":"approved payload"}}
        result=esempi.sanitize_samples(src,set(src),{"https://example.com/b"})
        self.assertEqual(result["https://example.com/a"],{"f":"json"})
        self.assertEqual(result["https://example.com/b"]["t"],"approved payload")

    def test_archive_block_size(self):
        self.assertEqual(archivio.BLOCCO, 512)
        self.assertLess((4312567 + archivio.BLOCCO - 1) // archivio.BLOCCO + archivio.PARTI, 20000)
        self.assertEqual(archivio.varint([0, 1, 130]), bytes([0, 0, 128, 1]))

if __name__ == "__main__":
    unittest.main()
