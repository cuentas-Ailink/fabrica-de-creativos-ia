---
name: generar-lote
description: Genera el lote completo de creativos de un cliente (galería, PNG por formato y ángulo, textos-del-anuncio.csv y revisión) y lo revisa. Úsala cuando pidan «genera el lote», «haz los creativos de esta semana», «lote para <cliente>» o desde la tarea de cada noche.
---

# Generar el lote

Antes de generar, y al mirar el resultado, aplica las skills `diseno-grafico`, `arquitectura-de-conversion`, `creativos-que-funcionan` (lenguaje de cada pieza y su tabla de puntuación) y `ux-ui` (esta, para la galería que se enseña al cliente), aunque nadie las nombre.

1. **Cliente.** Si hay más de uno en `clientes/` y no lo han dicho, pregunta cuál (con botones).
2. **Textos.** Si no hay `lote.json` con fecha de hoy, usa antes la skill `angulos-y-textos`.
3. **Recortes (solo si el lote usa `producto` o una metáfora con objeto).** Si falta alguno en `clientes/<cliente>/fotos/recortes/`, hazlo antes: `python3 herramientas/recortar.py clientes/<cliente> <foto>` (gratis y en el ordenador). Si el programa dice «repasar recorte en Photoroom», pide a la persona que suba la foto original a https://www.photoroom.com/es/tools/background-remover (o a Canva), descargue el PNG y lo deje como `fotos/recortes/<id>.png`. `generar_lote.py` usa el recorte que haya y nunca lo rehace.
4. **Generar.** Ejecuta:
   ```
   python3 herramientas/generar_lote.py clientes/<cliente>
   ```
   Elige solo cómo hacer los PNG, del más rápido al más sencillo:
   - **Playwright**, si ya está instalado (en la nube de Claude, sí).
   - **Chrome sin ventana**: Google Chrome, Chromium, Edge o Brave instalados. No hay que instalar nada más. Es lo normal en un Mac.
   - **Sin motor**: deja `galeria.html` y la persona descarga los PNG desde ella con «Descargar PNG» (un ZIP ordenado por formato, con el CSV dentro). Funciona en Chrome, Edge y Brave.
   No instales nada por tu cuenta. Si no hay Chrome y la persona quiere los PNG automáticos, dile que instale Google Chrome (gratis) y vuelve a lanzarlo.
5. **Revisar.** Usa la skill `revisar-lote`. No des el lote por terminado con errores.
6. **Abrir.** En un Mac, `open clientes/<cliente>/lotes/<fecha>/galeria.html`. Dile qué mirar primero: «Revisión» (los avisos) y «En el móvil».
7. **Resumen**, 5 líneas como mucho: conceptos, creativos y PNG; formatos y ángulos; el tiempo medido que da el programa (no lo redondees a tu favor); los avisos que quedan para una persona (contenido de ejemplo, datos con fecha); dónde está todo.

## Cada noche
Si la persona quiere el lote hecho de noche, la tarea programada (paso 5 de `empezar`) lanza en esta carpeta: «Genera el lote de esta semana de <cliente>». Esta skill hace el resto. Por la mañana la persona abre la galería, revisa y entrega (el ZIP o la carpeta, y el CSV).

## Si prefiere hacerlo en Claude Design
También se puede montar en Claude Design, en vez de en esta carpeta:
1. Crea un sistema de diseño con el kit del cliente: sube `kit/kit.json`, el logo (`kit/logo/horizontal.svg`) y, si quiere, el manual de marca.
2. Sube `lote.json` (lo escribe la skill `angulos-y-textos` igual) y pide: «Haz un creativo por cada concepto de este lote, en los formatos que indica (1080×1080, 1080×1350, 1080×1920 y carrusel de 5), con la plantilla y el ángulo de cada uno».
3. Revisa allí cada pieza y expórtala en PNG.
Lo que no hace Claude Design por sí solo: la revisión automática (`revisar_lote.py`), el CSV para Meta ni el ZIP ordenado. Para eso, mejor esta carpeta. Las dos vías usan los mismos textos.

## Si algo falla
- «Hay errores en el lote»: el programa no genera si la revisión rápida encuentra errores. Corrige `lote.json` (skill `revisar-lote`) y vuelve a lanzarlo.
- «No encuentro Chrome…»: no hay navegador para los PNG. Abre la galería y descárgalos desde ella.
- Una plantilla sale rara: mira la pieza en la galería (pulsa para ampliar). Si el texto no cabe, la revisión lo dice: acórtalo.
