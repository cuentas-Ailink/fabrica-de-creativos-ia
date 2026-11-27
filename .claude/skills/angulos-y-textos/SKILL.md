---
name: angulos-y-textos
description: Escribe los ángulos y los textos de un lote de creativos (texto de la imagen y texto del anuncio) en lote.json, a partir del cliente y su kit de marca. Úsala cuando pidan «escribe los ángulos», «prepara el lote de esta semana», «textos para los anuncios» o como primer paso de generar-lote.
---

# Ángulos y textos del lote

Escribes `clientes/<cliente>/lotes/AAAA-MM-DD/lote.json` (la fecha de hoy o la que te digan). No haces imágenes: eso lo hace `generar-lote`.

## 1. Lee antes de escribir
- `clientes/<cliente>/cliente.md`: precios, la oferta de este lote, los datos que se pueden decir, testimonios, reglas.
- El kit (`kit/kit.json` o `kit.json`): la voz (`voz.si`, `voz.no`, ejemplos «mal / bien»), el lema y las frases.
- El último lote del cliente, si existe: no repitas titulares ni la misma plantilla con el mismo ángulo.
- `perfiles/<sector>.md` del sector más parecido: ángulos que funcionan y trampas de Meta del sector.

## 2. Reparte los ángulos
Entre 14 y 18 conceptos, que dan 26 a 32 creativos (un concepto sale en 1 a 3 formatos). Los 10 ángulos, al menos una vez cada uno:

| Ángulo (`angulo`) | Qué cuenta | Plantillas que le van |
| --- | --- | --- |
| `dolor` | La situación que vive el cliente, sin señalarle («ocho horas sentados se notan»), nunca «¿te duele…?» | tipografica, foto-franja |
| `oferta` | El precio y lo que incluye, tal cual está en `cliente.md` | precio, beneficios |
| `prueba-social` | Una cifra real: reseñas, años, personas | dato |
| `objecion` | La duda que frena y su respuesta | pregunta, arco |
| `urgencia` | Urgencia honesta: plazas o fechas reales, con `caduca` | horarios |
| `antes-despues` | De rutina o de situación, nunca de cuerpo | antes-despues |
| `testimonio` | Una reseña real, con permiso | testimonio, arco |
| `comparativa` | Frente a la alternativa genérica, sin nombrar a nadie | comparativa |
| `como-funciona` | Los pasos, de reservar a la primera vez | pasos, carrusel |
| `faq` | Las 3 preguntas de siempre | faq, carrusel |

Formatos (`formatos`): `cuadrado`, `vertical`, `historia` y `carrusel` (solo con la plantilla carrusel, de 3 a 5 láminas). Que haya al menos 6 conceptos con historia: es donde más se ve en Meta. Usa al menos 10 plantillas distintas y varía el fondo (`fondo`: claro, lino, primario, secundario, oscuro).

## 3. Escribe
- **Texto de la imagen** (`imagen`): corto. Un titular de 4 a 9 palabras. Marca con `*asteriscos*` la palabra que va en color (nunca en cursiva). Los campos de cada plantilla están en la tabla de abajo.
- **Texto del anuncio** (`anuncio`): `titular` (40 caracteres como mucho, mejor 27), `texto_principal` (125 como mucho: lo que se ve antes de «Ver más»), `descripcion` (30 como mucho) y `cta`, que tiene que ser un botón de Meta: Reservar, Más información, Obtener oferta, Registrarte, Enviar mensaje, Enviar mensaje de WhatsApp, Contactarnos, Comprar, Solicitar presupuesto, Llamar, Pedir ahora, Ver menú.
- Con la voz del kit. Sin emojis, sin mayúsculas sostenidas, sin «¡¡!!». Signos de apertura «¿» y «¡» siempre.
- Lo que sea de ejemplo o haya que comprobar: `"ejemplo": "por qué"`. Lo que tenga fecha: `"caduca": "AAAA-MM-DD"`.
- Si el cliente tiene fotos en `fotos/`, ponlas con `"foto": "fotos/archivo.jpg"`. Si no, `"motivo"`: arcos, reformer, esfera, ondas o ventana (huecos de foto con las formas de la marca).

## Campos de cada plantilla (`imagen`)
| Plantilla | Campos |
| --- | --- |
| tipografica | antetitulo, titular, subtitulo, cta |
| foto-franja | titular, subtitulo, cta (+ foto o motivo) |
| arco | antetitulo, titular, subtitulo, cta (+ foto o motivo) |
| testimonio | cita, nombre, detalle, estrellas |
| precio | antetitulo, producto, precio (solo el número), unidad, detalle, condiciones, cta |
| beneficios | antetitulo, titular, puntos (3 o 4), cta |
| antes-despues | antes {etiqueta, titulo, puntos}, despues {etiqueta, titulo, puntos} |
| pregunta | pregunta, respuesta, cta |
| comparativa | titular, columnas [nosotros, alternativa], filas [[criterio, nosotros, alternativa]], nota, cta |
| pasos | antetitulo, titular, pasos [{titulo, texto}] ×3, cta |
| faq | titular, preguntas [{p, r}] ×3, cta |
| horarios | antetitulo, titular, grupos [{dias, hora, tipo, quedan, total}], nota, cta |
| dato | antetitulo, cifra, de, estrellas, titular, texto, cta |
| carrusel | laminas: [{tipo: portada, titular, subtitulo}, {tipo: punto, numero, titular, texto}…, {tipo: cierre, titular, texto, cta}] |

El lote de ejemplo (`clientes/nucleo-pilates/lotes/2026-11-30/lote.json`) tiene uno de cada.

## 4. Comprueba
`python3 herramientas/revisar_lote.py clientes/<cliente>/lotes/<fecha>`. Arregla todos los errores antes de pasar a `generar-lote`.
