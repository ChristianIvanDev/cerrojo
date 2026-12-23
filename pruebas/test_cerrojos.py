"""Cada ataque entra solo cuando su cerrojo falta, y el uso normal nunca se rompe."""

import asyncio

import pytest

from cerrojo.laboratorio import lanzar, revisar_todos
from cerrojo.riesgos import RIESGOS


def test_estan_los_diez():
    assert [r.numero for r in RIESGOS.values()] == [f"API{n}:2023" for n in range(1, 11)]


@pytest.mark.parametrize("puesto", [None, *RIESGOS])
def test_un_cerrojo_cierra_su_falla_y_ninguna_otra(puesto):
    informe = asyncio.run(revisar_todos([puesto] if puesto else []))
    assert {i for i, r in informe.items() if not r["ataque"]} == ({puesto} if puesto else set())
    assert all(r["uso"] for r in informe.values())


@pytest.mark.parametrize("falta", [None, *RIESGOS])
def test_si_falta_uno_solo_entra_ese_ataque(falta):
    informe = asyncio.run(revisar_todos(set(RIESGOS) - {falta}))
    assert {i for i, r in informe.items() if r["ataque"]} == ({falta} if falta else set())
    assert all(r["uso"] for r in informe.values())


def test_cada_intento_empieza_de_cero():
    primero = asyncio.run(lanzar("api6"))
    assert primero["logrado"]
    assert asyncio.run(lanzar("api6")) == primero


def test_un_cerrojo_que_no_existe():
    with pytest.raises(ValueError, match="api99"):
        asyncio.run(lanzar("api1", ["api99"]))
