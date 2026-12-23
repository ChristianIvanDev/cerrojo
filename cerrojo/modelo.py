"""Lo que tiene cada riesgo: el código abierto, el cerrado, el ataque y cómo saber si funcionó."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Literal

from fastapi import FastAPI


@dataclass(frozen=True)
class Respuesta:
    peticion: str
    """Método y ruta."""
    quien: int | None
    """Dueño del token, solo si su firma es buena."""
    estado: int
    cuerpo: Any


Logro = Callable[[FastAPI, list[Respuesta]], bool]


@dataclass(frozen=True)
class Riesgo:
    id: str
    numero: str
    owasp: str
    """Nombre oficial, en inglés."""
    pagina: str
    """Página del riesgo en el sitio de OWASP."""
    titulo: str
    historia: str
    arreglo: str
    ataque: str
    """Peticiones en formato .http; se separan con ###."""
    uso: str
    """Lo que un cliente honesto debe seguir pudiendo hacer."""
    logro: Logro
    abierto: Callable[..., Any]
    cerrado: Callable[..., Any]
    ganancia: str
    """Qué consiguió el atacante."""
    apoyo: tuple[Any, ...] = ()
    """Lo demás que hace falta para leer el código cerrado."""
    lugar: Literal["ruta", "sesion", "errores"] = "ruta"
    metodo: str = "GET"
    ruta: str = ""
