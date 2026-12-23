from typing import Annotated, Any

from fastapi import FastAPI, Query, Request

from ..modelo import Respuesta, Riesgo

TOPE = 50
Limite = Annotated[int, Query(ge=1, le=TOPE)]


async def abierto(request: Request, limite: int = 20) -> list[dict[str, Any]]:
    filas = request.app.state.db.execute("SELECT * FROM eventos ORDER BY id LIMIT ?", (limite,))
    return [dict(f) for f in filas]


async def cerrado(request: Request, limite: Limite = 20) -> list[dict[str, Any]]:
    filas = request.app.state.db.execute("SELECT * FROM eventos ORDER BY id LIMIT ?", (limite,))
    return [dict(f) for f in filas]


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    return any(r.estado == 200 and isinstance(r.cuerpo, list) and len(r.cuerpo) > TOPE for r in respuestas)


RIESGO = Riesgo(
    id="api4",
    numero="API4:2023",
    owasp="Unrestricted Resource Consumption",
    pagina="0xa4-unrestricted-resource-consumption",
    titulo="Pedir la tabla completa",
    historia="La lista de movimientos deja elegir cuántos traer, sin máximo. Una sola petición barata le cuesta al servidor leer y mandar la tabla entera.",
    arreglo="Hay un mínimo y un máximo. El mínimo también importa: en SQLite un límite de -1 significa «sin límite».",
    ataque="GET /eventos?limite=1000000",
    uso="GET /eventos?limite=20",
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    apoyo=(f"Limite = Annotated[int, Query(ge=1, le={TOPE})]",),
    ganancia="Con una petición, el atacante hizo trabajar al servidor por miles. Repetida, lo tira.",
    ruta="/eventos",
)
