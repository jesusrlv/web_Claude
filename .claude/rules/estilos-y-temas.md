# Estilos y temas

- Los componentes usan solo variables CSS (`var(--...)`), nunca colores fijos. Única excepción intencionada: el rojo de YouTube en `.btn-yt`.
- Un color nuevo se define como variable en **ambos** bloques: `:root` (tema claro) y `[data-theme="dark"]` (tema oscuro). Nunca en uno solo.
- Reutilizar las variables existentes (`--teal`, `--ink`, `--surface`, `--muted`, `--radius`, `--shadow`, `--wrap`…) antes de crear otras nuevas.
- No tocar el script de tema del `<head>`: debe ejecutarse antes del pintado para evitar parpadeos. La clave de `localStorage` es `web-personal-tema` y los valores válidos son solo `light` y `dark`.
- Los ajustes responsive van en los `@media` existentes al final del `<style>` (860px y 520px); no crear puntos de corte nuevos sin motivo.
- Iconos: añadir un `<symbol id="i-nombre">` al sprite SVG oculto del inicio de `<body>` y usarlo con `<svg><use href="#i-nombre"/></svg>`. Usar `currentColor` para que herede el color del tema. No pegar SVG en línea repetidos ni usar imágenes para iconos.
- Comprobar visualmente cualquier cambio en tema claro y oscuro, y en ancho de escritorio y móvil.
