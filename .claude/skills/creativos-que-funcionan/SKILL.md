---
name: creativos-que-funcionan
description: Criterio, con fuentes y medidas, para que un creativo de Meta Ads funcione en cualquier negocio, tenga fotos o no - qué lenguaje visual elegir según el kit y las fotos (con foto, A letra enorme, B palabra en caja, C retícula y cifra, D metáfora visual, E producto recortado), de dónde salen las fotos (del cliente, de un banco libre o ninguna) y la tabla de puntuación con su mínimo. Úsala siempre al escribir ángulos, al generar y al revisar un lote, aunque nadie la nombre.
---

# Creativos que funcionan

Complementa a `diseno-grafico` (jerarquía, color, lista anti-IA) y a `arquitectura-de-conversion` (gancho, una acción, 20 palabras, zonas seguras): no repite lo suyo. Aquí está **qué lenguaje visual toca a cada pieza**, sobre todo cuando el cliente no tiene fotos, y las medidas que lo hacen funcionar. Las fuentes, en `references/fuentes.md`. Cómo proponer metáforas y usar fotos de banco libre, en `references/metaforas-y-fotos.md`.

## 1. Las 10 reglas (con su medida)

| # | Regla | Medida | Lo mide |
| --- | --- | --- | --- |
| 1 | **Se entiende en menos de un segundo.** Los anuncios del móvil se reconocen en unos 0,4 s y la reacción llega antes de 0,7 s (MMA/Neurons; Realeyes). | Una idea por pieza. Titular del lenguaje A: 8 palabras como mucho. | revisión (aviso) y tú |
| 2 | **Un protagonista enorme.** Sin foto, el texto *es* la imagen: tiene que leerse con el pulgar moviéndose (Motion/Runneth, estáticos: titular de 2-3 palabras, grande). | La letra más grande, 2 veces o más la siguiente. Sin foto: protagonista de 110 px o más (A y B), 140 px o más si es una cifra o un horario (C). | `revisar_lote.py` (jerarquía) |
| 3 | **Diversidad de verdad, no variaciones.** Con Andromeda, Meta reparte mejor cuando los creativos son distintos de verdad; los casi iguales compiten entre sí (Meta Engineering, 2024; Jon Loomer; Social Media Today). Los ganadores son pocos (Motion 2026: un 5 % de los creativos se lleva el 55 % del gasto): hay que probar ideas distintas. | 5 ángulos o más por lote; sin foto, 2 lenguajes o más (A, B, C, D, E); ningún titular del anuncio repetido. | `revisar_lote.py` |
| 4 | **Poco texto en la imagen.** Meta quitó la regla del 20 % en 2020, pero sigue recomendando poco texto (Search Engine Journal; Orbee). | 20 palabras como mucho, o el 20 % de la superficie. Lo demás, al texto del anuncio. | `revisar_lote.py` |
| 5 | **Zonas seguras en 9:16.** Arriba (~14 %, el nombre) y abajo (20-35 %, el botón y la respuesta) lo tapa la interfaz (Billo, AdNabu y Madgicx, con la guía de Meta). | Nada de texto en los 250 px de arriba ni en los 340 px de abajo. | `revisar_lote.py` |
| 6 | **La marca, pronto y siempre igual.** Los activos distintivos (color, letra, logo) solo funcionan si se repiten (Ehrenberg-Bass vía CreativeX); el logo pequeño no se ve (Meta: marca en los primeros segundos). | Logo de 140 × 40 px como mínimo y no más de la mitad del ancho. Solo colores y letras del kit. | `revisar_lote.py` y tú |
| 7 | **Contraste.** WCAG 2.2: 4,5 : 1 el texto; 3 : 1 la letra grande y el botón. | El texto más grande de cada pieza contra su fondo, medido en el render. | `revisar_lote.py` |
| 8 | **Concreto mejor que ingenioso.** Las afirmaciones concretas (precio, plazo, cifra) ganan a las frases bonitas (Superside; Alex Cooper: «clear beats clever»; Virlo). | Cada pieza lleva un dato de `cliente.md` o una idea que se entiende sin explicar. La metáfora (D), solo si la elige una persona entre 3. | tú |
| 9 | **Una sola acción, con verbo.** Y lo importante delante: el tercio de abajo lo tapan (Jon Loomer). | Un botón por pieza (en el carrusel, uno en total). | `revisar_lote.py` |
| 10 | **Fotos reales primero.** Una foto del sitio, del trabajo o del producto del cliente gana a cualquier grafismo; la de banco, nunca como si fuera suya. | Orden: fotos del cliente → banco libre con licencia → solo grafismo. Ver § 4. | `revisar_lote.py` (créditos y «nuestro…») |

