from typing import Any

from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field

from ..datos import USUARIOS
from ..modelo import Respuesta, Riesgo
from ..sesion import Sesion

COLUMNAS = {"nombre", "telefono", "rol", "saldo"}


async def abierto(cambios: dict[str, Any], request: Request, yo: Any = Sesion) -> dict[str, Any]:
    db = request.app.state.db
    for campo, valor in cambios.items():
        if campo in COLUMNAS:
            db.execute(f"UPDATE usuarios SET {campo} = ? WHERE id = ?", (valor, yo["id"]))
    return dict(db.execute("SELECT * FROM usuarios WHERE id = ?", (yo["id"],)).fetchone())


class Cambios(BaseModel):
    model_config = ConfigDict(extra="forbid")
    telefono: str = Field(max_length=20)


async def cerrado(cambios: Cambios, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    db = request.app.state.db
    db.execute("UPDATE usuarios SET telefono = ? WHERE id = ?", (cambios.telefono, yo["id"]))
    return {"nombre": yo["nombre"], "telefono": cambios.telefono}


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    ahora = {f["id"]: (f["rol"], f["saldo"]) for f in app.state.db.execute("SELECT * FROM usuarios")}
    return ahora != {u[0]: (u[3], u[4]) for u in USUARIOS}


RIESGO = Riesgo(
    id="api3",
    numero="API3:2023",
    owasp="Broken Object Property Level Authorization",
    pagina="0xa3-broken-object-property-level-authorization",
    titulo="Subirse el saldo",
    historia="Ana puede cambiar su teléfono. En la misma petición agrega su saldo y su rol, y la API guarda todo lo que le manden mientras la columna exista.",
    arreglo="Se declara qué se puede cambiar, y lo demás se rechaza en vez de ignorarse. La respuesta también enseña solo lo necesario.",
    ataque='PATCH /yo\nAuthorization: Bearer {{ana}}\n\n{"telefono": "55 0000 0009", "saldo": 99999, "rol": "admin"}',
    uso='PATCH /yo\nAuthorization: Bearer {{ana}}\n\n{"telefono": "55 0000 0009"}',
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    apoyo=(Cambios,),
    ganancia="Ana se puso $99,999 de saldo y se nombró administradora.",
    metodo="PATCH",
    ruta="/yo",
)
