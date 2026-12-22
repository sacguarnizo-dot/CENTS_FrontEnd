"""
CENTS - Barra Superior (TopBar)
Adaptable a escritorio y móvil: muestra botón menú en móvil, título de pantalla,
píldora de fecha (en pantallas anchas), botón de acción y perfil del usuario.
"""

from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.properties import ObjectProperty, StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivymd.icon_definitions import md_icons

from componentes.tarjetas import AvatarCircular
from efectos import aplicar_efecto_boton
from estado_app import estado
from iconos import con_icono, glifo
from responsivo import d, dpad, es_movil_ancho, enlazar_responsivo
from tema import tema
from utilidades import mes_actual, nombre_mes


class BotonCapsulaPerfil(ButtonBehavior, BoxLayout):
    """Cápsula interactiva del perfil que se compacta al avatar en móvil estrecho."""

    def __init__(self, al_click=None, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint=(None, None),
            size=(d(184), d(42)),
            padding=dpad(6, 4, 10, 4),
            spacing=d(8),
            pos_hint={"center_y": 0.5},
            **kwargs
        )
        self.al_click = al_click
        self._compacto = False

        self.avatar = AvatarCircular(usuario=True, texto="U", diametro=32, pos_hint={"center_y": 0.5})
        self.add_widget(self.avatar)

        self.caja_nom = BoxLayout(orientation="vertical", spacing=0)
        self.lbl_nom_usuario = Label(
            text=f"[b]{estado.usuario_actual.get('nombre', 'Usuario 1')}[/b]",
            markup=True,
            font_size="12sp",
            color=tema.texto_principal,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right"
        )
        self.lbl_nom_usuario.bind(size=self.lbl_nom_usuario.setter('text_size'))

        self.lbl_rol_usuario = Label(
            text="Perfil/Editar Perfil",
            font_size="10sp",
            color=tema.texto_atenuado,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right"
        )
        self.lbl_rol_usuario.bind(size=self.lbl_rol_usuario.setter('text_size'))

        self.caja_nom.add_widget(self.lbl_nom_usuario)
        self.caja_nom.add_widget(self.lbl_rol_usuario)
        self.add_widget(self.caja_nom)

        self.bind(pos=self._actualizar_fondo, size=self._actualizar_fondo)
        tema.enlazar_modo(self._actualizar_fondo)
        estado.bind(usuario_actual=self._actualizar_datos_usuario)
        aplicar_efecto_boton(self, radio=d(21))
        self._actualizar_fondo()

    def establecer_modo_compacto(self, compacto):
        if self._compacto == compacto:
            return
        self._compacto = compacto
        if compacto:
            if self.caja_nom.parent is self:
                self.remove_widget(self.caja_nom)
            self.size = (d(42), d(42))
            self.padding = dpad(5, 5, 5, 5)
            self.spacing = 0
        else:
            if self.caja_nom.parent is not self:
                self.add_widget(self.caja_nom)
            self.size = (d(184), d(42))
            self.padding = dpad(6, 4, 10, 4)
            self.spacing = d(8)
        self._actualizar_fondo()

    def _actualizar_fondo(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[d(21)])
            Color(*tema.borde)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, d(21)), width=1)
        self.lbl_nom_usuario.color = tema.texto_principal
        self.lbl_rol_usuario.color = tema.texto_atenuado

    def _actualizar_datos_usuario(self, *args):
        self.lbl_nom_usuario.text = f"[b]{estado.usuario_actual.get('nombre', 'Usuario 1')}[/b]"
        iniciales = estado.usuario_actual.get('iniciales', 'U')
        self.avatar.establecer_texto(iniciales[:2])

    def on_release(self):
        if self.al_click:
            self.al_click()


