# Instalar la fábrica

Una línea y un panel en el navegador que te lleva paso a paso. No hace falta programar ni abrir ningún archivo.

## 1. Pega una línea en la Terminal

En el Mac, abre **Terminal** (Cmd + espacio, escribe «Terminal» y Enter), pega esto y pulsa Enter:

```bash
curl -fsSL https://raw.githubusercontent.com/cuentas-Ailink/fabrica-de-creativos-ia/main/instalar.sh | bash
```

Descarga la fábrica en la carpeta `fabrica-de-anuncios` de tu usuario, comprueba que el Mac tiene lo que hace falta y abre el panel en el navegador. Si el Mac te pide instalar las herramientas de línea de comandos de Apple (traen Python), pulsa «Instalar», espera a que acabe y vuelve a pegar la línea.

Deja abierta la ventana de la Terminal mientras usas el panel. Para cerrarlo, Ctrl+C en esa ventana. **Para abrirlo otro día:** doble clic en «Abrir fábrica», dentro de la carpeta `fabrica-de-anuncios`.

¿Solo quieres verla antes? Abre `DEMO.html` con doble clic.

## 2. Sigue la puesta en marcha del panel

El panel te enseña 6 pasos, cada uno dice si ya está hecho, y lo que falta lo instala él con un botón:

