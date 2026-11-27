#!/usr/bin/env python3
"""Revisa un lote con reglas fijas: lo que se puede medir lo mide un programa, no la IA.

Comprueba campos que faltan, largos de texto (los de Meta), contraste de colores (WCAG), palabras
y promesas que Meta rechaza en anuncios de salud y bienestar, precios que no están en el cliente,
signos de puntuación, contenido de ejemplo, fechas que caducan y lo que midió el render
(texto que no cabe o que cae en la zona tapada de las historias).

Uso: python3 herramientas/revisar_lote.py clientes/<cliente>/lotes/<fecha>
Escribe revision.json en esa carpeta y un resumen en pantalla. Sale con 1 si hay errores.
"""
import datetime, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod

RAIZ = kitmod.RAIZ
ANGULOS = ["dolor", "oferta", "prueba-social", "objecion", "urgencia", "antes-despues", "testimonio", "comparativa", "como-funciona", "faq"]
FORMATOS = ["cuadrado", "vertical", "historia", "carrusel"]
OBLIGATORIOS = {
    "tipografica": ["titular"], "foto-franja": ["titular"], "arco": ["titular"], "testimonio": ["cita", "nombre"],
    "precio": ["producto", "precio"], "beneficios": ["titular", "puntos"], "antes-despues": ["antes", "despues"],
    "pregunta": ["pregunta", "respuesta"], "comparativa": ["titular", "columnas", "filas"], "pasos": ["titular", "pasos"],
    "faq": ["titular", "preguntas"], "horarios": ["titular", "grupos"], "dato": ["cifra", "titular"], "carrusel": ["laminas"],
}
# Botones de Meta Ads (texto en español → valor de la importación masiva).
CTAS = {"Reservar": "BOOK_TRAVEL", "Más información": "LEARN_MORE", "Obtener oferta": "GET_OFFER", "Registrarte": "SIGN_UP",
        "Enviar mensaje": "MESSAGE_PAGE", "Enviar mensaje de WhatsApp": "WHATSAPP_MESSAGE", "Contactarnos": "CONTACT_US",
        "Comprar": "SHOP_NOW", "Solicitar presupuesto": "GET_QUOTE", "Llamar": "CALL_NOW", "Suscribirte": "SUBSCRIBE",
        "Pedir ahora": "ORDER_NOW", "Ver menú": "SEE_MENU", "Descargar": "DOWNLOAD", "Solicitar ahora": "APPLY_NOW"}
LARGOS = {"titular": 40, "texto_principal": 125, "descripcion": 30}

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


def temas_usados(lote):
    from_def = {"tipografica": "primario", "foto-franja": "lino", "arco": "claro", "testimonio": "secundario", "precio": "claro", "beneficios": "oscuro",
                "antes-despues": "claro", "pregunta": "claro", "comparativa": "lino", "pasos": "secundario", "faq": "oscuro", "horarios": "lino", "dato": "primario", "carrusel": "claro"}
    return sorted({c.get("fondo") or from_def.get(c.get("plantilla"), "claro") for c in lote.get("creativos", [])})


def color(regla, colores):
    if isinstance(regla, list):
        return kitmod.mezcla(colores[regla[0]], colores[regla[1]], regla[2])
    return colores[regla]


def pintar_tema(t, c):
    """Los colores de un fondo, con las mismas reglas que plantillas.js (función tema)."""
    mejor = lambda fondo, roles: max((c[r] for r in roles), key=lambda h: kitmod.contraste(h, fondo))
    o = {"bg": color(t["bg"], c)}
    o["tx"] = mejor(o["bg"], ["claro", "texto"]) if t["tx"] == "auto" else color(t["tx"], c)
    o["sub"] = kitmod.mezcla(o["tx"], o["bg"], t["sub"][1]) if isinstance(t["sub"], list) and t["sub"][0] == "auto" else color(t["sub"], c)
    if isinstance(t["ac"], list) and t["ac"][0] == "elige":
        ok = [r for r in t["ac"][1:] if kitmod.contraste(c[r], o["bg"]) >= 3]
        o["ac"] = c[ok[0]] if ok else mejor(o["bg"], t["ac"][1:])
    else:
        o["ac"] = color(t["ac"], c)
    o["sac"] = mejor(o["ac"], ["claro", "texto"]) if t["sac"] == "auto" else color(t["sac"], c)
    return o


