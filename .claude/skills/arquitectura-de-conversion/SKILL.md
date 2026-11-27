---
name: arquitectura-de-conversion
description: Estructura de las piezas que tienen que conseguir algo (anuncios, posts de oferta, historias, portada web) - gancho en 3 segundos, beneficio concreto, prueba, oferta y una sola llamada a la acción visible; un mensaje por pieza, legible a tamaño de feed y con las zonas seguras de historias y reels. Úsala siempre antes de escribir o maquetar una pieza con objetivo y al revisarla, en cualquier negocio.
---

# Arquitectura de la conversión

Una pieza con objetivo (que reserven, que escriban, que vengan) se lee en este orden y no en otro. Vale para un anuncio de 1080 × 1080, una historia, un post de oferta o la parte de arriba de una web.

## 1. La estructura

1. **Gancho (0-3 s)**: lo que hace parar el dedo. Una foto real con algo pasando, un número grande, una pregunta que el cliente se hace. Va arriba o es la propia foto.
2. **Beneficio concreto**: qué gana la persona, en sus palabras y con un dato. «Te corregimos en cada ejercicio» mejor que «Atención personalizada». «Cambio de aceite en 30 minutos, sin cita» mejor que «Servicio rápido».
3. **Prueba**: por qué creerlo. Una cifra verificable (años en el barrio, plazas por clase, valoración real con su número de reseñas), una cara, una opinión con nombre. Nunca inventada; si es de ejemplo, se dice.
4. **Oferta**: qué se consigue y cuánto cuesta ahora (primera clase 18 €, revisión gratis antes del viaje, corte + barba 22 €).
5. **Una llamada a la acción**: un solo botón o frase de acción, visible, con verbo concreto.

En una pieza pequeña (post, anuncio) caben gancho + beneficio + acción; la prueba y la oferta pueden ir en el texto del anuncio. En una historia o una web, caben las cinco.

## 2. Un mensaje por pieza

Una pieza, una idea. Si hay dos ideas (horario y precio), son dos piezas. Prueba: ¿se puede resumir la pieza en una frase de menos de diez palabras? Si no, sobra algo.

## 3. La llamada a la acción

- **Verbo concreto + objeto**: «Reserva tu clase de prueba», «Pide cita por WhatsApp», «Escríbenos», «Ven a probar el café». Nunca «Más información», «Saber más», «Haz clic aquí».
- **Una sola** por pieza (en una web, la misma repetida, nunca dos distintas compitiendo).
- Es el único elemento en el **color de acción** de la marca, con contraste de 4,5 : 1 para su texto y 3 : 1 contra el fondo.
- Tamaño de dedo: en una pieza de 1080 px, el botón mide al menos 96 px de alto; en web, 44-56 px.
- Va al final del recorrido de lectura (abajo, o abajo a la derecha en una Z).

## 4. Legibilidad a tamaño de feed

Una pieza de 1080 px se ve en el móvil a unos 390 px: todo se divide por 2,8.

- Texto mínimo en la imagen: **30 px** (≈ 11 px en pantalla). Titulares: 90-130 px.
- **Texto en la imagen: como mucho 20 palabras; si lleva más, que no ocupe más del 20 % de la superficie.** Lo demás, al texto del anuncio. (Un titular enorme de seis palabras está bien; una tabla de 45 palabras en letra pequeña, también si no pasa del 20 %; 45 palabras que llenan media imagen, no.)
- Nada de texto sobre partes cargadas de una foto: o hay un hueco liso, o va en un bloque de color.
- Prueba del pulgar: mira la pieza al 30 % de tamaño. Si no entiendes qué ofrece en 3 segundos, no está lista.

## 5. Zonas seguras

- **Historias y reels (1080 × 1920)**: nada importante en los 250 px de arriba (nombre de la cuenta) ni en los 340 px de abajo (barra de respuesta y botones). En reels, deja libres también 120 px a la derecha (iconos).
- **Feed 4:5 (1080 × 1350)**: en la rejilla del perfil se recorta a 3:4; deja el titular dentro del 85 % central.
- **Cuadrado (1080 × 1080)**: margen de 72 px; el botón nunca pegado al borde.

## 6. Cómo se ve en el feed

Antes de dar por buena una pieza, imagínala entre otras: ¿se distingue (un color de marca, una foto que no es de banco), o se funde con todo? Una pieza de marca se reconoce en la rejilla por su grafismo y su tratamiento de foto, no por un logo grande.

## 7. Ejemplos

Bien (anuncio de taller): foto real del mecánico con el coche en el elevador · «Revisión pre-ITV en 45 minutos» · «Desde 1998 en la calle Mayor» en el texto del anuncio · botón «Pide cita por WhatsApp».

Mal: fondo degradado, llave inglesa de stock, «¡Tu coche en las mejores manos!», tres botones («Llámanos», «Visítanos», «Más info»).

## 8. Puntuación

Cada punto, 0-2. **Mínimo 12 de 14 y ningún 0 en 1, 5 y 6.**

| # | Pregunta | 0-2 |
|---|---|---|
| 1 | ¿El gancho funciona en 3 segundos (foto real, número o pregunta)? | |
| 2 | ¿El beneficio es concreto y con un dato? | |
| 3 | ¿Hay prueba verdadera (en la pieza o en su texto)? | |
| 4 | ¿Una sola idea? | |
| 5 | ¿Una sola llamada a la acción, con verbo concreto, visible y en el color de acción? | |
| 6 | ¿Se lee al 30 % de tamaño (texto ≥ 30 px; ≤ 20 palabras o, si son más, ≤ 20 % de la superficie)? | |
| 7 | ¿Respeta las zonas seguras de su formato? | |

`revisar_lote.py` (en la fábrica de creativos) mide 5 y 6 con un programa en cada pieza renderizada: cuántas llamadas a la acción hay (una; en un carrusel, una en todo el carrusel), palabras y porcentaje de superficie con texto, la letra más pequeña (≥ 30 px), el contraste del texto del botón (4,5 : 1) y del botón contra lo que tiene detrás (3 : 1), y su alto (≥ 96 px).
