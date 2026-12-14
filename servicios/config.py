"""CENTS - Configuración de la conexión con el back. Define la variable de entorno CENTS_API_URL (p. ej. http://localhost:3000/api)."""
import os

API_URL = os.environ.get("CENTS_API_URL", "").rstrip("/")
TIMEOUT = float(os.environ.get("CENTS_API_TIMEOUT", "10"))


def usa_api():
    return bool(API_URL)
