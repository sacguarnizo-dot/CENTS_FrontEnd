"""
CENTS - Selector de foto de perfil
Abre el explorador de archivos del sistema y guarda la imagen elegida como foto del usuario.
"""
import os
import sys
_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.logger import Logger
from estado_app import estado

LIMITE_BYTES = 5 * 1024 * 1024


def elegir_foto():
    """Pide una imagen PNG/JPG (máx. 5 MB) y la establece como foto de perfil."""
    ruta = ""
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        ruta = filedialog.askopenfilename(parent=raiz, title="Elegir foto de perfil", filetypes=[("Imágenes PNG o JPG", "*.png *.jpg *.jpeg")])
        if ruta and os.path.getsize(ruta) > LIMITE_BYTES:
            messagebox.showwarning("CENTS", "La imagen supera los 5 MB. Elige una más liviana.", parent=raiz)
            ruta = ""
        raiz.destroy()
    except Exception as e:
        Logger.warning(f"CENTS: no se pudo abrir el selector de fotos ({e})")
        return
    if ruta:
        estado.establecer_foto(ruta)


def elegir_comprobante():
    """Pide un comprobante (PNG, JPG o PDF) y devuelve su ruta ('' si se cancela)."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        ruta = filedialog.askopenfilename(parent=raiz, title="Adjuntar comprobante", filetypes=[("Comprobantes", "*.png *.jpg *.jpeg *.pdf")])
        raiz.destroy()
        return ruta or ""
    except Exception as e:
        Logger.warning(f"CENTS: no se pudo abrir el selector de archivos ({e})")
        return ""
