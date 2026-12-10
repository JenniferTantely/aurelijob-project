from typing import Any

from aurelijob.filters import RejectReason, Verdict, judge
from aurelijob.offers import WorkplaceType
from tests.helpers import project_profile


def run(**changes: Any) -> Verdict:
    values: dict[str, Any] = {
        "title": "Python Developer",
        "categories": (),
        "workplace_type": WorkplaceType.REMOTE,
        "regions": (),
        "timezones": (),
    }
    return judge(project_profile(), **(values | changes))


def test_keeps_a_digital_job_open_worldwide() -> None:
    assert run().kept


def test_keeps_a_job_from_a_digital_category_with_a_plain_title() -> None:
    assert run(title="Staff Engineer", categories=("Software Engineering",)).kept


def test_rejects_a_job_that_is_not_digital() -> None:
    assert run(title="Insurance Claims Expert").reject_reason is RejectReason.NOT_DIGITAL


def test_exclusions_win_over_digital_categories() -> None:
    verdict = run(title="Sales Engineer", categories=("Software Engineering",))
    assert verdict.reject_reason is RejectReason.EXCLUDED_TITLE


def test_rejects_a_digital_job_closed_to_madagascar() -> None:
    assert run(regions=("UK",)).reject_reason is RejectReason.LOCATION


def test_rejects_a_digital_job_outside_the_time_zone() -> None:
    assert run(timezones=(-8.0, -5.0)).reject_reason is RejectReason.TIMEZONE


def test_keeps_an_ai_trainer_gig_open_worldwide() -> None:
    assert run(title="Language Alignment Partner - Freelance AI Trainer Project").kept
