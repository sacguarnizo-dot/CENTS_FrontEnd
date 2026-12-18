"""
CENTS - Pantallas de Perfil y Seguridad
- VistaMiPerfil ("Mi perfil")
- VistaEditarPerfil ("Editar perfil")
- VistaCambiarContrasena ("Cambiar contraseña")
"""

from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.widget import Widget
from kivy.graphics import Color, RoundedRectangle, Line
from kivy.properties import ObjectProperty
from kivymd.icon_definitions import md_icons
from tema import tema
from responsivo import d, dpad, es_pantalla_chica, enlazar_responsivo
from componentes.selector_foto import elegir_foto
import re
from i18n import nombre_moneda
from servicios import auth as servicio_auth
from servicios.tareas import ejecutar_async
from componentes.avisos import mostrar_aviso
from estado_app import estado
from componentes.tarjetas import TarjetaBase, BotonPrimario, EntradaTexto, AvatarCircular

class VistaMiPerfil(ScrollView):
    al_editar = ObjectProperty(None)
    al_cambiar_clave = ObjectProperty(None)
    al_cerrar_sesion = ObjectProperty(None)
    al_volver = ObjectProperty(None)
    
    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.etiquetas_campo = []
        self._construir_ui()
        estado.bind(usuario_actual=self.refrescar_perfil)
        
    def _construir_ui(self):
        chico = es_pantalla_chica()
        self.contenedor = BoxLayout(
            orientation="vertical",
            spacing=d(16),
            padding=dpad(14, 14, 14, 20) if chico else dpad(24, 20, 24, 24),
            size_hint_y=None
        )
        self.contenedor.bind(minimum_height=self.contenedor.setter('height'))
        
        self.lbl_sub = Label(text="Consulta y administra la información de tu cuenta.", font_size="13sp", color=tema.texto_secundario, size_hint_y=None, halign="left", valign="top")
        self.lbl_sub.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(20), ts[1])))
        self.contenedor.add_widget(self.lbl_sub)
        
        # 1. Tarjeta Avatar con AvatarCircular
        self.tarjeta_av = TarjetaBase(orientation="vertical" if Window.width < d(460) else "horizontal", padding=dpad(18, 16, 18, 16), spacing=d(14), size_hint_y=None)
        self.tarjeta_av.bind(minimum_height=self.tarjeta_av.setter('height'))

        fila_av_info = BoxLayout(orientation="horizontal", spacing=d(14), size_hint_y=None, height=d(54))
        self.avatar = AvatarCircular(usuario=True, 
            texto=estado.usuario_actual.get('iniciales', 'SG')[:2],
            diametro=52,
            pos_hint={"center_y": 0.5}
        )
        fila_av_info.add_widget(self.avatar)
        
        info_u = BoxLayout(orientation="vertical", spacing=d(2), pos_hint={"center_y": 0.5})
        self.lbl_tarjeta_nom = Label(text=f"[b]{estado.usuario_actual['nombre']}[/b]", markup=True, font_size="16sp", color=tema.texto_principal, halign="left", valign="middle", shorten=True, shorten_from="right")
        self.lbl_tarjeta_nom.bind(size=self.lbl_tarjeta_nom.setter('text_size'))
        self.lbl_tarjeta_correo = Label(text=estado.usuario_actual['correo'], font_size="13sp", color=tema.texto_secundario, halign="left", valign="middle", shorten=True, shorten_from="right")
        self.lbl_tarjeta_correo.bind(size=self.lbl_tarjeta_correo.setter('text_size'))
        info_u.add_widget(self.lbl_tarjeta_nom)
        info_u.add_widget(self.lbl_tarjeta_correo)
        fila_av_info.add_widget(info_u)
        self.tarjeta_av.add_widget(fila_av_info)
        
        self.btn_cambiar_foto = Button(
            text="Cambiar foto",
            font_size="13sp",
            bold=True,
            color=tema.primario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1 if Window.width < d(460) else None, None),
            size=(d(118), d(38)),
            pos_hint={"center_y": 0.5}
        )
        self.btn_cambiar_foto.bind(pos=lambda w, *a: self._redibujar_btn_contorno(w), size=lambda w, *a: self._redibujar_btn_contorno(w), state=lambda w, *a: self._redibujar_btn_contorno(w))
        self.btn_cambiar_foto.bind(on_release=lambda *a: elegir_foto())
        self.tarjeta_av.add_widget(self.btn_cambiar_foto)
        self.contenedor.add_widget(self.tarjeta_av)
        
        # 2. Tarjeta: Información personal
        self.tarjeta_p = TarjetaBase(orientation="vertical", padding=dpad(18, 16, 18, 16), spacing=d(12), size_hint_y=None)
        self.tarjeta_p.bind(minimum_height=self.tarjeta_p.setter('height'))
        self.lbl_p_tit = Label(text="[b]Información personal[/b]", markup=True, font_size="15sp", color=tema.texto_principal, size_hint_y=None, height=d(22), halign="left")
        self.lbl_p_tit.bind(size=self.lbl_p_tit.setter('text_size'))
        self.tarjeta_p.add_widget(self.lbl_p_tit)
        
        self.grid_p = GridLayout(cols=1 if chico else 2, spacing=d(14), size_hint_y=None)
        self.grid_p.bind(minimum_height=self.grid_p.setter('height'))
        self.val_p_nom = self._crear_campo_dato("NOMBRE COMPLETO", str(estado.usuario_actual.get("nombre") or ""), self.grid_p)
        self.val_p_tel = self._crear_campo_dato("TELÉFONO", str(estado.usuario_actual.get("telefono") or ""), self.grid_p)
        self.val_p_cor = self._crear_campo_dato("CORREO ELECTRÓNICO", str(estado.usuario_actual.get("correo") or ""), self.grid_p)
        self.val_p_tip = self._crear_campo_dato("TIPO DE CUENTA", str(estado.usuario_actual.get("tipo_cuenta") or "Personal"), self.grid_p)
        self.tarjeta_p.add_widget(self.grid_p)
        self.contenedor.add_widget(self.tarjeta_p)
        
        # 3. Tarjeta: Datos de la cuenta
        self.tarjeta_d = TarjetaBase(orientation="vertical", padding=dpad(18, 16, 18, 16), spacing=d(12), size_hint_y=None)
        self.tarjeta_d.bind(minimum_height=self.tarjeta_d.setter('height'))
        self.lbl_d_tit = Label(text="[b]Datos de la cuenta[/b]", markup=True, font_size="15sp", color=tema.texto_principal, size_hint_y=None, height=d(22), halign="left")
        self.lbl_d_tit.bind(size=self.lbl_d_tit.setter('text_size'))
        self.tarjeta_d.add_widget(self.lbl_d_tit)
        
        self.grid_d = GridLayout(cols=1 if chico else 2, spacing=d(14), size_hint_y=None)
        self.grid_d.bind(minimum_height=self.grid_d.setter('height'))
        self.val_d_id = self._crear_campo_dato("ID DE USUARIO", str(estado.usuario_actual.get("id") or ""), self.grid_d)
        self.val_d_fec = self._crear_campo_dato("FECHA DE REGISTRO", str(estado.usuario_actual.get("fecha_registro") or ""), self.grid_d)
        self.val_d_mon = self._crear_campo_dato("MONEDA PRINCIPAL", f"{estado.usuario_actual.get('moneda', 'USD ($)')} {nombre_moneda()}", self.grid_d)
        self.val_d_not = self._crear_campo_dato("NOTA", "Tu información se utiliza para personalizar tu experiencia.", self.grid_d)
        self.tarjeta_d.add_widget(self.grid_d)
        self.contenedor.add_widget(self.tarjeta_d)
        
        # 4. Tarjeta: Seguridad
        self.tarjeta_s = TarjetaBase(orientation="vertical", padding=dpad(18, 16, 18, 16), spacing=d(10), size_hint_y=None)
        self.tarjeta_s.bind(minimum_height=self.tarjeta_s.setter('height'))
        self.lbl_s_tit = Label(text="[b]Seguridad[/b]", markup=True, font_size="15sp", color=tema.texto_principal, size_hint_y=None, height=d(22), halign="left")
        self.lbl_s_tit.bind(size=self.lbl_s_tit.setter('text_size'))
        self.tarjeta_s.add_widget(self.lbl_s_tit)
        
        self.fila_s = BoxLayout(orientation="vertical" if chico else "horizontal", spacing=d(10), size_hint_y=None)
        self.fila_s.bind(minimum_height=self.fila_s.setter('height'))
        self.lbl_s_info = Label(text="Contraseña\n[size=11sp][color=#94A3B8]Última actualización: hace 30 días[/color][/size]", markup=True, font_size="13sp", color=tema.texto_principal, halign="left", valign="top", size_hint_y=None)
        self.lbl_s_info.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(36), ts[1])))
        self.fila_s.add_widget(self.lbl_s_info)
        
        self.btn_chg_s = Button(
            text="Cambiar contraseña",
            font_size="13sp",
            bold=True,
            color=tema.primario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1 if chico else None, None),
            size=(d(165), d(38))
        )
        self.btn_chg_s.bind(pos=lambda w, *a: self._redibujar_btn_contorno(w), size=lambda w, *a: self._redibujar_btn_contorno(w), state=lambda w, *a: self._redibujar_btn_contorno(w))
        self.btn_chg_s.bind(on_release=lambda *a: self.ir_cambiar_clave())
        self.fila_s.add_widget(self.btn_chg_s)
        self.tarjeta_s.add_widget(self.fila_s)
        self.contenedor.add_widget(self.tarjeta_s)
        
        # 5. Fila de Acciones: Cerrar sesión, Regresar, Editar perfil
        self.fila_acciones = BoxLayout(orientation="vertical" if chico else "horizontal", spacing=d(10), size_hint_y=None)
        self.fila_acciones.bind(minimum_height=self.fila_acciones.setter('height'))
        
        self.btn_salir = Button(
            text="Cerrar sesión",
            font_size="13sp",
            bold=True,
            color=tema.peligro,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1 if chico else None, None),
            size=(d(130), d(42))
        )
        self.btn_salir.bind(pos=lambda w, *a: self._redibujar_btn_peligro(w), size=lambda w, *a: self._redibujar_btn_peligro(w), state=lambda w, *a: self._redibujar_btn_peligro(w))
        self.btn_salir.bind(on_release=lambda *a: self.cerrar_sesion())
        
        self._esp_acc = Widget(size_hint_y=None, height=d(1))
        
        self.btn_regresar = Button(
            text="Regresar",
            font_size="13sp",
            bold=True,
            color=tema.texto_secundario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(1 if chico else None, None),
            size=(d(120), d(42))
        )
        self.btn_regresar.bind(pos=lambda w, *a: self._redibujar_btn_contorno(w), size=lambda w, *a: self._redibujar_btn_contorno(w), state=lambda w, *a: self._redibujar_btn_contorno(w))
        self.btn_regresar.bind(on_release=lambda *a: self.volver())
        
        self.btn_editar = BotonPrimario(text="Editar perfil", size_hint=(1 if chico else None, None), size=(d(140), d(44)))
        self.btn_editar.bind(on_release=lambda *a: self.ir_editar_perfil())
        
        self._ordenar_acciones(chico)
        self.contenedor.add_widget(self.fila_acciones)
        self.add_widget(self.contenedor)
        enlazar_responsivo(self, self._al_redimensionar)

    def _ordenar_acciones(self, chico):
        self.fila_acciones.clear_widgets()
        if chico:
            self.fila_acciones.add_widget(self.btn_editar)
            self.fila_acciones.add_widget(self.btn_regresar)
            self.fila_acciones.add_widget(self.btn_salir)
        else:
            self.fila_acciones.add_widget(self.btn_salir)
            self.fila_acciones.add_widget(self._esp_acc)
            self.fila_acciones.add_widget(self.btn_regresar)
            self.fila_acciones.add_widget(self.btn_editar)

    def _al_redimensionar(self, *args):
        chico = es_pantalla_chica()
        angosto = Window.width < d(460)
        self.contenedor.padding = dpad(14, 14, 14, 20) if chico else dpad(24, 20, 24, 24)
        self.tarjeta_av.orientation = "vertical" if angosto else "horizontal"
        self.btn_cambiar_foto.size_hint_x = 1 if angosto else None
        if not angosto:
            self.btn_cambiar_foto.width = d(118)
        self.grid_p.cols = 1 if chico else 2
        self.grid_d.cols = 1 if chico else 2
        self.fila_s.orientation = "vertical" if chico else "horizontal"
        self.btn_chg_s.size_hint_x = 1 if chico else None
        if not chico:
            self.btn_chg_s.width = d(165)
        self.fila_acciones.orientation = "vertical" if chico else "horizontal"
        for btn, w_dp in ((self.btn_salir, 130), (self.btn_regresar, 120), (self.btn_editar, 140)):
            btn.size_hint_x = 1 if chico else None
            if not chico:
                btn.width = d(w_dp)
        self._ordenar_acciones(chico)
        
    def _crear_campo_dato(self, etiqueta, valor, padre):
        col = BoxLayout(orientation="vertical", spacing=d(2), size_hint_y=None)
        col.bind(minimum_height=col.setter('height'))
        lbl_k = Label(text=etiqueta, font_size="11sp", bold=True, color=tema.texto_atenuado, halign="left", valign="middle", size_hint_y=None, height=d(16))
        lbl_k.bind(size=lbl_k.setter('text_size'))
        lbl_v = Label(text=valor, font_size="13sp", color=tema.texto_principal, halign="left", valign="top", size_hint_y=None)
        lbl_v.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(20), ts[1])))
        self.etiquetas_campo.append((lbl_k, lbl_v))
        col.add_widget(lbl_k)
        col.add_widget(lbl_v)
        padre.add_widget(col)
        return lbl_v
        
    def _redibujar_btn_contorno(self, w):
        r = d(8)
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == 'down':
                Color(*tema.fondo_sutil)
            else:
                Color(0, 0, 0, 0)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[r])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, r), width=1)
            
    def _redibujar_btn_peligro(self, w):
        r = d(8)
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == 'down':
                Color(0.9, 0.2, 0.2, 0.15)
            else:
                Color(0, 0, 0, 0)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[r])
            Color(*tema.peligro)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, r), width=1)
            
    def ir_editar_perfil(self):
        if self.al_editar:
            self.al_editar()
            
    def ir_cambiar_clave(self):
        if self.al_cambiar_clave:
            self.al_cambiar_clave()
            
    def cerrar_sesion(self):
        if self.al_cerrar_sesion:
            self.al_cerrar_sesion()
            
    def volver(self):
        if self.al_volver:
            self.al_volver()
            
    def refrescar_perfil(self, *args):
        u = estado.usuario_actual
        self.lbl_tarjeta_nom.text = f"[b]{str(u.get('nombre') or '')}[/b]"
        self.lbl_tarjeta_correo.text = str(u.get('correo') or '')
        self.val_p_nom.text = str(u.get('nombre') or '')
        self.val_p_tel.text = str(u.get('telefono') or '')
        self.val_p_cor.text = str(u.get('correo') or '')
        self.val_p_tip.text = str(u.get('tipo_cuenta') or 'Personal')
        self.val_d_id.text = str(u.get('id') or '')
        self.val_d_fec.text = str(u.get('fecha_registro') or '')
        self.val_d_mon.text = f"{u.get('moneda', 'USD ($)')} {nombre_moneda()}"
        self.avatar.establecer_texto((u.get('iniciales') or 'U')[:2])
        self.avatar.establecer_foto(u.get('foto') or '')
        
    def actualizar_tema(self, *args):
        self.lbl_sub.color = tema.texto_secundario
        self.lbl_tarjeta_nom.color = tema.texto_principal
        self.lbl_tarjeta_correo.color = tema.texto_secundario
        self._redibujar_btn_contorno(self.btn_cambiar_foto)
        self.btn_cambiar_foto.color = tema.primario
        self.lbl_p_tit.color = tema.texto_principal
        self.lbl_d_tit.color = tema.texto_principal
        self.lbl_s_tit.color = tema.texto_principal
        self.lbl_s_info.color = tema.texto_principal
        self._redibujar_btn_contorno(self.btn_chg_s)
        self.btn_chg_s.color = tema.primario
        self._redibujar_btn_peligro(self.btn_salir)
        self._redibujar_btn_contorno(self.btn_regresar)
        self.btn_regresar.color = tema.texto_secundario
        self.btn_editar._actualizar_fondo()
        for lbl_k, lbl_v in self.etiquetas_campo:
            lbl_k.color = tema.texto_atenuado
            lbl_v.color = tema.texto_principal


