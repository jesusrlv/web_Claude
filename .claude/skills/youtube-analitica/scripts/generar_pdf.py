#!/usr/bin/env python3
"""
Genera el informe PDF a partir de las métricas (analizar.py) y del análisis
redactado por Claude (analisis.json).

  python3 generar_pdf.py --metricas metricas.json --analisis analisis.json --salida informe.pdf

Requiere reportlab y matplotlib. Usa la fuente DejaVu que trae matplotlib para
que las tildes, la ñ y los símbolos se vean bien sin depender del sistema.
"""
import argparse
import json
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.ticker  # noqa: F401  (se usa como matplotlib.ticker)
    import numpy as np
    from reportlab.lib import colors
    from reportlab.lib.fonts import addMapping
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib.utils import simpleSplit
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether, NextPageTemplate,
                                    PageBreak, CondPageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
except ImportError as e:
    print(f"ERROR: falta una dependencia ({e.name}). Instala con: python3 -m pip install --user reportlab matplotlib",
          file=sys.stderr)
    sys.exit(1)

# ---------- Paleta ----------
TINTA = colors.HexColor("#1F2937")
SUAVE = colors.HexColor("#6B7280")
FONDO = colors.HexColor("#F3F4F6")
LINEA = colors.HexColor("#E5E7EB")
ACENTO = colors.HexColor("#C4302B")
VERDE = colors.HexColor("#0F766E")
AMBAR = colors.HexColor("#B45309")
AZUL = colors.HexColor("#1D4ED8")
HEX = {"acento": "#C4302B", "verde": "#0F766E", "ambar": "#B45309", "azul": "#1D4ED8",
       "gris": "#9CA3AF", "tinta": "#1F2937", "suave": "#6B7280", "linea": "#E5E7EB"}
COLOR_FORMATO = {"vídeo largo": HEX["acento"], "short": HEX["azul"], "directo/estreno": HEX["ambar"]}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]

# ---------- Fuentes ----------
TTF = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", str(TTF / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DV-B", str(TTF / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DV-I", str(TTF / "DejaVuSans-Oblique.ttf")))
addMapping("DV", 0, 0, "DV")
addMapping("DV", 1, 0, "DV-B")
addMapping("DV", 0, 1, "DV-I")
addMapping("DV", 1, 1, "DV-B")
GLIFOS = set(pdfmetrics.getFont("DV").face.charToGlyph.keys())

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": HEX["linea"],
    "axes.labelcolor": HEX["suave"], "xtick.color": HEX["suave"], "ytick.color": HEX["suave"],
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": HEX["linea"], "grid.linewidth": 0.6, "axes.axisbelow": True,
    "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": HEX["tinta"],
})

# ---------- Estilos de texto ----------
def estilo(nombre, **kw):
    base = dict(fontName="DV", fontSize=9.5, leading=13.5, textColor=TINTA)
    base.update(kw)
    return ParagraphStyle(nombre, **base)

E = {
    "cuerpo": estilo("cuerpo", spaceAfter=6),
    "h1": estilo("h1", fontName="DV-B", fontSize=16, leading=20, spaceBefore=6, spaceAfter=10, textColor=TINTA),
    "h2": estilo("h2", fontName="DV-B", fontSize=11.5, leading=15, spaceBefore=10, spaceAfter=6),
    "item_t": estilo("item_t", fontName="DV-B", fontSize=10, leading=13.5, spaceAfter=2),
    "item_d": estilo("item_d", fontSize=9.2, leading=13),
    "item_e": estilo("item_e", fontName="DV-I", fontSize=8.3, leading=11.5, textColor=SUAVE, spaceBefore=3),
    "nota": estilo("nota", fontSize=8, leading=11, textColor=SUAVE),
    "celda": estilo("celda", fontSize=7.8, leading=10),
    "celda_b": estilo("celda_b", fontName="DV-B", fontSize=7.8, leading=10, textColor=colors.white),
    "kpi_v": estilo("kpi_v", fontName="DV-B", fontSize=15, leading=18, alignment=1),
    "kpi_l": estilo("kpi_l", fontSize=7.5, leading=9.5, textColor=SUAVE, alignment=1),
    "vineta": estilo("vineta", leftIndent=12, bulletIndent=2, spaceAfter=3),
}


