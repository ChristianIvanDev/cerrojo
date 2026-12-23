"""python -m cerrojo              corre los diez ataques, con todo abierto y con todo cerrado
python -m cerrojo servir       levanta la API en esta computadora, para atacarla con tus herramientas"""

import argparse
import asyncio
import logging
import sys

from .api import crear_api
from .datos import USUARIOS
from .laboratorio import revisar_todos
from .riesgos import RIESGOS
from .sesion import crear_token, token_falso


def tabla() -> int:
    logging.disable(logging.ERROR)  # la falla de API8 es a propósito
    abiertos = asyncio.run(revisar_todos())
    cerrados = asyncio.run(revisar_todos(RIESGOS))
    print(f"{'Riesgo':<12}{'Abierto':<12}{'Cerrado':<12}{'Uso normal':<12}Ataque")
    for r in RIESGOS.values():
        a, c = abiertos[r.id], cerrados[r.id]
        uso = "funciona" if a["uso"] and c["uso"] else "FALLA"
        print(
            f"{r.numero:<12}{'entra' if a['ataque'] else 'NO ENTRA':<12}{'ENTRA' if c['ataque'] else 'no entra':<12}{uso:<12}{r.titulo}"
        )
    bien = all(
        abiertos[i]["ataque"] and not cerrados[i]["ataque"] and abiertos[i]["uso"] and cerrados[i]["uso"]
        for i in RIESGOS
    )
    return 0 if bien else 1


def servir(cerrar: str, puerto: int) -> int:
    try:
        import uvicorn
    except ImportError:
        print("Falta uvicorn: pip install -e .[servidor]", file=sys.stderr)
        return 2
    app = crear_api(RIESGOS if cerrar == "todos" else [c for c in cerrar.split(",") if c])
    print("Esta API tiene fallas a propósito. Solo escucha en esta computadora: no la publiques.\n")
    for u in USUARIOS:
        print(f"{u[1].lower():<6} {crear_token(u[0], app.state.clave)}")
    print(f"falso  {token_falso(3)}\n")
    try:
        uvicorn.run(app, host="127.0.0.1", port=puerto)
    finally:
        app.state.db.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(
        prog="cerrojo", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    orden = ap.add_subparsers(dest="orden")
    s = orden.add_parser("servir")
    s.add_argument("--cerrar", default="", help="cerrojos puestos: api1,api7 o «todos»")
    s.add_argument("--puerto", type=int, default=8000)
    a = ap.parse_args()
    try:
        return servir(a.cerrar, a.puerto) if a.orden == "servir" else tabla()
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
