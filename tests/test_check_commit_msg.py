from pathlib import Path

import pytest

from scripts.check_commit_msg import is_valid, main


@pytest.mark.parametrize(
    "message",
    [
        "feat: add the offers page",
        "fix(sources): skip offers without a title",
        "feat(db)!: rename the offers table",
        "Merge branch 'main' into feat/m1-collect",
        "chore: bump dependencies\n\nLonger body.",
    ],
)
def test_accepts_conventional_messages(message: str) -> None:
    assert is_valid(message)


@pytest.mark.parametrize(
    "message",
    [
        "add the offers page",
        "feat: Add the offers page",
        "feat: add the offers page.",
        "feature: add the offers page",
        "feat:add the offers page",
        "",
    ],
)
def test_refuses_other_messages(message: str) -> None:
    assert not is_valid(message)


def test_ignores_git_comment_lines(tmp_path: Path) -> None:
    file = tmp_path / "COMMIT_EDITMSG"
    file.write_text("# Please enter the commit message\nfeat: add the offers page\n")
    assert main(["check", str(file)]) == 0


def test_exits_with_an_error_on_a_bad_message(tmp_path: Path) -> None:
    file = tmp_path / "COMMIT_EDITMSG"
    file.write_text("wip\n")
    assert main(["check", str(file)]) == 1