def limpiar(texto):
    """Quita caracteres que la fuente no puede dibujar (p. ej. emojis)."""
    t = "".join(ch for ch in str(texto) if ord(ch) in GLIFOS or ch in "\n\t ")
    return re.sub(r"[ \t]+", " ", t).strip()


def md(texto):
    """Escapa el texto para reportlab y convierte **negrita** en <b>."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(limpiar(texto)))


def P(texto, est="cuerpo"):
    return Paragraph(md(texto), E[est])


def num(x, dec=0):
    if x is None:
        return "—"
    s = f"{x:,.{dec}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x, dec=1, signo=False):
    if x is None:
        return "—"
    return ("+" if signo and x > 0 else "") + num(x, dec) + " %"


def duracion(seg):
    h, resto = divmod(int(seg or 0), 3600)
    m, s = divmod(resto, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def fecha_larga(iso):
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def fecha_corta(iso):
    return datetime.fromisoformat(iso[:10]).strftime("%d/%m/%Y")


# ---------- Gráficas ----------
def guardar(fig, carpeta, nombre):
    ruta = Path(carpeta) / f"{nombre}.png"
    fig.tight_layout()
    fig.savefig(ruta, dpi=200)
    plt.close(fig)
    return ruta


def etiquetas_x(ax, n):
    paso = 1 if n <= 20 else (2 if n <= 40 else 5)
    pos = list(range(0, n, paso))
    ax.set_xticks(pos)
    ax.set_xticklabels([f"V{i + 1}" for i in pos], fontsize=7.5)


def grafica_vistas(videos, carpeta):
    fig, ax = plt.subplots(figsize=(8, 3.2))
    x = range(len(videos))
    cols = [COLOR_FORMATO.get(v["formato"], HEX["gris"]) for v in videos]
    ax.bar(x, [v["vistas"] for v in videos], color=cols, width=0.7)
    med = float(np.median([v["vistas"] for v in videos]))
    linea = ax.axhline(med, color=HEX["tinta"], ls="--", lw=0.9, label=f"mediana ({num(med)})")
    from matplotlib.patches import Patch
    formatos = list(dict.fromkeys(v["formato"] for v in videos))
    manejadores = [Patch(color=COLOR_FORMATO.get(f, HEX["gris"]), label=f) for f in formatos] if len(formatos) > 1 else []
    ax.legend(handles=manejadores + [linea], fontsize=7.5, frameon=False,
              loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.set_title("Vistas totales por vídeo (orden cronológico)")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: num(v)))
    etiquetas_x(ax, len(videos))
    return guardar(fig, carpeta, "vistas")


def grafica_vistas_dia(videos, carpeta):
    fig, ax = plt.subplots(figsize=(8, 3.0))
    y = [v["vistas_dia"] for v in videos]
    x = np.arange(len(y))
    ax.plot(x, y, color=HEX["acento"], marker="o", lw=1.8, ms=4)
    if len(y) >= 3:
        a, b = np.polyfit(x, y, 1)
        ax.plot(x, a * x + b, color=HEX["tinta"], ls="--", lw=1, label="tendencia lineal")
        ax.legend(fontsize=7.5, frameon=False, loc="upper left")
    ax.set_ylim(bottom=0)
    ax.set_title("Vistas por día desde la publicación")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: num(v)))
    etiquetas_x(ax, len(videos))
    return guardar(fig, carpeta, "vistas_dia")


def grafica_engagement(videos, carpeta):
    datos = [(i, v["engagement_pct"]) for i, v in enumerate(videos) if v["engagement_pct"] is not None]
    if not datos:
        return None
    fig, ax = plt.subplots(figsize=(8, 2.8))
    med = float(np.median([e for _, e in datos]))
    ax.bar([i for i, _ in datos], [e for _, e in datos],
           color=[HEX["verde"] if e >= med else HEX["gris"] for _, e in datos], width=0.7)
    linea = ax.axhline(med, color=HEX["tinta"], ls="--", lw=0.9, label=f"mediana ({num(med, 2)} %)")
    ax.legend(handles=[linea], fontsize=7.5, frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.set_title("Engagement por vídeo: (me gusta + comentarios) / vistas")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: num(v, 1) + " %"))
    etiquetas_x(ax, len(videos))
    return guardar(fig, carpeta, "engagement")


def grafica_duracion(videos, carpeta):
    if len(videos) < 4:
        return None
    fig, ax = plt.subplots(figsize=(8, 3.0))
    for i, v in enumerate(videos):
        ax.scatter(v["duracion_s"] / 60, v["vistas_dia"], s=36,
                   color=COLOR_FORMATO.get(v["formato"], HEX["gris"]), alpha=0.85)
        ax.annotate(f"V{i + 1}", (v["duracion_s"] / 60, v["vistas_dia"]), fontsize=6.5,
                    xytext=(3, 3), textcoords="offset points", color=HEX["suave"])
    ax.set_xlabel("Duración (minutos)")
    ax.set_ylabel("Vistas por día")
    ax.grid(True, axis="both")
    ax.set_title("Duración frente a vistas por día")
    return guardar(fig, carpeta, "duracion")


def grafica_grupos(grupos, titulo, carpeta, nombre):
    grupos = [g for g in grupos if g["vistas_dia_mediana"] is not None]
    if len(grupos) < 2:
        return None
    fig, ax = plt.subplots(figsize=(8, 2.6))
    nombres = [g["grupo"] for g in grupos]
    vals = [g["vistas_dia_mediana"] for g in grupos]
    barras = ax.bar(nombres, vals, color=HEX["azul"], width=0.6)
    for b, g in zip(barras, grupos):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height(), f"{g['videos']} víd.",
                ha="center", va="bottom", fontsize=7, color=HEX["suave"])
    ax.set_title(titulo)
    ax.tick_params(axis="x", labelsize=7.5)
    return guardar(fig, carpeta, nombre)


def imagen(ruta, ancho=17 * cm):
    if not ruta:
        return []
    from reportlab.lib.utils import ImageReader
    w, h = ImageReader(str(ruta)).getSize()
    return [Image(str(ruta), width=ancho, height=ancho * h / w), Spacer(1, 8)]


# ---------- Bloques del informe ----------
def normalizar_item(it):
    if isinstance(it, str):
        return {"titulo": "", "detalle": it, "evidencia": ""}
    return {"titulo": it.get("titulo", ""), "detalle": it.get("detalle", ""),
            "evidencia": it.get("evidencia", "")}


def tarjetas(items, color):
    bloques = []
    for it in map(normalizar_item, items or []):
        contenido = []
        if it["titulo"]:
            contenido.append(P(it["titulo"], "item_t"))
        if it["detalle"]:
            contenido.append(P(it["detalle"], "item_d"))
        if it["evidencia"]:
            contenido.append(P("Dato: " + it["evidencia"], "item_e"))
        t = Table([["", contenido]], colWidths=[0.18 * cm, 16.8 * cm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), color),
            ("BACKGROUND", (1, 0), (1, 0), FONDO),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (1, 0), (1, 0), 9), ("RIGHTPADDING", (1, 0), (1, 0), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        bloques += [KeepTogether(t), Spacer(1, 6)]
    if not bloques:
        bloques.append(P("Sin elementos en esta sección.", "nota"))
    return bloques


def tabla(cabecera, filas, anchos, alinear_derecha=()):
    datos = [[Paragraph(md(c), E["celda_b"]) for c in cabecera]]
    for f in filas:
        datos.append([c if not isinstance(c, str) else Paragraph(md(c), E["celda"]) for c in f])
    t = Table(datos, colWidths=anchos, repeatRows=1)
    estilos = [
        ("BACKGROUND", (0, 0), (-1, 0), TINTA),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINEA),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]
    for i in range(1, len(datos)):
        if i % 2 == 0:
            estilos.append(("BACKGROUND", (0, i), (-1, i), FONDO))
    t.setStyle(TableStyle(estilos))
    return t


def kpis(m):
    r = m["resumen"]
    solo_largos = m.get("tendencias_solo_videos_largos")
    tv = (solo_largos or m["tendencias"])["vistas_dia"]
    etiqueta_t = "tendencia vistas/día" + (" en vídeos largos" if solo_largos else "")
    celdas = [
        (num(r["videos"]), "vídeos analizados"),
        (num(r["vistas_total"]), "vistas en el periodo"),
        (num(r["vistas_dia_mediana"], 1), "vistas/día (mediana)"),
        (pct(r["engagement_global_pct"], 2), "engagement global"),
        (num(r["publicaciones_por_semana"], 1) if r["publicaciones_por_semana"] else "—", "publicaciones/semana"),
        (num(r["suscriptores"]) if r["suscriptores"] is not None else "oculto", "suscriptores"),
        (tv["lectura"].capitalize(), f"{etiqueta_t} ({pct(tv['cambio_pct'], 0, True)})"),
        (duracion(r["duracion_media_min"] * 60), "duración media"),
    ]
    filas = []
    for i in range(0, 8, 4):
        filas.append([[Paragraph(md(v), E["kpi_v"]), Paragraph(md(l), E["kpi_l"])] for v, l in celdas[i:i + 4]])
    t = Table(filas, colWidths=[4.25 * cm] * 4)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), FONDO),
        ("BOX", (0, 0), (-1, -1), 0, colors.white),
        ("INNERGRID", (0, 0), (-1, -1), 3, colors.white),
        ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def tabla_tendencias(tendencias):
    formatos = {"duracion_s": duracion, "engagement_pct": lambda v: pct(v, 2),
                "vistas": lambda v: num(v), "vistas_dia": lambda v: num(v, 1)}
    filas = []
    for clave, t in tendencias.items():
        fmt = formatos.get(clave, lambda v: num(v, 1))
        filas.append([t["metrica"].capitalize(),
                      fmt(t["mediana_mitad_antigua"]) if t["mediana_mitad_antigua"] is not None else "—",
                      fmt(t["mediana_mitad_reciente"]) if t["mediana_mitad_reciente"] is not None else "—",
                      pct(t["cambio_pct"], 1, True), t["lectura"]])
    return tabla(["Métrica", "Mitad más antigua (mediana)", "Mitad más reciente (mediana)", "Cambio", "Lectura"],
                 filas, [3.6 * cm, 3.6 * cm, 3.6 * cm, 2.4 * cm, 3.8 * cm])


def color_prioridad(p):
    p = (p or "").lower()
    return ACENTO if p.startswith("alt") else (AMBAR if p.startswith("med") else VERDE)


def construir(metricas, analisis, salida):
    canal = metricas["canal"]
    res = metricas["resumen"]
    videos = metricas["videos"]
    nombre_canal = limpiar(canal.get("titulo") or "Canal de YouTube")
    periodo = f"{fecha_corta(res['periodo_inicio'])} – {fecha_corta(res['periodo_fin'])}"
    generado = fecha_larga(metricas["generado"])
    carpeta = tempfile.mkdtemp(prefix="yt-informe-")

    def portada(c, doc):
        w, h = A4
        c.setFillColor(ACENTO)
        c.rect(0, h - 9 * cm, w, 9 * cm, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("DV-B", 10)
        c.drawString(2 * cm, h - 2.4 * cm, "INFORME DE ANALÍTICA DE YOUTUBE")
        c.setFont("DV-B", 26)
        y = h - 4.2 * cm
        for linea in simpleSplit(nombre_canal, "DV-B", 26, w - 4 * cm)[:3]:
            c.drawString(2 * cm, y, linea)
            y -= 1.1 * cm
        c.setFont("DV", 11)
        c.drawString(2 * cm, h - 8 * cm, limpiar(canal.get("handle") or canal.get("url") or ""))
        c.setFillColor(TINTA)
        c.setFont("DV-B", 13)
        c.drawString(2 * cm, h - 11 * cm, f"{res['videos']} vídeos analizados")
        c.setFont("DV", 11)
        c.setFillColor(SUAVE)
        c.drawString(2 * cm, h - 11.8 * cm, f"Periodo de publicación: {periodo}")
        c.drawString(2 * cm, h - 12.5 * cm, f"Generado el {generado}")
        c.setFont("DV", 8)
        c.drawString(2 * cm, 2 * cm, "Fuente: YouTube Data API v3 (datos públicos). Análisis elaborado con Claude.")

    def pie(c, doc):
        w, _ = A4
        c.setStrokeColor(LINEA)
        c.line(2 * cm, 1.6 * cm, w - 2 * cm, 1.6 * cm)
        c.setFont("DV", 7.5)
        c.setFillColor(SUAVE)
        c.drawString(2 * cm, 1.15 * cm, f"{nombre_canal[:60]} · Informe de analítica de YouTube · {periodo}")
        c.drawRightString(w - 2 * cm, 1.15 * cm, f"Página {doc.page}")
        c.setFillColor(ACENTO)
        c.rect(2 * cm, A4[1] - 1.3 * cm, 1.2 * cm, 0.12 * cm, stroke=0, fill=1)

    doc = BaseDocTemplate(str(salida), pagesize=A4, title=f"Informe de YouTube · {nombre_canal}",
                          author="Claude", subject="Analítica del canal de YouTube",
                          leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm, bottomMargin=2.2 * cm)
    marco = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="marco")
    doc.addPageTemplates([PageTemplate("portada", [marco], onPage=portada),
                          PageTemplate("normal", [marco], onPage=pie)])

    s = [NextPageTemplate("normal"), PageBreak()]

    # 1. Resumen ejecutivo
    s.append(P("Resumen ejecutivo", "h1"))
    for parrafo in re.split(r"\n\s*\n", analisis.get("resumen_ejecutivo", "")):
        if parrafo.strip():
            s.append(P(parrafo))
    s += [Spacer(1, 6), kpis(metricas), Spacer(1, 10)]

    # 2. Tendencias
    s += [CondPageBreak(12 * cm), P("Tendencias", "h1")]
    s.append(tabla_tendencias(metricas["tendencias"]))
    if metricas.get("tendencias_solo_videos_largos"):
        s += [Spacer(1, 6), P("Solo vídeos largos (sin Shorts ni directos)", "h2"),
              tabla_tendencias(metricas["tendencias_solo_videos_largos"])]
    s.append(Spacer(1, 10))
    s += imagen(grafica_vistas(videos, carpeta))
    s += imagen(grafica_vistas_dia(videos, carpeta))
    s += tarjetas(analisis.get("tendencias"), AZUL)

    # 3. Hallazgos
    s += [CondPageBreak(6 * cm), P("Hallazgos clave", "h1")]
    s += tarjetas(analisis.get("hallazgos"), TINTA)

    # 4. Interacción, formatos y calendario
    s += [CondPageBreak(10 * cm), P("Interacción, formatos y calendario", "h1")]
    s += imagen(grafica_engagement(videos, carpeta))
    s += imagen(grafica_duracion(videos, carpeta))
    filas = [[g["grupo"], num(g["videos"]), num(g["vistas_mediana"]), num(g["vistas_dia_mediana"], 1),
              pct(g["engagement_mediano_pct"], 2)] for g in metricas["por_formato"] + metricas["por_tramo_duracion"]]
    s.append(KeepTogether([P("Rendimiento por formato y duración", "h2"),
                           tabla(["Grupo", "Vídeos", "Vistas (mediana)", "Vistas/día (mediana)", "Engagement (mediana)"],
                                 filas, [5 * cm, 2 * cm, 3.3 * cm, 3.3 * cm, 3.4 * cm])]))
    s.append(Spacer(1, 8))
    s.append(CondPageBreak(7 * cm))
    s += imagen(grafica_grupos(metricas["por_dia_semana"], "Vistas/día (mediana) según el día de publicación",
                               carpeta, "dias"))

    # 5. Oportunidades y 6. Puntos a mejorar
    s += [CondPageBreak(6 * cm), P("Oportunidades", "h1")]
    s += tarjetas(analisis.get("oportunidades"), VERDE)
    s += [CondPageBreak(6 * cm), P("Puntos a mejorar", "h1")]
    s += tarjetas(analisis.get("puntos_mejora"), AMBAR)

    # 7. Plan de acción
    recs = analisis.get("recomendaciones") or []
    if recs:
        s += [CondPageBreak(8 * cm), P("Plan de acción", "h1")]
        filas = []
        for rec in recs:
            if isinstance(rec, str):
                rec = {"accion": rec}
            prioridad = (rec.get("prioridad") or "media").capitalize()
            color = color_prioridad(rec.get("prioridad")).hexval()[2:]
            celda = Paragraph(f'<font color="#{color}"><b>{md(prioridad)}</b></font>', E["celda"])
            filas.append([celda, rec.get("accion", ""), rec.get("impacto", ""), rec.get("plazo", "")])
        t = tabla(["Prioridad", "Acción", "Impacto esperado", "Plazo"], filas,
                  [2.2 * cm, 7.6 * cm, 4.8 * cm, 2.4 * cm])
        s.append(t)
        ideas = analisis.get("ideas_contenido") or []
        if ideas:
            s += [Spacer(1, 10), P("Ideas para próximos vídeos", "h2")]
            s += [Paragraph(md(i), E["vineta"], bulletText="•") for i in ideas]

    # 8. Detalle por vídeo
    s += [CondPageBreak(8 * cm), P("Detalle por vídeo", "h1"),
          P("V1 es el vídeo más antiguo del periodo. «Índice» compara sus vistas por día con la mediana "
            "del periodo (1,00 = en la mediana).", "nota"), Spacer(1, 4)]
    filas = []
    for v in videos:
        filas.append([f"V{v['numero']}", v["titulo"], fecha_corta(v["publicado"]), duracion(v["duracion_s"]),
                      num(v["vistas"]), num(v["vistas_dia"], 1), pct(v["engagement_pct"], 2),
                      num(v["indice_vs_mediana"], 2)])
    s.append(tabla(["#", "Título", "Publicado", "Duración", "Vistas", "Vistas/día", "Engag.", "Índice"],
                   filas, [0.8 * cm, 5.5 * cm, 1.9 * cm, 1.8 * cm, 1.6 * cm, 1.9 * cm, 1.8 * cm, 1.7 * cm]))

    # 9. Metodología y limitaciones
    s += [Spacer(1, 14), CondPageBreak(5 * cm), P("Metodología y limitaciones", "h2")]
    s.append(P("Datos públicos obtenidos de la YouTube Data API v3 el "
               f"{generado}. Las vistas por día dividen las vistas totales entre los días transcurridos desde la "
               "publicación; el engagement es (me gusta + comentarios) / vistas. Las tendencias comparan la mediana "
               "de la mitad más antigua del periodo con la de la mitad más reciente.", "nota"))
    for aviso in list(metricas.get("avisos", [])) + list(analisis.get("limitaciones") or []):
        s.append(Paragraph(md(aviso), E["nota"], bulletText="•"))

    doc.build(s)
    return doc.page


def main():
    p = argparse.ArgumentParser(description="Genera el informe PDF de analítica de YouTube.")
    p.add_argument("--metricas", required=True)
    p.add_argument("--analisis", required=True)
    p.add_argument("--salida", required=True)
    a = p.parse_args()
    metricas = json.loads(Path(a.metricas).expanduser().read_text(encoding="utf-8"))
    try:
        analisis = json.loads(Path(a.analisis).expanduser().read_text(encoding="utf-8"))
    except ValueError as e:
        print(f"ERROR: analisis.json no es un JSON válido: {e}", file=sys.stderr)
        sys.exit(1)
    faltan = [k for k in ("resumen_ejecutivo", "hallazgos", "oportunidades", "puntos_mejora", "recomendaciones")
              if not analisis.get(k)]
    if faltan:
        print(f"AVISO: faltan secciones en analisis.json: {', '.join(faltan)}", file=sys.stderr)
    salida = Path(a.salida).expanduser()
    salida.parent.mkdir(parents=True, exist_ok=True)
    paginas = construir(metricas, analisis, salida)
    print(f"PDF generado: {salida} ({paginas} páginas)")


if __name__ == "__main__":
    main()
