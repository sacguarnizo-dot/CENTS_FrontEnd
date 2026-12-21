import os
import sys
import traceback

directorio_base = os.path.dirname(os.path.abspath(__file__))
if directorio_base not in sys.path:
    sys.path.insert(0, directorio_base)

def _guardar_log_error(texto):
    rutas = [
        os.path.join(directorio_base, "cents_crash.txt"),
        "/sdcard/Download/cents_crash.txt",
    ]
    for ruta in rutas:
        try:
            with open(ruta, "w", encoding="utf-8") as f:
                f.write(texto)
        except Exception:
            pass

def _mostrar_error_en_pantalla(texto):
    from kivy.app import App
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.textinput import TextInput

    class ErrorApp(App):
        def build(self):
            sv = ScrollView()
            box = TextInput(
                text=texto,
                readonly=True,
                font_size="12sp",
                size_hint_y=None,
                height=2400,
            )
            sv.add_widget(box)
            return sv

    ErrorApp().run()

if __name__ == "__main__":
    try:
        from principal import AplicacionCents
        AplicacionCents().run()
    except Exception:
        detalle = traceback.format_exc()
        _guardar_log_error(detalle)
        try:
            _mostrar_error_en_pantalla(detalle)
        except Exception:
            pass