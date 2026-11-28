#!/usr/bin/env python3
"""Comprueba que los datos de un cliente y de su lote se pueden usar antes de gastar tiempo en ellos:
que los JSON se leen, que cada concepto tiene la forma que esperan las plantillas, que los ids no se repiten
(si no, un PNG pisaría a otro) y que nada apunta fuera de la carpeta del cliente (si no, se mezclarían clientes).

No revisa el contenido (precios, reglas de Meta, largos): eso es revisar_lote.py.

Uso: python3 herramientas/validar.py clientes/<cliente> [clientes/<otro> …]
Sale con 0 si todo se puede usar y con 2 si hay algo roto (y dice qué y cómo arreglarlo).
"""
import glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
import seguro

RAIZ = kitmod.RAIZ
FORMATOS = ["cuadrado", "vertical", "historia", "carrusel"]
ID_VALIDO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,31}$")
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _rel(p):
    return os.path.relpath(p, RAIZ)


def validar_cliente(carpeta_cliente):
    """Devuelve (kit normalizado o None, [errores])."""
    errores = []
    n = os.path.basename(os.path.abspath(carpeta_cliente))
    if not os.path.isdir(carpeta_cliente):
        return None, [f"No existe la carpeta del cliente {_rel(carpeta_cliente)}."]
    ficha = os.path.join(carpeta_cliente, "cliente.md")
    if not os.path.isfile(ficha):
        errores.append(f"{n}: falta cliente.md (la ficha con el negocio y los precios). Pide a Claude «nuevo cliente» (skill adaptar-negocio).")
    else:
        try:
            texto = open(ficha, encoding="utf-8").read()
            if "{{" in texto:
                errores.append(f"{n}: cliente.md tiene huecos sin rellenar ({{{{…}}}}). Rellénalos o pide a Claude que lo haga.")
        except UnicodeDecodeError:
            errores.append(f"{n}: cliente.md no está guardado en UTF-8: ábrelo y guárdalo otra vez en UTF-8.")
    ruta = kitmod.ruta_kit(carpeta_cliente)
    if not ruta:
        errores.append(f"{n}: falta el kit de marca (kit.json o kit/kit.json). Copia la carpeta kit/ del sistema «Kit de marca IA» o pide a Claude que cree kit.json.")
        return None, errores
    try:
        bruto = seguro.leer_json(ruta, f"{n}: {os.path.relpath(ruta, carpeta_cliente)}")
    except seguro.DatosRotos as e:
        return None, errores + [str(e)]
    if not isinstance(bruto, dict):
        return None, errores + [f"{n}: el kit tiene que ser un objeto {{…}} con marca, colores y tipografía, no una lista ni un texto."]
    fotos = bruto.get("fotos") or []
    if not isinstance(fotos, list):
        errores.append(f"{n}: en el kit, «fotos» tiene que ser una lista [{{\"id\": …, \"archivo\": …}}].")
    else:
        carpeta_kit = os.path.dirname(ruta)
        for f in fotos:
            if not isinstance(f, dict) or not f.get("id") or not f.get("archivo"):
                errores.append(f"{n}: en el kit, cada foto necesita «id» y «archivo» ({str(f)[:60]}).")
                continue
            p = os.path.join(carpeta_kit, str(f["archivo"]))
            if not seguro.dentro_de(p, carpeta_cliente):
                errores.append(f"{n}: la foto «{f['id']}» del kit apunta fuera de la carpeta del cliente ({f['archivo']}). Copia la foto a clientes/{n}/fotos/.")
            elif not os.path.isfile(p):
                errores.append(f"{n}: falta la foto «{f['id']}» del kit ({f['archivo']}). Ponla en su sitio o quítala del kit.")
    try:
        k = kitmod.cargar(carpeta_cliente)
    except Exception as e:
        return None, errores + [f"{n}: el kit no se puede usar ({e})."]
    return k, errores


def _foto_dentro(clave, carpeta_cliente):
    clave = str(clave)
    if os.path.isabs(clave) or ".." in clave.replace("\\", "/").split("/"):
        return False
    return all(seguro.dentro_de(os.path.join(b, clave), carpeta_cliente) for b in (carpeta_cliente, os.path.join(carpeta_cliente, "fotos")))


