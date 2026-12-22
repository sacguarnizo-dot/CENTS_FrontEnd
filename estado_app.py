"""
CENTS - Estado Global y Almacén de Datos
Gestiona las transacciones, usuario, presupuestos, inversiones y temas.
"""

from datetime import date

from kivy.clock import Clock
from kivy.event import EventDispatcher
from kivy.properties import StringProperty, DictProperty, ListProperty, NumericProperty, BooleanProperty

from utilidades import en_mes_actual, parsear_fecha, formatear_fecha, mes_de, mes_actual, mes_anterior, restar_meses

# Opciones fijas de los formularios (se usan en los filtros y en las ventanas de edición)
CATEGORIAS_INGRESO = ["Salario", "Freelance", "Intereses", "Bonos"]
METODOS_GASTO = ["Efectivo", "Tarjeta", "Transferencia"]
METODOS_INGRESO = ["Efectivo", "Transferencia", "Depósito"]


class EstadoAplicacion(EventDispatcher):
    nombre_tema = StringProperty("claro")
    pantalla_actual = StringProperty("inicio")
    
    usuario_actual = DictProperty({
        "nombre": "Usuario1",
        "primer_nombre": "Steven",
        "apellido": "Guarnizo",
        "correo": "usuario@gmail.com",
        "telefono": "+593 99 000 0000",
        "id": "FIN 2026 00128",
        "tipo_cuenta": "Personal",
        "fecha_registro": "15 de octubre de 2026",
        "moneda": "USD ($)",
        "idioma": "Español (ES)",
        "iniciales": "SG",
        "foto": ""
    })
    
    # Resumen financiero
    # Preferencias de Configuración (se guardan mientras la app está abierta)
    notificaciones = DictProperty({"general": True, "presupuesto": True, "pagos": True, "resumen": False, "consejos": True, "novedades": False})
    cargando = BooleanProperty(False)  # True mientras se cargan datos del back
    sincronizador = None  # lo asigna principal.py cuando hay API (servicios/sincronizador.py)
    presupuesto_total = NumericProperty(2000.00)
    total_gastado = NumericProperty(1245.80)
    total_ingresado = NumericProperty(1245.80)
    gasto_promedio_diario = NumericProperty(41.53)
    ingreso_promedio_diario = NumericProperty(46.53)
    ingreso_mes_actual = NumericProperty(1415.00)
    
    # Colecciones de datos
    gastos = ListProperty([
        {"id": 1, "fecha": "01 Nov 2026", "descripcion": "Supermercado semanal", "categoria": "Alimentación", "metodo": "Tarjeta", "monto": 86.50},
        {"id": 2, "fecha": "31 Oct 2026", "descripcion": "Taxi al trabajo", "categoria": "Transporte", "metodo": "Efectivo", "monto": 12.00},
        {"id": 3, "fecha": "30 Oct 2026", "descripcion": "Internet hogar", "categoria": "Servicios", "metodo": "Transferencia", "monto": 35.00},
        {"id": 4, "fecha": "29 Oct 2026", "descripcion": "Cena con amigos", "categoria": "Entretenimiento", "metodo": "Tarjeta", "monto": 28.50},
        {"id": 5, "fecha": "28 Oct 2026", "descripcion": "Compra farmacia", "categoria": "Salud", "metodo": "Efectivo", "monto": 16.80},
        {"id": 6, "fecha": "27 Oct 2026", "descripcion": "Pago de arriendo", "categoria": "Vivienda", "metodo": "Transferencia", "monto": 350.00},
        {"id": 7, "fecha": "26 Oct 2026", "descripcion": "Combustible", "categoria": "Transporte", "metodo": "Tarjeta", "monto": 40.00},
        {"id": 8, "fecha": "25 Oct 2026", "descripcion": "Café y desayuno", "categoria": "Alimentación", "metodo": "Efectivo", "monto": 8.75},
        {"id": 9, "fecha": "24 Oct 2026", "descripcion": "Suscripción música", "categoria": "Entretenimiento", "metodo": "Tarjeta", "monto": 5.99},
        {"id": 10, "fecha": "23 Oct 2026", "descripcion": "Productos de limpieza", "categoria": "Vivienda", "metodo": "Tarjeta", "monto": 22.40},
        {"id": 11, "fecha": "22 Oct 2026", "descripcion": "Pago de luz", "categoria": "Servicios", "metodo": "Transferencia", "monto": 28.40},
        {"id": 12, "fecha": "20 Oct 2026", "descripcion": "Mercado de frutas", "categoria": "Alimentación", "metodo": "Efectivo", "monto": 18.60},
        {"id": 13, "fecha": "18 Oct 2026", "descripcion": "Cine y palomitas", "categoria": "Entretenimiento", "metodo": "Tarjeta", "monto": 14.50},
        {"id": 14, "fecha": "15 Oct 2026", "descripcion": "Pasaje de bus", "categoria": "Transporte", "metodo": "Efectivo", "monto": 6.00},
        {"id": 15, "fecha": "12 Oct 2026", "descripcion": "Consulta médica", "categoria": "Salud", "metodo": "Tarjeta", "monto": 45.00},
        {"id": 16, "fecha": "08 Oct 2026", "descripcion": "Plan de celular", "categoria": "Servicios", "metodo": "Transferencia", "monto": 22.00},
        {"id": 17, "fecha": "28 Sep 2026", "descripcion": "Pago de arriendo", "categoria": "Vivienda", "metodo": "Transferencia", "monto": 350.00},
        {"id": 18, "fecha": "22 Sep 2026", "descripcion": "Supermercado quincenal", "categoria": "Alimentación", "metodo": "Tarjeta", "monto": 74.30},
        {"id": 19, "fecha": "17 Sep 2026", "descripcion": "Gasolina", "categoria": "Transporte", "metodo": "Tarjeta", "monto": 38.00},
        {"id": 20, "fecha": "10 Sep 2026", "descripcion": "Salida a restaurante", "categoria": "Ocio", "metodo": "Tarjeta", "monto": 32.50},
        {"id": 21, "fecha": "05 Sep 2026", "descripcion": "Internet hogar", "categoria": "Servicios", "metodo": "Transferencia", "monto": 35.00},
        {"id": 22, "fecha": "29 Ago 2026", "descripcion": "Pago de arriendo", "categoria": "Vivienda", "metodo": "Transferencia", "monto": 350.00},
        {"id": 23, "fecha": "21 Ago 2026", "descripcion": "Compra de ropa", "categoria": "Ocio", "metodo": "Tarjeta", "monto": 59.90},
        {"id": 24, "fecha": "09 Ago 2026", "descripcion": "Medicinas", "categoria": "Salud", "metodo": "Efectivo", "monto": 19.75},
    ])
    
    ingresos = ListProperty([
        {"id": 1, "fecha": "01 Nov 2026", "descripcion": "Freelance salario", "categoria": "Salario", "metodo": "Transferencia", "monto": 1005.00},
        {"id": 2, "fecha": "31 Oct 2026", "descripcion": "Trabajo de diseño web", "categoria": "Freelance", "metodo": "Depósito", "monto": 42.00},
        {"id": 3, "fecha": "30 Oct 2026", "descripcion": "Dinero de ahorros", "categoria": "Intereses", "metodo": "Efectivo", "monto": 33.00},
        {"id": 4, "fecha": "27 Oct 2026", "descripcion": "Regalo de cumpleaños", "categoria": "Bonos", "metodo": "Efectivo", "monto": 28.00},
        {"id": 5, "fecha": "26 Oct 2026", "descripcion": "Pago por asesoria", "categoria": "Salario", "metodo": "Transferencia", "monto": 30.00},
        {"id": 6, "fecha": "25 Oct 2026", "descripcion": "Trabajo de la semana", "categoria": "Salario", "metodo": "Transferencia", "monto": 250.00},
        {"id": 7, "fecha": "24 Oct 2026", "descripcion": "Cobro de una deuda", "categoria": "Intereses", "metodo": "Efectivo", "monto": 27.00},
        {"id": 8, "fecha": "22 Oct 2026", "descripcion": "Proyecto de logotipo", "categoria": "Freelance", "metodo": "Transferencia", "monto": 180.00},
        {"id": 9, "fecha": "20 Oct 2026", "descripcion": "Intereses de ahorro", "categoria": "Intereses", "metodo": "Depósito", "monto": 12.40},
        {"id": 10, "fecha": "18 Oct 2026", "descripcion": "Bono por desempeño", "categoria": "Bonos", "metodo": "Transferencia", "monto": 150.00},
        {"id": 11, "fecha": "15 Oct 2026", "descripcion": "Salario quincenal", "categoria": "Salario", "metodo": "Transferencia", "monto": 520.00},
        {"id": 12, "fecha": "12 Oct 2026", "descripcion": "Clases particulares", "categoria": "Freelance", "metodo": "Efectivo", "monto": 60.00},
        {"id": 13, "fecha": "09 Oct 2026", "descripcion": "Reembolso de gastos", "categoria": "Bonos", "metodo": "Depósito", "monto": 35.00},
        {"id": 14, "fecha": "03 Oct 2026", "descripcion": "Salario quincenal", "categoria": "Salario", "metodo": "Transferencia", "monto": 520.00},
        {"id": 15, "fecha": "30 Sep 2026", "descripcion": "Rendimiento de póliza", "categoria": "Intereses", "metodo": "Depósito", "monto": 58.30},
        {"id": 16, "fecha": "25 Sep 2026", "descripcion": "Diseño de página web", "categoria": "Freelance", "metodo": "Transferencia", "monto": 240.00},
        {"id": 17, "fecha": "20 Sep 2026", "descripcion": "Salario quincenal", "categoria": "Salario", "metodo": "Transferencia", "monto": 520.00},
        {"id": 18, "fecha": "14 Sep 2026", "descripcion": "Venta de equipo usado", "categoria": "Bonos", "metodo": "Efectivo", "monto": 95.00},
        {"id": 19, "fecha": "06 Sep 2026", "descripcion": "Salario quincenal", "categoria": "Salario", "metodo": "Transferencia", "monto": 520.00},
        {"id": 20, "fecha": "28 Ago 2026", "descripcion": "Asesoría contable", "categoria": "Freelance", "metodo": "Depósito", "monto": 130.00},
        {"id": 21, "fecha": "20 Ago 2026", "descripcion": "Salario quincenal", "categoria": "Salario", "metodo": "Transferencia", "monto": 520.00},
        {"id": 22, "fecha": "15 Ago 2026", "descripcion": "Intereses de cuenta", "categoria": "Intereses", "metodo": "Depósito", "monto": 9.85},
        {"id": 23, "fecha": "08 Ago 2026", "descripcion": "Bono de verano", "categoria": "Bonos", "metodo": "Transferencia", "monto": 200.00},
        {"id": 24, "fecha": "02 Ago 2026", "descripcion": "Salario quincenal", "categoria": "Salario", "metodo": "Transferencia", "monto": 520.00},
    ])
    
    presupuestos = ListProperty([
        {"id": 1, "categoria": "Alimentación", "gastado": 180.00, "limite": 250.00, "porcentaje": 72, "estado": "Dentro del presupuesto", "color": [0.086, 0.686, 0.38, 1]},
        {"id": 2, "categoria": "Transporte", "gastado": 90.00, "limite": 120.00, "porcentaje": 75, "estado": "Dentro del presupuesto", "color": [0.086, 0.686, 0.38, 1]},
        {"id": 3, "categoria": "Vivienda", "gastado": 450.00, "limite": 500.00, "porcentaje": 90, "estado": "Cerca del límite", "color": [0.96, 0.62, 0.04, 1]},
        {"id": 4, "categoria": "Salud", "gastado": 65.00, "limite": 100.00, "porcentaje": 65, "estado": "Dentro del presupuesto", "color": [0.086, 0.686, 0.38, 1]},
        {"id": 5, "categoria": "Entretenimiento", "gastado": 115.00, "limite": 100.00, "porcentaje": 115, "estado": "¡Presupuesto excedido!", "color": [0.937, 0.267, 0.267, 1]},
        {"id": 6, "categoria": "Servicios", "gastado": 145.00, "limite": 200.00, "porcentaje": 73, "estado": "Dentro del presupuesto", "color": [0.086, 0.686, 0.38, 1]},
    ])
    
    inversiones_renta_fija = ListProperty([
        {"id": 1, "fecha": "01 Nov 2026", "descripcion": "Poliza de Acumulación", "entidad": "PRODUBANCO", "tasa": "7%", "dias": "365", "monto": 2000.00},
        {"id": 2, "fecha": "31 Oct 2026", "descripcion": "Poliza de Acumulación", "entidad": "BANCO GUAYAQUIL", "tasa": "7%", "dias": "365", "monto": 500.00},
        {"id": 3, "fecha": "30 Oct 2026", "descripcion": "Certificado de Tesoreria", "entidad": "BCE", "tasa": "2,56%", "dias": "90", "monto": 2500.00},
        {"id": 4, "fecha": "29 Oct 2026", "descripcion": "Bonos del Estado", "entidad": "Ministerio de Finanzas", "tasa": "11,11%", "dias": "1460", "monto": 1000.00},
        {"id": 5, "fecha": "28 Oct 2026", "descripcion": "Certificado de Tesoreria", "entidad": "BCE", "tasa": "2,56%", "dias": "90", "monto": 2500.00},
        {"id": 6, "fecha": "20 Oct 2026", "descripcion": "Poliza de Acumulación", "entidad": "BANCO PICHINCHA", "tasa": "6,5%", "dias": "180", "monto": 1500.00},
        {"id": 7, "fecha": "14 Oct 2026", "descripcion": "Certificado de Tesoreria", "entidad": "BCE", "tasa": "2,56%", "dias": "90", "monto": 3000.00},
        {"id": 8, "fecha": "07 Oct 2026", "descripcion": "Bonos del Estado", "entidad": "Ministerio de Finanzas", "tasa": "11,11%", "dias": "1460", "monto": 800.00},
        {"id": 9, "fecha": "29 Sep 2026", "descripcion": "Poliza de Acumulación", "entidad": "PRODUBANCO", "tasa": "7%", "dias": "365", "monto": 1200.00},
        {"id": 10, "fecha": "21 Sep 2026", "descripcion": "Certificado de Depósito", "entidad": "BANCO GUAYAQUIL", "tasa": "5,75%", "dias": "120", "monto": 700.00},
        {"id": 11, "fecha": "12 Sep 2026", "descripcion": "Poliza de Acumulación", "entidad": "BANCO PICHINCHA", "tasa": "6,5%", "dias": "180", "monto": 950.00},
        {"id": 12, "fecha": "30 Ago 2026", "descripcion": "Certificado de Tesoreria", "entidad": "BCE", "tasa": "2,56%", "dias": "90", "monto": 2200.00},
        {"id": 13, "fecha": "22 Ago 2026", "descripcion": "Bonos del Estado", "entidad": "Ministerio de Finanzas", "tasa": "11,11%", "dias": "1460", "monto": 600.00},
        {"id": 14, "fecha": "11 Ago 2026", "descripcion": "Poliza de Acumulación", "entidad": "PRODUBANCO", "tasa": "7%", "dias": "365", "monto": 1800.00},
        {"id": 15, "fecha": "03 Ago 2026", "descripcion": "Certificado de Depósito", "entidad": "BANCO GUAYAQUIL", "tasa": "5,75%", "dias": "120", "monto": 400.00},
    ])
    
    inversiones_renta_variable = ListProperty([
        {"id": 1, "fecha": "01 Nov 2026", "accion": "FONDO DE INVERSIÓN COTIZADO ETF", "broker": "MERCAPITAL", "costo": 1.06, "cantidad": 300, "monto": 318.00, "comision": 70.00, "costo_total": 340.00},
        {"id": 2, "fecha": "31 Oct 2026", "accion": "VERIZON", "broker": "XTB", "costo": 45.24, "cantidad": 3, "monto": 135.72, "comision": 70.00, "costo_total": 226.00},
        {"id": 3, "fecha": "30 Oct 2026", "accion": "CORPORACION FAVORITA C.A", "broker": "MERCAPITAL", "costo": 2.07, "cantidad": 100, "monto": 270.00, "comision": 0.00, "costo_total": 81.90},
        {"id": 4, "fecha": "29 Oct 2026", "accion": "BANCO DEL AUSTRO", "broker": "MERCAPITAL", "costo": 0.52, "cantidad": 300, "monto": 156.00, "comision": 70.00, "costo_total": 388.00},
        {"id": 5, "fecha": "28 Oct 2026", "accion": "BlackBerry", "broker": "XTB", "costo": 8.19, "cantidad": 10, "monto": 81.90, "comision": 0.00, "costo_total": 135.72},
        {"id": 6, "fecha": "21 Oct 2026", "accion": "TESLA", "broker": "XTB", "costo": 215.30, "cantidad": 2, "monto": 430.60, "comision": 3.50, "costo_total": 434.10},
        {"id": 7, "fecha": "15 Oct 2026", "accion": "BANCO PICHINCHA", "broker": "MERCAPITAL", "costo": 0.31, "cantidad": 500, "monto": 155.00, "comision": 10.00, "costo_total": 165.00},
        {"id": 8, "fecha": "08 Oct 2026", "accion": "APPLE", "broker": "XTB", "costo": 189.40, "cantidad": 2, "monto": 378.80, "comision": 3.50, "costo_total": 382.30},
        {"id": 9, "fecha": "30 Sep 2026", "accion": "CORPORACION FAVORITA C.A", "broker": "MERCAPITAL", "costo": 2.07, "cantidad": 150, "monto": 310.50, "comision": 12.00, "costo_total": 322.50},
        {"id": 10, "fecha": "23 Sep 2026", "accion": "ETF S&P 500", "broker": "XTB", "costo": 512.10, "cantidad": 1, "monto": 512.10, "comision": 0.00, "costo_total": 512.10},
        {"id": 11, "fecha": "16 Sep 2026", "accion": "MICROSOFT", "broker": "XTB", "costo": 402.75, "cantidad": 1, "monto": 402.75, "comision": 3.50, "costo_total": 406.25},
        {"id": 12, "fecha": "09 Sep 2026", "accion": "BANCO DEL AUSTRO", "broker": "MERCAPITAL", "costo": 0.52, "cantidad": 400, "monto": 208.00, "comision": 10.00, "costo_total": 218.00},
        {"id": 13, "fecha": "26 Ago 2026", "accion": "NVIDIA", "broker": "XTB", "costo": 118.60, "cantidad": 3, "monto": 355.80, "comision": 3.50, "costo_total": 359.30},
        {"id": 14, "fecha": "18 Ago 2026", "accion": "FONDO DE INVERSIÓN COTIZADO ETF", "broker": "MERCAPITAL", "costo": 1.06, "cantidad": 200, "monto": 212.00, "comision": 10.00, "costo_total": 222.00},
        {"id": 15, "fecha": "06 Ago 2026", "accion": "AMAZON", "broker": "XTB", "costo": 176.20, "cantidad": 2, "monto": 352.40, "comision": 3.50, "costo_total": 355.90},
    ])
    
    categorias = ListProperty(["Alimentación", "Transporte", "Vivienda", "Salud", "Ocio", "Servicios", "Entretenimiento"])
    
    # ================================================================== infraestructura
    def _sync(self, operacion, datos):
        """Persiste el estado en SQLite y avisa al sincronizador/outbox si está activo."""
        self.guardar_en_local(operacion)
        if self.sincronizador is not None:
            self.sincronizador.enviar(operacion, datos)

    def guardar_en_local(self, operacion=None):
        """Guarda localmente colecciones y configuración en SQLite (offline-first)."""
        try:
            from servicios.almacen_local import almacen
            op = str(operacion or "")
            if not op or "gasto" in op:
                almacen.guardar_coleccion("gastos", list(self.gastos))
            if not op or "ingreso" in op:
                almacen.guardar_coleccion("ingresos", list(self.ingresos))
            if not op or "inversion_fija" in op:
                almacen.guardar_coleccion("inversiones_renta_fija", list(self.inversiones_renta_fija))
            if not op or "inversion_variable" in op:
                almacen.guardar_coleccion("inversiones_renta_variable", list(self.inversiones_renta_variable))
            if not op or "presupuesto" in op or "limite" in op:
                almacen.guardar_coleccion("presupuestos", list(self.presupuestos))
            if not op or "categoria" in op:
                almacen.guardar_coleccion("categorias", list(self.categorias))
            if not op or "perfil" in op or "config" in op:
                almacen.guardar_config("usuario_actual", dict(self.usuario_actual))
                almacen.guardar_config("notificaciones", dict(self.notificaciones))
                almacen.guardar_config("tema", self.nombre_tema)
        except Exception:
            pass

    def hidratar_desde_local(self):
        """Carga preferencias y colecciones guardadas localmente en SQLite."""
        try:
            from servicios.almacen_local import almacen
            cfg_user = almacen.cargar_config("usuario_actual")
            if isinstance(cfg_user, dict) and cfg_user:
                self.cargar_usuario(cfg_user)
            cfg_notif = almacen.cargar_config("notificaciones")
            if isinstance(cfg_notif, dict):
                mezcla = dict(self.notificaciones)
                for k in mezcla:
                    if k in cfg_notif:
                        mezcla[k] = bool(cfg_notif[k])
                self.notificaciones = mezcla
            cfg_tema = almacen.cargar_config("tema")
            if isinstance(cfg_tema, str) and cfg_tema in ("claro", "oscuro"):
                self.nombre_tema = cfg_tema
            cols = almacen.cargar_todas_colecciones()
            for nombre, valor in cols.items():
                if valor is not None and hasattr(self, nombre):
                    setattr(self, nombre, valor)
            if cols:
                self.recalcular_derivados()
        except Exception:
            pass

    @staticmethod
    def _siguiente_id(lista):
        return max((x["id"] for x in lista), default=0) + 1

    @staticmethod
    def _evaluar_presupuesto(p):
        """Calcula porcentaje, estado y color de un presupuesto a partir de lo gastado y su límite."""
        p = dict(p)
        pct = int((p["gastado"] / p["limite"]) * 100) if p["limite"] > 0 else 0
        p["porcentaje"] = pct
        if pct > 100:
            p["estado"], p["color"] = "¡Presupuesto excedido!", [0.937, 0.267, 0.267, 1]
        elif pct >= 85:
            p["estado"], p["color"] = "Cerca del límite", [0.96, 0.62, 0.04, 1]
        else:
            p["estado"], p["color"] = "Dentro del presupuesto", [0.086, 0.686, 0.38, 1]
        return p

    def recalcular_derivados(self):
        """Recalcula todo lo que depende de las listas: totales, promedios, gastado por categoría y presupuesto total."""
        gastos_mes = [g for g in self.gastos if en_mes_actual(g.get("fecha"))]
        self.total_gastado = round(sum(float(g.get("monto") or 0.0) for g in gastos_mes), 2)
        self.ingreso_mes_actual = round(sum(float(i.get("monto") or 0.0) for i in self.ingresos if en_mes_actual(i.get("fecha"))), 2)
        self.total_ingresado = round(sum(float(i.get("monto") or 0.0) for i in self.ingresos), 2)
        por_categoria = {}
        for g in gastos_mes:
            cat = str(g.get("categoria") or "").lower()
            por_categoria[cat] = por_categoria.get(cat, 0.0) + float(g.get("monto") or 0.0)
        self.presupuestos = [
            self._evaluar_presupuesto(dict(p, gastado=round(por_categoria.get(str(p.get("categoria") or "").lower(), 0.0), 2)))
            for p in self.presupuestos
        ]
        self.presupuesto_total = round(sum(float(p.get("limite") or 0.0) for p in self.presupuestos), 2)
        self.calcular_ingreso_promedio()
        self.calcular_gasto_promedio()

    # ------------------------------------------------------------------ promedios
    @staticmethod
    def _promedio_30_dias(registros):
        """Suma de los últimos 30 días (hasta hoy) dividida entre 30."""
        hoy = date.today()
        total = 0.0
        for r in registros:
            d = parsear_fecha(r["fecha"])
            if d and 0 <= (hoy - d).days < 30:
                total += r["monto"]
        return total / 30

    def calcular_ingreso_promedio(self):
        self.ingreso_promedio_diario = self._promedio_30_dias(self.ingresos)
        return self.ingreso_promedio_diario

    def calcular_gasto_promedio(self):
        self.gasto_promedio_diario = self._promedio_30_dias(self.gastos)
        return self.gasto_promedio_diario

    # ------------------------------------------------------------ datos del panel
    @staticmethod
    def _suma_mes(registros, clave):
        return sum(r["monto"] for r in registros if mes_de(r["fecha"]) == clave)

    @staticmethod
    def _variacion(registros, clave):
        """% de cambio del mes `clave` frente al anterior; None si el mes anterior no tiene datos."""
        previo = EstadoAplicacion._suma_mes(registros, mes_anterior(clave))
        if previo <= 0:
            return None
        return (EstadoAplicacion._suma_mes(registros, clave) - previo) / previo * 100

    def variacion_gastos(self):
        return self._variacion(self.gastos, mes_actual())

    def variacion_ingresos(self):
        return self._variacion(self.ingresos, mes_actual())

    def ahorro_mes(self):
        """% de los ingresos del mes que no se gastó; None si no hay ingresos este mes."""
        ingresos = self._suma_mes(self.ingresos, mes_actual())
        if ingresos <= 0:
            return None
        return (ingresos - self._suma_mes(self.gastos, mes_actual())) / ingresos * 100

    def gastos_por_categoria_mes(self):
        """[(categoria, monto)] del mes actual, de mayor a menor."""
        acumulado = {}
        for g in self.gastos:
            if en_mes_actual(g["fecha"]):
                acumulado[g["categoria"]] = acumulado.get(g["categoria"], 0.0) + g["monto"]
        return sorted(acumulado.items(), key=lambda x: x[1], reverse=True)

    def gastos_ultimos_meses(self, n=6):
        """[((año, mes), total)] de los últimos n meses, del más antiguo al actual."""
        meses = [restar_meses(mes_actual(), k) for k in range(n - 1, -1, -1)]
        return [(m, self._suma_mes(self.gastos, m)) for m in meses]

    def _avisar_presupuesto(self, categoria):
        try:
            from servicios.consejos import evaluar_alerta_presupuesto
            alerta = evaluar_alerta_presupuesto(self.presupuestos, self.notificaciones, categoria)
            if not alerta:
                return
            msg, tipo = alerta
            from componentes.avisos import mostrar_aviso
            Clock.schedule_once(lambda _dt, m=msg, t=tipo: mostrar_aviso(m, t, duracion=3.4), 0.35)
        except Exception:
            pass

    def guardar_notificaciones(self):
        try:
            import sesion
            sesion.guardar_json("notificaciones.json", dict(self.notificaciones))
            from servicios.almacen_local import almacen
            almacen.guardar_config("notificaciones", dict(self.notificaciones))
        except Exception:
            pass

    def cargar_notificaciones(self):
        try:
            import sesion
            guardadas = sesion.cargar_json("notificaciones.json")
            if isinstance(guardadas, dict):
                mezcla = dict(self.notificaciones)
                for k in mezcla:
                    if k in guardadas:
                        mezcla[k] = bool(guardadas[k])
                self.notificaciones = mezcla
        except Exception:
            pass

    # ================================================================== gastos
    def agregar_gasto(self, descripcion, monto, categoria="Alimentación", metodo="Tarjeta", fecha=None, comprobante="", notas=""):
        d = parsear_fecha(fecha) or date.today()
        nuevo = {"id": self._siguiente_id(self.gastos), "fecha": formatear_fecha(d), "descripcion": descripcion, "categoria": categoria,
                 "metodo": metodo, "monto": float(monto), "comprobante": comprobante, "notas": notas}
        self.gastos = [nuevo] + list(self.gastos)
        self.recalcular_derivados()
        self._avisar_presupuesto(categoria)
        self._sync("crear_gasto", nuevo)
        return nuevo

    def editar_gasto(self, id_gasto, descripcion, monto, categoria, metodo, fecha, **extra):
        viejo = next((g for g in self.gastos if g["id"] == id_gasto), None)
        if viejo is None:
            return False
        nuevo = dict(viejo, descripcion=descripcion, monto=float(monto), categoria=categoria, metodo=metodo, fecha=fecha, **extra)
        self.gastos = [nuevo if g["id"] == id_gasto else g for g in self.gastos]
        self.recalcular_derivados()
        self._avisar_presupuesto(categoria)
        self._sync("editar_gasto", nuevo)
        return True

    def eliminar_gasto(self, id_gasto):
        self.gastos = [g for g in self.gastos if g["id"] != id_gasto]
        self.recalcular_derivados()
        self._sync("eliminar_gasto", {"id": id_gasto})

    # ================================================================== ingresos
    def agregar_ingreso(self, descripcion, monto, categoria="Salario", metodo="Transferencia", fecha=None, comprobante="", notas=""):
        d = parsear_fecha(fecha) or date.today()
        nuevo = {"id": self._siguiente_id(self.ingresos), "fecha": formatear_fecha(d), "descripcion": descripcion, "categoria": categoria,
                 "metodo": metodo, "monto": float(monto), "comprobante": comprobante, "notas": notas}
        self.ingresos = [nuevo] + list(self.ingresos)
        self.recalcular_derivados()
        self._sync("crear_ingreso", nuevo)
        return nuevo

    def editar_ingreso(self, id_ingreso, descripcion, monto, categoria, metodo, fecha, **extra):
        viejo = next((i for i in self.ingresos if i["id"] == id_ingreso), None)
        if viejo is None:
            return False
        nuevo = dict(viejo, descripcion=descripcion, monto=float(monto), categoria=categoria, metodo=metodo, fecha=fecha, **extra)
        self.ingresos = [nuevo if i["id"] == id_ingreso else i for i in self.ingresos]
        self.recalcular_derivados()
        self._sync("editar_ingreso", nuevo)
        return True

    def eliminar_ingreso(self, id_ingreso):
        self.ingresos = [i for i in self.ingresos if i["id"] != id_ingreso]
        self.recalcular_derivados()
        self._sync("eliminar_ingreso", {"id": id_ingreso})

    # ================================================================ inversiones
    def editar_inversion_fija(self, id_inversion, **campos):
        self.inversiones_renta_fija = [dict(i, **campos) if i["id"] == id_inversion else i for i in self.inversiones_renta_fija]
        self._sync("editar_inversion_fija", dict(campos, id=id_inversion))

    def editar_inversion_variable(self, id_inversion, **campos):
        self.inversiones_renta_variable = [dict(i, **campos) if i["id"] == id_inversion else i for i in self.inversiones_renta_variable]
        self._sync("editar_inversion_variable", dict(campos, id=id_inversion))

    def eliminar_inversion_fija(self, id_inversion):
        self.inversiones_renta_fija = [i for i in self.inversiones_renta_fija if i["id"] != id_inversion]
        self._sync("eliminar_inversion_fija", {"id": id_inversion})

    def eliminar_inversion_variable(self, id_inversion):
        self.inversiones_renta_variable = [i for i in self.inversiones_renta_variable if i["id"] != id_inversion]
        self._sync("eliminar_inversion_variable", {"id": id_inversion})

    # ============================================================ presupuestos y categorías
    def existe_categoria(self, nombre):
        if not nombre:
            return False
        return any(c.lower() == nombre.strip().lower() for c in self.categorias)

    def existe_presupuesto(self, categoria):
        if not categoria:
            return False
        return any(p["categoria"].lower() == categoria.strip().lower() for p in self.presupuestos)

    def agregar_presupuesto(self, nombre, limite, categoria):
        categoria = categoria if categoria else nombre
        if self.existe_presupuesto(categoria):
            return False
        nuevo = {"id": self._siguiente_id(self.presupuestos), "categoria": categoria, "gastado": 0.0, "limite": float(limite),
                 "porcentaje": 0, "estado": "Dentro del presupuesto", "color": [0.086, 0.686, 0.38, 1]}
        self.presupuestos = list(self.presupuestos) + [nuevo]
        self.recalcular_derivados()
        self._sync("crear_presupuesto", nuevo)
        return True

    def editar_limites(self, nuevos):
        """nuevos = {categoria: nuevo_limite}."""
        self.presupuestos = [dict(p, limite=float(nuevos[p["categoria"]])) if nuevos.get(p["categoria"], 0) > 0 else p for p in self.presupuestos]
        self.recalcular_derivados()
        self._sync("editar_limites", {"limites": nuevos})

    def eliminar_presupuesto(self, categoria):
        self.presupuestos = [p for p in self.presupuestos if p["categoria"].lower() != categoria.lower()]
        self.recalcular_derivados()
        self._sync("eliminar_presupuesto", {"categoria": categoria})

    def agregar_categoria(self, nombre, limite=0.0):
        """Agrega la categoría y, si trae un límite mensual, crea también su presupuesto."""
        nombre = nombre.strip()
        if not nombre or self.existe_categoria(nombre):
            return False
        self.categorias.append(nombre)
        self._sync("crear_categoria", {"nombre": nombre})
        if limite and float(limite) > 0:
            self.agregar_presupuesto(nombre, limite, nombre)
        return True

    def eliminar_categoria(self, nombre):
        """Quita la categoría y su presupuesto. Los gastos ya registrados conservan su categoría."""
        self.categorias = [c for c in self.categorias if c.lower() != nombre.lower()]
        self.eliminar_presupuesto(nombre)
        self._sync("eliminar_categoria", {"nombre": nombre})

    # ================================================================== perfil
    def _persistir_sesion_usuario(self, u):
        try:
            import sesion
            from servicios.api_cliente import api
            if api.token:
                sesion.guardar(api.token, u)
        except Exception:
            pass

    def cargar_usuario(self, datos):
        """Mezcla los datos del usuario que llegan del login/registro/back con los actuales."""
        if not datos:
            return
        u = dict(self.usuario_actual)
        for k in ("id", "nombre", "primer_nombre", "apellido", "correo", "telefono", "tipo_cuenta", "fecha_registro", "moneda", "idioma", "foto"):
            if k in datos and datos[k] is not None:
                u[k] = str(datos[k])
        if datos.get("nombre") and not datos.get("primer_nombre"):
            partes = str(datos["nombre"]).split(" ", 1)
            u["primer_nombre"], u["apellido"] = partes[0], (partes[1] if len(partes) > 1 else "")
        completo = f"{u.get('primer_nombre', '')} {u.get('apellido', '')}".strip()
        if datos.get("nombre") or datos.get("primer_nombre"):
            u["nombre"] = completo or str(datos.get("nombre") or "")
            u["iniciales"] = ((u.get("primer_nombre", "")[:1] + u.get("apellido", "")[:1]) or "U").upper()
        if datos.get("tema"):
            self.cambiar_tema(str(datos["tema"]), sincronizar=False)
        self.usuario_actual = u

    def establecer_foto(self, ruta):
        u = dict(self.usuario_actual)
        u["foto"] = ruta or ""
        self.usuario_actual = u
        self._persistir_sesion_usuario(u)
        self._sync("actualizar_perfil", {"foto": u["foto"]})

    def actualizar_perfil(self, nombre, correo, telefono, primer_nombre=None, apellido=None):
        u = dict(self.usuario_actual)
        u["nombre"] = nombre
        u["correo"] = correo
        u["telefono"] = telefono
        if primer_nombre is not None:
            u["primer_nombre"] = primer_nombre
        if apellido is not None:
            u["apellido"] = apellido
        ini = (u.get("primer_nombre", "")[:1] + u.get("apellido", "")[:1]).upper()
        if ini:
            u["iniciales"] = ini
        self.usuario_actual = u
        self._persistir_sesion_usuario(u)
        self._sync("actualizar_perfil", {
            "nombre": u["nombre"],
            "correo": u["correo"],
            "telefono": u["telefono"],
            "primer_nombre": u.get("primer_nombre", ""),
            "apellido": u.get("apellido", ""),
        })

    def actualizar_preferencias(self, moneda, idioma, modo_tema=None):
        u = dict(self.usuario_actual)
        u["moneda"] = moneda
        u["idioma"] = idioma
        self.usuario_actual = u
        self._persistir_sesion_usuario(u)
        payload = {"moneda": moneda, "idioma": idioma}
        if modo_tema:
            payload["tema"] = modo_tema
        self._sync("actualizar_perfil", payload)

    def cambiar_tema(self, modo_str, sincronizar=True):
        if modo_str.lower() in ["oscuro", "dark", "☾ oscuro"]:
            self.nombre_tema = "oscuro"
        else:
            self.nombre_tema = "claro"
        if sincronizar and self.sincronizador is not None:
            self._sync("actualizar_perfil", {"tema": self.nombre_tema})

    def limpiar_sesion(self):
        if self.sincronizador is not None and hasattr(self.sincronizador, "detener_monitor"):
            self.sincronizador.detener_monitor()
        self.sincronizador = None
        try:
            from servicios.almacen_local import almacen
            almacen.limpiar_datos_usuario()
        except Exception:
            pass

