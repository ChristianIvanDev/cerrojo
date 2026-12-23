// Capturas del README y la vista previa al compartir. Antes: npm run armar y un servidor en el puerto 4353
import { chromium } from '@playwright/test';
const n = await chromium.launch({ channel: 'chrome' });
await Promise.all([['claro', 'light', 1280, 900, true], ['oscuro', 'dark', 390, 844, true], ['og', 'light', 1200, 630, false]].map(async ([nombre, colorScheme, width, height, fullPage]) => {
  const c = await n.newContext({ viewport: { width, height }, colorScheme, reducedMotion: 'reduce' });
  await c.addInitScript(() => localStorage.setItem('cerrojo:descargo:v1', 'si'));
  const p = await c.newPage();
  await p.goto('http://127.0.0.1:4353/');
  await p.locator('#todos:enabled').waitFor({ timeout: 40000 });
  for (const i of [2, 5, 7]) await p.getByRole('switch', { name: `Cerrojo ${i}:` }).click();
  await p.locator('#todos').click();
  await p.locator('#resumen', { hasText: 'Entraron' }).waitFor();
  await p.getByRole('button', { name: 'Atacar', exact: true }).click();
  await p.locator('.veredicto').waitFor();
  await p.evaluate(() => { scrollTo(0, 0); document.activeElement.blur(); });
  await p.waitForTimeout(300);
  await p.screenshot({ path: nombre === 'og' ? 'og.png' : `../docs/${nombre}.png`, fullPage });
}));
await n.close();
