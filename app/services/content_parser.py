from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

import httpx
from bs4 import BeautifulSoup

BOILERPLATE_TAGS = ("nav", "header", "footer", "script", "style", "aside", "noscript", "form")


_HTML_HINT = re.compile(r"<\s*(html|body|p|h[1-6]|div|span|article)\b", re.IGNORECASE)


class URLFetchError(Exception):

    def __init__(self, message: str, detail: str = ""):
        super().__init__(message)
        self.message = message
        self.detail = detail


@dataclass
class ParsedContent:

    raw: str
    is_html: bool
    first_paragraph: str
    clean_text: str
    h_tags: List[str] = field(default_factory=list)

    soup: Optional[BeautifulSoup] = None


def looks_like_html(text: str) -> bool:
    return bool(_HTML_HINT.search(text or ""))


async def fetch_url(url: str, timeout: float = 10.0) -> str:
    if not re.match(r"^https?://", url, re.IGNORECASE):
        raise URLFetchError(
            "Could not retrieve content from the provided URL.",
            detail="URL must start with http:// or https://",
        )
    try:
        async with httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": "AEGIS-AEO-Bot/1.0 (+https://example.com)"},
        ) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return resp.text
    except httpx.TimeoutException as exc:
        raise URLFetchError(
            "Could not retrieve content from the provided URL.",
            detail=f"Connection timeout after {timeout}s",
        ) from exc
    except httpx.HTTPStatusError as exc:
        raise URLFetchError(
            "Could not retrieve content from the provided URL.",
            detail=f"HTTP {exc.response.status_code} returned by server",
        ) from exc
    except httpx.HTTPError as exc:
        raise URLFetchError(
            "Could not retrieve content from the provided URL.",
            detail=str(exc),
        ) from exc


def _strip_boilerplate(soup: BeautifulSoup) -> BeautifulSoup:
    for tag_name in BOILERPLATE_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()
    return soup


def _extract_first_paragraph_html(soup: BeautifulSoup) -> str:
    p = soup.find("p")
    if p and p.get_text(strip=True):
        return p.get_text(" ", strip=True)

    text = soup.get_text("\n", strip=True)
    for block in text.split("\n"):
        if block.strip():
            return block.strip()
    return ""


def _extract_first_paragraph_text(text: str) -> str:

    blocks = re.split(r"\n\s*\n", text.strip())
    for block in blocks:
        cleaned = block.strip()
        if cleaned:
            return re.sub(r"\s+", " ", cleaned)
    return ""


def parse_content(raw: str, force_html: Optional[bool] = None) -> ParsedContent:
    is_html = looks_like_html(raw) if force_html is None else force_html

    if is_html:


        full_soup = BeautifulSoup(raw, "lxml")
        first_paragraph = _extract_first_paragraph_html(full_soup)
        h_tags = [t.name.lower() for t in full_soup.find_all(re.compile(r"^h[1-6]$"))]

        text_soup = _strip_boilerplate(BeautifulSoup(raw, "lxml"))
        clean_text = text_soup.get_text(" ", strip=True)
        clean_text = re.sub(r"\s+", " ", clean_text).strip()
        return ParsedContent(
            raw=raw,
            is_html=True,
            first_paragraph=first_paragraph,
            clean_text=clean_text,
            h_tags=h_tags,
            soup=full_soup,
        )


    first_paragraph = _extract_first_paragraph_text(raw)
    clean_text = re.sub(r"\s+", " ", raw).strip()
    return ParsedContent(
        raw=raw,
        is_html=False,
        first_paragraph=first_paragraph,
        clean_text=clean_text,
        h_tags=[],
        soup=None,
    )
