#!/usr/bin/env python3
"""Revisa un lote con reglas fijas: lo que se puede medir lo mide un programa, no la IA.

Comprueba campos que faltan, largos de texto (los de Meta), contraste de colores (WCAG), palabras
y promesas que Meta rechaza en anuncios de salud y bienestar, precios que no están en el cliente,
signos de puntuación, contenido de ejemplo, fechas que caducan y lo que midió el render: texto que no cabe
o que cae en la zona tapada de las historias y, con las reglas de arquitectura-de-conversion, que cada pieza
tenga una sola llamada a la acción, que el texto no pase de 20 palabras o del 20 % de la superficie, que
ninguna letra baje de 30 px (≈ 11 px en el móvil) y que el botón contraste (texto 4,5 : 1, botón 3 : 1).

Uso: python3 herramientas/revisar_lote.py clientes/<cliente>/lotes/<fecha>
Escribe revision.json en esa carpeta y un resumen en pantalla. Sale con 1 si hay errores.
"""
import datetime, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
import seguro

RAIZ = kitmod.RAIZ
ANGULOS = ["dolor", "oferta", "prueba-social", "objecion", "urgencia", "antes-despues", "testimonio", "comparativa", "como-funciona", "faq"]
FORMATOS = ["cuadrado", "vertical", "historia", "carrusel"]
OBLIGATORIOS = {
    "tipografica": ["titular"], "foto-franja": ["titular"], "foto-panel": ["titular"], "arco": ["titular"], "testimonio": ["cita", "nombre"],
    "precio": ["producto", "precio"], "beneficios": ["titular", "puntos"], "antes-despues": ["antes", "despues"],
    "pregunta": ["pregunta", "respuesta"], "comparativa": ["titular", "columnas", "filas"], "pasos": ["titular", "pasos"],
    "faq": ["titular", "preguntas"], "horarios": ["titular", "grupos"], "dato": ["cifra", "titular"], "carrusel": ["laminas"],
    "producto": ["recorte"], "metafora": ["frase", "escena"],
}
LENGUAJES = {"A": "letra enorme", "B": "palabra en caja", "C": "retícula y cifra", "D": "metáfora visual", "E": "producto recortado"}
ESCENAS = ["indicador", "ecuacion", "latido", "cinta"]
# Juego con el logo (creativos-que-funcionan § 2): el símbolo de la marca como recurso gráfico, en una parte del lote.
JUEGOS = ["gigante", "ventana", "trama", "firma"]
JUEGO_MAX = 1 / 3
# Fotos de banco libre: nunca se presentan como del cliente (su local, su equipo, su trabajo, sus clientes).
PROPIAS = r"\b(nuestr[oa]s?|mi|mis)\s+(taller|local|equipo|tienda|peluquer\w*|sal[oó]n|estudio|oficina|clientes?|trabajos?|obra|cocina|sala)\b"
# Botones de Meta Ads (texto en español → valor de la importación masiva).
CTAS = {"Reservar": "BOOK_TRAVEL", "Más información": "LEARN_MORE", "Obtener oferta": "GET_OFFER", "Registrarte": "SIGN_UP",
        "Enviar mensaje": "MESSAGE_PAGE", "Enviar mensaje de WhatsApp": "WHATSAPP_MESSAGE", "Contactarnos": "CONTACT_US",
        "Comprar": "SHOP_NOW", "Solicitar presupuesto": "GET_QUOTE", "Llamar": "CALL_NOW", "Suscribirte": "SUBSCRIBE",
        "Pedir ahora": "ORDER_NOW", "Ver menú": "SEE_MENU", "Descargar": "DOWNLOAD", "Solicitar ahora": "APPLY_NOW"}
LARGOS = {"titular": 40, "texto_principal": 125, "descripcion": 30}
# arquitectura-de-conversion (las mismas que plantillas.js → REGLAS)
TEXTO_MIN_PX, MAX_PALABRAS, MAX_AREA, AREA_ERROR = 30, 20, 0.20, 0.40
FONDO_POR_DEFECTO = {"tipografica": "claro", "foto-franja": "claro", "foto-panel": "destacado", "arco": "destacado", "testimonio": "lino", "precio": "claro",
                     "beneficios": "lino", "antes-despues": "claro", "pregunta": "claro", "comparativa": "lino", "pasos": "claro", "faq": "destacado",
                     "horarios": "claro", "dato": "destacado", "carrusel": "claro", "producto": "primario", "metafora": "primario"}

