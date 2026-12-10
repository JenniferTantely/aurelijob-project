"""Text helpers shared by sources, filters and dedupe."""

import hashlib
import re
import unicodedata
from html.parser import HTMLParser

_LEGAL_SUFFIXES = re.compile(
    r"\b(inc|llc|ltd|limited|gmbh|sarl|sas|sa|s\.a|bv|ag|plc|corp|corporation|co|company)\b\.?",
)
_NON_ALNUM = re.compile(r"[^a-z0-9]+")
_BLOCK_TAGS = {"p", "br", "li", "div", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "ul", "ol"}


def fold(text: str) -> str:
    """Lowercase and strip accents: "Développeur" -> "developpeur"."""
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(c for c in decomposed if not unicodedata.combining(c)).lower()


def normalize_title(title: str) -> str:
    """A title reduced to lowercase words, without brackets: used to spot duplicates."""
    without_brackets = re.sub(r"\(.*?\)|\[.*?\]", " ", fold(title))
    return _NON_ALNUM.sub(" ", without_brackets).strip()


def normalize_company(company: str) -> str:
    """A company name without legal suffixes or punctuation: "Acme, Inc." -> "acme"."""
    return _NON_ALNUM.sub(" ", _LEGAL_SUFFIXES.sub(" ", fold(company))).strip()


def dedupe_key(company: str, title: str) -> str:
    """Offers with the same key are the same job, even when collected from different sources."""
    return f"{normalize_company(company)}|{normalize_title(title)}"


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.chunks: list[str] = []

    def handle_starttag(self, tag: str, _attrs: list[tuple[str, str | None]]) -> None:
        if tag in _BLOCK_TAGS:
            self.chunks.append("\n")

    def handle_data(self, data: str) -> None:
        self.chunks.append(data)


def html_to_text(html: str) -> str:
    """Plain text from an HTML description, one paragraph per line."""
    extractor = _TextExtractor()
    # NFKC turns the "bold" Unicode letters pasted from social media into plain ones.
    extractor.feed(unicodedata.normalize("NFKC", html))
    extractor.close()
    lines = (" ".join(line.split()) for line in "".join(extractor.chunks).splitlines())
    return "\n".join(line for line in lines if line)


def content_hash(*parts: str) -> str:
    """A stable fingerprint, to notice when an offer's content changes."""
    return hashlib.sha256("\x1f".join(parts).encode()).hexdigest()
