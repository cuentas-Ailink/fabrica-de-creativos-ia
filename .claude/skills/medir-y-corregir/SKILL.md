---
name: medir-y-corregir
description: Mide los resultados de cada anuncio de un cliente en Meta, dice cuáles funcionan, propone qué pausar, a qué subir presupuesto y qué variar, y prepara las variaciones del ganador para la próxima tanda. Úsala con «cómo van los anuncios», «mide los resultados», «qué anuncio funciona», «corrige la campaña», «haz variaciones del que funciona», o cada mañana en la tarea programada.
---

# Medir y corregir

**Nada se cambia en Meta sin que una persona lo apruebe con su nombre.** Tú mides, explicas y propones.

## 1. Los datos

- **Sin conexión (siempre funciona):** la persona exporta del Administrador de anuncios el informe **por anuncio y por
  día** (columnas: Día, Nombre del anuncio, Importe gastado, Impresiones, Clics en el enlace, Resultados, Frecuencia) y
  lo deja en `clientes/<cliente>/resultados/`. Pídeselo con esas palabras si no está.
- **Con la API de Marketing de Meta conectada** (un token del cliente en `claves.env`, nunca en el repositorio): el
  mismo informe se baja cada mañana. Sin token, no inventes datos.
- El nombre de cada anuncio empieza por el id del creativo (`C06 · testimonio · cuadrado`): así se sabe qué pieza es.

## 2. Las reglas del cliente

`clientes/<cliente>/reglas.json`: `coste_objetivo` (lo que puede pagar por resultado, de `cliente.md` o preguntado),
`gasto_minimo` para juzgar, `frecuencia_maxima`, `subida_presupuesto_pct` y `dias_recientes`. Las cuentas las hace
`medir.py`, no tú.

## 3. Medir

`python3 herramientas/medir.py clientes/<cliente>` → `resultados/informe.json` y la pestaña «Resultados» de la galería:
cada anuncio como ganador, prometedor, flojo, cansado (frecuencia alta y el CTR baja), perdedor o aprendiendo, y las
propuestas (pausar, subir presupuesto, variar, esperar) con su motivo en cifras.

En el chat, en 5 líneas: gasto, resultados y coste de la semana frente a la anterior, el mejor y el peor anuncio, y
las propuestas que esperan OK. No atribuyas una subida o bajada a un cambio si no hay datos que lo prueben.

## 4. Aprobar

Solo una persona: `python3 herramientas/medir.py clientes/<cliente> aprobar P04 --por "Nombre"` (o `descartar`). Lo
aprobado se aplica en el Administrador de anuncios (con la API, solo lo aprobado y nada más).

## 5. Variar

Para los ganadores y los cansados, antes escribe en el lote principal, en cada uno de esos creativos, `ganchos`: 1 o 2
titulares nuevos con el mismo ángulo y la voz del cliente (un texto, o `{"pregunta": "…"}` si la composición lleva
pregunta). Nunca inventes una cita de un cliente. Después:

`python3 herramientas/variar.py clientes/<cliente>` → un lote nuevo (la semana siguiente) con 3 variaciones de cada uno,
cambiando una sola cosa (gancho, foto o formato) para saber qué funciona. Luego `generar_lote.py` y la revisión de
siempre. El lote de variaciones no sustituye al principal en la demo.
