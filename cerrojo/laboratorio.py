"""Lanza peticiones contra la API sin abrir un puerto. Lo usan las pruebas, la terminal y la página."""

import difflib
import inspect
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any
from urllib.parse import unquote

from fastapi import FastAPI

from .api import crear_api
from .datos import USUARIOS
from .modelo import Respuesta, Riesgo
from .riesgos import RIESGOS
from .riesgos.r02_sesion import cerrado as leer_token_seguro
from .sesion import crear_token, token_falso

MAX_PETICIONES = 20
METODOS = {"GET", "POST", "PUT", "PATCH", "DELETE"}


class ErrorDeFormato(ValueError):
    """La petición no está bien escrita. El mensaje se le enseña a la persona."""


@dataclass(frozen=True)
class Peticion:
    metodo: str
    ruta: str
    encabezados: dict[str, str]
    cuerpo: str


def leer_http(texto: str, variables: dict[str, str]) -> list[Peticion]:
    """Lee el formato de los archivos .http: línea de petición, encabezados, renglón vacío y cuerpo."""
    bloques = [b.strip() for b in re.split(r"^###.*$", texto.replace("\r\n", "\n"), flags=re.M)]
    bloques = [b for b in bloques if b]
    if not bloques:
        raise ErrorDeFormato("Escribe una petición, por ejemplo: GET /yo")
    if len(bloques) > MAX_PETICIONES:
        raise ErrorDeFormato(f"Son demasiadas peticiones: el máximo es {MAX_PETICIONES}.")
    peticiones = []
    for bloque in bloques:
        cabeza, _, cuerpo = bloque.partition("\n\n")
        primera, *lineas = cabeza.split("\n")
        partes = primera.split()
        if len(partes) != 2 or partes[0].upper() not in METODOS or not partes[1].startswith("/"):
            raise ErrorDeFormato(
                f"No entiendo «{primera[:60]}». Escribe el método y la ruta, por ejemplo: GET /yo"
            )
        encabezados = {}
        for linea in lineas:
            nombre, dos_puntos, valor = linea.partition(":")
            if not dos_puntos or not re.fullmatch(r"[A-Za-z0-9-]+", nombre.strip()):
                raise ErrorDeFormato(f"No entiendo «{linea[:60]}». Deja un renglón vacío antes del cuerpo.")
            encabezados[nombre.strip().lower()] = _sustituir(valor.strip(), variables)
        peticiones.append(Peticion(partes[0].upper(), partes[1], encabezados, _sustituir(cuerpo, variables)))
    return peticiones


def _sustituir(texto: str, variables: dict[str, str]) -> str:
    def poner(m: re.Match[str]) -> str:
        if m[1] not in variables:
            raise ErrorDeFormato(f"No existe {{{{{m[1]}}}}}. Puedes usar {', '.join(variables)}.")
        return variables[m[1]]

    return re.sub(r"\{\{(\w+)\}\}", poner, texto)


def _dueno(peticion: Peticion, clave: bytes) -> int | None:
    try:
        datos = leer_token_seguro(
            peticion.encabezados.get("authorization", "").removeprefix("Bearer "), clave
        )
        return datos["sub"] if datos else None
    except (ValueError, KeyError, TypeError):
        return None


