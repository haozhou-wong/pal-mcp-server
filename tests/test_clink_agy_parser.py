"""Tests for the Antigravity CLI text parser."""

import pytest

from clink.parsers.agy import AgyTextParser
from clink.parsers.base import ParserError


def test_agy_parser_success():
    parser = AgyTextParser()

    parsed = parser.parse(stdout="\nHello from Antigravity\n", stderr="")

    assert parsed.content == "Hello from Antigravity"
    assert parsed.metadata == {}


def test_agy_parser_preserves_stderr_metadata():
    parser = AgyTextParser()

    parsed = parser.parse(stdout="Done", stderr="warning: using cached context\n")

    assert parsed.content == "Done"
    assert parsed.metadata["stderr"] == "warning: using cached context"


def test_agy_parser_requires_stdout():
    parser = AgyTextParser()

    with pytest.raises(ParserError):
        parser.parse(stdout="   ", stderr="warning")


def test_agy_parser_treats_print_mode_error_as_failure():
    parser = AgyTextParser()

    with pytest.raises(ParserError, match="timed out waiting for response"):
        parser.parse(stdout="Error: timed out waiting for response\n", stderr="")
