"""
CENTS - Selector de foto de perfil y comprobantes (escritorio y móvil)
En escritorio usa el explorador nativo; en móvil (Android/iOS) muestra un selector
con Cámara, Galería nativa, Documento/Archivo y explorador integrado en Kivy.
"""
import os
import shutil
import sys
import time

_dir_raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _dir_raiz not in sys.path:
    sys.path.insert(0, _dir_raiz)

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.logger import Logger
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.scrollview import ScrollView
from kivy.utils import platform
from PIL import Image as PilImage, ImageOps

import sesion
from componentes.avisos import mostrar_aviso
from componentes.tarjetas import BotonPrimario
from estado_app import estado
from iconos import con_icono
from responsivo import d, dpad
from tema import tema

LIMITE_BYTES = 5 * 1024 * 1024
_REQ_CAMARA = 9101
_REQ_GALERIA = 9102
_REQ_DOCUMENTO = 9103
_CALLBACKS_ANDROID = {}
_ACTIVITY_ENLAZADA = False


def es_movil():
    return platform in ("android", "ios")


def _carpeta_destino(subcarpeta):
    base = sesion.carpeta_datos()
    carpeta = os.path.join(base, subcarpeta)
    os.makedirs(carpeta, exist_ok=True)
    return carpeta


def _pedir_permisos_android(incluir_camara=False, al_terminar=None):
    if platform != "android":
        if al_terminar:
            al_terminar(True)
        return
    try:
        from android.permissions import Permission, check_permission, request_permissions

        nombres = ["READ_MEDIA_IMAGES", "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE"]
        if incluir_camara:
            nombres.insert(0, "CAMERA")
        faltantes = []
        for nombre in nombres:
            perm = getattr(Permission, nombre, None)
            if perm is not None and not check_permission(perm):
                faltantes.append(perm)
        if not faltantes:
            if al_terminar:
                al_terminar(True)
            return

        def _al_responder(perms, grants):
            ok = True
            if incluir_camara:
                cam_perm = getattr(Permission, "CAMERA", None)
                if cam_perm is not None:
                    ok = check_permission(cam_perm)
            if al_terminar:
                Clock.schedule_once(lambda _dt, res=ok: al_terminar(res), 0)

        request_permissions(faltantes, _al_responder)
    except Exception as e:
        Logger.warning(f"CENTS: no se pudieron solicitar permisos de Android ({e})")
        if al_terminar:
            al_terminar(True)


def _rutas_rapidas_movil():
    candidatas = []
    if platform == "android":
        try:
            from android.storage import primary_external_storage_path
            base = primary_external_storage_path()
        except Exception:
            base = "/storage/emulated/0"
        for nombre, sub in (("Cámara", os.path.join("DCIM", "Camera")), ("Galería", "DCIM"), ("Imágenes", "Pictures"), ("Descargas", "Download")):
            ruta = os.path.join(base, sub)
            if os.path.isdir(ruta):
                candidatas.append((nombre, ruta))
    app = App.get_running_app()
    if app is not None and getattr(app, "user_data_dir", None) and os.path.isdir(app.user_data_dir):
        candidatas.append(("App", app.user_data_dir))
    for nombre, sub in (("Imágenes", "Pictures"), ("Descargas", "Downloads"), ("Inicio", "")):
        ruta = os.path.join(os.path.expanduser("~"), sub) if sub else os.path.expanduser("~")
        if os.path.isdir(ruta) and all(r != ruta for _, r in candidatas):
            candidatas.append((nombre, ruta))
    return candidatas or [("Inicio", os.getcwd())]


def _asegurar_listener_android():
    global _ACTIVITY_ENLAZADA
    if _ACTIVITY_ENLAZADA or platform != "android":
        return
    try:
        from android import activity

        def _en_resultado(request_code, result_code, intent):
            handler = _CALLBACKS_ANDROID.pop(request_code, None)
            if handler is None:
                return
            Clock.schedule_once(lambda _dt, h=handler, rc=result_code, it=intent: h(rc, it), 0)

        activity.bind(on_activity_result=_en_resultado)
        _ACTIVITY_ENLAZADA = True
    except Exception as e:
        Logger.warning(f"CENTS: no se pudo enlazar on_activity_result ({e})")


