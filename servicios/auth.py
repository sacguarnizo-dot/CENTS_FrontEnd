"""
CENTS - Autenticación
Sin CENTS_API_URL funciona en modo demostración (acepta cualquier dato válido). Con la URL definida llama al back.
Contrato esperado del back (ajústalo a tu API):
    POST /auth/login      {correo, clave}          -> {token, usuario:{...}}
    POST /auth/registro   {nombre, correo, clave}  -> {token, usuario:{...}}
    POST /auth/recuperar  {correo}                 -> 204 (envía el correo con el enlace)
"""
import time

from servicios.config import usa_api
from servicios.api_cliente import api


def iniciar_sesion(correo, clave):
    if usa_api():
        datos = api.solicitar("POST", "/auth/login", {"correo": correo, "clave": clave})
        api.token = datos.get("token")
        return datos
    time.sleep(0.6)
    return {"token": "token-demo", "usuario": {"correo": correo}}


def registrar(nombre, correo, clave):
    if usa_api():
        datos = api.solicitar("POST", "/auth/registro", {"nombre": nombre, "correo": correo, "clave": clave})
        api.token = datos.get("token")
        return datos
    time.sleep(0.6)
    return {"token": "token-demo", "usuario": {"nombre": nombre, "correo": correo}}


def recuperar(correo):
    if usa_api():
        api.solicitar("POST", "/auth/recuperar", {"correo": correo})
        return
    time.sleep(0.5)


def cerrar_sesion():
    api.token = None
