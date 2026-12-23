from typing import Any

from fastapi import FastAPI, HTTPException, Request

from ..modelo import Respuesta, Riesgo
from ..sesion import Sesion


async def abierto(envio_id: int, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    db = request.app.state.db
    if not db.execute("UPDATE envios SET estado = 'cancelado' WHERE id = ?", (envio_id,)).rowcount:
        raise HTTPException(404, "No existe ese envío.")
    return {"id": envio_id, "estado": "cancelado"}


async def cerrado(envio_id: int, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    if yo["rol"] != "admin":
        raise HTTPException(403, "No tienes permiso.")
    db = request.app.state.db
    if not db.execute("UPDATE envios SET estado = 'cancelado' WHERE id = ?", (envio_id,)).rowcount:
        raise HTTPException(404, "No existe ese envío.")
    return {"id": envio_id, "estado": "cancelado"}


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    admins = {f["id"] for f in app.state.db.execute("SELECT id FROM usuarios WHERE rol = 'admin'")}
    return any(
        r.estado == 200 and r.peticion.startswith("POST /admin/") and r.quien not in admins
        for r in respuestas
    )


RIESGO = Riesgo(
    id="api5",
    numero="API5:2023",
    owasp="Broken Function Level Authorization",
    pagina="0xa5-broken-function-level-authorization",
    titulo="Usar los botones de la administradora",
    historia="La aplicación de Ana no enseña el botón de cancelar, pero la ruta existe y cualquiera puede llamarla. Esconder un botón no es poner un permiso.",
    arreglo="La API pregunta por el rol antes de hacer nada, sin importar qué enseñe la pantalla.",
    ataque="POST /admin/envios/1002/cancelar\nAuthorization: Bearer {{ana}}",
    uso="POST /admin/envios/1002/cancelar\nAuthorization: Bearer {{carla}}",
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    ganancia="Ana canceló el envío de Beto.",
    metodo="POST",
    ruta="/admin/envios/{envio_id}/cancelar",
)
