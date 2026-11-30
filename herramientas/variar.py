#!/usr/bin/env python3
"""Variaciones automáticas de los anuncios que funcionan (o de los que se cansan), para la próxima tanda.

Uso:
    python3 herramientas/variar.py clientes/<cliente>                → de las propuestas «variar» y «escalar» de medir.py
    python3 herramientas/variar.py clientes/<cliente> C03 C06        → de esos creativos
    python3 herramientas/variar.py clientes/<cliente> --fecha 2026-12-07

Parte del último lote principal y escribe un lote nuevo, clientes/<cliente>/lotes/<fecha>/lote.json (por defecto,
dentro de una semana), con 3 variaciones de cada creativo, cambiando una sola cosa cada vez para saber qué funciona:
  v1 · otro gancho: el titular alternativo que Claude dejó en el concepto («ganchos»); si no lo hay, otra composición
  v2 · otra foto: una foto del cliente que ese creativo no usaba (o, sin fotos, otro color de fondo)
  v3 · otro formato y otra composición de la misma familia (por ejemplo, de cuadrado a historia)
Los textos del anuncio no se inventan: son los del original o los «ganchos» que escribió Claude con la skill
`medir-y-corregir`. Después: python3 herramientas/generar_lote.py clientes/<cliente> (revisa y genera las piezas).
"""
import copy, datetime, glob, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seguro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# composiciones que pueden contar lo mismo (mismo tipo de texto), para cambiar solo la forma
FAMILIAS = [["foto-franja", "foto-panel", "tipografica"], ["precio", "dato", "beneficios"], ["testimonio", "foto-panel"],
            ["pregunta", "tipografica", "foto-franja"], ["pasos", "carrusel"], ["faq", "pregunta"],
            ["comparativa", "antes-despues"], ["producto", "foto-panel"], ["metafora", "tipografica"], ["horarios", "dato"]]
CON_FOTO = {"foto-franja", "foto-panel", "testimonio", "producto"}
FORMATOS = ["cuadrado", "vertical", "historia"]


def otra_plantilla(p, foto, imagen):
    """Otra composición que pueda contar lo mismo: que tenga todos los textos que pide (revisar_lote.OBLIGATORIOS)
    y, si necesita foto, que el creativo la tenga. Primero las de su familia; si no, cualquiera que encaje."""
    from revisar_lote import OBLIGATORIOS
    fam = next((f for f in FAMILIAS if p in f), [])
    orden = [q for q in fam if q != p] + [q for q in OBLIGATORIOS if q not in fam and q not in ("arco", "carrusel", "producto", "metafora")]
    for q in orden:
        # que tenga los textos que pide y que no pierda ninguno de los que pedía la original (la cifra de un «dato»)
        if all(k in imagen for k in OBLIGATORIOS.get(q, [])) and set(OBLIGATORIOS.get(p, [])) <= set(OBLIGATORIOS.get(q, [])) \
                and (q not in CON_FOTO or foto):
            return q
    return None


def lote_principal(c):
    for f in sorted(glob.glob(os.path.join(c, "lotes", "*", "lote.json")), reverse=True):
        d = seguro.leer_json(f)
        if not d.get("variaciones_de"):
            return f, d
    raise seguro.DatosRotos("No hay ningún lote del que partir.")


