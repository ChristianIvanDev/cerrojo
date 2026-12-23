"""Un archivo por riesgo del OWASP API Security Top 10, edición 2023."""

from ..modelo import Riesgo
from . import (
    r01_objeto,
    r02_sesion,
    r03_propiedades,
    r04_recursos,
    r05_funcion,
    r06_negocio,
    r07_destino,
    r08_configuracion,
    r09_inventario,
    r10_terceros,
)

RIESGOS: dict[str, Riesgo] = {
    m.RIESGO.id: m.RIESGO
    for m in (
        r01_objeto,
        r02_sesion,
        r03_propiedades,
        r04_recursos,
        r05_funcion,
        r06_negocio,
        r07_destino,
        r08_configuracion,
        r09_inventario,
        r10_terceros,
    )
}
