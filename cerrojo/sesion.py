"""Quién hace la petición. El token es un JWT con HMAC-SHA256, escrito aquí para que se vea completo."""

import base64
import binascii
import hashlib
import hmac
import json
import sqlite3
import time
from typing import Any

from fastapi import Depends, HTTPException, Request


def codificar(datos: dict[str, Any]) -> str:
    return base64.urlsafe_b64encode(json.dumps(datos, separators=(",", ":")).encode()).decode().rstrip("=")


def decodificar(texto: str) -> dict[str, Any]:
    datos = json.loads(base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4)))
    if not isinstance(datos, dict):
        raise ValueError("no es un objeto")
    return datos


def firmar(texto: str, clave: bytes) -> str:
    return base64.urlsafe_b64encode(hmac.digest(clave, texto.encode(), hashlib.sha256)).decode().rstrip("=")


def crear_token(usuario_id: int, clave: bytes, dura: int = 3600) -> str:
    cuerpo = f"{codificar({'alg': 'HS256', 'typ': 'JWT'})}.{codificar({'sub': usuario_id, 'exp': int(time.time()) + dura})}"
    return f"{cuerpo}.{firmar(cuerpo, clave)}"


def token_falso(usuario_id: int) -> str:
    """El que arma un atacante: dice que no lleva firma, y no la lleva."""
    return f"{codificar({'alg': 'none', 'typ': 'JWT'})}.{codificar({'sub': usuario_id, 'exp': int(time.time()) + 3600})}."


async def sesion(request: Request) -> sqlite3.Row:
    """El usuario dueño del token, o un 401."""
    estado = request.app.state
    token = request.headers.get("authorization", "").removeprefix("Bearer ")
    try:
        datos = estado.leer_token(token, estado.clave)
        vigente = datos is not None and type(datos["sub"]) is int and datos["exp"] > time.time()
        fila = (
            estado.db.execute("SELECT * FROM usuarios WHERE id = ?", (datos["sub"],)).fetchone()
            if vigente
            else None
        )
    except (ValueError, KeyError, TypeError, OverflowError, RecursionError, binascii.Error):
        fila = None
    if fila is None:
        raise HTTPException(401, "Inicia sesión.")
    return fila  # type: ignore[no-any-return]


Sesion = Depends(sesion)
