# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Instructor / docente** — el usuario primario. Accede al panel de administración desde cualquier navegador durante la preparación o el transcurso de una clase. Su trabajo: crear sesiones para los aprendices, distribuir las credenciales, y activar/detener/eliminar contenedores según avanza la clase. Opera bajo presión de tiempo: necesita 20 sesiones listas en segundos, no en minutos.

**Aprendiz** — usuario secundario. Recibe una URL y una contraseña (en papel, chat, proyector). Entra al portal, escribe sus credenciales, y obtiene acceso a su terminal bash con Docker disponible. No interactúa con el panel de admin; su único punto de entrada es `/portal`.

## Product Purpose

dind-lab provisiona terminales Docker-in-Docker aisladas, accesibles desde el navegador, sin que los aprendices instalen nada en sus máquinas. Cada aprendiz recibe su propio `dockerd` real (no emulado), con su propio espacio de red e imágenes, en segundos.

El éxito se mide así: el instructor crea 30 sesiones, proyecta las credenciales, y en 90 segundos todos los aprendices tienen `docker run hello-world` funcionando.

## Positioning

No usa base de datos. Docker es la única fuente de verdad: los metadatos de sesión viven como labels en los contenedores. No hay estado separado que sincronizar, migrar, ni perder. Esto hace que el sistema sea recuperable tras un crash con solo reiniciar el contenedor del panel.

## Operating Context

- El panel corre en una VM desechable y dedicada (no en producción).
- Traefik + cloudflared manejan el routing TLS en producción; en modo local (`LOCAL_MODE=true`) cada sesión expone un puerto aleatorio del host.
- El instructor proyecta la tabla de sesiones en clase: las contraseñas están ocultas por default para que no sean visibles al proyectar.
- Clases típicas: 10–30 aprendices simultáneos. Límite configurado en `.env` (`count ≤ 100`).

## Capabilities and Constraints

- Creación individual o en masa (prefijo + número).
- Activar / detener / eliminar sesiones individualmente o en lote.
- Exportar todas las credenciales como CSV para distribuir.
- Portal del aprendiz: auth con slug + contraseña, redirige a su terminal.
- ForwardAuth de Traefik: solo el aprendiz autenticado accede a su propio `/s/<slug>/`.
- **Contenedores `--privileged`**: los aprendices tienen capacidades casi-root sobre el kernel del host. Este lab debe correr en una VM aislada.
- **Sin persistencia de datos**: al eliminar una sesión, el sistema de archivos del aprendiz desaparece.
- API REST JSON disponible para los mismos endpoints del panel.

## Brand Commitments

Nombre: **dind-lab**. Mascota: emoji 🐳. No hay identidad visual corporativa; el diseño es utilitario, oscuro, orientado a herramienta de clase.

## Product Principles

1. **Docker como verdad única.** Ningún estado fuera de los labels del contenedor. Si Docker dice que existe, existe.
2. **Velocidad sobre ergonomía.** El instructor necesita 30 sesiones en segundos. Las operaciones críticas deben ser rápidas y dar feedback inmediato.
3. **Superficie mínima.** No hay funciones que no sirvan al caso de uso docente. Sin persistencia de sesión entre clases, sin historial, sin logs exportados.
