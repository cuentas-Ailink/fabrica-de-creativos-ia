---
name: revisar-lote
description: Revisa un lote de creativos antes de entregarlo - legibilidad, faltas, contraste, texto demasiado largo, coherencia y reglas de Meta (sin promesas de salud ni rasgos personales) - y lo corrige. Úsala después de generar-lote o cuando pidan «revisa el lote», «¿está listo para entregar?».
---

# Revisar el lote

Primero mide un programa; después miras tú. Nunca des por bueno un lote de cabeza.

## 1. Lo que mide el programa
```
python3 herramientas/revisar_lote.py clientes/<cliente>/lotes/<fecha>
```
Escribe `revision.json`. Comprueba: campos que faltan, largos de Meta (titular 40, texto principal 125, descripción 30), botón válido, contraste WCAG de cada fondo usado, palabras y promesas que Meta rechaza en salud y bienestar, rasgos personales («¿tienes…?», «tu sobrepeso»), palabras que el kit prohíbe, precios que no están en `cliente.md`, «¿?» y «¡!» sin pareja, espacios de más, mayúsculas, emojis, huecos sin rellenar, contenido de ejemplo, datos con fecha y, si se ha generado, el texto que no cabe (encogido por debajo del 62 % o desbordado) y el que cae en la zona tapada de las historias.

- **Errores:** se corrigen siempre.
- **Avisos:** se corrigen si se puede; los que no dependen de ti (contenido de ejemplo, datos con fecha) quedan para una persona y van en el resumen.

## 2. Lo que miras tú
Abre las piezas (los PNG con la herramienta de leer imágenes, o la galería) y repasa:
1. **Se entiende en 2 segundos**, en pequeño, como en el móvil. Si el titular necesita leerse dos veces, acórtalo.
2. **Faltas y erratas**, también de tildes («máquina», «más», «tú»).
3. **Coherencia del lote:** los mismos datos en todas las piezas (precios, número de personas, nombres). Si una pieza dice «con nosotras» y otra «no es solo para mujeres», elige una.
4. **Voz del kit:** suena como los ejemplos «bien» del kit, no como los «mal».
5. **Reglas de Meta con criterio:** el programa solo pilla palabras. Mira también lo que se insinúa: nada de cuerpos, nada de «cura», nada de presión («última oportunidad») sin dato real.
6. **Que cada pieza tenga una idea.** Si una pieza dice tres cosas, quita dos.
7. **Que el texto del anuncio no repita la imagen palabra por palabra:** la completa.

## 3. Corrige y apunta
- Corrige en `lote.json`. Por cada cambio, añade una entrada en `revision_claude`:
  `{"id": "C05", "campo": "Texto de la imagen", "antes": "…", "despues": "…", "motivo": "…"}`
  La galería las enseña en «Revisión → Corregido por Claude».
- Si el problema es de la plantilla (algo que se monta, un recorte feo), no lo arregles en el lote: dilo en el resumen para que se cambie la fábrica.
- Vuelve a generar (`python3 herramientas/generar_lote.py clientes/<cliente>`) y repite hasta 0 errores.

## 4. Al terminar
Di en 3 líneas cuántas comprobaciones han pasado, qué has corregido y qué queda para una persona antes de publicar.