## 2. Elegir el lenguaje de cada pieza

La plantilla lo elige sola según el kit y si hay foto (`plantillas/plantillas.js`, función `lenguaje`). El lote puede forzarlo con `"lenguaje": "A" | "B" | "C"` en el concepto.

| Lenguaje | Qué es | Cuándo | Plantillas | Mira en las referencias |
| --- | --- | --- | --- | --- |
| **Con foto** | Foto real a sangre o con franja; texto corto encima o al lado. | Siempre que haya foto buena. | todas las que llevan `foto` | con-foto 01-08 |
| **A · letra enorme** | El titular a sangre, en la letra de cartel del kit (la estrecha de su familia, en el peso más alto), sobre un color fuerte de la marca. Acción y logo abajo. | Ganchos que se sostienen solos: dolor, oferta corta, portada y cierre del carrusel. | tipografica, foto-franja y foto-panel sin foto, carrusel | a-letra-enorme 09-16 |
| **B · palabra en caja** | Una palabra en una caja de color (`*palabra*`), o tachada (`~palabra~`) para darle la vuelta a una idea. Si no marcas ninguna, va en caja la última. | Objeciones, preguntas, testimonios. | pregunta, testimonio (y tipografica forzada) | b-palabra-en-caja 17-21 |
| **C · retícula y cifra** | Columnas finas, una forma plana (círculo, medio círculo o cuarto) en una esquina y una cifra, un precio o un horario gigantes. | Datos, precios, horarios, listas. | dato, precio, horarios (el horario como cartel), beneficios, pasos, faq, comparativa, antes-despues, láminas del carrusel | c-reticula 22-30 |
| **D · metáfora visual** | Un indicador de aguja, una suma («palabra + objeto = palabra»), un latido («sin» y «con») o una cinta de aviso cuentan la idea. | Una idea abstracta (tranquilidad, plazo, control). **3 propuestas por cliente; elige una persona.** | metafora | del equipo 35-40 |
| **E · producto recortado** | El objeto recortado (sin fondo) sobre un color plano de la marca, con una palabra gigante detrás o repetida como trama. | Cuando hay un objeto que se reconoce: una herramienta, un producto, una pieza. | producto | del equipo 41-48 |

Reglas para todos los lenguajes sin foto:
- **El fondo rota** entre los colores de la marca que dan contraste (A y E: los fuertes; B: claro, secundario o destacado; C: los claros y el destacado). Dos piezas seguidas no salen iguales. `"fondo"` en el lote manda.
- **Logo de verdad**: 68 px de alto (74 en vertical, 80 en historia), abajo a la derecha, junto a la acción.
- **Nada de lo de la lista anti-IA**: ni degradados, ni dibujos de línea, ni iconos de stock, ni cursivas, ni emojis. Las formas de C son planas y de un color; la metáfora de D es un objeto o un indicador, nunca una ilustración.
- **¿ y ¡ en mayúsculas** se suben solos a la línea (no chocan con la de abajo). Las palabras con guion («pre-ITV») y los números con su unidad («28 €») no se parten.
- **Sin franja vacía**: en las historias, el color llega hasta abajo (la franja tapada no lleva grafismo).

### Juego con el logo
Las marcas que se reconocen de lejos usan su símbolo como recurso gráfico, no solo como firma: enorme y cortado por el borde, como ventana para la foto, como trama o como ancla del titular. Si el kit trae `logo → simbolo` (un SVG de un color, una forma rotunda; nunca unas iniciales en un círculo), el concepto puede llevar `"juego"`:

