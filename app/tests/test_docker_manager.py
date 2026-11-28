"""Tests para docker_manager (Docker client mockeado)."""
import threading
import pytest
from unittest.mock import MagicMock, patch

import docker_manager
from docker_manager import _slugify, _gen_password, _resolve_slug


# ---------------------------------------------------------------------------
# Funciones puras
# ---------------------------------------------------------------------------

class TestSlugify:
    def test_basic(self):
        assert _slugify("alumno") == "alumno"

    def test_accents(self):
        assert _slugify("Ana García") == "ana-garcia"

    def test_spaces_to_dashes(self):
        assert _slugify("alumno 01") == "alumno-01"

    def test_uppercase(self):
        assert _slugify("ALUMNO") == "alumno"

    def test_consecutive_dashes_collapsed(self):
        assert _slugify("a--b") == "a-b"

    def test_leading_trailing_stripped(self):
        assert _slugify("--lab--") == "lab"

    def test_max_length(self):
        result = _slugify("a" * 50)
        assert len(result) == 40

    def test_all_special_chars_fallback(self):
        assert _slugify("!!!") == "lab"

    def test_numbers_preserved(self):
        assert _slugify("alumno-01") == "alumno-01"


class TestGenPassword:
    def test_default_length(self):
        assert len(_gen_password()) == 10

    def test_custom_length(self):
        assert len(_gen_password(16)) == 16

    def test_charset(self):
        import string
        allowed = set(string.ascii_letters + string.digits)
        assert all(c in allowed for c in _gen_password(100))

    def test_uniqueness(self):
        passwords = {_gen_password() for _ in range(20)}
        assert len(passwords) > 15


class TestResolveSlug:
    def test_no_collision(self):
        assert _resolve_slug("ana", existing=set()) == "ana"

    def test_collision_adds_suffix(self):
        assert _resolve_slug("ana", existing={"ana"}) == "ana-2"

    def test_multiple_collisions(self):
        assert _resolve_slug("ana", existing={"ana", "ana-2", "ana-3"}) == "ana-4"

    def test_none_name_generates_lab_prefix(self):
        slug = _resolve_slug(None, existing=set())
        assert slug.startswith("lab-")

    def test_max_collision_raises(self):
        existing = {"ana"} | {f"ana-{i}" for i in range(2, 200)}
        with pytest.raises(ValueError, match="slug único"):
            _resolve_slug("ana", existing=existing)


# ---------------------------------------------------------------------------
# Tests con Docker mockeado
# ---------------------------------------------------------------------------

@pytest.fixture
def mock_docker():
    client = MagicMock()
    docker_manager._client = None
    with patch("docker.from_env", return_value=client):
        yield client
    docker_manager._client = None


def _make_container(slug, status="running", host_port="32768", health="healthy"):
    c = MagicMock()
    c.labels = {
        "dind-lab.managed": "true",
        "dind-lab.slug": slug,
        "dind-lab.user": slug,
        "dind-lab.pass": "testpass",
    }
    c.status = status
    c.short_id = "abc123de"
    c.ports = {"7681/tcp": [{"HostPort": host_port}]}
    c.attrs = {
        "HostConfig": {"PortBindings": {"7681/tcp": [{"HostPort": host_port}]}},
        "State": {"Health": {"Status": health}},
    }
    return c


class TestExistingSlugs:
    def test_empty(self, mock_docker):
        mock_docker.containers.list.return_value = []
        assert docker_manager._existing_slugs() == set()

    def test_with_containers(self, mock_docker):
        mock_docker.containers.list.return_value = [
            _make_container("alumno-01"),
            _make_container("alumno-02"),
        ]
        assert docker_manager._existing_slugs() == {"alumno-01", "alumno-02"}

    def test_excludes_missing_label(self, mock_docker):
        c = MagicMock()
        c.labels = {}
        mock_docker.containers.list.return_value = [c]
        assert docker_manager._existing_slugs() == set()


class TestListSessions:
    def test_sorted_by_slug(self, mock_docker):
        mock_docker.containers.list.return_value = [
            _make_container("zebra"),
            _make_container("alpha"),
        ]
        sessions = docker_manager.list_sessions()
        assert sessions[0]["slug"] == "alpha"
        assert sessions[1]["slug"] == "zebra"

    def test_session_dict_fields(self, mock_docker):
        mock_docker.containers.list.return_value = [_make_container("alumno-01")]
        s = docker_manager.list_sessions()[0]
        assert s["slug"] == "alumno-01"
        assert s["user"] == "alumno-01"
        assert s["password"] == "testpass"
        assert s["status"] == "running"
        assert "url" in s
        assert "id" in s
        assert "health" in s

    def test_session_dict_health_unhealthy(self, mock_docker):
        mock_docker.containers.list.return_value = [_make_container("alumno-01", health="unhealthy")]
        s = docker_manager.list_sessions()[0]
        assert s["health"] == "unhealthy"

    def test_session_dict_health_none_when_missing(self, mock_docker):
        c = _make_container("alumno-01")
        del c.attrs["State"]
        mock_docker.containers.list.return_value = [c]
        s = docker_manager.list_sessions()[0]
        assert s["health"] == "none"


