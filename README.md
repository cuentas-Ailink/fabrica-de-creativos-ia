# Fábrica de Anuncios para Meta

Cada semana prepara, para cada cliente, entre 20 y 30 anuncios para Instagram y Facebook con sus textos, listos para subir a Meta Ads: en cuadrado, vertical, historia o reel y carrusel, ordenados por ángulo y revisados. Antes, estudia lo que anuncia la competencia; después, mide qué anuncio funciona, propone qué pausar, a qué subir presupuesto y qué variar, y prepara las variaciones del ganador para la tanda siguiente. Funciona desde la app de Claude, sin programar y sin pagar generaciones de imagen.

Viene montada con un estudio de pilates de ejemplo (Núcleo Pilates Estudio, Ruzafa, València; ficticio) y cuatro ejemplos ficticios más (Mala Pinta, una hamburguesería smash con su lote ya hecho a partir de anuncios reales de la competencia; Taller Bielas, Peluquería Melena y Gestoría Arrieta), y se adapta a cualquier cliente con una frase: «nuevo cliente: una cafetería de especialidad en Gràcia». Lleva todos los clientes que quieras a la vez: cada uno en su carpeta, sin mezclarse.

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
- **Hace vídeos 9:16 para Reels e historias.** Cada vídeo parte de un anuncio ganador de la competencia y lo lleva al tono de la marca. La imagen la pone un clip o una foto real; encima, Remotion monta el logo, las letras, el precio y el cierre del kit, siempre dentro de la zona que no tapan los botones de Reels. La IA nunca escribe texto ni dibuja el logo. Revisa los precios y las reglas de Meta igual que en las piezas y deja `textos-de-los-videos.csv` y una página para enseñarlos al cliente. El ejemplo Mala Pinta trae 4 vídeos ya montados en `clientes/mala-pinta/lotes/2026-12-11/video/videos.html`.
- **Trabaja de noche, con todos tus clientes.** Con una tarea programada en la app de Claude, el domingo por la noche deja hechos los lotes de todos los clientes, varios a la vez y cada uno con lo suyo; el lunes por la mañana una persona los revisa y los entrega. Si un cliente falla (una ficha mal escrita, una foto que falta), los demás salen igual, el que falla se queda como estaba y el resumen dice cuál y por qué.

## Inteligencia de mercado: competencia, resultados y variaciones

El ciclo de cada semana, con un cliente que ya tiene anuncios en marcha:

1. **Estudio de la competencia** (skill `competencia`). Claude apunta los anuncios de 3 a 6 competidores de la **Biblioteca de anuncios de Meta**, que es pública y se consulta sin cuenta: cuándo empezó cada uno, si sigue activo, formato, gancho, ángulo, oferta y cuántas versiones tiene. `python3 herramientas/competencia.py clientes/<cliente>` saca qué ángulos y formatos repiten, cuáles **aguantan** más de 30 días activos (nadie paga semanas por un anuncio que no le funciona: es una pista, no una medida, porque Meta no publica los resultados de otros) y el hueco. Claude escribe de 3 a 5 ideas para el lote, cada una con los anuncios en los que se basa.
2. **El lote**, como siempre, con esas ideas.
3. **Medir** (skill `medir-y-corregir`). Con el informe por anuncio y por día que se exporta del Administrador de anuncios (o el que baja la API de Marketing de Meta, si la cuenta está conectada), `python3 herramientas/medir.py clientes/<cliente>` clasifica cada anuncio con las reglas del cliente (`reglas.json`: coste por resultado objetivo, gasto mínimo para juzgar, frecuencia máxima): ganador, prometedor, flojo, cansado, perdedor o aprendiendo, con el motivo en cifras.
4. **Corregir, con aprobación.** Propone pausar, subir el presupuesto, variar o esperar. **Nada se cambia en Meta sin que una persona lo apruebe con su nombre** (`medir.py … aprobar P04 --por "Nombre"`); lo aprobado se aplica en el Administrador de anuncios.
5. **Variaciones automáticas.** `python3 herramientas/variar.py clientes/<cliente>` toma los ganadores y los cansados y escribe el lote de la semana siguiente con 3 variaciones de cada uno, cambiando una sola cosa cada vez (otro gancho que escribe Claude, otra foto del cliente, otro formato o composición) para saber qué funciona. Se genera y se revisa como cualquier lote.

Todo se ve en la galería, en las pestañas **Competencia** y **Resultados**. En la demo, Núcleo Pilates lleva un estudio de 16 anuncios de 4 competidores, dos semanas de resultados de 8 anuncios y 12 variaciones: **todo ficticio y marcado como ejemplo**, sin ninguna cuenta real conectada.

