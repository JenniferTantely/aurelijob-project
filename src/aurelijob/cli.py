"""Command line: `uv run aurelijob collect` and `uv run aurelijob refilter`."""

import argparse
import sys

from sqlalchemy.orm import Session

from aurelijob.collect import RunReport, collect, refilter
from aurelijob.config import get_settings
from aurelijob.db import get_engine
from aurelijob.http import PoliteClient
from aurelijob.search_profile import load_search_profile
from aurelijob.sources import all_sources


def format_report(report: RunReport) -> str:
    line = (
        f"{report.source}: {report.status}, {report.fetched} fetched, {report.kept} kept, "
        f"{report.added} new, {report.updated} updated, {report.gone} gone"
    )
    if report.error:
        line += f"\n  error: {report.error}"
    line += "".join(f"\n  warning: {w}" for w in report.warnings[:5])
    return line


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aurelijob")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("collect", help="fetch every source and store the offers")
    commands.add_parser("refilter", help="judge the stored offers again with search.toml")
    args = parser.parse_args(argv)

    profile = load_search_profile(get_settings().search_profile_path)
    with Session(get_engine()) as session:
        if args.command == "collect":
            with PoliteClient() as client:
                reports = collect(session, all_sources(profile), profile, client)
            for report in reports:
                print(format_report(report))
            return 1 if all(r.status == "failed" for r in reports) else 0
        print(f"{refilter(session, profile)} offers changed")
        return 0


if __name__ == "__main__":
    sys.exit(main())
