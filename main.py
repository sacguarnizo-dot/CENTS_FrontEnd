"""
CENTS - Punto de entrada principal para escritorio y APK Android.
Conecta `principal.AplicacionCents` (`MDApp` con pantallas y servicios) y protege `build()`
para registrar `crash.log` en `self.user_data_dir` y mostrar el traceback en pantalla si falla.
"""
import os
import sys
import traceback
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

_ES_ANDROID = "ANDROID_ARGUMENT" in os.environ
if not _ES_ANDROID and "KIVY_HOME" not in os.environ:
    os.environ["KIVY_HOME"] = str(BASE_DIR / ".kivy")

try:
    import certifi
    os.environ.setdefault("SSL_CERT_FILE", certifi.where())
except Exception:
    pass

from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivymd.app import MDApp

try:
    from principal import AplicacionCents as _BaseApp
    _ERROR_IMPORT = None
except Exception:
    _BaseApp = MDApp
    _ERROR_IMPORT = traceback.format_exc()


class AplicacionCents(_BaseApp):
    """Conecta la interfaz real de CENTS (`principal.AplicacionCents`) con captura de errores en `build()`."""

    def _mostrar_error_build(self, detalle):
        from kivy.core.window import Window

        try:
            ruta_log = Path(self.user_data_dir) / "crash.log"
            ruta_log.parent.mkdir(parents=True, exist_ok=True)
            ruta_log.write_text(detalle, encoding="utf-8")
        except Exception:
            pass

        Window.clearcolor = (0.08, 0.09, 0.12, 1)
        scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        lbl = Label(
            text=detalle,
            font_size="12sp",
            color=(1, 1, 1, 1),
            size_hint_y=None,
            halign="left",
            valign="top",
            padding=(16, 16),
        )
        lbl.bind(width=lambda w, v: setattr(w, "text_size", (max(100, v - 32), None)))
        lbl.bind(texture_size=lambda w, ts: setattr(w, "height", max(ts[1] + 32, 200)))
        scroll.add_widget(lbl)
        return scroll

    def build(self):
        if _ERROR_IMPORT:
            return self._mostrar_error_build(_ERROR_IMPORT)
        try:
            return super().build()
        except Exception:
            return self._mostrar_error_build(traceback.format_exc())


if __name__ == "__main__":
    AplicacionCents().run()
