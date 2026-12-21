"""CENTS - Cliente HTTP mínimo (JSON + token Bearer) para hablar con el back."""
import json
import ssl
import urllib.error
import urllib.request

from servicios.config import TIMEOUT, obtener_api_url


def contexto_ssl():
    """Usa el bundle de certifi en Android/escritorio para evitar fallos SSL en HTTPS."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()


class ErrorServicio(Exception):
    """Error al hablar con el back. `mensaje` está en español (se traduce al mostrarlo)."""
    def __init__(self, mensaje, estado=None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.estado = estado


class ApiCliente:
    def __init__(self):
        self.token = None

    def solicitar(self, metodo, ruta, datos=None):
        cuerpo = json.dumps(datos).encode("utf-8") if datos is not None else None
        cabeceras = {
            "Content-Type": "application/json",
            "ngrok-skip-browser-warning": "true",
        }
        if self.token:
            cabeceras["Authorization"] = f"Bearer {self.token}"
        base_url = obtener_api_url()
        peticion = urllib.request.Request(base_url + ruta, data=cuerpo, method=metodo, headers=cabeceras)
        try:
            with urllib.request.urlopen(peticion, timeout=TIMEOUT, context=contexto_ssl()) as r:
                texto = r.read().decode("utf-8")
                return json.loads(texto) if texto else None
        except urllib.error.HTTPError as e:
            mensaje = None
            try:
                cuerpo_err = e.read().decode("utf-8", errors="ignore")
                if cuerpo_err:
                    data_err = json.loads(cuerpo_err)
                    if isinstance(data_err, dict):
                        mensaje = data_err.get("detail") or data_err.get("error") or data_err.get("message")
            except Exception:
                mensaje = None
            if not mensaje:
                mensaje = "Correo o contraseña incorrectos." if e.code in (401, 403) else f"Error {e.code}"
            raise ErrorServicio(str(mensaje), e.code)
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            motivo = getattr(e, "reason", e)
            tipo = type(motivo).__name__ if isinstance(motivo, BaseException) else type(e).__name__
            raise ErrorServicio(f"Error al conectar con {base_url + ruta} [{tipo}: {motivo}]")
        except Exception as e:
            raise ErrorServicio(f"Error inesperado con {base_url + ruta} [{type(e).__name__}: {e}]")


api = ApiCliente()