async def pedir(app: FastAPI, p: Peticion) -> Respuesta:
    """Llama a la aplicación como lo haría un servidor ASGI."""
    ruta, _, consulta = p.ruta.partition("?")
    cuerpo = p.cuerpo.encode()
    encabezados = {"host": "envios.ejemplo", "content-length": str(len(cuerpo)), **p.encabezados}
    if cuerpo:
        encabezados.setdefault("content-type", "application/json")
    alcance = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": p.metodo,
        "scheme": "https",
        "path": unquote(ruta),
        "raw_path": ruta.encode(),
        "root_path": "",
        "query_string": consulta.encode(),
        "headers": [(k.encode(), v.encode("latin-1", "replace")) for k, v in encabezados.items()],
        "client": ("203.0.113.7", 50000),
        "server": ("envios.ejemplo", 443),
    }
    estado, trozos = 0, []

    async def recibir() -> dict[str, Any]:
        return {"type": "http.request", "body": cuerpo, "more_body": False}

    async def enviar(m: Any) -> None:
        nonlocal estado
        if m["type"] == "http.response.start":
            estado = m["status"]
        else:
            trozos.append(m.get("body", b""))

    try:
        await app(alcance, recibir, enviar)
    except Exception:
        if not estado:  # Starlette contesta el 500 y vuelve a lanzar el error para el registro
            raise
    crudo = b"".join(trozos).decode()
    try:
        contenido = json.loads(crudo)
    except ValueError:
        contenido = crudo
    return Respuesta(f"{p.metodo} {ruta}", _dueno(p, app.state.clave), estado, contenido)


def _preparar(cerrojos: Iterable[str]) -> tuple[FastAPI, dict[str, str]]:
    app = crear_api(cerrojos)
    variables = {u[1].lower(): crear_token(u[0], app.state.clave) for u in USUARIOS}
    return app, {**variables, "falso": token_falso(3)}


async def lanzar(riesgo_id: str, cerrojos: Iterable[str] = (), texto: str | None = None) -> dict[str, Any]:
    """Manda las peticiones a una API recién hecha y dice si el ataque funcionó."""
    r = RIESGOS[riesgo_id]
    app, variables = _preparar(cerrojos)
    try:
        respuestas = [await pedir(app, p) for p in leer_http(r.ataque if texto is None else texto, variables)]
        logrado = r.logro(app, respuestas)
    finally:
        app.state.db.close()
    return {
        "logrado": logrado,
        "respuestas": [{"peticion": x.peticion, "estado": x.estado, "cuerpo": x.cuerpo} for x in respuestas],
    }


async def revisar_todos(cerrojos: Iterable[str] = ()) -> dict[str, dict[str, bool]]:
    """Los diez ataques y los diez usos honestos, cada uno contra una API nueva."""
    puestos = list(cerrojos)
    informe = {}
    for r in RIESGOS.values():
        uso = await lanzar(r.id, puestos, r.uso)
        informe[r.id] = {
            "ataque": (await lanzar(r.id, puestos))["logrado"],
            "uso": not uso["logrado"] and all(x["estado"] == 200 for x in uso["respuestas"]),
        }
    return informe


def _fuente(objetos: Iterable[Any]) -> list[str]:
    return "\n\n".join(
        (o if isinstance(o, str) else inspect.getsource(o)).strip("\n") for o in objetos
    ).split("\n")


def _codigo(r: Riesgo) -> dict[str, list[dict[str, Any]]]:
    """El código tal como corre, con los renglones que cambian marcados."""
    a, b = _fuente([r.abierto]), _fuente([*r.apoyo, r.cerrado])
    igual = (
        [re.sub(r"def (abierto|cerrado)\(", "def _(", x) for x in a],
        [re.sub(r"def (abierto|cerrado)\(", "def _(", x) for x in b],
    )
    comunes = [m for m in difflib.SequenceMatcher(None, *igual, autojunk=False).get_matching_blocks()]
    en_a = {m.a + i for m in comunes for i in range(m.size)}
    en_b = {m.b + i for m in comunes for i in range(m.size)}
    return {
        "abierto": [{"texto": x, "cambia": i not in en_a and bool(x.strip())} for i, x in enumerate(a)],
        "cerrado": [{"texto": x, "cambia": i not in en_b and bool(x.strip())} for i, x in enumerate(b)],
    }


def catalogo() -> list[dict[str, Any]]:
    campos = ("id", "numero", "owasp", "pagina", "titulo", "historia", "arreglo", "ataque", "uso", "ganancia")
    return [{**{c: getattr(r, c) for c in campos}, "codigo": _codigo(r)} for r in RIESGOS.values()]