Medido en un MacBook Pro M4 Pro el 30/11/2026: el estudio de la competencia, 0,04 s; medir 102 filas de resultados y proponer, 0,03 s; escribir las 12 variaciones, menos de 0,1 s; generar ese lote (24 imágenes), 6,3 s. Lo que lleva tiempo es apuntar los anuncios de la competencia (Claude, en el navegador: no cronometrado) y la revisión de una persona.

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
| `instalar.sh` | La instalación de una línea: descarga o actualiza la fábrica (sin tocar tus clientes ni tus ajustes), comprueba Python, crea «Abrir fábrica» y abre el panel. |
| `herramientas/panel.py`, `panel/` | El panel en el navegador (solo en este ordenador, 127.0.0.1:8300): la puesta en marcha con ventanas, los clientes, los lotes y Meta. |
| `herramientas/conexiones.py` | La clave de Claude y el token de Meta (opcionales): los comprueba y los guarda en `ajustes/conexiones.json`, solo para tu usuario y fuera de git. |
| `herramientas/escribir_lote.py` | Con la clave de Claude: escribe el lote por la API, lo genera, le devuelve a Claude lo que pille la revisión (hasta 3 vueltas) y apunta lo que ha costado. |
| `herramientas/meta.py` | Con el token de Meta: baja los resultados por anuncio y por día (solo lectura) a `resultados/meta-api.csv` y los mide. |
| `herramientas/navegador.py` | Si el ordenador no tiene Chrome, Edge ni Brave: baja Chrome Headless Shell (de Google) dentro de la fábrica. |
| `pruebas/prueba_panel.py` | La prueba del panel con Claude y Meta simulados: seguridad, clave, cliente nuevo, lote con la clave y Meta. |

Solo usa Python 3 (el que trae el Mac, desde el 3.9) y el Chrome, Edge o Brave del ordenador. Si no hay ninguno, el panel instala uno con un botón.

## Instalarla

En el Mac, abre la Terminal y pega:

```bash
curl -fsSL https://raw.githubusercontent.com/cuentas-Ailink/fabrica-de-creativos-ia/main/instalar.sh | bash
```

Se abre el panel en el navegador con la puesta en marcha en 6 pasos, y cada uno dice si ya está hecho: tu ordenador (lo que falte lo instala con un botón), Claude (con la app o pegando tu clave de API), tu primer cliente (un formulario con su marca y sus fotos), el primer lote, Meta Ads (opcional, pegando un token de solo lectura) y la tarea de cada semana. Para abrirlo otro día, doble clic en «Abrir fábrica».

¿Sin Terminal? En la app de Claude (Code), pide «Clona https://github.com/cuentas-Ailink/fabrica-de-creativos-ia en Documentos», abre esa carpeta y escribe **«empezamos»**: la misma puesta en marcha, en el chat. Más detalle en [INSTALAR.md](INSTALAR.md).

## Con el Kit de marca IA

Si el cliente pasó antes por el sistema «Kit de marca IA», copia su carpeta `kit/` dentro de `clientes/<cliente>/` y ya está: la fábrica usa sus colores (por su papel: fondo, superficie, primario, profundo, acento), sus letras con sus archivos y ajustes, su `estilo` (formato kit-de-marca/2), sus fotos con su encuadre, su logo horizontal, su símbolo y su avatar, su lema y su voz (las palabras que no usa entran en la revisión). El cliente de ejemplo lleva el kit que genera ese sistema para el mismo estudio.

## Con Claude Design

También se puede hacer un lote en Claude Design: se crea un sistema de diseño con el kit del cliente, se sube el `lote.json` que escribe la fábrica y se le pide una pieza por concepto en cada formato. Sirve para piezas especiales o para retocar a mano. Lo que no hace Claude Design por sí solo es la revisión automática, el CSV para Meta y el ZIP ordenado: para el lote de cada semana, mejor esta carpeta. Los pasos están en la skill `generar-lote`.

## Lo que hay que saber

