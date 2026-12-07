# Idioma y accesibilidad

- Todo el texto visible, los comentarios del código, los `title` y las etiquetas `aria-*` se escriben en español. `<html lang="es">` no se cambia.
- Controles sin texto visible (botones de icono, interruptores, casillas) llevan `aria-label` descriptivo.
- Los iconos decorativos llevan `aria-hidden="true"`.
- Los botones de filtro reflejan su estado con `aria-pressed="true|false"`.
- Usar elementos semánticos (`<nav>`, `<section>`, `<footer>`, `<button type="button">`) en lugar de `<div>` clicables.
- Mantener contraste suficiente en ambos temas y un foco visible en los elementos interactivos.
- Los enlaces externos (YouTube, redes) usan `target="_blank" rel="noopener noreferrer"` y un `aria-label` que indique que se abren en una pestaña nueva. La URL de `.btn-yt` es provisional (`https://www.youtube.com/`) hasta tener la del canal.
