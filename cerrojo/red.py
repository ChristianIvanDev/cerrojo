"""Una red de mentira. Ninguna petición del laboratorio sale a internet ni a tu red local."""

from dataclasses import dataclass, field
from ipaddress import IPv4Address
from typing import Any
from urllib.parse import urlsplit

# Direcciones públicas de verdad, pero aquí nadie se conecta a ellas.
NOMBRES = {
    "tienda.ejemplo": ["93.184.215.14"],
    "atajo.ejemplo": ["93.184.215.15"],
    "disfraz.ejemplo": ["10.0.0.5"],
    "cambia.ejemplo": ["93.184.215.16", "10.0.0.5"],  # contesta distinto la segunda vez
    "fletera.ejemplo": ["93.184.215.17"],
    "localhost": ["127.0.0.1"],
}
SECRETO_INTERNO = "llave-interna-de-mentira"


@dataclass(frozen=True)
class Pagina:
    estado: int
    cuerpo: Any = None
    hacia: str | None = None


@dataclass
class Red:
    """Resuelve nombres y contesta. Anota cada dirección que se visita."""

    visitas: list[str] = field(default_factory=list)
    consultas: dict[str, int] = field(default_factory=dict)

    def resolver(self, nombre: str) -> str | None:
        if nombre.isascii() and nombre.isdigit():  # http://2130706433 es 127.0.0.1
            return str(IPv4Address(int(nombre))) if int(nombre) < 2**32 else None
        try:
            return str(IPv4Address(nombre))
        except ValueError:
            pass
        ips = NOMBRES.get(nombre)
        if ips is None:
            return None
        veces = self.consultas.get(nombre, 0)
        self.consultas[nombre] = veces + 1
        return ips[min(veces, len(ips) - 1)]

    def abrir(self, url: str, ip: str | None = None, seguir: bool = True) -> Pagina:
        """Pide una página. Si se da `ip`, se conecta a esa y no vuelve a resolver el nombre."""
        for _ in range(5):
            partes = urlsplit(url)
            destino = ip or self.resolver(partes.hostname or "")
            if destino is None:
                return Pagina(502, "No existe ese servidor")
            self.visitas.append(destino)
            pagina = self._contestar(destino, partes.hostname or "", partes.query)
            if not (seguir and pagina.hacia):
                return pagina
            url, ip = pagina.hacia, None
        return Pagina(508, "Demasiadas vueltas")

    def _contestar(self, ip: str, nombre: str, consulta: str) -> Pagina:
        if not IPv4Address(ip).is_global:
            return Pagina(200, {"llave": SECRETO_INTERNO})
        if nombre == "atajo.ejemplo":
            return Pagina(302, hacia="http://10.0.0.5/llaves")
        if nombre == "fletera.ejemplo":  # al proveedor lo atacaron: el exprés sale en negativo
            return Pagina(200, {"precio": -500 if "expres" in consulta else 80})
        return Pagina(200, "recibido")
