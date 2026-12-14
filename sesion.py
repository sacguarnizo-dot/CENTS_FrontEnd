"""CENTS - Sesión guardada en el equipo (~/.cents/sesion.json): token y datos mínimos del usuario."""
import json
import os

RUTA = os.path.join(os.path.expanduser("~"), ".cents", "sesion.json")


def guardar(token, usuario=None):
    try:
        os.makedirs(os.path.dirname(RUTA), exist_ok=True)
        with open(RUTA, "w", encoding="utf-8") as f:
            json.dump({"token": token, "usuario": usuario or {}}, f)
    except OSError:
        pass


def cargar():
    """Devuelve {'token':..., 'usuario':{...}} o None si no hay sesión guardada."""
    try:
        with open(RUTA, "r", encoding="utf-8") as f:
            datos = json.load(f)
        return datos if datos.get("token") else None
    except (OSError, ValueError):
        return None


def limpiar():
    try:
        os.remove(RUTA)
    except OSError:
        pass
