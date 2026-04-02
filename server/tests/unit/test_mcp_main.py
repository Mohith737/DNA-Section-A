from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.mcp import main as mcp_main


class _DummyServer:
    def __init__(self) -> None:
        self.transport: str | None = None

    def run(self, *, transport: str) -> None:
        self.transport = transport


def test_main_blocks_mcp_in_production_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        env="production",
        mcp_allow_in_production=False,
        mcp_server_name="dna",
    )
    monkeypatch.setattr(mcp_main, "get_settings", lambda: settings)

    called = {"value": False}

    def _never_called(*, server_name: str) -> _DummyServer:
        called["value"] = True
        return _DummyServer()

    monkeypatch.setattr(mcp_main, "create_mcp_server", _never_called)

    with pytest.raises(RuntimeError):
        mcp_main.main()

    assert called["value"] is False


def test_main_runs_stdio_when_mcp_enabled_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        env="production",
        mcp_allow_in_production=True,
        mcp_server_name="dna",
    )
    monkeypatch.setattr(mcp_main, "get_settings", lambda: settings)

    server = _DummyServer()
    monkeypatch.setattr(mcp_main, "create_mcp_server", lambda *, server_name: server)

    mcp_main.main()

    assert server.transport == "stdio"


def test_main_runs_stdio_in_non_production(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        env="development",
        mcp_allow_in_production=False,
        mcp_server_name="dna",
    )
    monkeypatch.setattr(mcp_main, "get_settings", lambda: settings)

    server = _DummyServer()
    monkeypatch.setattr(mcp_main, "create_mcp_server", lambda *, server_name: server)

    mcp_main.main()

    assert server.transport == "stdio"
