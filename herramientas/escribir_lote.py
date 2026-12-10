#!/usr/bin/env python3
"""Escribe el lote de un cliente con la API de Claude (los ángulos y los textos), lo revisa y lo genera.

Es lo mismo que hace Claude en su app con las skills `angulos-y-textos`, `generar-lote` y `revisar-lote`, pero sin la app:
lo usan el botón «Escribir y generar el lote» del panel y la tanda de la noche cuando hay clave de Claude.
Sin clave, el lote se pide en la app de Claude («haz el lote de <cliente>») y este programa no hace falta.

Uso:
    python3 herramientas/escribir_lote.py clientes/<cliente>              → escribe, revisa y genera el lote de hoy
    python3 herramientas/escribir_lote.py clientes/<cliente> --sin-generar
    python3 herramientas/escribir_lote.py clientes/<cliente> --fecha 2026-12-14

Las mismas reglas que en la app: Claude lee la ficha (cliente.md), el kit, las skills de criterio y el último lote del
cliente; no inventa precios (la revisión comprueba cada € contra la ficha); los errores que encuentra la revisión
automática se le devuelven para que los corrija (como mucho 3 rondas) y cada corrección queda en «revision_claude».
Nunca pisa un lote que ya existe: si ya hay uno con esa fecha, usa AAAA-MM-DD-2. Cuesta unos céntimos por lote
(se dice al final, con lo que ha medido la API).

Sale con: 0 listo · 1 quedan errores para una persona · 2 falta algo (clave, ficha) · 4 Claude o la conexión han fallado.
"""
import datetime, glob, json, os, re, subprocess, sys, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conexiones
import kit as kitmod
import revisar_lote
import seguro
import validar

RAIZ = kitmod.RAIZ
SKILLS = ["angulos-y-textos", "creativos-que-funcionan", "arquitectura-de-conversion", "diseno-grafico"]
EJEMPLO = os.path.join(RAIZ, "clientes", "nucleo-pilates", "lotes", "2026-11-30", "lote.json")
RONDAS = 3


