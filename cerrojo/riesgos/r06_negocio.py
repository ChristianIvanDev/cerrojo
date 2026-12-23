from typing import Any

from fastapi import FastAPI, HTTPException, Request

from ..modelo import Respuesta, Riesgo
from ..sesion import Sesion

MAXIMO = 2


async def abierto(turno_id: int, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    apartado = request.app.state.db.execute(
        "UPDATE turnos SET usuario_id = ? WHERE id = ? AND usuario_id IS NULL",
        (yo["id"], turno_id),
    )
    if not apartado.rowcount:
        raise HTTPException(409, "Ese turno no se puede apartar.")
    return {"turno": turno_id, "de": yo["nombre"]}


async def cerrado(turno_id: int, request: Request, yo: Any = Sesion) -> dict[str, Any]:
    apartado = request.app.state.db.execute(
        """UPDATE turnos SET usuario_id = ? WHERE id = ? AND usuario_id IS NULL
        AND (SELECT COUNT(*) FROM turnos WHERE usuario_id = ?) < ?""",
        (yo["id"], turno_id, yo["id"], MAXIMO),
    )
    if not apartado.rowcount:
        raise HTTPException(409, "Ese turno no se puede apartar.")
    return {"turno": turno_id, "de": yo["nombre"]}


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    cuentas = app.state.db.execute(
        "SELECT COUNT(*) FROM turnos WHERE usuario_id IS NOT NULL GROUP BY usuario_id"
    )
    return any(n > MAXIMO for (n,) in cuentas)


RIESGO = Riesgo(
    id="api6",
    numero="API6:2023",
    owasp="Unrestricted Access to Sensitive Business Flows",
    pagina="0xa6-unrestricted-access-to-sensitive-business-flows",
    titulo="Acaparar todos los turnos",
    historia="Cada petición es correcta: hay sesión y el turno está libre. El problema es que Ana manda ocho seguidas y deja a los demás sin lugar.",
    arreglo="La regla del negocio, dos turnos por persona, vive en la misma operación que aparta. Si se contara antes, varias peticiones a la vez se colarían.",
    ataque="\n###\n".join(
        f"POST /turnos/{n}/apartar\nAuthorization: Bearer {{{{ana}}}}" for n in range(1, 9)
    ),
    uso="POST /turnos/1/apartar\nAuthorization: Bearer {{ana}}\n###\nPOST /turnos/2/apartar\nAuthorization: Bearer {{ana}}",
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    ganancia="Ana se quedó con los ocho turnos del día.",
    metodo="POST",
    ruta="/turnos/{turno_id}/apartar",
)
