# Cerrojo

**Laboratorio de seguridad de APIs.** Una API con las diez fallas del [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/editions/2023/en/0x11-t10/): atácala, pon el arreglo y comprueba que el ataque ya no entra y que el uso normal sigue funcionando.

**[Abrir el laboratorio](https://christianivandev.github.io/cerrojo/)**. La API corre completa en tu navegador, con Python y FastAPI. No hay servidor ni cuentas.

![Tablero con diez cerrojos, una petición de ataque y su resultado](docs/claro.png)

## Las diez fallas

| Riesgo | Ataque | Arreglo |
| --- | --- | --- |
| API1 | Ver el envío de otra persona | El dueño va en la misma consulta |
| API2 | Entrar con un token sin firma | El servidor decide cómo se revisa la firma |
| API3 | Subirse el saldo al cambiar el teléfono | Lista cerrada de lo que se puede cambiar |
| API4 | Pedir la tabla completa | Mínimo y máximo por petición |
| API5 | Usar una ruta de administración | El permiso se revisa en la API, no en la pantalla |
| API6 | Acaparar todos los turnos | El límite por persona va en la misma operación que aparta |
| API7 | Mandar al servidor a leer una dirección interna | Se revisa la dirección y se conecta a esa misma |
| API8 | Hacerla fallar para que enseñe contraseñas | Afuera sale un folio; el detalle queda en el registro |
| API9 | Entrar por una versión que nadie apagó | La versión vieja se retira de verdad |
| API10 | Aprovechar un precio negativo del proveedor | Lo que llega de otro servicio también se valida |

Cada falla está en [un archivo](cerrojo/riesgos), con la versión abierta, la cerrada, el ataque y la regla que decide si funcionó.

## Correrlo en tu computadora

Necesita Python 3.11 o posterior.

```bash
pip install -e ".[servidor,pruebas]"
python -m cerrojo                       # los diez ataques, con todo abierto y con todo cerrado
python -m cerrojo servir                # la API en 127.0.0.1:8000, para usar curl, Burp o ZAP
python -m cerrojo servir --cerrar api1,api7
pytest
```

> La API tiene fallas a propósito. Solo escucha en tu computadora; no la publiques.

La página:

```bash
cd web
npm ci
npm run armar      # deja todo en sitio/
npx playwright test
```

## Cómo se comprueba

- **Cada cerrojo por separado:** cierra su falla y ninguna otra. Con los demás puestos, solo entra el ataque del que falta.
- **El uso normal:** se repite en cada combinación. Un arreglo que rompe a los clientes no cuenta.
- **Variantes:** 18 tokens falsos, 24 direcciones engañosas, 12 precios sin sentido y peticiones simultáneas contra las versiones cerradas.
- **El resultado sale de lo que pasó** (qué se leyó, qué cambió, a dónde se conectó), no de comparar el texto de la petición.

Las decisiones y los límites están en [DECISIONES.md](DECISIONES.md).

## Aviso

Es material para aprender y practicar. Probar estos ataques en sistemas ajenos sin permiso puede ser delito. La paquetería, las personas y las contraseñas son inventadas. Cada arreglo cierra el caso que se muestra: no es una auditoría ni garantiza que otra API sea segura. Se ofrece sin garantía.

OWASP no patrocina ni avala este proyecto. Los textos son propios; de OWASP se usan los nombres y números de los riesgos, con enlace a su página.

## In English

Cerrojo is an API security lab: one FastAPI app with the ten OWASP API Security Top 10 (2023) flaws. Each flaw has an open version, a fixed version, an attack and tests proving that the fix stops the attack without breaking honest use. The API runs entirely in the browser through Pyodide.

## Licencia

[MIT](LICENSE). La página incluye [Pyodide](https://pyodide.org) (MPL-2.0), FastAPI, Starlette, Pydantic y sus dependencias (MIT y BSD), y las tipografías Familjen Grotesk y JetBrains Mono (OFL-1.1).
