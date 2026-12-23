import logging
import secrets
import traceback

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..modelo import Respuesta, Riesgo

registro = logging.getLogger("cerrojo")


async def abierto(request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(
        {
            "error": repr(error),
            "traza": traceback.format_exception(error)[-2:],
            "configuracion": request.app.state.configuracion,
        },
        status_code=500,
    )


async def cerrado(request: Request, error: Exception) -> JSONResponse:
    folio = secrets.token_hex(4)
    registro.error("Falla %s en %s", folio, request.url.path, exc_info=error)
    return JSONResponse(
        {"error": "Algo falló de nuestro lado.", "folio": folio},
        status_code=500,
    )


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    secretos = [str(v) for v in app.state.configuracion.values()]
    return any(s in str(r.cuerpo) for r in respuestas for s in [*secretos, "Traceback", 'File "'])


RIESGO = Riesgo(
    id="api8",
    numero="API8:2023",
    owasp="Security Misconfiguration",
    pagina="0xa8-security-misconfiguration",
    titulo="Hacerla fallar para que hable",
    historia="El modo de depuración se quedó encendido. Basta un mes que no existe para que la API falle y conteste con su código y sus contraseñas.",
    arreglo="Afuera sale un folio y nada más. El detalle completo queda en el registro del servidor, donde se busca con ese folio.",
    ataque="GET /reportes/trece",
    uso="GET /reportes/enero",
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    ganancia="El atacante leyó la contraseña de la base de datos en un mensaje de error.",
    lugar="errores",
)
