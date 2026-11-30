#!/usr/bin/env python3
"""Medir y corregir: lee los resultados de cada anuncio, dice cuáles funcionan y propone qué cambiar.

Uso:
    python3 herramientas/medir.py clientes/<cliente>                   → mide y deja las propuestas
    python3 herramientas/medir.py clientes/<cliente> aprobar P03 --por "Lucía"
    python3 herramientas/medir.py clientes/<cliente> descartar P03 --por "Lucía"

Resultados: los informes diarios que se exportan del Administrador de anuncios de Meta (Informes → por anuncio y por
día → Exportar CSV), en clientes/<cliente>/resultados/*.csv. Columnas que lee (en español o en inglés): Día, Nombre
del anuncio, Importe gastado, Impresiones, Clics en el enlace, Resultados, Frecuencia. Con la cuenta conectada a la
API de Marketing de Meta, el mismo CSV se baja solo cada mañana (ver la skill `medir-y-corregir`).

Reglas: clientes/<cliente>/reglas.json → coste por resultado objetivo, gasto mínimo para juzgar, frecuencia máxima,
cuánto subir el presupuesto de un ganador. Las cuentas las hace este programa, no Claude.

Deja clientes/<cliente>/resultados/informe.json (lo enseña la galería, pestaña «Resultados») con cada anuncio
clasificado (ganador, prometedor, cansado, perdedor, aprendiendo) y las propuestas: pausar, subir presupuesto,
hacer variaciones del ganador o esperar. **Nada se cambia en Meta sin que una persona apruebe la propuesta con su
nombre**; lo aprobado se aplica en el Administrador de anuncios (o con la API, si está conectada).

Sale con: 0 listo · 2 falta algo.
"""
import csv, datetime, glob, json, os, re, sys, unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seguro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REGLAS = {"coste_objetivo": 12.0, "gasto_minimo": 15.0, "frecuencia_maxima": 3.0, "subida_presupuesto_pct": 20,
          "dias_recientes": 7, "moneda": "€"}
COLUMNAS = {   # nombre normalizado → claves que aceptamos (español e inglés del Administrador de anuncios)
    "dia": ["dia", "day", "inicio del informe", "reporting starts", "fecha"],
    "anuncio": ["nombre del anuncio", "ad name", "anuncio"],
    "gasto": ["importe gastado (eur)", "importe gastado", "amount spent (eur)", "amount spent", "gasto"],
    "impresiones": ["impresiones", "impressions"],
    "clics": ["clics en el enlace", "link clicks", "clics"],
    "resultados": ["resultados", "results"],
    "frecuencia": ["frecuencia", "frequency"],
}


def _norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower().strip()
    return re.sub(r"\s+", " ", s)


def _num(x):
    x = (x or "").strip().replace("€", "").replace("%", "").replace(" ", "")
    if not x or x in ("-", "—"):
        return 0.0
    if "," in x and "." in x:
        x = x.replace(".", "").replace(",", ".") if x.rfind(",") > x.rfind(".") else x.replace(",", "")
    elif "," in x:
        x = x.replace(",", ".")
    return float(x)


def leer_csv(ruta):
    with open(ruta, encoding="utf-8-sig") as f:
        muestra = f.read(4096)
        f.seek(0)
        sep = ";" if muestra.count(";") > muestra.count(",") else ","
        filas = list(csv.DictReader(f, delimiter=sep))
    if not filas:
        return []
    cab = {_norm(k): k for k in filas[0]}
    mapa = {}
    for k, alts in COLUMNAS.items():
        for a in alts:
            if a in cab:
                mapa[k] = cab[a]
                break
    faltan = [k for k in ("dia", "anuncio", "gasto", "impresiones", "resultados") if k not in mapa]
    if faltan:
        raise seguro.DatosRotos(f"{os.path.basename(ruta)}: faltan las columnas {', '.join(faltan)}. "
                                "Exporta el informe por anuncio y por día.")
    out = []
    for r in filas:
        out.append({"dia": r[mapa["dia"]][:10], "anuncio": r[mapa["anuncio"]].strip(),
                    **{k: _num(r.get(mapa[k], "")) for k in ("gasto", "impresiones", "clics", "resultados", "frecuencia") if k in mapa}})
    return out


