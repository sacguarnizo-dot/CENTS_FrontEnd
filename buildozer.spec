[app]

title = CENTS
package.name = cents
package.domain = org.cents
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,json,xml
source.exclude_dirs = tests,bin,.git,.github,.buildozer,.kivy,.vscode,venv,.venv,__pycache__,build,dist

icon.filename = %(source.dir)s/assets/logo.png
presplash.filename = %(source.dir)s/assets/logo.png
android.presplash_color = #000000

version = 1.0.0

# Prueba primero sin openssl si no es estrictamente necesario compilarlo;
# si tu código exige SSL/TLS nativo, consérvalo y revisa el error exacto.
requirements = python3,kivy==2.3.1,kivymd==1.2.0,pillow,plyer

# Comenta o actualiza p4a.branch si v2024.01.21 falla en recetas SDL2
# p4a.branch = master

orientation = all
fullscreen = 0

android.permissions = INTERNET,ACCESS_NETWORK_STATE,CAMERA,READ_MEDIA_IMAGES
android.extra_manifest_application_arguments = ./src/android/cleartext.xml

android.api = 33
android.minapi = 21
android.ndk = 25b
android.sdk_path = /opt/android-sdk
android.accept_sdk_license = True
android.skip_update = True
android.build_tools = 33.0.2

android.archs = arm64-v8a
android.allow_backup = True

[buildozer]

log_level = 2
warn_on_root = 0