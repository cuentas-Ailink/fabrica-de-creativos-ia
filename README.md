# Packs Mensuales de Anuncios (Meta Ads)

Cada semana prepara, para cada cliente, entre 20 y 30 anuncios para Instagram y Facebook con sus textos, listos para subir a Meta Ads: en cuadrado, vertical, historia o reel y carrusel, ordenados por ángulo y revisados. Funciona desde la app de Claude, sin programar y sin pagar generaciones de imagen.

Viene montada con un estudio de pilates de ejemplo (Núcleo Pilates Estudio, Ruzafa, València; ficticio) y tres ejemplos ficticios más (Taller Bielas, Peluquería Melena y Gestoría Arrieta), y se adapta a cualquier cliente con una frase: «nuevo cliente: una cafetería de especialidad en Gràcia». Lleva todos los clientes que quieras a la vez: cada uno en su carpeta, sin mezclarse.

Para verla sin instalar nada, abre **`DEMO.html`** con doble clic: el último lote de cada cliente de ejemplo, que se va llenando solo. Se cambia de cliente en la columna de la izquierda.

## Que no parezca hecho con IA

La fábrica aplica siempre, en cualquier negocio, tres skills de diseño (`.claude/skills/`): **`diseno-grafico`** (jerarquía, retícula, color con intención y una lista anti-IA: nada de crema + terracota + salvia, serif suave para todo, todo centrado, dibujos de línea, degradados morados, emojis ni frases de relleno), **`arquitectura-de-conversion`** (gancho, beneficio, prueba, oferta y una sola llamada a la acción; legible a tamaño de feed; zonas seguras) y **`ux-ui`** (para la galería que se enseña al cliente), más **`creativos-que-funcionan`**: 10 reglas medibles con sus fuentes (Meta, Motion, MMA, WCAG…) y qué lenguaje visual toca a cada pieza. Las plantillas no tienen un estilo propio: el carácter sale del `estilo` del kit de cada negocio (pesos y mayúsculas de los titulares, alineación, esquinas, tipo de botón, grafismo y tratamiento de la foto), así que las piezas de una barbería no se parecen a las de un estudio de pilates. Y la mayoría llevan foto real del cliente.

## Qué hace

- **Escribe los ángulos y los textos.** Claude lee la ficha del cliente y su kit de marca y reparte de 14 a 18 ideas entre 10 ángulos: dolor, precio y oferta, prueba social, objeción, urgencia honesta, antes y después (de rutina, nunca de cuerpo), testimonio, comparativa, cómo funciona y preguntas frecuentes. Para cada una, el texto de la imagen y el del anuncio (titular, texto principal, descripción y botón).
- **Monta las piezas con la marca del cliente.** 16 composiciones distintas (titular grande, foto con franja, foto a sangre con bloque, opinión con foto, precio, beneficios, antes y después, pregunta, comparativa, pasos, preguntas frecuentes, horarios, dato, carrusel, producto recortado y metáfora visual), con sus fotos, sus colores, sus letras, su logo y su estilo. Cada una se adapta sola a 1080×1080, 1080×1350, 1080×1920 y carrusel de 5 láminas, y encoge el texto si no cabe.
- **Hace los PNG.** Con el Chrome del ordenador, sin ventanas. Si no hay Chrome, desde la galería con un botón («Descargar PNG» baja un ZIP ordenado por formato).
- **Revisa antes de entregar.** Un programa comprueba más de 1.000 cosas por lote, midiendo cada pieza renderizada: **una sola llamada a la acción**, **como mucho 20 palabras o el 20 % de la imagen**, **ninguna letra por debajo de 30 px** (11 px en el móvil), el contraste del botón (4,5 : 1 el texto, 3 : 1 contra el fondo), largos de Meta, contraste de cada fondo, promesas de salud o de peso, preguntas sobre rasgos personales («¿Te duele…?»), palabras que la marca no usa, precios que no están en la ficha, texto que no cabe y lo que tapan el nombre y el botón en las historias. Después Claude mira cada pieza (que se entienda en 2 segundos, faltas, coherencia, voz de la marca) y apunta cada corrección con el antes, el después y el motivo.
- **Deja el CSV para Meta.** `textos-del-anuncio.csv`, una fila por anuncio, con las columnas de la importación masiva de Meta Ads, el botón ya traducido (Reservar → `BOOK_TRAVEL`), el enlace con UTM por anuncio y el nombre de cada PNG.
- **Te lo enseña en una galería.** Filtros por formato y ángulo, vista ampliada, vista en el móvil (feed e historia, con las zonas que tapa Instagram), tabla de textos y la revisión. Es un archivo que se abre con doble clic y se puede mandar al cliente.
- **Trabaja de noche, con todos tus clientes.** Con una tarea programada en la app de Claude, el domingo por la noche deja hechos los lotes de todos los clientes, varios a la vez y cada uno con lo suyo; el lunes por la mañana una persona los revisa y los entrega. Si un cliente falla (una ficha mal escrita, una foto que falta), los demás salen igual, el que falla se queda como estaba y el resumen dice cuál y por qué.

