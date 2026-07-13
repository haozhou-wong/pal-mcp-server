"""Antigravity-specific CLI agent hooks."""

from __future__ import annotations

from clink.models import ResolvedCLIClient
from clink.parsers.base import ParserError

from .base import AgentOutput, BaseCLIAgent


class AgyAgent(BaseCLIAgent):
    """Antigravity CLI agent with plain-text recovery support."""

    def __init__(self, client: ResolvedCLIClient):
        super().__init__(client)

    def _prompt_argv(self, prompt: str) -> tuple[list[str], list[str]]:
        # Antigravity's print mode requires the prompt as the value of --print
        # (a Go string flag) and ignores stdin entirely.
        return ["--print", prompt], ["--print", "<prompt>"]

    def _recover_from_error(
        self,
        *,
        returncode: int,
        stdout: str,
        stderr: str,
        sanitized_command: list[str],
        duration_seconds: float,
        output_file_content: str | None,
    ) -> AgentOutput | None:
        try:
            parsed = self._parser.parse(stdout, stderr)
        except ParserError:
            return None

        return AgentOutput(
            parsed=parsed,
            sanitized_command=sanitized_command,
            returncode=returncode,
            stdout=stdout,
            stderr=stderr,
            duration_seconds=duration_seconds,
            parser_name=self._parser.name,
            output_file_content=output_file_content,
        )
