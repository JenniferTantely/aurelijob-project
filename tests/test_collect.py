from datetime import UTC, datetime

from aurelijob.cli import format_report
from aurelijob.collect import RunReport, judge_offer, to_row
from tests.helpers import make_offer, project_profile

NOW = datetime(2026, 12, 10, tzinfo=UTC)


def test_row_holds_the_verdict_and_the_derived_fields() -> None:
    offer = make_offer(regions=("UK",))
    row = to_row(offer, judge_offer(offer, project_profile()), NOW)
    assert row["passed_filters"] is False
    assert row["reject_reason"] == "location"
    assert row["eligible"] is False
    assert row["remote_scope"] == "countries"
    assert row["description_text"] == "Build things."
    assert row["dedupe_key"] == "acme|python developer"
    assert row["first_seen_at"] == row["last_seen_at"] == NOW


def test_row_of_a_kept_offer_has_no_reject_reason() -> None:
    offer = make_offer()
    row = to_row(offer, judge_offer(offer, project_profile()), NOW)
    assert row["passed_filters"] is True
    assert row["reject_reason"] is None


def test_report_line_names_the_counts_and_the_error() -> None:
    report = RunReport("jobicy", status="failed", error="HTTPStatusError: 503")
    assert format_report(report) == (
        "jobicy: failed, 0 fetched, 0 kept, 0 new, 0 updated, 0 gone\n  error: HTTPStatusError: 503"
    )
