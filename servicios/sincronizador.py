"""
CENTS - Sincronizador con el back
`estado` (la memoria de la interfaz) avisa de cada cambio llamando a estado.sincronizador.enviar(operacion, datos).
Si CENTS_API_URL está definida, principal.py asigna un SincronizadorAPI. Ajusta RUTAS al contrato real de tu API.
"""
from urllib.parse import quote

from servicios.api_cliente import api, ErrorServicio
from servicios.tareas import ejecutar_async

RUTAS = {
    "crear_gasto": ("POST", "/gastos"), "editar_gasto": ("PUT", "/gastos/{id}"), "eliminar_gasto": ("DELETE", "/gastos/{id}"),
    "crear_ingreso": ("POST", "/ingresos"), "editar_ingreso": ("PUT", "/ingresos/{id}"), "eliminar_ingreso": ("DELETE", "/ingresos/{id}"),
    "editar_inversion_fija": ("PUT", "/inversiones/fija/{id}"), "eliminar_inversion_fija": ("DELETE", "/inversiones/fija/{id}"),
    "editar_inversion_variable": ("PUT", "/inversiones/variable/{id}"), "eliminar_inversion_variable": ("DELETE", "/inversiones/variable/{id}"),
    "crear_presupuesto": ("POST", "/presupuestos"), "editar_limites": ("PUT", "/presupuestos/limites"), "eliminar_presupuesto": ("DELETE", "/presupuestos/{categoria}"),
    "crear_categoria": ("POST", "/categorias"), "eliminar_categoria": ("DELETE", "/categorias/{nombre}"),
    "actualizar_perfil": ("PUT", "/perfil"),
}
COLECCIONES = {"gastos": "/gastos", "ingresos": "/ingresos", "inversiones_renta_fija": "/inversiones/fija",
               "inversiones_renta_variable": "/inversiones/variable", "presupuestos": "/presupuestos", "categorias": "/categorias"}


class SincronizadorAPI:
    def __init__(self, al_error=None):
        self.al_error = al_error

    def enviar(self, operacion, datos):
        metodo, ruta = RUTAS[operacion]
        try:
            seguros = {k: quote(str(v), safe="") for k, v in (datos or {}).items()}
            ruta = ruta.format(**seguros)
        except (KeyError, IndexError):
            pass
        ejecutar_async(lambda: api.solicitar(metodo, ruta, datos), al_error=self._error)

    def cargar_todo(self, estado):
        """Pide al back todas las colecciones y las pone en `estado` (marca estado.cargando mientras tanto)."""
        estado.cargando = True

        def pedir():
            return {nombre: api.solicitar("GET", ruta) for nombre, ruta in COLECCIONES.items()}

        def listo(resultado):
            for nombre, valor in resultado.items():
                if valor is not None:
                    setattr(estado, nombre, valor)
            estado.recalcular_derivados()
            estado.cargando = False

        def fallo(e):
            estado.cargando = False
            self._error(e)
        ejecutar_async(pedir, listo, fallo)

    def _error(self, e):
        if self.al_error:
            self.al_error(e.mensaje if isinstance(e, ErrorServicio) else str(e))


def activar_datos(estado, token):
    """Tras iniciar sesión (o restaurarla): si hay API, conecta `estado` con el back y carga los datos. Sin API no hace nada."""
    from servicios.config import usa_api
    if not usa_api():
        return
    from componentes.avisos import mostrar_aviso
    api.token = token
    estado.sincronizador = SincronizadorAPI(al_error=lambda m: mostrar_aviso(m, "error"))
    estado.sincronizador.cargar_todo(estado)
