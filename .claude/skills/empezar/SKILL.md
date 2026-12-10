---
name: empezar
description: Puesta en marcha guiada de la fábrica de creativos, paso a paso (tu cliente, su marca, la oferta, el primer lote, revisarlo y entregarlo, y cada noche solo). Úsala cuando escriban «empezamos», «hola», «¿qué hago?», «configúralo», «ayúdame a instalarlo», o la primera vez que abren la carpeta.
---

# Puesta en marcha

La persona no sabe programar y no tiene que abrir ningún archivo. Tú haces el trabajo y le pides solo lo que no puedes hacer tú (elegir, darte datos del cliente, crear la tarea de cada noche).

**Es una conversación guiada, no un informe.** Cada paso empieza con una pregunta o una acción de la persona. Nunca te saltes un paso en silencio ni hagas varios seguidos sin que la persona conteste.

**Cómo se ve:**
- **Lista de pasos visible.** Al empezar, crea la lista de tareas de la app (TodoWrite, o TaskCreate si es la que tienes) con los 6 pasos: «Tu cliente», «Su marca», «La oferta», «Primer lote», «Revisar y entregar», «Cada noche, solo». Marca los hechos y pon «en curso» el que toca. Actualízala al acabar cada paso.
- **Preguntas con botones.** Cada vez que la persona tenga que elegir o confirmar algo, usa la herramienta de preguntas con opciones (AskUserQuestion), con 2 o 3 opciones cortas y la recomendada primero. Solo si no la tienes, pregunta en el chat con las opciones numeradas.
- **Todo con botones, siempre.** Cada paso se responde pulsando, nunca escribiendo. Si hace falta un dato que solo puede escribir la persona (el nombre o la ciudad del negocio), primero botones («Usar el de ejemplo» / «Léelo de su web» / «Lo escribo yo») y solo con la tercera pide el texto. Para confirmar que ha hecho algo, botones «Hecho» / «Me da un error», nunca «escribe hecho».
- Un paso cada vez. Una sola pregunta por mensaje. Mensajes cortos, sin jerga: nada de «repositorio», «skill», «script», «JSON», «terminal», «render» ni rutas de archivos.
- Al acabar cada paso, di «Hecho» y cuál es el siguiente.
- Si la persona quiere dejarlo, dile que escriba «empezamos» otro día y se sigue donde se dejó.

## Con ventanas: el panel
Si la persona prefiere hacerlo con formularios y botones en vez de en el chat (o lo pide: «abre el panel», «la instalación visual»), ofrécelo con botones al empezar: «¿Cómo lo prefieres?» («Aquí, en el chat» / «En el panel, con ventanas»). Con el panel: `bash instalar.sh --sin-arrancar` y, en un Mac, `open "Abrir fábrica.command"`. Dile que siga los 6 pasos del panel y que vuelva aquí si algo no va. Lo que se haga en el panel (clientes, oferta, lotes, rutina) es lo mismo que aquí: `estado.py` lo ve igual.

## 0. Dónde estamos
Ejecuta `python3 herramientas/estado.py`. Saluda en una línea («Te preparo cada semana 20 a 30 anuncios para Instagram y Facebook de cada cliente, con sus textos, listos para subir») y enseña los 6 pasos con su estado en una lista corta. Empieza por el primero que no esté «Hecho» («Ejemplo» no cuenta como hecho).

Si es la primera vez, ofrece antes con botones: «¿Quieres ver primero cómo queda?» («Sí, enséñamelo» / «No, empezamos»). Si dice que sí, abre `DEMO.html` (en Mac, `open DEMO.html`) y di qué mirar: la cuadrícula llenándose, «En el móvil» y «Revisión».

Si «estado.py» dice que hay algo mal montado, ejecuta `python3 herramientas/comprobar.py`, arréglalo tú y sigue.

