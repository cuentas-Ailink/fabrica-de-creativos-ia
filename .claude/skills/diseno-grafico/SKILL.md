---
name: diseno-grafico
description: Criterio de diseño gráfico que se aplica SIEMPRE, en cualquier negocio, antes de generar y al revisar cualquier pieza (logo, direcciones, posts, historias, fachada, manual, web, creativos) - jerarquía visual, retícula, escala tipográfica, color con intención, espacio negativo y la lista anti-IA. Úsala sin que nadie la pida cada vez que vayas a crear, cambiar o dar por buena una pieza visual.
---

# Diseño gráfico: el suelo de calidad de todo lo que sale

Esta skill no es para un sector: vale igual para un estudio de pilates, una barbería, un taller mecánico, una cafetería o una tienda. Se usa **dos veces**: antes de decidir (para elegir bien) y después de generar (para puntuar con la lista del final). Una pieza que no pasa la puntuación no se entrega.

## 1. Un protagonista por pieza

Cada pieza tiene **una** cosa que se ve primero: una foto, un titular o un número. Todo lo demás está claramente por debajo.

- Diferencia de tamaño entre el protagonista y lo siguiente: **al menos 2,5 veces** (titular de 120 px → texto de apoyo de 40-48 px como mucho).
- Recorrido de lectura en **Z** para piezas con poco texto (arriba izquierda → arriba derecha → diagonal → abajo derecha, donde va la acción) y en **F** para piezas con lista (horario, precios, carta).
- Máximo **tres niveles** de texto por pieza: titular, apoyo, detalle.

Bien: post con la foto a sangre arriba y debajo «Grupos de cinco.» a 128 px; el resto, a 40 px o menos.
Mal: titular, subtítulo, precio, logo grande, tres iconos y un sello, todos a tamaños parecidos.

## 2. Retícula y márgenes

- Margen exterior de las piezas cuadradas o 4:5: **6-8 % del ancho** (72-88 px en 1080). En historias, además, las zonas seguras: 250 px arriba y 340 px abajo sin texto ni botones.
- Todo se alinea a **un solo eje** por pieza (la izquierda del margen, o el centro si la dirección es centrada). Nada «flotando» a medio camino.
- Espaciado en una escala fija (8 · 16 · 24 · 40 · 64 · 104). Un hueco grande separa grupos; uno pequeño une lo que va junto.
- Alineación **óptica**, no matemática: las letras redondas y los triángulos sobresalen un poco; los números de precio grandes se acercan a su símbolo de moneda.

## 3. Tipografía

- Escala con razón de 1,4-1,6 entre niveles. Nada de cinco tamaños parecidos.
- Titulares con **carácter**: peso alto, interlineado apretado (0,92-1,05), espaciado ligeramente negativo en grotescas pesadas. El texto corrido, a 1,4-1,6 de interlineado y 45-75 caracteres por línea.
- **Pareja tipográfica** con contraste de función, no de capricho: una familia con personalidad para titulares y otra neutra y muy legible para leer; o **una sola familia** en dos anchos o pesos (suele ser lo más elegante).
- La elección sale del negocio y su brief, no del hábito. Ejemplos de razonamiento:
  - Taller mecánico: grotesca condensada y pesada (Archivo estrecha, Barlow Condensed, Oswald con moderación) → rotulación de taller, se lee de lejos.
  - Barbería de barrio: serif egipcia o de rótulo (Besley, Zilla Slab, Alfa Slab One solo para titulares) + grotesca sobria.
  - Cafetería de especialidad: grotesca humanista cálida (Instrument Sans, Figtree) o una serif de texto con oficio (Newsreader) — nunca porque sí.
  - Tienda de diseño: grotesca neutra con un solo peso fuerte y mucho aire.
- Prohibido: cursivas, más de dos familias, texto en mayúsculas de más de cinco palabras, letras estiradas o con sombras.

## 4. Color con intención (60-30-10)

