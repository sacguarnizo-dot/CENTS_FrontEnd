"""CENTS - Configuración de la conexión con el back. Define la variable de entorno CENTS_API_URL (p. ej. http://127.0.0.1:8000/api)."""
import os

API_URL = os.environ.get("CENTS_API_URL", "http://127.0.0.1:8000/api").rstrip("/")
TIMEOUT = float(os.environ.get("CENTS_API_TIMEOUT", "10"))


def usa_api():
    return bool(API_URL)
