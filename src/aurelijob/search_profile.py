"""The search profile: which offers count as digital jobs. Read from `search.toml`."""

import re
import tomllib
from functools import cached_property
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from aurelijob.normalize import fold


class DigitalRules(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    categories: tuple[str, ...] = Field(min_length=1)
    title_keywords: tuple[str, ...] = Field(min_length=1)
    exclude_title_keywords: tuple[str, ...] = ()


class SearchProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, ignored_types=(cached_property,))

    digital: DigitalRules

    @cached_property
    def _categories(self) -> frozenset[str]:
        return frozenset(fold(c) for c in self.digital.categories)

    @cached_property
    def _include(self) -> re.Pattern[str]:
        return _words_pattern(self.digital.title_keywords)

    @cached_property
    def _exclude(self) -> re.Pattern[str] | None:
        words = self.digital.exclude_title_keywords
        return _words_pattern(words) if words else None

    def has_digital_category(self, categories: tuple[str, ...]) -> bool:
        return any(fold(c) in self._categories for c in categories)

    def title_is_digital(self, title: str) -> bool:
        return bool(self._include.search(fold(title)))

    def title_is_excluded(self, title: str) -> bool:
        return bool(self._exclude and self._exclude.search(fold(title)))

    def could_be_digital(self, title: str, categories: tuple[str, ...]) -> bool:
        """The digital job rules alone, before the location: worth reading the offer page?"""
        if self.title_is_excluded(title):
            return False
        return self.has_digital_category(categories) or self.title_is_digital(title)


def _words_pattern(words: tuple[str, ...]) -> re.Pattern[str]:
    """Match any of the words as a whole word (".net" and "c++" work too)."""
    alternatives = "|".join(re.escape(fold(w)) for w in sorted(words, key=len, reverse=True))
    return re.compile(rf"(?<![a-z0-9])(?:{alternatives})(?![a-z0-9])")


def load_search_profile(path: Path) -> SearchProfile:
    """Read and validate the profile; fails with the name of any missing or empty list."""
    with path.open("rb") as file:
        return SearchProfile.model_validate(tomllib.load(file))
