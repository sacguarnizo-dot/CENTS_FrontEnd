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
    """Error al hablar con el back. `mensaje` está en español (sin exponer URLs)."""
    def __init__(self, mensaje, estado=None, es_error_red=False):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.estado = estado
        self.es_error_red = bool(es_error_red)


class ApiCliente:
    def __init__(self):
        self.token = None

    def solicitar(self, metodo, ruta, datos=None, cabeceras_extra=None):
        cuerpo = json.dumps(datos).encode("utf-8") if datos is not None else None
        cabeceras = {
            "Content-Type": "application/json",
            "ngrok-skip-browser-warning": "true",
        }
        if self.token:
            cabeceras["Authorization"] = f"Bearer {self.token}"
        if cabeceras_extra:
            cabeceras.update(cabeceras_extra)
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
                mensaje = "Correo o contraseña incorrectos." if e.code in (401, 403) else f"Error del servidor ({e.code})."
            raise ErrorServicio(str(mensaje), e.code, es_error_red=False)
        except TimeoutError:
            raise ErrorServicio("La conexión tardó demasiado. Verifica tu internet e intenta nuevamente.", es_error_red=True)
        except (urllib.error.URLError, OSError):
            raise ErrorServicio("Sin conexión a internet. Verifica tu red e intenta nuevamente.", es_error_red=True)
        except Exception:
            raise ErrorServicio("No se pudo completar la solicitud. Intenta nuevamente.", es_error_red=False)


api = ApiCliente()