class TestGetSession:
    def test_found(self, mock_docker):
        mock_docker.containers.list.return_value = [_make_container("alumno-01")]
        s = docker_manager.get_session("alumno-01")
        assert s is not None
        assert s["slug"] == "alumno-01"

    def test_not_found(self, mock_docker):
        mock_docker.containers.list.return_value = []
        assert docker_manager.get_session("nobody") is None


class TestSessionOps:
    def test_start_calls_container_start(self, mock_docker):
        c = _make_container("alumno-01")
        mock_docker.containers.list.return_value = [c]
        docker_manager.start_session("alumno-01")
        c.start.assert_called_once()

    def test_stop_calls_container_stop(self, mock_docker):
        c = _make_container("alumno-01")
        mock_docker.containers.list.return_value = [c]
        docker_manager.stop_session("alumno-01")
        c.stop.assert_called_once_with(timeout=5)

    def test_remove_calls_container_remove(self, mock_docker):
        c = _make_container("alumno-01")
        mock_docker.containers.list.return_value = [c]
        docker_manager.remove_session("alumno-01")
        c.remove.assert_called_once_with(force=True)

    def test_restart_calls_container_restart(self, mock_docker):
        c = _make_container("alumno-01")
        mock_docker.containers.list.return_value = [c]
        docker_manager.restart_session("alumno-01")
        c.restart.assert_called_once_with(timeout=5)

    def test_not_found_raises(self, mock_docker):
        mock_docker.containers.list.return_value = []
        with pytest.raises(ValueError, match="no encontrada"):
            docker_manager.start_session("nobody")


class TestBulkApply:
    def test_sequential_success(self):
        calls = []
        result = docker_manager.bulk_apply(["a", "b", "c"], lambda s: calls.append(s))
        assert set(result["ok"]) == {"a", "b", "c"}
        assert result["errors"] == []
        assert calls == ["a", "b", "c"]

    def test_sequential_partial_error(self):
        def op(slug):
            if slug == "b":
                raise ValueError("not found")
        result = docker_manager.bulk_apply(["a", "b", "c"], op)
        assert set(result["ok"]) == {"a", "c"}
        assert len(result["errors"]) == 1

    def test_parallel_success(self):
        seen = set()
        lock = threading.Lock()

        def op(slug):
            with lock:
                seen.add(slug)

        result = docker_manager.bulk_apply(["a", "b", "c"], op, parallel=True)
        assert set(result["ok"]) == {"a", "b", "c"}
        assert seen == {"a", "b", "c"}

    def test_parallel_partial_error(self):
        def op(slug):
            if slug == "b":
                raise ValueError("fail")
        result = docker_manager.bulk_apply(["a", "b", "c"], op, parallel=True)
        assert "a" in result["ok"]
        assert "c" in result["ok"]
        assert len(result["errors"]) == 1

    def test_empty_input(self):
        result = docker_manager.bulk_apply([], lambda s: None)
        assert result == {"ok": [], "errors": []}


class TestCreateSessionsBulk:
    def _mock_create(self, name, *, slug, existing=None):
        return {
            "slug": slug, "user": slug, "password": "x",
            "url": "http://l:1/", "status": "running", "id": "abc",
        }

    def test_creates_expected_count(self, mock_docker):
        mock_docker.containers.list.return_value = []
        with patch("docker_manager.create_session", side_effect=self._mock_create):
            result = docker_manager.create_sessions_bulk("alumno-", 5)
        assert len(result["created"]) == 5
        assert result["errors"] == []

    def test_slugs_are_unique(self, mock_docker):
        mock_docker.containers.list.return_value = []
        slugs_used = []

        def mock_create(name, *, slug, existing=None):
            slugs_used.append(slug)
            return self._mock_create(name, slug=slug)

        with patch("docker_manager.create_session", side_effect=mock_create):
            docker_manager.create_sessions_bulk("alumno-", 5)

        assert len(set(slugs_used)) == 5

    def test_preserves_index_order(self, mock_docker):
        mock_docker.containers.list.return_value = []
        with patch("docker_manager.create_session", side_effect=self._mock_create):
            result = docker_manager.create_sessions_bulk("test-", 5)
        slugs = [s["slug"] for s in result["created"]]
        assert slugs == ["test-01", "test-02", "test-03", "test-04", "test-05"]

    def test_docker_error_goes_to_errors(self, mock_docker):
        mock_docker.containers.list.return_value = []

        def mock_create(name, *, slug, existing=None):
            if "03" in slug:
                raise Exception("Docker timeout")
            return self._mock_create(name, slug=slug)

        with patch("docker_manager.create_session", side_effect=mock_create):
            result = docker_manager.create_sessions_bulk("test-", 5)

        assert len(result["created"]) == 4
        assert len(result["errors"]) == 1

    def test_no_collision_with_preexisting(self, mock_docker):
        existing_container = _make_container("alumno-01")
        mock_docker.containers.list.return_value = [existing_container]

        slugs_used = []

        def mock_create(name, *, slug, existing=None):
            slugs_used.append(slug)
            return self._mock_create(name, slug=slug)

        with patch("docker_manager.create_session", side_effect=mock_create):
            docker_manager.create_sessions_bulk("alumno-", 1)

        # "alumno-01" ya existe → el slug generado debe ser distinto
        assert "alumno-01" not in slugs_used
        assert len(slugs_used) == 1
