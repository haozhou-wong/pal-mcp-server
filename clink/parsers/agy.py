"""Parser for Antigravity CLI print-mode output."""

from __future__ import annotations

from .base import BaseParser, ParsedCLIResponse, ParserError


class AgyTextParser(BaseParser):
    """Parse stdout produced by `agy --print`."""

    name = "agy_text"

    def parse(self, stdout: str, stderr: str) -> ParsedCLIResponse:
        content = (stdout or "").strip()
        if not content:
            raise ParserError("Antigravity CLI returned empty stdout while text output was expected")
        if content.startswith("Error:"):
            raise ParserError(f"Antigravity CLI reported an error: {content}")

        metadata: dict[str, str] = {}
        stderr_text = (stderr or "").strip()
        if stderr_text:
            metadata["stderr"] = stderr_text

        return ParsedCLIResponse(content=content, metadata=metadata)
