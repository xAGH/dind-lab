---
name: dind-lab
description: Panel de administración de terminales Docker para clase
colors:
  bg: "#0f172a"
  surface: "#1e293b"
  surface-2: "#263347"
  border: "#334155"
  primary: "#3b82f6"
  primary-deep: "#2563eb"
  ok-fg: "#4ade80"
  warn-fg: "#fbbf24"
  err-fg: "#fca5a5"
  text: "#f1f5f9"
  text-2: "#cbd5e1"
  muted: "#94a3b8"
typography:
  body:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "system-ui, -apple-system, 'Segoe UI', sans-serif"
    fontSize: "0.75rem"
    fontWeight: 500
    letterSpacing: "0.07em"
  mono:
    fontFamily: "'JetBrains Mono', 'Cascadia Code', 'Fira Code', monospace"
    fontSize: "0.85em"
rounded:
  s: "6px"
  md: "8px"
  pill: "20px"
spacing:
  xs: "0.35rem"
  sm: "0.75rem"
  md: "1.1rem"
  lg: "1.5rem"
  xl: "2rem"
components:
  button-primary:
    backgroundColor: "#2563eb"
    textColor: "#ffffff"
    rounded: "{rounded.s}"
    padding: "0.45rem 0.9rem"
  button-primary-hover:
    backgroundColor: "#1d4ed8"
    textColor: "#ffffff"
  button-ghost:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    rounded: "{rounded.s}"
    padding: "0.45rem 0.9rem"
  button-ghost-hover:
    backgroundColor: "{colors.surface-2}"
    textColor: "{colors.text-2}"
  button-ghost-sm:
    backgroundColor: "transparent"
    textColor: "{colors.muted}"
    rounded: "{rounded.s}"
    padding: "0.3rem 0.65rem"
  badge-running:
    backgroundColor: "rgba(34,197,94,.1)"
    textColor: "{colors.ok-fg}"
    rounded: "{rounded.pill}"
    padding: "0.2rem 0.55rem"
  badge-stopped:
    backgroundColor: "rgba(148,163,184,.08)"
    textColor: "{colors.muted}"
    rounded: "{rounded.pill}"
    padding: "0.2rem 0.55rem"
  card:
    backgroundColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "1.4rem 1.5rem"
---

# Design System: dind-lab

## Overview

**Creative North Star: "La Sala de Máquinas"**

dind-lab es una herramienta de trabajo, no una vitrina. El panel vive en dark mode profundo —capas de pizarra oscura que evocan una terminal, una consola de servidor— porque sus usuarios son instructores y aprendices técnicos que reconocen ese lenguaje visual de inmediato. La densidad es funcional: muchas sesiones en pantalla al mismo tiempo, operaciones en un click, feedback instantáneo.

El color es escaso y semántico. El azul señala acción primaria; el verde, estado saludable; el ámbar, advertencia; el rojo, peligro irreversible. No hay color decorativo. Esta parsimonia hace que un badge verde de "running" sea visible desde el otro extremo de un aula proyectada.

La monospace aparece exclusivamente donde hay datos técnicos: slugs, contraseñas, código. En el resto de la interfaz, el sistema sans por defecto del SO mantiene la lectura natural y la legibilidad a distancia.

**Key Characteristics:**
- Dark profundo con capas de superficie diferenciadas (bg → surface → surface-2)
- Color semántico y parco: cada tono comunica un estado, no decoración
- Alta densidad de información sin hacinamiento
- Monospace solo para datos técnicos (slugs, contraseñas)
- Microinteracciones discretas: fade-out de notificaciones, atenuado de botones in-flight

## Colors

Paleta de pizarra oscura con acento azul y semántica de estado en verde, ámbar y rojo.

