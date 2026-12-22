"""
CENTS - Aplicación Principal de Gestión Financiera
Frontend desarrollado en Python 3.10 con Kivy 2.3.1 y KivyMD 1.2.0.
"""

import ctypes
import os
import sys
from pathlib import Path

# Habilitar DPI Awareness en Windows para evitar que la interfaz se vea borrosa o estirada
if sys.platform == "win32":
    try:
        # Per-monitor DPI awareness (Windows 8.1+)
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            # System DPI awareness (Windows Vista+)
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

_es_android = "ANDROID_ARGUMENT" in os.environ

# Configuración de directorio base con rutas relativas y KIVY_HOME local en escritorio
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

if not _es_android and "KIVY_HOME" not in os.environ:
    os.environ["KIVY_HOME"] = str(BASE_DIR / ".kivy")

from kivy.config import Config
if not _es_android:
    Config.set('graphics', 'width', '1280')
    Config.set('graphics', 'height', '760')
    Config.set('graphics', 'minimum_width', '340')
    Config.set('graphics', 'minimum_height', '340')
    Config.set('graphics', 'resizable', '1')
    Config.set('input', 'mouse', 'mouse,multitouch_on_demand')

from kivy.clock import Clock
from kivymd.app import MDApp
from kivy.core.window import Window
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import ScreenManager, FadeTransition

from tema import tema
from estado_app import estado
from efectos import instalar_efectos
import i18n
import sesion
from servicios import auth as servicio_auth
from servicios.sincronizador import activar_datos
from componentes.avisos import mostrar_aviso
from pantallas.pantallas_autenticacion import PantallaLogin, PantallaRegistro, PantallaRecuperarContrasena
from pantallas.portal_principal import PantallaPortalPrincipal

class AplicacionCents(MDApp):
    def build(self):
        instalar_efectos()  # hover/pulsacion animados en todos los botones (antes de crear widgets)
        i18n.instalar()  # traduccion y conversion de moneda automaticas en todos los textos
        estado.hidratar_desde_local()
        u = estado.usuario_actual
        i18n.configurar(u.get("idioma"), u.get("moneda"))
        self.title = "CENTS - Finanzas Bajo Control"
        ruta_icono = BASE_DIR / "assets" / "logo.png"
        if ruta_icono.is_file():
            self.icon = str(ruta_icono)
        self.theme_cls.theme_style = "Light"
        self.theme_cls.primary_palette = "Blue"
        Window.clearcolor = tema.fondo_app
        Window.softinput_mode = "below_target"
        tema.bind(fondo_app=lambda *a: setattr(Window, 'clearcolor', tema.fondo_app))
        
        # Administrador de pantallas con transiciones suaves
        sm = self._sm = ScreenManager(transition=FadeTransition(duration=0.15))
        
        # 1. Pantallas de Autenticación
        sm.add_widget(PantallaLogin(name="login"))
        sm.add_widget(PantallaRegistro(name="registro"))
        sm.add_widget(PantallaRecuperarContrasena(name="recuperar_contrasena"))
        
        # 2. Portal Principal (Inicio, Ingresos, Gastos, Presupuestos, Inversiones, Perfil, Configuración)
        self.portal = PantallaPortalPrincipal(name="portal_principal")
        sm.add_widget(self.portal)
        
        # Arranca en el login; si hay sesión guardada intenta validarla, o entra en modo offline si no hay red
        sm.current = "login"
        guardada = sesion.cargar()
        if guardada:
            token = guardada.get("token")
            usuario_local = guardada.get("usuario") or {}
            try:
                resp = servicio_auth.verificar_sesion(token)
                usuario = (resp or {}).get("usuario") or usuario_local
                sesion.guardar(token, usuario)
                estado.cargar_usuario(usuario)
                self.portal.aplicar_ajustes_globales(mostrar_aviso_guardado=False)
                activar_datos(estado, token, al_estado_sync=self.portal.actualizar_estado_sync)
                sm.current = "portal_principal"
            except Exception as e:
                if getattr(e, "es_error_red", False):
                    # Sin conexión: conservar sesión y operar offline con datos locales de SQLite
                    estado.cargar_usuario(usuario_local)
                    estado.hidratar_desde_local()
                    self.portal.aplicar_ajustes_globales(mostrar_aviso_guardado=False)
                    activar_datos(estado, token, modo_offline=True, al_estado_sync=self.portal.actualizar_estado_sync)
                    sm.current = "portal_principal"
                else:
                    servicio_auth.cerrar_sesion()
                    sesion.limpiar()
                    msg = getattr(e, "mensaje", "Tu sesión expiró. Inicia sesión nuevamente.")
                    Clock.schedule_once(lambda dt, m=msg: mostrar_aviso(m, "error"), 0.2)
        
        Window.bind(on_keyboard=self._manejar_boton_atras)
        return sm

    def _manejar_boton_atras(self, _window, key, *_args):
        if key != 27:
            return False
        for hijo in list(Window.children):
            if isinstance(hijo, ModalView):
                hijo.dismiss()
                return True
        sm = getattr(self, "_sm", None)
        if sm is None:
            return False
        if sm.current in ("registro", "recuperar_contrasena"):
            sm.current = "login"
            return True
        if sm.current == "portal_principal":
            vista = getattr(self.portal, "vista_activa_nombre", "inicio")
            if vista in ("editar_perfil", "cambiar_contrasena"):
                destino = getattr(self.portal, "_origen_clave", "perfil") if vista == "cambiar_contrasena" else "perfil"
                self.portal.navegar_a(destino)
                return True
            if vista != "inicio":
                self.portal.navegar_a("inicio")
                return True
        return False

if __name__ == "__main__":
    AplicacionCents().run()
