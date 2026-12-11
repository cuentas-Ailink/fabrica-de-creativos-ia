---
name: videos-9-16
description: Monta vídeos 9:16 para Reels e historias de un cliente - parte de un anuncio ganador de la competencia, pone la imagen (clip o foto real) y encima, siempre del kit, el logo, las letras, el precio y el cierre con Remotion. Úsala con «haz vídeos», «anuncios en vídeo», «reels para Meta», «vídeo 9:16» o cuando la competencia del cliente gane con vídeo.
---

# Vídeos 9:16 (Reels e historias)

La mayoría de los anuncios que más aguantan en la Biblioteca de anuncios son vídeo. La fábrica los hace en dos capas: **la imagen** (un clip o una foto real) y **la marca encima** (logo, letras, precio y cierre), que monta `herramientas/video.py` con Remotion desde el kit. La IA nunca escribe texto ni dibuja el logo: lo hace mal.

Aplica también `diseno-grafico`, `arquitectura-de-conversion` y `creativos-que-funcionan`.

## 1. Referencia: un anuncio ganador de la competencia

Cada vídeo parte de un anuncio concreto de `clientes/<cliente>/competencia/<fecha>/anuncios.json` (skill `competencia`): de los que llevan más tiempo activos y, a poder ser, en vídeo. Toma la idea y llévala al terreno de la marca (su tono, su producto, su precio). Nunca copies su texto. Apunta la referencia en `"competencia": ["A8"]` y la idea en `"idea"`.

## 2. La imagen, por este orden

1. **Fotos reales del cliente** (`fotos/`) o sus propios vídeos. Gratis. Una foto con zoom y cortes rápidos ya es un buen vídeo.
2. **Clips hechos con IA**, solo si la persona lo pide y da el OK a cada tanda (es de pago, con su cuenta). La receta que funciona es la de **proceso**, plano a plano (como Machaka): varios planos cortos de cocina o de taller, de la materia prima al producto acabado, en lugar de un solo clip largo.
   - **Una imagen nueva por plano**, con un modelo de foto de producto (GPT Image 2.6 en Higgsfield, alta, 2K, 9:16) **usando las fotos reales del cliente como referencia** del producto. Nunca una sola imagen reciclada en todos los vídeos: se nota.
   - De imagen a vídeo con Kling 3.0 pro, 4 s por plano, 9:16, `"sound": "off"` (escrito así: con `false` sale con sonido, que cuesta más). Movimiento sencillo y físico: caer, fundirse, aplastar, humo, un acercamiento lento.
   - **La acción la hace una herramienta** (espátula, prensa, cuchillo), no una mano: las manos generadas se ven falsas. **Nunca caras generadas.** Sin letras ni logos en la imagen.
   - Guarda clips y fotogramas en `clientes/<cliente>/videos/` y apúntalos en su `CREDITOS.md` (qué se ve, con qué modelo, desde qué foto). En el vídeo, `"ia": true`.
   - Los fotogramas de partida sirven también de foto en los estáticos del mismo cliente (así no se repiten siempre las mismas fotos): esas piezas llevan `"ia": true` en el lote.
   - Coste orientativo (Higgsfield, diciembre de 2026): 2 créditos por imagen y 6 por plano de 4 s sin sonido; un vídeo de 6 planos, unos 48.

## 3. Escribe `lotes/<fecha>/videos.json`

```json
{"cliente": "mala-pinta", "fecha": "2026-12-11", "url": "https://…",
 "videos": [{
   "id": "V01", "angulo": "objecion", "ia": true, "competencia": ["A8"], "idea": "…",
   "escenas": [
     {"tipo": "clip", "src": "videos/proceso-3-cheddar.mp4", "dura": 2.6, "desde_clip": 0.4, "posicion": "arriba",
      "lineas": [{"texto": "Tiene *mala pinta*.", "desde": 0.1}]},
     {"tipo": "clip", "src": "videos/proceso-6-emplatado.mp4", "dura": 3, "posicion": "arriba",
      "lineas": [{"texto": "Sabe a gloria.", "desde": 0.2}]}],
   "cierre": {"dura": 3, "antetitulo": "Doble smash", "titular": "Dos carnes. Doble cheddar.", "precio": "10,90 €",
              "cta": "Pide tu doble", "pie": "@usuario", "foto": "videos/proceso-5-montaje.jpg"},
   "anuncio": {"texto_principal": "…", "titular": "…", "descripcion": "…", "cta": "Pedir ahora"}}]}
```

- **Escenas**: `clip` (un vídeo del cliente o de IA; `desde_clip` dice desde qué segundo, `velocidad` lo frena o acelera), `foto` (id de una foto del kit o ruta, con `zoom`: entra, sale, golpe o quieto) o `color` (`fondo`: fondo, texto, primario, secundario o claro). `posicion`: arriba, centro o abajo. `oscurecer` (0 a 1) pone sombra detrás del texto.
- **Líneas**: `desde` en segundos dentro de la escena; `*palabra*` va en caja con el color de la marca; `cuerpo: true` para una línea de texto normal (listas).
- **El gancho, antes del segundo 1.** De 6 a 15 s en total. Un mensaje por vídeo y pocas palabras: tiene que entenderse sin sonido.
- **Cierre**: la marca, el producto, el precio (solo uno de `cliente.md`), un botón y, si hay, una foto del producto que llena la franja de abajo (la tapan los botones de Reels: ahí nunca va texto).
- El texto queda siempre dentro de la zona segura de Reels (fuera del 14 % de arriba y del 35 % de abajo): lo hace la plantilla.

## 4. Revisa y monta

```
python3 herramientas/video.py clientes/<cliente> --comprobar
python3 herramientas/video.py clientes/<cliente>
```

`--comprobar` mide lo que no se deja a ojo: precios que no están en `cliente.md`, reglas de Meta, palabras que la marca no usa, largos del anuncio, duración, gancho tarde, clip de IA sin marcar. Corrige hasta que no quede ningún error. La primera vez instala Remotion en `video/` (necesita Node.js 18 o superior).

Deja en `lotes/<fecha>/video/`: cada `Vxx.mp4` (1080 × 1920, 30 fps, sin sonido), su imagen fija, `textos-de-los-videos.csv` para Meta y `videos.html` para enseñarlos al cliente.

## 5. Mira cada vídeo

Saca fotogramas (`ffmpeg -ss 1 -i V01.mp4 -frames:v 1 f.jpg`) y comprueba: se lee el gancho en el primer segundo, el texto no pisa el producto, la caja no tapa nada, el cierre se ve completo y no hay caras generadas ni letras raras en el clip. Si algo falla, cambia `videos.json` y vuelve a montar.

## 6. Resume en 4 líneas

Cuántos vídeos, de qué anuncio parte cada uno, cuáles llevan IA (Meta puede marcarlos como «Hecho con IA») y dónde están.

Remotion es gratis para personas y empresas de hasta 3 trabajadores; a partir de ahí pide licencia de empresa (remotion.dev/license).
