"""
Panel de control de dind-lab.

Auth: sesión firmada (cookie), pantalla /login propia.
Middleware: SessionMiddleware (outer) → RequireLoginMiddleware (inner).

Rutas públicas : /login, /portal, /s/auth, /static/*
Rutas protegidas (todo lo demás):
  GET  /                        Dashboard HTML
  GET  /sessions/partial        Partial <tbody> para HTMX
  GET  /sessions                JSON: lista de sesiones
  GET  /sessions/export.csv     Descarga CSV con credenciales (acepta ?slugs=a,b)
  POST /sessions                Crear sesión individual
  POST /sessions/bulk           Crear sesiones en masa
  POST /sessions/bulk-start     Activar sesiones seleccionadas
  POST /sessions/bulk-stop      Detener sesiones seleccionadas
  POST /sessions/bulk-delete    Eliminar sesiones seleccionadas
  POST /sessions/{slug}/start   Activar
  POST /sessions/{slug}/stop    Desactivar
  POST /sessions/{slug}/restart Reiniciar
  DELETE /sessions/{slug}       Eliminar
  GET  /logout                  Cerrar sesión
  GET  /portal                  Portal del aprendiz (login)
  POST /portal                  Validar credencial de aprendiz (rate-limited)
  GET  /s/auth                  ForwardAuth para Traefik (valida cookie de sesión)
"""
import csv
import io
import logging
import re
import secrets as secrets_module
from typing import Annotated, Callable, Optional

import docker.errors
from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.sessions import SessionMiddleware

import config
import docker_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s — %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger("dind_lab")

limiter = Limiter(key_func=get_remote_address)

app = FastAPI(title="dind-lab", docs_url=None, redoc_url=None)
app.state.limiter = limiter
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


async def _rate_limit_handler(request: Request, exc: RateLimitExceeded):
    logger.warning("rate_limited path=%s ip=%s", request.url.path, getattr(request.client, "host", "?"))
    path = request.url.path
    if path == "/portal":
        return templates.TemplateResponse(
            request,
            "portal.html",
            {"error": "Demasiados intentos. Espera un momento e intenta de nuevo."},
            status_code=429,
        )
    return Response(status_code=429, content="Too many requests")


app.add_exception_handler(RateLimitExceeded, _rate_limit_handler)

# SessionMiddleware se agrega último → queda más externo → corre antes que RequireLogin
class RequireLoginMiddleware(BaseHTTPMiddleware):
    _OPEN = {"/login", "/portal", "/s/auth"}

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path in self._OPEN or path.startswith("/static/"):
            return await call_next(request)
        if not request.session.get("user"):
            return RedirectResponse("/login", status_code=302)
        return await call_next(request)


app.add_middleware(RequireLoginMiddleware)
app.add_middleware(SessionMiddleware, secret_key=config.SECRET_KEY, https_only=False)


def _is_htmx(request: Request) -> bool:
    return request.headers.get("HX-Request") == "true"


def _table_response(request: Request, message: str = "", error: bool = False, download_url: str = ""):
    sessions = docker_manager.list_sessions()
    return templates.TemplateResponse(
        request,
        "_sessions_table.html",
        {"sessions": sessions, "message": message, "error": error, "download_url": download_url},
    )


def _handle_docker_error(exc: Exception) -> HTTPException:
    if isinstance(exc, ValueError):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, docker.errors.ImageNotFound):
        return HTTPException(
            status_code=503,
            detail=(
                f"Imagen '{config.SESSION_IMAGE}' no encontrada. "
                "Ejecuta: docker build -t dind-lab-session:latest ./session-image"
            ),
        )
    return HTTPException(status_code=500, detail=str(exc))


def _respond(
    request: Request,
    *,
    action: Callable,
    ok_msg: Callable,
    json_val: Callable | None = None,
):
    """Ejecuta action() y devuelve tabla HTMX o JSON según el caller."""
    try:
        result = action()
    except Exception as exc:
        if _is_htmx(request):
            return _table_response(request, message=str(exc), error=True)
        raise _handle_docker_error(exc)
    if _is_htmx(request):
        return _table_response(request, message=ok_msg(result))
    return json_val(result) if json_val else result