### Primary
- **Azul operativo** (`#3b82f6`): Acción principal, foco, links activos, caret, focus ring. No se usa en texto de cuerpo.
- **Azul profundo** (`#2563eb`): Fondo del botón primario. Con el texto blanco (#fff) alcanza 5.2:1.

### Neutral
- **Pizarra fondo** (`#0f172a`): Fondo del `<body>`. Superficie más oscura del sistema.
- **Pizarra superficie** (`#1e293b`): Cards, header, elementos elevados sobre el fondo.
- **Pizarra media** (`#263347`): Hover de superficie, botón secundario, pills de contador.
- **Borde** (`#334155`): Separadores, bordes de cards e inputs.
- **Texto primario** (`#f1f5f9`): ~16:1 sobre el fondo. Para títulos y datos críticos.
- **Texto secundario** (`#cbd5e1`): ~11:1 sobre el fondo. Para labels y valores de tabla.
- **Texto atenuado** (`#94a3b8`): 6.1:1 sobre el fondo. Para metadatos, taglines, placeholders.

### Semantic
- **Verde activo** (`#4ade80`): Estado "running", operaciones exitosas, confirmaciones.
- **Ámbar advertencia** (`#fbbf24`): Estado "created"/"paused", operaciones de stop.
- **Rojo peligro** (`#fca5a5`): Eliminación, errores. Siempre sobre fondo semitraslúcido (`rgba(239,68,68,.1)`).

**La regla de color único.** El azul primario aparece en un único rol a la vez en cualquier vista: el botón de acción principal, el foco activo, o el link. Su rareza mantiene la jerarquía.

## Typography

**Cuerpo/UI:** `system-ui, -apple-system, 'Segoe UI', sans-serif`
**Datos técnicos:** `'JetBrains Mono', 'Cascadia Code', 'Fira Code', monospace`

**Carácter:** El sistema sans del SO prioriza la familiaridad y la legibilidad a cualquier tamaño. La monospace con ligaduras (JetBrains Mono) refuerza visualmente que un slug o contraseña es un valor técnico, no texto libre.

### Hierarchy
- **Brand** (700, 1.1rem, tight -0.025em): Nombre de la app en el header. Una sola instancia por pantalla.
- **Card title** (600, 0.72rem, uppercase, +0.07em tracking): Etiquetas de sección en mayúsculas. Actúa como eyebrow sin el elemento decorativo.
- **Body** (400, 0.875rem, 1.5): Texto de formularios, mensajes, contenido de tabla.
- **Label** (500, 0.75rem): Labels de inputs, encabezados de tabla.
- **Small/meta** (400, 0.78rem): Taglines, contadores, texto atenuado.
- **Mono** (400, 0.85em del contenedor): Slugs, contraseñas, código inline.

**La regla mono.** La monospace no es una elección estética: aparece exclusivamente en valores que el usuario debe leer y copiar con exactitud. En cualquier otro contexto es el sistema sans.

## Layout

Contenedor máximo de 1400px centrado, padding horizontal de 2rem (`--xl`). En móvil (<860px) se reduce a 1rem.

El dashboard usa un grid de dos columnas para los formularios de creación (`controls-grid`) seguido de la tabla de sesiones a ancho completo. En móvil las columnas colapsan a una.

La tabla es el elemento dominante de la pantalla: ocupa toda la anchura disponible, con columnas fijas para checkbox, slug, estado, URL, usuario, contraseña y acciones. Las columnas `col-user` y `col-url` desaparecen en pantallas <860px; `col-pass` desaparece en <540px.

El header es `position: sticky; top: 0` para que el instructor siempre tenga acceso al contador de sesiones y al botón de cerrar sesión.

Ritmo vertical: `1.1rem` entre cards; `0.9rem` entre campos de formulario.

## Elevation & Depth

El sistema usa tonal layering como sistema de profundidad principal: `--bg` → `--surface` → `--surface-2` crean tres capas visualmente distinguibles sin sombras. Las sombras añaden un acento de elevación, no son el mecanismo primario.

### Shadow Vocabulary
- **Small** (`0 1px 3px rgba(0,0,0,.3), 0 1px 2px rgba(0,0,0,.2)`): Header sticky, elementos de bajo perfil.
- **Default** (`0 4px 14px rgba(0,0,0,.4), 0 1px 4px rgba(0,0,0,.2)`): Cards del dashboard.
- **Large** (`0 12px 36px rgba(0,0,0,.5), 0 4px 12px rgba(0,0,0,.3)`): Modales o overlays (reservado).

**La regla superficie-primero.** La profundidad se lee primero en el color de fondo (bg vs surface), no en la sombra. Las sombras refuerzan; no compensan un mal contraste tonal.

## Shapes

Radio de esquina en dos pasos: `6px` (`--radius-s`) para controles interactivos (inputs, botones, icon-buttons), `8px` (`--radius-md`) para contenedores (cards). Los badges de estado y el counter del header usan `20px` para la forma pill, señalando que son indicadores, no acciones.

No hay bordes redondeados agresivos ni formas geométricas decorativas. La forma por defecto es el rectángulo con esquinas suavizadas justo lo suficiente para evitar la aspereza del ángulo recto.

## Components

### Botones
- **Shape:** esquinas 6px (`--radius-s`)
- **Primary** (`.btn-primary`): fondo `#2563eb`, texto blanco, padding `0.45rem 0.9rem`. Hover a `#1d4ed8`. Solo para la acción principal del formulario.
- **Secondary** (`.btn-secondary`): fondo `--surface-2` + borde `--border`. Para "Crear todas".
- **Ghost** (`.btn-ghost`): fondo transparente, borde `--border`, texto `--muted`. Para acciones auxiliares (Actualizar, Exportar, Salir). Hover sube a `--surface-2`.
- **Ghost semánticos** (`.btn-success-ghost`, `.btn-warn-ghost`, `.btn-danger-ghost`): misma forma que ghost pero con fondo y texto del color semántico correspondiente. Usados en la barra de acciones bulk.
- **Small** (`.btn-sm`): padding `0.3rem 0.65rem`, fuente `0.78rem`. Combinable con cualquier variante.
- **Estados in-flight:** `.htmx-request .btn` reduce opacidad a 0.55 y desactiva pointer-events durante requests en vuelo.

### Icon Buttons
- **Shape:** 28×28px, radio 6px
- Tres variantes semánticas: success (verde), warning (ámbar), danger (rojo). Fondo semitraslúcido del color correspondiente; hover intensifica la opacidad.
- Usados exclusivamente en las acciones de fila de la tabla (activar, detener, eliminar).

### Badges de estado
- Pill de 20px de radio, fuente 0.7rem uppercase con tracking 0.06em.
- `badge-running`: fondo verde 10% opacidad, texto `--ok-fg`, punto animado con `pulse-dot`.
- `badge-exited`/`badge-stopped`: fondo gris tenue, texto `--muted`.
- `badge-created`: fondo ámbar 10%, texto `--warn-fg`.

### Cards / Contenedores
- **Radio:** 8px
- **Fondo:** `--surface` (#1e293b)
- **Borde:** 1px `--border`
- **Sombra:** `--shadow` (default)
- **Padding:** 1.4rem 1.5rem

### Inputs
- **Fondo:** `--bg` (más oscuro que la card que los contiene, genera hueco visual)
- **Borde:** 1px `--border`, radio 6px
- **Focus:** border-color cambia a `--primary`, halo `rgba(59,130,246,.18)` de 3px
- **Hover:** border-color sube a `#475569`
- **Placeholder:** color `--muted`
- **Caret:** `--primary`

### Tabla de sesiones
El componente central del panel. Cabecera sticky-dentro-de-card no implementada (el scroll es del contenedor). Columnas con ancho fijo via `<colgroup>`. Filas alternas sin stripe (el contraste tonal es suficiente). Las acciones de fila se alinean a la derecha (`justify-content: flex-end`).

Los datos sensibles (contraseñas) se muestran ocultos por default (`••••••••`) con botón de reveal al lado del botón de copiar. El botón de copiar lee `data-pass` del elemento, nunca expone el valor en atributos `onclick`.

### Notificaciones
Aparecen en `#notifications` (aria-live region) como alertas inline con icono SVG. Animación `slide-in` (0.18s) seguida de `fade-out` (0.3s delay de 4s). Se auto-ocultan sin interacción del usuario.

## Do's and Don'ts

### Do:
- **Do** usar los tokens semánticos (`--ok-fg`, `--warn-fg`, `--err-fg`) para cualquier indicador de estado, nunca colores ad-hoc.
- **Do** usar monospace exclusivamente para valores que el usuario debe leer exactamente: slugs, contraseñas, rutas, IDs.
- **Do** añadir `hx-swap="outerHTML"` con target `#sessions-body` en cualquier operación que cambie el estado de sesiones, para mantener el OOB counter actualizado.
- **Do** añadir `aria-label` descriptivo a icon-buttons: el icono SVG no es suficiente para lectores de pantalla.
- **Do** verificar contraste en superficies coloreadas: el texto secundario sobre `--surface` debe ser al menos 4.5:1.

### Don't:
- **Don't** usar color primario (`--primary`, azul) fuera de su rol: acción principal, foco, link activo. No lo uses como acento decorativo ni en textos de tabla.
- **Don't** añadir un nuevo nivel de superficie más claro que `--surface-2`: el sistema tiene tres capas y eso es suficiente.
- **Don't** usar `window.confirm()` para confirmaciones destructivas (es el default de `hx-confirm` del browser). Preferir un modal personalizado para acciones críticas.
- **Don't** servir scripts o estilos desde CDN externos: el lab puede correr sin internet.
- **Don't** añadir animaciones de entrada a cada elemento de la tabla: solo las notificaciones llevan motion. Las filas son datos, no contenido editorial.