def _extension_desde_mime(mime, fallback=".jpg"):
    mime = (mime or "").lower()
    if "pdf" in mime:
        return ".pdf"
    if "png" in mime:
        return ".png"
    if "webp" in mime:
        return ".webp"
    if "jpeg" in mime or "jpg" in mime:
        return ".jpg"
    return fallback


def _copiar_uri_android(uri, subcarpeta="fotos", prefijo="archivo", ext_defecto=".jpg"):
    """Copia el contenido de una URI content:// de Android a un archivo local persistente."""
    if uri is None:
        return ""
    from jnius import autoclass

    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    Channels = autoclass("java.nio.channels.Channels")
    ByteBuffer = autoclass("java.nio.ByteBuffer")
    FileOutputStream = autoclass("java.io.FileOutputStream")

    resolver = PythonActivity.mActivity.getContentResolver()
    ext = _extension_desde_mime(resolver.getType(uri), fallback=ext_defecto)
    destino = os.path.join(_carpeta_destino(subcarpeta), f"{prefijo}_{int(time.time() * 1000)}{ext}")

    in_stream = resolver.openInputStream(uri)
    if in_stream is None:
        return ""
    in_chan = None
    out_stream = None
    out_chan = None
    try:
        in_chan = Channels.newChannel(in_stream)
        out_stream = FileOutputStream(destino)
        out_chan = out_stream.getChannel()
        buf = ByteBuffer.allocate(65536)
        while in_chan.read(buf) != -1:
            buf.flip()
            while buf.hasRemaining():
                out_chan.write(buf)
            buf.clear()
    finally:
        for obj in (out_chan, out_stream, in_chan, in_stream):
            if obj is not None:
                try:
                    obj.close()
                except Exception:
                    pass
    return destino if os.path.isfile(destino) and os.path.getsize(destino) > 0 else ""


def _normalizar_imagen_local(ruta_origen, subcarpeta="fotos", prefijo="foto"):
    """Corrige orientación EXIF, ajusta tamaño excesivo y guarda una copia segura en la app."""
    if not ruta_origen or not os.path.isfile(ruta_origen):
        return ""
    destino = os.path.join(_carpeta_destino(subcarpeta), f"{prefijo}_{int(time.time() * 1000)}.jpg")
    with PilImage.open(ruta_origen) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        elif img.mode == "RGBA":
            fondo = PilImage.new("RGB", img.size, (255, 255, 255))
            fondo.paste(img, mask=img.split()[3])
            img = fondo
        max_lado = 1600
        if max(img.size) > max_lado:
            img.thumbnail((max_lado, max_lado))
        img.save(destino, format="JPEG", quality=90, optimize=True)
    return destino


def _tomar_foto_android(al_elegir, subcarpeta="fotos"):
    """Abre la cámara nativa en Android usando MediaStore URI (sin FileUriExposedException)."""
    _asegurar_listener_android()
    try:
        from jnius import autoclass, cast

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        MediaStore = autoclass("android.provider.MediaStore")
        MediaStoreImages = autoclass("android.provider.MediaStore$Images$Media")
        ContentValues = autoclass("android.content.ContentValues")
        Activity = autoclass("android.app.Activity")

        actividad = PythonActivity.mActivity
        resolver = actividad.getContentResolver()
        valores = ContentValues()
        valores.put("title", f"CENTS_{int(time.time())}")
        valores.put("mime_type", "image/jpeg")
        output_uri = resolver.insert(MediaStoreImages.EXTERNAL_CONTENT_URI, valores)

        intent = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
        if output_uri is not None:
            intent.putExtra(MediaStore.EXTRA_OUTPUT, cast("android.os.Parcelable", output_uri))
            intent.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION)

        def _resultado(result_code, data):
            if result_code != Activity.RESULT_OK:
                if output_uri is not None:
                    try:
                        resolver.delete(output_uri, None, None)
                    except Exception:
                        pass
                return
            ruta = ""
            if output_uri is not None:
                try:
                    ruta = _copiar_uri_android(output_uri, subcarpeta=subcarpeta, prefijo="camara", ext_defecto=".jpg")
                except Exception as exc:
                    Logger.warning(f"CENTS: error leyendo foto de cámara MediaStore ({exc})")
            if not ruta and data is not None:
                try:
                    extras = data.getExtras()
                    bmp = extras.get("data") if extras is not None else None
                    if bmp is not None:
                        ByteArrayOutputStream = autoclass("java.io.ByteArrayOutputStream")
                        CompressFormat = autoclass("android.graphics.Bitmap$CompressFormat")
                        baos = ByteArrayOutputStream()
                        bmp.compress(CompressFormat.JPEG, 92, baos)
                        raw = bytes(baos.toByteArray())
                        ruta = os.path.join(_carpeta_destino(subcarpeta), f"camara_{int(time.time() * 1000)}.jpg")
                        with open(ruta, "wb") as f:
                            f.write(raw)
                except Exception as exc:
                    Logger.warning(f"CENTS: error leyendo miniatura de cámara ({exc})")
            if ruta:
                al_elegir(ruta)
            else:
                mostrar_aviso("No se pudo obtener la fotografía de la cámara.", "error")

        _CALLBACKS_ANDROID[_REQ_CAMARA] = _resultado
        actividad.startActivityForResult(intent, _REQ_CAMARA)
        return True
    except Exception as e:
        Logger.warning(f"CENTS: fallback a plyer.camera ({e})")
        return _tomar_foto_plyer(al_elegir, subcarpeta=subcarpeta)


