"""
CENTS - Almacén local SQLite (offline-first)
Guarda localmente colecciones (gastos, ingresos, presupuestos, inversiones, categorías),
configuración/preferencias del usuario y la cola de salida (outbox) de cambios pendientes
con ID local, timestamp ISO y estado de sincronización.
"""
import json
import os
import sqlite3
import threading
import uuid
from datetime import datetime, timezone

import sesion


def _ahora_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AlmacenLocal:
    def __init__(self, ruta_db=None):
        self._ruta_db = ruta_db
        self._lock = threading.RLock()
        self._conn = None

    @property
    def ruta_db(self):
        return self._ruta_db or os.path.join(sesion.carpeta_datos(), "cents_local.db")

    def _conectar(self):
        if self._conn is not None:
            return self._conn
        ruta = self.ruta_db
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        conn = sqlite3.connect(ruta, check_same_thread=False, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS colecciones (
                nombre TEXT PRIMARY KEY,
                datos_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS configuracion (
                clave TEXT PRIMARY KEY,
                valor_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS outbox (
                id_local INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id TEXT UNIQUE NOT NULL,
                operacion TEXT NOT NULL,
                entidad TEXT NOT NULL,
                entidad_id TEXT,
                payload_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                estado TEXT NOT NULL DEFAULT 'pendiente',
                intentos INTEGER NOT NULL DEFAULT 0,
                ultimo_error TEXT NOT NULL DEFAULT ''
            );

            CREATE INDEX IF NOT EXISTS idx_outbox_estado
                ON outbox (estado, id_local);
            """
        )
        conn.commit()
        self._conn = conn
        return conn

    def cerrar(self):
        with self._lock:
            if self._conn is not None:
                try:
                    self._conn.close()
                except Exception:
                    pass
                self._conn = None

    # ------------------------------------------------------------ colecciones
    def guardar_coleccion(self, nombre, datos):
        ahora = _ahora_iso()
        serializado = json.dumps(list(datos) if isinstance(datos, (list, tuple)) else datos, ensure_ascii=False)
        with self._lock:
            conn = self._conectar()
            conn.execute(
                """
                INSERT INTO colecciones (nombre, datos_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(nombre) DO UPDATE SET
                    datos_json = excluded.datos_json,
                    updated_at = excluded.updated_at
                """,
                (nombre, serializado, ahora),
            )
            conn.commit()

    def cargar_coleccion(self, nombre, defecto=None):
        with self._lock:
            conn = self._conectar()
            fila = conn.execute(
                "SELECT datos_json FROM colecciones WHERE nombre = ?",
                (nombre,),
            ).fetchone()
            if not fila:
                return defecto
            try:
                return json.loads(fila["datos_json"])
            except ValueError:
                return defecto

    def cargar_todas_colecciones(self):
        with self._lock:
            conn = self._conectar()
            filas = conn.execute("SELECT nombre, datos_json FROM colecciones").fetchall()
            salida = {}
            for fila in filas:
                try:
                    salida[fila["nombre"]] = json.loads(fila["datos_json"])
                except ValueError:
                    continue
            return salida

    # ---------------------------------------------------------- configuracion
    def guardar_config(self, clave, valor):
        ahora = _ahora_iso()
        serializado = json.dumps(valor, ensure_ascii=False)
        with self._lock:
            conn = self._conectar()
            conn.execute(
                """
                INSERT INTO configuracion (clave, valor_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(clave) DO UPDATE SET
                    valor_json = excluded.valor_json,
                    updated_at = excluded.updated_at
                """,
                (clave, serializado, ahora),
            )
            conn.commit()

    def cargar_config(self, clave, defecto=None):
        with self._lock:
            conn = self._conectar()
            fila = conn.execute(
                "SELECT valor_json FROM configuracion WHERE clave = ?",
                (clave,),
            ).fetchone()
            if not fila:
                return defecto
            try:
                return json.loads(fila["valor_json"])
            except ValueError:
                return defecto

    # ----------------------------------------------------------------- outbox
    @staticmethod
    def _entidad_de_operacion(operacion):
        op = str(operacion or "")
        if "gasto" in op:
            return "gastos"
        if "ingreso" in op:
            return "ingresos"
        if "inversion_fija" in op:
            return "inversiones_renta_fija"
        if "inversion_variable" in op:
            return "inversiones_renta_variable"
        if "presupuesto" in op or "limite" in op:
            return "presupuestos"
        if "categoria" in op:
            return "categorias"
        if "perfil" in op:
            return "perfil"
        return "general"

    def encolar_operacion(self, operacion, payload, entidad_id=None, client_id=None):
        datos = dict(payload or {})
        cid = client_id or str(uuid.uuid4())
        entidad = self._entidad_de_operacion(operacion)
        if entidad_id is None:
            entidad_id = datos.get("id") or datos.get("categoria") or datos.get("nombre")
        ahora = _ahora_iso()
        with self._lock:
            conn = self._conectar()
            cur = conn.execute(
                """
                INSERT INTO outbox (client_id, operacion, entidad, entidad_id, payload_json, created_at, estado)
                VALUES (?, ?, ?, ?, ?, ?, 'pendiente')
                """,
                (cid, operacion, entidad, None if entidad_id is None else str(entidad_id), json.dumps(datos, ensure_ascii=False), ahora),
            )
            conn.commit()
            return {
                "id_local": cur.lastrowid,
                "client_id": cid,
                "operacion": operacion,
                "entidad": entidad,
                "entidad_id": None if entidad_id is None else str(entidad_id),
                "payload": datos,
                "created_at": ahora,
                "estado": "pendiente",
                "intentos": 0,
                "ultimo_error": "",
            }

    def obtener_pendientes(self, limite=100):
        with self._lock:
            conn = self._conectar()
            filas = conn.execute(
                """
                SELECT id_local, client_id, operacion, entidad, entidad_id, payload_json,
                       created_at, estado, intentos, ultimo_error
                FROM outbox
                WHERE estado IN ('pendiente', 'error')
                ORDER BY id_local ASC
                LIMIT ?
                """,
                (limite,),
            ).fetchall()
            salida = []
            for f in filas:
                try:
                    payload = json.loads(f["payload_json"])
                except ValueError:
                    payload = {}
                salida.append({
                    "id_local": f["id_local"],
                    "client_id": f["client_id"],
                    "operacion": f["operacion"],
                    "entidad": f["entidad"],
                    "entidad_id": f["entidad_id"],
                    "payload": payload,
                    "created_at": f["created_at"],
                    "estado": f["estado"],
                    "intentos": f["intentos"],
                    "ultimo_error": f["ultimo_error"],
                })
            return salida

    def entidades_pendientes(self):
        with self._lock:
            conn = self._conectar()
            filas = conn.execute(
                "SELECT DISTINCT entidad FROM outbox WHERE estado IN ('pendiente', 'sincronizando', 'error')"
            ).fetchall()
            return {f["entidad"] for f in filas}

    def contar_pendientes(self):
        with self._lock:
            conn = self._conectar()
            fila = conn.execute(
                "SELECT COUNT(*) AS total FROM outbox WHERE estado IN ('pendiente', 'sincronizando', 'error')"
            ).fetchone()
            return int(fila["total"]) if fila else 0

    def marcar_estado(self, id_local, estado, ultimo_error="", incrementar_intento=False):
        with self._lock:
            conn = self._conectar()
            if incrementar_intento:
                conn.execute(
                    """
                    UPDATE outbox
                    SET estado = ?, intentos = intentos + 1, ultimo_error = ?
                    WHERE id_local = ?
                    """,
                    (estado, str(ultimo_error or ""), int(id_local)),
                )
            else:
                conn.execute(
                    "UPDATE outbox SET estado = ?, ultimo_error = ? WHERE id_local = ?",
                    (estado, str(ultimo_error or ""), int(id_local)),
                )
            conn.commit()

    def limpiar_sincronizados(self):
        with self._lock:
            conn = self._conectar()
            conn.execute("DELETE FROM outbox WHERE estado = 'sincronizado'")
            conn.commit()

    def limpiar_datos_usuario(self):
        """Limpia caché financiera y cola pendiente al cerrar sesión explícitamente."""
        with self._lock:
            conn = self._conectar()
            conn.execute("DELETE FROM colecciones")
            conn.execute("DELETE FROM outbox")
            conn.commit()


almacen = AlmacenLocal()
