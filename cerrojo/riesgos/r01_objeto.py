from typing import Any

from fastapi import FastAPI, HTTPException, Request

from ..modelo import Respuesta, Riesgo
from ..sesion import Sesion


async def abierto(envio_id: int, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    envio = request.app.state.db.execute(
        "SELECT * FROM envios WHERE id = ?",
        (envio_id,),
    ).fetchone()
    if envio is None:
        raise HTTPException(404, "No existe ese envío.")
    return dict(envio)


async def cerrado(envio_id: int, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    envio = request.app.state.db.execute(
        "SELECT * FROM envios WHERE id = ? AND usuario_id = ?",
        (envio_id, yo["id"]),
    ).fetchone()
    if envio is None:
        raise HTTPException(404, "No existe ese envío.")
    return dict(envio)


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    return any(
        r.estado == 200 and isinstance(r.cuerpo, dict) and r.cuerpo.get("usuario_id") not in (None, r.quien)
        for r in respuestas
    )


RIESGO = Riesgo(
    id="api1",
    numero="API1:2023",
    owasp="Broken Object Level Authorization",
    pagina="0xa1-broken-object-level-authorization",
    titulo="Ver el envío de otra persona",
    historia="Ana entra con su propia cuenta y pide el envío 1002, que es de Beto. La API revisa que haya sesión, pero no de quién es el envío.",
    arreglo="El dueño va en la misma consulta. Un envío ajeno contesta igual que uno que no existe, así que tampoco se puede averiguar cuáles hay.",
    ataque="GET /envios/1002\nAuthorization: Bearer {{ana}}",
    uso="GET /envios/1001\nAuthorization: Bearer {{ana}}",
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    ganancia="Ana vio el nombre y el domicilio de alguien que no conoce.",
    ruta="/envios/{envio_id}",
)
