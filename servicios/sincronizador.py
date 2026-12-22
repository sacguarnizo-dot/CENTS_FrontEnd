"""
CENTS - Sincronizador offline-first con SQLite y cola outbox
- Persiste cambios localmente en SQLite al instante (nunca se pierden sin red).
- Encola operaciones pendientes en `outbox` con ID local (`client_id`), timestamp y estado.
- Envía `X-Idempotency-Key` en cada mutación para evitar duplicados al reintentar.
- Sincroniza automáticamente al recuperar conexión y reporta estado discreto a la UI.
"""
import threading
from urllib.parse import quote

from kivy.clock import Clock

from servicios.almacen_local import almacen
from servicios.api_cliente import api, ErrorServicio
from servicios.tareas import ejecutar_async

RUTAS = {
    "crear_gasto": ("POST", "/gastos"),
    "editar_gasto": ("PUT", "/gastos/{id}"),
    "eliminar_gasto": ("DELETE", "/gastos/{id}"),
    "crear_ingreso": ("POST", "/ingresos"),
    "editar_ingreso": ("PUT", "/ingresos/{id}"),
    "eliminar_ingreso": ("DELETE", "/ingresos/{id}"),
    "editar_inversion_fija": ("PUT", "/inversiones/fija/{id}"),
    "eliminar_inversion_fija": ("DELETE", "/inversiones/fija/{id}"),
    "editar_inversion_variable": ("PUT", "/inversiones/variable/{id}"),
    "eliminar_inversion_variable": ("DELETE", "/inversiones/variable/{id}"),
    "crear_presupuesto": ("POST", "/presupuestos"),
    "editar_limites": ("PUT", "/presupuestos/limites"),
    "eliminar_presupuesto": ("DELETE", "/presupuestos/{categoria}"),
    "crear_categoria": ("POST", "/categorias"),
    "eliminar_categoria": ("DELETE", "/categorias/{nombre}"),
    "actualizar_perfil": ("PUT", "/perfil"),
}
COLECCIONES = {
    "gastos": "/gastos",
    "ingresos": "/ingresos",
    "inversiones_renta_fija": "/inversiones/fija",
    "inversiones_renta_variable": "/inversiones/variable",
    "presupuestos": "/presupuestos",
    "categorias": "/categorias",
}
INTERVALO_REINTENTO_SEG = 15.0