def revisar_contraste(lote, kit):
    temas = json.load(open(os.path.join(RAIZ, "plantillas", "temas.json"), encoding="utf-8"))
    out = []
    pares = [("tx", "bg", "Texto sobre el fondo", 4.5), ("sub", "bg", "Texto secundario sobre el fondo", 4.5),
             ("sac", "ac", "Texto del botón sobre el botón", 3.0), ("ac", "bg", "Palabras destacadas sobre el fondo (letra grande)", 3.0)]
    for nombre in temas_usados(lote):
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


def revisar(carpeta_lote):
    lote = json.load(open(os.path.join(carpeta_lote, "lote.json"), encoding="utf-8"))
    carpeta_cliente = os.path.dirname(os.path.dirname(os.path.abspath(carpeta_lote)))
    kit = kitmod.cargar(carpeta_cliente)
    ruta_cliente = os.path.join(carpeta_cliente, "cliente.md")
    cliente_txt = open(ruta_cliente, encoding="utf-8").read() if os.path.exists(ruta_cliente) else ""
    precios_ok = set(re.findall(r"(\d+(?:[.,]\d+)?)\s*€", cliente_txt))
    medidas = {}
    pm = os.path.join(carpeta_lote, "medidas.json")
    if os.path.exists(pm):
        medidas = json.load(open(pm, encoding="utf-8"))
    vetadas_cliente = [w.lower() for w in (kit.get("tono") or {}).get("palabras_no", [])]

    por, n = {}, 0
    titulares = {}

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
        if c.get("plantilla") == "carrusel":
            nl = len(img.get("laminas", []))
            if not 2 <= nl <= 10:
                nota(cid, "error", "laminas", f"Un carrusel de Meta lleva de 2 a 10 láminas; este tiene {nl}.")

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
                nivel = "error" if d < hoy else "aviso"
                nota(cid, nivel, "caduca", f"Lleva datos con fecha (plazas, horarios). {'Ya caducó' if d < hoy else 'Caduca'} el {d.strftime('%d/%m/%Y')}: compruébalos el día que se publique.")
            except ValueError:
                nota(cid, "aviso", "caduca", "La fecha de «caduca» no es AAAA-MM-DD.")

        # Lo que midió el render
        for clave, m in medidas.items():
            if not clave.startswith(cid + "|"):
                continue
            f = clave.split("|")[1]
            for a in m.get("ajustes", []):
                n += 1
                if a.get("desborda"):
                    nota(cid, "error", a["campo"], f"En {f}, el texto «{a['campo']}» no cabe ni encogido: acórtalo.")
                elif a.get("escala", 1) < 0.62:
                    nota(cid, "aviso", a["campo"], f"En {f}, «{a['campo']}» se ha encogido al {round(a['escala'] * 100)} %: quedaría mejor más corto.")
            for campo in m.get("zona", []):
                nota(cid, "aviso", campo, f"En la historia, «{campo}» cae en la zona que tapan el nombre o el botón.")

    for t, ids in titulares.items():
        if len(ids) > 1:
            for cid in ids:
                nota(cid, "aviso", "titular", f"Mismo titular del anuncio que {', '.join(i for i in ids if i != cid)}: Meta los tratará como casi iguales.")

    contraste = revisar_contraste(lote, kit)
    n += len(contraste)
    angulos = sorted({c.get("angulo") for c in lote.get("creativos", [])})
    formatos = {}
    for c in lote.get("creativos", []):
        for f in c.get("formatos", []):
            formatos[f] = formatos.get(f, 0) + 1
    generales = []
    if len(angulos) < 5:
        generales.append({"nivel": "aviso", "mensaje": f"Solo {len(angulos)} ángulos distintos: para probar de verdad, mejor 6 o más."})
    if "historia" not in formatos:
        generales.append({"nivel": "aviso", "mensaje": "Ninguna pieza en formato historia (9:16): Meta la usa en historias y reels."})

    todas = [x for v in por.values() for x in v] + [x for x in contraste if x["nivel"] != "ok"] + generales
    errores = sum(1 for x in todas if x["nivel"] == "error")
    avisos = sum(1 for x in todas if x["nivel"] == "aviso")
    res = {"lote": os.path.basename(os.path.abspath(carpeta_lote)), "revisado": datetime.datetime.now().isoformat(timespec="seconds"),
           "totales": {"comprobaciones": n, "errores": errores, "avisos": avisos, "creativos": len(lote.get("creativos", []))},
           "por_creativo": por, "contraste": contraste, "generales": generales,
           "cobertura": {"angulos": angulos, "formatos": formatos}, "medido": bool(medidas)}
    json.dump(res, open(os.path.join(carpeta_lote, "revision.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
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
    r = revisar(sys.argv[1])
    imprimir(r)
    sys.exit(1 if r["totales"]["errores"] else 0)
