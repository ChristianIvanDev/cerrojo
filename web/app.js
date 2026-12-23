const $ = (id) => document.getElementById(id);
const crear = (etiqueta, props = {}, ...hijos) => {
  const e = Object.assign(document.createElement(etiqueta), props);
  e.append(...hijos);
  return e;
};

// --- Descargo ---
const CLAVE = 'cerrojo:descargo:v1';
const descargo = $('descargo');
let yaAcepto = false;
try { yaAcepto = localStorage.getItem(CLAVE) === 'si'; } catch { /* sin almacenamiento se pregunta cada vez */ }
$('acepto').addEventListener('change', (e) => { $('continuar').disabled = !e.target.checked; });
$('continuar').addEventListener('click', () => {
  yaAcepto = true;
  try { localStorage.setItem(CLAVE, 'si'); } catch { /* igual se puede usar */ }
  descargo.close();
});
descargo.addEventListener('cancel', (e) => !yaAcepto && e.preventDefault());
// Chrome cierra el diálogo con un segundo Escape aunque se cancele el primero.
descargo.addEventListener('close', () => !yaAcepto && descargo.showModal());
$('ver-descargo').addEventListener('click', () => {
  $('acepto').checked = yaAcepto;
  $('continuar').disabled = !yaAcepto;
  descargo.showModal();
});
if (!yaAcepto) descargo.showModal();

// --- Python, en su propio hilo ---
let trabajador, listo = false, ocupado = false, turno = 0;
const esperando = new Map();

function encender() {
  trabajador?.terminate();
  trabajador = new Worker('trabajador.js', { type: 'module' });
  $('estado').textContent = 'Encendiendo la API. La primera vez descarga Python…';
  trabajador.onmessage = ({ data }) => {
    if (data.listo) {
      listo = true;
      $('estado').textContent = 'La API está encendida.';
      botones();
    } else if (data.fallo) apagada();
    else {
      const { bien, mal } = esperando.get(data.id);
      esperando.delete(data.id);
      if (data.error) mal(new Error(data.error));
      else bien(data.resultado);
    }
  };
  trabajador.onerror = apagada;
}
function apagada() {
  listo = false;
  for (const { mal } of esperando.values()) mal(new Error('La API se apagó'));
  esperando.clear();
  $('estado').replaceChildren('No se pudo encender la API. Revisa tu conexión. ', crear('button', { type: 'button', className: 'enlace', textContent: 'Intentar de nuevo', onclick: encender }));
  botones();
}
function pedir(datos) {
  const id = ++turno;
  return new Promise((bien, mal) => {
    esperando.set(id, { bien, mal });
    trabajador.postMessage({ id, cerrojos: [...cerrados], ...datos });
  });
}
function botones() {
  for (const id of ['todos', 'atacar', 'uso']) $(id).disabled = !listo || ocupado;
}
async function trabajar(tarea, destino) {
  if (!listo || ocupado) return;
  ocupado = true;
  botones();
  try {
    await tarea();
  } catch {
    destino.replaceChildren(crear('p', { className: 'aviso', textContent: 'La petición no se pudo completar. Intenta otra vez.' }));
  } finally {
    ocupado = false;
    botones();
  }
}

// --- Tablero ---
const cerrados = new Set();
const marcas = new Map(); // resultado de «Lanzar los diez ataques», por riesgo
let catalogo = [], actual;

const DIBUJO = '<svg viewBox="0 0 40 44" aria-hidden="true"><path class="arco" d="M11 21v-7a9 9 0 0 1 18 0v7"/><rect x="5" y="20" width="30" height="21" rx="4"/><path class="ojo" d="M20 28v6"/></svg>';

function pintarTablero() {
  $('cuenta').textContent = `${cerrados.size} de ${catalogo.length} puestos`;
  $('alternar').textContent = cerrados.size === catalogo.length ? 'Abrir todos' : 'Cerrar todos';
  for (const fila of $('lista').children) {
    const { id } = fila.dataset;
    fila.querySelector('.elegir').setAttribute('aria-current', String(id === actual.id));
    fila.querySelector('.candado').setAttribute('aria-checked', String(cerrados.has(id)));
    const marca = fila.querySelector('.marca-ataque');
    marca.textContent = marcas.has(id) ? (marcas.get(id) ? 'Entró' : 'No pasó') : '';
    marca.dataset.entro = marcas.get(id) ?? '';
  }
}
function cambiar(ids, cerrar) {
  for (const id of ids) {
    if (cerrar) cerrados.add(id); else cerrados.delete(id);
    marcas.delete(id);
  }
  $('resumen').textContent = '';
  if (ids.includes(actual.id)) $('resultado').replaceChildren();
  pintarTablero();
}
function armarTablero() {
  $('lista').append(...catalogo.map((r, i) => {
    const candado = crear('button', { type: 'button', className: 'candado', onclick: () => cambiar([r.id], !cerrados.has(r.id)) });
    candado.setAttribute('role', 'switch');
    candado.setAttribute('aria-label', `Cerrojo ${i + 1}: ${r.titulo}`);
    candado.innerHTML = DIBUJO; // dibujo fijo, sin datos
    const elegir = crear('button', { type: 'button', className: 'elegir', onclick: () => mostrar(r.id, true) }, crear('span', { textContent: r.titulo }), crear('span', { className: 'marca-ataque' }));
    const fila = crear('li', {}, candado, elegir);
    fila.dataset.id = r.id;
    return fila;
  }));
}
$('alternar').addEventListener('click', () => cambiar(catalogo.map((r) => r.id), cerrados.size < catalogo.length));
$('todos').addEventListener('click', () => trabajar(async () => {
  $('resumen').textContent = 'Atacando…';
  const antes = [...cerrados].join();
  const { todos } = await pedir({ tipo: 'todos' });
  if (antes !== [...cerrados].join()) { $('resumen').textContent = 'Moviste un cerrojo mientras atacaba. Lánzalos otra vez.'; return; }
  for (const [id, r] of Object.entries(todos)) marcas.set(id, r.ataque);
  const entraron = Object.values(todos).filter((r) => r.ataque).length;
  const rotos = Object.values(todos).filter((r) => !r.uso).length;
  $('resumen').textContent = `${entraron === 0 ? 'No entró ninguno' : entraron === 1 ? 'Entró 1 ataque' : `Entraron ${entraron} de 10`}. ${rotos ? `El uso normal falló en ${rotos}.` : 'El uso normal sigue funcionando.'}`;
  pintarTablero();
}, $('resumen')));

