"""
Gestión de contenedores de sesión.

Cada sesión es un contenedor docker:dind+ttyd con:
  - Aislamiento real (dockerd propio, --privileged)
  - Labels de Traefik para routing por sub-path /s/<slug>/
  - Credencial embebida en la variable de entorno TTYD_CREDENTIAL
  - Metadatos almacenados como labels del contenedor (sin BD)
"""
import logging
import re
import secrets
import string
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Callable, Optional

import docker

import config

logger = logging.getLogger("dind_lab.docker")

_client: docker.DockerClient | None = None


def _get_client() -> docker.DockerClient:
    global _client
    if _client is None:
        _client = docker.from_env()
    return _client


LABEL_MANAGED = "dind-lab.managed"
LABEL_SLUG = "dind-lab.slug"
LABEL_USER = "dind-lab.user"
LABEL_PASS = "dind-lab.pass"
CONTAINER_PREFIX = "dindlab-"


def _gen_password(length: int = 10) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _slugify(name: str) -> str:
    """Convierte un nombre libre en un slug URL-seguro (a-z0-9-)."""
    name = unicodedata.normalize("NFKD", name)
    name = "".join(c for c in name if not unicodedata.combining(c))
    name = name.lower().strip()
    name = re.sub(r"[^a-z0-9-]", "-", name)
    name = re.sub(r"-+", "-", name).strip("-")
    return name[:40] or "lab"


def _existing_slugs() -> set[str]:
    client = _get_client()
    containers = client.containers.list(
        all=True, filters={"label": f"{LABEL_MANAGED}=true"}
    )
    return {c.labels.get(LABEL_SLUG, "") for c in containers} - {""}


def _resolve_slug(name: Optional[str], existing: set[str] | None = None) -> str:
    """Devuelve un slug único, generando sufijo numérico si hay colisión."""
    if existing is None:
        existing = _existing_slugs()
    base = _slugify(name) if name else f"lab-{secrets.token_hex(3)}"
    if base not in existing:
        return base
    for i in range(2, 200):
        candidate = f"{base}-{i}"
        if candidate not in existing:
            return candidate
    raise ValueError(f"No se pudo generar un slug único para '{base}'")


def _traefik_labels(slug: str) -> dict:
    """Genera los labels de Traefik para publicar /s/<slug>/ en el dominio."""
    svc = f"dl-{slug}"
    path = f"/s/{slug}"
    domain = config.DOMAIN
    return {
        "traefik.enable": "true",
        "traefik.docker.network": config.TRAEFIK_NETWORK,
        f"traefik.http.routers.{svc}.rule": (
            f"Host(`{domain}`) && PathPrefix(`{path}`)"
        ),
        f"traefik.http.routers.{svc}.entrypoints": config.TRAEFIK_ENTRYPOINT,
        f"traefik.http.routers.{svc}.middlewares": f"dind-auth,{svc}-slash,{svc}-strip",
        f"traefik.http.middlewares.{svc}-strip.stripprefix.prefixes": path,
        f"traefik.http.middlewares.{svc}-slash.redirectregex.regex": (
            f"^(https?://[^/]+{path})$"
        ),
        f"traefik.http.middlewares.{svc}-slash.redirectregex.replacement": "${{1}}/",
        f"traefik.http.services.{svc}.loadbalancer.server.port": "7681",
    }


def _host_port(container) -> str:
    """Devuelve el puerto del host mapeado al 7681 del contenedor (LOCAL_MODE)."""
    mapping = container.ports.get("7681/tcp")
    if mapping:
        return mapping[0]["HostPort"]
    # Contenedor detenido: leer desde HostConfig
    bindings = container.attrs.get("HostConfig", {}).get("PortBindings", {})
    tcp = bindings.get("7681/tcp", [])
    return tcp[0]["HostPort"] if tcp else "?"


def _session_dict(container) -> dict:
    labels = container.labels
    slug = labels.get(LABEL_SLUG, "?")

    if config.LOCAL_MODE:
        port = _host_port(container)
        url = f"http://localhost:{port}/"
    else:
        url = f"https://{config.DOMAIN}/s/{slug}/"

    health_state = container.attrs.get("State", {}).get("Health")
    health = health_state.get("Status", "none") if health_state else "none"

    return {
        "slug": slug,
        "user": labels.get(LABEL_USER, slug),
        "password": labels.get(LABEL_PASS, ""),
        "url": url,
        "status": container.status,
        "id": container.short_id,
        "health": health,
    }


def list_sessions() -> list[dict]:
    client = _get_client()
    containers = client.containers.list(
        all=True, filters={"label": f"{LABEL_MANAGED}=true"}
    )
    return sorted(
        [_session_dict(c) for c in containers],
        key=lambda s: s["slug"],
    )


