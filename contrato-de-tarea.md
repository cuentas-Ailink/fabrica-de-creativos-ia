# Contrato de tarea

Antes de cada lote, la fábrica se compromete a esto. Si algo no se cumple, lo dice en el resumen.

## Entrega
- `clientes/<cliente>/lotes/AAAA-MM-DD/` con:
  - `lote.json`: los ángulos, los textos y las correcciones de la revisión.
  - Los PNG ordenados por formato (`cuadrado/`, `vertical/`, `historia/`, `carrusel/`), con el ángulo en el nombre: `C03_oferta.png`.
  - `textos-del-anuncio.csv`: una fila por anuncio, con titular, texto principal, descripción, botón, enlace con UTM y archivos.
  - `galeria.html`: el lote para revisarlo y enseñarlo (doble clic). Desde ahí también se descargan los PNG en un ZIP.
  - `revision.json`: lo que ha comprobado el programa.
- Un resumen en el chat, en 5 líneas como mucho.

## Prueba
- Cada pieza pasa por las skills `diseno-grafico` (lista anti-IA) y `arquitectura-de-conversion`: una sola llamada a la acción, ≤ 20 palabras (o ≤ 20 % de la imagen), letra de 30 px como mínimo y botón con contraste. Lo medible lo mide `revisar_lote.py`.
- `revisar_lote.py` sale con 0 errores. Los avisos que quedan (contenido de ejemplo, datos con fecha) están en el resumen.
- Cada corrección que hace Claude en la revisión queda apuntada en `revision_claude` (antes, después y motivo).
- El número de PNG coincide con el de la galería y el del CSV.
- Los tiempos son los medidos (`tiempos.json`), no estimados.

## Límites
- No inventa precios, cifras, reseñas ni testimonios: todo sale de `cliente.md` o del kit.
- No promete resultados de salud, peso o cuerpo, ni habla de rasgos personales de quien lee.
- No lanza generaciones de imagen o vídeo de pago.
- No publica en Meta ni en ninguna cuenta: deja el lote listo para que lo suba una persona.

## Supuestos
- Si el cliente tiene fotos, la mayoría de los conceptos las llevan. Si no tiene, las piezas salen con un campo de color y el grafismo de su kit (nunca dibujos de línea ni fotos de banco) y se dice.
- Si un concepto encaja en dos ángulos, se usa el que más falte en el lote.
- Si un dato tiene fecha (plazas, horarios), se marca con `caduca` y se avisa.

## Fallos
- Si falta el kit o `cliente.md`, para y dice qué falta y cómo conseguirlo.
- Si no hay forma de hacer los PNG en ese ordenador, deja la galería y explica cómo descargarlos desde ella.
- Si algo se queda a medias, el resumen dice qué piezas faltan.
