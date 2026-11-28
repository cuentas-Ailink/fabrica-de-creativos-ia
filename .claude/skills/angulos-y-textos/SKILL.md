---
name: angulos-y-textos
description: Escribe los ángulos y los textos de un lote de creativos (texto de la imagen y texto del anuncio) en lote.json, a partir del cliente y su kit de marca. Úsala cuando pidan «escribe los ángulos», «prepara el lote de esta semana», «textos para los anuncios» o como primer paso de generar-lote.
---

# Ángulos y textos del lote

Antes de escribir, carga las skills `arquitectura-de-conversion` (gancho, beneficio, prueba, oferta y una sola acción; ≤ 20 palabras en la imagen), `diseno-grafico` (la lista anti-IA) y `creativos-que-funcionan` (las 10 reglas y qué lenguaje visual toca a cada pieza: con foto, A, B, C, D o E). Valen para cualquier negocio.

Escribes `clientes/<cliente>/lotes/AAAA-MM-DD/lote.json` (la fecha de hoy o la que te digan), con `"cliente": "<cliente>"` (el nombre de su carpeta: la fábrica comprueba que el lote está en la carpeta de su cliente). Si ya hay un lote con esa fecha y es otro, no lo pises: usa `AAAA-MM-DD-2`. Con varios clientes, cada uno con lo suyo: nunca uses en un lote las fotos, los precios ni los testimonios de otro cliente. No haces imágenes: eso lo hace `generar-lote`.

## 1. Lee antes de escribir
- `clientes/<cliente>/cliente.md`: precios, la oferta de este lote, los datos que se pueden decir, testimonios, reglas.
- El kit (`kit/kit.json` o `kit.json`): la voz (`voz.si`, `voz.no`, ejemplos «mal / bien»), el lema y las frases.
- El último lote del cliente, si existe: no repitas titulares ni la misma plantilla con el mismo ángulo.
- `perfiles/<sector>.md` del sector más parecido: ángulos que funcionan y trampas de Meta del sector.

## 2. Reparte los ángulos
Entre 14 y 18 conceptos, que dan 26 a 32 creativos (un concepto sale en 1 a 3 formatos). Los 10 ángulos, al menos una vez cada uno:

| Ángulo (`angulo`) | Qué cuenta | Plantillas que le van |
| --- | --- | --- |
| `dolor` | La situación que vive el cliente, sin señalarle («ocho horas sentados se notan»), nunca «¿te duele…?» | foto-franja, tipografica |
| `oferta` | El precio y lo que incluye, tal cual está en `cliente.md` | precio, beneficios |
| `prueba-social` | Una cifra real: reseñas, años, personas | dato |
| `objecion` | La duda que frena y su respuesta | pregunta, foto-panel |
| `urgencia` | Urgencia honesta: plazas o fechas reales, con `caduca` | horarios |
| `antes-despues` | De rutina o de situación, nunca de cuerpo | antes-despues |
| `testimonio` | Una reseña real, con permiso | testimonio, foto-panel |
| `comparativa` | Frente a la alternativa genérica, sin nombrar a nadie | comparativa |
| `como-funciona` | Los pasos, de reservar a la primera vez | pasos, carrusel |
| `faq` | Las 3 preguntas de siempre | faq, carrusel |

Formatos (`formatos`): `cuadrado`, `vertical`, `historia` y `carrusel` (solo con la plantilla carrusel, de 3 a 5 láminas). Que haya al menos 6 conceptos con historia: es donde más se ve en Meta. Usa al menos 10 plantillas distintas y varía el fondo (`fondo`: claro, lino, destacado, primario, secundario, oscuro). Mira las reglas de color del kit: si el primario es el color de la acción (lo normal), no lo uses de fondo y deja que solo lo lleve el botón.

