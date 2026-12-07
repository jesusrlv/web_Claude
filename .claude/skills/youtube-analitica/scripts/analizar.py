#!/usr/bin/env python3
"""
Calcula métricas, tendencias y comparativas a partir del JSON de obtener_videos.py.

  python3 analizar.py --entrada datos.json --salida metricas.json [--zona America/Mexico_City]

El resultado es la base numérica para redactar el análisis (analisis.json) y
para las gráficas del PDF. Solo usa la biblioteca estándar (Python 3.10+).
"""
import argparse
import json
import re
import statistics as st
import sys
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path

DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
TRAMOS = [(60, "< 1 min"), (300, "1–5 min"), (600, "5–10 min"), (1200, "10–20 min"), (10**9, "> 20 min")]
FRANJAS = [(6, "madrugada (0–6 h)"), (12, "mañana (6–12 h)"), (18, "tarde (12–18 h)"), (24, "noche (18–24 h)")]
VACIAS = set("""de la el en y a los las del un una unos unas con por para que es se su sus al lo
como mi mis tu tus te más o no yo cómo qué cuál este esta esto ese esa hay ya sin sobre entre
the and to of in for on with my your how i is it this you vs""".split())


def fecha(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def div(a, b):
    return a / b if a is not None and b else None


def r(x, n=2):
    return round(x, n) if isinstance(x, (int, float)) else x


def limpios(xs):
    return [x for x in xs if x is not None]


def mediana(xs):
    xs = limpios(xs)
    return st.median(xs) if xs else None


def media(xs):
    xs = limpios(xs)
    return st.fmean(xs) if xs else None


def pearson(xs, ys):
    pares = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
    if len(pares) < 5:
        return None
    try:
        return st.correlation(*zip(*pares))
    except st.StatisticsError:
        return None


def pendiente_relativa(ys):
    """Pendiente de la recta de regresión (por vídeo) en % sobre la media."""
    ys = limpios(ys)
    if len(ys) < 3 or not st.fmean(ys):
        return None
    try:
        pend = st.linear_regression(range(len(ys)), ys).slope
    except st.StatisticsError:
        return None
    return 100 * pend / st.fmean(ys)


def etiqueta_cambio(pct):
    if pct is None:
        return "sin datos suficientes"
    if pct > 15:
        return "al alza"
    if pct < -15:
        return "a la baja"
    return "estable"


def cambio_pct(antes, despues):
    if antes is None or despues is None or antes == 0:
        return None
    return 100 * (despues - antes) / antes


def tramo(seg):
    return next(nombre for tope, nombre in TRAMOS if seg < tope)


def franja(hora):
    return next(nombre for tope, nombre in FRANJAS if hora < tope)


def formato(v):
    if v["es_directo"]:
        return "directo/estreno"
    return "short" if v["es_short"] else "vídeo largo"


def palabras(titulo):
    t = unicodedata.normalize("NFC", titulo.lower())
    return [w for w in re.findall(r"[a-záéíóúüñ0-9]+", t) if w not in VACIAS and len(w) > 2]


def agrupar(videos, clave, orden=None):
    """Agrupa y resume. «orden» fija el orden natural (días, tramos); si no, por nº de vídeos."""
    grupos = {}
    for v in videos:
        grupos.setdefault(clave(v), []).append(v)
    return [
        {
            "grupo": g,
            "videos": len(vs),
            "vistas_mediana": r(mediana(x["vistas"] for x in vs), 0),
            "vistas_dia_mediana": r(mediana(x["vistas_dia"] for x in vs), 1),
            "engagement_mediano_pct": r(mediana(x["engagement_pct"] for x in vs)),
        }
        for g, vs in sorted(grupos.items(),
                            key=lambda kv: orden.index(kv[0]) if orden else -len(kv[1]))
    ]


def calcular_tendencias(videos):
    """Compara la mediana de la mitad más antigua con la de la mitad más reciente."""
    n = len(videos)
    mitad = n // 2
    antiguos, recientes = videos[:mitad], videos[n - mitad:]
    tendencias = {}
    for clave, nombre in (("vistas_dia", "vistas por día"), ("engagement_pct", "engagement"),
                          ("vistas", "vistas totales"), ("duracion_s", "duración")):
        antes = mediana(x[clave] for x in antiguos) if mitad else None
        despues = mediana(x[clave] for x in recientes) if mitad else None
        pct = cambio_pct(antes, despues)
        tendencias[clave] = {
            "metrica": nombre,
            "mediana_mitad_antigua": r(antes, 2),
            "mediana_mitad_reciente": r(despues, 2),
            "cambio_pct": r(pct, 1),
            "pendiente_por_video_pct": r(pendiente_relativa([x[clave] for x in videos]), 1),
            "lectura": etiqueta_cambio(pct),
        }
    return tendencias


def main():
    p = argparse.ArgumentParser(description="Calcula métricas del canal a partir de datos.json")
    p.add_argument("--entrada", required=True)
    p.add_argument("--salida", required=True)
    p.add_argument("--zona", help="Zona horaria IANA para día/hora de publicación (por defecto, la del sistema).")
    a = p.parse_args()

    datos = json.loads(Path(a.entrada).expanduser().read_text(encoding="utf-8"))
    canal = datos["canal"]
    generado = fecha(datos["generado"])
    zona = None
    if a.zona:
        from zoneinfo import ZoneInfo
        zona = ZoneInfo(a.zona)

    crudos = [v for v in datos["videos"] if v.get("vistas") is not None]
    if not crudos:
        print("ERROR: no hay vídeos con estadísticas para analizar.", file=sys.stderr)
        sys.exit(1)

    # --- Métricas por vídeo (orden cronológico: antiguo → reciente) ---
    videos = []
    for v in sorted(crudos, key=lambda x: x["publicado"]):
        pub = fecha(v["publicado"])
        local = pub.astimezone(zona) if zona else pub.astimezone()
        edad = max((generado - pub).total_seconds() / 86400, 0.5)
        likes, coment = v.get("likes"), v.get("comentarios")
        interacciones = (likes or 0) + (coment or 0)
        titulo = v["titulo"]
        videos.append({
            "id": v["id"], "url": v["url"], "titulo": titulo, "publicado": v["publicado"],
            "fecha_local": local.strftime("%Y-%m-%d %H:%M"),
            "dia_semana": DIAS[local.weekday()], "franja": franja(local.hour),
            "edad_dias": r(edad, 1),
            "duracion_s": v["duracion_s"], "tramo_duracion": tramo(v["duracion_s"]),
            "formato": formato(v),
            "vistas": v["vistas"], "likes": likes, "comentarios": coment,
            "vistas_dia": r(v["vistas"] / edad, 1),
            "engagement_pct": r(100 * div(interacciones, v["vistas"]), 2) if v["vistas"] else None,
            "likes_pct": r(100 * div(likes, v["vistas"]), 2) if likes is not None and v["vistas"] else None,
            "comentarios_por_mil": r(1000 * div(coment, v["vistas"]), 2) if coment is not None and v["vistas"] else None,
            "titulo_caracteres": len(titulo),
            "titulo_tiene_numero": bool(re.search(r"\d", titulo)),
            "titulo_es_pregunta": "?" in titulo or "¿" in titulo,
            "titulo_mayusculas": bool(re.search(r"\b[A-ZÁÉÍÓÚÑ]{4,}\b", titulo)),
            "etiquetas_n": len(v.get("etiquetas") or []),
            "descripcion_caracteres": len(v.get("descripcion") or ""),
            "descripcion_tiene_enlaces": "http" in (v.get("descripcion") or ""),
            "descripcion_hashtags": len(re.findall(r"#\w+", v.get("descripcion") or "")),
            "subtitulos": v.get("subtitulos", False),
        })
    n = len(videos)
    med_vd = mediana(x["vistas_dia"] for x in videos)
    med_v = mediana(x["vistas"] for x in videos)
    for i, x in enumerate(videos, 1):
        x["indice_vs_mediana"] = r(x["vistas_dia"] / med_vd, 2) if med_vd else None
        x["numero"] = i  # V1 = el más antiguo del periodo

    # --- Resumen ---
    total_v = sum(x["vistas"] for x in videos)
    total_l = sum(x["likes"] or 0 for x in videos)
    total_c = sum(x["comentarios"] or 0 for x in videos)
    fechas = [fecha(x["publicado"]) for x in videos]
    huecos = [(b - a_).total_seconds() / 86400 for a_, b in zip(fechas, fechas[1:])]
    subs = canal.get("suscriptores")
    resumen = {
        "videos": n,
        "periodo_inicio": videos[0]["publicado"][:10],
        "periodo_fin": videos[-1]["publicado"][:10],
        "dias_entre_publicaciones_media": r(media(huecos), 1),
        "dias_entre_publicaciones_max": r(max(huecos), 1) if huecos else None,
        "publicaciones_por_semana": r(7 / media(huecos), 2) if huecos and media(huecos) else None,
        "vistas_total": total_v,
        "vistas_media": r(total_v / n, 0),
        "vistas_mediana": r(med_v, 0),
        "vistas_dia_mediana": r(med_vd, 1),
        "likes_total": total_l,
        "comentarios_total": total_c,
        "engagement_global_pct": r(100 * div(total_l + total_c, total_v), 2) if total_v else None,
        "engagement_mediano_pct": r(mediana(x["engagement_pct"] for x in videos)),
        "duracion_media_min": r(media(x["duracion_s"] for x in videos) / 60, 1),
        "suscriptores": subs,
        "vistas_mediana_por_suscriptor": r(div(med_v, subs), 3) if subs else None,
        "peso_en_vistas_del_canal_pct": r(100 * div(total_v, canal.get("vistas_totales")), 2),
        "concentracion_top1_pct": r(100 * max(x["vistas"] for x in videos) / total_v, 1) if total_v else None,
    }

    # --- Tendencias ---
    tendencias = calcular_tendencias(videos)
    largos = [x for x in videos if x["formato"] == "vídeo largo"]
    tendencias_largos = calcular_tendencias(largos) if len(largos) >= 4 and len(largos) < n else None

    # --- Destacados ---
    orden_vd = sorted(videos, key=lambda x: x["vistas_dia"], reverse=True)
    orden_eng = sorted((x for x in videos if x["engagement_pct"] is not None),
                       key=lambda x: x["engagement_pct"], reverse=True)
    corto = lambda x: {k: x[k] for k in ("numero", "titulo", "vistas", "vistas_dia",
                                         "engagement_pct", "indice_vs_mediana", "formato", "url")}
    k = min(3, max(1, n // 3))
    destacados = {
        "mejores_vistas_dia": [corto(x) for x in orden_vd[:k]],
        "peores_vistas_dia": [corto(x) for x in orden_vd[-k:][::-1]],
        "mejor_engagement": [corto(x) for x in orden_eng[:k]],
        "peor_engagement": [corto(x) for x in orden_eng[-k:][::-1]],
    }

    # --- Títulos: mitad superior vs inferior por vistas/día ---
    sup, inf = orden_vd[: max(1, n // 2)], orden_vd[n - max(1, n // 2):]
    def perfil(vs):
        return {
            "caracteres_medio": r(media(x["titulo_caracteres"] for x in vs), 0),
            "con_numero_pct": r(100 * sum(x["titulo_tiene_numero"] for x in vs) / len(vs), 0),
            "pregunta_pct": r(100 * sum(x["titulo_es_pregunta"] for x in vs) / len(vs), 0),
            "palabras_frecuentes": [w for w, _ in Counter(w for x in vs for w in set(palabras(x["titulo"]))).most_common(8)],
        }
    titulos = {"mitad_superior": perfil(sup), "mitad_inferior": perfil(inf)}

    # --- Optimización de metadatos ---
    etiquetas = Counter(t.lower() for v in crudos for t in (v.get("etiquetas") or []))
    metadatos = {
        "sin_etiquetas_pct": r(100 * sum(x["etiquetas_n"] == 0 for x in videos) / n, 0),
        "etiquetas_frecuentes": [t for t, _ in etiquetas.most_common(12)],
        "descripcion_media_caracteres": r(media(x["descripcion_caracteres"] for x in videos), 0),
        "descripciones_cortas_pct": r(100 * sum(x["descripcion_caracteres"] < 200 for x in videos) / n, 0),
        "con_enlaces_pct": r(100 * sum(x["descripcion_tiene_enlaces"] for x in videos) / n, 0),
        "con_hashtags_pct": r(100 * sum(x["descripcion_hashtags"] > 0 for x in videos) / n, 0),
        "con_subtitulos_pct": r(100 * sum(x["subtitulos"] for x in videos) / n, 0),
    }

    # --- Correlaciones (solo orientativas) ---
    vd = [x["vistas_dia"] for x in videos]
    correlaciones = {
        "duracion_vs_vistas_dia": r(pearson([x["duracion_s"] for x in videos], vd)),
        "caracteres_titulo_vs_vistas_dia": r(pearson([x["titulo_caracteres"] for x in videos], vd)),
        "engagement_vs_vistas_dia": r(pearson([x["engagement_pct"] for x in videos], vd)),
        "edad_vs_vistas": r(pearson([x["edad_dias"] for x in videos], [x["vistas"] for x in videos])),
    }

    # --- Avisos de calidad de los datos ---
    avisos = []
    if n < 5:
        avisos.append(f"Muestra muy pequeña ({n} vídeos): las tendencias y comparativas son solo indicativas.")
    elif n < 10:
        avisos.append(f"Muestra reducida ({n} vídeos): interpreta las diferencias con prudencia.")
    jovenes = [x for x in videos if x["edad_dias"] < 7]
    if jovenes:
        avisos.append(f"{len(jovenes)} vídeo(s) tienen menos de 7 días: sus vistas aún están creciendo, "
                      "por eso se comparan las vistas por día además de las totales.")
    if any(x["likes"] is None for x in videos):
        avisos.append("Algunos vídeos ocultan los «me gusta»: su engagement está infravalorado.")
    if any(x["comentarios"] is None for x in videos):
        avisos.append("Algunos vídeos tienen los comentarios desactivados.")
    if len({x["formato"] for x in videos}) > 1:
        avisos.append("Hay formatos mezclados (Shorts, vídeos largos o directos) que se comportan de forma distinta; "
                      "compáralos por separado. Los Shorts se detectan por duración (estimación).")
    if subs is None:
        avisos.append("El canal oculta su número de suscriptores.")
    avisos.append("Los datos son públicos (Data API): no incluyen retención, CTR de miniaturas, "
                  "minutos vistos ni fuentes de tráfico, que solo están en YouTube Studio.")

    metricas = {
        "generado": datos["generado"],
        "canal": canal,
        "filtro": datos.get("filtro", {}),
        "resumen": resumen,
        "tendencias": tendencias,
        # Solo si hay formatos mezclados: la misma tendencia sin Shorts ni directos,
        # que suelen distorsionar la comparación.
        "tendencias_solo_videos_largos": tendencias_largos,
        "destacados": destacados,
        "por_formato": agrupar(videos, lambda x: x["formato"]),
        "por_dia_semana": agrupar(videos, lambda x: x["dia_semana"], DIAS),
        "por_franja_horaria": agrupar(videos, lambda x: x["franja"], [f for _, f in FRANJAS]),
        "por_tramo_duracion": agrupar(videos, lambda x: x["tramo_duracion"], [t for _, t in TRAMOS]),
        "titulos": titulos,
        "metadatos": metadatos,
        "correlaciones": correlaciones,
        "avisos": avisos,
        "videos": videos,
    }
    ruta = Path(a.salida).expanduser()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(metricas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Métricas de {n} vídeos guardadas en {ruta}")
    t = tendencias["vistas_dia"]
    print(f"Vistas/día: mediana {resumen['vistas_dia_mediana']} · tendencia {t['lectura']} ({t['cambio_pct']} %)")
    print(f"Engagement global: {resumen['engagement_global_pct']} %")


if __name__ == "__main__":
    main()
