"""
CENTS - Pantalla de Configuración
Pestañas de Mi Perfil (datos en solo lectura), Notificaciones y Privacidad; Moneda, Idioma y conmutador reactivo de Modo Claro y Oscuro.
"""

from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.properties import BooleanProperty
from tema import tema
from estado_app import estado
from iconos import con_icono, glifo
from efectos import aplicar_efecto_boton
from responsivo import d, dpad, es_movil_ancho, es_pantalla_chica, enlazar_responsivo
from componentes.tarjetas import TarjetaBase, BotonPrimario, EntradaTexto, AvatarCircular, BotonPildora
from componentes.menu_filtro import abrir_menu
from pantallas.paneles_configuracion import PanelNotificaciones, PanelPrivacidad
import i18n

# Opciones de moneda, idioma y apariencia.
OPCIONES_MONEDA = [
    ("USD ($)", "USD ($) · Dólar"),
    ("EUR (€)", "EUR (€) · Euro"),
    ("MXN (Peso)", "MXN (Peso) · Peso"),
]
OPCIONES_IDIOMA = [
    ("Español (ES)", "Español (ES)"),
    ("English (EN)", "English (EN)"),
]
TEMA_CLARO = con_icono("Claro", "weather-sunny")
TEMA_OSCURO = con_icono("Oscuro", "weather-night")


def _normalizar_moneda(valor):
    texto = str(valor or "USD ($)").strip()
    codigo = texto.split(" ")[0].upper()
    for op, _ in OPCIONES_MONEDA:
        if op.split(" ")[0].upper() == codigo:
            return op
    return "USD ($)"


def _normalizar_idioma(valor):
    texto = str(valor or "Español (ES)").strip()
    if texto.lower().startswith("en"):
        return "English (EN)"
    return "Español (ES)"

class BotonSubPestana(ButtonBehavior, BoxLayout):
    es_activo = BooleanProperty(False)
    
    def __init__(self, titulo="", subtitulo="", activo=False, **kwargs):
        super().__init__(
            orientation="vertical",
            size_hint_y=None,
            height=d(54),
            padding=dpad(16, 6, 12, 6),
            spacing=d(2),
            **kwargs
        )
        self.titulo_tab = titulo
        self.subtitulo_tab = subtitulo
        self.es_activo = activo
        
        self.lbl_t = Label(
            text=f"[b]{self.titulo_tab}[/b]",
            markup=True,
            font_size="13sp",
            color=tema.primario if self.es_activo else tema.texto_principal,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right"
        )
        self.lbl_t.bind(size=self.lbl_t.setter('text_size'))
        self.add_widget(self.lbl_t)
        
        self.lbl_s = Label(
            text=self.subtitulo_tab,
            font_size="11sp",
            color=tema.texto_atenuado,
            halign="left",
            valign="middle",
            shorten=True,
            shorten_from="right"
        )
        self.lbl_s.bind(size=self.lbl_s.setter('text_size'))
        self.add_widget(self.lbl_s)
        
        self.bind(pos=self._actualizar_fondo, size=self._actualizar_fondo, state=self._actualizar_fondo, es_activo=self._actualizar_fondo)
        aplicar_efecto_boton(self, radio=8)
        tema.enlazar_modo(self._actualizar_fondo)
        self._actualizar_fondo()
        
    def _actualizar_fondo(self, *args):
        r = d(8)
        self.canvas.before.clear()
        with self.canvas.before:
            if self.es_activo:
                Color(*tema.fondo_resaltado)
                RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
                Color(*tema.primario)
                RoundedRectangle(pos=(self.x, self.y + d(6)), size=(d(4), max(d(8), self.height - d(12))), radius=[d(2)])
                self.lbl_t.color = tema.primario
            else:
                if self.state == 'down':
                    Color(*tema.fondo_sutil)
                    RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
                else:
                    Color(0, 0, 0, 0)
                    RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
                self.lbl_t.color = tema.texto_principal
        self.lbl_s.color = tema.texto_atenuado

    def actualizar_tema(self):
        self._actualizar_fondo()