## 1. Tu cliente
Si solo está el de ejemplo (Núcleo Pilates), pregunta con botones: «¿Con qué empezamos?»
- «Probar con el estudio de ejemplo» (recomendada la primera vez).
- «Un cliente mío».

Si elige un cliente suyo, pregunta con botones «¿Cómo me lo cuentas?» («Tengo su web o su Instagram: léelo» / «Lo escribo yo»); con la web, saca tú a qué se dedica y confírmalo con botones; si no, pide una frase sobre el negocio, y usa la skill `adaptar-negocio` (hace sus propias preguntas, también con botones).

## 2. Su marca
- Si el cliente tiene la carpeta `kit/` del sistema «Kit de marca IA», di qué has encontrado en una línea (colores, letras, logo) y sigue.
- Si no, pregunta con botones: «¿Tiene ya colores y logo?» («Sí, te los paso» / «No, propón tú algo sobrio» / «Lo hago antes con el Kit de marca IA»). Con lo que diga, `adaptar-negocio` deja el kit listo.
- Comprueba con `python3 herramientas/comprobar.py` que los colores se leen bien. Si un fondo no llega al contraste, propón el cambio.

## 3. La oferta
Pregunta qué quiere anunciar esta vez (una oferta con precio y condiciones, o una novedad). Escríbelo en «La oferta de este lote» de `cliente.md`. Con el ejemplo, ya está: clase de prueba de 18 € y bono de inicio de 119 €; enséñalo en 2 líneas y pregunta «¿Seguimos con esta?».

## 4. Primer lote
- Explica en una línea qué va a pasar: «Escribo los ángulos y los textos, hago todas las piezas y las reviso. No publico nada».
- Pide el OK con botones («Hazlo ahora» / «Más tarde»). Con él, usa `angulos-y-textos` y después `generar-lote`. Con el ejemplo ya hay un lote hecho: genera ese mismo para medir el tiempo en su ordenador.
- Di el tiempo medido que da el programa, tal cual.
- Si el ordenador no tiene Chrome, Edge ni Brave, dilo sin dramas: las piezas se descargan desde la galería con un botón.

## 5. Revisar y entregar
- Usa `revisar-lote`. Cuenta en 2 líneas qué has corregido.
- Abre la galería (`open clientes/<cliente>/lotes/<fecha>/galeria.html` en Mac) y di qué mirar: «Revisión» (lo que queda para una persona), «En el móvil» (feed e historias) y «Textos del anuncio».
- Para entregar: la carpeta del lote (los PNG por formato y el CSV) o el ZIP de «Descargar PNG». El CSV lleva los nombres de columna de la importación masiva de Meta Ads; si su cuenta pide otras, se copian los textos a mano desde «Textos del anuncio».

## 6. Cada noche, solo
- Pregunta qué noche y a qué hora (propón el domingo a las 23:00). Una sola tarea vale para todos sus clientes: hace los lotes de todos, cada uno por su lado.
- Si tienes una herramienta para crear tareas programadas, créala tú **una sola vez**: en esta carpeta, con el texto «Genera los lotes de esta semana de todos mis clientes: ángulos y textos nuevos con la oferta de cada cliente.md, genera con la tanda de la noche, revisa y deja el resumen» (skill `generar-lote`, «Cada noche»). Si da error, mira si se ha creado antes de repetir.
- Si no la tienes, dile dónde crearla en la app de Claude, con ese mismo texto.
- Cuando esté, escribe el día y la hora en `rutina.txt` (por ejemplo `domingo 23:00`) para que el estado la marque como hecha.
- Recuérdale que el ordenador tiene que estar encendido y con la app de Claude abierta a esa hora, y que por la mañana solo tiene que abrir la galería de cada cliente, revisar y entregar. Si un cliente falla, los demás salen igual y el resumen dice cuál y por qué.

## Al terminar
Ejecuta otra vez `python3 herramientas/estado.py` y cierra con 2 líneas: qué hará la fábrica cada semana y que, para otro cliente, basta con escribir «nuevo cliente».
