# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Descripción

Web personal de una sola página (`index.html`) para "jesusrlv, programador de sistemas", escrita en español. Todo —HTML, CSS y JavaScript— está en ese único archivo: sin dependencias, sin frameworks, sin paso de compilación, sin linter ni tests.

## Ejecutar

El proyecto vive en el `htdocs` de XAMPP, así que con Apache arrancado se sirve en `http://localhost/web_Claude/`. También funciona abriendo `index.html` directamente en el navegador (no usa peticiones al servidor).

## Arquitectura de `index.html`

- **Script de tema en `<head>`**: se ejecuta antes del pintado para fijar `data-theme` (`light`/`dark`) en `<html>` y evitar parpadeos. Lee `localStorage['web-personal-tema']` y, si no hay valor, usa `prefers-color-scheme`.
- **Temas con variables CSS**: `:root` define la paleta clara y `[data-theme="dark"]` la sobrescribe. Para colores nuevos, añade una variable en ambos bloques en lugar de poner valores fijos; los componentes solo deben usar `var(--...)`. Excepción intencionada: el botón `.btn-yt` usa el rojo fijo de YouTube.
- **Sprite de iconos SVG**: un `<svg>` oculto al inicio de `<body>` contiene `<symbol id="i-...">`; los iconos se usan con `<svg><use href="#i-..."/></svg>` y heredan el color mediante `currentColor`.
- **Secciones**: barra de navegación (enlaces, botón de YouTube, interruptor de tema) → hero → franja de habilidades (`.strip`, que se superpone al hero con margen negativo) → `#sobre-mi` → `#tareas` → pie.
- **Gestor de tareas** (script IIFE al final de `<body>`):
  - El estado es un array `tasks` de `{id, text, done}` guardado en `localStorage['web-personal-tareas']`.
  - Cada mutación sigue el patrón `modificar tasks → save() → render()`. `render()` reconstruye la lista entera y actualiza también los contadores del resumen, la barra de progreso, el contador del pie y el estado del botón "Borrar completadas".
  - Edición con doble clic o con el botón «Editar» (`editTask`): Enter o perder el foco guarda, Escape cancela; guardar un texto vacío elimina la tarea.
  - Foco: como `render()` reconstruye la lista, las acciones fijan `pendingFocus` (`{id, part}` con `part` = `cb`/`edit`/`del`, o `{fallback}`) y `render()` recoloca el foco al final.
  - Anuncios para lectores de pantalla con `announce(msg)`, que escribe en la región oculta `#status` (`role="status"`).
  - El evento `storage` sincroniza los cambios entre pestañas.
  - El texto de las tareas se inserta con `textContent` (nunca `innerHTML`) para evitar XSS.
- **Responsive**: puntos de corte en 860px y 520px al final del `<style>`.

## Convenciones

- Todo el texto visible, los comentarios y las etiquetas `aria-*` van en español.
- Mantener la accesibilidad existente: `aria-label` en controles sin texto, `aria-pressed` en los filtros, `aria-hidden` en los iconos decorativos.
- La URL del botón de YouTube (`.btn-yt`) es provisional (`https://www.youtube.com/`) hasta tener la del canal.
