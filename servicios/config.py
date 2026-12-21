"""CENTS - Configuración de la conexión con el back. Permite CENTS_API_URL o guardar la URL del servidor en móvil."""
import os

import sesion

_URL_POR_DEFECTO = "https://maximize-resize-gossip.ngrok-free.dev/api"
API_URL = os.environ.get("CENTS_API_URL", _URL_POR_DEFECTO).rstrip("/")
API_BASE_URL = API_URL
TIMEOUT = float(os.environ.get("CENTS_API_TIMEOUT", "10"))


def _normalizar_api_url(url):
    limpia = (url or "").strip().rstrip("/")
    if not limpia:
        return _URL_POR_DEFECTO
    if not limpia.startswith(("http://", "https://")):
        limpia = "https://" + limpia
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
    """Guarda la URL del backend (por ejemplo https://maximize-resize-gossip.ngrok-free.dev/api)."""
    global API_URL, API_BASE_URL
    normalizada = _normalizar_api_url(url)
    API_URL = normalizada
    API_BASE_URL = normalizada
    sesion.guardar_json("config_red.json", {"api_url": normalizada})
    return normalizada


def usa_api():
    return bool(obtener_api_url())