## 3. Escribe
- **Texto de la imagen** (`imagen`): corto. Un titular de 4 a 9 palabras; **20 palabras en total como mucho** (si son más, la revisión mide que no ocupen más del 20 % de la imagen). Una idea por pieza. Marca con `*asteriscos*` la palabra que va en color, solo si ayuda (nunca en cursiva). Los campos de cada plantilla están en la tabla de abajo.
- **Una sola llamada a la acción por pieza** (`cta`), con verbo y objeto: «Reserva tu clase de prueba», «Pide cita por WhatsApp», «Pide tu bono». Nunca «Más información» ni «Saber más». El mismo nombre para lo mismo en todo el lote. En un carrusel, solo en la última lámina.
- **Texto del anuncio** (`anuncio`): `titular` (40 caracteres como mucho, mejor 27), `texto_principal` (125 como mucho: lo que se ve antes de «Ver más»), `descripcion` (30 como mucho) y `cta`, que tiene que ser un botón de Meta: Reservar, Más información, Obtener oferta, Registrarte, Enviar mensaje, Enviar mensaje de WhatsApp, Contactarnos, Comprar, Solicitar presupuesto, Llamar, Pedir ahora, Ver menú.
- Con la voz del kit. Sin emojis, sin mayúsculas sostenidas, sin «¡¡!!». Signos de apertura «¿» y «¡» siempre.
- Lo que sea de ejemplo o haya que comprobar: `"ejemplo": "por qué"`. Lo que tenga fecha: `"caduca": "AAAA-MM-DD"`.
- **Fotos: la mayoría de los conceptos, con foto real del cliente.** Si no tiene, mira `creativos-que-funcionan` § 4 (banco libre con crédito y nunca como si fuera suya) y § 3 (cómo repartir A, B, C, D y E en un lote sin fotos). Cítalas por su id del kit (`"foto": "grupo"`, ver `kit.json → fotos`) o por su ruta (`"foto": "fotos/archivo.jpg"`). Una foto con algo pasando es el mejor gancho. Si un recorte corta una cara, mueve el encuadre con `"foco": [x, y]` (0 a 1). En el carrusel, cada lámina puede llevar su `foto`. Si el cliente no tiene fotos, cada plantilla sale en su lenguaje sin foto (A, B o C; se puede forzar con `"lenguaje"`): dilo en el resumen y pide fotos. Las metáforas (D): escribe 3 en `"metaforas"` y que elija una persona.
- **Juego con el logo** (si el kit trae símbolo): en 1 de cada 3 conceptos como mucho, `"juego": "gigante"` (el símbolo enorme cortado por el borde; A, B y C), `"ventana"` (la foto o el objeto dentro o encima del símbolo), `"trama"` (el símbolo repetido, suave) o `"firma"` (el logotipo grande como ancla del titular). Mejor variando. Ver `creativos-que-funcionan` § 2.

## Campos de cada plantilla (`imagen`)
| Plantilla | Campos |
| --- | --- |
| tipografica | antetitulo, titular, subtitulo, cta |
| foto-franja | antetitulo, titular, subtitulo, cta (+ foto) |
| foto-panel | titular, subtitulo, cta (+ foto; foto a sangre y bloque de color) |
| testimonio | cita, nombre, detalle, estrellas (solo si son reales), cta (+ foto) |
| precio | antetitulo, producto, precio (solo el número), unidad, detalle, condiciones, cta (+ foto) |
| beneficios | antetitulo, titular, puntos (3, cortos), cta (+ foto en vertical e historia) |
| antes-despues | antes {etiqueta, titulo, puntos}, despues {etiqueta, titulo, puntos}, cta |
| pregunta | pregunta, respuesta, cta (+ foto) |
| comparativa | titular, columnas [nosotros, alternativa], filas [[criterio, nosotros, alternativa]] ×3, nota, cta |
| pasos | antetitulo, titular, pasos [{titulo, texto}] ×3, cta (+ foto en vertical e historia) |
| faq | titular, preguntas [{p, r}] ×2 o 3, cta (+ foto en vertical e historia) |
| horarios | antetitulo, titular, grupos [{dias, hora, tipo, quedan, total}], nota, cta (las plazas se dibujan con barras) |
| dato | antetitulo, cifra, de, estrellas, titular, texto, cta (+ foto) |
| carrusel | laminas: [{tipo: portada, titular, subtitulo, foto}, {tipo: punto, numero, titular, texto, foto?}…, {tipo: cierre, titular, texto, cta}] |
| producto (E) | recorte (id en `fotos/recortes/`), palabra (la gigante de detrás), repetir (true: trama), antetitulo, titular, precio, unidad, cta |
| metafora (D) | antetitulo, frase, escena (indicador, ecuacion, latido o cinta) y sus campos (izquierda, derecha, valor, medio, palabra, recorte), cta; en el concepto, `"metafora": "<id>"` |

En cualquier texto: `*palabra*` va en color (en el lenguaje B, en caja) y `~palabra~`, tachada.

Cómo se ven (pesos, alineación, esquinas, botón, grafismo, tratamiento de foto) no se decide aquí: sale del `estilo` del kit de cada negocio. El nombre antiguo `arco` sigue funcionando y sale como `foto-panel`.

El lote de ejemplo (`clientes/nucleo-pilates/lotes/2026-11-30/lote.json`) tiene uno de cada (12 de 16 conceptos con foto).

## 4. Comprueba
`python3 herramientas/revisar_lote.py clientes/<cliente>/lotes/<fecha>`. Arregla todos los errores antes de pasar a `generar-lote`. Si dice que los datos están rotos (una coma de más, un formato que no existe, un id repetido), te dice el concepto y la línea: corrígelo ahí.