# Reglas de Meta para anuncios (salud, bienestar, atributos personales). Se revisan sobre el texto de la imagen y del anuncio.
VETADAS = [
    (r"\bpierde\w*\s+\d+\s*(kg|kilos)|\bkilos?\s+menos|\badelgaz", "Promete pérdida de peso: Meta lo rechaza en anuncios de bienestar."),
    (r"\bquema\w*\s+(grasa|calor)|\bquemagrasa", "«Quemar grasa» es una promesa de resultado físico."),
    (r"\bcura\w*\b|\bsana\s+tu\b|\belimina\w*\s+el\s+dolor|\badiós\s+al\s+dolor|\bsin\s+dolor\s+para\s+siempre", "Promete curar o quitar dolor: no se puede afirmar en un anuncio."),
    (r"\bgarantiz\w*|\b100\s*%\s*(seguro|efectivo|garantizado)", "Garantiza resultados."),
    (r"\ben\s+\d+\s+(días|semanas)\s+(verás|notarás|conseguirás|tendrás)|\bresultados\s+en\s+\d+", "Promete resultados en un plazo."),
    (r"¿\s*(tienes|sufres|padeces|te\s+duele|estás\s+(gord|cansad|deprimid))", "Pregunta por un rasgo personal o de salud de quien lo lee (atributos personales de Meta)."),
    (r"\b(tu|tus)\s+(sobrepeso|kilos|barriga|michelines|lesión|enfermedad|ansiedad|depresión)", "Habla de un rasgo físico o de salud de quien lo lee (atributos personales de Meta)."),
    (r"\bcuerpo\s+(10|perfecto|de\s+verano)|\bvientre\s+plano|\btonific\w*", "Promete un cambio de cuerpo."),
    (r"\bmilagro\w*|\bincreíble\s+transformación|\btransformación\s+total", "Exageración que Meta y el cliente no quieren."),
    (r"\bfisioterap\w*|\brehabilitaci\w*|\btratamiento\b", "Suena a servicio sanitario: solo si el negocio lo es y lo puede acreditar."),
    (r"\bsin\s+excusas\b", "Tono culpabilizador."),
]


def texto_de(v):
    if isinstance(v, str):
        return [v]
    if isinstance(v, (int, float)):
        return [str(v)]
    if isinstance(v, list):
        return [s for x in v for s in texto_de(x)]
    if isinstance(v, dict):
        return [s for x in v.values() for s in texto_de(x)]
    return []


def limpio(s):
    return s.replace("*", "").replace("\n", " ")


def temas_usados(lote, medidas=None):
    """Los fondos que se usan: los del lote y, si ya se ha generado, los que eligieron las plantillas (los lenguajes sin foto rotan el fondo)."""
    medidos = {(m.get("medida") or {}).get("tema") for m in (medidas or {}).values()} - {None, ""}
    if medidos:   # ya generado: los fondos que se han pintado de verdad
        return sorted(medidos | {c["fondo"] for c in lote.get("creativos", []) if c.get("fondo")})
    t = {c.get("fondo") or FONDO_POR_DEFECTO.get(c.get("plantilla"), "claro") for c in lote.get("creativos", [])}
    return sorted(t)


def color(regla, colores):
    if isinstance(regla, list):
        return kitmod.mezcla(colores[regla[0]], colores[regla[1]], regla[2])
    return colores[regla]


