"""
CENTS - Ventanas Modales y Cuadros de Diálogo
- ModalNuevoGasto
- ModalNuevoIngreso
- ModalConsejos (Consejos Financieros)
- ModalNuevoPresupuesto
"""

import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.core.window import Window
from tema import tema
from estado_app import estado
from componentes.tarjetas import EntradaTexto, EntradaEstilizada, BotonPrimario, InsigniaIcono
from iconos import con_icono
from responsivo import d, dpad
from servicios.consejos import cargar_consejos_async

# Los formularios de nuevo gasto / ingreso / presupuesto viven en modales_edicion.py (mismo diseño, con validación)
from componentes.modales_edicion import ModalNuevoGasto, ModalNuevoIngreso, ModalNuevoPresupuesto  # noqa: F401


class ModalConsejos(ModalView):
    """Ventana modal de Consejos Financieros y recomendaciones prácticas."""
    def __init__(self, **kwargs):
        ancho = min(d(540), max(d(300), Window.width - d(28)))
        alto = min(d(580), max(d(360), Window.height - d(32)))
        super().__init__(
            size_hint=(None, None),
            size=(ancho, alto),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs
        )
        self._construir_ui()
        
    def _construir_ui(self):
        tarjeta = BoxLayout(orientation="vertical", padding=dpad(22, 20, 22, 20), spacing=d(14))
        with tarjeta.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=tarjeta.pos, size=tarjeta.size, radius=[d(16)])
        tarjeta.bind(pos=lambda w, *a: self._redibujar_tarjeta(w), size=lambda w, *a: self._redibujar_tarjeta(w))
        
        encabezado = BoxLayout(orientation="vertical", size_hint_y=None, spacing=d(4))
        encabezado.bind(minimum_height=encabezado.setter('height'))
        lbl_t = Label(text="[b]Consejos Financieros[/b]", markup=True, font_size="19sp", color=tema.texto_principal, size_hint_y=None, height=d(28), halign="left", valign="middle")
        lbl_t.bind(size=lbl_t.setter('text_size'))
        lbl_sub = Label(text="Recomendaciones prácticas para cuidar tu dinero en el día a día.", font_size="12sp", color=tema.texto_secundario, size_hint_y=None, halign="left", valign="top")
        lbl_sub.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)))
        lbl_sub.bind(texture_size=lambda w, ts: setattr(w, 'height', max(d(18), ts[1] + d(2))))
        encabezado.add_widget(lbl_t)
        encabezado.add_widget(lbl_sub)
        tarjeta.add_widget(encabezado)
        
        desplazable = ScrollView(size_hint=(1, 1), do_scroll_x=False)
        contenido = BoxLayout(orientation="vertical", spacing=d(12), size_hint_y=None)
        contenido.bind(minimum_height=contenido.setter('height'))
        
        caja_consejo = BoxLayout(orientation="horizontal", padding=dpad(14, 12, 14, 12), spacing=d(12), size_hint_y=None)
        caja_consejo.bind(minimum_height=caja_consejo.setter('height'))
        caja_consejo.bind(pos=lambda w, *a: self._redibujar_caja_consejo(w), size=lambda w, *a: self._redibujar_caja_consejo(w))
        self._redibujar_caja_consejo(caja_consejo)
        
        caja_consejo.add_widget(InsigniaIcono("lightbulb-on-outline", tam=42, relleno=True, pos_hint={"center_y": 0.5}))
        
        col_dia = BoxLayout(orientation="vertical", spacing=d(4), size_hint_y=None)
        col_dia.bind(minimum_height=col_dia.setter('height'))
        self.lbl_dia_t = Label(text="[b]CONSEJO DEL DÍA[/b]", markup=True, font_size="11sp", color=tema.primario, size_hint_y=None, height=d(18), halign="left")
        self.lbl_dia_t.bind(size=self.lbl_dia_t.setter('text_size'))
        col_dia.add_widget(self.lbl_dia_t)
        
        self.lbl_dia_cuerpo = Label(
            text="Revisa tus gastos cada semana para mantener tu presupuesto. Pequeñas revisiones periódicas evitan sorpresas a fin de mes.",
            font_size="12sp",
            color=tema.texto_principal,
            halign="left",
            valign="top",
            size_hint_y=None
        )
        self.lbl_dia_cuerpo.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)))
        self.lbl_dia_cuerpo.bind(texture_size=lambda w, ts: setattr(w, 'height', max(d(32), ts[1] + d(4))))
        col_dia.add_widget(self.lbl_dia_cuerpo)
        caja_consejo.add_widget(col_dia)
        contenido.add_widget(caja_consejo)
        
        lbl_mas = Label(text="MÁS RECOMENDACIONES", font_size="11sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=d(20), halign="left")
        lbl_mas.bind(size=lbl_mas.setter('text_size'))
        contenido.add_widget(lbl_mas)
        
        self.caja_rec = BoxLayout(orientation="vertical", spacing=d(10), size_hint_y=None)
        self.caja_rec.bind(minimum_height=self.caja_rec.setter('height'))
        contenido.add_widget(self.caja_rec)
        desplazable.add_widget(contenido)
        tarjeta.add_widget(desplazable)
        
        btn_entendido = BotonPrimario(text="Entendido", size_hint_y=None, height=d(44))
        btn_entendido.bind(on_release=lambda *a: self.dismiss())
        tarjeta.add_widget(btn_entendido)
        
        self.add_widget(tarjeta)
        cargar_consejos_async(self._aplicar_consejos)

    def _aplicar_consejos(self, diario, lista_rec):
        iconos = ("piggy-bank-outline", "magnify", "shield-check-outline", "trending-up", "wallet-outline")
        tit = diario.get("titulo") or "CONSEJO DEL DÍA"
        self.lbl_dia_t.text = f"[b]{tit.upper()}[/b]"
        self.lbl_dia_cuerpo.text = diario.get("contenido") or self.lbl_dia_cuerpo.text
        self.caja_rec.clear_widgets()
        for idx, item in enumerate(lista_rec or ()):
            fila = BoxLayout(orientation="horizontal", spacing=d(12), size_hint_y=None)
            fila.bind(minimum_height=fila.setter('height'))
            fila.add_widget(InsigniaIcono(iconos[idx % len(iconos)], tam=38, pos_hint={"center_y": 0.5}))
            col_txt = BoxLayout(orientation="vertical", spacing=d(2), size_hint_y=None)
            col_txt.bind(minimum_height=col_txt.setter('height'))
            lbl_rt = Label(text=f"[b]{item.get('titulo', '')}[/b]", markup=True, font_size="13sp", color=tema.texto_principal, size_hint_y=None, height=d(20), halign="left")
            lbl_rt.bind(size=lbl_rt.setter('text_size'))
            lbl_rd = Label(text=item.get('contenido', ''), font_size="11sp", color=tema.texto_secundario, size_hint_y=None, halign="left", valign="top")
            lbl_rd.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)))
            lbl_rd.bind(texture_size=lambda w, ts: setattr(w, 'height', max(d(16), ts[1] + d(2))))
            col_txt.add_widget(lbl_rt)
            col_txt.add_widget(lbl_rd)
            fila.add_widget(col_txt)
            self.caja_rec.add_widget(fila)
        
    def _redibujar_tarjeta(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(16)])
            
    def _redibujar_caja_consejo(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_resaltado)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(10)])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, d(10)), width=1)
