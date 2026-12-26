import json
import os
import shutil
import socket
import subprocess
from pathlib import Path

import pytest

from ha_theme_kit.inventory import dev_onboarding
from ha_theme_kit.inventory.dev_instance import DevInstance, dev_instance_url

DEV_SERVER = Path(__file__).resolve().parents[2] / "scripts" / "dev-server"
CREDENTIALS = "HA_DEV_URL=http://localhost:9001\nHA_DEV_USERNAME=dev\nHA_DEV_PASSWORD=dev\n"


@pytest.fixture(autouse=True)
def no_port(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HA_DEV_PORT", raising=False)


@pytest.fixture
def credentials(tmp_path: Path) -> Path:
    path = tmp_path / "credentials.env"
    path.write_text(CREDENTIALS)
    return path


def free_port() -> int:
    with socket.create_server(("", 0)) as server:
        return server.getsockname()[1]


@pytest.fixture
def project(tmp_path: Path, socket_enabled: None) -> Path:
    """A copy of the script next to a `hass` that records the port it was started with."""
    project = tmp_path / "project"
    binaries = project / ".venv" / "bin"
    binaries.mkdir(parents=True)
    (binaries / "python").symlink_to(shutil.which("python3") or "")
    (binaries / "hass").write_text('#!/bin/sh\necho "$SETUP_PORT" > started\n')
    (binaries / "hass").chmod(0o755)
    (project / "scripts").mkdir()
    shutil.copy(DEV_SERVER, project / "scripts" / "dev-server")
    (project / "custom_components" / "ha_anthropic_theme").mkdir(parents=True)
    storage = project / "dev" / "config" / ".storage"
    storage.mkdir(parents=True)
    (storage / "http").write_text(json.dumps({"data": {"stable": {"server_port": 8123}}}))
    return project


def run_dev_server(project: Path, port: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [project / "scripts" / "dev-server"],
        env={**os.environ, "HA_DEV_PORT": port},
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )


def test_the_default_port_is_the_one_of_home_assistant() -> None:
    assert dev_instance_url() == "http://localhost:8123"


def test_the_onboarding_posts_to_the_chosen_port(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HA_DEV_PORT", "9002")
    requested = []

    def refuse(request: object) -> None:
        requested.append(request.full_url)
        raise ConnectionRefusedError

    monkeypatch.setattr(dev_onboarding.urllib.request, "urlopen", refuse)
    with pytest.raises(ConnectionRefusedError):
        dev_onboarding.onboard()
    assert requested == ["http://localhost:9002/api/onboarding/users"]


def test_the_credentials_keep_the_port_unless_another_is_chosen(
    credentials: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert DevInstance.from_credentials_file(credentials).url == "http://localhost:9001"
    monkeypatch.setenv("HA_DEV_PORT", "9002")
    assert DevInstance.from_credentials_file(credentials).url == "http://localhost:9002"


@pytest.mark.skipif(shutil.which("rsync") is None, reason="the script needs rsync")
def test_the_server_starts_on_the_chosen_port_whatever_was_stored(project: Path) -> None:
    port = str(free_port())
    finished = run_dev_server(project, port)
    assert finished.returncode == 0, finished.stderr
    assert (project / "started").read_text().strip() == port
    assert not (project / "dev" / "config" / ".storage" / "http").exists()


@pytest.mark.parametrize("port", ["taken", "not-a-port", "70000"])
def test_the_server_refuses_a_port_it_cannot_use(project: Path, port: str) -> None:
    with socket.create_server(("", 0)) as server:
        chosen = str(server.getsockname()[1]) if port == "taken" else port
        finished = run_dev_server(project, chosen)
    assert finished.returncode == 1
    assert "HA_DEV_PORT" in finished.stderr
    assert not (project / "started").exists()