def _leer(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def _sin_frontmatter(texto):
    return re.sub(r"\A---\n.*?\n---\n", "", texto, flags=re.S)


def sistema():
    """La parte fija (igual para todos los clientes y todos los lotes): se guarda en la caché de la API."""
    partes = [
        "Eres la fábrica de anuncios para Meta de una persona que da este servicio a negocios locales. Tu trabajo ahora es "
        "UNO: escribir el lote.json de un cliente (los ángulos, el texto de cada imagen y el texto de cada anuncio). "
        "No haces imágenes: las monta un programa con las plantillas, a partir de tu lote.json.\n\n"
        "Sigue al pie de la letra las instrucciones de la fábrica y las skills de criterio que vienen abajo. Escribe en "
        "español neutro (sin voseo) y, en las piezas, con la voz del kit del cliente.\n\n"
        "Reglas que no se saltan nunca:\n"
        "- No inventas precios, plazos, cifras, reseñas ni testimonios: solo lo que está en la ficha del cliente o en su kit. "
        "Un programa comprueba cada precio con € contra la ficha. Si falta un dato, lo dejas fuera.\n"
        "- Testimonios solo reales y con permiso. Si la ficha no trae ninguno, no uses la plantilla testimonio con una opinión inventada.\n"
        "- Reglas de Meta: nada de prometer resultados de salud, peso o cuerpo; nada de preguntar o afirmar rasgos personales de quien lo lee; "
        "nada de antes y después de cuerpos; urgencia solo con datos reales y con fecha (\"caduca\").\n"
        "- Cada cliente, solo lo suyo: fotos solo por los ids que te doy de su kit.\n"
        "- Si la ficha dice que el cliente es de ejemplo (<!-- Ejemplo -->), pon \"ejemplo\": \"…por qué…\" en el lote.\n\n"
        "Formato de la respuesta: SOLO el objeto JSON del lote, sin explicaciones antes ni después, dentro de un bloque ```json. "
        "Campos de primer nivel: cliente, fecha, nombre, url, oferta, creativos (14 a 18 conceptos) y, si propones metáforas, "
        "metaforas; si corriges algo que te señala la revisión, revision_claude con {id, campo, antes, despues, motivo}.",
        "# Instrucciones de la fábrica (CLAUDE.md)\n\n" + _leer(os.path.join(RAIZ, "CLAUDE.md")),
    ]
    for s in SKILLS:
        partes.append(f"# Skill `{s}`\n\n" + _sin_frontmatter(_leer(os.path.join(RAIZ, ".claude", "skills", s, "SKILL.md"))))
    ejemplo = _leer(EJEMPLO)
    if ejemplo:
        partes.append("# Lote de ejemplo (Núcleo Pilates, ficticio): el formato exacto de lote.json, con una plantilla de cada.\n"
                      "Úsalo SOLO como referencia del formato. Nunca copies sus textos, datos ni fotos.\n\n```json\n" + ejemplo + "\n```")
    return [{"type": "text", "text": "\n\n".join(partes), "cache_control": {"type": "ephemeral"}}]


def perfil_de(texto_cliente):
    m = re.search(r"<!--\s*perfil:\s*([a-z0-9-]+)\s*-->", texto_cliente)
    nombre = m.group(1) if m else "generico"
    ruta = os.path.join(RAIZ, "perfiles", nombre + ".md")
    return nombre, _leer(ruta) or _leer(os.path.join(RAIZ, "perfiles", "generico.md"))


def contexto_cliente(carpeta_cliente, fecha):
    nombre = os.path.basename(carpeta_cliente)
    ficha = _leer(os.path.join(carpeta_cliente, "cliente.md"))
    ruta_kit = kitmod.ruta_kit(carpeta_cliente)
    kit_bruto = json.loads(_leer(ruta_kit)) if ruta_kit else {}
    k = kitmod.cargar(carpeta_cliente)
    fotos = [{"id": i, "alt": f.get("alt", ""), "foco": f.get("foco")} for i, f in k["fotos"].items()]
    rdir = os.path.join(carpeta_cliente, "fotos", "recortes")
    recortes = sorted({os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(rdir, "*")) if p.lower().endswith((".png", ".webp"))})
    anteriores = []
    for p in sorted(glob.glob(os.path.join(carpeta_cliente, "lotes", "*", "lote.json")))[-2:]:
        try:
            l = seguro.leer_json(p)
            anteriores += [f"{c.get('id')} · {c.get('angulo')} · {c.get('plantilla')} · «{(c.get('imagen') or {}).get('titular') or (c.get('imagen') or {}).get('frase') or (c.get('imagen') or {}).get('producto') or ''}»"
                           for c in l.get("creativos", [])]
        except Exception:
            pass
    perfil, texto_perfil = perfil_de(ficha)
    partes = [
        f"Escribe el lote de esta semana del cliente «{k['nombre']}». Carpeta: clientes/{nombre}/. Fecha del lote: {fecha} "
        f"(\"cliente\": \"{nombre}\", \"fecha\": \"{fecha}\").",
        "## Ficha del cliente (cliente.md)\n\n" + ficha,
        "## Su kit de marca\n\n```json\n" + json.dumps(kit_bruto, ensure_ascii=False, indent=1) + "\n```",
        "## Fotos que puedes usar (por su id, \"foto\": \"<id>\")\n\n" + (json.dumps(fotos, ensure_ascii=False) if fotos else
            "Ninguna: el cliente no tiene fotos. Las piezas van en los lenguajes sin foto (A, B, C; D con metáforas) y lo dices en \"nombre\" o en un aviso."),
        "## Recortes (para la plantilla producto, \"recorte\": \"<id>\")\n\n" + (", ".join(recortes) if recortes else "Ninguno: no uses la plantilla producto."),
        "## Símbolo del logo\n\n" + ("Sí tiene símbolo: puedes usar \"juego\" en un tercio de los conceptos como mucho." if k.get("simbolo") else "No tiene símbolo: no uses \"juego\"."),
        f"## Perfil del sector ({perfil})\n\n" + texto_perfil,
    ]
    if anteriores:
        partes.append("## Conceptos de los últimos lotes (no repitas estos titulares ni la misma plantilla con el mismo ángulo)\n\n" + "\n".join(anteriores))
    partes.append("Devuelve solo el JSON del lote dentro de un bloque ```json.")
    return "\n\n".join(partes)


def sacar_json(texto):
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", texto, re.S)
    bruto = m.group(1) if m else texto[texto.find("{"): texto.rfind("}") + 1]
    try:
        d = json.loads(bruto)
    except ValueError as e:
        raise seguro.DatosRotos(f"Claude ha devuelto un JSON que no se puede leer ({e}).")
    if not isinstance(d, dict) or not isinstance(d.get("creativos"), list) or not d["creativos"]:
        raise seguro.DatosRotos("Claude ha devuelto un lote sin conceptos.")
    return d


def carpeta_libre(carpeta_cliente, fecha):
    base = os.path.join(carpeta_cliente, "lotes", fecha)
    if not os.path.exists(base):
        return base
    n = 2
    while os.path.exists(f"{base}-{n}"):
        n += 1
    return f"{base}-{n}"


def errores_de(carpeta_lote, usar_medidas):
    """Los errores de la revisión automática, en texto, para devolvérselos a Claude."""
    try:
        r = revisar_lote.revisar(carpeta_lote, usar_medidas=usar_medidas, guardar=False)
    except seguro.DatosRotos as e:
        return [f"Datos rotos: {linea}" for linea in str(e).splitlines()]
    out = []
    for cid, notas in r["por_creativo"].items():
        out += [f"{cid} · {x['campo']}: {x['mensaje']}" for x in notas if x["nivel"] == "error"]
    out += [f"Contraste · fondo {x['tema']} · {x['par']}: {x['ratio']} (mínimo {x['minimo']}). Cambia el fondo de esas piezas."
            for x in r["contraste"] if x["nivel"] == "error"]
    return out