def create_session(
    name: Optional[str] = None,
    *,
    slug: Optional[str] = None,
    existing: set[str] | None = None,
) -> dict:
    """Crea y arranca un contenedor de sesión."""
    client = _get_client()
    if slug is None:
        slug = _resolve_slug(name, existing)
    password = _gen_password()

    base_labels = {
        LABEL_MANAGED: "true",
        LABEL_SLUG: slug,
        LABEL_USER: slug,
        LABEL_PASS: password,
    }

    common = dict(
        image=config.SESSION_IMAGE,
        name=f"{CONTAINER_PREFIX}{slug}",
        detach=True,
        environment={"TTYD_CREDENTIAL": f"{slug}:{password}", "DOCKER_TLS_CERTDIR": ""},
        privileged=True,
        mem_limit=config.MEM_LIMIT,
        nano_cpus=config.NANO_CPUS,
        pids_limit=config.PIDS_LIMIT,
        restart_policy={"Name": "no"},
    )

    if config.LOCAL_MODE:
        container = client.containers.run(
            **common,
            labels=base_labels,
            ports={"7681/tcp": None},
        )
        container.reload()  # necesario para leer el puerto asignado por Docker
        port = _host_port(container)
        url = f"http://localhost:{port}/"
    else:
        container = client.containers.run(
            **common,
            labels={**base_labels, **_traefik_labels(slug)},
            network=config.TRAEFIK_NETWORK,
        )
        url = f"https://{config.DOMAIN}/s/{slug}/"

    logger.info("create_session slug=%s id=%s", slug, container.short_id)
    return {
        "slug": slug,
        "user": slug,
        "password": password,
        "url": url,
        "status": "running",
        "id": container.short_id,
        "health": "starting",
    }


def create_sessions_bulk(prefix: str, count: int) -> dict:
    """Crea múltiples sesiones con nombres <prefix>01, <prefix>02, … en paralelo."""
    existing = _existing_slugs()
    planned: list[tuple[int, str, str]] = []  # (idx, slug, name)
    errors: list[dict] = []

    for i in range(1, count + 1):
        name = f"{prefix}{i:02d}"
        try:
            s = _resolve_slug(name, existing)
            existing.add(s)
            planned.append((i, s, name))
        except ValueError as exc:
            errors.append({"name": name, "error": str(exc)})

    idx_to_result: dict[int, dict | Exception] = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        future_to_idx = {
            pool.submit(create_session, name, slug=s): i
            for i, s, name in planned
        }
        for future in as_completed(future_to_idx):
            i = future_to_idx[future]
            try:
                idx_to_result[i] = future.result()
            except Exception as exc:
                idx_to_result[i] = exc

    created = []
    for i, s, name in planned:
        res = idx_to_result.get(i)
        if isinstance(res, Exception):
            errors.append({"name": name, "error": str(res)})
        else:
            created.append(res)

    return {"created": created, "errors": errors}


def bulk_apply(
    slugs: list[str],
    op: Callable[[str], None],
    *,
    parallel: bool = False,
) -> dict:
    """Aplica una operación a una lista de slugs. Devuelve {"ok": [...], "errors": [...]}."""
    ok: list[str] = []
    errors: list[str] = []

    if parallel:
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = {pool.submit(op, slug): slug for slug in slugs}
            for future in as_completed(futures):
                slug = futures[future]
                try:
                    future.result()
                    ok.append(slug)
                except Exception as exc:
                    errors.append(str(exc))
    else:
        for slug in slugs:
            try:
                op(slug)
                ok.append(slug)
            except Exception as exc:
                errors.append(str(exc))

    return {"ok": ok, "errors": errors}


def _find_container(slug: str):
    client = _get_client()
    containers = client.containers.list(
        all=True, filters={"label": f"{LABEL_SLUG}={slug}"}
    )
    if not containers:
        raise ValueError(f"Sesión '{slug}' no encontrada")
    return containers[0]


def start_session(slug: str) -> None:
    _find_container(slug).start()
    logger.info("start_session slug=%s", slug)


def stop_session(slug: str) -> None:
    _find_container(slug).stop(timeout=5)
    logger.info("stop_session slug=%s", slug)


def remove_session(slug: str) -> None:
    _find_container(slug).remove(force=True)
    logger.info("remove_session slug=%s", slug)


def restart_session(slug: str) -> None:
    _find_container(slug).restart(timeout=5)
    logger.info("restart_session slug=%s", slug)


def get_session(slug: str) -> dict | None:
    """Devuelve el dict de sesión para el slug dado, o None si no existe."""
    client = _get_client()
    containers = client.containers.list(
        all=True, filters={"label": f"{LABEL_SLUG}={slug}"}
    )
    if not containers:
        return None
    return _session_dict(containers[0])
