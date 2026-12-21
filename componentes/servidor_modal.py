"""
CENTS - Modal para configurar y probar la URL del servidor backend (especialmente en móvil).
"""
import json
import urllib.request

from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView

from componentes.avisos import mostrar_aviso
from componentes.tarjetas import BotonPrimario, EntradaTexto
from responsivo import d, dpad
from servicios.api_cliente import contexto_ssl
from servicios.config import establecer_api_url, obtener_api_url
from servicios.tareas import ejecutar_async
from tema import tema


class ModalServidorAPI(ModalView):
    """Permite cambiar la dirección IP/URL del servidor backend desde escritorio o móvil."""

    def __init__(self, al_guardar=None, **kwargs):
        ancho = min(d(460), max(d(296), Window.width - d(28)))
        super().__init__(
            size_hint=(None, None),
            size=(ancho, d(330)),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs,
        )
        self._al_guardar = al_guardar
        self._construir_ui()

    def _construir_ui(self):
        tarjeta = BoxLayout(orientation="vertical", padding=dpad(20, 18, 20, 18), spacing=d(10))
        tarjeta.bind(pos=self._fondo, size=self._fondo)

        lbl_t = Label(
            text="[b]Conexión al servidor[/b]",
            markup=True,
            font_size="18sp",
            color=tema.texto_principal,
            size_hint_y=None,
            height=d(26),
            halign="left",
        )
        lbl_t.bind(size=lbl_t.setter("text_size"))
        tarjeta.add_widget(lbl_t)

        lbl_s = Label(
            text="Usa la URL HTTPS pública del túnel o el servidor de CENTS (ej. https://maximize-resize-gossip.ngrok-free.dev/api).",
            font_size="12sp",
            color=tema.texto_secundario,
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        lbl_s.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
        lbl_s.bind(texture_size=lambda w, ts: setattr(w, "height", max(d(34), ts[1] + d(4))))
        tarjeta.add_widget(lbl_s)

        lbl_url = Label(
            text="URL DEL BACKEND",
            font_size="11sp",
            bold=True,
            color=tema.texto_atenuado,
            size_hint_y=None,
            height=d(18),
            halign="left",
        )
        lbl_url.bind(size=lbl_url.setter("text_size"))
        tarjeta.add_widget(lbl_url)

        self.in_url = EntradaTexto(text=obtener_api_url(), hint_text="https://maximize-resize-gossip.ngrok-free.dev/api")
        tarjeta.add_widget(self.in_url)

        self.lbl_estado = Label(
            text="",
            font_size="12sp",
            color=tema.texto_secundario,
            size_hint_y=None,
            height=d(22),
            halign="left",
            shorten=True,
            shorten_from="right",
        )
        self.lbl_estado.bind(size=self.lbl_estado.setter("text_size"))
        tarjeta.add_widget(self.lbl_estado)

        fila_btn = BoxLayout(orientation="horizontal", spacing=d(10), size_hint_y=None, height=d(44))
        self.btn_probar = Button(
            text="Probar",
            font_size="13sp",
            bold=True,
            color=tema.primario,
            background_color=[0, 0, 0, 0],
            size_hint_x=0.35,
        )
        self.btn_probar.bind(pos=self._contorno, size=self._contorno)
        self.btn_probar.bind(on_release=lambda *a: self._probar())
        self._contorno(self.btn_probar)
        fila_btn.add_widget(self.btn_probar)

        btn_cancel = Button(
            text="Cancelar",
            font_size="13sp",
            bold=True,
            color=tema.texto_secundario,
            background_color=[0, 0, 0, 0],
            size_hint_x=0.30,
        )
        btn_cancel.bind(pos=self._contorno, size=self._contorno)
        btn_cancel.bind(on_release=lambda *a: self.dismiss())
        self._contorno(btn_cancel)
        fila_btn.add_widget(btn_cancel)

        btn_guardar = BotonPrimario(text="Guardar", size_hint_x=0.35)
        btn_guardar.bind(on_release=lambda *a: self._guardar())
        fila_btn.add_widget(btn_guardar)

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

    def _probar(self):
        cruda = self.in_url.text.strip()
        if not cruda:
            self.lbl_estado.color = tema.peligro
            self.lbl_estado.text = "Ingresa una URL válida."
            return
        if not cruda.startswith(("http://", "https://")):
            cruda = "https://" + cruda
        raiz = cruda.rstrip("/")
        if raiz.endswith("/api"):
            raiz = raiz[:-4]
        self.btn_probar.disabled = True
        self.lbl_estado.color = tema.texto_secundario
        self.lbl_estado.text = "Probando conexión..."

        def verificar():
            req = urllib.request.Request(
                raiz + "/",
                method="GET",
                headers={"ngrok-skip-browser-warning": "true"},
            )
            with urllib.request.urlopen(req, timeout=5, context=contexto_ssl()) as resp:
                data = json.loads(resp.read().decode("utf-8") or "{}")
                return data.get("estado") or "Servidor activo"

        def ok(msg):
            self.btn_probar.disabled = False
            self.lbl_estado.color = tema.exito
            self.lbl_estado.text = f"Conectado: {msg}"

        def fallo(e):
            self.btn_probar.disabled = False
            self.lbl_estado.color = tema.peligro
            self.lbl_estado.text = f"Error: {type(e).__name__}: {e}"

        ejecutar_async(verificar, ok, fallo)

    def _guardar(self):
        url = establecer_api_url(self.in_url.text)
        mostrar_aviso(f"Servidor actualizado: {url}")
        self.dismiss()
        if self._al_guardar:
            self._al_guardar(url)
