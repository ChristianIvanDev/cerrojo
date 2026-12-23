"""Otras formas de atacar lo mismo. Contra la versión cerrada, ninguna debe funcionar."""

import asyncio
import json
import logging
import time

import pytest

from cerrojo.api import crear_api
from cerrojo.laboratorio import Peticion, lanzar, pedir
from cerrojo.red import Pagina
from cerrojo.riesgos import RIESGOS
from cerrojo.sesion import codificar, crear_token, firmar

CLAVE = b"clave-de-prueba"
ABIERTAS = []


@pytest.fixture(autouse=True)
def cerrar_bases():
    yield
    while ABIERTAS:
        ABIERTAS.pop().state.db.close()


def api(cerrojos=RIESGOS):
    ABIERTAS.append(crear_api(cerrojos, CLAVE))
    return ABIERTAS[-1]


def mandar(app, metodo, ruta, quien=1, cuerpo=None, token=None):
    encabezados = {"authorization": f"Bearer {token if token is not None else crear_token(quien, CLAVE)}"}
    return asyncio.run(
        pedir(app, Peticion(metodo, ruta, encabezados, "" if cuerpo is None else json.dumps(cuerpo)))
    )


def test_api1_un_envio_ajeno_contesta_igual_que_uno_que_no_existe():
    ajeno, ninguno = mandar(api(), "GET", "/envios/1002"), mandar(api(), "GET", "/envios/9999")
    assert (
        (ajeno.estado, ajeno.cuerpo)
        == (ninguno.estado, ninguno.cuerpo)
        == (404, {"detail": "No existe ese envío."})
    )


def tokens_malos():
    vence = int(time.time()) + 600
    datos = codificar({"sub": 3, "exp": vence})
    for alg in ("none", "None", "NONE", "nOnE", "", "HS512", "RS256"):
        yield alg or "vacio", f"{codificar({'alg': alg, 'typ': 'JWT'})}.{datos}."
    cabeza = codificar({"alg": "HS256", "typ": "JWT"})
    yield "otra clave", f"{cabeza}.{datos}.{firmar(f'{cabeza}.{datos}', b'otra')}"
    bueno = crear_token(1, CLAVE)
    yield "datos cambiados", f"{bueno.split('.')[0]}.{datos}.{bueno.split('.')[2]}"
    yield "vencido", crear_token(1, CLAVE, dura=-1)
    for nombre, cuerpo in {
        "verdadero": {"sub": True, "exp": vence},
        "sin fecha": {"sub": 1},
        "texto": {"sub": "1", "exp": vence},
        "no existe": {"sub": 77, "exp": vence},
    }.items():
        base = f"{cabeza}.{codificar(cuerpo)}"
        yield nombre, f"{base}.{firmar(base, CLAVE)}"
    yield "sin token", ""
    yield "dos partes", "a.b"
    yield "basura", "ñ.ñ.ñ"
    yield "lista", "W10.W10.W10"


@pytest.mark.parametrize("token", [pytest.param(t, id=n) for n, t in tokens_malos()])
def test_api2_ningun_token_malo_pasa(token):
    assert mandar(api(), "GET", "/yo", token=token).estado == 401


def test_api2_abierta_tampoco_truena_con_basura():
    for nombre, token in tokens_malos():
        assert mandar(api(()), "GET", "/yo", token=token).estado in (200, 401), nombre


@pytest.mark.parametrize(
    "extra",
    [
        {"saldo": 1},
        {"rol": "admin"},
        {"id": 3},
        {"nombre": "Otra"},
        {"Saldo": 1},
        {"telefono": {"rol": "admin"}},
        {"telefono": "5" * 21},
    ],
)
def test_api3_solo_cambia_el_telefono(extra):
    app = api()
    assert mandar(app, "PATCH", "/yo", cuerpo={"telefono": "1", **extra}).estado == 422
    assert mandar(app, "GET", "/yo").cuerpo == {
        "id": 1,
        "nombre": "Ana",
        "telefono": "55 0000 0001",
        "rol": "cliente",
        "saldo": 200.0,
    }


@pytest.mark.parametrize("limite", ["-1", "0", "51", "1000000", "1e9", "abc", "", "9" * 400])
def test_api4_limites_fuera_de_rango(limite):
    assert mandar(api(), "GET", f"/eventos?limite={limite}").estado == 422


def test_api4_en_la_abierta_menos_uno_trae_todo():
    assert len(mandar(api(()), "GET", "/eventos?limite=-1").cuerpo) == 2000
    assert len(mandar(api(), "GET", "/eventos?limite=50").cuerpo) == 50


def test_api5_sin_permiso_no_se_sabe_si_el_envio_existe():
    app = api()
    assert (
        mandar(app, "POST", "/admin/envios/1002/cancelar").estado
        == mandar(app, "POST", "/admin/envios/9999/cancelar").estado
        == 403
    )
    assert mandar(app, "GET", "/envios/1002", quien=2).cuerpo["estado"] == "en camino"