## Cuánto tarda (medido)

Lote de ejemplo: 30 creativos, 38 PNG, en un ordenador de 4 núcleos con Linux.

| Paso | Tiempo |
| --- | --- |
| Claude escribe los ángulos y los textos | unos minutos (la escritura del lote de ejemplo, 51 s; más el tiempo de pensar) |
| PNG con Playwright (el de la nube) | 1,2 a 2,0 s el lote entero |
| PNG con Chrome sin ventana (lo que usa un Mac con Chrome) | 7,7 a 8,7 s |
| PNG desde la galería («Descargar PNG», en el navegador) | 3,7 s, ZIP con los 38 PNG y el CSV |
| Revisión automática | menos de 0,1 s (1.053 comprobaciones) |
| Tanda de la noche con los 4 clientes de ejemplo a la vez (136 PNG, Playwright) | 5,3 s en total |

Lo que de verdad lleva tiempo es la revisión de una persona: unos 10 o 15 minutos por lote. En un Mac los tiempos de Chrome serán parecidos; la galería enseña los de cada lote, medidos en ese ordenador.

## Cómo está hecho

| Archivo | Para qué |
| --- | --- |
| `CLAUDE.md` | El cerebro de la fábrica: qué hace y qué no hace nunca. Igual para cualquier cliente. |
| `contrato-de-tarea.md` | Lo que entrega cada lote, cómo se comprueba y sus límites. |
| `DEMO.html` | La demo: el lote de ejemplo entero, con doble clic y sin internet. |
| `clientes/<cliente>/cliente.md` | **La ficha del cliente**: negocio, precios, la oferta de este lote, datos que se pueden decir, testimonios y reglas. |
| `clientes/<cliente>/kit/` | Su kit de marca tal cual sale del sistema «Kit de marca IA» (colores, letras, logo y voz). Si no lo tiene, un `kit.json` sencillo. |
| `clientes/<cliente>/fotos/` | Sus fotos (con permiso de quien sale), `recortes/` (los objetos sin fondo, para E) y, si hace falta, `banco/` (fotos de banco libre con su `CREDITOS.md`). Sin fotos, las piezas salen en los lenguajes A a D. Las del ejemplo están explicadas en `CREDITOS.md`. |
| `clientes/<cliente>/lotes/AAAA-MM-DD/` | Cada lote: `lote.json`, los PNG por formato, `textos-del-anuncio.csv`, `galeria.html` y `revision.json`. |
| `perfiles/` | Puntos de partida por sector: estudio deportivo, restaurante o cafetería, tienda, servicios locales, academia y genérico. |
| `.claude/skills/` | Las habilidades: `empezar` (la puesta en marcha), `angulos-y-textos`, `generar-lote`, `revisar-lote` y `adaptar-negocio`. |
| `.claude/settings.json` | Bloquea las herramientas de generación de imagen y vídeo de pago y las de publicar en redes. |
| `plantillas/plantillas.js` | Las 16 composiciones y los lenguajes sin foto (A a E). Las mismas para la galería, la demo y los PNG. |
| `plantillas/piezas.css`, `temas.json` | El estilo de las piezas y los 5 fondos (claro, lino, primario, secundario, oscuro), que eligen solos el color de texto con más contraste. |
| `plantillas/galeria.*` | La galería del lote. |
| `plantillas/fuentes/` | Geist (la galería) y DM Sans e Instrument Sans de respaldo, con licencia libre (`LICENCIAS.txt`). Las fuentes de cada cliente vienen en su kit o se descargan de Google Fonts la primera vez. |
| `herramientas/generar_lote.py` | Monta la galería, hace los PNG, el CSV y la revisión, y mide cuánto tarda. |
| `herramientas/render.cjs` | Hace los PNG con Playwright, si está instalado (el más rápido). |
| `herramientas/revisar_lote.py` | La revisión automática del lote. |
| `herramientas/kit.py` | Lee el kit de marca (el del sistema «Kit de marca IA» o uno hecho a mano). |
| `herramientas/recortar.py` | Quita el fondo de una foto (para el lenguaje E), gratis y en el ordenador, y avisa si el borde hay que repasarlo a mano. |
| `herramientas/banco.py` | Busca fotos de banco libre (Openverse y, si no responde, Wikimedia Commons) con licencia que permita un anuncio (CC0, dominio público o CC BY), las baja y apunta su crédito. |
| `herramientas/noche.py` | La tanda de la noche: genera los lotes pendientes de todos los clientes, varios a la vez, sigue aunque uno falle y deja el resumen en `tandas/`. |
| `herramientas/nuevo_cliente.py` | Da de alta la carpeta de un cliente nuevo sin pisar nunca la de otro (avisa si ya existe, también con otras mayúsculas o tildes). |
| `herramientas/validar.py` | Comprueba antes de generar que los datos de un cliente se pueden usar y, si no, dice en claro qué falla y en qué línea. |
| `herramientas/seguro.py` | Escrituras seguras (cada archivo se escribe aparte y se cambia de golpe: nunca queda uno a medias) y el aviso de «ya se está generando». |
| `herramientas/comprobar.py` | Comprueba que todo está bien montado, y pasa la prueba con varios clientes. |
| `pruebas/prueba_varios_clientes.py` | La prueba con varios clientes: en una copia, da de alta uno nuevo, mete dos rotos, genera todos a la vez y comprueba que ninguno pisa a otro. |
| `herramientas/estado.py` | Dice qué pasos de la puesta en marcha están hechos. |

