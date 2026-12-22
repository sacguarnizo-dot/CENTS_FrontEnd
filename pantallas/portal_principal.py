"""
CENTS - Pantalla Portal Principal
Integra la barra lateral fija (MenuLateral), la barra superior dinámica (BarraSuperior)
y el conmutador de pantallas y modales.
"""

from kivy.core.window import Window
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.modalview import ModalView
from kivy.graphics import Color, Rectangle, Line
from tema import tema
from estado_app import estado
from iconos import con_icono
from responsivo import d, es_movil_ancho, enlazar_responsivo
import i18n
import sesion
from servicios import auth as servicio_auth
from componentes.avisos import mostrar_aviso
from componentes.dialogos import ModalDecision
from componentes.barra_lateral import MenuLateral
from componentes.barra_superior import BarraSuperior
from componentes.modales import ModalNuevoGasto, ModalNuevoIngreso, ModalConsejos
from pantallas.pantalla_inicio import VistaInicio
from pantallas.pantalla_ingresos import VistaIngresos
from pantallas.pantalla_gastos import VistaGastos
from pantallas.pantalla_presupuestos import VistaPresupuestos
from pantallas.pantalla_inversiones import VistaInversiones
from pantallas.pantalla_perfil import VistaMiPerfil, VistaEditarPerfil, VistaCambiarContrasena
from pantallas.pantalla_configuracion import VistaConfiguracion

