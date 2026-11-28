import os
import pytest
from unittest.mock import MagicMock, patch
from starlette.testclient import TestClient

# main.py monta StaticFiles(directory="static") con ruta relativa al cwd.
# Los tests corren desde la raíz del proyecto; hay que moverse a app/.
os.chdir(os.path.join(os.path.dirname(__file__), ".."))


SAMPLE_SESSION = {
    "slug": "alumno-01",
    "user": "alumno-01",
    "password": "Xk9mP2nL4q",
    "url": "http://localhost:32768/",
    "status": "running",
    "id": "deadbeef",
    "health": "healthy",
}


@pytest.fixture(autouse=True)
def reset_docker_client():
    import docker_manager
    docker_manager._client = None
    yield
    docker_manager._client = None


@pytest.fixture
def mock_dm():
    with patch.multiple(
        "docker_manager",
        list_sessions=MagicMock(return_value=[SAMPLE_SESSION]),
        create_session=MagicMock(return_value=SAMPLE_SESSION),
        create_sessions_bulk=MagicMock(
            return_value={"created": [SAMPLE_SESSION], "errors": []}
        ),
        start_session=MagicMock(return_value=None),
        stop_session=MagicMock(return_value=None),
        remove_session=MagicMock(return_value=None),
        restart_session=MagicMock(return_value=None),
        get_session=MagicMock(return_value=SAMPLE_SESSION),
        bulk_apply=MagicMock(return_value={"ok": ["alumno-01"], "errors": []}),
    ):
        yield


@pytest.fixture
def client(mock_dm):
    from main import app
    return TestClient(app, raise_server_exceptions=True)


@pytest.fixture
def authed_client(client):
    client.post("/login", data={"username": "admin", "password": "changeme"})
    return client


HTMX = {"HX-Request": "true"}