def _plural_msg(n: int, participle: str) -> str:
    if n == 1:
        return f"1 sesión {participle}."
    return f"{n} sesiones {participle}s."


def _bulk_response(
    request: Request,
    slugs_csv: str,
    op: Callable,
    participle: str,
    *,
    parallel: bool = False,
):
    slug_list = [s.strip() for s in slugs_csv.split(",") if s.strip()]
    result = docker_manager.bulk_apply(slug_list, op, parallel=parallel)
    n, e = len(result["ok"]), len(result["errors"])
    msg = _plural_msg(n, participle)
    if e:
        msg += f" {e} con error."
    if _is_htmx(request):
        return _table_response(request, message=msg, error=bool(result["errors"]))
    return result


@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    if request.session.get("user"):
        return RedirectResponse("/", status_code=302)
    return templates.TemplateResponse(request, "login.html", {})


@app.post("/login")
async def login_post(
    request: Request,
    username: Annotated[str, Form()],
    password: Annotated[str, Form()],
):
    username_ok = secrets_module.compare_digest(
        username.encode(), config.ADMIN_USER.encode()
    )
    password_ok = secrets_module.compare_digest(
        password.encode(), config.ADMIN_PASSWORD.encode()
    )
    if username_ok and password_ok:
        logger.info("login_success user=%s ip=%s", username, getattr(request.client, "host", "?"))
        request.session["user"] = username
        return RedirectResponse("/", status_code=303)
    logger.warning("login_failed user=%s ip=%s", username, getattr(request.client, "host", "?"))
    return templates.TemplateResponse(
        request,
        "login.html",
        {"error": "Usuario o contraseña incorrectos"},
        status_code=401,
    )


@app.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


_SLUG_RE = re.compile(r"^/s/([^/?#]+)")


@app.get("/s/auth")
async def session_forwardauth(request: Request):
    forwarded_uri = request.headers.get("X-Forwarded-Uri", "")
    match = _SLUG_RE.match(forwarded_uri)
    if not match:
        return Response(status_code=403)
    slug = match.group(1)

    if request.session.get("user"):
        return Response(status_code=200)

    if request.session.get("learner_slug") == slug:
        return Response(status_code=200)

    # Location absoluto al dominio público: la petición de forwardAuth llega con
    # Host interno (app:8000), así que un redirect relativo resolvería contra ese
    # host y el navegador acabaría en http://app:8000/portal (inaccesible).
    return RedirectResponse(
        f"https://{config.DOMAIN}/portal?slug={slug}", status_code=302
    )


@app.get("/portal", response_class=HTMLResponse)
async def portal_page(request: Request, slug: Optional[str] = None):
    return templates.TemplateResponse(request, "portal.html", {"prefill_slug": slug or ""})


@app.post("/portal", response_class=HTMLResponse)
@limiter.limit("10/minute")
async def portal_post(
    request: Request,
    slug: Annotated[str, Form()],
    password: Annotated[str, Form()],
):
    session = docker_manager.get_session(slug.strip())
    if session is None:
        logger.warning("portal_failed reason=not_found slug=%s ip=%s", slug.strip(), getattr(request.client, "host", "?"))
        return templates.TemplateResponse(
            request,
            "portal.html",
            {"error": "Sesión no encontrada. Verifica tu nombre de usuario."},
            status_code=401,
        )
    if session["status"] != "running":
        logger.warning("portal_failed reason=not_running slug=%s ip=%s", slug.strip(), getattr(request.client, "host", "?"))
        return templates.TemplateResponse(
            request,
            "portal.html",
            {"error": "Tu sesión no está activa. Pide al instructor que la active."},
            status_code=401,
        )
    if not secrets_module.compare_digest(password.encode(), session["password"].encode()):
        logger.warning("portal_failed reason=wrong_password slug=%s ip=%s", slug.strip(), getattr(request.client, "host", "?"))
        return templates.TemplateResponse(
            request,
            "portal.html",
            {"error": "Contraseña incorrecta. Intenta de nuevo.", "prefill_slug": slug.strip()},
            status_code=401,
        )

    request.session["learner_slug"] = slug.strip()

    return templates.TemplateResponse(
        request,
        "portal.html",
        {
            "connecting": True,
            "session_url": session["url"],
            "slug": slug.strip(),
        },
    )