Solo usa Python 3 (el que trae el Mac) y el Chrome, Edge o Brave del ordenador. Nada que instalar aparte.

## Instalarla

En la app de Claude (Code), pide «Clona https://github.com/cuentas-Ailink/fabrica-de-creativos-ia en Documentos», abre esa carpeta y escribe **«empezamos»**. La fábrica te guía en 6 pasos y te dice en cada uno si ya está hecho: tu cliente, su marca, la oferta, el primer lote, revisar y entregar, y la tarea de cada noche. Más detalle en [INSTALAR.md](INSTALAR.md).

## Con el Kit de marca IA

Si el cliente pasó antes por el sistema «Kit de marca IA», copia su carpeta `kit/` dentro de `clientes/<cliente>/` y ya está: la fábrica usa sus colores (por su papel: fondo, superficie, primario, profundo, acento), sus letras con sus archivos y ajustes, su `estilo` (formato kit-de-marca/2), sus fotos con su encuadre, su logo horizontal, su símbolo y su avatar, su lema y su voz (las palabras que no usa entran en la revisión). El cliente de ejemplo lleva el kit que genera ese sistema para el mismo estudio.

## Con Claude Design

También se puede hacer un lote en Claude Design: se crea un sistema de diseño con el kit del cliente, se sube el `lote.json` que escribe la fábrica y se le pide una pieza por concepto en cada formato. Sirve para piezas especiales o para retocar a mano. Lo que no hace Claude Design por sí solo es la revisión automática, el CSV para Meta y el ZIP ordenado: para el lote de cada semana, mejor esta carpeta. Los pasos están en la skill `generar-lote`.