def _tomar_foto_plyer(al_elegir, subcarpeta="fotos"):
    try:
        from plyer import camera

        destino = os.path.join(_carpeta_destino(subcarpeta), f"camara_{int(time.time() * 1000)}.jpg")

        def _listo(ruta):
            if ruta and os.path.isfile(ruta):
                Clock.schedule_once(lambda _dt, r=ruta: al_elegir(r), 0)
            return False

        camera.take_picture(filename=destino, on_complete=_listo)
        return True
    except Exception as e:
        Logger.warning(f"CENTS: plyer.camera no disponible ({e})")
        mostrar_aviso("No se pudo abrir la cámara en este dispositivo.", "error")
        return False


def _elegir_galeria_android(al_elegir, subcarpeta="fotos"):
    """Abre la galería nativa de Android y copia la imagen seleccionada a almacenamiento local."""
    _asegurar_listener_android()
    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        MediaStoreImages = autoclass("android.provider.MediaStore$Images$Media")
        Activity = autoclass("android.app.Activity")

        intent = Intent(Intent.ACTION_PICK, MediaStoreImages.EXTERNAL_CONTENT_URI)
        intent.setType("image/*")
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

        def _resultado(result_code, data):
            if result_code != Activity.RESULT_OK or data is None:
                return
            uri = data.getData()
            try:
                ruta = _copiar_uri_android(uri, subcarpeta=subcarpeta, prefijo="galeria", ext_defecto=".jpg")
                if ruta:
                    al_elegir(ruta)
                else:
                    mostrar_aviso("No se pudo leer la imagen de la galería.", "error")
            except Exception as exc:
                Logger.warning(f"CENTS: error importando desde galería ({exc})")
                mostrar_aviso("No se pudo abrir la imagen seleccionada.", "error")

        _CALLBACKS_ANDROID[_REQ_GALERIA] = _resultado
        PythonActivity.mActivity.startActivityForResult(intent, _REQ_GALERIA)
        return True
    except Exception as e:
        Logger.warning(f"CENTS: error abriendo galería nativa ({e})")
        return False


def _elegir_documento_android(al_elegir, subcarpeta="comprobantes"):
    """Abre el selector nativo de documentos/imágenes/PDFs en Android."""
    _asegurar_listener_android()
    try:
        from jnius import autoclass

        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Activity = autoclass("android.app.Activity")

        intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
        intent.addCategory(Intent.CATEGORY_OPENABLE)
        intent.setType("*/*")
        intent.putExtra(Intent.EXTRA_MIME_TYPES, ["image/png", "image/jpeg", "application/pdf"])
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)

        def _resultado(result_code, data):
            if result_code != Activity.RESULT_OK or data is None:
                return
            uri = data.getData()
            try:
                ruta = _copiar_uri_android(uri, subcarpeta=subcarpeta, prefijo="comp", ext_defecto=".pdf")
                if ruta:
                    al_elegir(ruta)
                else:
                    mostrar_aviso("No se pudo leer el archivo seleccionado.", "error")
            except Exception as exc:
                Logger.warning(f"CENTS: error importando documento ({exc})")
                mostrar_aviso("No se pudo abrir el archivo seleccionado.", "error")

        _CALLBACKS_ANDROID[_REQ_DOCUMENTO] = _resultado
        PythonActivity.mActivity.startActivityForResult(intent, _REQ_DOCUMENTO)
        return True
    except Exception as e:
        Logger.warning(f"CENTS: error abriendo selector de documentos ({e})")
        return False


