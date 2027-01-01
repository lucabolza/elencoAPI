"""Public HTTP(S) probes with DNS pinning and redirect validation.

The socket connects to a validated numerical address, not a second hostname
lookup. TLS validation and the original hostname/SNI are preserved. Run
probes in an isolated read-only environment as an additional security layer.
"""
import http.client
import ipaddress
import socket
import urllib.request
from urllib.parse import urlsplit


def public_addresses(host, port):
    if port not in (80, 443):
        raise ValueError("porta non consentita")
    results = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    if not results:
        raise ValueError("nessun indirizzo")
    for result in results:
        ip = ipaddress.ip_address(result[4][0])
        if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            raise ValueError("indirizzo non pubblico")
    return results


def public_url(url):
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("URL non pubblico")
    public_addresses(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    return url


def pinned_connect(address, timeout=socket._GLOBAL_DEFAULT_TIMEOUT, source_address=None):
    host, port = address
    # Crucially, resolve and validate the same results that socket.connect uses.
    results = public_addresses(host, port)
    last = OSError("nessun indirizzo raggiungibile")
    for family, socktype, proto, _, sockaddr in results[:6]:
        sock = socket.socket(family, socktype, proto)
        try:
            if timeout is not socket._GLOBAL_DEFAULT_TIMEOUT:
                sock.settimeout(timeout)
            if source_address:
                sock.bind(source_address)
            sock.connect(sockaddr)
            return sock
        except OSError as exc:
            last = exc
            sock.close()
    raise last


class PinnedHTTP(http.client.HTTPConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = pinned_connect


class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._create_connection = pinned_connect


class HTTPHandler(urllib.request.HTTPHandler):
    def http_open(self, req):
        return self.do_open(PinnedHTTP, req)


class HTTPSHandler(urllib.request.HTTPSHandler):
    def https_open(self, req):
        return self.do_open(PinnedHTTPS, req, context=self._context)


class PublicRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), PublicRedirect(), HTTPHandler(), HTTPSHandler())


def urlopen(request, timeout=20):
    public_url(request.full_url if hasattr(request, "full_url") else request)
    return _opener.open(request, timeout=timeout)
