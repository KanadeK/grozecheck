from pathlib import Path
from xml.etree import ElementTree

import grozecheck


def test_package_exposes_release_version() -> None:
    assert grozecheck.__version__ == "0.1.0"


def test_committed_svg_examples_are_well_formed_xml() -> None:
    examples = Path(__file__).parents[1] / "examples"

    for name in ("clean-panel.svg", "risky-panel.svg", "invalid-scale.svg"):
        root = ElementTree.parse(examples / name).getroot()
        assert root.tag.endswith("svg")