- **Nada inventado.** Los precios salen de la ficha del cliente y la revisión no deja pasar uno que no esté. En el ejemplo, las reseñas, los testimonios, las plazas y la oferta del bono de inicio son de ejemplo y lo dicen; con un cliente real, se usan sus datos y testimonios reales con permiso.
- **Reglas de Meta.** Meta rechaza o limita anuncios que prometen resultados de salud o de peso, que señalan rasgos personales de quien los lee o que comparan cuerpos. La revisión los busca, pero la última palabra es de una persona.
- **Fotos.** La fábrica no genera fotos con IA. Por este orden: las del cliente (suyas, con permiso de quien sale); si no tiene, de un banco libre (Openverse, Wikimedia Commons, Unsplash o Pexels) con licencia que lo permita (`herramientas/banco.py` las busca, las baja y apunta el crédito), con su crédito en `fotos/banco/CREDITOS.md` y nunca presentadas como suyas; si no, las piezas salen en cinco lenguajes sin foto: **A** letra enorme a sangre, **B** una palabra en caja (o tachada), **C** retícula con una forma y una cifra o un horario gigantes, **D** metáfora visual (la fábrica propone tres y elige una persona) y **E** un objeto recortado sobre el color de la marca con una palabra gigante detrás. Nunca dibujos de línea. Las fotos de los ejemplos ficticios: las de Núcleo Pilates las generó el equipo con permiso, solo para la demo (`clientes/nucleo-pilates/fotos/CREDITOS.md`); las de Mala Pinta son de Unsplash (`clientes/mala-pinta/fotos/CREDITOS.md`), y sus seis planos de cocina para los vídeos están hechos con IA a partir de ellas, sin caras ni manos; algunos estáticos usan esos fotogramas, marcados con `"ia": true` (`clientes/mala-pinta/videos/CREDITOS.md`).
- **Juego con el logo.** Si el kit trae un símbolo (`logo → simbolo`, un SVG de un color), un tercio de los conceptos como mucho pueden usarlo como recurso gráfico, como hacen las marcas grandes: `"juego": "gigante"` (enorme y cortado por el borde), `"ventana"` (la foto o el objeto dentro o encima del símbolo), `"trama"` (repetido y suave) o `"firma"` (el logotipo grande como ancla del titular). La revisión avisa si se usa en más de un tercio.
- **Recortes (para E).** `python3 herramientas/recortar.py clientes/<cliente> <foto>` quita el fondo gratis y en el ordenador (rembg con el modelo BiRefNet, licencia MIT; la primera vez baja unos 220 MB). Mide el borde y, si sale dudoso, avisa: «repasar recorte en Photoroom». A mano, también gratis: sube la foto original a la web de Photoroom (https://www.photoroom.com/es/tools/background-remover), a Canva («Quitar fondo») o, en un Mac, a Vista Previa («Eliminar fondo»), descarga el PNG y déjalo como `clientes/<cliente>/fotos/recortes/<id>.png`. La fábrica usa el recorte que haya y no lo vuelve a hacer. La API de Photoroom es de pago y no se usa.
- **El CSV** lleva los nombres de columna de la importación masiva de Meta Ads (Ad Name, Title, Body, Link Description, Call to Action…). Si la cuenta pide otros, se copian los textos desde «Textos del anuncio» en la galería.
- **No publica.** Deja el lote listo; lo sube una persona en el Administrador de anuncios.

## Lo que cuesta

- **La fábrica es gratis.**
- **Claude:** con el plan Pro basta para unos pocos clientes; para lotes de muchos clientes cada semana, el plan Max.
- **Por cliente y lote: 0 € más** con la app de Claude. No hay generaciones de pago ni bancos de pago. Las fuentes, el recortador y las fotos de banco que use son libres.
- **Con tu clave de Claude (opcional):** el lote se escribe desde el panel sin abrir la app y se paga por uso en la cuenta de la clave, unos céntimos por lote. El panel enseña lo que ha costado cada uno, medido por la API.
- **Meta:** el token de solo lectura no cuesta nada.
- **Vídeos:** con fotos reales, 0 €. Necesitan Node.js (gratis) y Remotion, que se instala solo la primera vez; Remotion es gratis para personas y empresas de hasta 3 trabajadores y a partir de ahí pide licencia de empresa (remotion.dev/license). Planos con IA, opcionales y solo con OK: unos 8 créditos de Higgsfield por plano (2 la imagen de partida con GPT Image 2.6 y 6 los 4 s de Kling 3.0 sin sonido), unos 0,40 €; un vídeo de proceso de 6 planos, unos 48 créditos (2-2,50 €).

## Lo que no hace (todavía)

- Generar fotos para las piezas: usa las del cliente, de un banco libre o, si no hay, el color y la letra de su marca.
- Generar clips de vídeo por su cuenta: los clips con IA (Higgsfield, de pago) solo se hacen si una persona lo pide y da el OK a cada uno.
- Publicar en Meta ni aplicar cambios por su cuenta: propone y una persona aprueba y aplica en el Administrador de anuncios. Con el token de Meta (solo lectura), los resultados se bajan solos; sin él, con el CSV del Administrador de anuncios.
- Leer el kit de marca de un PDF: hace falta el `kit.json` del sistema «Kit de marca IA» o los colores, letras y logo a mano.
