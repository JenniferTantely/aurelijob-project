import pytest

from aurelijob.normalize import (
    content_hash,
    dedupe_key,
    fold,
    html_to_text,
    normalize_company,
    normalize_title,
)


def test_fold_removes_case_and_accents() -> None:
    assert fold("Développeur Numérique") == "developpeur numerique"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("Acme, Inc.", "acme"), ("Orange Madagascar SA", "orange madagascar"), ("Foo GmbH", "foo")],
)
def test_company_loses_legal_suffixes(raw: str, expected: str) -> None:
    assert normalize_company(raw) == expected


def test_title_loses_brackets_and_punctuation() -> None:
    assert normalize_title("PHP Developer (Flex-Time) [Remote]") == "php developer"


def test_same_job_from_two_sources_gets_the_same_key() -> None:
    assert dedupe_key("Acme Inc.", "Senior Python Developer") == dedupe_key(
        "ACME", "Senior Python Developer (Remote)"
    )


def test_html_becomes_one_paragraph_per_line() -> None:
    html = "<h3>About</h3><p>We build <b>APIs</b>.</p><ul><li>Python</li><li>SQL</li></ul>"
    assert html_to_text(html) == "About\nWe build APIs.\nPython\nSQL"


def test_content_hash_changes_with_the_content() -> None:
    assert content_hash("a", "b") == content_hash("a", "b")
    assert content_hash("a", "b") != content_hash("a", "c")
