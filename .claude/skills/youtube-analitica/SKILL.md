---
name: youtube-analitica
description: Analiza el rendimiento de los vídeos más recientes de un canal de YouTube con la YouTube Data API v3 y genera un informe PDF completo en español con tendencias, hallazgos, oportunidades, puntos a mejorar y un plan de acción. Úsala siempre que el usuario quiera analizar, revisar o comparar sus últimos vídeos de YouTube (p. ej. "los últimos 6 vídeos", "lo que subí este mes", "del 1 de septiembre al 30 de noviembre"), pida un informe o reporte de su canal, quiera saber qué vídeos funcionan mejor o peor, o pregunte por sus vistas, engagement o estrategia de contenido en YouTube, aunque no mencione la API ni el PDF.
---

# Analítica de YouTube → informe PDF

Esta skill convierte los datos públicos de los últimos vídeos de un canal en un informe PDF que el creador pueda usar para decidir qué hacer a continuación. Hay tres scripts deterministas (descargar, calcular, maquetar). Entre el segundo y el tercero está el trabajo que aporta valor de verdad, y ese lo haces tú: leer los números y redactar un análisis honesto y accionable.

```
obtener_videos.py → datos.json → analizar.py → metricas.json → [tú escribes analisis.json] → generar_pdf.py → informe.pdf
```

Los scripts están en `scripts/`, junto a este archivo. Llámalos con su ruta absoluta.

## 1. Preparar

1. **Dependencias:** comprueba que estén instaladas con `python3 -c "import reportlab, matplotlib"`. Si faltan, pide permiso al usuario e instálalas con `python3 -m pip install --user reportlab matplotlib`. Necesitas Python 3.10 o superior.
2. **Clave de API:** el script la busca en `YOUTUBE_API_KEY` o en `~/.config/youtube-analitica/config.json` (`{"api_key": "...", "canal": "@handle"}`). Si no hay ninguna, guía al usuario con `references/configurar-api.md`. La clave es un secreto:
   - No la muestres en el chat ni la escribas en comandos que vayan a quedar a la vista; deja que el script la lea.
   - No la guardes nunca dentro de un repositorio.
3. **Canal:** usa el que indique el usuario (`@handle`, ID `UC...` o URL). Si no indica ninguno, el script usa el de `config.json`. Si tampoco hay uno ahí, pregúntaselo. Cuando lo tengas, ofrece guardarlo en `config.json` para no tener que repetirlo.

## 2. Traducir la petición a un rango

| El usuario dice | Argumentos |
|---|---|
| "los últimos 6 vídeos" | `--ultimos 6` |
| "lo del último mes" / "últimos 90 días" | `--dias 30` / `--dias 90` |
| "de septiembre a noviembre" | `--desde 2026-09-01 --hasta 2026-11-30` |
| "sin Shorts" / "solo vídeos largos" | añade `--excluir-shorts` |
| "sin directos" | añade `--excluir-directos` |
| nada concreto | por defecto, los últimos 10 vídeos |

Para las fechas relativas, toma como referencia la fecha de hoy. Si la petición es ambigua (por ejemplo, "lo último"), elige un valor razonable y di cuál has usado. No hace falta preguntar.

## 3. Descargar y calcular

Trabaja en una carpeta temporal, para no dejar archivos sueltos en el proyecto del usuario:

```bash
TRABAJO=$(mktemp -d)
python3 scripts/obtener_videos.py --canal "@handle" --ultimos 6 --salida "$TRABAJO/datos.json"
python3 scripts/analizar.py --entrada "$TRABAJO/datos.json" --salida "$TRABAJO/metricas.json"
```

- `obtener_videos.py` gasta muy poca cuota (unas 3 unidades por cada 50 vídeos, de las 10.000 diarias). Si falla, explica al usuario el mensaje de error: ya incluye la causa probable.
- `analizar.py` acepta `--zona America/Mexico_City` (o la zona que toque) para que el día y la hora de publicación salgan en la hora local del creador. Por defecto usa la del sistema.
- Si sale 0 vídeos, dilo y propón ampliar el rango antes de seguir.

## 4. Escribir el análisis (la parte importante)

Lee `metricas.json` entero y después `references/guia-analisis.md`, donde se explica cómo interpretar cada métrica y qué distingue un buen hallazgo de uno de relleno. Luego escribe `$TRABAJO/analisis.json` con este formato:

```json
{
  "resumen_ejecutivo": "2–3 párrafos separados por una línea en blanco. Qué ha pasado, por qué importa y qué hacer primero.",
  "tendencias": [{"titulo": "...", "detalle": "...", "evidencia": "cifra concreta de metricas.json"}],
  "hallazgos":  [{"titulo": "...", "detalle": "...", "evidencia": "..."}],
  "oportunidades": [{"titulo": "...", "detalle": "...", "evidencia": "..."}],
  "puntos_mejora": [{"titulo": "...", "detalle": "...", "evidencia": "..."}],
  "recomendaciones": [{"accion": "...", "prioridad": "alta|media|baja", "impacto": "...", "plazo": "..."}],
  "ideas_contenido": ["idea concreta de próximo vídeo basada en lo que funcionó", "..."],
  "limitaciones": ["solo las propias de este análisis; las genéricas ya las añade el PDF"]
}
```

Orientación de cantidad: 2–4 tendencias, 3–6 hallazgos, 3–5 oportunidades, 3–5 puntos a mejorar, 4–7 recomendaciones y 3–5 ideas. Con muestras pequeñas pon menos: es mejor un hallazgo sólido que cinco forzados. En el texto puedes usar `**negrita**`. Escribe en español cercano y directo, hablando de tú al creador.

Cada afirmación debe apoyarse en un dato de `metricas.json` y citarlo en `evidencia` (por ejemplo: "V4: 312 vistas/día, 2,4 veces la mediana"). Sin datos que lo respalden, el informe sería un listado de consejos genéricos de YouTube, y eso el creador ya lo ha leído mil veces. Lo que no puede sacar de otra parte es lo que dicen *sus* números.

## 5. Generar y comprobar el PDF

```bash
mkdir -p ~/Documents/informes-youtube
python3 scripts/generar_pdf.py --metricas "$TRABAJO/metricas.json" --analisis "$TRABAJO/analisis.json" \
  --salida ~/Documents/informes-youtube/informe-youtube-<handle-sin-@>-<AAAA-MM-DD>.pdf
```

Si el usuario pide otra ubicación, úsala. Después abre el PDF con la herramienta de lectura y revisa al menos la portada, una página con gráficas y el plan de acción, para confirmar que se ve bien (sin texto cortado ni secciones vacías). Si algo falla, corrige `analisis.json` y vuelve a generar el PDF.

El informe incluye: portada; resumen ejecutivo con indicadores clave; tendencias con gráficas de vistas y vistas por día; hallazgos; interacción, formatos y calendario; oportunidades; puntos a mejorar; plan de acción e ideas; detalle por vídeo; y metodología con limitaciones.

## 6. Entregar

En el chat, da la ruta completa del PDF y un resumen de 3 a 5 líneas: el hallazgo principal, la tendencia y la primera acción recomendada. No copies el informe entero en el chat: para eso está el PDF. Si el usuario quiere, ofrece abrirlo con `open <ruta>` (macOS).
