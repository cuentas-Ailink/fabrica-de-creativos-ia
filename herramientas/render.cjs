// Render rápido con Playwright (opcional: solo si ya está instalado, como en la nube de Claude).
// Lo lanza generar_lote.py. Uso: node herramientas/render.cjs <galeria.html> <trabajos.json> <carpeta_salida> [paralelo]
// Abre la galería una vez por pestaña y fotografía cada pieza a su tamaño real.
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

(async () => {
  const [galeria, trabajosRuta, salida, par] = process.argv.slice(2);
  const trabajos = JSON.parse(fs.readFileSync(trabajosRuta, 'utf8'));
  const paralelo = Math.max(1, Math.min(+par || 4, trabajos.length));
  const navegador = await chromium.launch();
  const url = 'file://' + path.resolve(galeria) + '?render=1';
  const medidas = {};
  const errores = [];
  let siguiente = 0;
  async function trabajador() {
    const pag = await navegador.newPage({ viewport: { width: 1080, height: 1080 }, deviceScaleFactor: 1 });
    pag.on('pageerror', (e) => errores.push(String(e)));
    await pag.goto(url);
    await pag.waitForFunction(() => document.body.dataset.listo === '1');
    while (siguiente < trabajos.length) {
      const t = trabajos[siguiente++];
      await pag.setViewportSize({ width: t.w, height: t.h });
      const m = await pag.evaluate(([id, f, l]) => window.mostrarSolo(id, f, l), [t.id, t.formato, t.lamina]);
      medidas[t.id + '|' + t.formato + '|' + t.lamina] = m;
      const destino = path.join(salida, t.archivo);
      fs.mkdirSync(path.dirname(destino), { recursive: true });
      await pag.screenshot({ path: destino, clip: { x: 0, y: 0, width: t.w, height: t.h } });
    }
    await pag.close();
  }
  await Promise.all(Array.from({ length: paralelo }, trabajador));
  await navegador.close();
  fs.writeFileSync(path.join(salida, 'medidas.json'), JSON.stringify(medidas, null, 1));
  if (errores.length) { console.error(errores.join('\n')); process.exit(1); }
})().catch((e) => { console.error(e.message || e); process.exit(1); });
