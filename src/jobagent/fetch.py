"""Turn a job posting URL into plain text."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

MAX_CHARS = 20_000
HEADERS = {"User-Agent": "job-application-agent/0.1 (+portfolio project)"}


class FetchError(RuntimeError):
    pass


def _assert_public(url: str) -> None:
    """Basic SSRF guard for the hosted demo: refuse private / local addresses."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise FetchError("Only http(s) URLs are allowed")
    try:
        infos = socket.getaddrinfo(parsed.hostname, None)
    except socket.gaierror as exc:
        raise FetchError(f"Cannot resolve {parsed.hostname}") from exc
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise FetchError("Private or local addresses are not allowed")


def html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        tag.decompose()
    lines = (ln.strip() for ln in soup.get_text("\n").splitlines())
    return "\n".join(ln for ln in lines if ln)[:MAX_CHARS]


def fetch_job_text(url: str, timeout: float = 20) -> str:
    _assert_public(url)
    try:
        resp = httpx.get(url, headers=HEADERS, timeout=timeout, follow_redirects=True)
        resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise FetchError(f"Could not download the posting: {exc}") from exc
    text = html_to_text(resp.text)
    if len(text) < 200:
        raise FetchError(
            "The page has almost no text (it may need JavaScript or a login). Paste the posting text instead."
        )
    return text
