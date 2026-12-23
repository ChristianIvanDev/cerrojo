"""Los datos de «Envíos Ceiba», una paquetería que no existe. Cada intento empieza con una base nueva."""

import sqlite3

ESQUEMA = """
CREATE TABLE usuarios (id INTEGER PRIMARY KEY, nombre TEXT, telefono TEXT, rol TEXT, saldo REAL);
CREATE TABLE envios (id INTEGER PRIMARY KEY, usuario_id INTEGER, destinatario TEXT, domicilio TEXT, estado TEXT);
CREATE TABLE turnos (id INTEGER PRIMARY KEY, hora TEXT, usuario_id INTEGER);
CREATE TABLE eventos (id INTEGER PRIMARY KEY, sucursal TEXT, detalle TEXT);
"""

USUARIOS = [
    (1, "Ana", "55 0000 0001", "cliente", 200.0),
    (2, "Beto", "55 0000 0002", "cliente", 200.0),
    (3, "Carla", "55 0000 0003", "admin", 0.0),
]
ENVIOS = [
    (1001, 1, "Rita Luna", "Calle Uno 10, Puerto Ceiba", "en camino"),
    (1002, 2, "Hugo Paz", "Calle Dos 20, Puerto Ceiba", "en camino"),
]
TURNOS = [(n, f"{8 + n}:00", None) for n in range(1, 9)]
EVENTOS = [(n, f"Sucursal {n % 7 + 1}", "Paquete recibido") for n in range(1, 2001)]


def crear_base() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.row_factory = sqlite3.Row
    db.executescript(ESQUEMA)
    db.executemany("INSERT INTO usuarios VALUES (?, ?, ?, ?, ?)", USUARIOS)
    db.executemany("INSERT INTO envios VALUES (?, ?, ?, ?, ?)", ENVIOS)
    db.executemany("INSERT INTO turnos VALUES (?, ?, ?)", TURNOS)
    db.executemany("INSERT INTO eventos VALUES (?, ?, ?)", EVENTOS)
    db.commit()
    return db