- **60 %** fondo y superficies, **30 %** el color profundo (texto, bloques fuertes), **10 %** acento. El **color de acción** (el rol `primario`) se reserva para la llamada a la acción y, como mucho, otro detalle por pieza.
- Si hay botón en la pieza, el logo va en una tinta (o en la versión que no use el color de acción) para que la acción sea lo único de ese color.
- Contraste medido por programa (`herramientas/revisar_lote.py` en la fábrica; `herramientas/contraste.py` en el kit de marca): 4,5 : 1 para texto; 3 : 1 solo para titulares de 24 px o más; el botón contra su fondo, 3 : 1 como mínimo.
- La paleta sale del sitio y del oficio (el rojo de un muelle, el verde de una persiana, el amarillo de un mono de trabajo, el café tostado), no de una tendencia.

## 5. Espacio negativo y tensión

- El aire es parte del diseño: al menos un **30 %** de cada pieza sin nada.
- Una composición con tensión (algo grande cerca de un borde, una foto que corta, un bloque de color que ocupa un tercio) vence a la simetría perfecta y centrada.
- Una foto buena, grande. Mejor una foto a sangre que tres pequeñas.

## 6. Coherencia de sistema

Las piezas de un mismo kit o lote se reconocen sin el logo: mismo margen, misma escala, mismo tratamiento de foto, mismo grafismo (las cinco barras, la baldosa, la retícula…), mismo tipo de botón y de esquinas. **Variedad de composición, sí; variedad de reglas, no.**

## 7. Lista anti-IA (si aparece, se corrige)

Estas son las señales que hacen que algo «parezca hecho con IA». Ninguna es un valor por defecto en este sistema:

1. Paleta crema/beige + terracota + verde salvia u oliva «porque es cálida».
2. Una serif suave de titulares (tipo Fraunces, Playfair) en todo, a peso 400, sin motivo en el brief.
3. Todo centrado y simétrico, sin una sola tensión.
4. Mismas sombras suaves y mismos radios grandes en todo (tarjetas flotando con sombra difusa).
5. Ilustraciones de línea genéricas (una silueta, una hoja, una ola, un sol) en lugar de fotos o de un grafismo propio.
6. Emojis como iconos o decoración.
7. Degradados morados o azul-violeta, texto con degradado, brillos.
8. Texto de relleno («Bienestar para tu cuerpo y mente», «Descubre la diferencia»): todo texto dice algo concreto (cifras, sitio, precio, plazo).
9. Simetría perfecta sin jerarquía: tres columnas iguales con icono + título + frase.
10. Iconos de stock (casita, sobre, teléfono gordo) de grosores mezclados. Si hacen falta, trazo fino de 1,5 y el mismo set.
11. Etiquetas en mayúsculas espaciadas encima de cada título («NUESTROS SERVICIOS») y números de sección decorativos (01, 02…).
12. Fotos de banco de imágenes o con aspecto de catálogo (sonrisas a cámara, fondos perfectos, playas). Fotos del sitio y de la gente real, con permiso.
13. Fondos con manchas difuminadas, «blobs», mallas de gradiente.
14. Un logo que es un círculo con iniciales escritas con una fuente.

## 8. Puntuación (antes de entregar)

Puntúa cada pieza de 0 a 2 en cada punto (0 = no, 1 = a medias, 2 = sí). **Mínimo para entregar: 16 de 20 y ningún 0 en los puntos 1, 4 y 9.**

| # | Pregunta | 0-2 |
|---|---|---|
| 1 | ¿Hay un solo protagonista y se ve en un segundo? | |
| 2 | ¿El recorrido de lectura acaba en la acción (o en el dato que importa)? | |
| 3 | ¿Todo se alinea a un eje y respeta márgenes y zonas seguras? | |
| 4 | ¿Se lee a tamaño de móvil (texto de 30 px o más en una pieza de 1080)? | |
| 5 | ¿La escala tipográfica tiene saltos claros (2,5× entre protagonista y apoyo)? | |
| 6 | ¿El color de acción solo está en la acción? | |
| 7 | ¿Hay aire (≥ 30 %) y alguna tensión en la composición? | |
| 8 | ¿Se reconoce como del sistema sin mirar el logo? | |
| 9 | ¿Cero señales de la lista anti-IA? | |
| 10 | ¿Todo el texto es concreto y verdadero (sin datos inventados)? | |

Apunta la puntuación en el resumen o en la revisión del lote. Si algo baja de 2, di qué has cambiado.