class SincronizadorAPI:
    def __init__(self, estado=None, al_error=None, al_estado_sync=None, almacen_local=None):
        self.estado = estado
        self.al_error = al_error
        self.al_estado_sync = al_estado_sync
        self.almacen = almacen_local or almacen
        self.en_linea = True
        self.sincronizando = False
        self._lock_sync = threading.Lock()
        self._evento_monitor = None

    def _notificar_estado(self):
        if not self.al_estado_sync:
            return
        pendientes = self.almacen.contar_pendientes()
        online = self.en_linea
        sinc = self.sincronizando

        def _emitir(_dt):
            if self.al_estado_sync:
                self.al_estado_sync(online, pendientes, sinc)

        Clock.schedule_once(_emitir, 0)

    def _resolver_ruta(self, operacion, datos):
        metodo, ruta = RUTAS[operacion]
        try:
            seguros = {k: quote(str(v), safe="") for k, v in (datos or {}).items()}
            ruta = ruta.format(**seguros)
        except (KeyError, IndexError):
            pass
        return metodo, ruta

    def _guardar_snapshot_estado(self, estado):
        if estado is None:
            return
        for nombre in COLECCIONES:
            self.almacen.guardar_coleccion(nombre, list(getattr(estado, nombre, [])))
        self.almacen.guardar_config("usuario_actual", dict(estado.usuario_actual))
        self.almacen.guardar_config("notificaciones", dict(estado.notificaciones))

    def enviar(self, operacion, datos):
        """Encola el cambio en SQLite outbox y dispara sincronización en segundo plano."""
        if self.estado is not None:
            entidad = self.almacen._entidad_de_operacion(operacion)
            if entidad in COLECCIONES:
                self.almacen.guardar_coleccion(entidad, list(getattr(self.estado, entidad, [])))
            elif entidad == "perfil":
                self.almacen.guardar_config("usuario_actual", dict(self.estado.usuario_actual))
        self.almacen.encolar_operacion(operacion, datos)
        self._notificar_estado()
        self.procesar_outbox()

    def procesar_outbox(self):
        """Envía en orden FIFO las operaciones pendientes con `X-Idempotency-Key`."""
        if not self._lock_sync.acquire(blocking=False):
            return
        pendientes = self.almacen.obtener_pendientes()
        if not pendientes:
            self.sincronizando = False
            self._lock_sync.release()
            self._notificar_estado()
            return

        self.sincronizando = True
        self._notificar_estado()

        def drenar():
            error_red = False
            hubo_exito = False
            error_fatal = None
            for item in pendientes:
                id_local = item["id_local"]
                cid = item["client_id"]
                operacion = item["operacion"]
                payload = item["payload"]
                if operacion not in RUTAS:
                    self.almacen.marcar_estado(id_local, "error", f"Operación desconocida: {operacion}", incrementar_intento=True)
                    continue
                self.almacen.marcar_estado(id_local, "sincronizando")
                metodo, ruta = self._resolver_ruta(operacion, payload)
                try:
                    api.solicitar(
                        metodo,
                        ruta,
                        payload if metodo != "DELETE" else None,
                        cabeceras_extra={"X-Idempotency-Key": cid},
                    )
                    self.almacen.marcar_estado(id_local, "sincronizado")
                    hubo_exito = True
                except ErrorServicio as e:
                    if e.es_error_red:
                        self.almacen.marcar_estado(id_local, "pendiente", e.mensaje, incrementar_intento=True)
                        error_red = True
                        break
                    self.almacen.marcar_estado(id_local, "error", e.mensaje, incrementar_intento=True)
                    if e.estado in (401, 403):
                        error_fatal = e.mensaje
                        break
                    error_fatal = e.mensaje
            if hubo_exito:
                self.almacen.limpiar_sincronizados()
            return error_red, error_fatal

        def listo(resultado):
            error_red, error_fatal = resultado
            self.sincronizando = False
            self.en_linea = not error_red
            self._lock_sync.release()
            self._notificar_estado()
            if error_fatal and self.al_error and not error_red:
                self.al_error(error_fatal)

        def fallo(e):
            self.sincronizando = False
            self.en_linea = False
            self._lock_sync.release()
            self._notificar_estado()
            if self.al_error and not getattr(e, "es_error_red", False):
                self._error(e)

        ejecutar_async(drenar, listo, fallo)

    def cargar_todo(self, estado, modo_offline=False):
        """Hidrata primero desde SQLite local y luego sincroniza con el servidor si hay red."""
        self.estado = estado
        locales = self.almacen.cargar_todas_colecciones()
        if locales:
            for nombre, valor in locales.items():
                if valor is not None and hasattr(estado, nombre):
                    setattr(estado, nombre, valor)
            estado.recalcular_derivados()

        if modo_offline:
            self.en_linea = False
            self._notificar_estado()
            self.iniciar_monitor()
            return

        estado.cargando = not bool(locales)
        self._notificar_estado()

        def pedir():
            return {nombre: api.solicitar("GET", ruta) for nombre, ruta in COLECCIONES.items()}

        def listo(resultado):
            self.en_linea = True
            bloqueadas = self.almacen.entidades_pendientes()
            for nombre, valor in resultado.items():
                if valor is not None and nombre not in bloqueadas:
                    setattr(estado, nombre, valor)
                    self.almacen.guardar_coleccion(nombre, valor)
            estado.recalcular_derivados()
            estado.cargando = False
            self._notificar_estado()
            if self.almacen.contar_pendientes() > 0:
                self.procesar_outbox()

        def fallo(e):
            estado.cargando = False
            if isinstance(e, ErrorServicio) and e.es_error_red:
                self.en_linea = False
            else:
                self._error(e)
            self._notificar_estado()

        ejecutar_async(pedir, listo, fallo)
        self.iniciar_monitor()

    def iniciar_monitor(self):
        """Reintenta sincronizar automáticamente al recuperar red mientras haya pendientes o esté offline."""
        if self._evento_monitor is not None:
            return
        self._evento_monitor = Clock.schedule_interval(self._tick_monitor, INTERVALO_REINTENTO_SEG)

    def detener_monitor(self):
        if self._evento_monitor is not None:
            self._evento_monitor.cancel()
            self._evento_monitor = None

    def _tick_monitor(self, _dt):
        if self.sincronizando or not api.token:
            return
        pendientes = self.almacen.contar_pendientes()
        if pendientes > 0:
            self.procesar_outbox()
        elif not self.en_linea and self.estado is not None:
            self.reintentar_conexion()

    def reintentar_conexion(self):
        """Comprueba si volvió la red y sincroniza cola pendiente o refresca colecciones."""
        if self.sincronizando or self.estado is None:
            return
        if self.almacen.contar_pendientes() > 0:
            self.procesar_outbox()
            return

        def ping():
            return api.solicitar("GET", "/auth/me")

        def ok(_resp):
            self.en_linea = True
            self._notificar_estado()
            self.cargar_todo(self.estado, modo_offline=False)

        def fail(_err):
            self.en_linea = False
            self._notificar_estado()

        ejecutar_async(ping, ok, fail)

    def _error(self, e):
        if self.al_error:
            self.al_error(e.mensaje if isinstance(e, ErrorServicio) else str(e))


def activar_datos(estado, token, modo_offline=False, al_estado_sync=None):
    """Conecta `estado` con SQLite + outbox + sync automático tras login o restauración."""
    from servicios.config import usa_api
    if not usa_api():
        return
    if estado.sincronizador is not None and hasattr(estado.sincronizador, "detener_monitor"):
        estado.sincronizador.detener_monitor()
    from componentes.avisos import mostrar_aviso
    api.token = token
    sync = SincronizadorAPI(
        estado=estado,
        al_error=lambda m: mostrar_aviso(m, "error"),
        al_estado_sync=al_estado_sync,
    )
    estado.sincronizador = sync
    sync.cargar_todo(estado, modo_offline=modo_offline)
