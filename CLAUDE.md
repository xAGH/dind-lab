# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Comandos de desarrollo

```bash
# 1. Copiar y editar variables de entorno
cp .env.example .env

# 2. Construir ambas imágenes
docker compose build              # construye dind-lab-app
docker compose --profile session-build build  # construye dind-lab-session

# O construir la imagen de sesión directamente:
docker build -t dind-lab-session:latest ./session-image

# 3. Levantar el plano de control
docker compose up -d app

# Ver logs
docker compose logs -f app

# Reiniciar tras cambios en el código de la app
docker compose up -d --build app
```

## Arquitectura

```
Cloudflare ──(cloudflared tunnel)──► Traefik (red "public")
                                        │
                    ┌───────────────────┼──────────────────────────┐
                    ▼                                               ▼
          dind-lab-app (FastAPI)                 Sesiones dind (bajo demanda)
          labs.<dominio>/          (admin)       labs.<dominio>/s/<slug>/
          Monta /var/run/docker.sock             docker:dind + ttyd
          Gestiona contenedores de sesión        dockerd propio (privileged)
                                                 ttyd :7681 con Basic Auth
```

**Fuente de verdad:** Docker es el estado canónico. Los metadatos de sesión (slug, credencial, estado) se almacenan como **labels del contenedor** — no hay base de datos.

| Label               | Significado                       |
|---------------------|-----------------------------------|
| `dind-lab.managed`  | `true` en todos los contenedores de sesión |
| `dind-lab.slug`     | Identificador URL-seguro          |
| `dind-lab.user`     | Usuario ttyd (igual al slug)      |
| `dind-lab.pass`     | Contraseña ttyd                   |

## Archivos clave

| Archivo                    | Responsabilidad                               |
|----------------------------|-----------------------------------------------|
| `app/docker_manager.py`    | Toda la interacción con el Docker socket      |
| `app/main.py`              | Rutas FastAPI + lógica HTMX vs JSON           |
| `app/config.py`            | Variables de entorno (único punto de verdad)  |
| `app/templates/_sessions_table.html` | Partial HTMX para el `<tbody>`   |
| `session-image/entrypoint.sh` | Arranca dockerd + ttyd con credencial     |

## Convención de labels de Traefik por sesión

Cada contenedor de sesión recibe labels generados dinámicamente en `docker_manager._traefik_labels()`:
- Router: `dl-<slug>` → `Host(...) && PathPrefix(/s/<slug>)`
- Middlewares: `StripPrefix` + `RedirectRegex` (barra final obligatoria para ttyd)
- Puerto de servicio: `7681` (ttyd)

## Consideraciones de seguridad

- **`--privileged` real:** los aprendices tienen acceso casi-root al kernel del host. Usar este lab en una VM desechable/dedicada, no en servidores de producción.
- **Credenciales en labels:** visibles vía `docker inspect` para el admin. Aceptable para un lab docente.
- **Admin panel:** protegido por HTTP Basic Auth de FastAPI (doble capa si también se configura Traefik BasicAuth middleware).
- **Límites de recursos:** configurar `MEM_LIMIT`, `NANO_CPUS` y `PIDS_LIMIT` según el hardware disponible y el número de aprendices.