def _suma(filas):
    g = sum(f["gasto"] for f in filas)
    im = sum(f["impresiones"] for f in filas)
    cl = sum(f.get("clics", 0) for f in filas)
    re_ = sum(f["resultados"] for f in filas)
    fr = max((f.get("frecuencia", 0) for f in filas), default=0)
    return {"gasto": round(g, 2), "impresiones": int(im), "clics": int(cl), "resultados": int(re_),
            "ctr": round(100 * cl / im, 2) if im else 0.0, "coste": round(g / re_, 2) if re_ else None,
            "frecuencia": round(fr, 2)}


def _e(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def clasificar(reciente, anterior, R):
    """Las reglas, en orden. Devuelve (estado, motivo, propuesta)."""
    obj, m = R["coste_objetivo"], R["moneda"]
    if reciente["gasto"] < R["gasto_minimo"]:
        return "aprendiendo", f"Solo {_e(reciente['gasto'], 2)} {m} gastados: aún es pronto para juzgarlo.", ("esperar", None)
    if reciente["frecuencia"] > R["frecuencia_maxima"] and anterior and anterior["ctr"] and reciente["ctr"] < anterior["ctr"] * 0.8:
        return ("cansado", f"Frecuencia {_e(reciente['frecuencia'], 1)} (más de {R['frecuencia_maxima']:.0f}) y el CTR baja de "
                f"{_e(anterior['ctr'], 2)} % a {_e(reciente['ctr'], 2)} %: la gente ya lo ha visto demasiado.", ("variar", None))
    if not reciente["resultados"]:
        if reciente["gasto"] >= 2 * obj:
            return "perdedor", f"{_e(reciente['gasto'], 2)} {m} gastados y ningún resultado (el objetivo es {_e(obj, 2)} {m} por resultado).", ("pausar", None)
        return "aprendiendo", f"{_e(reciente['gasto'], 2)} {m} gastados y aún sin resultados.", ("esperar", None)
    c = reciente["coste"]
    if c <= obj * 0.8:
        return "ganador", f"{_e(c, 2)} {m} por resultado, por debajo del objetivo ({_e(obj, 2)} {m}), con {reciente['resultados']} resultados.", ("escalar", R["subida_presupuesto_pct"])
    if c <= obj * 1.15:
        return "prometedor", f"{_e(c, 2)} {m} por resultado, en el objetivo ({_e(obj, 2)} {m}).", ("mantener", None)
    if c >= obj * 1.6:
        return "perdedor", f"{_e(c, 2)} {m} por resultado, un {round(100 * (c / obj - 1))} % por encima del objetivo.", ("pausar", None)
    return "flojo", f"{_e(c, 2)} {m} por resultado, algo por encima del objetivo ({_e(obj, 2)} {m}).", ("variar", None)


def medir(cliente):
    c = os.path.abspath(cliente if os.path.isdir(cliente) else os.path.join(RAIZ, "clientes", cliente))
    rdir = os.path.join(c, "resultados")
    csvs = sorted(glob.glob(os.path.join(rdir, "*.csv")))
    if not csvs:
        raise seguro.DatosRotos("No hay resultados: exporta del Administrador de anuncios el informe por anuncio y por "
                                "día (CSV) y déjalo en clientes/<cliente>/resultados/.")
    R = dict(REGLAS)
    if os.path.exists(os.path.join(c, "reglas.json")):
        R.update({k: v for k, v in seguro.leer_json(os.path.join(c, "reglas.json")).items() if not k.startswith("_")})
    filas = [f for x in csvs for f in leer_csv(x)]
    dias = sorted({f["dia"] for f in filas})
    ultimo = datetime.date.fromisoformat(dias[-1])
    corte = (ultimo - datetime.timedelta(days=R["dias_recientes"] - 1)).isoformat()
    corte_ant = (ultimo - datetime.timedelta(days=2 * R["dias_recientes"] - 1)).isoformat()
    anterior_inf = {}
    ip = os.path.join(rdir, "informe.json")
    if os.path.exists(ip):
        anterior_inf = {p["id"]: p for p in seguro.leer_json(ip).get("propuestas", [])}
    anuncios, propuestas = [], []
    nombres = sorted({f["anuncio"] for f in filas})
    for i, n in enumerate(nombres):
        fs = [f for f in filas if f["anuncio"] == n]
        rec = _suma([f for f in fs if f["dia"] >= corte])
        ant = [f for f in fs if corte_ant <= f["dia"] < corte]
        ant = _suma(ant) if ant else None
        estado, motivo, (accion, pct) = clasificar(rec, ant, R)
        serie = [{"dia": d, **_suma([f for f in fs if f["dia"] == d])} for d in dias if any(f["dia"] == d for f in fs)]
        creativo = (re.match(r"(C\d+(?:-v\d+)?)", n) or [None, None])[1]
        anuncios.append({"anuncio": n, "creativo": creativo, "estado": estado, "motivo": motivo, "reciente": rec,
                         "anterior": ant, "total": _suma(fs), "serie": serie})
        if accion != "mantener":
            pid = f"P{len(propuestas) + 1:02d}"
            texto = {"pausar": f"Pausar «{n}»", "escalar": f"Subir un {pct} % el presupuesto de «{n}»",
                     "variar": f"Hacer 3 variaciones de «{n}» (otro gancho, otra foto, otro formato) para la próxima tanda",
                     "esperar": f"Esperar con «{n}» a que gaste {_e(R['gasto_minimo'], 0)} {R['moneda']}"}[accion]
            previa = anterior_inf.get(pid) if anterior_inf.get(pid, {}).get("anuncio") == n else None
            propuestas.append({"id": pid, "anuncio": n, "creativo": creativo, "accion": accion, "texto": texto,
                               "motivo": motivo, "estado": (previa or {}).get("estado", "propuesta"),
                               "aprobado_por": (previa or {}).get("aprobado_por"), "cuando": (previa or {}).get("cuando")})
    orden = {"ganador": 0, "prometedor": 1, "flojo": 2, "cansado": 3, "perdedor": 4, "aprendiendo": 5}
    anuncios.sort(key=lambda a: (orden[a["estado"]], a["reciente"]["coste"] or 9e9))
    tot_rec = _suma([f for f in filas if f["dia"] >= corte])
    tot_ant = _suma([f for f in filas if corte_ant <= f["dia"] < corte]) if any(corte_ant <= f["dia"] < corte for f in filas) else None
    inf = {"desde": corte, "hasta": dias[-1], "dias": R["dias_recientes"], "reglas": R, "total": tot_rec, "total_anterior": tot_ant,
           "serie": [{"dia": d, **_suma([f for f in filas if f["dia"] == d])} for d in dias],
           "anuncios": anuncios, "propuestas": propuestas, "fuente": [os.path.basename(x) for x in csvs],
           "demo": any("demo" in os.path.basename(x).lower() for x in csvs),
           "aviso": "Nada se cambia en Meta sin que una persona apruebe cada propuesta con su nombre."}
    seguro.escribir(ip, json.dumps(inf, ensure_ascii=False, indent=1))
    return inf, ip


def decidir(cliente, pid, estado, por):
    c = os.path.abspath(cliente if os.path.isdir(cliente) else os.path.join(RAIZ, "clientes", cliente))
    ip = os.path.join(c, "resultados", "informe.json")
    inf = seguro.leer_json(ip)
    for p in inf["propuestas"]:
        if p["id"] == pid:
            if not por or not por.strip():
                raise seguro.DatosRotos("Hace falta el nombre de quien decide (--por \"Nombre\").")
            p.update({"estado": estado, "aprobado_por": por.strip(), "cuando": datetime.datetime.now().isoformat(timespec="minutes")})
            seguro.escribir(ip, json.dumps(inf, ensure_ascii=False, indent=1))
            return p
    raise seguro.DatosRotos(f"No hay ninguna propuesta {pid}.")


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        print(__doc__)
        return 2
    try:
        if len(a) >= 3 and a[1] in ("aprobar", "descartar"):
            por = a[a.index("--por") + 1] if "--por" in a else ""
            p = decidir(a[0], a[2], "aprobada" if a[1] == "aprobar" else "descartada", por)
            print(f"{p['id']} {p['estado']} por {p['aprobado_por']}: {p['texto']}")
            if p["estado"] == "aprobada":
                print("Aplícala en el Administrador de anuncios (o con la API, si está conectada). Este programa no toca Meta.")
            return 0
        inf, ip = medir(a[0])
    except seguro.DatosRotos as e:
        print(f"No se puede: {e}")
        return 2
    t = inf["total"]
    m = inf["reglas"]["moneda"]
    print(f"Del {inf['desde']} al {inf['hasta']}: {t['gasto']:.2f} {m} · {t['resultados']} resultados · "
          f"{(str(t['coste']) + ' ' + m) if t['coste'] else '—'} por resultado · CTR {t['ctr']} %")
    for x in inf["anuncios"]:
        print(f"  {x['estado']:<11} {x['anuncio']}: {x['motivo']}")
    print(f"{len(inf['propuestas'])} propuestas (ninguna se aplica sin el OK de una persona) → {os.path.relpath(ip, RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
