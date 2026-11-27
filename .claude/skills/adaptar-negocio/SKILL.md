---
name: adaptar-negocio
description: Da de alta un cliente nuevo en la fábrica (cliente.md, kit de marca y carpeta de fotos) a partir de una frase y del perfil de sector más parecido. Úsala cuando digan «nuevo cliente», «adapta la fábrica a mi …», «hazlo para una cafetería» o cuando no haya ningún cliente propio.
---

# Dar de alta un cliente

La fábrica no se toca: cada cliente vive en `clientes/<nombre-corto>/` (minúsculas y guiones: `cafe-la-lonja`).

1. **Entiende el negocio.** Si solo te han dado una frase, pregunta lo que falte, como mucho 5 preguntas y de una en una (con botones cuando haya opciones):
   1. Nombre del negocio, ciudad y barrio.
   2. Qué vende y la oferta que quiere anunciar ahora (con precio y condiciones).
   3. A quién le habla y qué le frena a comprar.
   4. Datos que se pueden decir tal cual (reseñas, años, plazas, horarios) y testimonios reales con permiso, si los hay.
   5. Si ya tiene kit de marca (del sistema «Kit de marca IA» o de su diseñador) y fotos.
2. **Parte del perfil más parecido** de `perfiles/` y escribe `clientes/<nombre>/cliente.md` con las mismas secciones que el de ejemplo (`clientes/nucleo-pilates/cliente.md`): El negocio, A quién le habla, Precios, La oferta de este lote, Datos que se pueden decir tal cual, Testimonios, Cómo suena, Reglas de este cliente y Fotos. Sin la línea `<!-- Ejemplo … -->`. Los precios con el símbolo €, tal cual: la revisión solo deja usar los que estén aquí.
3. **El kit de marca:**
   - Si tiene el del sistema «Kit de marca IA», copia su carpeta `kit/` entera dentro de `clientes/<nombre>/kit/`. Se usa tal cual: colores, letras, logo y voz.
   - Si no, crea `clientes/<nombre>/kit.json` con lo que te dé (o propón una paleta sobria si no tiene nada, y dilo). Formato mínimo:
     ```json
     {"formato": "kit-de-marca/1",
      "marca": {"nombre": "…", "nombre_corto": "…", "usuario_instagram": "…"},
      "colores": {"fondo": "#…", "texto": "#…", "primario": "#…", "secundario": "#…", "acento": "#…", "superficie": "#…"},
      "tipografia": {"titulares": {"familia": "Fraunces"}, "texto": {"familia": "DM Sans"}},
      "logo": {"archivo": "logo.svg"},
      "tono": {"trato": "tú", "palabras_si": […], "palabras_no": […]}}
     ```
     Fuentes incluidas: Fraunces, DM Sans, Instrument Sans y Geist. Si pide otra, que te pase el archivo .woff2 y ponlo en `"archivo"`. Si no hay logo en SVG, deja `logo.svg` con el nombre en texto y avísalo.
4. **Fotos.** Crea `clientes/<nombre>/fotos/`. Si tiene fotos, que las deje ahí (las que tengan derechos: suyas o con licencia). Si no, las piezas usan los huecos de foto con las formas de la marca.
5. **Comprueba:** `python3 herramientas/comprobar.py`, y arregla hasta que salga «Sin errores». Mira en la salida el contraste de su paleta: si algún fondo no llega, propón el cambio de color.
6. **Resume** en 3 líneas: el cliente, la oferta que se va a anunciar y el siguiente paso («¿Escribo los ángulos y textos del primer lote?»).