class PantallaPortalPrincipal(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.vista_activa_nombre = "inicio"
        self._construir_ui()
        
    def _construir_ui(self):
        self.raiz = BoxLayout(orientation="horizontal")
        with self.raiz.canvas.before:
            Color(*tema.fondo_app)
            Rectangle(pos=self.raiz.pos, size=self.raiz.size)
        self.raiz.bind(pos=lambda w, *a: self._redibujar_raiz(w), size=lambda w, *a: self._redibujar_raiz(w))
        tema.enlazar_modo(self.al_cambiar_modo_global)
        
        # 1. Barra Lateral Izquierda (fija/colapsable en escritorio, cajón anclado a la izquierda en móvil)
        self.barra_lateral = MenuLateral()
        self.barra_lateral.al_navegar = self._navegar_desde_menu
        self.barra_lateral.al_mostrar_consejos = self._abrir_consejos_desde_menu
        self.barra_lateral.al_cerrar = self._cerrar_o_colapsar_menu
        self._sidebar_colapsada = False

        # Cajón móvil a pantalla completa con overlay oscuro y panel anclado estrictamente a x=0
        self._cajon_movil = ModalView(
            size_hint=(1, 1),
            background_color=[0, 0, 0, 0],
            background="",
            overlay_color=[0, 0, 0, 0],
            auto_dismiss=False,
        )
        self._capa_cajon = FloatLayout(size_hint=(1, 1))
        self._scrim_movil = Widget(size_hint=(1, 1))
        self._scrim_movil.bind(pos=self._redibujar_scrim, size=self._redibujar_scrim)
        self._scrim_movil.bind(on_touch_down=self._tocar_scrim)
        self._panel_drawer = ScrollView(
            size_hint=(None, 1),
            pos_hint={"x": 0, "y": 0},
            width=min(d(280), max(d(232), Window.width * 0.78)),
            do_scroll_x=False,
            do_scroll_y=True,
            bar_width=d(2),
            always_overscroll=False,
        )
        self._panel_drawer.bind(height=self._ajustar_alto_barra_drawer)
        self._capa_cajon.add_widget(self._scrim_movil)
        self._capa_cajon.add_widget(self._panel_drawer)
        self._cajon_movil.add_widget(self._capa_cajon)
        self._modo_movil = None
        
        # 2. Panel Derecho (Barra Superior + Contenido)
        panel_derecho = BoxLayout(orientation="vertical")
        
        self.barra_superior = BarraSuperior()
        self.barra_superior.al_click_accion = self.manejar_accion_superior
        self.barra_superior.al_click_perfil = lambda: self.navegar_a("perfil")
        self.barra_superior.al_click_menu = self._abrir_o_expandir_menu
        panel_derecho.add_widget(self.barra_superior)

        # Indicador discreto de estado offline / cola de sincronización (oculto cuando todo está al día)
        self._sync_estado = (True, 0, False)
        self.barra_sync = Button(
            text="",
            markup=True,
            font_size="11sp",
            bold=True,
            color=tema.advertencia,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint_y=None,
            height=0,
            opacity=0,
            disabled=True,
            halign="center",
            valign="middle",
        )
        self.barra_sync.bind(size=lambda w, *a: setattr(w, "text_size", (max(1, w.width - d(16)), max(1, w.height))))
        self.barra_sync.bind(pos=self._redibujar_barra_sync, size=self._redibujar_barra_sync)
        self.barra_sync.bind(on_release=lambda *a: self._reintentar_sync())
        panel_derecho.add_widget(self.barra_sync)
        
        # Contenedor de la vista activa
        self.contenedor_vistas = BoxLayout(orientation="vertical")
        panel_derecho.add_widget(self.contenedor_vistas)
        
        self.raiz.add_widget(panel_derecho)
        self.add_widget(self.raiz)
        enlazar_responsivo(self.raiz, self._adaptar_menu_lateral)
        self._adaptar_menu_lateral()
        
        # Instanciar todas las vistas
        self._origen_clave = "perfil"  # a dónde volver después de cambiar la contraseña
        self.vistas = {
            "inicio": VistaInicio(al_ver_todos_los_gastos=lambda: self.navegar_a("gastos")),
            "ingresos": VistaIngresos(),
            "gastos": VistaGastos(),
            "presupuestos": VistaPresupuestos(),
            "inversiones": VistaInversiones(),
            "configuracion": VistaConfiguracion(al_aplicar=self.aplicar_ajustes_globales),
            "perfil": VistaMiPerfil(
                al_editar=lambda: self.navegar_a("editar_perfil"),
                al_cambiar_clave=lambda: self._abrir_cambiar_clave("perfil"),
                al_cerrar_sesion=self.cerrar_sesion,
                al_volver=lambda: self.navegar_a("inicio")
            ),
            "editar_perfil": VistaEditarPerfil(
                al_guardar=lambda: self.navegar_a("perfil"),
                al_cancelar=lambda: self.navegar_a("perfil")
            ),
            "cambiar_contrasena": VistaCambiarContrasena(
                al_actualizar=lambda: self.navegar_a(self._origen_clave),
                al_cancelar=lambda: self.navegar_a(self._origen_clave)
            )
        }
        
        self.navegar_a("inicio")
        
    def on_enter(self, *args):
        if hasattr(self, "barra_lateral") and self.barra_lateral is not None:
            self.barra_lateral.refrescar_consejo()
        if "perfil" in getattr(self, "vistas", {}):
            self.vistas["perfil"].refrescar_perfil()

    def _redibujar_barra_sync(self, w, *_args):
        w.canvas.before.clear()
        if w.height <= 0 or w.opacity <= 0:
            return
        en_linea, pendientes, sincronizando = self._sync_estado
        if sincronizando:
            bg, fg = tema.fondo_resaltado, tema.primario
        elif not en_linea:
            bg, fg = tema.advertencia_fondo, tema.advertencia
        elif pendientes > 0:
            bg, fg = tema.advertencia_fondo, tema.advertencia
        else:
            return
        w.color = fg
        with w.canvas.before:
            Color(*bg)
            Rectangle(pos=w.pos, size=w.size)
            Color(*tema.borde)
            Line(points=[w.x, w.y, w.x + w.width, w.y], width=1)

    def actualizar_estado_sync(self, en_linea=True, pendientes=0, sincronizando=False):
        """Muestra u oculta el indicador discreto de modo sin conexión / cambios pendientes."""
        self._sync_estado = (bool(en_linea), int(pendientes or 0), bool(sincronizando))
        en_linea, pendientes, sincronizando = self._sync_estado
        if sincronizando:
            texto = con_icono(
                f"Sincronizando cambios pendientes ({pendientes})..." if pendientes else "Sincronizando...",
                "sync",
            )
            visible = True
        elif not en_linea and pendientes > 0:
            texto = con_icono(f"Sin conexión · Pendiente de sincronizar ({pendientes})", "cloud-off-outline")
            visible = True
        elif not en_linea:
            texto = con_icono("Sin conexión · Mostrando datos locales", "cloud-off-outline")
            visible = True
        elif pendientes > 0:
            texto = con_icono(f"Pendiente de sincronizar ({pendientes})", "cloud-upload-outline")
            visible = True
        else:
            texto = ""
            visible = False

        self.barra_sync.text = texto
        self.barra_sync.height = d(28) if visible else 0
        self.barra_sync.opacity = 1 if visible else 0
        self.barra_sync.disabled = not visible
        self._redibujar_barra_sync(self.barra_sync)

    def _reintentar_sync(self):
        sync = getattr(estado, "sincronizador", None)
        if sync is not None and hasattr(sync, "reintentar_conexion"):
            sync.reintentar_conexion()

    def _redibujar_raiz(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_app)
            Rectangle(pos=w.pos, size=w.size)

    def _redibujar_scrim(self, w, *_args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(0, 0, 0, 0.48)
            Rectangle(pos=w.pos, size=w.size)

    def _tocar_scrim(self, _w, touch):
        if self._cajon_movil.parent is None:
            return False
        if not self._panel_drawer.collide_point(*touch.pos):
            self.cerrar_menu_movil()
            return True
        return False

    def _ajustar_alto_barra_drawer(self, *_args):
        if es_movil_ancho() and self.barra_lateral.parent is self._panel_drawer:
            self.barra_lateral.height = max(self._panel_drawer.height, d(520))

    def _adaptar_menu_lateral(self):
        movil = es_movil_ancho()
        if movil:
            ancho_drawer = min(d(280), max(d(232), Window.width * 0.78))
            self._panel_drawer.width = ancho_drawer
            self._panel_drawer.pos_hint = {"x": 0, "y": 0}
            self._panel_drawer.x = 0
        if self._modo_movil == movil:
            if movil:
                self._ajustar_alto_barra_drawer()
            return
        self._modo_movil = movil
        if movil:
            if self.barra_lateral.parent is self.raiz:
                self.raiz.remove_widget(self.barra_lateral)
            self.barra_lateral.establecer_modo_drawer(True)
            self.barra_lateral.size_hint = (1, None)
            if self.barra_lateral.parent is not self._panel_drawer:
                self._panel_drawer.clear_widgets()
                self._panel_drawer.add_widget(self.barra_lateral)
            self._ajustar_alto_barra_drawer()
            self.barra_superior.establecer_sidebar_colapsada(False)
        else:
            if self._cajon_movil.parent is not None:
                self._cajon_movil.dismiss()
            if self.barra_lateral.parent is self._panel_drawer:
                self._panel_drawer.remove_widget(self.barra_lateral)
            self.barra_lateral.establecer_modo_drawer(False)
            self.barra_lateral.size_hint = (None, 1)
            self.barra_lateral.width = d(250)
            if self._sidebar_colapsada:
                if self.barra_lateral.parent is self.raiz:
                    self.raiz.remove_widget(self.barra_lateral)
            else:
                if self.barra_lateral.parent is not self.raiz:
                    self.raiz.add_widget(self.barra_lateral, index=len(self.raiz.children))
            self.barra_superior.establecer_sidebar_colapsada(self._sidebar_colapsada)

    def _abrir_o_expandir_menu(self):
        if es_movil_ancho():
            self.abrir_menu_movil()
        else:
            self._sidebar_colapsada = False
            if self.barra_lateral.parent is not self.raiz:
                self.raiz.add_widget(self.barra_lateral, index=len(self.raiz.children))
            self.barra_superior.establecer_sidebar_colapsada(False)

    def _cerrar_o_colapsar_menu(self):
        if es_movil_ancho():
            self.cerrar_menu_movil()
        else:
            self._sidebar_colapsada = True
            if self.barra_lateral.parent is self.raiz:
                self.raiz.remove_widget(self.barra_lateral)
            self.barra_superior.establecer_sidebar_colapsada(True)

    def abrir_menu_movil(self):
        if es_movil_ancho():
            self._adaptar_menu_lateral()
            self._panel_drawer.scroll_y = 1
            self._redibujar_scrim(self._scrim_movil)
            self._cajon_movil.open()

    def cerrar_menu_movil(self):
        if self._cajon_movil.parent is not None:
            self._cajon_movil.dismiss()

    def _navegar_desde_menu(self, nombre_vista):
        if es_movil_ancho():
            self.cerrar_menu_movil()
        self.navegar_a(nombre_vista)

    def _abrir_consejos_desde_menu(self):
        if es_movil_ancho():
            self.cerrar_menu_movil()
        self.mostrar_dialogo_consejos()
            
    def al_cambiar_modo_global(self, *args):
        self._redibujar_raiz(self.raiz)
        if hasattr(self, 'barra_lateral') and self.barra_lateral:
            self.barra_lateral.actualizar_tema()
        if hasattr(self, 'barra_superior') and self.barra_superior:
            self.barra_superior.actualizar_tema()
        if hasattr(self, 'barra_sync') and self.barra_sync:
            self._redibujar_barra_sync(self.barra_sync)
        if hasattr(self, 'vistas'):
            for nombre, vista in self.vistas.items():
                if hasattr(vista, 'actualizar_tema'):
                    try:
                        vista.actualizar_tema()
                    except Exception as e:
                        pass
            
    def navegar_a(self, nombre_vista, forzar=False):
        if nombre_vista not in self.vistas:
            return
        # Si hay idioma/moneda sin guardar en Configuración, preguntar antes de salir
        actual = getattr(self, "vista_activa_nombre", None)
        if not forzar and actual == "configuracion" and nombre_vista != "configuracion" and self.vistas["configuracion"].tiene_cambios_pendientes():
            self._preguntar_guardar(nombre_vista)
            return
            
        self.vista_activa_nombre = nombre_vista
        self.contenedor_vistas.clear_widgets()
        self.contenedor_vistas.add_widget(self.vistas[nombre_vista])
        
        if nombre_vista in ["inicio", "ingresos", "gastos", "presupuestos", "inversiones", "configuracion"]:
            self.barra_lateral.establecer_activo(nombre_vista)
            
        # Encabezados y botones de acción
        if nombre_vista == "inicio":
            self.barra_superior.actualizar_encabezado("Panel financiero", "Resumen general de tus finanzas", texto_accion=con_icono("Nuevo gasto", "plus-circle-outline"))
        elif nombre_vista == "ingresos":
            self.barra_superior.actualizar_encabezado("Ingresos", "Registra y analiza tus fuentes de ingresos.", texto_accion=con_icono("Nuevo ingreso", "plus-circle-outline"))
        elif nombre_vista == "gastos":
            self.barra_superior.actualizar_encabezado("Gastos", "Historial completo de tus movimientos.", texto_accion=con_icono("Nuevo gasto", "plus-circle-outline"))
        elif nombre_vista == "presupuestos":
            self.barra_superior.actualizar_encabezado("Presupuestos y categorías", "Controla cuánto puedes gastar en cada área.", texto_accion=None)
        elif nombre_vista == "inversiones":
            self.barra_superior.actualizar_encabezado("Inversiones", "Historial completo de tus movimientos.", texto_accion=None)
        elif nombre_vista == "configuracion":
            self.barra_superior.actualizar_encabezado("Configuración", "Administra tu perfil y tus preferencias.", texto_accion=None)
        elif nombre_vista == "perfil":
            self.barra_superior.actualizar_encabezado("Mi perfil", "Consulta y administra la información de tu cuenta.", texto_accion=None)
        elif nombre_vista == "editar_perfil":
            self.barra_superior.actualizar_encabezado("Editar perfil", "Actualiza la información personal asociada a tu cuenta.", texto_accion=None)
        elif nombre_vista == "cambiar_contrasena":
            self.barra_superior.actualizar_encabezado("Cambiar contraseña", "Actualiza tu contraseña para mantener protegida tu cuenta.", texto_accion=None)
            
    def _preguntar_guardar(self, destino):
        cfg = self.vistas["configuracion"]

        def guardar_y_salir():
            cfg.guardar()
            self.navegar_a(destino, forzar=True)

        def descartar_y_salir():
            cfg.descartar_cambios()
            self.navegar_a(destino, forzar=True)
        dlg = ModalDecision("¿Guardar los cambios?", "Cambiaste el idioma o la moneda y aún no los guardas. ¿Quieres guardarlos antes de salir?",
                            [("Descartar", descartar_y_salir, "contorno"), ("Guardar", guardar_y_salir, "primario")])
        # si se cierra sin decidir, el menú lateral vuelve a marcar Configuración
        dlg.bind(on_dismiss=lambda *a: self.barra_lateral.establecer_activo("configuracion") if self.vista_activa_nombre == "configuracion" else None)
        dlg.open()
        
    def aplicar_ajustes_globales(self, mostrar_aviso_guardado=True):
        """Idioma/moneda guardados: se traduce y convierte toda la app al instante."""
        u = estado.usuario_actual
        i18n.aplicar_ajustes(u.get("idioma"), u.get("moneda"))
        if hasattr(self, "barra_lateral") and self.barra_lateral:
            self.barra_lateral.actualizar_tema()
        if hasattr(self, "barra_superior") and self.barra_superior:
            self.barra_superior.actualizar_tema()
        for vista in self.vistas.values():
            if hasattr(vista, "actualizar_tema"):
                try:
                    vista.actualizar_tema()
                except Exception:
                    pass
        self.vistas["inicio"].actualizar_datos()
        self.vistas["perfil"].refrescar_perfil()
        if mostrar_aviso_guardado:
            mostrar_aviso("Cambios guardados")
        
    def _abrir_cambiar_clave(self, origen):
        self._origen_clave = origen
        self.navegar_a("cambiar_contrasena")
        
    def manejar_accion_superior(self):
        if self.vista_activa_nombre in ["inicio", "gastos"]:
            dlg = ModalNuevoGasto(al_guardar=self._al_guardar_gasto)
            dlg.open()
        elif self.vista_activa_nombre == "ingresos":
            dlg = ModalNuevoIngreso(al_guardar=self._al_guardar_ingreso)
            dlg.open()
            
    def _al_guardar_gasto(self):
        self.vistas["inicio"].actualizar_datos()
        self.vistas["gastos"].refrescar_tabla()
        self.vistas["presupuestos"].refrescar_grid()
        
    def _al_guardar_ingreso(self):
        self.vistas["ingresos"].refrescar_tabla()
        
    def mostrar_dialogo_consejos(self):
        dlg = ModalConsejos()
        dlg.open()
        
    def cerrar_sesion(self):
        sesion.limpiar()
        servicio_auth.cerrar_sesion()
        estado.limpiar_sesion()
        try:
            self.manager.get_screen("login").limpiar()
        except Exception:
            pass
        self.manager.current = "login"
        mostrar_aviso("Sesión cerrada", "info")
