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
2. **Un clip hecho con IA**, solo si la persona lo pide y da el OK a cada generación (es de pago, con su cuenta). Cómo:
   - Imagen de partida con un modelo de foto de producto (GPT Image 2.6 en Higgsfield, alta, 9:16) **a partir de una foto real del cliente**.
   - De imagen a vídeo con Kling 3.0 pro (5 s, 9:16, sin sonido): aguanta bien la física de la comida y los líquidos.
   - **Nunca caras generadas.** Como mucho una mano, un brazo o un torso. Sin letras ni logos en la imagen.
   - Guárdalo en `clientes/<cliente>/videos/` y apúntalo en su `CREDITOS.md` (qué se ve, con qué modelo, desde qué foto). En el vídeo, `"ia": true`.

## 3. Escribe `lotes/<fecha>/videos.json`

```json
{"cliente": "mala-pinta", "fecha": "2026-12-11", "url": "https://…",
 "videos": [{
   "id": "V01", "angulo": "objecion", "ia": true, "competencia": ["A8"], "idea": "…",
   "escenas": [
     {"tipo": "clip", "src": "videos/apreton.mp4", "dura": 5.5, "velocidad": 0.85, "posicion": "arriba",
      "lineas": [{"texto": "Tiene *mala pinta*.", "desde": 0.15}, {"texto": "Sabe a gloria.", "desde": 2.6}]}],
   "cierre": {"dura": 3, "antetitulo": "Doble smash", "titular": "Dos carnes. Doble cheddar.", "precio": "10,90 €",
              "cta": "Pide tu doble", "pie": "@usuario", "foto": "videos/apreton-inicio.jpg"},
   "anuncio": {"texto_principal": "…", "titular": "…", "descripcion": "…", "cta": "Pedir ahora"}}]}
```

- **Escenas**: `clip` (un vídeo del cliente), `foto` (id de una foto del kit o ruta, con `zoom`: entra, sale, golpe o quieto) o `color` (`fondo`: fondo, texto, primario, secundario o claro). `posicion`: arriba, centro o abajo. `oscurecer` (0 a 1) pone sombra detrás del texto.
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
