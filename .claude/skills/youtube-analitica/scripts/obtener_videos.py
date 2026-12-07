#!/usr/bin/env python3
"""
Obtiene los vídeos de un canal de YouTube con la YouTube Data API v3 (solo datos
públicos) y los guarda en un JSON normalizado que usan analizar.py y generar_pdf.py.

Ejemplos:
  python3 obtener_videos.py --canal @mi_canal --ultimos 6 --salida datos.json
  python3 obtener_videos.py --canal @mi_canal --dias 90 --salida datos.json
  python3 obtener_videos.py --canal UCxxxxxxxxxxxxxxxxxxxxxx --desde 2026-09-01 --hasta 2026-11-30 --salida datos.json

La clave se lee, por este orden, de --clave, de la variable de entorno
YOUTUBE_API_KEY o de ~/.config/youtube-analitica/config.json
({"api_key": "...", "canal": "@mi_canal"}). El canal también puede venir de ese archivo.

Solo usa la biblioteca estándar de Python.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://www.googleapis.com/youtube/v3/"
CONFIG = Path.home() / ".config" / "youtube-analitica" / "config.json"
MAX_PAGINAS = 40  # 40 páginas x 50 = 2000 vídeos como tope de seguridad
ULTIMOS_POR_DEFECTO = 10


def salir(msg, codigo=1):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(codigo)


def leer_config():
    try:
        return json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def llamar(recurso, params, clave):
    """Llama a la API y devuelve el JSON. Nunca imprime la clave."""
    consulta = urllib.parse.urlencode({**params, "key": clave})
    req = urllib.request.Request(API + recurso + "?" + consulta,
                                 headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode("utf-8", "replace"))["error"]
            motivo = (err.get("errors") or [{}])[0].get("reason", "")
            mensaje = err.get("message", "")
        except Exception:
            motivo, mensaje = "", str(e)
        pistas = {
            "quotaExceeded": "Se agotó la cuota diaria (10.000 unidades); se reinicia a medianoche, hora del Pacífico.",
            "keyInvalid": "La clave de API no es válida; revísala en Google Cloud Console.",
            "badRequest": "Revisa la clave de API y los parámetros.",
            "accessNotConfigured": "La YouTube Data API v3 no está habilitada en el proyecto de Google Cloud de esta clave.",
            "SERVICE_DISABLED": "La YouTube Data API v3 no está habilitada en el proyecto de Google Cloud de esta clave.",
            "forbidden": "La clave no tiene permiso (¿tiene restricciones de IP o de referer?).",
        }
        salir(f"La API respondió {e.code} ({motivo}): {mensaje} {pistas.get(motivo, '')}".strip())
    except urllib.error.URLError as e:
        salir(f"No se pudo conectar con la API de YouTube: {e.reason}")


def parsear_canal(texto):
    """Convierte @handle, ID UC..., o una URL del canal en parámetros de channels.list."""
    t = texto.strip()
    m = re.search(r"youtube\.com/channel/(UC[\w-]{22})", t)
    if m:
        return {"id": m.group(1)}
    m = re.search(r"youtube\.com/(@[\w.\-]+)", t)
    if m:
        return {"forHandle": m.group(1)}
    m = re.search(r"youtube\.com/user/([\w.\-]+)", t)
    if m:
        return {"forUsername": m.group(1)}
    if re.fullmatch(r"UC[\w-]{22}", t):
        return {"id": t}
    return {"forHandle": t if t.startswith("@") else "@" + t}


def segundos(iso):
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def fecha_iso(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def fecha_arg(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        salir(f"Fecha no válida: {s!r}. Usa el formato AAAA-MM-DD.")


def mejor_miniatura(thumbs):
    for k in ("maxres", "standard", "high", "medium", "default"):
        if k in thumbs:
            return thumbs[k].get("url")
    return None


def normalizar(v):
    sn = v.get("snippet", {})
    st = v.get("statistics", {})
    cd = v.get("contentDetails", {})
    dur = segundos(cd.get("duration"))
    texto = (sn.get("title", "") + " " + sn.get("description", "")).lower()
    # Heurística: la API no indica si un vídeo es un Short. Hasta 60 s casi seguro;
    # hasta 180 s solo si lleva #shorts en el título o la descripción.
    es_short = 0 < dur <= 60 or (dur <= 180 and "#short" in texto)

    def num(k):
        return int(st[k]) if k in st else None

    return {
        "id": v["id"],
        "url": f"https://www.youtube.com/watch?v={v['id']}",
        "titulo": sn.get("title", ""),
        "descripcion": sn.get("description", "")[:1500],
        "publicado": sn.get("publishedAt"),
        "duracion_s": dur,
        "vistas": num("viewCount"),
        "likes": num("likeCount"),          # None si el canal oculta los «me gusta»
        "comentarios": num("commentCount"),  # None si los comentarios están desactivados
        "etiquetas": sn.get("tags", []),
        "categoria_id": sn.get("categoryId"),
        "idioma": sn.get("defaultAudioLanguage") or sn.get("defaultLanguage"),
        "es_short": es_short,
        "es_directo": "liveStreamingDetails" in v,  # directo o estreno
        "estado_emision": sn.get("liveBroadcastContent", "none"),
        "definicion": cd.get("definition"),
        "subtitulos": cd.get("caption") == "true",
        "miniatura": mejor_miniatura(sn.get("thumbnails", {})),
    }


def main():
    p = argparse.ArgumentParser(description="Descarga los vídeos de un canal de YouTube (datos públicos).")
    p.add_argument("--canal", help="@handle, ID del canal (UC...) o URL. Por defecto, el de config.json.")
    rango = p.add_mutually_exclusive_group()
    rango.add_argument("--ultimos", type=int, help="Número de vídeos más recientes.")
    rango.add_argument("--dias", type=int, help="Vídeos publicados en los últimos N días.")
    rango.add_argument("--desde", help="Fecha inicial AAAA-MM-DD (incluida).")
    p.add_argument("--hasta", help="Fecha final AAAA-MM-DD (incluida). Combinable con cualquiera de los anteriores.")
    p.add_argument("--excluir-shorts", action="store_true", help="Descarta los Shorts (estimados por duración).")
    p.add_argument("--excluir-directos", action="store_true", help="Descarta directos y estrenos.")
    p.add_argument("--clave", help="Clave de API (mejor usar YOUTUBE_API_KEY).")
    p.add_argument("--salida", required=True, help="Ruta del JSON de salida.")
    a = p.parse_args()

    config = leer_config()
    clave = a.clave or os.environ.get("YOUTUBE_API_KEY") or config.get("api_key")
    if not clave:
        salir("No hay clave de API. Define YOUTUBE_API_KEY o crea "
              f"{CONFIG} con {{\"api_key\": \"...\"}}. Guía: references/configurar-api.md")
    canal_txt = a.canal or config.get("canal")
    if not canal_txt:
        salir("Indica el canal con --canal (@handle, ID UC... o URL) o guárdalo en config.json como \"canal\".")

    ahora = datetime.now(timezone.utc)
    desde = hasta = None
    if a.dias:
        desde = ahora - timedelta(days=a.dias)
    if a.desde:
        desde = fecha_arg(a.desde)
    if a.hasta:
        hasta = fecha_arg(a.hasta) + timedelta(days=1)  # fecha final incluida
    if desde and hasta and desde >= hasta:
        salir("La fecha inicial debe ser anterior a la final.")
    if not a.ultimos and not desde:
        a.ultimos = ULTIMOS_POR_DEFECTO
    if a.ultimos is not None and a.ultimos < 1:
        salir("--ultimos debe ser al menos 1.")

    # 1) Canal y lista de subidas (1 unidad de cuota)
    res = llamar("channels", {"part": "snippet,statistics,contentDetails", **parsear_canal(canal_txt)}, clave)
    if not res.get("items"):
        salir(f"No se encontró el canal {canal_txt!r}. Prueba con el ID que empieza por UC (lo ves en "
              "YouTube Studio > Configuración > Canal > Configuración avanzada).")
    c = res["items"][0]
    csn, cst = c.get("snippet", {}), c.get("statistics", {})
    uploads = c["contentDetails"]["relatedPlaylists"]["uploads"]
    canal = {
        "id": c["id"],
        "titulo": csn.get("title", ""),
        "handle": csn.get("customUrl"),
        "descripcion": csn.get("description", "")[:1000],
        "pais": csn.get("country"),
        "creado": csn.get("publishedAt"),
        "suscriptores": None if cst.get("hiddenSubscriberCount") else int(cst.get("subscriberCount", 0)),
        "vistas_totales": int(cst.get("viewCount", 0)),
        "videos_totales": int(cst.get("videoCount", 0)),
        "url": f"https://www.youtube.com/channel/{c['id']}",
    }

    # 2) Recorrer la lista de subidas página a página (2 unidades por página)
    videos, token, paginas = [], None, 0
    while paginas < MAX_PAGINAS:
        params = {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}
        if token:
            params["pageToken"] = token
        pag = llamar("playlistItems", params, clave)
        paginas += 1
        ids = [it["contentDetails"]["videoId"] for it in pag.get("items", [])]
        if not ids:
            break
        det = llamar("videos", {"part": "snippet,statistics,contentDetails,liveStreamingDetails",
                                "id": ",".join(ids), "maxResults": 50}, clave)
        por_id = {v["id"]: v for v in det.get("items", [])}
        pagina_antigua = True  # ¿todos los vídeos de la página son anteriores a «desde»?
        for vid in ids:
            v = por_id.get(vid)
            if not v:
                continue  # privado o eliminado
            n = normalizar(v)
            pub = fecha_iso(n["publicado"])
            if desde is None or pub >= desde:
                pagina_antigua = False
            if n["estado_emision"] in ("upcoming", "live"):
                continue  # aún no tiene datos comparables
            if (hasta and pub >= hasta) or (desde and pub < desde):
                continue
            if (a.excluir_shorts and n["es_short"]) or (a.excluir_directos and n["es_directo"]):
                continue
            videos.append(n)
        token = pag.get("nextPageToken")
        if (a.ultimos and len(videos) >= a.ultimos) or (desde and pagina_antigua) or not token:
            break

    videos.sort(key=lambda v: v["publicado"], reverse=True)
    if a.ultimos:
        videos = videos[:a.ultimos]

    salida = {
        "generado": ahora.isoformat(timespec="seconds"),
        "fuente": "YouTube Data API v3 (datos públicos)",
        "canal": canal,
        "filtro": {
            "ultimos": a.ultimos,
            "desde": desde.date().isoformat() if desde else None,
            "hasta": (hasta - timedelta(days=1)).date().isoformat() if hasta else None,
            "excluir_shorts": a.excluir_shorts,
            "excluir_directos": a.excluir_directos,
        },
        "cuota_usada_estimada": 1 + 2 * paginas,
        "videos": videos,
    }
    ruta = Path(a.salida).expanduser()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Canal: {canal['titulo']} ({canal['handle'] or canal['id']})")
    print(f"Vídeos obtenidos: {len(videos)}  ·  cuota usada ≈ {salida['cuota_usada_estimada']} unidades")
    if videos:
        print(f"Periodo: {videos[-1]['publicado'][:10]} → {videos[0]['publicado'][:10]}")
    else:
        print("AVISO: no hay vídeos que cumplan el filtro.")
    print(f"Guardado en: {ruta}")


if __name__ == "__main__":
    main()
