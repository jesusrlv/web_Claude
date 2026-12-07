# JavaScript y gestor de tareas

- JavaScript vanilla moderno (`const`/`let`, funciones flecha) dentro de la IIFE existente al final de `<body>`; no crear variables globales.
- **Seguridad:** el texto introducido por el usuario se inserta siempre con `textContent` o creando nodos con `document.createElement`. Prohibido usar `innerHTML`, `outerHTML`, `insertAdjacentHTML` o `document.write` con datos del usuario.
- El estado es el array `tasks` de objetos `{id, text, done}`. Toda mutación sigue el patrón: modificar `tasks` → `save()` → `render()`. No manipular el DOM de la lista directamente fuera de `render()`.
- Si se añade un dato derivado (contador, indicador…), actualizarlo dentro de `render()` para que se mantenga sincronizado.
- Todo acceso a `localStorage` va envuelto en `try/catch` (puede no estar disponible). Claves: `web-personal-tareas` (tareas) y `web-personal-tema` (tema). No renombrarlas: se perderían los datos guardados de los usuarios.
- Al leer datos guardados, validarlos como hace `load()` (que sea array y que `text` sea string); si cambia la forma de una tarea, mantener compatibilidad con los datos ya guardados.
- Mantener la sincronización entre pestañas mediante el evento `storage`.
- Edición: Enter o perder el foco guarda, Escape cancela, guardar vacío elimina la tarea. Mantener el límite de 200 caracteres.