def pintar_tema(t, c):
    """Los colores de un fondo, con las mismas reglas que plantillas.js (función tema)."""
    mejor = lambda fondo, roles: max((c[r] for r in roles if r in c), key=lambda h: kitmod.contraste(h, fondo))

    def elige(fondo, cand, distinto=None):
        ok = [r for r in cand if r in c and c[r] != distinto and kitmod.contraste(c[r], fondo) >= 3]
        return c[ok[0]] if ok else mejor(fondo, cand)
    o = {"bg": color(t["bg"], c)}
    o["tx"] = mejor(o["bg"], ["claro", "texto"]) if t["tx"] == "auto" else color(t["tx"], c)
    o["sub"] = kitmod.mezcla(o["tx"], o["bg"], t["sub"][1]) if isinstance(t["sub"], list) and t["sub"][0] == "auto" else color(t["sub"], c)
    o["ac"] = elige(o["bg"], t["ac"][1:]) if isinstance(t["ac"], list) and t["ac"][0] == "elige" else color(t["ac"], c)
    o["sac"] = mejor(o["ac"], ["claro", "texto"]) if t["sac"] == "auto" else color(t["sac"], c)
    mk = t.get("mk")
    o["mk"] = elige(o["bg"], mk[1:], o["ac"]) if isinstance(mk, list) and mk[0] == "elige" else o["tx"]
    return o


def revisar_contraste(lote, kit, medidas=None):
    temas = json.load(open(os.path.join(RAIZ, "plantillas", "temas.json"), encoding="utf-8"))
    out = []
    pares = [("tx", "bg", "Texto sobre el fondo", 4.5), ("sub", "bg", "Texto secundario sobre el fondo", 4.5),
             ("sac", "ac", "Texto del botón sobre el botón", 4.5), ("ac", "bg", "Botón sobre el fondo", 3.0),
             ("mk", "bg", "Palabras marcadas sobre el fondo (letra grande)", 3.0)]
    for nombre in temas_usados(lote, medidas):
        t = temas.get(nombre)
        if not t:
            out.append({"tema": nombre, "par": "—", "ratio": 0, "nivel": "error", "mensaje": f"El fondo «{nombre}» no existe en plantillas/temas.json."})
            continue
        p = pintar_tema(t, kit["colores"])
        for a, b, que, minimo in pares:
            r = kitmod.contraste(p[a], p[b])
            nivel = "ok" if r >= minimo else ("aviso" if r >= 3.0 else "error")
            out.append({"tema": nombre, "par": que, "colores": [p[a], p[b]],
                        "ratio": round(r, 2), "minimo": minimo, "nivel": nivel})
    return out


