import runpy
import sys
from pathlib import Path

import pytest

from grozecheck import __version__
from grozecheck.cli import main
from grozecheck.reports import ARTIFACT_NAMES
from grozecheck.rules import RULES

EXAMPLES = Path(__file__).parents[1] / "examples"


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.strip() == f"grozecheck {__version__}"


def test_clean_analysis_exits_zero_and_writes_contract(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "clean"

    assert main(["analyze", str(EXAMPLES / "clean-panel.svg"), "--out", str(output)]) == 0

    captured = capsys.readouterr()
    assert "NO_FINDINGS" in captured.out
    assert "0 findings" in captured.out
    assert captured.err == ""
    assert {path.name for path in output.iterdir()} == set(ARTIFACT_NAMES)


def test_risky_analysis_exits_one_and_summarizes_findings(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "risky"

    assert main(["analyze", str(EXAMPLES / "risky-panel.svg"), "--out", str(output)]) == 1

    captured = capsys.readouterr()
    assert "REVIEW" in captured.out
    assert "6 findings" in captured.out
    assert "G001, G002, G003, G004, G005" in captured.out
    assert captured.err == ""


def test_invalid_input_exits_two_without_partial_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "invalid"

    assert main(["analyze", str(EXAMPLES / "invalid-scale.svg"), "--out", str(output)]) == 2

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "error:" in captured.err
    assert "--mm-per-unit" in captured.err
    assert not output.exists()


def test_occupied_output_exits_two_and_preserves_existing_content(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    output = tmp_path / "occupied"
    output.mkdir()
    marker = output / "keep.txt"
    marker.write_text("owner content", encoding="utf-8")

    assert main(["analyze", str(EXAMPLES / "clean-panel.svg"), "--out", str(output)]) == 2

    assert "not empty" in capsys.readouterr().err
    assert marker.read_text(encoding="utf-8") == "owner content"


@pytest.mark.parametrize(
    ("option", "value"),
    [
        ("--min-feature-mm", "0"),
        ("--notch-angle-deg", "180"),
        ("--tip-angle-deg", "nan"),
        ("--flatness-mm", "-1"),
        ("--mm-per-unit", "inf"),
    ],
)
def test_invalid_policy_exits_two(
    option: str,
    value: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    output = tmp_path / "invalid-policy"

    assert (
        main(
            [
                "analyze",
                str(EXAMPLES / "clean-panel.svg"),
                "--out",
                str(output),
                option,
                value,
            ]
        )
        == 2
    )

    assert "error:" in capsys.readouterr().err
    assert not output.exists()


@pytest.mark.parametrize("rule_id", sorted(RULES))
def test_explain_covers_each_rule(rule_id: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["explain", rule_id]) == 0
    output = capsys.readouterr().out
    definition = RULES[rule_id]
    assert rule_id in output
    assert definition.title in output
    assert definition.meaning in output
    assert definition.repair in output


def test_explain_unknown_rule_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["explain", "G999"]) == 2
    assert "unknown rule ID" in capsys.readouterr().err


def test_python_module_entry_point(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["grozecheck", "--version"])

    with pytest.raises(SystemExit) as exit_info:
        runpy.run_module("grozecheck", run_name="__main__")

    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"grozecheck {__version__}"