class BarraSuperior(BoxLayout):
    texto_titulo = StringProperty("Panel financiero")
    texto_subtitulo = StringProperty("Resumen general de tus finanzas")
    al_click_perfil = ObjectProperty(None)
    al_click_accion = ObjectProperty(None)
    al_click_menu = ObjectProperty(None)

    def __init__(self, **kwargs):
        super().__init__(
            orientation="horizontal",
            size_hint_y=None,
            height=d(68),
            padding=dpad(16, 10, 16, 10),
            spacing=d(10),
            **kwargs
        )
        self._tiene_accion = False
        self._sidebar_colapsada = False
        self.bind(pos=self._actualizar_fondo, size=self._actualizar_fondo)
        tema.enlazar_modo(self._actualizar_fondo)
        self._construir_ui()
        enlazar_responsivo(self, self._adaptar_ancho)
        self._adaptar_ancho()

    def _actualizar_fondo(self, *args):
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*tema.fondo_app)
            RoundedRectangle(pos=self.pos, size=self.size)
            Color(*tema.borde)
            Line(points=[self.x, self.y, self.x + self.width, self.y], width=1)

    def _construir_ui(self):
        # Botón hamburguesa (solo visible en modo móvil)
        self.btn_menu = Button(
            text=glifo("menu"),
            font_name="Icons",
            font_size="22sp",
            color=tema.texto_principal,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(None, None),
            size=(d(40), d(40)),
            pos_hint={"center_y": 0.5}
        )
        self.btn_menu.bind(pos=lambda w, *a: self._redibujar_btn_menu(w), size=lambda w, *a: self._redibujar_btn_menu(w))
        self.btn_menu.bind(on_release=lambda *a: self.manejar_menu())
        self.add_widget(self.btn_menu)

        # 1. Títulos Izquierda
        caja_titulo = BoxLayout(orientation="vertical", spacing=d(2), size_hint_x=1)

        self.lbl_titulo = Label(
            text=f"[b]{self.texto_titulo}[/b]",
            markup=True,
            font_size="17sp",
            color=tema.texto_principal,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right"
        )
        self.lbl_titulo.bind(size=self.lbl_titulo.setter('text_size'))
        caja_titulo.add_widget(self.lbl_titulo)

        self.lbl_subtitulo = Label(
            text=self.texto_subtitulo,
            font_size="11sp",
            color=tema.texto_secundario,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right"
        )
        self.lbl_subtitulo.bind(size=self.lbl_subtitulo.setter('text_size'))
        caja_titulo.add_widget(self.lbl_subtitulo)

        self.add_widget(caja_titulo)

        # 2. Controles Derecha
        self.caja_derecha = BoxLayout(orientation="horizontal", spacing=d(8), size_hint=(None, 1))
        self.caja_derecha.bind(minimum_width=self.caja_derecha.setter('width'))

        # Píldora de fecha (se oculta en móvil angosto)
        self.pildora_fecha = BoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            size=(d(170), d(38)),
            padding=dpad(10, 4, 12, 4),
            spacing=d(6),
            pos_hint={"center_y": 0.5}
        )
        self.pildora_fecha.bind(pos=lambda w, *a: self._redibujar_pildora(w), size=lambda w, *a: self._redibujar_pildora(w))

        self.ico_cal = Label(
            text=md_icons.get("calendar-month-outline", "📅"),
            font_name="Icons",
            font_size="16sp",
            color=tema.primario,
            size_hint=(None, 1),
            width=d(20),
            halign="center",
            valign="middle"
        )
        self.ico_cal.bind(size=self.ico_cal.setter('text_size'))
        self.lbl_f = Label(
            text=nombre_mes(mes_actual()),
            font_size="12sp",
            color=tema.texto_secundario,
            halign="left",
            valign="middle"
        )
        self.lbl_f.bind(size=self.lbl_f.setter('text_size'))
        self.pildora_fecha.add_widget(self.ico_cal)
        self.pildora_fecha.add_widget(self.lbl_f)
        self.caja_derecha.add_widget(self.pildora_fecha)
        self._redibujar_pildora(self.pildora_fecha)

        # Botón contextual de acción (ej. + Nuevo gasto)
        self.btn_accion = Button(
            text=con_icono("Nuevo", "plus-circle-outline"),
            markup=True,
            font_size="12sp",
            bold=True,
            color=[1, 1, 1, 1],
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(None, None),
            size=(d(132), d(38)),
            pos_hint={"center_y": 0.5}
        )
        self.btn_accion.bind(pos=lambda w, *a: self._redibujar_btn_accion(w), size=lambda w, *a: self._redibujar_btn_accion(w), state=lambda w, *a: self._redibujar_btn_accion(w))
        self.btn_accion.bind(on_release=lambda *a: self.manejar_accion())
        self.btn_accion.efecto_sobre_primario = True
        self.caja_derecha.add_widget(self.btn_accion)
        self.btn_accion.opacity = 0
        self.btn_accion.disabled = True

        self.btn_perfil = BotonCapsulaPerfil(al_click=self.manejar_click_perfil)
        self.caja_derecha.add_widget(self.btn_perfil)

        self.add_widget(self.caja_derecha)

    def _adaptar_ancho(self):
        movil = es_movil_ancho()
        angosto = Window.width < d(660)
        mostrar_btn_nav = movil or self._sidebar_colapsada
        if mostrar_btn_nav:
            if movil:
                self.btn_menu.text = glifo("menu")
                self.btn_menu.font_size = "22sp"
                self.btn_menu.color = tema.texto_principal
            else:
                self.btn_menu.text = glifo("chevron-right")
                self.btn_menu.font_size = "22sp"
                self.btn_menu.color = tema.primario
            self._redibujar_btn_menu(self.btn_menu)
            if self.btn_menu.parent is not self:
                self.add_widget(self.btn_menu, index=len(self.children))
        else:
            if self.btn_menu.parent is self:
                self.remove_widget(self.btn_menu)

        if movil:
            self.padding = dpad(12, 8, 12, 8)
            self.height = d(62)
        else:
            self.padding = dpad(24, 12, 24, 12)
            self.height = d(70)

        if angosto:
            if self.pildora_fecha.parent is self.caja_derecha:
                self.caja_derecha.remove_widget(self.pildora_fecha)
            self.btn_perfil.establecer_modo_compacto(True)
        else:
            if self.pildora_fecha.parent is not self.caja_derecha:
                self.caja_derecha.add_widget(self.pildora_fecha, index=len(self.caja_derecha.children))
            self.btn_perfil.establecer_modo_compacto(False)

        self._recalcular_ancho_accion()

    def establecer_sidebar_colapsada(self, colapsada):
        self._sidebar_colapsada = bool(colapsada)
        self._adaptar_ancho()

    def _redibujar_btn_menu(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if self._sidebar_colapsada and not es_movil_ancho():
                Color(*tema.fondo_resaltado)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[d(8)])
                Color(*tema.primario)
                Line(rounded_rectangle=(w.x, w.y, w.width, w.height, d(8)), width=1)
            else:
                Color(*tema.fondo_tarjeta)
                RoundedRectangle(pos=w.pos, size=w.size, radius=[d(8)])
                Color(*tema.borde)
                Line(rounded_rectangle=(w.x, w.y, w.width, w.height, d(8)), width=1)

    def _recalcular_ancho_accion(self):
        if not self._tiene_accion:
            self.btn_accion.width = 0
            return
        if Window.width < d(520):
            self.btn_accion.width = d(106)
        else:
            self.btn_accion.texture_update()
            self.btn_accion.width = max(d(124), self.btn_accion.texture_size[0] + d(24))

    def _redibujar_pildora(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(8)])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, d(8)), width=1)

    def _redibujar_btn_accion(self, w):
        if not self._tiene_accion:
            w.canvas.before.clear()
            return
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == 'down':
                Color(*tema.primario_hover)
            else:
                Color(*tema.primario)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(8)])

    def actualizar_encabezado(self, titulo, subtitulo, texto_accion=None):
        self.texto_titulo = titulo
        self.texto_subtitulo = subtitulo
        self.lbl_titulo.text = f"[b]{titulo}[/b]"
        self.lbl_subtitulo.text = subtitulo
        self._tiene_accion = bool(texto_accion)
        if texto_accion:
            self.btn_accion.text = texto_accion
            self.btn_accion.opacity = 1
            self.btn_accion.disabled = False
            if self.btn_accion.parent is not self.caja_derecha:
                idx = 1 if self.btn_perfil.parent is self.caja_derecha else 0
                self.caja_derecha.add_widget(self.btn_accion, index=idx)
        else:
            self.btn_accion.opacity = 0
            self.btn_accion.disabled = True
            if self.btn_accion.parent is self.caja_derecha:
                self.caja_derecha.remove_widget(self.btn_accion)
        self._recalcular_ancho_accion()
        self._redibujar_btn_accion(self.btn_accion)

    def manejar_menu(self):
        if self.al_click_menu:
            self.al_click_menu()

    def manejar_accion(self):
        if self.al_click_accion:
            self.al_click_accion()

    def manejar_click_perfil(self):
        if self.al_click_perfil:
            self.al_click_perfil()

    def actualizar_tema(self, *args):
        self._actualizar_fondo()
        self.btn_menu.color = tema.texto_principal if es_movil_ancho() else tema.primario
        self._redibujar_btn_menu(self.btn_menu)
        self.lbl_titulo.color = tema.texto_principal
        self.lbl_subtitulo.color = tema.texto_secundario
        self._redibujar_pildora(self.pildora_fecha)
        self.ico_cal.color = tema.primario
        self.lbl_f.color = tema.texto_secundario
        self._redibujar_btn_accion(self.btn_accion)
        self.btn_perfil._actualizar_fondo()
