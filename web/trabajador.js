// Python y la API corren aquí, aparte de la página, para que nunca se congele.
const base = new URL('./', import.meta.url);

const bajar = async (ruta) => {
  const r = await fetch(new URL(ruta, base));
  if (!r.ok) throw new Error(`${ruta}: ${r.status}`);
  return r.arrayBuffer();
};

const listo = (async () => {
  // Si este archivo falla, loadPyodide se queda esperando sin avisar. Se baja antes y queda en la caché del navegador.
  const [{ loadPyodide }] = await Promise.all([import(new URL('py/pyodide.mjs', base).href), bajar('py/pyodide.asm.wasm')]);
  const py = await loadPyodide({ indexURL: new URL('py/', base).href, packageBaseUrl: new URL('py/', base).href });
  const [codigo] = await Promise.all([
    bajar('cerrojo.zip'),
    py.loadPackage('fastapi', { messageCallback() {} }),
  ]);
  py.unpackArchive(codigo, 'zip', { extractDir: '/codigo' });
  return py.runPython(`
import json, logging, sys
sys.path.insert(0, '/codigo')
from cerrojo.laboratorio import ErrorDeFormato, lanzar, revisar_todos
logging.disable(logging.CRITICAL)

async def atender(pedido):
    p = json.loads(pedido)
    try:
        if p['tipo'] == 'todos':
            return json.dumps({'todos': await revisar_todos(p['cerrojos'])})
        return json.dumps(await lanzar(p['riesgo'], p['cerrojos'], p['texto']))
    except ErrorDeFormato as e:
        return json.dumps({'formato': str(e)})
atender
`);
})();

listo.then(() => postMessage({ listo: true }), (e) => postMessage({ fallo: String(e) }));

// Lo que Pyodide deje sin atender antes de encender también cuenta como falla.
addEventListener('unhandledrejection', (e) => postMessage({ fallo: String(e.reason) }));

onmessage = async ({ data }) => {
  try {
    const atender = await listo;
    postMessage({ id: data.id, resultado: JSON.parse(await atender(JSON.stringify(data))) });
  } catch (e) {
    postMessage({ id: data.id, error: String(e) });
  }
};