def variar(cliente, ids=None, fecha=None):
    c = os.path.abspath(cliente if os.path.isdir(cliente) else os.path.join(RAIZ, "clientes", cliente))
    origen, lote = lote_principal(c)
    porid = {x["id"]: x for x in lote["creativos"]}
    motivos = {}
    if not ids:
        ip = os.path.join(c, "resultados", "informe.json")
        if not os.path.exists(ip):
            raise seguro.DatosRotos("Di de qué creativos (C03 C06…) o pasa antes medir.py para saber cuáles funcionan.")
        for p in seguro.leer_json(ip)["propuestas"]:
            if p["accion"] in ("variar", "escalar") and p.get("creativo") in porid and p.get("estado") != "descartada":
                motivos[p["creativo"]] = f"{p['accion']}: {p['motivo']}"
        ids = list(motivos)
    faltan = [i for i in ids if i not in porid]
    if faltan:
        raise seguro.DatosRotos(f"No están en el lote {os.path.basename(os.path.dirname(origen))}: {', '.join(faltan)}.")
    if not ids:
        raise seguro.DatosRotos("Ningún anuncio pide variaciones ahora mismo.")
    fotos = [f["id"] for f in (seguro.leer_json(os.path.join(c, "kit", "kit.json")) if os.path.exists(os.path.join(c, "kit", "kit.json"))
                               else seguro.leer_json(os.path.join(c, "kit.json"))).get("fotos", [])]
    hoy = datetime.date.fromisoformat(lote["fecha"]) if lote.get("fecha") else datetime.date.today()
    fecha = fecha or (hoy + datetime.timedelta(days=7)).isoformat()
    nuevo = {k_: v for k_, v in lote.items() if k_ not in ("creativos", "revision_claude", "metaforas")}
    nuevo.update({"fecha": fecha, "nombre": f"Variaciones de {', '.join(ids)} · {fecha}", "variaciones_de": lote.get("fecha"),
                  "creativos": []})
    usadas = {}
    for cid in ids:
        o = porid[cid]
        base = copy.deepcopy(o)
        base.pop("revision", None)
        foto = o.get("foto")
        # v1: otro gancho (si Claude lo dejó escrito), si no, otra composición con el mismo texto
        v1 = copy.deepcopy(base)
        v1["id"] = f"{cid}-v1"
        ganchos = o.get("ganchos") or []
        if ganchos:
            g = ganchos[0]
            if isinstance(g, dict):    # {"pregunta": "…"} cambia ese texto de la imagen
                v1["imagen"].update(g)
                g = next(iter(g.values()))
            else:                      # un texto: va en el campo principal de la composición
                campo = next((k_ for k_ in ("titular", "pregunta", "cita", "frase") if k_ in v1["imagen"]), "titular")
                v1["imagen"][campo] = g
            v1["variacion"] = f"Otro gancho: «{g}»"
        else:
            q = otra_plantilla(o["plantilla"], foto, o["imagen"])
            if q:
                v1["plantilla"] = q
                v1["variacion"] = f"Otra composición ({o['plantilla']} → {q}); mismo texto"
            else:
                v1["fondo"] = "destacado" if o.get("fondo") != "destacado" else "claro"
                v1["variacion"] = f"Otro fondo ({o.get('fondo') or 'el de la plantilla'} → {v1['fondo']})"
        # v2: otra foto del cliente (la que menos se ha usado), o sin foto otro fondo
        v2 = copy.deepcopy(base)
        v2["id"] = f"{cid}-v2"
        libres = [f for f in fotos if f != foto]
        if foto and libres:
            libres.sort(key=lambda f: usadas.get(f, 0))
            v2["foto"] = libres[0]
            usadas[libres[0]] = usadas.get(libres[0], 0) + 1
            v2.pop("foco", None)
            v2["variacion"] = f"Otra foto ({foto} → {v2['foto']})"
        else:
            v2["fondo"] = {"claro": "destacado", "lino": "destacado", "destacado": "claro", "primario": "claro", "secundario": "claro", "oscuro": "claro"}.get(o.get("fondo") or "claro", "destacado")
            v2["variacion"] = f"Otro fondo ({o.get('fondo', 'claro')} → {v2['fondo']})"
        # v3: otro formato (el que el original no tenía) y, si encaja, otra composición
        v3 = copy.deepcopy(base)
        v3["id"] = f"{cid}-v3"
        nuevos = [f for f in FORMATOS if f not in o["formatos"]]
        q = otra_plantilla(o["plantilla"], foto, o["imagen"]) if o["plantilla"] != "carrusel" else None
        partes = []
        if nuevos:
            v3["formatos"] = [nuevos[0]]
            partes.append(f"otro formato ({' y '.join(o['formatos'])} → {nuevos[0]})")
        if q:
            v3["plantilla"] = q
            partes.append(f"otra composición ({o['plantilla']} → {q})")
        if not partes:
            v3["fondo"] = "oscuro" if o.get("fondo") != "oscuro" else "claro"
            partes.append(f"otro fondo ({o.get('fondo') or 'el de la plantilla'} → {v3['fondo']})")
        v3["variacion"] = (" y ".join(partes))[:1].upper() + (" y ".join(partes))[1:]
        for v in (v1, v2, v3):
            v["de"] = cid
            if motivos.get(cid):
                v["por_que"] = motivos[cid]
            if v["plantilla"] == "carrusel" and v["formatos"] != ["carrusel"]:
                v["formatos"] = ["carrusel"]
            nuevo["creativos"].append(v)
    destino = os.path.join(c, "lotes", fecha, "lote.json")
    if os.path.exists(destino):
        raise seguro.DatosRotos(f"Ya hay un lote en {os.path.relpath(os.path.dirname(destino), RAIZ)}: elige otra fecha con --fecha.")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    seguro.escribir(destino, json.dumps(nuevo, ensure_ascii=False, indent=1))
    return destino, nuevo


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        print(__doc__)
        return 2
    fecha = a[a.index("--fecha") + 1] if "--fecha" in a else None
    ids = [x for x in a[1:] if not x.startswith("--") and x != fecha]
    try:
        dest, nuevo = variar(a[0], ids or None, fecha)
    except seguro.DatosRotos as e:
        print(f"No se puede: {e}")
        return 2
    print(f"{len(nuevo['creativos'])} variaciones en {os.path.relpath(dest, RAIZ)}:")
    for v in nuevo["creativos"]:
        print(f"  {v['id']}: {v['variacion']}")
    print(f"Ahora: python3 herramientas/generar_lote.py {os.path.relpath(os.path.dirname(dest), RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
