"""Arma la API con los cerrojos que se pidan. Los que falten quedan abiertos a propósito."""

import secrets
from collections.abc import Iterable
from typing import Any

from fastapi import FastAPI, Request

from .datos import crear_base
from .red import Red
from .riesgos import RIESGOS
from .sesion import Sesion

MESES = {"enero": 31, "febrero": 28}


async def yo_mismo(yo: Any = Sesion) -> dict[str, Any]:
    return dict(yo)


async def reporte(mes: str, request: Request) -> dict[str, Any]:
    dias = MESES[mes]  # con un mes que no existe, truena
    return {"mes": mes, "dias": dias}


def crear_api(cerrojos: Iterable[str] = (), clave: bytes | None = None) -> FastAPI:
    puestos = set(cerrojos)
    if sobran := puestos - RIESGOS.keys():
        raise ValueError(f"No existe el cerrojo {', '.join(sorted(sobran))}")
    app = FastAPI(title="Envíos Ceiba", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.db = crear_base()
    app.state.red = Red()
    app.state.clave = clave or secrets.token_bytes(32)
    app.state.configuracion = {"base": "postgresql://ceiba:contrasena-de-mentira@10.0.0.9/envios"}
    for r in RIESGOS.values():
        version = r.cerrado if r.id in puestos else r.abierto
        if r.lugar == "sesion":
            app.state.leer_token = version
        elif r.lugar == "errores":
            app.add_exception_handler(Exception, version)
        else:
            app.add_api_route(r.ruta, version, methods=[r.metodo], response_model=None)
    app.add_api_route("/yo", yo_mismo, methods=["GET"], response_model=None)
    app.add_api_route("/reportes/{mes}", reporte, methods=["GET"], response_model=None)
    return app