def escribir(carpeta_cliente, fecha=None, generar=True, avisar=print):
    carpeta_cliente = os.path.abspath(carpeta_cliente)
    nombre = os.path.basename(carpeta_cliente)
    if not conexiones.clave_claude():
        raise conexiones.ErrorConexion("No hay clave de Claude: pégala en el panel (Conexiones → Claude) o pide el lote en la app de Claude.")
    _, errores = validar.validar_cliente(carpeta_cliente)
    if errores:
        raise seguro.DatosRotos("\n".join(errores))
    if "## La oferta de este lote" not in _leer(os.path.join(carpeta_cliente, "cliente.md")):
        raise seguro.DatosRotos(f"{nombre}: la ficha no tiene «La oferta de este lote». Escríbela en el panel (el cliente → La oferta).")
    fecha = fecha or datetime.date.today().isoformat()
    carpeta_lote = carpeta_libre(carpeta_cliente, fecha)
    fecha_lote = os.path.basename(carpeta_lote)
    t0, uso_total, modelo = time.time(), {}, conexiones.modelo_claude()

    def sumar(uso):
        for k2, v in uso.items():
            if isinstance(v, (int, float)):
                uso_total[k2] = uso_total.get(k2, 0) + v

    mensajes = [{"role": "user", "content": contexto_cliente(carpeta_cliente, fecha_lote)}]
    avisar(f"Claude está escribiendo los ángulos y los textos de {nombre} ({modelo})…")
    texto, uso = conexiones.pedir_claude(sistema(), mensajes, al_avanzar=None)
    sumar(uso)
    os.makedirs(carpeta_lote, exist_ok=True)
    ruta = os.path.join(carpeta_lote, "lote.json")
    estado = 0
    for ronda in range(RONDAS + 1):
        try:
            lote = sacar_json(texto)
            lote["cliente"], lote["fecha"] = nombre, fecha_lote
            seguro.escribir_json(ruta, lote)
            fallos = errores_de(carpeta_lote, usar_medidas=False)
        except seguro.DatosRotos as e:
            fallos = [str(e)]
        if not fallos and generar:
            avisar(f"Lote escrito: {len(lote['creativos'])} conceptos. Generando las piezas…")
            g = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "generar_lote.py"), carpeta_lote], capture_output=True, text=True)
            for linea in g.stdout.strip().splitlines()[-12:]:
                avisar(linea)
            if g.returncode == 0:
                break
            if g.returncode != 1:
                raise RuntimeError((g.stdout + g.stderr).strip()[-800:] or "La generación ha fallado.")
            fallos = errores_de(carpeta_lote, usar_medidas=True)
        elif not fallos:
            break
        if ronda == RONDAS:
            estado = 1
            avisar(f"Quedan {len(fallos)} errores para una persona (los dice la revisión de la galería).")
            break
        avisar(f"La revisión encuentra {len(fallos)} errores: se los paso a Claude para que los corrija (ronda {ronda + 1}).")
        mensajes = mensajes + [{"role": "assistant", "content": texto},
                               {"role": "user", "content": "La revisión automática ha encontrado estos errores:\n- " + "\n- ".join(fallos[:60]) +
                                "\n\nCorrígelos y devuelve el lote ENTERO otra vez (solo el JSON, en un bloque ```json). Añade a revision_claude "
                                "cada corrección: {id, campo, antes, despues, motivo}. No cambies lo que está bien."}]
        texto, uso = conexiones.pedir_claude(sistema(), mensajes)
        sumar(uso)
    coste = conexiones.coste_aproximado(uso_total, modelo)
    seguro.escribir_json(os.path.join(carpeta_lote, "escrito-con-api.json"),
                         {"modelo": modelo, "segundos": round(time.time() - t0, 1), "uso": uso_total, "coste_aproximado": round(coste, 3)})
    euros = f"{coste:.2f}".replace(".", ",")
    avisar(f"Listo en {time.time() - t0:.0f} s. Coste de Claude: unos {euros} € (lo que ha medido la API).")
    return carpeta_lote, estado


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    c = os.path.abspath(args[0] if os.path.isdir(args[0]) else os.path.join(RAIZ, "clientes", args[0]))
    if not os.path.isdir(c):
        print(f"No encuentro el cliente {args[0]}.")
        return 2
    fecha = args[args.index("--fecha") + 1] if "--fecha" in args else None
    try:
        carpeta, estado = escribir(c, fecha, generar="--sin-generar" not in args, avisar=lambda t: print(t, flush=True))
    except seguro.DatosRotos as e:
        print("No puedo escribir el lote:")
        for linea in str(e).splitlines():
            print(f"  - {linea}")
        return 2
    except conexiones.ErrorConexion as e:
        print(str(e))
        return 2 if "No hay clave" in str(e) else 4
    print(f"Galería: {os.path.relpath(os.path.join(carpeta, 'galeria.html'), RAIZ)}")
    return estado


if __name__ == "__main__":
    sys.exit(main())