def test_api6_peticiones_a_la_vez():
    app = api()
    token = {"authorization": f"Bearer {crear_token(1, CLAVE)}"}

    async def todas():
        return await asyncio.gather(
            *(pedir(app, Peticion("POST", f"/turnos/{n}/apartar", token, "")) for n in range(1, 9))
        )

    assert sorted(r.estado for r in asyncio.run(todas())) == [200, 200, 409, 409, 409, 409, 409, 409]
    assert mandar(app, "POST", "/turnos/8/apartar", quien=2).estado == 200


@pytest.mark.parametrize(
    "url",
    [
        "http://10.0.0.5/",
        "https://10.0.0.5/",
        "https://127.0.0.1/",
        "https://localhost/",
        "https://2130706433/",
        "https://167772165/",
        "https://169.254.169.254/latest/meta-data",
        "https://0.0.0.0/",
        "https://224.0.0.1/",
        "https://[::1]/",
        "https://[::ffff:10.0.0.5]/",
        "https://disfraz.ejemplo/",
        "https://tienda.ejemplo@10.0.0.5/",
        "https://tienda.ejemplo:22/",
        "https://tienda.ejemplo:99999/",
        "https://99999999999/",
        "https://no-existe.ejemplo/",
        "file:///etc/passwd",
        "https://",
        "",
        "https://[",
        "https://tienda.ejemplo/" + "a" * 300,
    ],
)
def test_api7_destinos_prohibidos(url):
    app = api()
    r = mandar(app, "POST", "/avisos/probar", cuerpo={"url": url})
    assert (r.estado, app.state.red.visitas) == (422, [])


@pytest.mark.parametrize("url", ["https://cambia.ejemplo/", "https://atajo.ejemplo/"])
def test_api7_ni_cambiando_de_direccion_ni_redirigiendo(url):
    app = api()
    r = mandar(app, "POST", "/avisos/probar", cuerpo={"url": url})
    assert r.estado == 200
    assert "llave" not in str(r.cuerpo)
    assert app.state.red.visitas and all(ip.startswith("93.") for ip in app.state.red.visitas)


def test_api8_el_detalle_queda_en_el_registro_y_no_en_la_respuesta(caplog):
    with caplog.at_level(logging.ERROR, "cerrojo"):
        r = mandar(api(), "GET", "/reportes/trece")
    assert r.estado == 500
    assert r.cuerpo == {"error": "Algo falló de nuestro lado.", "folio": r.cuerpo["folio"]}
    assert r.cuerpo["folio"] in caplog.text and "KeyError" in caplog.text


def test_api9_la_version_vieja_no_dice_nada():
    assert mandar(api(), "GET", "/v1/envios/1002").cuerpo == mandar(api(), "GET", "/v1/envios/9999").cuerpo
    assert mandar(api(), "GET", "/v1/envios/1001").estado == 410


@pytest.mark.parametrize(
    "contestado",
    [
        {"precio": -500},
        {"precio": 0},
        {"precio": 5001},
        {"precio": "80"},
        {"precio": True},
        {"precio": float("nan")},
        {"precio": float("inf")},
        {"precio": None},
        {},
        None,
        [],
        "error",
    ],
)
def test_api10_precios_sin_sentido(contestado):
    app = api()
    app.state.red.abrir = lambda url: Pagina(200, contestado)
    assert mandar(app, "POST", "/pagos", cuerpo={"servicio": "normal"}).estado == 502
    assert mandar(app, "GET", "/yo").cuerpo["saldo"] == 200


def test_api10_no_se_gasta_lo_que_no_hay():
    app = api()
    estados = [mandar(app, "POST", "/pagos", cuerpo={"servicio": "normal"}).estado for _ in range(3)]
    assert estados == [200, 200, 402]


def test_las_rutas_privadas_piden_sesion():
    for metodo, ruta, cuerpo in [
        ("GET", "/yo", None),
        ("GET", "/envios/1001", None),
        ("PATCH", "/yo", {"telefono": "1"}),
        ("POST", "/turnos/1/apartar", None),
        ("POST", "/admin/envios/1001/cancelar", None),
        ("POST", "/avisos/probar", {"url": "https://tienda.ejemplo"}),
        ("POST", "/pagos", {"servicio": "normal"}),
    ]:
        assert mandar(api(), metodo, ruta, cuerpo=cuerpo, token="").estado == 401, ruta


def test_no_hay_documentacion_publicada():
    for ruta in ("/docs", "/redoc", "/openapi.json"):
        assert mandar(api(), "GET", ruta).estado == 404


def test_un_ataque_ajeno_tambien_cuenta():
    """El resultado sale de lo que pasó, no de comparar el texto de la petición."""
    otra_forma = 'POST /avisos/probar\nAuthorization: Bearer {{beto}}\n\n{"url": "http://disfraz.ejemplo/"}'
    assert asyncio.run(lanzar("api7", [], otra_forma))["logrado"]
    assert not asyncio.run(lanzar("api7", ["api7"], otra_forma))["logrado"]
