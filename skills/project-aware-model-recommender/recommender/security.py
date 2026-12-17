"""Constrained network access for fixed, reviewed catalogue endpoints.

This module deliberately does not accept arbitrary URLs from fetched content.
It fetches only URLs present in the checked-in source registry and only for
hosts compiled into TRUSTED_SOURCE_HOSTS / TRUSTED_PROVIDER_HOSTS.
"""
from __future__ import annotations

import ipaddress
import json
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Any


TRUSTED_SOURCE_HOSTS = frozenset({
    "www.freeinference.dev",
    "freeinference.dev",
    "www.f24-sales.com",
    "f24-sales.com",
    "llms.free",
    "www.llms.free",
    "openrouter.ai",
    "models.dev",
})

TRUSTED_PROVIDER_HOSTS = frozenset({
    "openrouter.ai",
    "integrate.api.nvidia.com",
    "generativelanguage.googleapis.com",
    "api.groq.com",
    "api.cerebras.ai",
    "api.sambanova.ai",
    "api.z.ai",
    "api.cohere.ai",
})

MAX_SOURCE_BYTES = 8 * 1024 * 1024
MAX_PROBE_RESPONSE_BYTES = 1024 * 1024
USER_AGENT = "ProjectAwareModelRecommender/0.1 (+read-only-catalogue-client)"


class SecurityError(RuntimeError):
    """Raised when a network or filesystem operation violates policy."""


class FetchError(RuntimeError):
    """Raised when a fixed source cannot be fetched safely."""


@dataclass(frozen=True)
class FetchResult:
    url: str
    content_type: str
    body: bytes
    status: int


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: N802
        raise FetchError(f"Redirect refused ({code}); source URLs must be reviewed explicitly")


class SafeFetcher:
    """Fetch bounded JSON from exact allowlisted HTTPS hosts.

    This is an application-layer guard, not an OS sandbox. It disables ambient
    proxy discovery, refuses redirects, rejects non-public DNS answers and
    limits response size. A DNS rebinding race cannot be fully eliminated by
    urllib; deployments requiring a hard boundary must also enforce outbound
    network policy outside this process.
    """

    def __init__(self, timeout: float = 12.0, max_bytes: int = MAX_SOURCE_BYTES):
        self.timeout = timeout
        self.max_bytes = max_bytes
        context = ssl.create_default_context()
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            _NoRedirect(),
            urllib.request.HTTPSHandler(context=context),
        )

    @staticmethod
    def _validate_url(url: str, allowed_hosts: frozenset[str]) -> urllib.parse.SplitResult:
        if not isinstance(url, str) or len(url) > 2048:
            raise SecurityError("URL is missing or too long")
        parsed = urllib.parse.urlsplit(url)
        if parsed.scheme != "https":
            raise SecurityError("Only HTTPS URLs are permitted")
        if parsed.username or parsed.password or parsed.fragment:
            raise SecurityError("Credentials and fragments in URLs are prohibited")
        if parsed.port not in (None, 443):
            raise SecurityError("Non-standard HTTPS ports are prohibited")
        host = (parsed.hostname or "").lower().rstrip(".")
        if not host or host not in allowed_hosts:
            raise SecurityError(f"Host is not allowlisted: {host or '<missing>'}")
        try:
            answers = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise FetchError(f"DNS lookup failed for approved host {host}") from exc
        if not answers:
            raise FetchError(f"No DNS answers for approved host {host}")
        for answer in answers:
            address = ipaddress.ip_address(answer[4][0].split("%", 1)[0])
            if not address.is_global:
                raise SecurityError(f"Host resolved to a non-public address: {address}")
        return parsed

    def get_json(self, url: str, *, provider_endpoint: bool = False) -> FetchResult:
        allowed = TRUSTED_PROVIDER_HOSTS if provider_endpoint else TRUSTED_SOURCE_HOSTS
        self._validate_url(url, allowed)
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/json, application/*+json",
                "User-Agent": USER_AGENT,
                "Cache-Control": "no-cache",
            },
            method="GET",
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                if content_type not in {"application/json", "text/json"} and not content_type.endswith("+json"):
                    raise FetchError(f"Unexpected content type from {urllib.parse.urlsplit(url).hostname}: {content_type or 'missing'}")
                body = response.read(self.max_bytes + 1)
                if len(body) > self.max_bytes:
                    raise FetchError(f"Response exceeded {self.max_bytes} bytes")
                # Reject invalid JSON before it reaches normalizers.
                try:
                    json.loads(body.decode("utf-8-sig"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise FetchError("Response was not valid UTF-8 JSON") from exc
                return FetchResult(url=url, content_type=content_type, body=body, status=response.status)
        except urllib.error.HTTPError as exc:
            raise FetchError(f"HTTP {exc.code} from approved source") from None
        except urllib.error.URLError as exc:
            raise FetchError(f"Network request failed: {type(exc.reason).__name__}") from None
        except TimeoutError:
            raise FetchError("Network request timed out") from None

    def post_json(self, url: str, payload: dict[str, Any], *, api_key: str) -> FetchResult:
        """Send a minimal inference probe to a fixed, approved provider URL."""
        self._validate_url(url, TRUSTED_PROVIDER_HOSTS)
        if not api_key or len(api_key) > 4096 or "\n" in api_key or "\r" in api_key:
            raise SecurityError("API key is missing or malformed")
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        if len(body) > 16 * 1024:
            raise SecurityError("Probe payload is too large")
        request = urllib.request.Request(
            url,
            data=body,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
                "User-Agent": USER_AGENT,
            },
            method="POST",
        )
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                content_type = response.headers.get("Content-Type", "").split(";", 1)[0].strip().lower()
                if content_type not in {"application/json", "text/json"} and not content_type.endswith("+json"):
                    raise FetchError("Provider returned a non-JSON response")
                data = response.read(MAX_PROBE_RESPONSE_BYTES + 1)
                if len(data) > MAX_PROBE_RESPONSE_BYTES:
                    raise FetchError("Probe response exceeded size limit")
                try:
                    json.loads(data.decode("utf-8-sig"))
                except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise FetchError("Provider response was not valid JSON") from exc
                return FetchResult(url=url, content_type=content_type, body=data, status=response.status)
        except urllib.error.HTTPError as exc:
            # Never include request headers or response bodies in the error.
            raise FetchError(f"Provider returned HTTP {exc.code}") from None
        except urllib.error.URLError as exc:
            raise FetchError(f"Provider request failed: {type(exc.reason).__name__}") from None
        except TimeoutError:
            raise FetchError("Provider probe timed out") from None
