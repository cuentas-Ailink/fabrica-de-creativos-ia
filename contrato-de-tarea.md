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
- Cada pieza pasa por las skills `diseno-grafico` (lista anti-IA), `creativos-que-funcionan` (lenguaje visual y tabla de puntuación, mínimo 16 de 20) y `arquitectura-de-conversion`: una sola llamada a la acción, ≤ 20 palabras (o ≤ 20 % de la imagen), letra de 30 px como mínimo y botón con contraste. Lo medible lo mide `revisar_lote.py`.
- `revisar_lote.py` sale con 0 errores. Los avisos que quedan (contenido de ejemplo, datos con fecha) están en el resumen.
- Cada corrección que hace Claude en la revisión queda apuntada en `revision_claude` (antes, después y motivo).
- El número de PNG coincide con el de la galería y el del CSV.
- Los tiempos son los medidos (`tiempos.json`), no estimados.

## Límites
- No inventa precios, cifras, reseñas ni testimonios: todo sale de `cliente.md` o del kit.
- No promete resultados de salud, peso o cuerpo, ni habla de rasgos personales de quien lee.
- No lanza generaciones de imagen o vídeo de pago, ni usa APIs de pago para recortar (Photoroom, solo su web gratis y a mano).
- No presenta una foto de banco como del cliente (su local, su equipo, su trabajo o sus clientes).
- No publica en Meta ni en ninguna cuenta: deja el lote listo para que lo suba una persona.
- No cambia nada en una campaña (pausar, presupuesto, públicos): mide y propone; cada propuesta la aprueba una persona con su nombre y la aplica en el Administrador de anuncios.
- No inicia sesión en ninguna cuenta para mirar la competencia: usa la Biblioteca de anuncios de Meta, que es pública.

## Supuestos
- Fotos, por este orden: las del cliente (la mayoría de los conceptos las llevan); si no tiene, de un banco libre con licencia que lo permita (objetos, manos, herramientas, detalles; sin caras ni logos de otros), con su crédito en `fotos/banco/CREDITOS.md` y `"origen": "banco libre"`; si no, las piezas salen en los lenguajes sin foto (A letra enorme, B palabra en caja, C retícula y cifra, D metáfora), nunca con dibujos de línea, y se dice.
- La metáfora visual (D) sale de 3 propuestas: la elige una persona (`"elegida": true`).
- Si un concepto encaja en dos ángulos, se usa el que más falte en el lote.
- Si un dato tiene fecha (plazas, horarios), se marca con `caduca` y se avisa.

## Fallos
- Si falta el kit o `cliente.md`, para y dice qué falta y cómo conseguirlo.
- Si no hay forma de hacer los PNG en ese ordenador, deja la galería y explica cómo descargarlos desde ella.
- Si los datos de un cliente están rotos (un JSON mal escrito, un formato que no existe, una foto que falta), para con ese cliente y dice qué es y en qué línea.
- Las piezas nuevas se hacen aparte y solo se colocan cuando están todas: si el render se corta, el lote anterior queda entero. Nunca se entrega un lote a medias.
- Con varios clientes, si uno falla los demás siguen, y el resumen dice cuál ha fallado y por qué. Un cliente nunca usa ni pisa lo de otro.