class ModalSelectorArchivo(ModalView):
    """Selector de archivos dentro de Kivy para respaldo en móvil y escritorio."""

    def __init__(self, titulo, filtros, al_elegir, **kwargs):
        ancho = min(d(640), max(d(300), Window.width - d(28)))
        alto = min(d(560), max(d(360), Window.height - d(36)))
        super().__init__(
            size_hint=(None, None),
            size=(ancho, alto),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            **kwargs,
        )
        self._al_elegir = al_elegir
        self._rutas = _rutas_rapidas_movil()

        tarjeta = BoxLayout(orientation="vertical", padding=dpad(18, 16, 18, 16), spacing=d(10))
        tarjeta.bind(pos=self._fondo, size=self._fondo)

        lbl_t = Label(
            text=f"[b]{titulo}[/b]",
            markup=True,
            font_size="18sp",
            color=tema.texto_principal,
            size_hint_y=None,
            height=d(28),
            halign="left",
        )
        lbl_t.bind(size=lbl_t.setter("text_size"))
        tarjeta.add_widget(lbl_t)

        scroll_rutas = ScrollView(size_hint_y=None, height=d(38), do_scroll_x=True, do_scroll_y=False, bar_width=d(2))
        barra_rutas = BoxLayout(orientation="horizontal", spacing=d(8), size_hint=(None, 1))
        barra_rutas.bind(minimum_width=barra_rutas.setter("width"))
        for etiqueta, ruta_dir in self._rutas:
            b = Button(
                text=etiqueta,
                font_size="12sp",
                bold=True,
                color=tema.primario,
                background_color=[0, 0, 0, 0],
                size_hint=(None, 1),
            )
            b.texture_update()
            b.width = max(d(74), b.texture_size[0] + d(20))
            b.bind(pos=self._contorno, size=self._contorno)
            b.bind(on_release=lambda _w, r=ruta_dir: self._cambiar_carpeta(r))
            self._contorno(b)
            barra_rutas.add_widget(b)
        scroll_rutas.add_widget(barra_rutas)
        tarjeta.add_widget(scroll_rutas)

        self.selector = FileChooserIconView(path=self._rutas[0][1], filters=list(filtros), dirselect=False)
        self.selector.bind(on_submit=lambda *a: self._confirmar())
        tarjeta.add_widget(self.selector)

        fila_btn = BoxLayout(orientation="horizontal", spacing=d(12), size_hint_y=None, height=d(44))
        btn_cancelar = Button(
            text="Cancelar",
            font_size="14sp",
            bold=True,
            color=tema.texto_secundario,
            background_color=[0, 0, 0, 0],
        )
        btn_cancelar.bind(pos=self._contorno, size=self._contorno)
        btn_cancelar.bind(on_release=lambda *a: self.dismiss())
        self._contorno(btn_cancelar)
        fila_btn.add_widget(btn_cancelar)

        btn_elegir = BotonPrimario(text="Seleccionar")
        btn_elegir.bind(on_release=lambda *a: self._confirmar())
        fila_btn.add_widget(btn_elegir)
        tarjeta.add_widget(fila_btn)

        self.add_widget(tarjeta)

    def _cambiar_carpeta(self, ruta_dir):
        try:
            self.selector.path = ruta_dir
        except Exception:
            mostrar_aviso("No se pudo abrir esa carpeta.", "error")

    def _fondo(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(16)])

    def _contorno(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, d(8)), width=1)

    def _confirmar(self):
        sel = self.selector.selection
        if not sel or not os.path.isfile(sel[0]):
            mostrar_aviso("Selecciona un archivo primero.", "error")
            return
        ruta = sel[0]
        self.dismiss()
        if self._al_elegir:
            self._al_elegir(ruta)