class VistaEditarPerfil(ScrollView):
    al_guardar = ObjectProperty(None)
    al_cancelar = ObjectProperty(None)
    
    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.etiquetas_input = []
        self._construir_ui()
        estado.bind(usuario_actual=self._sincronizar_campos)
        
    def _sincronizar_campos(self, *args):
        u = estado.usuario_actual
        self.in_nombre.text = str(u.get("primer_nombre") or "")
        self.in_apellido.text = str(u.get("apellido") or "")
        self.in_correo.text = str(u.get("correo") or "")
        self.in_telefono.text = str(u.get("telefono") or "")
        self.avatar_ed.establecer_texto((u.get("iniciales") or "U")[:2])
        self.avatar_ed.establecer_foto(u.get("foto") or "")
        
    def _construir_ui(self):
        chico = es_pantalla_chica()
        self.contenedor = BoxLayout(
            orientation="vertical",
            spacing=d(16),
            padding=dpad(14, 14, 14, 20) if chico else dpad(24, 20, 24, 24),
            size_hint_y=None
        )
        self.contenedor.bind(minimum_height=self.contenedor.setter('height'))
        
        self.lbl_sub = Label(text="Actualiza tu información personal.", font_size="13sp", color=tema.texto_secundario, size_hint_y=None, height=d(20), halign="left")
        self.lbl_sub.bind(size=self.lbl_sub.setter('text_size'))
        self.contenedor.add_widget(self.lbl_sub)
        
        tarjeta = TarjetaBase(orientation="vertical", padding=dpad(18, 18, 18, 18) if chico else dpad(24, 24, 24, 24), spacing=d(14), size_hint_y=None)
        tarjeta.bind(minimum_height=tarjeta.setter('height'))
        
        self.lbl_foto_tit = Label(text="Fotografía de perfil", font_size="12sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=d(18), halign="left")
        self.lbl_foto_tit.bind(size=self.lbl_foto_tit.setter('text_size'))
        tarjeta.add_widget(self.lbl_foto_tit)
        
        fila_foto = BoxLayout(orientation="horizontal", spacing=d(14), size_hint_y=None, height=d(54))
        self.avatar_ed = AvatarCircular(usuario=True, texto="SG", diametro=48, color_fondo=[0.25, 0.45, 0.90, 1], pos_hint={"center_y": 0.5})
        fila_foto.add_widget(self.avatar_ed)
        
        self.btn_foto = Button(
            text="Cambiar fotografía",
            font_size="13sp",
            bold=True,
            color=tema.primario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(None, None),
            size=(d(156), d(38)),
            pos_hint={"center_y": 0.5}
        )
        self.btn_foto.bind(pos=lambda w, *a: self._redibujar_btn_contorno(w), size=lambda w, *a: self._redibujar_btn_contorno(w), state=lambda w, *a: self._redibujar_btn_contorno(w))
        self.btn_foto.bind(on_release=lambda *a: elegir_foto())
        fila_foto.add_widget(self.btn_foto)
        tarjeta.add_widget(fila_foto)
        
        # Campos de texto interactivos
        self.grid_ed = GridLayout(cols=1 if chico else 2, spacing=d(14), size_hint_y=None)
        self.grid_ed.bind(minimum_height=self.grid_ed.setter('height'))
        
        col_n = BoxLayout(orientation="vertical", spacing=d(4), size_hint_y=None)
        col_n.bind(minimum_height=col_n.setter('height'))
        col_n.add_widget(self._crear_etiqueta("NOMBRE"))
        self.in_nombre = EntradaTexto(text=estado.usuario_actual["primer_nombre"])
        col_n.add_widget(self.in_nombre)
        self.grid_ed.add_widget(col_n)
        
        col_a = BoxLayout(orientation="vertical", spacing=d(4), size_hint_y=None)
        col_a.bind(minimum_height=col_a.setter('height'))
        col_a.add_widget(self._crear_etiqueta("APELLIDO"))
        self.in_apellido = EntradaTexto(text=estado.usuario_actual["apellido"])
        col_a.add_widget(self.in_apellido)
        self.grid_ed.add_widget(col_a)
        
        col_c = BoxLayout(orientation="vertical", spacing=d(4), size_hint_y=None)
        col_c.bind(minimum_height=col_c.setter('height'))
        col_c.add_widget(self._crear_etiqueta("CORREO ELECTRÓNICO"))
        self.in_correo = EntradaTexto(text=estado.usuario_actual["correo"])
        col_c.add_widget(self.in_correo)
        self.grid_ed.add_widget(col_c)
        
        col_t = BoxLayout(orientation="vertical", spacing=d(4), size_hint_y=None)
        col_t.bind(minimum_height=col_t.setter('height'))
        col_t.add_widget(self._crear_etiqueta("TELÉFONO"))
        self.in_telefono = EntradaTexto(text=estado.usuario_actual["telefono"])
        col_t.add_widget(self.in_telefono)
        self.grid_ed.add_widget(col_t)
        
        tarjeta.add_widget(self.grid_ed)
        
        # Botones de Guardar / Cancelar
        fila_btn = BoxLayout(orientation="horizontal", spacing=d(12), size_hint_y=None, height=d(44))
        fila_btn.add_widget(Widget())
        
        self.btn_cancelar = Button(
            text="Cancelar",
            font_size="13sp",
            bold=True,
            color=tema.texto_secundario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(None, 1),
            width=d(106)
        )
        self.btn_cancelar.bind(pos=lambda w, *a: self._redibujar_btn_contorno(w), size=lambda w, *a: self._redibujar_btn_contorno(w), state=lambda w, *a: self._redibujar_btn_contorno(w))
        self.btn_cancelar.bind(on_release=lambda *a: self.cancelar())
        fila_btn.add_widget(self.btn_cancelar)
        
        self.btn_guardar = BotonPrimario(text="Guardar cambios", size_hint=(None, 1), width=d(150))
        self.btn_guardar.bind(on_release=lambda *a: self.guardar())
        fila_btn.add_widget(self.btn_guardar)
        
        tarjeta.add_widget(fila_btn)
        self.contenedor.add_widget(tarjeta)
        self.add_widget(self.contenedor)
        enlazar_responsivo(self, self._al_redimensionar_ed)

    def _al_redimensionar_ed(self, *args):
        chico = es_pantalla_chica()
        self.contenedor.padding = dpad(14, 14, 14, 20) if chico else dpad(24, 20, 24, 24)
        self.grid_ed.cols = 1 if chico else 2
        
    def _crear_etiqueta(self, texto):
        lbl = Label(text=texto, font_size="11sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=d(18), halign="left")
        lbl.bind(size=lbl.setter('text_size'))
        self.etiquetas_input.append(lbl)
        return lbl
        
    def _redibujar_btn_contorno(self, w):
        r = d(8)
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == 'down':
                Color(*tema.fondo_sutil)
            else:
                Color(0, 0, 0, 0)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[r])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, r), width=1)
            
    def cancelar(self):
        if self.al_cancelar:
            self.al_cancelar()
            
    def guardar(self):
        p_nom = self.in_nombre.text.strip()
        p_ape = self.in_apellido.text.strip()
        nom_comp = f"{p_nom} {p_ape}".strip()
        cor = self.in_correo.text.strip()
        tel = self.in_telefono.text.strip()
        if not p_nom:
            mostrar_aviso("Escribe tu nombre.", "error")
            self.in_nombre.focus = True
            return
        if not p_ape:
            mostrar_aviso("Escribe tu apellido.", "error")
            self.in_apellido.focus = True
            return
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", cor):
            mostrar_aviso("Ingresa un correo electrónico válido.", "error")
            self.in_correo.focus = True
            return
        if tel and not re.match(r"^\+?[\d\s\-()]{7,20}$", tel):
            mostrar_aviso("El teléfono no es válido.", "error")
            self.in_telefono.focus = True
            return
        
        estado.actualizar_perfil(nom_comp, cor, tel, primer_nombre=p_nom, apellido=p_ape)
        mostrar_aviso("Perfil actualizado")
        
        if self.al_guardar:
            self.al_guardar()
            
    def actualizar_tema(self, *args):
        self.lbl_sub.color = tema.texto_secundario
        self.lbl_foto_tit.color = tema.texto_atenuado
        self._redibujar_btn_contorno(self.btn_foto)
        self.btn_foto.color = tema.primario
        for lbl in self.etiquetas_input:
            lbl.color = tema.texto_atenuado
        self.in_nombre._al_cambiar_tema()
        self.in_apellido._al_cambiar_tema()
        self.in_correo._al_cambiar_tema()
        self.in_telefono._al_cambiar_tema()
        self._redibujar_btn_contorno(self.btn_cancelar)
        self.btn_cancelar.color = tema.texto_secundario
        self.btn_guardar._actualizar_fondo()


