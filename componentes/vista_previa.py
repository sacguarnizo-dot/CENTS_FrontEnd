"""CENTS - Vista previa de comprobantes: imágenes en una ventana; PDF con el visor del sistema."""
import io
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

import webbrowser
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.utils import platform
from PIL import Image as PilImage, ImageOps
from tema import tema
from componentes.tarjetas import BotonPrimario
from componentes.avisos import mostrar_aviso
from responsivo import d, dpad

EXT_IMAGEN = (".png", ".jpg", ".jpeg")


def _imagen_normalizada(ruta):
    try:
        with PilImage.open(ruta) as img:
            img = ImageOps.exif_transpose(img).convert("RGBA")
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            buf.seek(0)
            tex = CoreImage(buf, ext="png").texture
            return Image(texture=tex, fit_mode="contain")
    except Exception:
        return Image(source=ruta, fit_mode="contain")


class ModalVistaPrevia(ModalView):
    def __init__(self, ruta, **kwargs):
        ancho, alto = min(d(720), Window.width - d(32)), min(d(560), Window.height - d(32))
        super().__init__(size_hint=(None, None), size=(ancho, alto), auto_dismiss=True, background_color=[0, 0, 0, 0.6], **kwargs)
        tarjeta = BoxLayout(orientation="vertical", padding=dpad(20, 18, 20, 18), spacing=d(12))
        tarjeta.bind(pos=self._fondo, size=self._fondo)
        lbl = Label(text=f"[b]{os.path.basename(ruta).replace('[', '(').replace(']', ')')}[/b]", markup=True, font_size="14sp",
                    color=tema.texto_principal, size_hint_y=None, height=d(24), halign="left", shorten=True, shorten_from="right")
        lbl.bind(size=lbl.setter("text_size"))
        tarjeta.add_widget(lbl)
        tarjeta.add_widget(_imagen_normalizada(ruta))
        cerrar = BotonPrimario(text="Cerrar", size_hint_y=None, height=d(44))
        cerrar.bind(on_release=lambda *a: self.dismiss())
        tarjeta.add_widget(cerrar)
        self.add_widget(tarjeta)

    def _fondo(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(16)])


def ver_comprobante(ruta):
    if not ruta or not os.path.isfile(ruta):
        mostrar_aviso("No se encontró el archivo.", "error")
        return
    if ruta.lower().endswith(EXT_IMAGEN):
        ModalVistaPrevia(ruta).open()
        return
    if platform == "android":
        mostrar_aviso(f"Comprobante adjunto: {os.path.basename(ruta)}", "info")
        return
    try:  # PDF u otros: se abre con el visor del sistema en escritorio
        os.startfile(ruta) if hasattr(os, "startfile") else webbrowser.open("file://" + ruta)
    except Exception:
        mostrar_aviso("No se pudo abrir el archivo.", "error")