class ModalOrigenArchivo(ModalView):
    """Menú móvil para elegir origen de imagen o comprobante (Cámara, Galería, Archivos)."""

    def __init__(self, titulo, subtitulo, incluir_documento, al_elegir, **kwargs):
        ancho = min(d(420), max(d(296), Window.width - d(32)))
        super().__init__(
            size_hint=(None, None),
            size=(ancho, d(360 if incluir_documento else 310)),
            auto_dismiss=True,
            background_color=[0, 0, 0, 0.55],
            background="",
            **kwargs,
        )
        self._al_elegir = al_elegir
        self._incluir_doc = incluir_documento

        tarjeta = BoxLayout(
            orientation="vertical",
            padding=dpad(20, 20, 20, 16),
            spacing=d(10),
            size_hint=(1, None),
        )
        tarjeta.bind(minimum_height=self._ajustar_alto_modal)
        tarjeta.bind(pos=self._fondo, size=self._fondo)

        encabezado = BoxLayout(orientation="vertical", spacing=d(4), size_hint_y=None)
        encabezado.bind(minimum_height=encabezado.setter("height"))

        lbl_t = Label(
            text=f"[b]{titulo}[/b]",
            markup=True,
            font_size="17sp",
            color=tema.texto_principal,
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        lbl_t.bind(
            width=lambda w, v: setattr(w, "text_size", (max(1, v), None)),
            texture_size=lambda w, ts: setattr(w, "height", max(d(24), ts[1] + d(2))),
        )
        lbl_s = Label(
            text=subtitulo,
            font_size="12sp",
            color=tema.texto_secundario,
            size_hint_y=None,
            halign="left",
            valign="top",
        )
        lbl_s.bind(
            width=lambda w, v: setattr(w, "text_size", (max(1, v), None)),
            texture_size=lambda w, ts: setattr(w, "height", max(d(18), ts[1] + d(2))),
        )
        encabezado.add_widget(lbl_t)
        encabezado.add_widget(lbl_s)
        tarjeta.add_widget(encabezado)

        btn_cam = BotonPrimario(text=con_icono("Tomar foto con cámara", "camera-outline"), markup=True, size_hint_y=None, height=d(44))
        btn_cam.bind(on_release=lambda *a: self._ejecutar("camara"))
        tarjeta.add_widget(btn_cam)

        btn_gal = self._boton_secundario(con_icono("Elegir de galería", "image-outline"), lambda: self._ejecutar("galeria"))
        tarjeta.add_widget(btn_gal)

        if incluir_documento:
            btn_doc = self._boton_secundario(con_icono("Elegir archivo o PDF", "file-document-outline"), lambda: self._ejecutar("documento"))
            tarjeta.add_widget(btn_doc)

        btn_exp = self._boton_secundario(con_icono("Explorar carpetas locales", "folder-outline"), lambda: self._ejecutar("explorador"))
        tarjeta.add_widget(btn_exp)

        btn_cancel = Button(
            text="Cancelar",
            font_size="13sp",
            bold=True,
            color=tema.texto_atenuado,
            background_normal="",
            background_down="",
            background_color=[0, 0, 0, 0],
            size_hint_y=None,
            height=d(36),
        )
        btn_cancel.bind(on_release=lambda *a: self.dismiss())
        tarjeta.add_widget(btn_cancel)
        self.add_widget(tarjeta)

    def _ajustar_alto_modal(self, tarjeta, alto_min):
        alto_max = max(d(260), Window.height - d(48))
        alto_final = min(alto_max, max(d(260), alto_min))
        tarjeta.height = alto_final
        self.height = alto_final

    def _boton_secundario(self, texto, cb):
        b = Button(text=texto, markup=True, font_size="13sp", bold=True, color=tema.primario, background_color=[0, 0, 0, 0], size_hint_y=None, height=d(42))
        b.bind(pos=self._contorno, size=self._contorno)
        b.bind(on_release=lambda *a: cb())
        self._contorno(b)
        return b

    def _fondo(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.fondo_tarjeta)
            RoundedRectangle(pos=w.pos, size=w.size, radius=[d(16)])

    def _contorno(self, w, *args):
        w.canvas.before.clear()
        with w.canvas.before:
            Color(*tema.borde)
            Line(rounded_rectangle=(w.x, w.y, w.width, w.height, d(8)), width=1)

    def _ejecutar(self, modo):
        self.dismiss()
        if self._al_elegir:
            Clock.schedule_once(lambda _dt, m=modo: self._al_elegir(m), 0.05)


def _elegir_con_plyer(titulo, filtros, al_elegir, subcarpeta="fotos"):
    try:
        from plyer import filechooser
    except Exception:
        return False

    def _al_seleccionar(seleccion):
        if not seleccion:
            return
        ruta = seleccion[0]
        if str(ruta).startswith("content://") and platform == "android":
            try:
                from jnius import autoclass
                Uri = autoclass("android.net.Uri")
                ruta = _copiar_uri_android(Uri.parse(str(ruta)), subcarpeta=subcarpeta)
            except Exception as exc:
                Logger.warning(f"CENTS: no se pudo resolver URI plyer ({exc})")
                ruta = ""
        if ruta:
            Clock.schedule_once(lambda _dt, r=ruta: al_elegir(r), 0)

    try:
        filechooser.open_file(title=titulo, filters=filtros, on_selection=_al_seleccionar)
        return True
    except Exception as e:
        Logger.warning(f"CENTS: plyer filechooser no disponible ({e})")
        return False


def _elegir_con_tkinter(titulo, desc_tipo, extensiones):
    if es_movil():
        return None
    raiz = None
    try:
        import tkinter as tk
        from tkinter import filedialog
        raiz = tk.Tk()
        raiz.withdraw()
        raiz.attributes("-topmost", True)
        ruta = filedialog.askopenfilename(parent=raiz, title=titulo, filetypes=[(desc_tipo, extensiones)])
        return ruta or ""
    except Exception as e:
        Logger.warning(f"CENTS: no se pudo usar tkinter ({e})")
        return None
    finally:
        if raiz is not None:
            try:
                raiz.destroy()
            except Exception:
                pass


def _aplicar_foto_valida(ruta, al_elegir=None):
    if not ruta:
        return
    try:
        if not os.path.isfile(ruta):
            mostrar_aviso("No se encontró la imagen seleccionada.", "error")
            return
        if os.path.getsize(ruta) > LIMITE_BYTES:
            mostrar_aviso("La imagen supera los 5 MB. Elige una más liviana.", "error")
            return
        with PilImage.open(ruta) as img:
            img.verify()
        ruta_final = _normalizar_imagen_local(ruta, subcarpeta="fotos", prefijo="perfil") or ruta
    except Exception:
        mostrar_aviso("La imagen seleccionada no es válida o está dañada.", "error")
        return
    estado.establecer_foto(ruta_final)
    mostrar_aviso("Foto de perfil actualizada")
    if al_elegir:
        al_elegir(ruta_final)


def _copiar_comprobante_local(ruta):
    if not ruta or not os.path.isfile(ruta):
        return ""
    if os.path.getsize(ruta) > LIMITE_BYTES:
        mostrar_aviso("El comprobante supera los 5 MB.", "error")
        return ""
    ext = os.path.splitext(ruta)[1].lower()
    if ext in (".png", ".jpg", ".jpeg", ".webp"):
        try:
            return _normalizar_imagen_local(ruta, subcarpeta="comprobantes", prefijo="comp")
        except Exception:
            return ""
    destino = os.path.join(_carpeta_destino("comprobantes"), f"comp_{int(time.time() * 1000)}{ext or '.pdf'}")
    try:
        if os.path.abspath(ruta) != os.path.abspath(destino):
            shutil.copy2(ruta, destino)
        return destino
    except OSError:
        return ruta


def elegir_foto(al_elegir=None):
    """Pide una imagen PNG/JPG (máx. 5 MB) desde cámara, galería o archivo y la guarda como foto de perfil."""
    ruta_tk = _elegir_con_tkinter("Elegir foto de perfil", "Imágenes PNG o JPG", "*.png *.jpg *.jpeg")
    if ruta_tk is not None:
        _aplicar_foto_valida(ruta_tk, al_elegir=al_elegir)
        return ruta_tk

    def _procesar_modo(modo):
        if modo == "camara":
            def _despues_perm(ok):
                if not ok:
                    mostrar_aviso("Permiso de cámara denegado.", "error")
                    return
                _tomar_foto_android(lambda r: _aplicar_foto_valida(r, al_elegir), subcarpeta="fotos")

            _pedir_permisos_android(incluir_camara=True, al_terminar=_despues_perm)
            return

        if modo == "galeria":
            def _despues_perm(_ok):
                if platform == "android" and _elegir_galeria_android(lambda r: _aplicar_foto_valida(r, al_elegir), subcarpeta="fotos"):
                    return
                if _elegir_con_plyer("Elegir foto de perfil", [("Imágenes PNG o JPG", "*.png", "*.jpg", "*.jpeg")], lambda r: _aplicar_foto_valida(r, al_elegir), subcarpeta="fotos"):
                    return
                ModalSelectorArchivo("Elegir foto de perfil", ["*.png", "*.jpg", "*.jpeg"], lambda r: _aplicar_foto_valida(r, al_elegir)).open()

            _pedir_permisos_android(incluir_camara=False, al_terminar=_despues_perm)
            return

        def _despues_perm_exp(_ok):
            ModalSelectorArchivo("Elegir foto de perfil", ["*.png", "*.jpg", "*.jpeg"], lambda r: _aplicar_foto_valida(r, al_elegir)).open()

        _pedir_permisos_android(incluir_camara=False, al_terminar=_despues_perm_exp)

    ModalOrigenArchivo(
        "Cambiar foto de perfil",
        "Elige si quieres usar la cámara o tu galería.",
        incluir_documento=False,
        al_elegir=_procesar_modo,
    ).open()
    return ""


def elegir_comprobante(al_elegir=None):
    """Pide un comprobante (cámara, galería, PDF o explorador) y devuelve o envía su ruta local."""
    ruta_tk = _elegir_con_tkinter("Adjuntar comprobante", "Comprobantes", "*.png *.jpg *.jpeg *.pdf")
    if ruta_tk is not None:
        copia = _copiar_comprobante_local(ruta_tk) if ruta_tk else ""
        if copia and al_elegir:
            al_elegir(copia)
        return copia

    def _entregar(r):
        copia = _copiar_comprobante_local(r)
        if copia and al_elegir:
            al_elegir(copia)

    def _procesar_modo(modo):
        if modo == "camara":
            def _despues_perm(ok):
                if not ok:
                    mostrar_aviso("Permiso de cámara denegado.", "error")
                    return
                _tomar_foto_android(_entregar, subcarpeta="comprobantes")

            _pedir_permisos_android(incluir_camara=True, al_terminar=_despues_perm)
            return

        if modo == "galeria":
            def _despues_perm(_ok):
                if platform == "android" and _elegir_galeria_android(_entregar, subcarpeta="comprobantes"):
                    return
                if _elegir_con_plyer("Adjuntar imagen", [("Imágenes PNG o JPG", "*.png", "*.jpg", "*.jpeg")], _entregar, subcarpeta="comprobantes"):
                    return
                ModalSelectorArchivo("Adjuntar comprobante", ["*.png", "*.jpg", "*.jpeg", "*.pdf"], _entregar).open()

            _pedir_permisos_android(incluir_camara=False, al_terminar=_despues_perm)
            return

        if modo == "documento":
            def _despues_perm(_ok):
                if platform == "android" and _elegir_documento_android(_entregar, subcarpeta="comprobantes"):
                    return
                if _elegir_con_plyer("Adjuntar comprobante", [("Comprobantes", "*.png", "*.jpg", "*.jpeg", "*.pdf")], _entregar, subcarpeta="comprobantes"):
                    return
                ModalSelectorArchivo("Adjuntar comprobante", ["*.png", "*.jpg", "*.jpeg", "*.pdf"], _entregar).open()

            _pedir_permisos_android(incluir_camara=False, al_terminar=_despues_perm)
            return

        def _despues_perm_exp(_ok):
            ModalSelectorArchivo("Adjuntar comprobante", ["*.png", "*.jpg", "*.jpeg", "*.pdf"], _entregar).open()

        _pedir_permisos_android(incluir_camara=False, al_terminar=_despues_perm_exp)

    ModalOrigenArchivo(
        "Adjuntar comprobante",
        "Toma una foto o selecciona una imagen o PDF.",
        incluir_documento=True,
        al_elegir=_procesar_modo,
    ).open()
    return ""