## Lo que hay que saber

- **Nada inventado.** Los precios salen de la ficha del cliente y la revisión no deja pasar uno que no esté. En el ejemplo, las reseñas, los testimonios, las plazas y la oferta del bono de inicio son de ejemplo y lo dicen; con un cliente real, se usan sus datos y testimonios reales con permiso.
- **Reglas de Meta.** Meta rechaza o limita anuncios que prometen resultados de salud o de peso, que señalan rasgos personales de quien los lee o que comparan cuerpos. La revisión los busca, pero la última palabra es de una persona.
- **Fotos.** La fábrica no genera fotos con IA. Por este orden: las del cliente (suyas, con permiso de quien sale); si no tiene, de un banco libre (Openverse, Wikimedia Commons, Unsplash o Pexels) con licencia que lo permita (`herramientas/banco.py` las busca, las baja y apunta el crédito), con su crédito en `fotos/banco/CREDITOS.md` y nunca presentadas como suyas; si no, las piezas salen en cinco lenguajes sin foto: **A** letra enorme a sangre, **B** una palabra en caja (o tachada), **C** retícula con una forma y una cifra o un horario gigantes, **D** metáfora visual (la fábrica propone tres y elige una persona) y **E** un objeto recortado sobre el color de la marca con una palabra gigante detrás. Nunca dibujos de línea. Las fotos del ejemplo ficticio las generó el equipo con permiso, solo para la demo (`clientes/nucleo-pilates/fotos/CREDITOS.md`).
- **Juego con el logo.** Si el kit trae un símbolo (`logo → simbolo`, un SVG de un color), un tercio de los conceptos como mucho pueden usarlo como recurso gráfico, como hacen las marcas grandes: `"juego": "gigante"` (enorme y cortado por el borde), `"ventana"` (la foto o el objeto dentro o encima del símbolo), `"trama"` (repetido y suave) o `"firma"` (el logotipo grande como ancla del titular). La revisión avisa si se usa en más de un tercio.
- **Recortes (para E).** `python3 herramientas/recortar.py clientes/<cliente> <foto>` quita el fondo gratis y en el ordenador (rembg con el modelo BiRefNet, licencia MIT; la primera vez baja unos 220 MB). Mide el borde y, si sale dudoso, avisa: «repasar recorte en Photoroom». A mano, también gratis: sube la foto original a la web de Photoroom (https://www.photoroom.com/es/tools/background-remover), a Canva («Quitar fondo») o, en un Mac, a Vista Previa («Eliminar fondo»), descarga el PNG y déjalo como `clientes/<cliente>/fotos/recortes/<id>.png`. La fábrica usa el recorte que haya y no lo vuelve a hacer. La API de Photoroom es de pago y no se usa.
- **El CSV** lleva los nombres de columna de la importación masiva de Meta Ads (Ad Name, Title, Body, Link Description, Call to Action…). Si la cuenta pide otros, se copian los textos desde «Textos del anuncio» en la galería.
- **No publica.** Deja el lote listo; lo sube una persona en el Administrador de anuncios.

## Lo que cuesta

- **La fábrica es gratis.**
- **Claude:** con el plan Pro basta para unos pocos clientes; para lotes de muchos clientes cada semana, el plan Max.
- **Por cliente y lote: 0 € más.** No hay generaciones de pago, ni claves de API, ni bancos de pago. Las fuentes, el recortador y las fotos de banco que use son libres.

## Lo que no hace (todavía)

- Vídeo: los reels salen como imagen fija 1080×1920.
- Generar fotos: usa las del cliente, de un banco libre o, si no hay, el color y la letra de su marca.
- Publicar en Meta o medir los resultados de cada anuncio.
- Leer el kit de marca de un PDF: hace falta el `kit.json` del sistema «Kit de marca IA» o los colores, letras y logo a mano.