def validar_lote(carpeta_lote):
    """Devuelve (lote o None, [errores]). Solo la forma de los datos: lo que haría fallar el programa o mezclar archivos."""
    carpeta_lote = os.path.abspath(carpeta_lote)
    carpeta_cliente = os.path.dirname(os.path.dirname(carpeta_lote))
    n = os.path.basename(carpeta_cliente)
    donde = f"{n} · lote {os.path.basename(carpeta_lote)}"
    try:
        lote = seguro.leer_json(os.path.join(carpeta_lote, "lote.json"), f"{donde}: lote.json")
    except seguro.DatosRotos as e:
        return None, [str(e)]
    if not isinstance(lote, dict):
        return None, [f"{donde}: lote.json tiene que ser un objeto {{\"fecha\": …, \"creativos\": [ … ]}}."]
    errores = []
    if lote.get("cliente") and str(lote["cliente"]) != n:
        errores.append(f"{donde}: el lote dice que es de «{lote['cliente']}» pero está en la carpeta de «{n}». "
                       f"Muévelo a clientes/{lote['cliente']}/lotes/ o corrige «cliente».")
    if lote.get("fecha") and not FECHA.match(str(lote["fecha"])):
        errores.append(f"{donde}: «fecha» tiene que ser AAAA-MM-DD (por ejemplo 2026-12-07), no «{lote['fecha']}».")
    for campo in ("metaforas", "revision_claude"):
        if campo in lote and not isinstance(lote[campo], list):
            errores.append(f"{donde}: «{campo}» tiene que ser una lista [ … ].")
    cs = lote.get("creativos")
    if not isinstance(cs, list) or not cs:
        return lote, errores + [f"{donde}: falta la lista «creativos» (o está vacía). Escribe los ángulos y textos (skill angulos-y-textos)."]
    vistos = {}
    for i, c in enumerate(cs, 1):
        if not isinstance(c, dict):
            errores.append(f"{donde}: el concepto n.º {i} no es un objeto {{…}}.")
            continue
        cid = c.get("id")
        quien = f"{donde} · {cid or f'concepto n.º {i}'}"
        if not isinstance(cid, str) or not ID_VALIDO.match(cid):
            errores.append(f"{quien}: el «id» tiene que ser corto, sin espacios ni barras (C01, C02…).")
        else:
            if cid.lower() in vistos:   # en un Mac, C01 y c01 son el mismo archivo
                errores.append(f"{quien}: el id se repite (también lo lleva el concepto n.º {vistos[cid.lower()]}): un PNG pisaría al otro. Cambia uno.")
            vistos[cid.lower()] = i
        for campo in ("angulo", "plantilla"):
            v = c.get(campo)
            if not isinstance(v, str) or not v or not re.fullmatch(r"[a-z0-9-]+", v):
                errores.append(f"{quien}: falta «{campo}» o no es una palabra en minúsculas (por ejemplo «oferta»).")
        fs = c.get("formatos")
        if not isinstance(fs, list) or not fs:
            errores.append(f"{quien}: falta «formatos» (una lista: {', '.join(FORMATOS)}).")
        else:
            malos = [str(f) for f in fs if f not in FORMATOS]
            if malos:
                errores.append(f"{quien}: formato «{', '.join(malos)}» desconocido. Usa: {', '.join(FORMATOS)}.")
            if len(set(map(str, fs))) != len(fs):
                errores.append(f"{quien}: un formato se repite en «formatos».")
        for campo in ("imagen", "anuncio"):
            if campo in c and not isinstance(c[campo], dict):
                errores.append(f"{quien}: «{campo}» tiene que ser un objeto {{…}}, no {type(c[campo]).__name__}.")
        img = c.get("imagen") if isinstance(c.get("imagen"), dict) else {}
        lams = img.get("laminas")
        if lams is not None and (not isinstance(lams, list) or not all(isinstance(x, dict) for x in lams)):
            errores.append(f"{quien}: «laminas» tiene que ser una lista de objetos {{…}}, una por lámina.")
            lams = []
        for x in [c, img] + list(lams or []):
            for campo in ("foto", "recorte", "fondo", "caduca", "juego"):
                v = x.get(campo)
                if v is not None and not isinstance(v, str):
                    errores.append(f"{quien}: «{campo}» tiene que ser un texto.")
            if isinstance(x.get("foto"), str) and not _foto_dentro(x["foto"], carpeta_cliente):
                errores.append(f"{quien}: la foto «{x['foto']}» está fuera de la carpeta del cliente: cada cliente usa solo sus fotos (clientes/{n}/fotos/).")
            if isinstance(x.get("recorte"), str) and not re.fullmatch(r"[A-Za-z0-9_.-]+", x["recorte"]):
                errores.append(f"{quien}: el recorte «{x['recorte']}» tiene que ser solo el nombre (sin carpetas), como está en fotos/recortes/.")
    return lote, errores


def validar(carpeta_cliente, carpeta_lote=None):
    """Cliente y, si se da, su lote. Devuelve (kit, lote, [errores])."""
    k, errores = validar_cliente(carpeta_cliente)
    lote = None
    if carpeta_lote:
        lote, e2 = validar_lote(carpeta_lote)
        errores += e2
    return k, lote, errores


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    mal = 0
    for a in args:
        c = os.path.abspath(a if os.path.exists(a) else os.path.join(RAIZ, "clientes", a))
        lotes = sorted(glob.glob(os.path.join(c, "lotes", "*", "lote.json")))
        _, _, errores = validar(c, os.path.dirname(lotes[-1]) if lotes else None)
        if errores:
            mal += 1
            print(f"{os.path.basename(c)}: {len(errores)} problema(s)")
            for e in errores:
                print(f"  - {e}")
        else:
            print(f"{os.path.basename(c)}: se puede usar")
    return 2 if mal else 0


if __name__ == "__main__":
    sys.exit(main())
