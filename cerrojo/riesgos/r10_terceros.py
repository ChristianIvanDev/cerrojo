from typing import Annotated, Any, Literal

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError

from ..datos import USUARIOS
from ..modelo import Respuesta, Riesgo
from ..sesion import Sesion

FLETERA = "https://fletera.ejemplo/precio?servicio="


class Pago(BaseModel):
    servicio: Literal["normal", "expres"]


async def abierto(pago: Pago, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    datos = request.app.state.red.abrir(FLETERA + pago.servicio).cuerpo
    precio = datos["precio"]
    return cobrar(request, yo, precio)


class Precio(BaseModel):
    precio: Annotated[float, Field(gt=0, le=5000, strict=True)]


async def cerrado(pago: Pago, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    datos = request.app.state.red.abrir(FLETERA + pago.servicio).cuerpo
    try:
        precio = Precio.model_validate(datos).precio
    except ValidationError:
        raise HTTPException(502, "La fletera contestó algo que no tiene sentido.") from None
    return cobrar(request, yo, precio)


def cobrar(request: Request, yo: Any, precio: float) -> dict[str, Any]:
    pagado = request.app.state.db.execute(
        "UPDATE usuarios SET saldo = saldo - ? WHERE id = ? AND saldo >= ?",
        (precio, yo["id"], precio),
    )
    if not pagado.rowcount:
        raise HTTPException(402, "No te alcanza el saldo.")
    return {"pagado": precio, "saldo": yo["saldo"] - precio}


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    antes = {u[0]: u[4] for u in USUARIOS}
    return any(f["saldo"] > antes[f["id"]] for f in app.state.db.execute("SELECT * FROM usuarios"))


RIESGO = Riesgo(
    id="api10",
    numero="API10:2023",
    owasp="Unsafe Consumption of APIs",
    pagina="0xaa-unsafe-consumption-of-apis",
    titulo="Creerle todo al proveedor",
    historia="El precio lo da la fletera, y a la fletera la atacaron: el servicio exprés cuesta -$500. La API lo resta del saldo sin preguntar.",
    arreglo="Lo que llega de otro servicio se valida igual que lo que manda un usuario. Un precio que no tiene sentido detiene el cobro.",
    ataque='POST /pagos\nAuthorization: Bearer {{ana}}\n\n{"servicio": "expres"}',
    uso='POST /pagos\nAuthorization: Bearer {{ana}}\n\n{"servicio": "normal"}',
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    apoyo=(Precio,),
    ganancia="A Ana le pagaron $500 por mandar un paquete.",
    metodo="POST",
    ruta="/pagos",
)