class VistaCambiarContrasena(ScrollView):
    al_actualizar = ObjectProperty(None)
    al_cancelar = ObjectProperty(None)
    
    def __init__(self, **kwargs):
        super().__init__(do_scroll_x=False, **kwargs)
        self.etiquetas_input = []
        self._construir_ui()
        
    def _construir_ui(self):
        chico = es_pantalla_chica()
        self.contenedor = BoxLayout(
            orientation="vertical",
            spacing=d(16),
            padding=dpad(14, 14, 14, 20) if chico else dpad(24, 20, 24, 24),
            size_hint_y=None
        )
        self.contenedor.bind(minimum_height=self.contenedor.setter('height'))
        
        self.lbl_sub = Label(text="Actualiza tu contraseña para mantener protegida tu cuenta.", font_size="13sp", color=tema.texto_secundario, size_hint_y=None, halign="left", valign="top")
        self.lbl_sub.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(20), ts[1])))
        self.contenedor.add_widget(self.lbl_sub)
        
        self.tarjeta_cc = TarjetaBase(
            orientation="vertical",
            padding=dpad(20, 22, 20, 22) if chico else dpad(32, 28, 32, 28),
            spacing=d(14),
            size_hint=(None, None),
            width=min(d(480), max(d(260), Window.width - d(28))),
            pos_hint={"center_x": 0.5}
        )
        self.tarjeta_cc.bind(minimum_height=self.tarjeta_cc.setter('height'))
        
        # Icono de candado centrado sin FloatLayout
        self.caja_icono = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            size=(d(52), d(52)),
            pos_hint={"center_x": 0.5}
        )
        self.caja_icono.bind(pos=lambda w, *a: self._redibujar_icono_candado(w), size=lambda w, *a: self._redibujar_icono_candado(w))
        self.lbl_candado = Label(
            text=md_icons.get("lock-outline", "🔒"),
            font_name="Icons",
            font_size="24sp",
            color=tema.primario,
            halign="center",
            valign="middle"
        )
        self.lbl_candado.bind(size=self.lbl_candado.setter('text_size'))
        self.caja_icono.add_widget(self.lbl_candado)
        self.tarjeta_cc.add_widget(self.caja_icono)
        self._redibujar_icono_candado(self.caja_icono)
        
        self.lbl_tit_card = Label(text="[b]Actualiza tu contraseña[/b]", markup=True, font_size="18sp", color=tema.texto_principal, halign="center", size_hint_y=None, height=d(26))
        self.lbl_tit_card.bind(size=self.lbl_tit_card.setter('text_size'))
        self.tarjeta_cc.add_widget(self.lbl_tit_card)
        
        formulario = BoxLayout(orientation="vertical", spacing=d(12), size_hint_y=None)
        formulario.bind(minimum_height=formulario.setter('height'))
        
        formulario.add_widget(self._crear_etiqueta("CONTRASEÑA ACTUAL"))
        self.in_actual = EntradaTexto(text="", hint_text="Ingresa tu contraseña actual", password=True)
        formulario.add_widget(self.in_actual)
        
        formulario.add_widget(self._crear_etiqueta("NUEVA CONTRASEÑA"))
        self.in_nueva = EntradaTexto(text="", hint_text="Ingresa tu nueva contraseña", password=True)
        formulario.add_widget(self.in_nueva)
        
        formulario.add_widget(self._crear_etiqueta("CONFIRMAR NUEVA CONTRASEÑA"))
        self.in_conf = EntradaTexto(text="", hint_text="Repite tu nueva contraseña", password=True)
        formulario.add_widget(self.in_conf)
        
        self.lbl_pautas = Label(text="Mínimo 8 caracteres, incluyendo letras y números.", font_size="12sp", color=tema.texto_atenuado, size_hint_y=None, halign="left", valign="top")
        self.lbl_pautas.bind(width=lambda w, v: setattr(w, 'text_size', (v, None)), texture_size=lambda w, ts: setattr(w, 'height', max(d(20), ts[1])))
        formulario.add_widget(self.lbl_pautas)
        self.tarjeta_cc.add_widget(formulario)
        
        fila_btn = BoxLayout(orientation="horizontal", spacing=d(12), size_hint_y=None, height=d(44))
        fila_btn.add_widget(Widget())
        
        self.btn_cancelar = Button(
            text="Cancelar",
            font_size="13sp",
            bold=True,
            color=tema.texto_secundario,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint=(None, 1),
            width=d(110)
        )
        self.btn_cancelar.bind(pos=lambda w, *a: self._redibujar_btn_contorno(w), size=lambda w, *a: self._redibujar_btn_contorno(w), state=lambda w, *a: self._redibujar_btn_contorno(w))
        self.btn_cancelar.bind(on_release=lambda *a: self.cancelar())
        fila_btn.add_widget(self.btn_cancelar)
        
        self.btn_actualizar = BotonPrimario(text="Actualizar", size_hint=(None, 1), width=d(135))
        self.btn_actualizar.bind(on_release=lambda *a: self.actualizar())
        fila_btn.add_widget(self.btn_actualizar)
        
        self.tarjeta_cc.add_widget(fila_btn)
        self.contenedor.add_widget(self.tarjeta_cc)
        self.add_widget(self.contenedor)
        enlazar_responsivo(self, self._al_redimensionar_cc)

    def _al_redimensionar_cc(self, *args):
        chico = es_pantalla_chica()
        self.contenedor.padding = dpad(14, 14, 14, 20) if chico else dpad(24, 20, 24, 24)
        self.tarjeta_cc.width = min(d(480), max(d(260), Window.width - d(28)))
        self.tarjeta_cc.padding = dpad(20, 22, 20, 22) if chico else dpad(32, 28, 32, 28)
        
    def _redibujar_icono_candado(self, w):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_resaltado)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[w.width / 2.0])
            
    def _crear_etiqueta(self, texto):
        lbl = Label(text=texto, font_size="11sp", bold=True, color=tema.texto_atenuado, size_hint_y=None, height=d(18), halign="left")
        lbl.bind(size=lbl.setter('text_size'))
        self.etiquetas_input.append(lbl)
        return lbl
        
    def _redibujar_btn_contorno(self, w):
        r = d(8)
        w.canvas.before.clear()
        with w.canvas.before:
            if w.state == 'down':
                Color(*tema.fondo_sutil)
            else:
                Color(0, 0, 0, 0)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[r])
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, r), width=1)
            
    def cancelar(self):
        if self.al_cancelar:
            self.al_cancelar()
            
    def actualizar(self):
        actual, nueva, conf = self.in_actual.text, self.in_nueva.text, self.in_conf.text
        if not actual:
            mostrar_aviso("Ingresa tu contraseña actual.", "error")
            self.in_actual.focus = True
            return
        if len(nueva) < 8 or not re.search(r"[A-Za-z]", nueva) or not re.search(r"\d", nueva):
            mostrar_aviso("La contraseña debe tener al menos 8 caracteres, con letras y números.", "error")
            self.in_nueva.focus = True
            return
        if nueva == actual:
            mostrar_aviso("La nueva contraseña debe ser distinta de la actual.", "error")
            self.in_nueva.focus = True
            return
        if nueva != conf:
            mostrar_aviso("Las contraseñas no coinciden.", "error")
            self.in_conf.focus = True
            return
        self.btn_actualizar.disabled = True
        self.btn_actualizar.text = "Actualizando..."

        def restaurar():
            self.btn_actualizar.disabled = False
            self.btn_actualizar.text = "Actualizar"

        def ok(_res):
            restaurar()
            for campo in (self.in_actual, self.in_nueva, self.in_conf):
                campo.text = ""
            mostrar_aviso("Contraseña actualizada")
            if self.al_actualizar:
                self.al_actualizar()

        def fallo(e):
            restaurar()
            mostrar_aviso(getattr(e, "mensaje", "No se pudo actualizar la contraseña."), "error")

        ejecutar_async(lambda: servicio_auth.cambiar_clave(actual, nueva), ok, fallo)
            
    def actualizar_tema(self, *args):
        self.lbl_sub.color = tema.texto_secundario
        self._redibujar_icono_candado(self.caja_icono)
        self.lbl_candado.color = tema.primario
        self.lbl_tit_card.color = tema.texto_principal
        for lbl in self.etiquetas_input:
            lbl.color = tema.texto_atenuado
        self.in_actual._al_cambiar_tema()
        self.in_nueva._al_cambiar_tema()
        self.in_conf._al_cambiar_tema()
        self.lbl_pautas.color = tema.texto_atenuado
        self._redibujar_btn_contorno(self.btn_cancelar)
        self.btn_cancelar.color = tema.texto_secundario
        self.btn_actualizar._actualizar_fondo()
