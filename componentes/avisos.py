"""
CENTS - Avisos (toasts)
    mostrar_aviso("Gasto guardado")                  # verde
    mostrar_aviso("Monto inválido", "error")         # rojo
    mostrar_aviso("Recuerda guardar", "info")        # azul
Aparecen abajo al centro, se desvanecen solos y se apilan si hay varios.
"""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from tema import tema
from iconos import glifo
from responsivo import d, dpad

_ESTILOS = {
    "ok": ("check-circle-outline", lambda: tema.exito),
    "error": ("alert-circle-outline", lambda: tema.peligro),
    "info": ("information-outline", lambda: tema.primario),
}
_ACTIVOS = []


class Aviso(BoxLayout):
    def __init__(self, texto, tipo="ok", **kwargs):
        super().__init__(orientation="horizontal", size_hint=(None, None), padding=dpad(14, 10, 18, 10), spacing=d(10), **kwargs)
        icono, color = _ESTILOS.get(tipo, _ESTILOS["ok"])
        self.ico = Label(text=glifo(icono), font_name="Icons", font_size="20sp", color=color(), size_hint=(None, None), size=(d(24), d(24)), pos_hint={"center_y": 0.5})
        max_texto = max(d(160), Window.width - d(96))
        ancho_max = min(d(520), max_texto)
        self.lbl = Label(text=texto, font_size="12sp", color=[1, 1, 1, 1], size_hint=(None, None), halign="left", valign="middle")
        self.lbl.text_size = (None, None)
        self.lbl.texture_update()
        ancho_lbl = min(max(self.lbl.texture_size[0], d(60)), ancho_max)
        self.lbl.width = ancho_lbl
        self.lbl.text_size = (ancho_lbl, None)
        self.lbl.texture_update()
        alto_lbl = max(d(26), self.lbl.texture_size[1] + d(4))
        self.lbl.height = alto_lbl
        self.add_widget(self.ico)
        self.add_widget(self.lbl)
        self.width = d(14) + d(24) + d(10) + ancho_lbl + d(18)
        self.height = max(d(46), alto_lbl + d(20))
        self.bind(pos=self._dibujar, size=self._dibujar)

    def _dibujar(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(0.09, 0.13, 0.20, 0.97)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[d(12)])

    def reubicar(self, indice):
        self.x = (Window.width - self.width) / 2
        self.y = d(32) + indice * d(54)


def _reubicar_todos(*args):
    for i, a in enumerate(_ACTIVOS):
        a.reubicar(i)


def _retirar(aviso):
    if aviso in _ACTIVOS:
        _ACTIVOS.remove(aviso)
    if aviso.parent is not None:
        Window.remove_widget(aviso)
    _reubicar_todos()


def mostrar_aviso(texto, tipo="ok", duracion=2.6):
    aviso = Aviso(texto, tipo)
    aviso.opacity = 0
    _ACTIVOS.append(aviso)
    Window.add_widget(aviso)
    _reubicar_todos()
    Animation(opacity=1, d=0.18).start(aviso)

    def ocultar(dt):
        anim = Animation(opacity=0, d=0.3)
        anim.bind(on_complete=lambda *a: _retirar(aviso))
        anim.start(aviso)
    Clock.schedule_once(ocultar, duracion)
    return aviso


Window.bind(size=_reubicar_todos)