| `"juego"` | Qué hace | Dónde sale |
| --- | --- | --- |
| `gigante` | El símbolo enorme arriba a la derecha, cortado por los bordes, en un color de la marca que deja leer el texto (si no hay ninguno, un tinte del fondo); el texto baja a su sitio. En C, la forma de la esquina pasa a ser el símbolo. | A, B y C |
| `ventana` | La foto se ve a través del símbolo; en E, el objeto recortado se apoya en el símbolo lleno (peana). Sin foto ni objeto, en C hace de forma de la esquina. | con foto, E y C |
| `trama` | El símbolo repetido por todo el fondo, con muy poco contraste (un 5-7 % del texto). | todas |
| `firma` | El logotipo entero, grande (unos 3/4 del ancho), arriba como ancla del titular; desaparece el logo pequeño del pie. Vale sin símbolo. | todas las que tienen pie |

- **En una parte del lote, no en todas:** un tercio de los conceptos como mucho, y mejor variando el juego. Si todo lleva el símbolo gigante, deja de llamar la atención. La revisión avisa si se pasa.
- Si no cabe o ningún color deja leer el texto encima, la pieza sale sin juego y la revisión lo avisa. Una pieza con juego cumple lo mismo que las demás: contraste, zonas seguras, una sola acción y logo que se vea.
- Para hacer el símbolo, el sistema «Kit de marca IA» (`simbolos.py`, `letras.py`, `trazar.py`): una forma sacada del oficio (una biela, una «m» con la raya y el corte de tijera, un cuadrado con un cuarto mordido), maciza, sin degradados ni líneas finas, que funcione de 40 px a 2000 px. Nunca la forma de otra marca.

## 3. El reparto de un lote sin fotos (14-18 conceptos)
Mezcla los cinco: unos 4 en A, 3 en B, 5 en C, 1 o 2 en D (de la metáfora elegida) y, si hay un objeto que recortar, 1 o 2 en E. Ningún lenguaje en más de la mitad del lote. La revisión avisa si todas las piezas sin foto salen en el mismo.

Escríbelos así en `lote.json`:
- **A:** `{"plantilla": "tipografica", "imagen": {"antetitulo", "titular" (≤ 8 palabras), "subtitulo", "cta"}}`.
- **B:** `{"plantilla": "pregunta", "imagen": {"pregunta": "¿Y si luego la *factura* sube?", "respuesta", "cta"}}`. Tachado: `"titular": "~Solo las puntas~. Lo que pides."`.
- **C:** `{"plantilla": "dato", "imagen": {"antetitulo", "cifra": "24", "de": "h", "titular", "cta"}}`; el horario: `{"plantilla": "horarios", "imagen": {"titular", "grupos": [{"dias", "hora"}]}}` (las plazas, solo si das `quedan`).
- **D:** `{"plantilla": "metafora", "metafora": "m1", "imagen": {"antetitulo", "frase", "escena": "indicador" | "ecuacion" | "latido" | "cinta", …, "cta"}}` y, en el lote, `"metaforas"` con las 3 propuestas (ver `references/metaforas-y-fotos.md`).
- **E:** `{"plantilla": "producto", "imagen": {"recorte": "<id>", "palabra": "Control", "repetir": false, "titular", "precio"?, "cta"}}`. El recorte se hace con `herramientas/recortar.py` (§ 4).
- **Juego con el logo** (en 1 de cada 3 conceptos como mucho): `"juego": "gigante" | "ventana" | "trama" | "firma"` en el concepto (§ 2).

## 4. Las fotos: de dónde salen y cómo se recortan
**Orden:** 1) las del cliente, con permiso de quien sale; 2) un banco libre, si el cliente no tiene y la pieza la necesita; 3) solo grafismo (A, B, C, D).

