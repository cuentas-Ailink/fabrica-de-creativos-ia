# Metáforas (D) y fotos de banco libre

## Proponer 3 metáforas por cliente
Una metáfora visual cuenta una idea abstracta con un objeto o un indicador que todo el mundo conoce. Puede salir muy bien o no entenderse: por eso **se proponen tres y elige una persona**.

1. Busca la idea en `cliente.md`: lo que el cliente quiere que se sienta (tranquilidad, control, plazo, precio cerrado).
2. Escribe tres propuestas, cada una con una escena de las que dibuja la plantilla:
   - `indicador`: una aguja de un extremo a otro («Sorpresa» → «Precio cerrado»; «Primer día» → «Tu ritmo»). Campos: `izquierda`, `derecha`, `valor` (0 a 1, dónde queda la aguja).
   - `ecuacion`: «palabra + objeto = palabra» («Tu pelo + 15 min = Plan»). Campos: `izquierda`, `medio` (o un `recorte`), `derecha`.
   - `latido`: «sin» con una línea plana y «con» con un latido. Campos: `izquierda`, `derecha`, `medio` (o un `recorte`).
   - `cinta`: una cinta de aviso cruzada con la palabra repetida («303 · 130 · 30 ENE»). Campo: `palabra`.
3. Apúntalas en el lote y deja que la persona marque la que prefiere:
   ```json
   "metaforas": [
     {"id": "m1", "escena": "indicador", "idea": "Un indicador de «Sorpresa» a «Precio cerrado» con la aguja al final.", "elegida": true},
     {"id": "m2", "escena": "cinta", "idea": "Una cinta con «PRECIO CERRADO» repetido."},
     {"id": "m3", "escena": "ecuacion", "idea": "«Diagnosis + fotos = sin sorpresas»."}
   ]
   ```
   El concepto que la usa lleva `"metafora": "m1"`. Hasta que alguien marque `"elegida": true`, la revisión lo avisa y lista las tres ideas.
4. Que se entienda sin explicar. Si hay que explicarla, no vale: usa A, B o C.
5. Nada de dibujos: la escena es un indicador, una suma, una línea o una cinta en los colores del kit; el objeto, una foto recortada.

## Fotos de banco libre
Solo si el cliente no tiene fotos y la pieza gana con una (sobre todo E: un objeto recortado sobre color).

**Dónde buscar** (gratis, sin claves de pago), con `herramientas/banco.py`:
```
python3 herramientas/banco.py clientes/<cliente> buscar "brake disc"        # Openverse; si no responde, Wikimedia Commons
python3 herramientas/banco.py clientes/<cliente> bajar wc:184872469 --nombre disco-freno
```
`buscar` solo enseña fotos que se pueden usar en un anuncio y deja una hoja de miniaturas en `fotos/banco/.vistas/` para mirarlas antes de elegir. `bajar` comprueba otra vez la licencia, baja el original (JPG de unos 2000 px, sin metadatos) a `fotos/banco/` y apunta su línea en `CREDITOS.md`. Busca en inglés: hay muchas más fotos.
- **Licencias que sí:** CC0, dominio público (PDM) y CC BY (con atribución: se cita al autor en el texto del anuncio o en la web).
- **Que no:** NC (no comercial), ND (sin obras derivadas: un anuncio recorta y pone texto), SA (obligaría a compartir el anuncio con la misma licencia), GFDL, «todos los derechos reservados» y las que llevan avisos de marca registrada o de derechos de imagen.
- Si el banco responde «demasiadas peticiones», el programa espera y vuelve a probar; si sigue cerrado, lo dice.
- Unsplash o Pexels, a mano, si se pueden abrir: su licencia permite uso comercial sin atribución, pero se apunta igual.

**Qué foto sí:** un objeto, una herramienta, unas manos, un detalle, un material, un ambiente. Un disco de freno, una bujía, una llave inglesa; unas tijeras, un peine; una carpeta, una calculadora, un sello.
**Qué foto no:** caras que se reconozcan (no hay permiso de la persona), logos o marcas de otros a la vista, fotos de catálogo de una tienda o un fabricante, nada que parezca el local, el equipo, el trabajo o los clientes del negocio.

**Cómo se guarda:**
1. El original en `clientes/<cliente>/fotos/banco/<nombre>.jpg`.
2. Una línea en `clientes/<cliente>/fotos/banco/CREDITOS.md`:
   `| disco-freno.jpg | CC0 | Autor | https://enlace-a-la-foto |`
3. Si va recortada: `python3 herramientas/recortar.py clientes/<cliente> fotos/banco/disco-freno.jpg --id disco-freno`.
4. En el lote, el concepto lleva `"origen": "banco libre"` y la cita (`"foto"` o `"recorte"`). La revisión da error si el archivo no está en `CREDITOS.md` o si el texto dice «nuestro taller», «nuestro equipo», «nuestros clientes»… encima.

**Si el banco no se puede abrir** (sin internet, o la red lo bloquea): no se busca otro camino. Las piezas salen en A, B, C o D, y el resumen lo dice para que una persona consiga fotos.
