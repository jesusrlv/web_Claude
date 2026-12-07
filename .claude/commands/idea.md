---
description: Convierte una idea suelta en una tarjeta nueva del panel de "Sobre mí" (título, descripción y emoji)
argument-hint: <idea suelta, p. ej. "me gusta montar servidores caseros con Raspberry">
allowed-tools: Read, Edit, Grep
---

Convierte esta idea suelta en una tarjeta nueva del panel de tarjetas (`.cards`) de la sección `#sobre-mi` de `index.html`:

> $ARGUMENTS

Si no se ha indicado ninguna idea (el texto de arriba está vacío), pide al usuario que la escriba y no hagas nada más.

## 1. Redactar la tarjeta

A partir de la idea, crea:

- **Título**: 1–2 palabras, en español, con mayúscula inicial, en la línea de los existentes ("Sistemas", "Automatización", "Datos").
- **Descripción**: una sola frase de 8–16 palabras, en español, terminada en punto, con el mismo tono profesional y en primera persona implícita que las otras tarjetas.
- **Emoji**: uno solo, que represente bien la idea.

Lee las tarjetas existentes y evita repetir un título o un emoji que ya esté en el panel.

## 2. Insertarla en `index.html`

1. Localiza el bloque `<div class="cards">` dentro de `#sobre-mi`.
2. Añade la nueva tarjeta **al final** de ese bloque, con la misma indentación que las demás, siguiendo este formato:

   ```html
   <article class="card cN">
     <div class="head"><span class="card-emoji" aria-hidden="true">EMOJI</span><h3>TÍTULO</h3></div>
     <p>DESCRIPCIÓN</p>
   </article>
   ```

   - `cN` sigue la rotación `c1` → `c2` → `c3` → `c1`… según la posición de la tarjeta (la 4.ª es `c1`, la 5.ª `c2`, etc.).
   - El emoji lleva `aria-hidden="true"` porque es decorativo: el título ya transmite el significado.
3. Si en el `<style>` todavía no existe la regla `.card .card-emoji`, añádela justo después de `.card svg { ... }`:

   ```css
   .card .card-emoji { font-size: 30px; line-height: 1; flex: none; }
   ```

   No añadas colores fijos ni nuevos puntos de corte: el panel ya es responsive (3 columnas → 1 en 860px).

## Reglas

- Cambio mínimo y localizado: no reformatees ni reordenes el resto del archivo.
- Todo el texto en español. No uses `innerHTML` ni JavaScript: la tarjeta es HTML estático.
- No toques las tarjetas existentes ni sus iconos SVG.

## 3. Resumen

Al terminar, muestra al usuario el título, la descripción y el emoji elegidos, y recuérdale comprobar el resultado en tema claro y oscuro y en ancho de escritorio y móvil (`http://localhost/web_Claude/#sobre-mi`).
