"""
CENTS - Selector de foto de perfil y comprobantes (escritorio y móvil)
En escritorio usa el explorador nativo; en móvil (Android/iOS) usa el selector
nativo de galería/archivos (plyer si está disponible) o el modal integrado en Kivy.
"""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.logger import Logger
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.utils import platform
from PIL import Image as PilImage

from componentes.avisos import mostrar_aviso
from componentes.tarjetas import BotonPrimario
from estado_app import estado
from responsivo import d, dpad
from tema import tema

LIMITE_BYTES = 5 * 1024 * 1024


def es_movil():
    return platform in ("android", "ios")


def _pedir_permisos_android():
    if platform != "android":
        return
    try:
        from android.permissions import Permission, request_permissions
        permisos = []
        for nombre in ("READ_MEDIA_IMAGES", "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE"):
            perm = getattr(Permission, nombre, None)
            if perm is not None:
                permisos.append(perm)
        if permisos:
            request_permissions(permisos)
    except Exception as e:
        Logger.warning(f"CENTS: no se pudieron solicitar permisos de Android ({e})")


def _rutas_rapidas_movil():
    candidatas = []
    if platform == "android":
        try:
            from android.storage import primary_external_storage_path
            base = primary_external_storage_path()
        except Exception:
            base = "/storage/emulated/0"
        for nombre, sub in (("Galería", "DCIM"), ("Imágenes", "Pictures"), ("Descargas", "Download")):
            ruta = os.path.join(base, sub)
            if os.path.isdir(ruta):
                candidatas.append((nombre, ruta))
    app = App.get_running_app()
    if app is not None and getattr(app, "user_data_dir", None) and os.path.isdir(app.user_data_dir):
        candidatas.append(("App", app.user_data_dir))
    for nombre, sub in (("Imágenes", "Pictures"), ("Descargas", "Downloads"), ("Inicio", "")):
        ruta = os.path.join(os.path.expanduser("~"), sub) if sub else os.path.expanduser("~")
        if os.path.isdir(ruta) and all(r != ruta for _, r in candidatas):
            candidatas.append((nombre, ruta))
    return candidatas or [("Inicio", os.getcwd())]


class ModalSelectorArchivo(ModalView):
    """Selector de archivos dentro de Kivy para móvil y respaldo en escritorio."""

    def __init__(self, titulo, filtros, al_elegir, **kwargs):
        ancho = min(d(640), max(d(300), Window.width - d(28)))
        alto = min(d(560), max(d(360), Window.height - d(36)))
        super().__init__(
            size_hint=(None, None),
            size=(ancho, alto),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs,
        )
        self._al_elegir = al_elegir
        self._rutas = _rutas_rapidas_movil()

        tarjeta = BoxLayout(orientation="vertical", padding=dpad(18, 16, 18, 16), spacing=d(10))
        tarjeta.bind(pos=self._fondo, size=self._fondo)

        lbl_t = Label(
            text=f"[b]{titulo}[/b]",
            markup=True,
            font_size="18sp",
            color=tema.texto_principal,
            size_hint_y=None,
            height=d(28),
            halign="left",
        )
        lbl_t.bind(size=lbl_t.setter("text_size"))
        tarjeta.add_widget(lbl_t)

        barra_rutas = BoxLayout(orientation="horizontal", spacing=d(8), size_hint_y=None, height=d(36))
        for etiqueta, ruta_dir in self._rutas[:4]:
            b = Button(
                text=etiqueta,
                font_size="12sp",
                bold=True,
                color=tema.primario,
                background_color=[0, 0, 0, 0],
            )
            b.bind(pos=self._contorno, size=self._contorno)
            b.bind(on_release=lambda _w, r=ruta_dir: setattr(self.selector, "path", r))
            self._contorno(b)
            barra_rutas.add_widget(b)
        tarjeta.add_widget(barra_rutas)

        self.selector = FileChooserIconView(path=self._rutas[0][1], filters=list(filtros), dirselect=False)
        self.selector.bind(on_submit=lambda *a: self._confirmar())
        tarjeta.add_widget(self.selector)

        fila_btn = BoxLayout(orientation="horizontal", spacing=d(12), size_hint_y=None, height=d(44))
        btn_cancelar = Button(
            text="Cancelar",
            font_size="14sp",
            bold=True,
            color=tema.texto_secundario,
            background_color=[0, 0, 0, 0],
        )
        btn_cancelar.bind(pos=self._contorno, size=self._contorno)
        btn_cancelar.bind(on_release=lambda *a: self.dismiss())
        self._contorno(btn_cancelar)
        fila_btn.add_widget(btn_cancelar)

        btn_elegir = BotonPrimario(text="Seleccionar")
        btn_elegir.bind(on_release=lambda *a: self._confirmar())
        fila_btn.add_widget(btn_elegir)
        tarjeta.add_widget(fila_btn)

        self.add_widget(tarjeta)

    def _fondo(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(16)])

    def _contorno(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, d(8)), width=1)

    def _confirmar(self):
        sel = self.selector.selection
        if not sel or not os.path.isfile(sel[0]):
            mostrar_aviso("Selecciona un archivo primero.", "error")
            return
        ruta = sel[0]
        self.dismiss()
        if self._al_elegir:
            self._al_elegir(ruta)


