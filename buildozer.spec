[app]

# Título visible en el celular
title = CENTS

# Identificador único del paquete Android
package.name = cents
package.domain = org.cents

# Carpeta donde está main.py del frontend
source.dir = .

# Extensiones incluidas en el APK (código, imágenes, fuentes e iconos)
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,json

# Carpetas que NO deben empaquetarse en el APK
source.exclude_dirs = tests,bin,.git,.github,.buildozer,.kivy,.vscode,venv,.venv,__pycache__,build,dist

# Logotipo e imagen de carga (splash) del APK
icon.filename = %(source.dir)s/assets/logo.png
presplash.filename = %(source.dir)s/assets/logo.png
android.presplash_color = #000000

# Versión de la aplicación
version = 1.0.0

# Librerías usadas por CENTS_FrontEnd
requirements = python3,kivy==2.3.1,kivymd==1.2.0,pillow,plyer,android,openssl

# Rama de python-for-android con parches actualizados de compilación
p4a.branch = develop

# Orientación recomendada para el panel de CENTS (puede cambiarse a all si se desea rotar)
orientation = landscape

# 0 muestra la barra de estado de Android
fullscreen = 0

# Permisos para conectarse al backend, leer galería/imágenes y guardar PDFs
android.permissions = INTERNET,ACCESS_NETWORK_STATE,READ_MEDIA_IMAGES,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE

# Configuración estable de Android SDK / NDK para Buildozer
android.api = 33
android.minapi = 21
android.ndk = 25b
android.sdk_path = /opt/android-sdk
android.accept_sdk_license = True
android.skip_update = False

# Arquitecturas móviles (64 bits y 32 bits)
android.archs = arm64-v8a, armeabi-v7a

# Respaldo de datos locales de la app
android.allow_backup = True

[buildozer]

log_level = 2
warn_on_root = 0
