# dind-lab

Plataforma para servir terminales web Docker a aprendices en clase. Cada aprendiz recibe su propio entorno Docker aislado (Docker-in-Docker), accesible desde el navegador con sus propias credenciales.

## Requisitos

- Docker + Docker Compose en el servidor
- Traefik corriendo en la red `public`
- Túnel cloudflared apuntando a `labs.<tudominio>`
- La red `public` debe existir: `docker network create public`

## Inicio rápido

```bash
# 1. Configurar entorno
cp .env.example .env
# Editar .env: DOMAIN, ADMIN_USER, ADMIN_PASSWORD (mínimo)

# 2. Construir imágenes
docker compose build
docker compose --profile session-build build
# O directamente:
docker build -t dind-lab-session:latest ./session-image

# 3. Levantar el panel de control
docker compose up -d app
```

El panel estará disponible en `https://labs.<tudominio>/` con las credenciales configuradas en `.env`.

## Uso

### Panel de administración

Desde el panel puedes:
- **Crear sesiones individuales** (nombre libre, genera slug automáticamente)
- **Crear en masa** (ej. prefijo `alumno-`, cantidad 30 → `alumno-01` … `alumno-30`)
- **Activar / Desactivar / Eliminar** cada sesión
- Ver la URL y credenciales de cada terminal para distribuir a los aprendices

### Acceso del aprendiz

Cada aprendiz recibe una URL como `https://labs.tudominio.com/s/alumno-01/` y sus credenciales. Al entrar, verá una terminal bash con Docker disponible:

```bash
docker run hello-world
docker compose up ...
```

### API REST

Todas las acciones también están disponibles como JSON:

```bash
# Crear sesión
curl -u admin:pass -X POST https://labs.tudominio.com/sessions \
     -d "name=pepito"

# Listar sesiones
curl -u admin:pass https://labs.tudominio.com/sessions

# Crear 30 sesiones de golpe
curl -u admin:pass -X POST https://labs.tudominio.com/sessions/bulk \
     -d "prefix=alumno-&count=30"

# Activar / Desactivar / Eliminar
curl -u admin:pass -X POST   https://labs.tudominio.com/sessions/alumno-01/start
curl -u admin:pass -X POST   https://labs.tudominio.com/sessions/alumno-01/stop
curl -u admin:pass -X DELETE https://labs.tudominio.com/sessions/alumno-01
```

## Configuración (`.env`)

| Variable            | Descripción                                              | Ejemplo                     |
|---------------------|----------------------------------------------------------|-----------------------------|
| `DOMAIN`            | Dominio principal del lab                                | `labs.midominio.com`        |
| `ADMIN_USER`        | Usuario del panel admin                                  | `admin`                     |
| `ADMIN_PASSWORD`    | Contraseña del panel admin                               | `s3cret`                    |
| `SESSION_IMAGE`     | Imagen Docker de las sesiones                            | `dind-lab-session:latest`   |
| `TRAEFIK_ENTRYPOINT`| Entrypoint de Traefik (`web` o `websecure`)              | `web`                       |
| `TRAEFIK_NETWORK`   | Red externa de Traefik                                   | `public`                    |
| `MEM_LIMIT`         | Límite de memoria por sesión                             | `512m`                      |
| `NANO_CPUS`         | Límite de CPU por sesión (núcleos)                       | `1.0`                       |
| `PIDS_LIMIT`        | Límite de procesos por sesión                            | `200`                       |

## Consideraciones de seguridad

> **⚠️ Atención:** los contenedores de sesión corren en modo **`--privileged`**, lo que da a los aprendices capacidades casi equivalentes a root en el kernel del host. Despliega este lab en una **VM desechable y dedicada**, nunca en un servidor de producción con datos sensibles.

- Ajusta los límites de recursos según tu hardware y número de aprendices simultáneos.
- Las credenciales de sesión son visibles en `docker inspect` (aceptable para un entorno docente).
- El panel admin está protegido por HTTP Basic Auth. Puedes añadir un segundo factor configurando un middleware de Traefik.
