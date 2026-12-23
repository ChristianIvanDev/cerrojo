import AxeBuilder from '@axe-core/playwright';
import { expect, test } from '@playwright/test';

// Firefox avisa de una instrucción vieja en el WebAssembly de Pyodide. No depende de este código.
const AVISO_DE_PYODIDE = "The WebAssembly exception handling 'try' instruction is deprecated";
const fallas = new WeakMap();
test.beforeEach(async ({ page, baseURL }) => {
  const lista = [];
  fallas.set(page, lista);
  page.on('pageerror', (e) => lista.push(String(e)));
  page.on('console', (m) => ['error', 'warning'].includes(m.type()) && !m.text().includes(AVISO_DE_PYODIDE) && lista.push(m.text()));
  page.on('request', (r) => new URL(r.url()).origin !== new URL(baseURL).origin && lista.push(`Salió a ${r.url()}`));
});
test.afterEach(({ page }) => expect(fallas.get(page)).toEqual([]));

async function entrar(page, ruta = '') {
  await page.goto(`./${ruta}`);
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Aceptar y continuar' }).click();
  await expect(page.locator('#estado')).toHaveText('La API está encendida.', { timeout: 40_000 });
}
const veredicto = (page) => page.locator('.veredicto strong');

test('pide aceptar las condiciones y lo recuerda', async ({ page }) => {
  await page.goto('./');
  await expect(page.getByRole('dialog')).toBeVisible();
  await page.keyboard.press('Escape');
  await page.keyboard.press('Escape');
  await expect(page.getByRole('dialog')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Aceptar y continuar' })).toBeDisabled();
  await page.getByRole('checkbox').check();
  await page.getByRole('button', { name: 'Aceptar y continuar' }).click();
  await expect(page.locator('#estado')).toHaveText('La API está encendida.', { timeout: 40_000 });
  await page.reload();
  await expect(page.locator('#estado')).toHaveText('La API está encendida.', { timeout: 40_000 });
  await expect(page.locator('#titulo-riesgo')).not.toBeEmpty();
  await expect(page.getByRole('dialog')).toBeHidden();
});

test('si se corta una descarga lo dice y se puede reintentar', async ({ context }) => {
  await Promise.all(['pyodide.asm.wasm', 'python_stdlib.zip', 'pyodide.mjs', 'fastapi', 'cerrojo.zip'].map(async (archivo) => {
    const page = await context.newPage();
    let corte = true;
    await page.route((u) => u.pathname.includes(archivo), (r) => (corte ? r.abort() : r.continue()));
    await page.goto('./');
    await page.getByRole('checkbox').check();
    await page.getByRole('button', { name: 'Aceptar y continuar' }).click();
    await expect(page.locator('#estado'), archivo).toContainText('No se pudo encender la API', { timeout: 20_000 });
    await expect(page.getByRole('button', { name: 'Atacar', exact: true })).toBeDisabled();
    corte = false;
    await page.getByRole('button', { name: 'Intentar de nuevo' }).click();
    await expect(page.locator('#estado'), archivo).toHaveText('La API está encendida.', { timeout: 40_000 });
  }));
});

test('atacar, cerrar y volver a atacar', async ({ page }) => {
  await entrar(page);
  await page.getByRole('button', { name: 'Atacar', exact: true }).click();
  await expect(veredicto(page)).toHaveText('El ataque entró');
  await expect(page.locator('#resultado')).toContainText('Hugo Paz');
  await page.getByRole('switch', { name: 'Cerrojo 1:' }).click();
  await expect(page.locator('#resultado')).toBeEmpty();
  await page.getByRole('button', { name: 'Atacar', exact: true }).click();
  await expect(veredicto(page)).toHaveText('No pasó');
  await expect(page.locator('#resultado')).not.toContainText('Hugo Paz');
  await page.getByRole('button', { name: 'Probar el uso normal' }).click();
  await expect(veredicto(page)).toHaveText('Funciona');
});

test('los diez entran abiertos y ninguno cerrado', async ({ page }) => {
  await entrar(page);
  await page.getByRole('button', { name: 'Lanzar los diez ataques' }).click();
  await expect(page.locator('#resumen')).toHaveText('Entraron 10 de 10. El uso normal sigue funcionando.');
  await page.getByRole('button', { name: 'Cerrar todos' }).click();
  await page.getByRole('switch', { name: 'Cerrojo 7:' }).click();
  await page.getByRole('button', { name: 'Lanzar los diez ataques' }).click();
  await expect(page.locator('#resumen')).toHaveText('Entró 1 ataque. El uso normal sigue funcionando.');
  await expect(page.locator('[data-id="api7"] .marca-ataque')).toHaveText('Entró');
  await expect(page.locator('.marca-ataque', { hasText: 'No pasó' })).toHaveCount(9);
});

test('una petición propia, una mal escrita y una con HTML', async ({ page }) => {
  await entrar(page, '#api7');
  const caja = page.getByLabel('Petición', { exact: true });
  await caja.fill('POST /avisos/probar\nAuthorization: Bearer {{beto}}\n\n{"url": "http://disfraz.ejemplo/"}');
  await caja.press('Control+Enter');
  await expect(page.locator('.veredicto')).toContainText('Tu petición consiguió algo que no debía.');
  await caja.fill('hola');
  await page.getByRole('button', { name: 'Atacar', exact: true }).click();
  await expect(page.locator('.aviso')).toContainText('No entiendo «hola»');
  await caja.fill('POST /pagos\nAuthorization: Bearer {{ana}}\n\n{"servicio": "<img src=x onerror=alert(1)>"}');
  await page.getByRole('button', { name: 'Atacar', exact: true }).click();
  await expect(page.locator('#resultado')).toContainText('<img src=x');
  expect(await page.locator('#resultado img').count()).toBe(0);
  await page.getByRole('button', { name: 'Volver a la original' }).click();
  await expect(caja).toHaveValue(/10\.0\.0\.5/);
});

test('cada riesgo se abre con su enlace y enseña los dos códigos', async ({ page }) => {
  await entrar(page, '#api10');
  await expect(page.locator('#titulo-riesgo')).toHaveText('Creerle todo al proveedor');
  for (let n = 1; n <= 10; n++) {
    await page.locator(`[data-id="api${n}"] .elegir`).click();
    await expect(page.locator('#norma')).toContainText(`API${n}:2023`);
    await expect(page.locator('#abierto')).toContainText('def abierto(');
    await expect(page.locator('#cerrado')).toContainText('def cerrado(');
  }
});

test('accesible y sin desbordes en claro y oscuro', async ({ page }) => {
  await entrar(page);
  await page.getByRole('switch', { name: 'Cerrojo 2:' }).click();
  await page.getByRole('button', { name: 'Lanzar los diez ataques' }).click();
  await expect(page.locator('.marca-ataque', { hasText: 'Entró' })).toHaveCount(9);
  await page.getByRole('button', { name: 'Atacar', exact: true }).click();
  await expect(veredicto(page)).toBeVisible();
  for (const colorScheme of ['light', 'dark']) {
    await page.emulateMedia({ colorScheme, reducedMotion: 'reduce' });
    await page.waitForTimeout(300);
    const { violations } = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']).analyze();
    expect(violations.map((v) => [v.id, v.nodes.map((x) => x.html.slice(0, 120))])).toEqual([]);
  }
  for (const width of [320, 390, 768, 1280]) {
    await page.setViewportSize({ width, height: 800 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), `${width}`).toBeLessThanOrEqual(0);
  }
});
