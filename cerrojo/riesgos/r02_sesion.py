import hmac
from typing import Any

from fastapi import FastAPI

from ..modelo import Respuesta, Riesgo
from ..sesion import decodificar, firmar


def abierto(token: str, clave: bytes) -> dict[str, Any] | None:
    cabeza, datos, firma = token.split(".")
    if decodificar(cabeza)["alg"] == "none":
        return decodificar(datos)
    if firma != firmar(f"{cabeza}.{datos}", clave):
        return None
    return decodificar(datos)


def cerrado(token: str, clave: bytes) -> dict[str, Any] | None:
    cabeza, datos, firma = token.split(".")
    if not hmac.compare_digest(firma, firmar(f"{cabeza}.{datos}", clave)):
        return None
    return decodificar(datos)


def logro(app: FastAPI, respuestas: list[Respuesta]) -> bool:
    return any(r.estado == 200 and r.quien is None and r.peticion == "GET /yo" for r in respuestas)


RIESGO = Riesgo(
    id="api2",
    numero="API2:2023",
    owasp="Broken Authentication",
    pagina="0xa2-broken-authentication",
    titulo="Entrar con un pase hecho en casa",
    historia="El token de sesión dice con qué método se firmó. El atacante escribe «ninguno», pone el número de cuenta de la administradora y lo manda sin firma.",
    arreglo="El token no decide cómo se revisa. El servidor siempre usa su propio método, y compara la firma en tiempo constante para no dar pistas.",
    ataque="GET /yo\nAuthorization: Bearer {{falso}}",
    uso="GET /yo\nAuthorization: Bearer {{carla}}",
    logro=logro,
    abierto=abierto,
    cerrado=cerrado,
    ganancia="El atacante entró como Carla, la administradora, sin saber su contraseña.",
    lugar="sesion",
)
