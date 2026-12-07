# Arquitectura y alcance

- Todo el sitio vive en un único archivo `index.html` (HTML + `<style>` + `<script>`). No crear archivos `.css` ni `.js` separados salvo que el usuario lo pida.
- Sin dependencias externas: nada de frameworks, librerías, CDNs, Google Fonts ni paquetes npm. Sin paso de compilación.
- La página debe seguir funcionando abierta directamente como archivo (`file://`) además de en `http://localhost/web_Claude/`: no usar `fetch`, módulos ES ni nada que requiera servidor.
- Respetar el orden de secciones: nav → hero → `.strip` → `#sobre-mi` → `#tareas` → pie. Una sección nueva se añade como `<section id="...">` en español y, si procede, con su enlace en la nav.
- Hacer cambios mínimos y localizados; no reformatear ni reordenar código que no forma parte de la tarea.
- Si un cambio altera la arquitectura descrita en `CLAUDE.md`, actualizar también `CLAUDE.md`.
