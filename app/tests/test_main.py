"""Tests para los endpoints FastAPI."""
import pytest
from unittest.mock import patch

HTMX = {"HX-Request": "true"}
SAMPLE_SESSION = {
    "slug": "alumno-01",
    "user": "alumno-01",
    "password": "Xk9mP2nL4q",
    "url": "http://localhost:32768/",
    "status": "running",
    "id": "deadbeef",
    "health": "healthy",
}


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class TestAuth:
    def test_login_page_renders(self, client):
        resp = client.get("/login")
        assert resp.status_code == 200
        assert "login" in resp.text.lower() or "iniciar" in resp.text.lower()

    def test_login_success_redirects(self, client):
        resp = client.post(
            "/login",
            data={"username": "admin", "password": "changeme"},
            follow_redirects=False,
        )
        assert resp.status_code == 303
        assert resp.headers["location"] == "/"

    def test_login_wrong_password(self, client):
        resp = client.post("/login", data={"username": "admin", "password": "wrong"})
        assert resp.status_code == 401
        assert "incorrectos" in resp.text

    def test_login_redirects_when_already_authed(self, authed_client):
        resp = authed_client.get("/login", follow_redirects=False)
        assert resp.status_code == 302
        assert resp.headers["location"] == "/"

    def test_logout_clears_session(self, authed_client):
        authed_client.get("/logout", follow_redirects=False)
        resp = authed_client.get("/", follow_redirects=False)
        assert resp.status_code == 302
        assert "/login" in resp.headers["location"]

    def test_protected_route_requires_login(self, client):
        resp = client.get("/", follow_redirects=False)
        assert resp.status_code == 302
        assert "/login" in resp.headers["location"]

    def test_static_files_public(self, client):
        resp = client.get("/static/style.css")
        assert resp.status_code == 200


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

class TestDashboard:
    def test_dashboard_renders(self, authed_client):
        resp = authed_client.get("/")
        assert resp.status_code == 200
        assert "dind-lab" in resp.text


# ---------------------------------------------------------------------------
# Sessions API
# ---------------------------------------------------------------------------

class TestSessionsAPI:
    def test_list_returns_json(self, authed_client):
        resp = authed_client.get("/sessions")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert data[0]["slug"] == "alumno-01"

    def test_partial_returns_tbody(self, authed_client):
        resp = authed_client.get("/sessions/partial")
        assert resp.status_code == 200
        assert "tbody" in resp.text

    def test_export_csv_format(self, authed_client):
        resp = authed_client.get("/sessions/export.csv")
        assert resp.status_code == 200
        assert "text/csv" in resp.headers["content-type"]
        assert "attachment" in resp.headers["content-disposition"]
        lines = resp.text.strip().splitlines()
        assert lines[0] == "slug,user,password,url,status"
        assert "alumno-01" in lines[1]

    def test_create_json_response(self, authed_client):
        resp = authed_client.post("/sessions", data={"name": "test"})
        assert resp.status_code == 200
        assert resp.json()["slug"] == "alumno-01"

    def test_create_htmx_response(self, authed_client):
        resp = authed_client.post("/sessions", data={"name": "test"}, headers=HTMX)
        assert resp.status_code == 200
        assert "tbody" in resp.text
        assert "alumno-01" in resp.text

    def test_create_error_htmx_shows_message(self, authed_client, mock_dm):
        import docker_manager
        docker_manager.create_session.side_effect = Exception("Image not found")
        resp = authed_client.post("/sessions", data={"name": "test"}, headers=HTMX)
        assert resp.status_code == 200
        assert "Image not found" in resp.text

    def test_create_error_json_returns_500(self, authed_client, mock_dm):
        import docker_manager
        docker_manager.create_session.side_effect = RuntimeError("Docker error")
        resp = authed_client.post("/sessions", data={"name": "test"})
        assert resp.status_code == 500

    def test_create_value_error_json_returns_404(self, authed_client, mock_dm):
        import docker_manager
        docker_manager.create_session.side_effect = ValueError("not found")
        resp = authed_client.post("/sessions", data={"name": "test"})
        assert resp.status_code == 404

    def test_start_htmx(self, authed_client):
        resp = authed_client.post("/sessions/alumno-01/start", headers=HTMX)
        assert resp.status_code == 200
        assert "activada" in resp.text

    def test_start_json(self, authed_client):
        resp = authed_client.post("/sessions/alumno-01/start")
        assert resp.json() == {"status": "started", "slug": "alumno-01"}

    def test_stop_htmx(self, authed_client):
        resp = authed_client.post("/sessions/alumno-01/stop", headers=HTMX)
        assert "detenida" in resp.text

    def test_stop_json(self, authed_client):
        resp = authed_client.post("/sessions/alumno-01/stop")
        assert resp.json() == {"status": "stopped", "slug": "alumno-01"}

    def test_restart_htmx(self, authed_client):
        resp = authed_client.post("/sessions/alumno-01/restart", headers=HTMX)
        assert resp.status_code == 200
        assert "reiniciada" in resp.text

    def test_restart_json(self, authed_client):
        resp = authed_client.post("/sessions/alumno-01/restart")
        assert resp.json() == {"status": "restarted", "slug": "alumno-01"}

    def test_delete_htmx(self, authed_client):
        resp = authed_client.delete("/sessions/alumno-01", headers=HTMX)
        assert resp.status_code == 200
        assert "eliminada" in resp.text

    def test_delete_json(self, authed_client):
        resp = authed_client.delete("/sessions/alumno-01")
        assert resp.json() == {"status": "removed", "slug": "alumno-01"}

    def test_export_csv_slugs_filter(self, authed_client, mock_dm):
        import docker_manager
        docker_manager.list_sessions.return_value = [
            {**SAMPLE_SESSION, "slug": "alumno-01"},
            {**SAMPLE_SESSION, "slug": "alumno-02"},
        ]
        resp = authed_client.get("/sessions/export.csv?slugs=alumno-01")
        assert resp.status_code == 200
        lines = resp.text.strip().splitlines()
        assert len(lines) == 2  # header + 1 row
        assert "alumno-01" in lines[1]
        assert "alumno-02" not in resp.text


