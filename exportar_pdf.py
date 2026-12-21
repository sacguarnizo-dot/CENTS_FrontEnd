"""
CENTS - Exportación a PDF (escritorio y móvil)
    exportar_gastos(registros)
    exportar_inversiones(renta_fija, renta_variable)
En escritorio abre diálogo para guardar; en móvil (Android/iOS) guarda en la carpeta
de Descargas / Documentos accesible de la app sin depender de tkinter.
"""
import os
from datetime import date

from kivy.app import App
from kivy.logger import Logger
from kivy.utils import platform

import sesion
from i18n import traducir, dinero
from utilidades import fecha_orden


class ReportlabNoInstalado(Exception):
    pass


def _es_movil():
    return platform in ("android", "ios")


def _carpeta_exportacion_movil():
    if platform == "android":
        try:
            from android.permissions import Permission, request_permissions
            perms = [p for p in (getattr(Permission, "WRITE_EXTERNAL_STORAGE", None), getattr(Permission, "READ_EXTERNAL_STORAGE", None)) if p]
            if perms:
                request_permissions(perms)
        except Exception:
            pass
        candidatos = []
        try:
            from android.storage import primary_external_storage_path
            candidatos.append(os.path.join(primary_external_storage_path(), "Download", "CENTS"))
        except Exception:
            pass
        candidatos.append("/storage/emulated/0/Download/CENTS")
        candidatos.append(os.path.join(sesion.carpeta_datos(), "reportes"))
        for carpeta in candidatos:
            try:
                os.makedirs(carpeta, exist_ok=True)
                prueba = os.path.join(carpeta, ".write_test")
                with open(prueba, "w", encoding="utf-8") as f:
                    f.write("ok")
                os.remove(prueba)
                return carpeta
            except OSError:
                continue

    if platform == "ios":
        carpeta = os.path.join(sesion.carpeta_datos(), "reportes")
        os.makedirs(carpeta, exist_ok=True)
        return carpeta

    carpeta = os.path.join(os.path.expanduser("~"), "Downloads")
    os.makedirs(carpeta, exist_ok=True)
    return carpeta


def _publicar_en_descargas_android(ruta_local):
    """En Android 10+ (API 29+) copia también el PDF a MediaStore.Downloads para verlo en Descargas."""
    if platform != "android" or not ruta_local or not os.path.isfile(ruta_local):
        return ""
    if "/Download/" in ruta_local.replace("\\", "/"):
        return ruta_local
    try:
        from jnius import autoclass

        BuildVersion = autoclass("android.os.Build$VERSION")
        if int(BuildVersion.SDK_INT) < 29:
            return ruta_local
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        ContentValues = autoclass("android.content.ContentValues")
        MediaStoreDownloads = autoclass("android.provider.MediaStore$Downloads")

        nombre = os.path.basename(ruta_local)
        resolver = PythonActivity.mActivity.getContentResolver()
        valores = ContentValues()
        valores.put("_display_name", nombre)
        valores.put("mime_type", "application/pdf")
        valores.put("relative_path", "Download/CENTS")
        uri = resolver.insert(MediaStoreDownloads.EXTERNAL_CONTENT_URI, valores)
        if uri is None:
            return ruta_local
        out_stream = resolver.openOutputStream(uri)
        if out_stream is None:
            return ruta_local
        try:
            with open(ruta_local, "rb") as f:
                datos = f.read()
            out_stream.write(datos)
            out_stream.flush()
        finally:
            out_stream.close()
        return os.path.join("Download", "CENTS", nombre)
    except Exception as e:
        Logger.warning(f"CENTS: no se pudo publicar PDF en MediaStore.Downloads ({e})")
        return ruta_local


def _pedir_ruta(nombre):
    if not _es_movil():
        raiz = None
        try:
            import tkinter as tk
            from tkinter import filedialog
            raiz = tk.Tk()
            raiz.withdraw()
            raiz.attributes("-topmost", True)
            return filedialog.asksaveasfilename(
                parent=raiz,
                title=traducir("Exportar historial"),
                defaultextension=".pdf",
                initialfile=nombre,
                filetypes=[("PDF", "*.pdf")],
            ) or ""
        except Exception:
            pass
        finally:
            if raiz is not None:
                try:
                    raiz.destroy()
                except Exception:
                    pass

    carpeta = _carpeta_exportacion_movil()
    return os.path.join(carpeta, nombre)


def _texto_pdf_ascii(texto):
    reemplazos = str.maketrans("áéíóúÁÉÍÓÚñÑüÜ€", "aeiouAEIOUnNuUE")
    limpio = str(texto or "").translate(reemplazos).encode("ascii", "replace").decode("ascii")
    return limpio.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _generar_pdf_nativo(ruta, titulo, secciones):
    """Respaldo PDF 1.4 sin dependencias externas para compilaciones móviles sin reportlab."""
    lineas = [titulo, f"{traducir('Generado el')} {date.today().strftime('%d/%m/%Y')}", ""]
    for sec in secciones:
        if sec.get("titulo"):
            lineas.append(sec["titulo"])
        lineas.append(" | ".join(str(c) for c in sec["columnas"]))
        for fila in sec["filas"]:
            lineas.append(" | ".join(str(c) for c in fila))
        if sec.get("total"):
            lineas.append(f"{sec['total'][0]}: {sec['total'][1]}")
        lineas.append("")

    paginas = [lineas[i:i + 44] for i in range(0, max(1, len(lineas)), 44)]
    objetos = ["", "<< /Type /Catalog /Pages 2 0 R >>", "", "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    ids_paginas = []
    for p_idx, grupo in enumerate(paginas):
        comandos = ["BT", "/F1 9 Tf", "40 800 Td"]
        for l_idx, txt in enumerate(grupo):
            if l_idx > 0:
                comandos.append("0 -16 Td")
            comandos.append(f"({_texto_pdf_ascii(txt[:115])}) Tj")
        comandos.append("ET")
        flujo = "\n".join(comandos).encode("ascii")
        cont_id = len(objetos)
        objetos.append(f"<< /Length {len(flujo)} >>\nstream\n{flujo.decode('ascii')}\nendstream")
        pag_id = len(objetos)
        ids_paginas.append(f"{pag_id} 0 R")
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {cont_id} 0 R >>"
        )
    objetos[2] = f"<< /Type /Pages /Kids [{' '.join(ids_paginas)}] /Count {len(ids_paginas)} >>"

    salida = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for idx in range(1, len(objetos)):
        offsets.append(len(salida))
        salida.extend(f"{idx} 0 obj\n{objetos[idx]}\nendobj\n".encode("ascii"))
    xref_pos = len(salida)
    salida.extend(f"xref\n0 {len(objetos)}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        salida.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    salida.extend(f"trailer\n<< /Size {len(objetos)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF".encode("ascii"))
    with open(ruta, "wb") as f:
        f.write(salida)


def _generar_pdf(ruta, titulo, secciones):
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    except ImportError:
        _generar_pdf_nativo(ruta, titulo, secciones)
        return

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
    return _publicar_en_descargas_android(ruta) or ruta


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
    return _publicar_en_descargas_android(ruta) or ruta
