// Arma sitio/: la página, Python para el navegador, sus paquetes y el código de cerrojo/.
// El catálogo se saca corriendo el mismo Python que usará la página, así que aquí ya se prueba que arranca.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { loadPyodide } from 'pyodide';

const ruta = (r) => fileURLToPath(new URL(r, import.meta.url));
const sitio = ruta('../sitio');
rmSync(sitio, { recursive: true, force: true });
mkdirSync(join(sitio, 'py'), { recursive: true });

for (const f of ['index.html', 'app.js', 'trabajador.js', 'estilo.css', 'favicon.svg', 'og.png']) {
  if (existsSync(ruta(f))) cpSync(ruta(f), join(sitio, f));
}
for (const f of ['familjen-grotesk', 'jetbrains-mono']) {
  cpSync(ruta(`node_modules/@fontsource-variable/${f}/files/${f}-latin-wght-normal.woff2`), join(sitio, `${f}.woff2`));
  cpSync(ruta(`node_modules/@fontsource-variable/${f}/LICENSE`), join(sitio, `${f}-LICENCIA.txt`));
}
for (const f of ['pyodide.mjs', 'pyodide.asm.mjs', 'pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide-lock.json']) {
  cpSync(ruta(`node_modules/pyodide/${f}`), join(sitio, 'py', f));
}

// Los paquetes se bajan una vez del sitio de Pyodide, que los comprueba contra su huella, y se sirven desde aquí.
const cache = ruta('node_modules/.pyodide');
mkdirSync(cache, { recursive: true });
const py = await loadPyodide({ packageCacheDir: cache });
await py.loadPackage('fastapi', { messageCallback() {} });
const usados = new Set(Object.values(JSON.parse(readFileSync(join(sitio, 'py/pyodide-lock.json'), 'utf8')).packages).map((p) => p.file_name));
for (const f of readdirSync(cache)) if (usados.has(f)) cpSync(join(cache, f), join(sitio, 'py', f));

py.FS.mkdirTree('/entrada');
py.FS.mount(py.FS.filesystems.NODEFS, { root: ruta('..') }, '/entrada');
py.FS.mkdirTree('/salida');
py.FS.mount(py.FS.filesystems.NODEFS, { root: sitio }, '/salida');
await py.runPythonAsync(`
import json, pathlib, sys, zipfile
fuente = pathlib.Path('/entrada/cerrojo')
with zipfile.ZipFile('/salida/cerrojo.zip', 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(fuente.rglob('*.py')):
        if f.name != '__main__.py':
            z.write(f, f.relative_to(fuente.parent))
import shutil
shutil.unpack_archive('/salida/cerrojo.zip', '/codigo')
sys.path.insert(0, '/codigo')
import cerrojo
pathlib.Path('/salida/catalogo.json').write_text(json.dumps(cerrojo.catalogo(), ensure_ascii=False), encoding='utf-8')
`);
console.log(`Listo: ${JSON.parse(readFileSync(join(sitio, 'catalogo.json'), 'utf8')).length} riesgos en sitio/`);
process.exit(0);
