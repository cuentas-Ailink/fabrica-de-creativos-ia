#!/usr/bin/env python3
"""Estudio de los anuncios de la competencia: qué repiten, cuáles llevan más tiempo activos y qué hueco queda.

Uso:
    python3 herramientas/competencia.py clientes/<cliente>              → el estudio más reciente
    python3 herramientas/competencia.py clientes/<cliente> --fecha 2026-11-30

Lee clientes/<cliente>/competencia/<AAAA-MM-DD>/anuncios.json, que escribe Claude con la skill `competencia` a partir
de la Biblioteca de anuncios de Meta (pública: se consulta sin cuenta). Cada anuncio con su anunciante, cuándo empezó,
si sigue activo, formato, texto, gancho, ángulo, llamada a la acción, oferta y cuántas versiones tiene. Deja al lado
informe.json, que la galería enseña en la pestaña «Competencia».

Meta no publica los resultados de los anuncios de otros (solo, en la UE, alcance aproximado de algunos). Por eso la
señal de que un anuncio funciona es **que siga activo mucho tiempo y con varias versiones**: nadie paga semanas por un
anuncio que no le trae clientes. Es una pista, no una medida, y el informe lo dice.

Sale con: 0 listo · 1 datos con errores · 2 falta algo.
"""
import collections, datetime, glob, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seguro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANGULOS = ["dolor", "oferta", "prueba-social", "objecion", "urgencia", "antes-despues", "testimonio", "comparativa",
           "como-funciona", "faq"]
FORMATOS = ["imagen", "carrusel", "video", "historia"]
LARGO = 30   # días activo a partir de los que un anuncio cuenta como «aguanta»


def _dias(a, hoy):
    ini = datetime.date.fromisoformat(a["inicio"])
    fin = datetime.date.fromisoformat(a["fin"]) if a.get("fin") else hoy
    return (fin - ini).days + 1


def revisar(d):
    err = []
    ids = set()
    if not d.get("anuncios"):
        err.append("No hay anuncios.")
    for a in d.get("anuncios", []):
        q = a.get("id", "?")
        if q in ids:
            err.append(f"{q}: id repetido.")
        ids.add(q)
        for k in ("anunciante", "inicio", "formato", "angulo", "gancho"):
            if not a.get(k):
                err.append(f"{q}: falta «{k}».")
        if a.get("inicio") and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a["inicio"]):
            err.append(f"{q}: inicio «{a['inicio']}» no es una fecha AAAA-MM-DD.")
        if a.get("angulo") and a["angulo"] not in ANGULOS:
            err.append(f"{q}: ángulo «{a['angulo']}» no es uno de {', '.join(ANGULOS)}.")
        if a.get("formato") and a["formato"] not in FORMATOS:
            err.append(f"{q}: formato «{a['formato']}» no es uno de {', '.join(FORMATOS)}.")
    for i, idea in enumerate(d.get("ideas", []), 1):
        for b in idea.get("basado_en", []):
            if b not in ids:
                err.append(f"Idea {i}: se basa en «{b}», que no está entre los anuncios.")
        if idea.get("angulo") and idea["angulo"] not in ANGULOS:
            err.append(f"Idea {i}: ángulo «{idea['angulo']}» desconocido.")
    return err


