// Python y la API corren aquí, aparte de la página, para que nunca se congele.
const base = new URL('./', import.meta.url);

const listo = (async () => {
  const { loadPyodide } = await import(new URL('py/pyodide.mjs', base).href);
  const py = await loadPyodide({ indexURL: new URL('py/', base).href, packageBaseUrl: new URL('py/', base).href });
  const [codigo] = await Promise.all([
    fetch(new URL('cerrojo.zip', base)).then((r) => {
      if (!r.ok) throw new Error(`cerrojo.zip: ${r.status}`);
      return r.arrayBuffer();
    }),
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

onmessage = async ({ data }) => {
  try {
    const atender = await listo;
    postMessage({ id: data.id, resultado: JSON.parse(await atender(JSON.stringify(data))) });
  } catch (e) {
    postMessage({ id: data.id, error: String(e) });
  }
};
