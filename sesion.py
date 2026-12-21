"""CENTS - Sesión y preferencias locales en almacenamiento seguro (escritorio y Android)."""
import json
import os


def carpeta_datos():
    """Devuelve una carpeta con permisos de escritura tanto en escritorio como en Android."""
    if "ANDROID_ARGUMENT" in os.environ or os.environ.get("KIVY_PLATFORM") == "android":
        try:
            from kivy.app import App
            app = App.get_running_app()
            if app is not None and getattr(app, "user_data_dir", None):
                os.makedirs(app.user_data_dir, exist_ok=True)
                return app.user_data_dir
        except Exception:
            pass
        priv = os.environ.get("ANDROID_PRIVATE")
        if priv:
            ruta = os.path.join(priv, "cents_datos")
            os.makedirs(ruta, exist_ok=True)
            return ruta
    ruta = os.path.join(os.path.expanduser("~"), ".cents")
    os.makedirs(ruta, exist_ok=True)
    return ruta


def _ruta_archivo(nombre):
    return os.path.join(carpeta_datos(), nombre)


RUTA = os.path.join(os.path.expanduser("~"), ".cents", "sesion.json")


def guardar_json(nombre, datos):
    try:
        ruta = _ruta_archivo(nombre)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False)
        return True
    except OSError:
        return False


def cargar_json(nombre, defecto=None):
    try:
        ruta = _ruta_archivo(nombre)
        with open(ruta, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def guardar(token, usuario=None):
    guardar_json("sesion.json", {"token": token, "usuario": usuario or {}})


def cargar():
    """Devuelve {'token':..., 'usuario':{...}} o None si no hay sesión guardada."""
    datos = cargar_json("sesion.json")
    if isinstance(datos, dict) and datos.get("token"):
        return datos
    return None


def limpiar():
    for ruta in (_ruta_archivo("sesion.json"), RUTA):
        try:
            if os.path.isfile(ruta):
                os.remove(ruta)
        except OSError:
            pass
