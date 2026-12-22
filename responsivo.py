"""
CENTS - Utilidades de diseño responsivo y escalado DPI.

Convierte medidas base (dp) para que las tarjetas, botones y márgenes mantengan
el mismo tamaño físico en escritorio (density=1) y móviles de alta densidad (Android),
y adapta las grillas y tablas al ancho real de la pantalla.
"""

from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView


def d(valor):
    """Convierte un valor lógico en píxeles independientes de densidad (dp)."""
    return dp(valor)


def dpad(*valores):
    """Convierte una tupla/lista de padding o márgenes a dp."""
    return [dp(v) for v in valores]


def sp_int(valor):
    """Devuelve sp como entero en píxeles (útil para etiquetas BBCode [size=...])."""
    return max(10, int(round(sp(valor))))


def es_movil_ancho():
    """True en pantallas estrechas (teléfonos y ventanas compactas)."""
    return Window.width < dp(860)


def es_pantalla_chica():
    """True en teléfonos en vertical (< 620 dp)."""
    return Window.width < dp(620)


def enlazar_responsivo(widget, callback):
    """Ejecuta `callback` en el siguiente frame cuando cambia el ancho del widget o Window."""
    widget._cb_responsivo = callback

    def _disparar(*_args):
        if getattr(widget, "_en_ajuste_resp", False):
            return
        widget._en_ajuste_resp = True
        try:
            callback()
        finally:
            widget._en_ajuste_resp = False

    trigger = Clock.create_trigger(_disparar, 0)
    widget._disparar_resp = _disparar
    widget._trigger_resp = trigger
    widget.bind(width=trigger)
    Window.bind(size=trigger, system_size=trigger, on_resize=trigger)


class TablaResponsiva(ScrollView):
    """Envuelve encabezados y filas de tabla con scroll horizontal en pantallas estrechas."""

    def __init__(self, ancho_minimo=640, **kwargs):
        super().__init__(
            do_scroll_x=True,
            do_scroll_y=False,
            size_hint_y=None,
            bar_width=dp(3),
            bar_margin=dp(1),
            scroll_type=["bars", "content"],
            always_overscroll=False,
            bar_color=(0.35, 0.45, 0.62, 0.55),
            bar_inactive_color=(0.35, 0.45, 0.62, 0.22),
            **kwargs,
        )
        self._ancho_min = ancho_minimo
        self.contenido = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            padding=[0, 0, 0, dp(6)],
        )
        self.contenido.bind(minimum_height=self._sync_alto)
        self.bind(width=self._sync_ancho)
        self.add_widget(self.contenido)
        self._sync_ancho()

    def _sync_alto(self, _inst, alto):
        self.contenido.height = alto
        self.height = alto

    def _sync_ancho(self, *args):
        min_px = dp(self._ancho_min)
        if self.width <= 1:
            self.contenido.width = min_px
        else:
            self.contenido.width = max(self.width, min_px)
        if self.contenido.width <= self.width + 1:
            self.scroll_x = 0
        else:
            self.scroll_x = min(max(self.scroll_x, 0), 1)
        try:
            self.update_from_scroll()
        except Exception:
            pass