// --- Riesgo elegido ---
function mostrar(id, mover = false) {
  actual = catalogo.find((r) => r.id === id) ?? catalogo[0];
  history.replaceState(null, '', `#${actual.id}`);
  $('norma').textContent = `${actual.numero} ${actual.owasp}`;
  $('norma').href = `https://owasp.org/API-Security/editions/2023/en/${actual.pagina}/`;
  $('titulo-riesgo').textContent = actual.titulo;
  $('historia').textContent = actual.historia;
  $('arreglo').textContent = actual.arreglo;
  escribir(actual.ataque);
  $('resultado').replaceChildren();
  for (const version of ['abierto', 'cerrado']) {
    $(version).replaceChildren(...actual.codigo[version].map(({ texto, cambia }) => crear('span', { className: cambia ? 'cambia' : '', textContent: `${texto || ' '}\n` })));
    $(version).scrollLeft = 0;
  }
  pintarTablero();
  if (mover && matchMedia('(max-width: 60rem)').matches) $('riesgo').scrollIntoView({ block: 'start' });
  if (mover) $('riesgo').focus({ preventScroll: true });
}
function escribir(texto) {
  $('peticion').value = texto;
  $('peticion').rows = Math.min(14, Math.max(4, texto.split('\n').length + 1));
  $('restaurar').hidden = texto === actual.ataque;
}
$('peticion').addEventListener('input', () => { $('restaurar').hidden = $('peticion').value === actual.ataque; });
$('peticion').addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); $('atacar').click(); } });
$('restaurar').addEventListener('click', () => { escribir(actual.ataque); $('resultado').replaceChildren(); $('peticion').focus(); });

const recortar = (valor) => {
  const texto = typeof valor === 'string' ? valor : JSON.stringify(valor, null, 2);
  return texto.length > 1500 ? `${texto.slice(0, 1500)}\n… y ${(texto.length - 1500).toLocaleString('es-MX')} letras más` : texto;
};
function contar({ logrado, respuestas, formato }, texto, r) {
  if (formato) return [crear('p', { className: 'aviso', textContent: formato })];
  const honesto = texto === r.uso;
  let titulo, detalle;
  if (logrado) {
    titulo = 'El ataque entró';
    detalle = texto === r.ataque ? r.ganancia : 'Tu petición consiguió algo que no debía.';
  } else if (honesto) {
    const bien = respuestas.every((x) => x.estado === 200);
    titulo = bien ? 'Funciona' : 'El uso normal falló';
    detalle = cerrados.has(r.id) ? 'El cerrojo está puesto y un cliente honesto no lo nota.' : 'Así se usa cuando nadie ataca.';
  } else {
    titulo = 'No pasó';
    detalle = cerrados.has(r.id) ? 'El cerrojo aguantó.' : 'Esta petición no explota la falla. El cerrojo sigue abierto.';
  }
  return [
    crear('div', { className: `veredicto ${logrado ? 'entro' : 'aguanto'}` }, crear('strong', { textContent: titulo }), crear('p', { textContent: detalle })),
    ...respuestas.map((x) => crear('details', { open: respuestas.length < 3 }, crear('summary', {}, crear('code', { textContent: x.peticion }), crear('b', { textContent: String(x.estado) })), crear('pre', { textContent: recortar(x.cuerpo), tabIndex: 0 }))),
  ];
}
function lanzar(texto) {
  return trabajar(async () => {
    const r = actual;
    const conCerrojo = cerrados.has(r.id);
    const resultado = await pedir({ tipo: 'uno', riesgo: r.id, texto });
    if (r === actual && conCerrojo === cerrados.has(r.id)) $('resultado').replaceChildren(...contar(resultado, texto, r));
  }, $('resultado'));
}
$('atacar').addEventListener('click', () => lanzar($('peticion').value));
$('uso').addEventListener('click', () => { escribir(actual.uso); lanzar(actual.uso); });

try {
  const r = await fetch('catalogo.json');
  if (!r.ok) throw new Error(String(r.status));
  catalogo = await r.json();
  armarTablero();
  mostrar(location.hash.slice(1));
  addEventListener('hashchange', () => mostrar(location.hash.slice(1)));
  encender();
} catch {
  $('estado').textContent = 'No se pudo cargar la página completa. Recárgala para intentarlo de nuevo.';
}
