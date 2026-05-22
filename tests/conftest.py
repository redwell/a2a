import importlib.util
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
STARTER = ROOT / "a2a-tutorial-starter"


def _load_module(name: str, file_path: Path):
    agent_dir = str(file_path.parent)
    if agent_dir not in sys.path:
        sys.path.insert(0, agent_dir)
    spec = importlib.util.spec_from_file_location(name, file_path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def remote_client():
    os.environ["MOCK_LLM"] = "true"
    remote_main = _load_module(
        "remote_main",
        STARTER / "agent_remote" / "main.py",
    )
    remote_main.clear_logs()
    yield TestClient(remote_main.app)
    remote_main.clear_logs()


@pytest.fixture
def local_client():
    os.environ["MOCK_LLM"] = "true"
    local_main = _load_module(
        "local_main",
        STARTER / "agent_local" / "main.py",
    )
    local_main.clear_logs()
    local_main._processing = False
    local_main._latest_reply = None
    yield TestClient(local_main.app), local_main
    local_main.clear_logs()
    local_main._processing = False
    local_main._latest_reply = None
