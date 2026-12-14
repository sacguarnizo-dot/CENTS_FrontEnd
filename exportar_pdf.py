"""
CENTS - Exportación a PDF
    exportar_gastos(registros)                      # historial de gastos (lo que se ve con los filtros)
    exportar_inversiones(renta_fija, renta_variable)
Pide dónde guardar el archivo, genera el PDF (idioma y moneda actuales) y devuelve la ruta o "" si se canceló.
Requiere:  pip install reportlab
"""
import os
from datetime import date

from i18n import traducir, dinero
from utilidades import fecha_orden


class ReportlabNoInstalado(Exception):
    pass


def _pedir_ruta(nombre):
    import tkinter as tk
    from tkinter import filedialog
    raiz = tk.Tk()
    raiz.withdraw()
    raiz.attributes("-topmost", True)
    try:
        return filedialog.asksaveasfilename(parent=raiz, title=traducir("Exportar historial"), defaultextension=".pdf",
                                            initialfile=nombre, filetypes=[("PDF", "*.pdf")])
    finally:
        raiz.destroy()


def _generar_pdf(ruta, titulo, secciones):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    except ImportError as e:
        raise ReportlabNoInstalado() from e

    azul, gris, borde = colors.HexColor("#2563EB"), colors.HexColor("#64748B"), colors.HexColor("#E2E8F0")
    estilo_t = ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=18, leading=24, textColor=colors.HexColor("#0F172A"), spaceAfter=4)
    estilo_s = ParagraphStyle("s", fontName="Helvetica", fontSize=9, leading=12, textColor=gris, spaceAfter=14)
    estilo_h = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=colors.HexColor("#0F172A"), spaceBefore=10, spaceAfter=6)

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(gris)
        canvas.drawString(1.5 * cm, 1 * cm, "CENTS")
        canvas.drawRightString(landscape(A4)[0] - 1.5 * cm, 1 * cm, str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(ruta, pagesize=landscape(A4), leftMargin=1.5 * cm, rightMargin=1.5 * cm, topMargin=1.5 * cm, bottomMargin=1.6 * cm, title=titulo)
    hoy = date.today()
    elementos = [Paragraph(titulo, estilo_t),
                 Paragraph(f"{traducir('Generado el')} {hoy.day:02d}/{hoy.month:02d}/{hoy.year}", estilo_s)]
    for sec in secciones:
        if sec.get("titulo"):
            elementos.append(Paragraph(sec["titulo"], estilo_h))
        datos = [sec["columnas"]] + sec["filas"]
        if sec.get("total"):
            datos.append([""] * (len(sec["columnas"]) - 2) + [sec["total"][0], sec["total"][1]])
        tabla = Table(datos, repeatRows=1, colWidths=sec.get("anchos"), hAlign="LEFT")
        estilos = [
            ("BACKGROUND", (0, 0), (-1, 0), azul), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, borde), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
        for col in sec.get("derecha", []):
            estilos.append(("ALIGN", (col, 0), (col, -1), "RIGHT"))
        if sec.get("total"):
            estilos += [("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"), ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#EFF6FF"))]
        tabla.setStyle(TableStyle(estilos))
        elementos += [tabla, Spacer(1, 10)]
    doc.build(elementos, onFirstPage=pie, onLaterPages=pie)


def exportar_gastos(registros):
    """registros: lista de gastos (diccionarios). Devuelve la ruta guardada ('' si se canceló)."""
    ruta = _pedir_ruta(f"{traducir('Historial de gastos')} {date.today().isoformat()}.pdf".replace(" ", "_"))
    if not ruta:
        return ""
    filas = [[r["fecha"], r["descripcion"], traducir(r["categoria"]), traducir(r["metodo"]), dinero(r["monto"])]
             for r in sorted(registros, key=lambda r: fecha_orden(r["fecha"]), reverse=True)]
    secciones = [{"columnas": [traducir(c) for c in ("Fecha", "Descripción", "Categoría", "Método", "Monto")], "filas": filas,
                  "derecha": [4], "anchos": [90, 270, 120, 110, 100],
                  "total": (traducir("Total"), dinero(sum(r["monto"] for r in registros)))}]
    _generar_pdf(ruta, traducir("Historial de gastos"), secciones)
    return ruta


def exportar_inversiones(renta_fija, renta_variable):
    ruta = _pedir_ruta(f"{traducir('Historial de inversiones')} {date.today().isoformat()}.pdf".replace(" ", "_"))
    if not ruta:
        return ""
    fija = [[r["fecha"], r["descripcion"], r["entidad"], r["tasa"], r["dias"], dinero(r["monto"])]
            for r in sorted(renta_fija, key=lambda r: fecha_orden(r["fecha"]), reverse=True)]
    var = [[r["fecha"], r["accion"], r["broker"], dinero(r["costo"]), str(r["cantidad"]), dinero(r["monto"]), dinero(r["comision"]), dinero(r["costo_total"])]
           for r in sorted(renta_variable, key=lambda r: fecha_orden(r["fecha"]), reverse=True)]
    secciones = []
    if fija:
        secciones.append({"titulo": traducir("Renta fija"), "columnas": [traducir(c) for c in ("Fecha", "Descripción", "Entidad", "Tasa", "Plazo", "Monto")],
                          "filas": fija, "derecha": [5], "anchos": [80, 220, 160, 60, 60, 100],
                          "total": (traducir("Total"), dinero(sum(r["monto"] for r in renta_fija)))})
    if var:
        secciones.append({"titulo": traducir("Renta variable"), "columnas": [traducir(c) for c in ("Fecha", "Acción", "Broker", "Costo", "Cantidad", "Monto", "Comisión", "Costo total")],
                          "filas": var, "derecha": [3, 4, 5, 6, 7], "anchos": [75, 180, 90, 65, 60, 80, 70, 85],
                          "total": (traducir("Total"), dinero(sum(r["costo_total"] for r in renta_variable)))})
    _generar_pdf(ruta, traducir("Historial de inversiones"), secciones)
    return ruta
