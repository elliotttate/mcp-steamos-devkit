from __future__ import annotations

import asyncio
from pathlib import Path

from mcp_steamos_devkit.models import SafetyLevel
from mcp_steamos_devkit.operations import OperationManager
from mcp_steamos_devkit.server import _run_tool, create_server
from mcp_steamos_devkit.state import JsonStore


def test_server_constructs() -> None:
    server = create_server()
    assert server.name == "SteamOS Devkit"


def test_run_tool_persists_compact_operation_summary(tmp_path: Path) -> None:
    operations = OperationManager(JsonStore(tmp_path))
    large_log = "x" * 2000

    response = _run_tool(
        operations,
        "journalctl_tail",
        SafetyLevel.READ_ONLY,
        lambda: {"lines": [large_log, "small"], "device": {"name": "frame"}},
    )

    assert response["result"]["lines"][0] == large_log
    stored = operations.get(response["operation_id"])
    assert stored is not None
    assert stored["result"]["summary"]["lines"]["count"] == 2
    assert stored["result"]["summary"]["lines"]["sample"][0]["truncated"]


def test_confirmation_gated_tool_returns_confirmation_token(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("MCP_STEAMOS_DEVKIT_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("STEAMOS_DEVKIT_CONFIG_DIR", str(tmp_path / "config"))
    server = create_server()

    _, result = asyncio.run(
        server.call_tool("run_remote_command", {"target": "frame", "command": "id"})
    )

    assert result["requires_confirmation"] is True
    assert isinstance(result["confirmation_token"], str)
    assert result["confirmation_token"]