@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {"username": request.session.get("user", "admin")},
    )


@app.get("/sessions/partial", response_class=HTMLResponse)
async def sessions_partial(request: Request):
    return _table_response(request)


@app.get("/sessions")
async def api_list():
    return docker_manager.list_sessions()


@app.get("/sessions/export.csv")
async def api_export_csv(slugs: Optional[str] = None):
    all_sessions = docker_manager.list_sessions()
    if slugs:
        slug_set = {s.strip() for s in slugs.split(",") if s.strip()}
        sessions = [s for s in all_sessions if s["slug"] in slug_set]
    else:
        sessions = all_sessions
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["slug", "user", "password", "url", "status"])
    for s in sessions:
        writer.writerow([s["slug"], s["user"], s["password"], s["url"], s["status"]])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=dind-lab-sesiones.csv"},
    )


@app.post("/sessions")
async def api_create(
    request: Request,
    name: Annotated[Optional[str], Form()] = None,
):
    return _respond(
        request,
        action=lambda: docker_manager.create_session(name),
        ok_msg=lambda s: f"Sesión '{s['slug']}' creada.",
    )


@app.post("/sessions/bulk")
async def api_create_bulk(
    request: Request,
    prefix: Annotated[str, Form()],
    count: Annotated[int, Form()],
):
    if count < 1 or count > 100:
        raise HTTPException(status_code=422, detail="count debe estar entre 1 y 100")

    try:
        result = docker_manager.create_sessions_bulk(prefix, count)
    except Exception as exc:
        if _is_htmx(request):
            return _table_response(request, message=str(exc), error=True)
        raise _handle_docker_error(exc)

    n_ok = len(result["created"])
    n_err = len(result["errors"])
    msg = _plural_msg(n_ok, "creada")
    if n_err:
        msg += f" {n_err} con error."

    if _is_htmx(request):
        slugs_created = [s["slug"] for s in result["created"]]
        download_url = (
            f"/sessions/export.csv?slugs={','.join(slugs_created)}"
            if slugs_created else ""
        )
        return _table_response(request, message=msg, download_url=download_url)
    return result


@app.post("/sessions/bulk-start")
async def api_bulk_start(request: Request, slugs: Annotated[str, Form()]):
    return _bulk_response(request, slugs, docker_manager.start_session, "activada")


@app.post("/sessions/bulk-stop")
async def api_bulk_stop(request: Request, slugs: Annotated[str, Form()]):
    return _bulk_response(
        request, slugs, docker_manager.stop_session, "detenida", parallel=True
    )


@app.post("/sessions/bulk-delete")
async def api_bulk_delete(request: Request, slugs: Annotated[str, Form()]):
    return _bulk_response(request, slugs, docker_manager.remove_session, "eliminada")


@app.post("/sessions/{slug}/restart")
async def api_restart(slug: str, request: Request):
    return _respond(
        request,
        action=lambda: docker_manager.restart_session(slug),
        ok_msg=lambda _: f"'{slug}' reiniciada.",
        json_val=lambda _: {"status": "restarted", "slug": slug},
    )


@app.post("/sessions/{slug}/start")
async def api_start(slug: str, request: Request):
    return _respond(
        request,
        action=lambda: docker_manager.start_session(slug),
        ok_msg=lambda _: f"'{slug}' activada.",
        json_val=lambda _: {"status": "started", "slug": slug},
    )


@app.post("/sessions/{slug}/stop")
async def api_stop(slug: str, request: Request):
    return _respond(
        request,
        action=lambda: docker_manager.stop_session(slug),
        ok_msg=lambda _: f"'{slug}' detenida.",
        json_val=lambda _: {"status": "stopped", "slug": slug},
    )


@app.delete("/sessions/{slug}")
async def api_remove(slug: str, request: Request):
    return _respond(
        request,
        action=lambda: docker_manager.remove_session(slug),
        ok_msg=lambda _: f"'{slug}' eliminada.",
        json_val=lambda _: {"status": "removed", "slug": slug},
    )