**Banco libre** (detalle en `references/metaforas-y-fotos.md`): `python3 herramientas/banco.py clientes/<cliente> buscar "brake disc"` busca en Openverse y, si no responde, en Wikimedia Commons; solo enseña fotos con CC0, dominio público o CC BY (nada de NC, ND ni SA) y deja una hoja de miniaturas para mirarlas. `… bajar <id> --nombre disco-freno` la baja a `fotos/banco/` y apunta su crédito. Unsplash o Pexels, a mano, si se pueden abrir. Nunca una API de pago ni una imagen generada.
- **Sí:** objetos, herramientas, manos, detalles, materiales, ambiente (un disco de freno, una bujía, unas tijeras, una carpeta).
- **No:** caras que se reconozcan (no hay permiso de quien sale), logos o marcas de otros a la vista, fotos de producto de una tienda o un fabricante.
- **Nunca como si fuera del cliente:** nada de «nuestro taller», «nuestro equipo», «nuestros clientes» encima de una foto de banco. La revisión da error si lo encuentra.
- Guarda el original en `clientes/<cliente>/fotos/banco/` y apunta en `fotos/banco/CREDITOS.md`: archivo, licencia, autor y enlace. En el lote, `"origen": "banco libre"` en el concepto. La revisión da error si falta el crédito.

**Recortes (E y D):** `python3 herramientas/recortar.py clientes/<cliente> <foto>` lo hace gratis y en el ordenador (rembg con BiRefNet, licencia MIT) y deja `fotos/recortes/<id>.webp`. Mide el borde: si sale dudoso (restos de fondo, velo, escalera), la revisión dice «repasar recorte en Photoroom».
- **A mano, gratis:** sube la foto original a Photoroom web (https://www.photoroom.com/es/tools/background-remover), Canva («Quitar fondo») o, en un Mac, Vista Previa → «Eliminar fondo»; descarga el PNG y guárdalo como `fotos/recortes/<id>.png`. `generar_lote.py` usa el recorte que haya (el más reciente) y nunca lo vuelve a hacer. La API de Photoroom es de pago: no se usa.

## 5. Bien y mal (sin foto)
| Bien | Mal |
| --- | --- |
| «SABES EL PRECIO ANTES DE QUE TOQUEMOS EL COCHE.» a sangre sobre el amarillo de la marca, acción y logo abajo. | El mismo titular a 80 px en medio de un fondo gris, con el logo de 54 px arriba. |
| «¿Y si luego la **factura** sube?» con *factura* en caja amarilla. | La pregunta entera en color, con «¿» chocando con la línea de abajo. |
| «24 h» gigante en una retícula, con un círculo de la marca en la esquina. | «Cita en 24 horas» en una tarjeta con un icono de reloj. |
| El horario como cartel: «LUNES A JUEVES · 9:00-18:00» en filas grandes. | Un cuadro de horarios con «Quedan undefined». |
| Un indicador de «Sorpresa» a «Precio cerrado», elegido entre tres ideas. | Un dibujo de línea de un coche con un bocadillo. |
| Los muelles recortados sobre azul con CONTROL detrás. | La foto entera con un degradado morado encima. |

## 6. Puntuación (cada pieza, antes de entregar)
Puntúa de 0 a 2 cada fila (0 no, 1 a medias, 2 sí). **Mínimo: 16 de 20, y ningún 0 en las filas 1, 2, 5 y 7.** Si no llega, se corrige y se vuelve a generar.

| # | Pregunta | 0 · 1 · 2 |
| --- | --- | --- |
| 1 | ¿Se entiende en un segundo, en pequeño (pestaña «En el móvil»)? | |
| 2 | ¿Hay un protagonista claro (2 veces el siguiente tamaño o más)? | |
| 3 | ¿El lenguaje (foto, A-E) es el que pide la pieza y el kit? | |
| 4 | ¿Lleva un dato concreto de `cliente.md` o una idea que no hay que explicar? | |
| 5 | ¿Una sola acción, visible, con verbo? | |
| 6 | ¿El logo se ve (140 × 40 px o más) y los colores y letras son solo del kit? | |
| 7 | ¿Nada de la lista anti-IA (degradados, dibujos de línea, iconos, cursivas, emojis, crema + terracota)? | |
| 8 | ¿Es distinta de las otras piezas del lote (otro lenguaje, otro fondo u otra idea)? | |
| 9 | ¿Respeta las zonas seguras y el contraste (sin avisos de la revisión)? | |
| 10 | ¿Las fotos son del cliente o de banco libre con crédito, y nunca se presentan como suyas si no lo son? | |
