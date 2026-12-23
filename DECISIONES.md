# Decisiones

## La API corre en el navegador
Un servidor público con fallas a propósito cuesta dinero, alguien puede abusar de él y mezcla los intentos de una persona con los de otra. Con Pyodide, FastAPI corre completo en un hilo aparte de la página. La primera visita descarga Python; a cambio, nadie puede afectar a otro y no hay nada que mantener encendido.

Todo se sirve desde el mismo sitio. Las pruebas fallan si la página pide algo a otro servidor.

## Una sola API con piezas intercambiables
En vez de dos aplicaciones, una abierta y otra cerrada, cada falla tiene dos funciones y `crear_api` elige cuál poner. Así se prueba cada arreglo solo, y se ve si uno depende de otro sin decirlo.

## El código que se enseña es el que corre
La página no lleva una copia del código. Se lee de los archivos al armar el sitio, junto con las diferencias entre las dos versiones.

## La red es de mentira
La falla de API7 necesita una red interna a la que llegar. `red.py` resuelve nombres y contesta desde memoria, también cuando la API se levanta con `servir`. Así se puede enseñar un nombre que cambia de dirección entre dos consultas, sin que el laboratorio sirva para alcanzar una red de verdad.

## El token está escrito a mano
Es un JWT con HMAC-SHA256 en pocas líneas, para que se vea dónde está la falla. En un proyecto real conviene una biblioteca mantenida y una lista fija de algoritmos permitidos.

## Límites conocidos
- Cada arreglo cierra el caso del ejemplo. API4 y API6, por ejemplo, también necesitan límite de peticiones por cliente, que aquí no está.
- API7 solo maneja IPv4 y rechaza IPv6. En producción conviene además una lista de destinos permitidos y reglas de salida en la red.
- La hora de vencimiento del token se revisa siempre, también en la versión abierta: su falla es solo la firma.
- Los tokens duran una hora y no se pueden cancelar antes.