def _elegir_con_plyer(titulo, filtros, al_elegir):
    try:
        from plyer import filechooser
    except Exception:
        return False

    def _al_seleccionar(seleccion):
        if seleccion:
            ruta = seleccion[0]
            Clock.schedule_once(lambda _dt, r=ruta: al_elegir(r), 0)

    try:
        filechooser.open_file(title=titulo, filters=filtros, on_selection=_al_seleccionar)
        return True
    except Exception as e:
        Logger.warning(f"CENTS: plyer filechooser no disponible ({e})")
        return False


def _elegir_con_tkinter(titulo, desc_tipo, extensiones):
    if es_movil():
        return None
    raiz = None
    try:
        import tkinter as tk
        from tkinter import filedialog
        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        ruta = filedialog.askopenfilename(parent=raiz, title=titulo, filetypes=[(desc_tipo, extensiones)])
        return ruta or ""
    except Exception as e:
        Logger.warning(f"CENTS: no se pudo usar tkinter ({e})")
        return None
    finally:
        if raiz is not None:
            try:
                raiz.destroy()
            except Exception:
                pass


def _aplicar_foto_valida(ruta, al_elegir=None):
    if not ruta:
        return
    try:
        if os.path.getsize(ruta) > LIMITE_BYTES:
            mostrar_aviso("La imagen supera los 5 MB. Elige una más liviana.", "error")
            return
        with PilImage.open(ruta) as img:
            img.verify()
    except Exception:
        mostrar_aviso("La imagen seleccionada no es válida o está dañada.", "error")
        return
    estado.establecer_foto(ruta)
    mostrar_aviso("Foto de perfil actualizada")
    if al_elegir:
        al_elegir(ruta)


def elegir_foto(al_elegir=None):
    """Pide una imagen PNG/JPG (máx. 5 MB) en escritorio o móvil y la guarda como foto de perfil."""
    _pedir_permisos_android()
    ruta_tk = _elegir_con_tkinter("Elegir foto de perfil", "Imágenes PNG o JPG", "*.png *.jpg *.jpeg")
    if ruta_tk is not None:
        _aplicar_foto_valida(ruta_tk, al_elegir=al_elegir)
        return ruta_tk

    if _elegir_con_plyer("Elegir foto de perfil", [("Imágenes PNG o JPG", "*.png", "*.jpg", "*.jpeg")], lambda r: _aplicar_foto_valida(r, al_elegir)):
        return ""

    ModalSelectorArchivo("Elegir foto de perfil", ["*.png", "*.jpg", "*.jpeg"], lambda r: _aplicar_foto_valida(r, al_elegir)).open()
    return ""


def elegir_comprobante(al_elegir=None):
    """Pide un comprobante (PNG, JPG o PDF) en escritorio o móvil y devuelve o envía su ruta."""
    _pedir_permisos_android()
    ruta_tk = _elegir_con_tkinter("Adjuntar comprobante", "Comprobantes", "*.png *.jpg *.jpeg *.pdf")
    if ruta_tk is not None:
        if ruta_tk and al_elegir:
            al_elegir(ruta_tk)
        return ruta_tk

    def _entregar(r):
        if r and al_elegir:
            al_elegir(r)

    if _elegir_con_plyer("Adjuntar comprobante", [("Comprobantes", "*.png", "*.jpg", "*.jpeg", "*.pdf")], _entregar):
        return ""

    ModalSelectorArchivo("Adjuntar comprobante", ["*.png", "*.jpg", "*.jpeg", "*.pdf"], _entregar).open()
    return ""
