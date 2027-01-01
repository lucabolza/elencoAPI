"""Restrict automated probes to public HTTP(S) addresses, including redirects.

DNS is checked before each request; this is defense-in-depth, not a fully
isolated or DNS-pinned egress proxy.
"""
import ipaddress
import socket
import urllib.request
from urllib.parse import urlsplit


def public_url(url):
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password:
        raise ValueError("URL non pubblico")
    port = p.port or (443 if p.scheme == "https" else 80)
    if port not in (80, 443):
        raise ValueError("porta non consentita")
    for result in socket.getaddrinfo(p.hostname, port, type=socket.SOCK_STREAM):
        if not ipaddress.ip_address(result[4][0]).is_global:
            raise ValueError("indirizzo non pubblico")
    return url


class PublicRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), PublicRedirect())


def urlopen(request, timeout=20):
    public_url(request.full_url if hasattr(request, "full_url") else request)
    return _opener.open(request, timeout=timeout)
