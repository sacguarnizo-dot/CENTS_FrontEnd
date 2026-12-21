"""
CENTS - Consejos financieros diarios y alertas de presupuesto.
Consulta `/consejos/diario` y `/consejos` en el backend cuando está activo,
con respaldo determinístico por día local para mantener variación diaria sin conexión.
"""

from datetime import date

from servicios.api_cliente import api
from servicios.config import usa_api
from servicios.tareas import ejecutar_async

CONSEJOS_LOCALES = [
    {
        "titulo": "Revisa tus gastos cada semana",
        "contenido": "Revisa tus gastos cada semana para mantener tu presupuesto. Pequeñas revisiones periódicas evitan sorpresas a fin de mes.",
    },
    {
        "titulo": "Automatiza tu ahorro",
        "contenido": "Aparta un porcentaje fijo de tus ingresos apenas los recibas, antes de distribuir el resto de tus gastos.",
    },
    {
        "titulo": "Controla los gastos hormiga",
        "contenido": "Identifica pequeños consumos diarios (cafés, snacks o envíos) que acumulados reducen tu capacidad de ahorro mensual.",
    },
    {
        "titulo": "Crea un fondo de emergencia",
        "contenido": "Procura construir un respaldo equivalente a 3 meses de gastos esenciales para cubrir imprevistos sin endeudarte.",
    },
    {
        "titulo": "Ajusta categorías al límite",
        "contenido": "Si una categoría supera el 85% del presupuesto antes de fin de mes, pausa consumos no esenciales hasta el próximo ciclo.",
    },
    {
        "titulo": "Diversifica tus inversiones",
        "contenido": "Combina instrumentos de renta fija para estabilidad con renta variable a mediano o largo plazo.",
    },
    {
        "titulo": "Registra cada comprobante",
        "contenido": "Adjuntar foto o PDF de tus comprobantes facilita conciliar tus gastos y detectar cobros duplicados.",
    },
]


def consejo_del_dia_local():
    """Devuelve el consejo determinístico correspondiente al día actual."""
    idx = date.today().toordinal() % len(CONSEJOS_LOCALES)
    return dict(CONSEJOS_LOCALES[idx])


def recomendaciones_locales(excluir_titulo=""):
    lista = [c for c in CONSEJOS_LOCALES if c["titulo"] != excluir_titulo]
    return [dict(c) for c in lista[:4]]


def cargar_consejo_diario_async(al_listo):
    """Obtiene el consejo del día del backend; si falla o no hay red, mantiene el consejo diario local."""
    local = consejo_del_dia_local()
    if al_listo:
        al_listo(local)
    if not usa_api() or not api.token:
        return

    def pedir():
        return api.solicitar("GET", "/consejos/diario")

    def ok(res):
        if isinstance(res, dict) and (res.get("contenido") or res.get("titulo")):
            if al_listo:
                al_listo({
                    "titulo": str(res.get("titulo") or "Consejo del día"),
                    "contenido": str(res.get("contenido") or res.get("titulo") or local["contenido"]),
                })

    ejecutar_async(pedir, ok, lambda _e: None)


def cargar_consejos_async(al_listo):
    """Obtiene el consejo diario y la lista de consejos desde el backend con respaldo local."""
    diario_local = consejo_del_dia_local()
    if al_listo:
        al_listo(diario_local, recomendaciones_locales(diario_local["titulo"]))
    if not usa_api() or not api.token:
        return

    def pedir():
        diario = api.solicitar("GET", "/consejos/diario")
        lista = api.solicitar("GET", "/consejos")
        return diario, lista

    def ok(res):
        diario, lista = res
        d_item = diario_local
        if isinstance(diario, dict) and (diario.get("contenido") or diario.get("titulo")):
            d_item = {
                "titulo": str(diario.get("titulo") or "Consejo del día"),
                "contenido": str(diario.get("contenido") or diario.get("titulo") or ""),
            }
        recs = []
        if isinstance(lista, list):
            for c in lista:
                if not isinstance(c, dict):
                    continue
                tit = str(c.get("titulo") or "").strip()
                cont = str(c.get("contenido") or "").strip()
                if tit and cont and tit != d_item["titulo"]:
                    recs.append({"titulo": tit, "contenido": cont})
        if not recs:
            recs = recomendaciones_locales(d_item["titulo"])
        if al_listo:
            al_listo(d_item, recs[:5])

    ejecutar_async(pedir, ok, lambda _e: None)


def evaluar_alerta_presupuesto(presupuestos, notificaciones, categoria):
    """Devuelve `(mensaje, tipo)` si la categoría alcanzó >=85% o superó el 100% de su presupuesto."""
    if not categoria or not notificaciones.get("general", True) or not notificaciones.get("presupuesto", True):
        return None
    objetivo = str(categoria).strip().lower()
    for p in presupuestos or ():
        if str(p.get("categoria") or "").strip().lower() != objetivo:
            continue
        limite = float(p.get("limite") or 0.0)
        if limite <= 0:
            return None
        gastado = float(p.get("gastado") or 0.0)
        pct = int((gastado / limite) * 100)
        nombre_cat = p.get("categoria") or categoria
        if pct > 100:
            return (f"Presupuesto de {nombre_cat} excedido ({pct}%).", "error")
        if pct >= 85:
            return (f"Presupuesto de {nombre_cat} cerca del límite ({pct}%).", "info")
    return None
