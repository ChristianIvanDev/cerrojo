import asyncio
import json
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest

from cerrojo.api import crear_api
from cerrojo.laboratorio import ErrorDeFormato, catalogo, lanzar, leer_http
from cerrojo.riesgos import RIESGOS

V = {"ana": "TOKEN"}


def test_lee_varias_peticiones():
    a, b = leer_http(
        'get /yo\r\nAuthorization: Bearer {{ana}}\r\n### otra\r\nPOST /pagos\r\n\r\n{"servicio": "normal"}\r\n',
        V,
    )
    assert (a.metodo, a.ruta, a.encabezados, a.cuerpo) == (
        "GET",
        "/yo",
        {"authorization": "Bearer TOKEN"},
        "",
    )
    assert (b.metodo, b.cuerpo) == ("POST", '{"servicio": "normal"}')


@pytest.mark.parametrize(
    "texto, dice",
    [
        ("", "Escribe una petición"),
        ("###\n###", "Escribe una petición"),
        ("hola", "No entiendo «hola»"),
        ("GET yo", "No entiendo"),
        ("TRACE /yo", "No entiendo"),
        ("GET http://otro.ejemplo/", "No entiendo"),
        ('POST /pagos\n{"servicio": 1}', "renglón vacío"),
        ("GET /yo\nAuthorization: {{nadie}}", "No existe {{nadie}}"),
        ("\n###\n".join(["GET /yo"] * 21), "el máximo es 20"),
    ],
)
def test_explica_que_esta_mal(texto, dice):
    with pytest.raises(ErrorDeFormato, match=dice.replace("{", r"\{")):
        leer_http(texto, V)


@pytest.mark.parametrize(
    "texto",
    [
        "GET /%00",
        "GET /ñandú",
        "GET /yo\nX-Raro: ñ€",
        "POST /pagos\n\n{",
        "POST /pagos\n\n[]",
        "DELETE /yo",
        "GET /envios/" + "9" * 30,
        'PATCH /yo\nAuthorization: Bearer {{ana}}\n\n{"saldo": [1]}',
    ],
)
def test_peticiones_raras_no_tumban_el_laboratorio(texto):
    for cerrojos in ((), RIESGOS):
        r = asyncio.run(lanzar("api3", cerrojos, texto))
        assert 400 <= r["respuestas"][0]["estado"] < 600
        json.dumps(r)


def test_el_catalogo_ensena_el_codigo_que_corre():
    for ficha in catalogo():
        json.dumps(ficha)
        for version in ("abierto", "cerrado"):
            lineas = ficha["codigo"][version]
            assert any(f"def {version}(" in x["texto"] for x in lineas)
            assert max(len(x["texto"]) for x in lineas) <= 110, ficha["id"]
        assert any(x["cambia"] for x in ficha["codigo"]["cerrado"]), ficha["id"]


def test_la_terminal():
    r = subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "cerrojo"], capture_output=True, encoding="utf-8", timeout=60
    )
    assert (r.returncode, r.stderr) == (0, "")
    assert r.stdout.count("no entra") == 10


def test_por_http_de_verdad():
    uvicorn = pytest.importorskip("uvicorn")
    app = crear_api()
    enchufe = socket.socket()
    enchufe.bind(("127.0.0.1", 0))
    servidor = uvicorn.Server(uvicorn.Config(app, log_level="critical"))
    hilo = threading.Thread(target=servidor.run, args=([enchufe],))
    hilo.start()
    try:
        limite = time.monotonic() + 10
        while not servidor.started and time.monotonic() < limite:
            time.sleep(0.02)
        base = f"http://127.0.0.1:{enchufe.getsockname()[1]}"
        with urllib.request.urlopen(f"{base}/v1/envios/1002", timeout=5) as r:
            assert json.load(r)["destinatario"] == "Hugo Paz"
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(f"{base}/yo", timeout=5)
        assert e.value.code == 401
        e.value.close()
    finally:
        servidor.should_exit = True
        hilo.join(10)
        enchufe.close()
        app.state.db.close()