class CampoInformativo(BoxLayout):
    """Campo de solo lectura: muestra un dato con un candado y no se puede editar."""
    def __init__(self, texto="", **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=d(42), padding=dpad(14, 0, 12, 0), spacing=d(8), **kwargs)
        self.lbl = Label(text=texto, font_size="13sp", color=tema.texto_principal, halign="left", valign="middle", shorten=True, shorten_from="right")
        self.lbl.bind(size=self.lbl.setter("text_size"))
        self.ico = Label(text=glifo("lock-outline"), font_name="Icons", font_size="15sp", color=tema.texto_atenuado, size_hint=(None, 1), width=d(18))
        self.add_widget(self.lbl)
        self.add_widget(self.ico)
        self.bind(pos=self._dibujar, size=self._dibujar)
        self._dibujar()
        
    def _dibujar(self, *args):
        r = d(8)
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*tema.fondo_sutil)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[r])
            Color(*tema.borde)
            Line(rounded_rectangle=(self.x, self.y, self.width, self.height, r), width=1)
            
    def establecer_texto(self, texto):
        self.lbl.text = texto
        
    def actualizar_tema(self):
        self.lbl.color = tema.texto_principal
        self.ico.color = tema.texto_atenuado
        self._dibujar()

class VistaConfiguracion(ScrollView):
    def __init__(self, al_aplicar=None, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.al_aplicar = al_aplicar
        self.moneda_seleccionada = _normalizar_moneda(estado.usuario_actual.get("moneda", "USD ($)"))
        self.idioma_seleccionado = _normalizar_idioma(estado.usuario_actual.get("idioma", "Español (ES)"))
        self.tema_seleccionado = TEMA_CLARO if tema.modo == "claro" else TEMA_OSCURO
        self.etiquetas_campo = []
        self._construir_ui()
        
    def _construir_ui(self):
        movil = es_movil_ancho()
        chico = es_pantalla_chica()
        self.raiz = BoxLayout(
            orientation="vertical" if movil else "horizontal",
            spacing=d(16),
            padding=dpad(14, 14, 14, 20) if chico else dpad(24, 20, 24, 24),
            size_hint_y=None
        )
        self.raiz.bind(minimum_height=self.raiz.setter('height'))
        
        # 1. Pestañas de subnavegación izquierda (o arriba en móvil)
        self.tarjeta_sub = TarjetaBase(
            orientation="vertical",
            padding=dpad(10, 10, 10, 10),
            spacing=d(4),
            size_hint=(1, None) if movil else (None, None),
            pos_hint={"top": 1}
        )
        if not movil:
            self.tarjeta_sub.width = d(230)
        self.tarjeta_sub.bind(minimum_height=self.tarjeta_sub.setter('height'))
        
        pestanas = [
            ("Mi perfil", "Datos personales", True),
            ("Notificaciones", "Alertas y recordatorios", False),
            ("Privacidad", "Datos y permisos", False),
        ]
        
        self.botones_subpestanas = []
        for t, s, act in pestanas:
            btn = BotonSubPestana(titulo=t, subtitulo=s, activo=act)
            btn.bind(on_release=lambda b, tit=t: self._seleccionar_subpestana(tit))
            self.botones_subpestanas.append(btn)
            self.tarjeta_sub.add_widget(btn)
            
        self.raiz.add_widget(self.tarjeta_sub)
        
        # 2. Contenido Derecho
        contenido_der = BoxLayout(orientation="vertical", spacing=d(16), size_hint_x=1, size_hint_y=None)
        contenido_der.bind(minimum_height=contenido_der.setter('height'))
        
        # Tarjeta 1: Información del perfil
        self.tarjeta1 = TarjetaBase(orientation="vertical", padding=dpad(18, 16, 18, 16), spacing=d(14), size_hint_y=None)
        self.tarjeta1.bind(minimum_height=self.tarjeta1.setter('height'))
        
        c1_enc = BoxLayout(orientation="vertical", spacing=d(2), size_hint_y=None)
        c1_enc.bind(minimum_height=c1_enc.setter('height'))
        self.lbl_c1_t = Label(text="[b]Información del perfil[/b]", markup=True, font_size="16sp", color=tema.texto_principal, halign="left", valign="top", size_hint_y=None)
        self.lbl_c1_t.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(22), ts[1])))
        self.lbl_c1_s = Label(text="Estos son los datos asociados a tu cuenta.", font_size="12sp", color=tema.texto_atenuado, halign="left", valign="top", size_hint_y=None)
        self.lbl_c1_s.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(18), ts[1])))
        c1_enc.add_widget(self.lbl_c1_t)
        c1_enc.add_widget(self.lbl_c1_s)
        self.tarjeta1.add_widget(c1_enc)
        
        # Foto de perfil con AvatarCircular centrado
        self.lbl_fp = Label(text="Foto de perfil", font_size="11sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=d(18), halign="left")
        self.lbl_fp.bind(size=self.lbl_fp.setter('text_size'))
        self.tarjeta1.add_widget(self.lbl_fp)
        
        fila_foto = BoxLayout(orientation="horizontal", spacing=d(14), size_hint_y=None, height=d(54))
        self.avatar_foto = AvatarCircular(usuario=True, texto="SG", diametro=48, color_fondo=[0.25, 0.45, 0.90, 1], pos_hint={"center_y": 0.5})
        fila_foto.add_widget(self.avatar_foto)
        
        self.lbl_tam = Label(text="Tu foto, nombre y correo se editan desde tu perfil (arriba a la derecha).", font_size="11sp", color=tema.texto_atenuado, size_hint_x=1, halign="left", valign="middle")
        self.lbl_tam.bind(size=self.lbl_tam.setter('text_size'))
        fila_foto.add_widget(self.lbl_tam)
        self.tarjeta1.add_widget(fila_foto)
        
        # Nombre completo y correo (solo se visualizan)
        self.fila_campos = GridLayout(cols=1 if chico else 2, spacing=d(12), size_hint_y=None)
        self.fila_campos.bind(minimum_height=self.fila_campos.setter('height'))
        u = estado.usuario_actual
        col_nc = BoxLayout(orientation="vertical", spacing=d(4), size_hint_y=None)
        col_nc.bind(minimum_height=col_nc.setter('height'))
        col_nc.add_widget(self._crear_etiqueta("NOMBRE COMPLETO"))
        self.campo_nombre = CampoInformativo(f"{u.get('primer_nombre', '')} {u.get('apellido', '')}".strip())
        col_nc.add_widget(self.campo_nombre)
        self.fila_campos.add_widget(col_nc)
        
        col_em = BoxLayout(orientation="vertical", spacing=d(4), size_hint_y=None)
        col_em.bind(minimum_height=col_em.setter('height'))
        col_em.add_widget(self._crear_etiqueta("CORREO ELECTRÓNICO"))
        self.campo_correo = CampoInformativo(u.get("correo", ""))
        col_em.add_widget(self.campo_correo)
        self.fila_campos.add_widget(col_em)
        self.tarjeta1.add_widget(self.fila_campos)
        estado.bind(usuario_actual=self._refrescar_datos)
        
        # Moneda (desplegable + píldoras con selección activa en azul) e Idioma (Español / English)
        self.fila_pildoras = GridLayout(cols=1 if chico else 2, spacing=d(14), size_hint_y=None)
        self.fila_pildoras.bind(minimum_height=self.fila_pildoras.setter('height'))

        # --- MONEDA ---
        col_mon = BoxLayout(orientation="vertical", spacing=d(8), size_hint_y=None)
        col_mon.bind(minimum_height=col_mon.setter('height'))
        col_mon.add_widget(self._crear_etiqueta("MONEDA"))

        self.btn_drop_mon = self._crear_selector_desplegable(
            self.moneda_seleccionada,
            lambda *a: abrir_menu(
                self.btn_drop_mon,
                OPCIONES_MONEDA,
                self.moneda_seleccionada,
                self._seleccionar_moneda,
                ancho=220,
            ),
        )
        col_mon.add_widget(self.btn_drop_mon)

        cols_mon = 2 if Window.width < d(420) else 3
        self.fila_mon_btn = GridLayout(
            cols=cols_mon,
            spacing=d(8),
            size_hint_y=None,
            row_default_height=d(40),
            row_force_default=True,
        )
        self.fila_mon_btn.bind(minimum_height=self.fila_mon_btn.setter('height'))
        self.botones_mon = []
        for m, _etq in OPCIONES_MONEDA:
            b = BotonPildora(texto=m, activo=(m == self.moneda_seleccionada), size_hint_y=None, height=d(40))
            b.bind(on_release=lambda btn, cur=m: self._seleccionar_moneda(cur))
            self.botones_mon.append((b, m))
            self.fila_mon_btn.add_widget(b)
        col_mon.add_widget(self.fila_mon_btn)
        self.fila_pildoras.add_widget(col_mon)

        # --- IDIOMA ---
        col_idm = BoxLayout(orientation="vertical", spacing=d(8), size_hint_y=None)
        col_idm.bind(minimum_height=col_idm.setter('height'))
        col_idm.add_widget(self._crear_etiqueta("IDIOMA"))

        self.btn_drop_idm = self._crear_selector_desplegable(
            self.idioma_seleccionado,
            lambda *a: abrir_menu(
                self.btn_drop_idm,
                OPCIONES_IDIOMA,
                self.idioma_seleccionado,
                self._seleccionar_idioma,
                ancho=220,
            ),
        )
        col_idm.add_widget(self.btn_drop_idm)

        self.fila_idm_btn = GridLayout(
            cols=2,
            spacing=d(8),
            size_hint_y=None,
            row_default_height=d(40),
            row_force_default=True,
        )
        self.fila_idm_btn.bind(minimum_height=self.fila_idm_btn.setter('height'))
        self.botones_idm = []
        for l, _etq in OPCIONES_IDIOMA:
            b = BotonPildora(texto=l, activo=(l == self.idioma_seleccionado), size_hint_y=None, height=d(40))
            b.bind(on_release=lambda btn, lng=l: self._seleccionar_idioma(lng))
            self.botones_idm.append((b, l))
            self.fila_idm_btn.add_widget(b)
        col_idm.add_widget(self.fila_idm_btn)
        self.fila_pildoras.add_widget(col_idm)

        self.tarjeta1.add_widget(self.fila_pildoras)
        contenido_der.add_widget(self.tarjeta1)
        
        # Tarjeta 2: Apariencia (Modo Claro y Oscuro)
        self.tarjeta2 = TarjetaBase(orientation="vertical", padding=dpad(18, 16, 18, 16), spacing=d(12), size_hint_y=None)
        self.tarjeta2.bind(minimum_height=self.tarjeta2.setter('height'))
        c2_enc = BoxLayout(orientation="vertical", spacing=d(2), size_hint_y=None)
        c2_enc.bind(minimum_height=c2_enc.setter('height'))
        self.lbl_c2_t = Label(text="[b]Apariencia[/b]", markup=True, font_size="16sp", color=tema.texto_principal, halign="left", valign="top", size_hint_y=None)
        self.lbl_c2_t.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(22), ts[1])))
        self.lbl_c2_s = Label(text="Selecciona cómo quieres ver la aplicación.", font_size="12sp", color=tema.texto_atenuado, halign="left", valign="top", size_hint_y=None)
        self.lbl_c2_s.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(18), ts[1])))
        c2_enc.add_widget(self.lbl_c2_t)
        c2_enc.add_widget(self.lbl_c2_s)
        self.tarjeta2.add_widget(c2_enc)
        
        fila_tema = BoxLayout(orientation="horizontal", spacing=d(12), size_hint_y=None, height=d(40))
        self.botones_tema = []
        for opt in [TEMA_CLARO, TEMA_OSCURO]:
            b = BotonPildora(texto=opt, markup=True, activo=(opt == self.tema_seleccionado), size_hint_x=0.5)
            b.bind(on_release=lambda btn, t=opt: self._seleccionar_tema(t))
            self.botones_tema.append((b, opt))
            fila_tema.add_widget(b)
        self.tarjeta2.add_widget(fila_tema)
        contenido_der.add_widget(self.tarjeta2)
        
        # Botón Guardar
        self.btn_guardar = BotonPrimario(text="Guardar cambios", size_hint=(None, None), size=(d(160), d(44)))
        self.btn_guardar.bind(on_release=lambda *a: self.guardar())
        contenido_der.add_widget(self.btn_guardar)
        
        # Paneles de cada pestaña: se muestra uno a la vez a la derecha del menú
        self.paneles = {
            "Mi perfil": contenido_der,
            "Notificaciones": PanelNotificaciones(),
            "Privacidad": PanelPrivacidad(),
        }
        self.zona_der = BoxLayout(orientation="vertical", size_hint_x=1, size_hint_y=None)
        self.zona_der.bind(minimum_height=self.zona_der.setter('height'))
        self.zona_der.add_widget(contenido_der)
        self.raiz.add_widget(self.zona_der)
        self.add_widget(self.raiz)
        enlazar_responsivo(self, self._al_redimensionar)

    def _al_redimensionar(self, *args):
        movil = es_movil_ancho()
        chico = es_pantalla_chica()
        self.raiz.orientation = "vertical" if movil else "horizontal"
        self.raiz.padding = dpad(14, 14, 14, 20) if chico else dpad(24, 20, 24, 24)
        self.tarjeta_sub.size_hint_x = 1 if movil else None
        if not movil:
            self.tarjeta_sub.width = d(230)
        self.fila_campos.cols = 1 if chico else 2
        self.fila_pildoras.cols = 1 if chico else 2
        self.fila_mon_btn.cols = 2 if Window.width < d(420) else 3
        self.fila_idm_btn.cols = 2
        self.fila_mon_btn.row_default_height = d(40)
        self.fila_idm_btn.row_default_height = d(40)
        self.fila_mon_btn.do_layout()
        self.fila_idm_btn.do_layout()

    def _crear_selector_desplegable(self, texto_actual, al_abrir):
        b = Button(
            text=con_icono(texto_actual, "chevron-down", derecha=True),
            markup=True,
            font_size="13sp",
            bold=True,
            color=tema.texto_principal,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1, None),
            height=d(42),
            halign="left",
            valign="middle",
            padding=dpad(14, 0, 12, 0),
        )
        b.bind(size=lambda w, *a: setattr(w, "text_size", (max(1, w.width - d(24)), max(1, w.height))))
        b.bind(pos=self._redibujar_selector, size=self._redibujar_selector, state=self._redibujar_selector)
        b.bind(on_release=al_abrir)
        self._redibujar_selector(b)
        return b

    def _redibujar_selector(self, w, *_args):
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == "down":
                Color(*tema.fondo_resaltado)
            else:
                Color(*tema.fondo_entrada)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(8)])
            Color(*tema.primario)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, d(8)), width=1.1)
        
    def _crear_etiqueta(self, texto):
        lbl = Label(text=texto, font_size="11sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=d(18), halign="left")
        lbl.bind(size=lbl.setter('text_size'))
        self.etiquetas_campo.append(lbl)
        return lbl
        
    def _seleccionar_subpestana(self, titulo):
        for btn in self.botones_subpestanas:
            btn.es_activo = (btn.titulo_tab == titulo)
        panel = self.paneles[titulo]
        if panel.parent is not self.zona_der:
            self.zona_der.clear_widgets()
            self.zona_der.add_widget(panel)
        self.scroll_y = 1
            
    def _redibujar_btn_contorno(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == 'down':
                Color(*tema.fondo_sutil)
            else:
                Color(0, 0, 0, 0)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[8])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, 8), width=1)
            
    def _seleccionar_moneda(self, moneda, aplicar=True):
        self.moneda_seleccionada = _normalizar_moneda(moneda)
        self.btn_drop_mon.text = con_icono(self.moneda_seleccionada, "chevron-down", derecha=True)
        for b, m in self.botones_mon:
            b.activo = (m == self.moneda_seleccionada)
            b._actualizar_fondo()
        if aplicar:
            self._aplicar_preferencias_en_vivo()

    def _seleccionar_idioma(self, idioma, aplicar=True):
        self.idioma_seleccionado = _normalizar_idioma(idioma)
        self.btn_drop_idm.text = con_icono(self.idioma_seleccionado, "chevron-down", derecha=True)
        for b, l in self.botones_idm:
            b.activo = (l == self.idioma_seleccionado)
            b._actualizar_fondo()
        if aplicar:
            self._aplicar_preferencias_en_vivo()

    def _aplicar_preferencias_en_vivo(self):
        """Aplica moneda e idioma al instante en toda la aplicación y actualiza el estado."""
        estado.actualizar_preferencias(self.moneda_seleccionada, self.idioma_seleccionado, tema.modo)
        if self.al_aplicar:
            try:
                self.al_aplicar(mostrar_aviso_guardado=False)
            except TypeError:
                self.al_aplicar()
        else:
            i18n.aplicar_ajustes(self.idioma_seleccionado, self.moneda_seleccionada)
            
    def _seleccionar_tema(self, opcion_tema):
        self.tema_seleccionado = opcion_tema
        
        # 1. Aplicar cambio de tema global
        if "oscuro" in opcion_tema.lower():
            tema.cambiar_tema("oscuro")
            estado.cambiar_tema("oscuro")
        else:
            tema.cambiar_tema("claro")
            estado.cambiar_tema("claro")
            
        # 2. Actualizar estado activo de las píldoras de tema
        for b, t in self.botones_tema:
            b.activo = (t == opcion_tema)
            
    def actualizar_tema(self, *args):
        self.tema_seleccionado = TEMA_OSCURO if tema.modo == "oscuro" else TEMA_CLARO
        for b in self.botones_subpestanas:
            b.actualizar_tema()
        self.lbl_c1_t.color = tema.texto_principal
        self.lbl_c1_s.color = tema.texto_atenuado
        self.lbl_fp.color = tema.texto_atenuado
        self.lbl_tam.color = tema.texto_atenuado
        for lbl in self.etiquetas_campo:
            lbl.color = tema.texto_atenuado
        self.campo_nombre.actualizar_tema()
        self.campo_correo.actualizar_tema()
        self.btn_drop_mon.color = tema.texto_principal
        self._redibujar_selector(self.btn_drop_mon)
        self.btn_drop_idm.color = tema.texto_principal
        self._redibujar_selector(self.btn_drop_idm)
        for b, m in self.botones_mon:
            b.activo = (m == self.moneda_seleccionada)
            b._actualizar_fondo()
        for b, l in self.botones_idm:
            b.activo = (l == self.idioma_seleccionado)
            b._actualizar_fondo()
        self.lbl_c2_t.color = tema.texto_principal
        self.lbl_c2_s.color = tema.texto_atenuado
        for b, t in self.botones_tema:
            b.activo = (t == self.tema_seleccionado)
            b._actualizar_fondo()
        self.btn_guardar._actualizar_fondo()
        for nombre in ("Notificaciones", "Privacidad"):
            self.paneles[nombre].actualizar_tema()
        
    def _refrescar_datos(self, *args):
        u = estado.usuario_actual
        nombre_comp = str(u.get("nombre") or f"{u.get('primer_nombre', '')} {u.get('apellido', '')}".strip())
        self.campo_nombre.establecer_texto(nombre_comp)
        self.campo_correo.establecer_texto(str(u.get("correo") or ""))
        self.avatar_foto.establecer_texto((u.get("iniciales") or "U")[:2])
        self.avatar_foto.establecer_foto(u.get("foto") or "")
        mon = _normalizar_moneda(u.get("moneda", "USD ($)"))
        idm = _normalizar_idioma(u.get("idioma", "Español (ES)"))
        if mon != self.moneda_seleccionada:
            self._seleccionar_moneda(mon, aplicar=False)
        if idm != self.idioma_seleccionado:
            self._seleccionar_idioma(idm, aplicar=False)
        
    def tiene_cambios_pendientes(self):
        u = estado.usuario_actual
        return self.moneda_seleccionada != _normalizar_moneda(u.get("moneda", "USD ($)")) or self.idioma_seleccionado != _normalizar_idioma(u.get("idioma", "Español (ES)"))
        
    def descartar_cambios(self):
        """Vuelve las selecciones de moneda e idioma a lo último que se guardó."""
        u = estado.usuario_actual
        self._seleccionar_moneda(u.get("moneda", "USD ($)"), aplicar=False)
        self._seleccionar_idioma(u.get("idioma", "Español (ES)"), aplicar=False)
        
    def guardar(self):
        """Guarda moneda e idioma y los aplica a toda la app; nombre, correo y foto se editan desde el perfil."""
        estado.actualizar_preferencias(self.moneda_seleccionada, self.idioma_seleccionado, tema.modo)
        if self.al_aplicar:
            try:
                self.al_aplicar(mostrar_aviso_guardado=True)
            except TypeError:
                self.al_aplicar()
