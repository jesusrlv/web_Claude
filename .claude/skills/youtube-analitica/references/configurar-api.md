# Cómo conseguir y configurar la clave de la YouTube Data API v3

Es gratis y lleva unos 5 minutos. Explícale al usuario estos pasos; los tiene que hacer él con su cuenta de Google.

1. Entra en https://console.cloud.google.com/ con tu cuenta de Google.
2. Crea un proyecto: en el selector de proyectos (arriba), elige **Proyecto nuevo**, ponle un nombre (por ejemplo, "analitica-youtube") y pulsa **Crear**.
3. Activa la API: ve a **APIs y servicios → Biblioteca**, busca **YouTube Data API v3** y pulsa **Habilitar**.
4. Crea la clave: entra en **APIs y servicios → Credenciales → Crear credenciales → Clave de API** y copia la clave que aparece.
5. (Recomendado) Restringe la clave: en **Restricciones de API**, elige "Restringir clave" y marca solo YouTube Data API v3. Así, si la clave se filtra, no servirá para nada más.

## Guardarla en el ordenador

Hay dos opciones. Recomienda la primera, porque no depende de la terminal que se use.

**Opción A: archivo de configuración** (el usuario puede crearlo él mismo o pedirte que lo hagas):

```bash
mkdir -p ~/.config/youtube-analitica
cat > ~/.config/youtube-analitica/config.json <<'EOF'
{"api_key": "PEGA_AQUI_TU_CLAVE", "canal": "@tu_canal"}
EOF
chmod 600 ~/.config/youtube-analitica/config.json
```

**Opción B: variable de entorno.** Añade `export YOUTUBE_API_KEY="..."` a `~/.zshrc` o a `~/.bash_profile` y abre una terminal nueva.

Si el usuario pega la clave en el chat, guárdala en el archivo de la opción A sin repetirla en tu respuesta. Recuérdale que puede regenerarla en Google Cloud cuando quiera.

## Encontrar el identificador del canal

- **Handle:** es el `@nombre` que aparece en la URL del canal (`youtube.com/@nombre`). Es lo más cómodo.
- **ID del canal:** empieza por `UC` y tiene 24 caracteres. Está en YouTube Studio → Configuración → Canal → Configuración avanzada, o en `youtube.com/account_advanced`.

## Errores frecuentes

| Mensaje | Causa | Solución |
|---|---|---|
| `keyInvalid` / `API key not valid` | La clave se copió mal o se borró | Vuelve a copiarla desde Credenciales |
| `accessNotConfigured` / `SERVICE_DISABLED` | La API no está habilitada en el proyecto | Paso 3 |
| `quotaExceeded` | Se agotó la cuota de 10.000 unidades diarias | Espera a medianoche (hora del Pacífico); esta skill gasta muy poco |
| `forbidden` | La clave tiene restricciones de IP o de referer | Quita esas restricciones; basta con la restricción de API |
| "No se encontró el canal" | El handle está mal escrito | Usa el ID `UC...` |
