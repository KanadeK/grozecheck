"""Public command-line interface."""

from __future__ import annotations

import argparse
import math
import sys
from collections.abc import Sequence
from pathlib import Path

from grozecheck import __version__
from grozecheck.models import Policy
from grozecheck.reports import ReportError, write_reports
from grozecheck.rules import RULES, analyze_pattern
from grozecheck.svg_input import PatternInputError, load_pattern

DEFAULT_MIN_FEATURE_MM = 8.0
DEFAULT_NOTCH_ANGLE_DEG = 75.0
DEFAULT_TIP_ANGLE_DEG = 30.0
DEFAULT_FLATNESS_MM = 0.2


def main(argv: Sequence[str] | None = None) -> int:
    """Run GrozeCheck and return its documented process exit code."""

    parser = _build_parser()
    try:
        arguments = parser.parse_args(argv)
    except SystemExit as exc:
        assert isinstance(exc.code, int)
        return exc.code

    if arguments.command == "explain":
        return _explain(arguments.rule_id)
    return _analyze(arguments)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="grozecheck",
        description="Preflight actual-size stained-glass SVG pieces for cut-feasibility risks.",
    )
    parser.add_argument("--version", action="version", version=f"grozecheck {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    analyze = commands.add_parser("analyze", help="analyze an SVG and write evidence artifacts")
    analyze.add_argument("input", type=Path, metavar="INPUT.svg")
    analyze.add_argument("--out", type=Path, required=True, metavar="DIRECTORY")
    analyze.add_argument("--min-feature-mm", type=_positive_number, default=DEFAULT_MIN_FEATURE_MM)
    analyze.add_argument("--notch-angle-deg", type=_angle, default=DEFAULT_NOTCH_ANGLE_DEG)
    analyze.add_argument("--tip-angle-deg", type=_angle, default=DEFAULT_TIP_ANGLE_DEG)
    analyze.add_argument("--flatness-mm", type=_positive_number, default=DEFAULT_FLATNESS_MM)
    analyze.add_argument("--mm-per-unit", type=_positive_number)

    explain = commands.add_parser("explain", help="explain one geometry rule")
    explain.add_argument("rule_id", metavar="RULE_ID")
    return parser


def _positive_number(raw: str) -> float:
    value = float(raw)
    if not math.isfinite(value) or value <= 0:
        raise argparse.ArgumentTypeError("must be a finite number greater than zero")
    return value


def _angle(raw: str) -> float:
    value = float(raw)
    if not math.isfinite(value) or not 0 < value < 180:
        raise argparse.ArgumentTypeError("must be a finite angle between 0 and 180 degrees")
    return value


def _analyze(arguments: argparse.Namespace) -> int:
    policy = Policy(
        min_feature_mm=arguments.min_feature_mm,
        notch_angle_deg=arguments.notch_angle_deg,
        tip_angle_deg=arguments.tip_angle_deg,
        flatness_mm=arguments.flatness_mm,
    )
    try:
        pattern = load_pattern(
            arguments.input,
            flatness_mm=policy.flatness_mm,
            mm_per_unit=arguments.mm_per_unit,
        )
        analysis = analyze_pattern(pattern, policy)
        artifacts = write_reports(analysis, arguments.out)
    except (PatternInputError, ReportError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    rules = sorted({finding.rule_id for finding in analysis.findings})
    summary = (
        f"{analysis.status}: {len(analysis.findings)} findings across {len(pattern.pieces)} pieces."
    )
    if rules:
        summary += f" Rules: {', '.join(rules)}."
    print(f"{summary} Wrote {len(artifacts)} artifacts to {arguments.out}")
    return 1 if analysis.findings else 0


def _explain(rule_id: str) -> int:
    definition = RULES.get(rule_id.upper())
    if definition is None:
        print(f"error: unknown rule ID: {rule_id}", file=sys.stderr)
        return 2
    print(f"{definition.id} - {definition.title} [{definition.severity}]")
    print(f"Meaning: {definition.meaning}")
    print(f"Repair: {definition.repair}")
    return 0
