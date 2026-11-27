---
name: revisar-lote
description: Revisa un lote de creativos antes de entregarlo - legibilidad, faltas, contraste, texto demasiado largo, coherencia y reglas de Meta (sin promesas de salud ni rasgos personales) - y lo corrige. Úsala después de generar-lote o cuando pidan «revisa el lote», «¿está listo para entregar?».
---

# Revisar el lote

Primero mide un programa; después miras tú. Nunca des por bueno un lote de cabeza. Para mirar, carga las skills `diseno-grafico` (con su lista anti-IA), `arquitectura-de-conversion` y `creativos-que-funcionan` (mínimo 16 de 20), y puntúa con sus tablas: una pieza que no llega al mínimo se corrige.

## 1. Lo que mide el programa
```
python3 herramientas/revisar_lote.py clientes/<cliente>/lotes/<fecha>
```
Escribe `revision.json`. Comprueba: campos que faltan, largos de Meta (titular 40, texto principal 125, descripción 30), botón válido, contraste WCAG de cada fondo usado, palabras y promesas que Meta rechaza en salud y bienestar, rasgos personales («¿tienes…?», «tu sobrepeso»), palabras que el kit prohíbe, precios que no están en `cliente.md`, «¿?» y «¡!» sin pareja, espacios de más, mayúsculas, emojis, huecos sin rellenar, contenido de ejemplo, datos con fecha y, si se ha generado, lo que mide en cada pieza renderizada: el texto que no cabe (encogido por debajo del 62 % o desbordado), el que cae en la zona tapada de las historias, **cuántas llamadas a la acción hay** (una; en el carrusel, una en total), **cuánto texto** (≤ 20 palabras o, si son más, ≤ 20 % de la superficie; error por encima del 40 %), **la letra más pequeña** (30 px como mínimo: en el móvil se ve a 11 px) y **el botón** (texto 4,5 : 1, botón contra su fondo 3 : 1, 96 px de alto). Si el kit no trae `estilo`, también lo avisa. En las piezas sin foto mide además (`creativos-que-funcionan`): el logo (140 × 40 px como mínimo), la jerarquía (la letra más grande, 2 veces la siguiente), el tamaño del protagonista, el contraste del texto más grande con su fondo y que el lote mezcle al menos dos lenguajes. Y da error si falta un recorte, si una foto de banco no tiene crédito o si se presenta como del cliente («nuestro taller»); avisa si una metáfora no la ha elegido nadie y si un recorte tiene el borde dudoso («repasar recorte en Photoroom»).

- **Errores:** se corrigen siempre.
- **Avisos:** se corrigen si se puede; los que no dependen de ti (contenido de ejemplo, datos con fecha) quedan para una persona y van en el resumen.

## 2. Lo que miras tú
Abre las piezas (los PNG con la herramienta de leer imágenes, o la galería) y repasa:
1. **Se entiende en 2 segundos**, en pequeño, como en el móvil (pestaña «En el móvil» de la galería). Si el titular necesita leerse dos veces, acórtalo.
2. **¿Parece IA?** Repasa la lista anti-IA de `diseno-grafico`: fotos de banco, dibujos de línea, degradados, todo centrado, la misma serif suave de siempre, emojis, frases de relleno. Si una pieza podría ser de cualquier negocio, no vale.
3. **Las fotos:** que el recorte no corte caras ni manos (si lo hace, `"foco": [x, y]` en el concepto) y que no haya texto encima de partes cargadas de la foto.
4. **Faltas y erratas**, también de tildes («máquina», «más», «tú»).
5. **Coherencia del lote:** los mismos datos en todas las piezas (precios, número de personas, nombres). Si una pieza dice «con nosotras» y otra «no es solo para mujeres», elige una.
6. **Voz del kit:** suena como los ejemplos «bien» del kit, no como los «mal».
7. **Reglas de Meta con criterio:** el programa solo pilla palabras. Mira también lo que se insinúa: nada de cuerpos, nada de «cura», nada de presión («última oportunidad») sin dato real.
8. **Que cada pieza tenga una idea.** Si una pieza dice tres cosas, quita dos.
9. **Que el texto del anuncio no repita la imagen palabra por palabra:** la completa.

## 3. Corrige y apunta
- Corrige en `lote.json`. Por cada cambio, añade una entrada en `revision_claude`:
  `{"id": "C05", "campo": "Texto de la imagen", "antes": "…", "despues": "…", "motivo": "…"}`
  La galería las enseña en «Revisión → Corregido por Claude».
- Si el problema es de la plantilla (algo que se monta, un recorte feo), no lo arregles en el lote: dilo en el resumen para que se cambie la fábrica.
- Vuelve a generar (`python3 herramientas/generar_lote.py clientes/<cliente>`) y repite hasta 0 errores.

## 4. Al terminar
Di en 3 líneas cuántas comprobaciones han pasado, qué has corregido y qué queda para una persona antes de publicar.
