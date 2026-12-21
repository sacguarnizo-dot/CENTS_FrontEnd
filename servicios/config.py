"""CENTS - Configuración de la conexión con el back. Permite CENTS_API_URL o guardar la IP/URL del servidor en móvil."""
import os

import sesion

_URL_POR_DEFECTO = "http://127.0.0.1:8000/api"
API_URL = os.environ.get("CENTS_API_URL", _URL_POR_DEFECTO).rstrip("/")
TIMEOUT = float(os.environ.get("CENTS_API_TIMEOUT", "10"))


def _normalizar_api_url(url):
    limpia = (url or "").strip().rstrip("/")
    if not limpia:
        return _URL_POR_DEFECTO
    if not limpia.startswith(("http://", "https://")):
        limpia = "http://" + limpia
    if not limpia.endswith("/api"):
        limpia = limpia + "/api"
    return limpia


def obtener_api_url():
    """Devuelve la URL activa del backend: entorno > guardada en el dispositivo > defecto."""
    env_url = os.environ.get("CENTS_API_URL")
    if env_url:
        return env_url.strip().rstrip("/")
    guardada = sesion.cargar_json("config_red.json")
    if isinstance(guardada, dict) and guardada.get("api_url"):
        return str(guardada["api_url"]).strip().rstrip("/")
    return API_URL


def establecer_api_url(url):
    """Guarda la URL del backend (por ejemplo http://192.168.1.25:8000/api para móvil)."""
    global API_URL
    normalizada = _normalizar_api_url(url)
    API_URL = normalizada
    sesion.guardar_json("config_red.json", {"api_url": normalizada})
    return normalizada


def usa_api():
    return bool(obtener_api_url())