1. **Tu ordenador.** Comprueba Python, el navegador que hace las piezas y las letras de cada marca. Si el Mac solo tiene Safari, «Instalar» baja una versión sin ventanas de Chrome dentro de la fábrica (unos 90 MB; no toca nada más). Para los vídeos de Reels hace falta Node.js (gratis, de [nodejs.org](https://nodejs.org/es/download)); con él, «Instalar» pone Remotion dentro de la fábrica. El recortador de fotos (para los anuncios de producto recortado) es opcional.
2. **Claude.** Quién escribe los ángulos y los textos. Dos opciones:
   - **Con la app de Claude** (sin coste aparte de tu plan Pro o Max): le pides el lote en la app, en la carpeta de la fábrica.
   - **Con tu clave de Claude (API)**: pegas la clave en el panel y el lote se escribe con un botón, sin abrir la app. Se paga por uso en la cuenta de la clave: unos céntimos por lote, y el panel enseña lo que ha costado cada uno. La clave se crea en [platform.claude.com](https://platform.claude.com) → API Keys (empieza por «sk-ant-»); necesita saldo en Billing.
3. **Tu primer cliente.** Tres formas de empezar:
   - **Ya tiene su marca hecha:** subes su presentación, su manual o kit de marca, su carta, el logo y fotos (PDF, Word, PowerPoint, SVG, PNG o JPG). Con tu clave, Claude rellena la ficha y tú la revisas; con la app de Claude, se guardan en `entrada/` y se lo pides con una frase.
   - **Rellenarlo a mano:** el negocio, sus precios, la oferta, sus colores (con la vista previa), sus letras, su logo y sus fotos (arrastrándolas).
   - **Probar con un ejemplo:** negocios de ejemplo con sus anuncios y vídeos ya hechos.
4. **El primer lote.** Escribe los textos, hace las piezas, las revisa y te abre la galería. No publica nada.
5. **Meta Ads (opcional).** Pegas un token de Meta de solo lectura y la fábrica baja sola los resultados de cada anuncio, dice cuál funciona y propone qué pausar o variar. **Nunca cambia nada en Meta.** Cómo sacar el token:
   1. [Configuración del negocio](https://business.facebook.com/settings) → **Usuarios del sistema** → Añadir (rol: empleado).
   2. **Asignar activos**: las cuentas publicitarias de tus clientes, con permiso para ver el rendimiento.
   3. **Generar token**: elige tu app, caducidad «Nunca» y marca el permiso **ads_read**.
   4. Pégalo en el panel y elige la cuenta publicitaria de cada cliente.
6. **Cada semana, sola.** El texto de la tarea programada para la app de Claude (por ejemplo, el domingo a las 23:00), listo para copiar.

Cada paso acaba con «Siguiente». Al terminar, «Abrir la fábrica» te lleva a la galería: los anuncios, los vídeos (pestaña «Vídeos»), los textos para Meta y la revisión.

¿Lo dejas a medias? Abre «Abrir fábrica» otro día: sigue donde lo dejaste.

**Tu clave y tu token** se guardan solo en tu ordenador, en `ajustes/conexiones.json`, que solo puede leer tu usuario y nunca va a GitHub. El panel solo enseña sus 4 últimas letras y se pueden quitar con un botón.

**Para actualizarla** cuando saquemos mejoras, vuelve a pegar la misma línea del paso 1: trae lo nuevo y no toca tus clientes, tu clave ni tu token.

## Sin Terminal: con la app de Claude

Abre la app de Claude, ve a **Code**, elige tu carpeta **Documentos** y pega esto:

> Clona https://github.com/cuentas-Ailink/fabrica-de-creativos-ia aquí, en Documentos.

Después abre una sesión nueva en **Code** con la carpeta `fabrica-de-creativos-ia` (esa carpeta, no Documentos) y escribe **«empezamos»**. La fábrica te lleva paso a paso en la propia app, con botones:

1. **Tu cliente.** Viene con un estudio de pilates de ejemplo. Puedes probar con él o darle de alta uno tuyo: le dices a qué se dedica en una frase y te hace como mucho 5 preguntas.
2. **Su marca.** Si el cliente tiene el kit del sistema «Kit de marca IA», lo usa tal cual. Si no, le pasas sus colores y su logo, o te propone algo sobrio.
3. **La oferta.** Qué se anuncia esta vez, con precio y condiciones.
4. **El primer lote.** Escribe los ángulos y los textos, hace las piezas y te dice cuánto ha tardado. No publica nada.
5. **Revisar y entregar.** Revisa el lote, te cuenta qué ha corregido y te abre la galería. Entregas la carpeta del lote (los PNG y el CSV) o el ZIP de «Descargar PNG».
6. **Cada noche, solo.** Crea contigo la tarea programada en la app de Claude (por ejemplo, el domingo a las 23:00). El ordenador tiene que estar encendido y con la app de Claude abierta a esa hora.

¿Lo dejas a medias? Otro día escribe «empezamos» y sigue donde lo dejaste. ¿Prefieres el panel? Escribe «abre el panel».

**Otro cliente:** escribe «nuevo cliente» y una frase sobre el negocio. Puedes tener todos los que quieras: cada uno va en su carpeta y la tarea de cada noche hace los lotes de todos.

Para actualizarla, escribe en la carpeta «actualiza la fábrica»: Claude trae los cambios y respeta tu carpeta `clientes/`.

## Si algo no va

| Lo que pasa | Qué hacer |
| --- | --- |
| El Mac pide instalar las herramientas de desarrollo | Acepta: es un aviso de Apple para usar Python y tarda unos minutos. Después vuelve a pegar la línea. |
| «Abrir fábrica» no se abre («no se puede verificar el desarrollador») | Clic derecho en «Abrir fábrica» → Abrir → Abrir. Solo la primera vez. |
| El panel dice «El puerto 8300 está ocupado» | Ya hay un panel abierto en otra ventana de la Terminal: usa ese, o ciérralo con Ctrl+C. |
| «Esa clave no vale» o «la cuenta no tiene saldo» | Cópiala otra vez entera desde platform.claude.com → API Keys, o añade saldo en Billing. Mientras tanto, elige «Con la app de Claude». |
| «Este Python no tiene los certificados de internet» | Si instalaste Python desde python.org: Aplicaciones → Python 3.x → doble clic en «Install Certificates.command». |
| «Ese token de Meta no vale o ha caducado» / «no tiene permiso» | Genera otro con el permiso ads_read y caducidad «Nunca», y asigna la cuenta publicitaria al usuario del sistema. |
| Dice que no encuentra Chrome, Edge ni Brave | En el panel, paso 1 → «Instalar» baja el navegador sin ventanas dentro de la fábrica. O abre la galería del lote y pulsa «Descargar PNG»: baja un ZIP con todas las piezas ordenadas por formato. |
| «Hay errores en el lote» y no genera | Escribe «revisa el lote»: Claude corrige lo que dice la revisión y lo vuelve a generar. |
| Un texto sale muy pequeño o cortado | La revisión lo avisa. Pide a Claude que lo acorte («acorta el titular de C05»). |
| Una pieza no tiene los colores o el logo del cliente | Comprueba que su carpeta `kit/` está dentro de la del cliente, o escribe «revisa su marca». |
| Meta no acepta el CSV | Su cuenta pide otras columnas: copia los textos desde «Textos del anuncio» en la galería y sube los PNG a mano. |
| La tarea de cada noche no ha hecho nada | El ordenador estaba apagado o la app de Claude cerrada. Escribe «genera los lotes de esta semana» y lo hace en el momento. |
| La noche ha hecho todos menos un cliente | Ese cliente tiene algo mal (una ficha mal escrita, una foto que falta). Su lote anterior sigue igual. Escribe «arregla el lote de <cliente>»: Claude te dice qué era y lo vuelve a lanzar solo para él. |
| «Ya hay un cliente con ese nombre» | No se ha tocado nada. Si es el mismo negocio, dile que siga con él; si es otro, dale otro nombre (por ejemplo, con el barrio). |
| «Ya se está generando este lote» | Hay otra generación de ese cliente en marcha (la de la noche, por ejemplo). Espera unos minutos y vuelve a pedirlo. |
| Algo falla sin explicación | Escribe «comprueba que todo está bien»: ejecuta `herramientas/comprobar.py` y te dice qué arreglar. |