def informe(d, hoy, nuestros=None):
    an = d["anuncios"]
    for a in an:
        a["dias"] = _dias(a, hoy)
        a["activo"] = not a.get("fin")
    por = collections.defaultdict(list)
    for a in an:
        por[a["anunciante"]].append(a)
    anunciantes = sorted(({"nombre": k, "anuncios": len(v), "activos": sum(x["activo"] for x in v),
                           "dias_medio": round(sum(x["dias"] for x in v) / len(v)),
                           "formatos": dict(collections.Counter(x["formato"] for x in v)),
                           "angulos": dict(collections.Counter(x["angulo"] for x in v))} for k, v in por.items()),
                         key=lambda x: -x["anuncios"])
    # los que aguantan: activos y con muchos días, o con varias versiones (el anunciante los está escalando)
    puntos = lambda a: a["dias"] * (1 + 0.25 * (int(a.get("versiones", 1)) - 1)) * (1.0 if a["activo"] else 0.6)
    top = sorted(an, key=puntos, reverse=True)[:8]
    aguantan = [a for a in an if a["dias"] >= LARGO and a["activo"]]

    def reparto(clave, base=None):
        c = collections.Counter(a[clave] for a in base or an)
        tot = sum(c.values())
        return [{"valor": k, "n": n, "pct": round(100 * n / tot)} for k, n in c.most_common()]

    ang_comp = {x["valor"] for x in reparto("angulo")}
    ang_nuestros = set(nuestros or [])
    huecos = {"nadie_usa": [x for x in ANGULOS if x not in ang_comp],
              "ellos_si_nosotros_no": sorted(ang_comp - ang_nuestros) if nuestros is not None else [],
              "nosotros_si_ellos_no": sorted(ang_nuestros - ang_comp) if nuestros is not None else []}
    ctas = collections.Counter((a.get("cta") or "—") for a in an).most_common(6)
    con_precio = sum(1 for a in an if a.get("oferta"))
    return {
        "fecha": d.get("fecha"), "fuente": d.get("fuente", "Biblioteca de anuncios de Meta"), "nota": d.get("nota", ""),
        "busqueda": d.get("busqueda", {}),
        "cifras": {"anuncios": len(an), "anunciantes": len(por), "activos": sum(a["activo"] for a in an),
                   "aguantan": len(aguantan), "con_precio": con_precio, "dias_para_aguantar": LARGO},
        "anunciantes": anunciantes,
        "angulos": reparto("angulo"), "angulos_de_los_que_aguantan": reparto("angulo", aguantan) if aguantan else [],
        "formatos": reparto("formato"), "formatos_de_los_que_aguantan": reparto("formato", aguantan) if aguantan else [],
        "ctas": [{"valor": k, "n": n} for k, n in ctas],
        "top": [{k: a.get(k) for k in ("id", "anunciante", "inicio", "dias", "activo", "versiones", "formato", "angulo",
                                        "gancho", "texto", "cta", "oferta", "nota", "captura")} for a in top],
        "huecos": huecos, "ideas": d.get("ideas", []),
        "aviso": "Meta no publica los resultados de los anuncios de otros. «Aguanta» = lleva más de "
                 f"{LARGO} días activo: es una pista de que le funciona al anunciante, no una medida.",
    }


def angulos_nuestros(cliente):
    lotes = sorted(glob.glob(os.path.join(cliente, "lotes", "*", "lote.json")))
    if not lotes:
        return None
    return sorted({c["angulo"] for c in seguro.leer_json(lotes[-1])["creativos"]})


def generar(cliente, fecha=None):
    c = os.path.abspath(cliente if os.path.isdir(cliente) else os.path.join(RAIZ, "clientes", cliente))
    est = sorted(glob.glob(os.path.join(c, "competencia", "*", "anuncios.json")))
    if fecha:
        est = [e for e in est if os.path.basename(os.path.dirname(e)) == fecha]
    if not est:
        raise seguro.DatosRotos("No hay estudio de competencia: lo escribe Claude con la skill competencia en "
                                "clientes/<cliente>/competencia/<AAAA-MM-DD>/anuncios.json.")
    d = seguro.leer_json(est[-1])
    err = revisar(d)
    if err:
        return err, None
    hoy = datetime.date.fromisoformat(d.get("fecha") or os.path.basename(os.path.dirname(est[-1])))
    inf = informe(d, hoy, angulos_nuestros(c))
    salida = os.path.join(os.path.dirname(est[-1]), "informe.json")
    seguro.escribir(salida, json.dumps(inf, ensure_ascii=False, indent=1))
    return [], salida


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        print(__doc__)
        return 2
    try:
        err, sal = generar(a[0], a[a.index("--fecha") + 1] if "--fecha" in a else None)
    except seguro.DatosRotos as e:
        print(f"No se puede: {e}")
        return 2
    for e in err:
        print("ERROR  ", e)
    if err:
        return 1
    inf = json.load(open(sal, encoding="utf-8"))
    ci = inf["cifras"]
    print(f"Competencia: {ci['anuncios']} anuncios de {ci['anunciantes']} anunciantes, {ci['activos']} activos, "
          f"{ci['aguantan']} llevan más de {ci['dias_para_aguantar']} días.")
    print("Ángulos que más repiten: " + ", ".join(f"{x['valor']} ({x['pct']} %)" for x in inf["angulos"][:3]))
    if inf["huecos"]["nadie_usa"]:
        print("Nadie usa: " + ", ".join(inf["huecos"]["nadie_usa"]))
    print(f"→ {os.path.relpath(sal, RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
