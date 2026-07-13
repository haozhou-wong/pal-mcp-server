import asyncio
import shutil
from pathlib import Path

import pytest

from clink.agents.agy import AgyAgent
from clink.agents.base import CLIAgentError
from clink.models import ResolvedCLIClient, ResolvedCLIRole


class DummyProcess:
    def __init__(self, *, stdout: bytes = b"", stderr: bytes = b"", returncode: int = 0):
        self._stdout = stdout
        self._stderr = stderr
        self.returncode = returncode
        self.stdin_payload = None

    async def communicate(self, _input):
        self.stdin_payload = _input
        return self._stdout, self._stderr


@pytest.fixture()
def agy_agent():
    prompt_path = Path("systemprompts/clink/default.txt").resolve()
    role = ResolvedCLIRole(name="default", prompt_path=prompt_path, role_args=[])
    client = ResolvedCLIClient(
        name="agy",
        executable=["agy"],
        internal_args=[],
        config_args=["--sandbox", "--print-timeout", "30m"],
        env={},
        timeout_seconds=30,
        parser="agy_text",
        runner="agy",
        roles={"default": role},
        output_to_file=None,
        working_dir=None,
    )
    return AgyAgent(client), role


async def _run_agent_with_process(monkeypatch, agent, role, process, captured_command=None, prompt="do something"):
    async def fake_create_subprocess_exec(*args, **_kwargs):
        if captured_command is not None:
            captured_command.extend(args)
        return process

    def fake_which(executable_name):
        return f"/usr/bin/{executable_name}"

    monkeypatch.setattr(asyncio, "create_subprocess_exec", fake_create_subprocess_exec)
    monkeypatch.setattr(shutil, "which", fake_which)
    return await agent.run(role=role, prompt=prompt, files=[], images=[])


@pytest.mark.asyncio
async def test_agy_agent_passes_prompt_via_print_flag(monkeypatch, agy_agent):
    agent, role = agy_agent
    process = DummyProcess(stdout=b"4", returncode=0)
    captured_command: list[str] = []

    result = await _run_agent_with_process(monkeypatch, agent, role, process, captured_command)

    # Antigravity ignores stdin; the prompt must be the value of --print.
    assert captured_command[-2:] == ["--print", "do something"]
    assert "--sandbox" in captured_command
    assert process.stdin_payload is None
    # The prompt must not leak into the sanitized command used for metadata.
    assert "do something" not in result.sanitized_command
    assert "<prompt>" in result.sanitized_command


@pytest.mark.asyncio
async def test_agy_agent_masks_only_prompt_position(monkeypatch, agy_agent):
    agent, role = agy_agent
    process = DummyProcess(stdout=b"ok", returncode=0)
    captured_command: list[str] = []

    result = await _run_agent_with_process(monkeypatch, agent, role, process, captured_command, prompt="--sandbox")

    # A prompt colliding with a real flag is still delivered verbatim...
    assert captured_command[-2:] == ["--print", "--sandbox"]
    # ...and sanitization masks only the prompt position, not the real flag.
    assert result.sanitized_command[-2:] == ["--print", "<prompt>"]
    assert "--sandbox" in result.sanitized_command


@pytest.mark.asyncio
async def test_agy_agent_wraps_launch_value_error(monkeypatch, agy_agent):
    agent, role = agy_agent

    async def raise_value_error(*_args, **_kwargs):
        raise ValueError("embedded null byte")

    monkeypatch.setattr(asyncio, "create_subprocess_exec", raise_value_error)
    monkeypatch.setattr(shutil, "which", lambda name: f"/usr/bin/{name}")

    with pytest.raises(CLIAgentError):
        await agent.run(role=role, prompt="a\x00b", files=[], images=[])


@pytest.mark.asyncio
async def test_agy_agent_recovers_text_stdout(monkeypatch, agy_agent):
    agent, role = agy_agent
    process = DummyProcess(stdout=b"Finished anyway", stderr=b"warning", returncode=124)

    result = await _run_agent_with_process(monkeypatch, agent, role, process)

    assert result.returncode == 124
    assert result.parsed.content == "Finished anyway"
    assert result.parsed.metadata["stderr"] == "warning"


@pytest.mark.asyncio
async def test_agy_agent_propagates_empty_stdout(monkeypatch, agy_agent):
    agent, role = agy_agent
    process = DummyProcess(stderr=b"fatal", returncode=1)

    with pytest.raises(CLIAgentError):
        await _run_agent_with_process(monkeypatch, agent, role, process)
