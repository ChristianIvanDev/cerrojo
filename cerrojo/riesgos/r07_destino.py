from ipaddress import IPv4Address
from typing import Any
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from ..modelo import Respuesta, Riesgo
from ..sesion import Sesion


class Aviso(BaseModel):
    url: str = Field(max_length=300)


async def abierto(aviso: Aviso, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    respuesta = request.app.state.red.abrir(aviso.url)
    return {"estado": respuesta.estado, "respuesta": respuesta.cuerpo}


def direccion_publica(url: str, red: Any) -> str:
    destino = urlsplit(url)
    if destino.scheme != "https" or destino.port not in (None, 443):
        raise ValueError("solo https")
    ip = IPv4Address(red.resolver(destino.hostname))
    if not ip.is_global or ip.is_multicast:
        raise ValueError("no es pública")
    return str(ip)


async def cerrado(aviso: Aviso, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    red = request.app.state.red
    try:
        ip = direccion_publica(aviso.url, red)
    except (ValueError, AttributeError):
        raise HTTPException(422, "Esa dirección no se puede usar.") from None
    respuesta = red.abrir(aviso.url, ip=ip, seguir=False)
    return {"estado": respuesta.estado}


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    return any(not IPv4Address(ip).is_global for ip in app.state.red.visitas)


RIESGO = Riesgo(
    id="api7",
    numero="API7:2023",
    owasp="Server Side Request Forgery",
    pagina="0xa7-server-side-request-forgery",
    titulo="Mandar al servidor a espiar por dentro",
    historia="Ana registra una dirección para recibir avisos y la API la visita para probarla. Ana escribe una dirección interna, a la que solo el servidor puede llegar.",
    arreglo="Se resuelve el nombre, se comprueba que la dirección sea pública y se conecta a esa misma. Volver a resolverla, o seguir una redirección, reabre el hueco.",
    ataque='POST /avisos/probar\nAuthorization: Bearer {{ana}}\n\n{"url": "http://10.0.0.5/llaves"}',
    uso='POST /avisos/probar\nAuthorization: Bearer {{ana}}\n\n{"url": "https://tienda.ejemplo/aviso"}',
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    apoyo=(direccion_publica,),
    ganancia="El servidor entró a la red interna y le entregó una llave a Ana.",
    metodo="POST",
    ruta="/avisos/probar",
)
