import json
import subprocess
from types import SimpleNamespace

import pytest

from app.sandbox import runner


def test_docker_runner_uses_isolated_limits_and_no_mounts(monkeypatch):
    seen = {}

    def fake_run(command, **kwargs):
        seen["command"] = command
        seen["input"] = kwargs["input"]
        return subprocess.CompletedProcess(command, 0, stdout=b'{"total":1,"passed":1,"failed":0,"duration_ms":4,"output":"1 passed"}\n')

    monkeypatch.setattr(runner, "settings", SimpleNamespace(
        sandbox_timeout_seconds=10,
        sandbox_memory_limit="256m",
        sandbox_image="sic-python-sandbox:latest",
    ))
    monkeypatch.setattr(runner.subprocess, "run", fake_run)

    result = runner.run_python_tests("def f(): return 1", "def test_f(): assert True")
    command = seen["command"]
    assert result["passed"] == 1
    assert "--network=none" in command
    assert "--read-only" in command
    assert "--cap-drop=ALL" in command
    assert "--pids-limit=64" in command
    assert "--memory" in command and "256m" in command
    assert not any("docker.sock" in arg or arg == "--volume" for arg in command)
    assert json.loads(seen["input"])["code"] == "def f(): return 1"


def test_runner_reports_missing_docker_cli(monkeypatch):
    monkeypatch.setattr(runner, "settings", SimpleNamespace(
        sandbox_timeout_seconds=10,
        sandbox_memory_limit="256m",
        sandbox_image="sic-python-sandbox:latest",
    ))
    monkeypatch.setattr(
        runner.subprocess,
        "run",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(FileNotFoundError()),
    )
    with pytest.raises(runner.SandboxError, match="Docker CLI"):
        runner.run_python_tests("def f(): pass", "def test_f(): pass")