def _ampliar_datos_ejemplo(est):
    """Agrega registros ficticios más antiguos (hasta ~marzo) para poder probar la paginación: varias páginas y meses."""
    import random
    from datetime import timedelta
    from utilidades import formatear_fecha
    rng = random.Random(2026)

    def fechas(inicio, paso, cantidad):
        return [formatear_fecha(inicio - timedelta(days=paso * i)) for i in range(cantidad)]

    gastos_t = [("Supermercado", "Alimentación", "Tarjeta", (25, 95)), ("Pasaje de bus", "Transporte", "Efectivo", (2, 8)),
                ("Gasolina", "Transporte", "Tarjeta", (25, 45)), ("Pago de luz", "Servicios", "Transferencia", (20, 40)),
                ("Internet hogar", "Servicios", "Transferencia", (30, 40)), ("Consulta médica", "Salud", "Tarjeta", (30, 70)),
                ("Salida a restaurante", "Ocio", "Tarjeta", (18, 60)), ("Cine", "Entretenimiento", "Tarjeta", (8, 20)),
                ("Pago de arriendo", "Vivienda", "Transferencia", (340, 360)), ("Medicinas", "Salud", "Efectivo", (8, 30)),
                ("Compra de ropa", "Ocio", "Tarjeta", (25, 90)), ("Mercado de frutas", "Alimentación", "Efectivo", (10, 25))]
    base = len(est.gastos)
    est.gastos = est.gastos + [
        {"id": base + 1 + i, "fecha": f, "descripcion": t[0], "categoria": t[1], "metodo": t[2], "monto": round(rng.uniform(*t[3]), 2)}
        for i, (f, t) in enumerate((f, rng.choice(gastos_t)) for f in fechas(date(2026, 8, 5), 4, 38))]

    ingresos_t = [("Salario quincenal", "Salario", "Transferencia", (500, 540)), ("Proyecto freelance", "Freelance", "Transferencia", (60, 250)),
                  ("Intereses de ahorro", "Intereses", "Depósito", (5, 60)), ("Bono extra", "Bonos", "Efectivo", (30, 200)),
                  ("Clases particulares", "Freelance", "Efectivo", (40, 90))]
    base = len(est.ingresos)
    est.ingresos = est.ingresos + [
        {"id": base + 1 + i, "fecha": f, "descripcion": t[0], "categoria": t[1], "metodo": t[2], "monto": round(rng.uniform(*t[3]), 2)}
        for i, (f, t) in enumerate((f, rng.choice(ingresos_t)) for f in fechas(date(2026, 8, 1), 5, 28))]

    fija_t = [("Poliza de Acumulación", "BANCO PICHINCHA", "6,5%", "180", (500, 1800)), ("Certificado de Tesoreria", "BCE", "2,56%", "90", (800, 3000)),
              ("Bonos del Estado", "Ministerio de Finanzas", "11,11%", "1460", (400, 900)), ("Certificado de Depósito", "BANCO GUAYAQUIL", "5,75%", "120", (300, 800)),
              ("Poliza de Acumulación", "PRODUBANCO", "7%", "365", (600, 2000))]
    base = len(est.inversiones_renta_fija)
    est.inversiones_renta_fija = est.inversiones_renta_fija + [
        {"id": base + 1 + i, "fecha": f, "descripcion": t[0], "entidad": t[1], "tasa": t[2], "dias": t[3], "monto": round(rng.uniform(*t[4]), 2)}
        for i, (f, t) in enumerate((f, rng.choice(fija_t)) for f in fechas(date(2026, 8, 1), 6, 17))]

    var_t = [("TESLA", "XTB", (180, 260), (1, 3)), ("APPLE", "XTB", (170, 210), (1, 4)), ("MICROSOFT", "XTB", (380, 430), (1, 2)),
             ("NVIDIA", "XTB", (100, 140), (2, 5)), ("BANCO PICHINCHA", "MERCAPITAL", (0.28, 0.35), (200, 600)),
             ("CORPORACION FAVORITA C.A", "MERCAPITAL", (1.9, 2.2), (80, 200)), ("ETF S&P 500", "XTB", (480, 540), (1, 2))]
    base = len(est.inversiones_renta_variable)
    nuevos = []
    for i, f in enumerate(fechas(date(2026, 8, 1), 6, 17)):
        accion, broker, rc, rq = rng.choice(var_t)
        costo = round(rng.uniform(*rc), 2)
        cantidad = rng.randint(*rq)
        monto = round(costo * cantidad, 2)
        comision = rng.choice([0.0, 3.5, 10.0])
        nuevos.append({"id": base + 1 + i, "fecha": f, "accion": accion, "broker": broker, "costo": costo, "cantidad": cantidad,
                       "monto": monto, "comision": comision, "costo_total": round(monto + comision, 2)})
    est.inversiones_renta_variable = est.inversiones_renta_variable + nuevos

    # Movimientos del mes actual y del anterior (relativos a hoy) para que el panel tenga datos que mostrar
    hoy = date.today()
    primero = hoy.replace(day=1)
    anterior = (primero - timedelta(days=1)).replace(day=1)
    nuevos_g, nuevos_i = [], []
    for k in range(9):
        d = primero + timedelta(days=min(k * 3, hoy.day - 1)) if k < 6 else anterior + timedelta(days=3 + (k - 6) * 8)
        t = rng.choice(gastos_t)
        nuevos_g.append({"id": 0, "fecha": formatear_fecha(d), "descripcion": t[0], "categoria": t[1], "metodo": t[2], "monto": round(rng.uniform(*t[3]), 2)})
    for d, t in ((primero, ingresos_t[0]), (primero + timedelta(days=min(4, hoy.day - 1)), ingresos_t[1]), (anterior + timedelta(days=4), ingresos_t[0]), (anterior + timedelta(days=16), ingresos_t[1])):
        nuevos_i.append({"id": 0, "fecha": formatear_fecha(d), "descripcion": t[0], "categoria": t[1], "metodo": t[2], "monto": round(rng.uniform(*t[3]), 2)})
    for lista, extra in ((nuevos_g, est.gastos), (nuevos_i, est.ingresos)):
        base = max((x["id"] for x in extra), default=0)
        for j, r in enumerate(lista):
            r["id"] = base + 1 + j
    est.gastos = nuevos_g + list(est.gastos)
    est.ingresos = nuevos_i + list(est.ingresos)
    est.recalcular_derivados()


# Instancia singleton global
estado = EstadoAplicacion()
estado.cargar_notificaciones()
_ampliar_datos_ejemplo(estado)