# ---------------------------------------------------------------------------
# Bulk API
# ---------------------------------------------------------------------------

class TestBulkAPI:
    def test_bulk_create_htmx(self, authed_client):
        resp = authed_client.post(
            "/sessions/bulk", data={"prefix": "test-", "count": "5"}, headers=HTMX
        )
        assert resp.status_code == 200
        assert "sesión" in resp.text

    def test_bulk_create_count_too_high(self, authed_client):
        resp = authed_client.post("/sessions/bulk", data={"prefix": "t-", "count": "200"})
        assert resp.status_code == 422

    def test_bulk_create_count_zero(self, authed_client):
        resp = authed_client.post("/sessions/bulk", data={"prefix": "t-", "count": "0"})
        assert resp.status_code == 422

    def test_bulk_start_htmx(self, authed_client):
        resp = authed_client.post(
            "/sessions/bulk-start", data={"slugs": "alumno-01"}, headers=HTMX
        )
        assert resp.status_code == 200
        assert "activada" in resp.text

    def test_bulk_stop_htmx(self, authed_client):
        resp = authed_client.post(
            "/sessions/bulk-stop", data={"slugs": "alumno-01"}, headers=HTMX
        )
        assert resp.status_code == 200
        assert "detenida" in resp.text

    def test_bulk_delete_htmx(self, authed_client):
        resp = authed_client.post(
            "/sessions/bulk-delete", data={"slugs": "alumno-01"}, headers=HTMX
        )
        assert resp.status_code == 200
        assert "eliminada" in resp.text

    def test_bulk_plural_message(self, authed_client, mock_dm):
        import docker_manager
        docker_manager.bulk_apply.return_value = {"ok": ["a", "b", "c"], "errors": []}
        resp = authed_client.post(
            "/sessions/bulk-stop", data={"slugs": "a,b,c"}, headers=HTMX
        )
        assert "3 sesiones detenidas" in resp.text

    def test_bulk_singular_message(self, authed_client):
        resp = authed_client.post(
            "/sessions/bulk-stop", data={"slugs": "alumno-01"}, headers=HTMX
        )
        assert "1 sesión detenida" in resp.text

    def test_bulk_error_in_message(self, authed_client, mock_dm):
        import docker_manager
        docker_manager.bulk_apply.return_value = {
            "ok": ["a"],
            "errors": ["Session 'b' not found"],
        }
        resp = authed_client.post(
            "/sessions/bulk-stop", data={"slugs": "a,b"}, headers=HTMX
        )
        assert "1 con error" in resp.text

    def test_bulk_json_response(self, authed_client):
        resp = authed_client.post("/sessions/bulk-stop", data={"slugs": "alumno-01"})
        assert resp.status_code == 200
        data = resp.json()
        assert "ok" in data
        assert "errors" in data


