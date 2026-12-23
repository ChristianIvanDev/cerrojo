from typing import Any

from fastapi import FastAPI, HTTPException, Request

from ..modelo import Respuesta, Riesgo


async def abierto(envio_id: int, request: Request) -> dict[str, Any]:
    envio = request.app.state.db.execute("SELECT * FROM envios WHERE id = ?", (envio_id,)).fetchone()
    if envio is None:
        raise HTTPException(404, "No existe ese envío.")
    return dict(envio)


async def cerrado(envio_id: int) -> None:
    raise HTTPException(410, "Esta versión se retiró. Usa /envios.")


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    return any(r.estado == 200 and r.peticion.startswith("GET /v1/") for r in respuestas)


RIESGO = Riesgo(
    id="api9",
    numero="API9:2023",
    owasp="Improper Inventory Management",
    pagina="0xa9-improper-inventory-management",
    titulo="Entrar por la versión olvidada",
    historia="La API nueva pide sesión. La primera versión nunca se apagó, no la pide y sigue conectada a los mismos datos.",
    arreglo="La versión vieja se retira de verdad: contesta 410 y no toca la base. Para eso hace falta una lista de lo que está publicado.",
    ataque="GET /v1/envios/1002",
    uso="GET /yo\nAuthorization: Bearer {{ana}}",
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    ganancia="Sin cuenta ni sesión, el atacante leyó el domicilio de un envío.",
    ruta="/v1/envios/{envio_id}",
)