def revisar(carpeta_lote, usar_medidas=True, guardar=True):
    """Revisa el lote. usar_medidas=False ignora las medidas de un render anterior (la revisión rápida de antes de
    generar); guardar=False no escribe revision.json. Si los datos están rotos, lanza seguro.DatosRotos."""
    import validar
    lote, rotos = validar.validar_lote(carpeta_lote)
    if rotos:
        raise seguro.DatosRotos("\n".join(rotos))
    carpeta_cliente = os.path.dirname(os.path.dirname(os.path.abspath(carpeta_lote)))
    kit = kitmod.cargar(carpeta_cliente)
    ruta_cliente = os.path.join(carpeta_cliente, "cliente.md")
    cliente_txt = open(ruta_cliente, encoding="utf-8").read() if os.path.exists(ruta_cliente) else ""
    precios_ok = set(re.findall(r"(\d+(?:[.,]\d+)?)\s*€", cliente_txt))
    medidas = {}
    pm = os.path.join(carpeta_lote, "medidas.json")
    if usar_medidas and os.path.exists(pm):
        medidas = seguro.leer_json(pm)
    vetadas_cliente = [w.lower() for w in (kit.get("tono") or {}).get("palabras_no", [])]

    por, n = {}, 0
    titulares, lenguajes_medidos = {}, {}
    recortes_dir = os.path.join(carpeta_cliente, "fotos", "recortes")
    calidad = {}
    if os.path.exists(os.path.join(recortes_dir, "calidad.json")):
        calidad = seguro.leer_json(os.path.join(recortes_dir, "calidad.json"), "fotos/recortes/calidad.json")
    creditos_banco = ""
    pb = os.path.join(carpeta_cliente, "fotos", "banco", "CREDITOS.md")
    if os.path.exists(pb):
        creditos_banco = open(pb, encoding="utf-8").read()
    metaforas = {m.get("id"): m for m in lote.get("metaforas", []) if isinstance(m, dict)}

    def nota(cid, nivel, campo, mensaje):
        por.setdefault(cid, []).append({"nivel": nivel, "campo": campo, "mensaje": mensaje})

    hoy = datetime.date.today()
    for c in lote.get("creativos", []):
        cid = c.get("id", "?")
        por.setdefault(cid, [])
        img, an = c.get("imagen") or {}, c.get("anuncio") or {}
        n += 4
        if c.get("angulo") not in ANGULOS:
            nota(cid, "error", "angulo", f"Ángulo «{c.get('angulo')}» desconocido. Usa uno de: {', '.join(ANGULOS)}.")
        if c.get("plantilla") not in OBLIGATORIOS:
            nota(cid, "error", "plantilla", f"Plantilla «{c.get('plantilla')}» desconocida.")
        for f in c.get("formatos", []):
            if f not in FORMATOS:
                nota(cid, "error", "formatos", f"Formato «{f}» desconocido.")
        if ("carrusel" in c.get("formatos", [])) != (c.get("plantilla") == "carrusel"):
            nota(cid, "error", "formatos", "El formato carrusel va solo con la plantilla carrusel, y al revés.")
        for campo in OBLIGATORIOS.get(c.get("plantilla"), []):
            n += 1
            if not img.get(campo):
                nota(cid, "error", campo, f"Falta «{campo}» en el texto de la imagen.")
        if c.get("juego"):
            n += 1
            if c["juego"] not in JUEGOS:
                nota(cid, "error", "juego", f"Juego con el logo «{c['juego']}» desconocido. Usa uno de: {', '.join(JUEGOS)}.")
            elif c["juego"] != "firma" and not kit.get("simbolo"):
                nota(cid, "error", "juego", f"«{c['juego']}» usa el símbolo de la marca y el kit no trae ninguno (logo → simbolo en el kit). Quítalo o usa «firma».")
        if c.get("plantilla") == "carrusel":
            nl = len(img.get("laminas", []))
            if not 2 <= nl <= 10:
                nota(cid, "error", "laminas", f"Un carrusel de Meta lleva de 2 a 10 láminas; este tiene {nl}.")

        # Recortes (lenguajes D y E): que existan y que el borde esté limpio
        for clave in {x.get("recorte") for x in [c, img] + list(img.get("laminas") or []) if isinstance(x, dict) and x.get("recorte")}:
            n += 1
            if not any(os.path.isfile(os.path.join(recortes_dir, clave + e)) for e in (".webp", ".png")):
                nota(cid, "error", "recorte", f"Falta el recorte «{clave}» en fotos/recortes/: hazlo con herramientas/recortar.py o a mano (Photoroom web, Canva) y guárdalo como {clave}.png.")
            elif (calidad.get(clave) or {}).get("nivel") == "repasar":
                nota(cid, "aviso", "recorte", f"El recorte «{clave}» tiene el borde dudoso ({calidad[clave].get('motivo', '')}): repasar recorte en Photoroom (web gratis) y guardarlo como {clave}.png.")
        if c.get("plantilla") == "metafora":
            if img.get("escena") and img["escena"] not in ESCENAS:
                nota(cid, "error", "escena", f"Escena «{img['escena']}» desconocida. Usa una de: {', '.join(ESCENAS)}.")
            idea = c.get("metafora") or img.get("idea")
            if not metaforas:
                nota(cid, "aviso", "metafora", "La metáfora no viene de las 3 propuestas del lote («metaforas»): que una persona elija entre tres antes de publicar.")
            elif idea not in metaforas:
                nota(cid, "aviso", "metafora", f"La metáfora «{idea}» no está entre las propuestas del lote ({', '.join(map(str, metaforas))}).")
            elif not metaforas[idea].get("elegida"):
                nota(cid, "aviso", "metafora", f"La metáfora «{idea}» no la ha elegido nadie todavía: una persona marca \"elegida\": true en la que prefiera.")
        # Fotos de banco libre: con su crédito y sin presentarlas como del cliente
        if any(isinstance(x, dict) and str(x.get("origen", "")).lower().startswith("banco") for x in [c, img] + list(img.get("laminas") or [])):
            n += 2
            claves = [x.get("foto") or x.get("recorte") for x in [c, img] + list(img.get("laminas") or []) if isinstance(x, dict) and (x.get("foto") or x.get("recorte"))]
            for clave in claves:
                if clave and os.path.splitext(os.path.basename(clave))[0] not in creditos_banco:
                    nota(cid, "error", "banco", f"La foto «{clave}» es de banco libre y no está en fotos/banco/CREDITOS.md (licencia, autor y enlace).")
            m = re.search(PROPIAS, " ".join(limpio(x) for x in texto_de(img) + texto_de(an)), re.I)
            if m:
                nota(cid, "error", "banco", f"«{m.group(0)}» sobre una foto de banco libre: no es del cliente. Cambia el texto o usa una foto suya.")

        # Texto del anuncio
        for campo, maximo in LARGOS.items():
            n += 1
            v = an.get(campo, "")
            if not v:
                nota(cid, "error" if campo != "descripcion" else "aviso", campo, f"Falta «{campo}» del anuncio.")
            elif len(v) > maximo:
                nota(cid, "aviso", campo, f"{len(v)} caracteres (recomendado {maximo} como mucho): Meta lo corta en el móvil.")
        n += 1
        if an.get("cta") not in CTAS:
            nota(cid, "error", "cta", f"Botón «{an.get('cta')}» no es un botón de Meta. Usa uno de: {', '.join(CTAS)}.")
        t = limpio(an.get("titular", "")).lower()
        if t:
            titulares.setdefault(t, []).append(cid)

        # Todo el texto: reglas de Meta, palabras del cliente, puntuación, precios
        textos = [limpio(s) for s in texto_de(img) + texto_de({k: v for k, v in an.items() if k != "cta"})]
        todo = " ".join(textos)
        bloques = img.get("laminas") if c.get("plantilla") == "carrusel" else [img]
        for i, b in enumerate(bloques or []):
            n += 1
            palabras_img = len(" ".join(limpio(s) for s in texto_de(b)).split())
            if palabras_img > (30 if c.get("plantilla") == "carrusel" else 60):
                donde = f"La lámina {i + 1} lleva" if c.get("plantilla") == "carrusel" else "Lleva"
                nota(cid, "aviso", "imagen", f"{donde} {palabras_img} palabras sobre la imagen: es mucho texto para un anuncio.")
        for patron, motivo in VETADAS:
            n += 1
            m = re.search(patron, todo, re.I)
            if m:
                nota(cid, "error", "meta", f"«{m.group(0)}»: {motivo}")
        for w in vetadas_cliente:
            n += 1
            if re.search(r"\b" + re.escape(w) + r"\w*", todo, re.I):
                nota(cid, "error", "tono", f"Usa «{w}», que el cliente no quiere (kit → tono → palabras_no).")
        for s in textos:
            n += 2
            if s.count("?") != s.count("¿"):
                nota(cid, "aviso", "ortografia", f"Falta un «¿» o un «?»: «{s[:60]}»")
            if s.count("!") != s.count("¡"):
                nota(cid, "aviso", "ortografia", f"Falta un «¡» o un «!»: «{s[:60]}»")
            if re.search(r"\s[,.;:?!]|\s{2,}", s):
                nota(cid, "aviso", "ortografia", f"Espacio de más: «{s[:60]}»")
            if re.search(r"\b[A-ZÁÉÍÓÚÑ]{5,}\b", s) and not re.search(r"\b(UTM|URL|IVA|WCAG)\b", s):
                nota(cid, "aviso", "estilo", f"Palabra en mayúsculas: Meta y la marca prefieren minúsculas. «{s[:60]}»")
            if re.search(r"[\U0001F300-\U0001FAFF☀-➿]", s):
                nota(cid, "aviso", "estilo", "Lleva emojis: la marca no los usa en las piezas.")
            if "{{" in s or "[COMPLETAR" in s.upper() or re.search(r"\bXX+\b", s):
                nota(cid, "error", "hueco", f"Hueco sin rellenar: «{s[:60]}»")
        precios = set(re.findall(r"(\d+(?:[.,]\d+)?)\s*€", todo))
        if img.get("precio"):
            precios.add(str(img["precio"]).split()[0])
        for p in precios:
            n += 1
            if p not in precios_ok:
                nota(cid, "error", "precio", f"El precio {p} € no está en cliente.md: no se inventan precios.")
        if c.get("ejemplo"):
            nota(cid, "aviso", "ejemplo", c["ejemplo"] if isinstance(c["ejemplo"], str) else "Contenido de ejemplo: sustitúyelo por el real antes de publicar.")
        if c.get("caduca"):
            try:
                d = datetime.date.fromisoformat(c["caduca"])
                # En un cliente de ejemplo (ficticio, `<!-- Ejemplo` en cliente.md) los datos con fecha son de mentira:
                # que caduquen con el calendario no debe bloquear la demo. En un cliente real, sí es un error.
                ejemplo_cliente = cliente_txt.lstrip().startswith("<!-- Ejemplo")
                nivel = "error" if d < hoy and not ejemplo_cliente else "aviso"
                nota(cid, nivel, "caduca", f"Lleva datos con fecha (plazas, horarios). {'Ya caducó' if d < hoy else 'Caduca'} el {d.strftime('%d/%m/%Y')}: compruébalos el día que se publique.")
            except ValueError:
                nota(cid, "aviso", "caduca", "La fecha de «caduca» no es AAAA-MM-DD.")

        # Lo que midió el render
        ctas_carrusel = {}
        for clave, m in medidas.items():
            if not clave.startswith(cid + "|"):
                continue
            f, lam = clave.split("|")[1], clave.split("|")[2]
            donde = f"en la lámina {int(lam) + 1}" if f == "carrusel" else f"en {f}"
            for a in m.get("ajustes", []):
                n += 1
                if a.get("desborda"):
                    nota(cid, "error", a["campo"], f"En {f}, el texto «{a['campo']}» no cabe ni encogido: acórtalo.")
                elif a.get("escala", 1) < 0.62 and not a.get("llena"):
                    nota(cid, "aviso", a["campo"], f"En {f}, «{a['campo']}» se ha encogido al {round(a['escala'] * 100)} %: quedaría mejor más corto.")
            for campo in m.get("zona", []):
                nota(cid, "aviso", campo, f"En la historia, «{campo}» cae en la zona que tapan el nombre o el botón.")
            md = m.get("medida")
            if not md:
                continue
            n += 4
            if f == "carrusel":
                ctas_carrusel[lam] = md["ctas"]
            elif md["ctas"] > 1:
                nota(cid, "error", "cta", f"En {f} hay {md['ctas']} llamadas a la acción: tiene que haber una sola.")
            elif md["ctas"] == 0:
                nota(cid, "aviso", "cta", f"En {f} no hay llamada a la acción en la imagen: añade «cta» (verbo + objeto).")
            if md["palabras"] > MAX_PALABRAS and md["area"] > MAX_AREA:
                nivel = "error" if md["area"] > AREA_ERROR else "aviso"
                nota(cid, nivel, "texto", f"{donde.capitalize()}, {md['palabras']} palabras que ocupan el {round(md['area'] * 100)} % de la imagen "
                                          f"(como mucho 20 palabras o el 20 %): pasa lo demás al texto del anuncio.")
            if md.get("min_px") and md["min_px"] < TEXTO_MIN_PX:
                nota(cid, "error", "tamano", f"{donde.capitalize()}, «{md.get('min_texto', '')}» sale a {md['min_px']:g} px: en el móvil se ve a menos de 11 px (mínimo {TEXTO_MIN_PX} px).")
            b = md.get("boton")
            if b:
                if b["texto"] < 4.5:
                    nota(cid, "error", "cta", f"{donde.capitalize()}, el texto del botón contrasta {b['texto']} : 1 con el botón (mínimo 4,5 : 1).")
                if b.get("contra_fondo") is not None and b["contra_fondo"] < 3:
                    nota(cid, "error", "cta", f"{donde.capitalize()}, el botón contrasta {b['contra_fondo']} : 1 con lo que tiene detrás (mínimo 3 : 1): no se ve como botón.")
                if b.get("alto") and b["alto"] < 96 and (kit.get("estilo") or {}).get("boton") != "subrayado":
                    nota(cid, "aviso", "cta", f"{donde.capitalize()}, el botón mide {b['alto']} px de alto (mejor 96 o más).")
            # creativos-que-funcionan: logo que se vea, jerarquía clara y un protagonista grande en las piezas sin foto
            L = md.get("lenguaje")
            if L:
                lenguajes_medidos.setdefault(cid, set()).add(L)
            lg = md.get("logo")
            if L and lg and (lg["alto"] < 40 or lg["ancho"] < 140):
                nota(cid, "aviso", "logo", f"{donde.capitalize()}, el logo mide {lg['ancho']} × {lg['alto']} px: casi no se ve (mínimo 140 × 40).")
            if c.get("juego") in JUEGOS and (c["juego"] == "firma" or kit.get("simbolo")) and not md.get("juego"):
                nota(cid, "aviso", "juego", f"{donde.capitalize()}, el juego «{c['juego']}» no ha salido (no cabe en esta plantilla o ningún color deja leer el texto encima).")
            if L and lg and lg.get("ancho_pct", 0) > 0.5 and md.get("juego") != "firma":
                nota(cid, "aviso", "logo", f"{donde.capitalize()}, el logo ocupa el {round(lg['ancho_pct'] * 100)} % del ancho: le quita sitio al mensaje.")
            if L in ("A", "B", "C") and md.get("llena") and md.get("jerarquia") and md["jerarquia"] < 2:
                nota(cid, "aviso", "jerarquia", f"{donde.capitalize()}, la letra más grande es solo {md['jerarquia']:g} veces la siguiente: sin un protagonista claro (mejor 2 veces o más).")
            if L in ("A", "B", "C") and md.get("llena") and md.get("max_px") and md["max_px"] < (110 if L != "C" else 140):
                nota(cid, "aviso", "jerarquia", f"{donde.capitalize()}, el protagonista sale a {md['max_px']:g} px: sin foto, el texto es la imagen y tiene que verse desde lejos (acórtalo).")
            if md.get("titular_contraste") and md["titular_contraste"] < 4.5:
                nota(cid, "error" if md["titular_contraste"] < 3 else "aviso", "contraste", f"{donde.capitalize()}, el texto más grande contrasta {md['titular_contraste']} : 1 con su fondo (mínimo 4,5 : 1).")
        if ctas_carrusel:
            total = sum(ctas_carrusel.values())
            if total > 1:
                nota(cid, "error", "cta", f"El carrusel lleva {total} llamadas a la acción: una sola, en la última lámina.")
            elif total == 0:
                nota(cid, "aviso", "cta", "El carrusel no lleva llamada a la acción: ponla en la última lámina.")
        for clave in [c.get("foto")] + [b.get("foto") for b in ([img] + list(img.get("laminas") or [])) if isinstance(b, dict)]:
            n += 1 if clave else 0
            if clave and clave not in (kit.get("fotos") or {}) and not any(
                    os.path.isfile(p) and seguro.dentro_de(p, carpeta_cliente) for p in (os.path.join(carpeta_cliente, clave), os.path.join(carpeta_cliente, "fotos", clave))):
                nota(cid, "error", "foto", f"Falta la foto «{clave}»: no está en el kit ni en clientes/{os.path.basename(carpeta_cliente)}/fotos/. "
                                          f"Ponla ahí (con ese nombre) o quita «foto» de este concepto.")

    de = {c.get("id"): c.get("de") for c in lote.get("creativos", [])}
    for t, ids in titulares.items():
        if len(ids) > 1 and not (len({de.get(i) for i in ids}) == 1 and de.get(ids[0])):   # variaciones del mismo: a propósito
            for cid in ids:
                nota(cid, "aviso", "titular", f"Mismo titular del anuncio que {', '.join(i for i in ids if i != cid)}: Meta los tratará como casi iguales.")

    contraste = revisar_contraste(lote, kit, medidas)
    n += len(contraste)
    angulos = sorted({c.get("angulo") for c in lote.get("creativos", [])})
    formatos = {}
    for c in lote.get("creativos", []):
        for f in c.get("formatos", []):
            formatos[f] = formatos.get(f, 0) + 1
    generales = []
    if len(angulos) < 5 and not lote.get("variaciones_de"):   # un lote de variaciones prueba pocos ángulos a propósito
        generales.append({"nivel": "aviso", "mensaje": f"Solo {len(angulos)} ángulos distintos: para probar de verdad, mejor 6 o más."})
    if not kit.get("estilo_del_kit"):
        generales.append({"nivel": "aviso", "mensaje": "El kit no trae «estilo» (pesos, alineación, esquinas, botón, grafismo): las piezas salen con el estilo neutro. Añádelo al kit (skill adaptar-negocio)."})
    sin_foto = [c.get("id") for c in lote.get("creativos", []) if not c.get("foto") and not (c.get("imagen") or {}).get("foto") and not any(isinstance(b, dict) and b.get("foto") for b in (c.get("imagen") or {}).get("laminas") or [])]
    if kit.get("fotos") and len(sin_foto) > len(lote.get("creativos", [])) / 2:
        generales.append({"nivel": "aviso", "mensaje": f"El cliente tiene fotos y {len(sin_foto)} de {len(lote.get('creativos', []))} conceptos van sin foto: una foto real para el dedo mejor que un fondo liso."})
    usados = set().union(*lenguajes_medidos.values()) if lenguajes_medidos else set()
    if len(lenguajes_medidos) >= 4 and len(usados & {"A", "B", "C", "D", "E"}) < 2:
        generales.append({"nivel": "aviso", "mensaje": f"Las piezas sin foto salen todas en el mismo lenguaje ({', '.join(sorted(usados))}): mezcla al menos dos (A, B, C, D, E) para que Meta tenga creativos distintos."})
    con_juego = [c.get("id") for c in lote.get("creativos", []) if c.get("juego")]
    total_c = len(lote.get("creativos", []))
    if con_juego and len(con_juego) > max(1, round(total_c * JUEGO_MAX)):
        generales.append({"nivel": "aviso", "mensaje": f"El juego con el logo va en {len(con_juego)} de {total_c} conceptos ({', '.join(con_juego)}): úsalo en una parte del lote (un tercio como mucho), si no deja de llamar la atención y el lote parece todo igual."})
    if metaforas and not any(m.get("elegida") for m in metaforas.values()):
        generales.append({"nivel": "aviso", "mensaje": "Hay " + str(len(metaforas)) + " metáforas propuestas y ninguna elegida: " + " · ".join(f"{i}: {m.get('idea', '')}" for i, m in metaforas.items()) + ". Una persona marca \"elegida\": true en una."})
    if "historia" not in formatos:
        generales.append({"nivel": "aviso", "mensaje": "Ninguna pieza en formato historia (9:16): Meta la usa en historias y reels."})

    todas = [x for v in por.values() for x in v] + [x for x in contraste if x["nivel"] != "ok"] + generales
    errores = sum(1 for x in todas if x["nivel"] == "error")
    avisos = sum(1 for x in todas if x["nivel"] == "aviso")
    res = {"lote": os.path.basename(os.path.abspath(carpeta_lote)), "revisado": datetime.datetime.now().isoformat(timespec="seconds"),
           "totales": {"comprobaciones": n, "errores": errores, "avisos": avisos, "creativos": len(lote.get("creativos", []))},
           "por_creativo": por, "contraste": contraste, "generales": generales,
           "cobertura": {"angulos": angulos, "formatos": formatos, "lenguajes": sorted(usados), "juegos": {c.get("id"): c.get("juego") for c in lote.get("creativos", []) if c.get("juego")}}, "medido": bool(medidas)}
    if guardar:
        seguro.escribir_json(os.path.join(carpeta_lote, "revision.json"), res)
    return res


def imprimir(res):
    t = res["totales"]
    print(f"Revisión: {t['comprobaciones']} comprobaciones · {t['errores']} errores · {t['avisos']} avisos")
    for cid, notas in res["por_creativo"].items():
        for x in notas:
            print(f"  {'ERROR' if x['nivel'] == 'error' else 'aviso'}  {cid} · {x['campo']}: {x['mensaje']}")
    for x in res["contraste"]:
        if x["nivel"] != "ok":
            print(f"  {'ERROR' if x['nivel'] == 'error' else 'aviso'}  contraste · fondo {x['tema']} · {x['par']}: {x['ratio']} (mínimo {x['minimo']})")
    for x in res["generales"]:
        print(f"  aviso  lote: {x['mensaje']}")
    if not res["medido"]:
        print("  (Sin medidas del render: genera el lote para comprobar también que el texto cabe.)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    try:
        r = revisar(sys.argv[1])
    except seguro.DatosRotos as e:
        print("No puedo revisar el lote: los datos están rotos.")
        for linea in str(e).splitlines():
            print(f"  - {linea}")
        sys.exit(2)
    imprimir(r)
    sys.exit(1 if r["totales"]["errores"] else 0)
