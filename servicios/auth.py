"""
CENTS - Autenticación
Requiere que el backend esté activo en CENTS_API_URL (por defecto https://maximize-resize-gossip.ngrok-free.dev/api).
Contrato esperado del back:
    POST /auth/login      {correo, clave}          -> {token, usuario:{...}}
    POST /auth/registro   {nombre, correo, clave}  -> {token, usuario:{...}}
    POST /auth/recuperar  {correo}                 -> 204
    GET  /auth/me                                  -> {usuario:{...}}
    PUT  /auth/clave      {actual, nueva}          -> {ok: true}
"""
from servicios.api_cliente import api


def iniciar_sesion(correo, clave):
    datos = api.solicitar("POST", "/auth/login", {"correo": correo, "clave": clave})
    api.token = datos.get("token")
    return datos


def registrar(nombre, correo, clave):
    datos = api.solicitar("POST", "/auth/registro", {"nombre": nombre, "correo": correo, "clave": clave})
    api.token = datos.get("token")
    return datos


def recuperar(correo):
    api.solicitar("POST", "/auth/recuperar", {"correo": correo})


def verificar_sesion(token):
    if not token:
        return None
    api.token = token
    return api.solicitar("GET", "/auth/me")


def cambiar_clave(actual, nueva):
    return api.solicitar("PUT", "/auth/clave", {"actual": actual, "nueva": nueva})


def cerrar_sesion():
    api.token = None
