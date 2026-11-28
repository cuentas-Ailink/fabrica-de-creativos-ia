# Instalar la fábrica

Son tres pasos. No hace falta programar ni abrir ningún archivo: a partir del tercero te guía la propia fábrica.

## 1. Clónala con Claude

Abre la app de Claude, ve a **Code**, elige tu carpeta **Documentos** y pega esto:

> Clona https://github.com/cuentas-Ailink/fabrica-de-creativos-ia aquí, en Documentos.

Claude la descarga en la carpeta `fabrica-de-creativos-ia`. Si el Mac te pide instalar las herramientas de desarrollo, acepta (es de Apple y tarda unos minutos) y vuelve a pegarlo. Con el plan Pro basta: no hace falta ninguna clave ni pagar aparte.

¿Prefieres no clonar? En GitHub, **Code → Download ZIP** y descomprímelo en Documentos.

¿Solo quieres verla antes? Abre `DEMO.html` con doble clic.

## 2. Ábrela en la app de Claude

En **Code**, abre una sesión nueva y elige la carpeta `fabrica-de-creativos-ia`. Tiene que ser esa carpeta, no Documentos: es la que trae las instrucciones de la fábrica.

## 3. Escribe «empezamos»

La fábrica te lleva paso a paso: ves la lista de pasos en la app, cuál está hecho y cuál toca, y en cada decisión te pregunta con botones.

1. **Tu cliente.** Viene con un estudio de pilates de ejemplo. Puedes probar con él o darle de alta uno tuyo: le dices a qué se dedica en una frase y te hace como mucho 5 preguntas.
2. **Su marca.** Si el cliente tiene el kit del sistema «Kit de marca IA», lo usa tal cual. Si no, le pasas sus colores y su logo, o te propone algo sobrio.
3. **La oferta.** Qué se anuncia esta vez, con precio y condiciones.
4. **El primer lote.** Escribe los ángulos y los textos, hace las piezas y te dice cuánto ha tardado. No publica nada.
5. **Revisar y entregar.** Revisa el lote, te cuenta qué ha corregido y te abre la galería. Entregas la carpeta del lote (los PNG y el CSV) o el ZIP de «Descargar PNG».
6. **Cada noche, solo.** Crea contigo la tarea programada en la app de Claude (por ejemplo, el domingo a las 23:00). El ordenador tiene que estar encendido y con la app de Claude abierta a esa hora.

¿Lo dejas a medias? Otro día escribe «empezamos» y sigue donde lo dejaste.

**Otro cliente:** escribe «nuevo cliente» y una frase sobre el negocio. Puedes tener todos los que quieras: cada uno va en su carpeta y la tarea de cada noche hace los lotes de todos.

**Para actualizarla** cuando saquemos mejoras, escribe en la carpeta «actualiza la fábrica». Si la clonaste, Claude trae los cambios y respeta tu carpeta `clientes/`.

## Si algo no va

| Lo que pasa | Qué hacer |
| --- | --- |
| El Mac pide instalar las herramientas de desarrollo | Acepta: es un aviso de Apple para usar Python y tarda unos minutos. |
| Dice que no encuentra Chrome, Edge ni Brave | No pasa nada: abre la galería del lote y pulsa «Descargar PNG». Baja un ZIP con todas las piezas ordenadas por formato. Si quieres que los haga solo, instala Google Chrome. |
| «Hay errores en el lote» y no genera | Escribe «revisa el lote»: Claude corrige lo que dice la revisión y lo vuelve a generar. |
| Un texto sale muy pequeño o cortado | La revisión lo avisa. Pide a Claude que lo acorte («acorta el titular de C05»). |
| Una pieza no tiene los colores o el logo del cliente | Comprueba que su carpeta `kit/` está dentro de la del cliente, o escribe «revisa su marca». |
| Meta no acepta el CSV | Su cuenta pide otras columnas: copia los textos desde «Textos del anuncio» en la galería y sube los PNG a mano. |
| La tarea de cada noche no ha hecho nada | El ordenador estaba apagado o la app de Claude cerrada. Escribe «genera los lotes de esta semana» y lo hace en el momento. |
| La noche ha hecho todos menos un cliente | Ese cliente tiene algo mal (una ficha mal escrita, una foto que falta). Su lote anterior sigue igual. Escribe «arregla el lote de <cliente>»: Claude te dice qué era y lo vuelve a lanzar solo para él. |
| «Ya hay un cliente con ese nombre» | No se ha tocado nada. Si es el mismo negocio, dile que siga con él; si es otro, dale otro nombre (por ejemplo, con el barrio). |
| «Ya se está generando este lote» | Hay otra generación de ese cliente en marcha (la de la noche, por ejemplo). Espera unos minutos y vuelve a pedirlo. |
| Algo falla sin explicación | Escribe «comprueba que todo está bien»: ejecuta `herramientas/comprobar.py` y te dice qué arreglar. |