# ---------------------------------------------------------------------------
# _plural_msg helper
# ---------------------------------------------------------------------------

class TestPluralMsg:
    def test_singular(self):
        from main import _plural_msg
        assert _plural_msg(1, "creada") == "1 sesión creada."

    def test_plural(self):
        from main import _plural_msg
        assert _plural_msg(5, "detenida") == "5 sesiones detenidas."

    def test_zero_uses_plural(self):
        from main import _plural_msg
        assert _plural_msg(0, "eliminada") == "0 sesiones eliminadas."


# ---------------------------------------------------------------------------
# Portal del aprendiz
# ---------------------------------------------------------------------------

class TestPortal:
    def test_portal_page_renders(self, client):
        resp = client.get("/portal")
        assert resp.status_code == 200

    def test_portal_prefill_slug(self, client):
        resp = client.get("/portal?slug=alumno-01")
        assert "alumno-01" in resp.text

    def test_portal_login_success(self, client, mock_dm):
        import docker_manager
        docker_manager.get_session.return_value = {
            **SAMPLE_SESSION,
            "password": "testpass",
            "status": "running",
        }
        resp = client.post("/portal", data={"slug": "alumno-01", "password": "testpass"})
        assert resp.status_code == 200
        assert "abriendo" in resp.text.lower() or "connecting" in resp.text.lower()

    def test_portal_session_not_found(self, client, mock_dm):
        import docker_manager
        docker_manager.get_session.return_value = None
        resp = client.post("/portal", data={"slug": "nobody", "password": "x"})
        assert resp.status_code == 401
        assert "no encontrada" in resp.text

    def test_portal_session_not_running(self, client, mock_dm):
        import docker_manager
        docker_manager.get_session.return_value = {**SAMPLE_SESSION, "status": "exited"}
        resp = client.post("/portal", data={"slug": "alumno-01", "password": "x"})
        assert resp.status_code == 401
        assert "activa" in resp.text

    def test_portal_wrong_password(self, client, mock_dm):
        import docker_manager
        docker_manager.get_session.return_value = {
            **SAMPLE_SESSION,
            "password": "correct",
            "status": "running",
        }
        resp = client.post("/portal", data={"slug": "alumno-01", "password": "wrong"})
        assert resp.status_code == 401
        assert "incorrecta" in resp.text


# ---------------------------------------------------------------------------
# ForwardAuth de Traefik
# ---------------------------------------------------------------------------

class TestForwardAuth:
    def test_admin_has_access_to_any_slug(self, authed_client):
        resp = authed_client.get("/s/auth", headers={"X-Forwarded-Uri": "/s/alumno-01"})
        assert resp.status_code == 200

    def test_learner_valid_slug(self, client, mock_dm):
        import docker_manager
        docker_manager.get_session.return_value = {
            **SAMPLE_SESSION,
            "password": "testpass",
            "status": "running",
        }
        client.post("/portal", data={"slug": "alumno-01", "password": "testpass"})
        resp = client.get("/s/auth", headers={"X-Forwarded-Uri": "/s/alumno-01"})
        assert resp.status_code == 200

    def test_learner_wrong_slug_redirects(self, client, mock_dm):
        import docker_manager
        docker_manager.get_session.return_value = {
            **SAMPLE_SESSION,
            "password": "testpass",
            "status": "running",
        }
        client.post("/portal", data={"slug": "alumno-01", "password": "testpass"})
        resp = client.get(
            "/s/auth",
            headers={"X-Forwarded-Uri": "/s/otro-slug"},
            follow_redirects=False,
        )
        assert resp.status_code == 302
        assert "portal" in resp.headers["location"]

    def test_no_session_redirects_to_portal(self, client):
        resp = client.get(
            "/s/auth",
            headers={"X-Forwarded-Uri": "/s/alumno-01"},
            follow_redirects=False,
        )
        assert resp.status_code == 302
        assert "portal" in resp.headers["location"]

    def test_bad_uri_returns_403(self, client):
        resp = client.get("/s/auth", headers={"X-Forwarded-Uri": "/bad/path"})
        assert resp.status_code == 403
