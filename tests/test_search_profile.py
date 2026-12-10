from pathlib import Path

import pytest
from pydantic import ValidationError

from aurelijob.search_profile import load_search_profile
from tests.helpers import project_profile


def test_the_committed_profile_is_valid() -> None:
    assert project_profile().digital.title_keywords


def test_keywords_match_whole_words_without_accents() -> None:
    profile = project_profile()
    assert profile.title_is_digital("Développeur Python")
    assert profile.title_is_digital("Senior .NET Engineer")
    assert not profile.title_is_digital("Building Maintenance Technician")


def test_categories_match_without_case() -> None:
    assert project_profile().has_digital_category(("developer",))


def test_exclusions_match_titles() -> None:
    assert project_profile().title_is_excluded("Senior Account Executive")


def test_ai_trainer_gigs_count_as_digital() -> None:
    profile = project_profile()
    assert profile.title_is_digital("Spanish Voice Actor - AI Trainer")
    assert profile.title_is_digital("Bangla AI Evaluation Specialist")
    assert not profile.title_is_excluded("Spanish Voice Actor - AI Trainer")


def test_refuses_an_empty_keyword_list(tmp_path: Path) -> None:
    file = tmp_path / "search.toml"
    file.write_text('[digital]\ncategories = ["Developer"]\ntitle_keywords = []\n')
    with pytest.raises(ValidationError, match="title_keywords"):
        load_search_profile(file)


def test_refuses_an_unknown_key(tmp_path: Path) -> None:
    file = tmp_path / "search.toml"
    file.write_text('[digital]\ncategories = ["a"]\ntitle_keywords = ["b"]\ntypo = 1\n')
    with pytest.raises(ValidationError, match="typo"):
        load_search_profile(file)


def test_could_be_digital_ignores_the_location() -> None:
    profile = project_profile()
    assert profile.could_be_digital("Infographiste", ("COMMERCIAL",))
    assert not profile.could_be_digital("Chargé de facturation", ("TELECOMMUNICATION",))
