#!/usr/bin/env python3
"""La tanda de la noche: genera los lotes de todos los clientes (o de los que digas), varios a la vez y sin mezclarlos.

Uso:
    python3 herramientas/noche.py                              → los lotes pendientes de todos los clientes
    python3 herramientas/noche.py taller-bielas peluqueria-melena → solo esos
Opciones:
    --todos          también los que ya están generados y no han cambiado
    --a-la-vez N     clientes a la vez (por defecto 2)
    --motor …        auto, playwright, chrome o ninguno (como en generar_lote.py)
    --paralelo N     piezas a la vez dentro de cada cliente (por defecto 4)
    --limite MIN     minutos como mucho por cliente (por defecto 20): si se cuelga, se para y se sigue con los demás

Un lote está pendiente si nunca se ha generado o si desde entonces ha cambiado su lote.json, su cliente.md o su kit.
Cada cliente va por separado (su propio proceso, su carpeta, su kit y sus fotos): si uno falla (datos rotos, una foto
que falta, el render se cuelga), los demás siguen, y al final se dice cuál ha fallado y por qué. El lote que falla se
queda como estaba antes. El resumen se guarda en tandas/AAAA-MM-DD_HHMMSS.json.
Sale con 0 si todos han ido bien y con 1 si alguno necesita a una persona.
"""
import datetime, glob, json, os, signal, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_lote
import seguro

RAIZ = generar_lote.RAIZ
GENERAR = os.path.join(RAIZ, "herramientas", "generar_lote.py")


def clientes(nombres=None):
    todos = sorted(d for d in glob.glob(os.path.join(RAIZ, "clientes", "*")) if os.path.isdir(d))
    if not nombres:
        return todos, []
    por_nombre = {os.path.basename(d): d for d in todos}
    return [por_nombre[n] for n in nombres if n in por_nombre], [n for n in nombres if n not in por_nombre]


def ultimo_lote(carpeta_cliente):
    lotes = sorted(glob.glob(os.path.join(carpeta_cliente, "lotes", "*", "lote.json")))
    return os.path.dirname(lotes[-1]) if lotes else None


def pendiente(carpeta_lote):
    """True si hay que generarlo: nunca se ha generado o ha cambiado lo que entra en él."""
    pt = os.path.join(carpeta_lote, "tiempos.json")
    if not os.path.exists(pt):
        return True
    try:
        t = seguro.leer_json(pt)
    except seguro.DatosRotos:
        return True
    if t.get("huella"):
        return t["huella"] != generar_lote.huella(carpeta_lote)
    return os.path.getmtime(os.path.join(carpeta_lote, "lote.json")) > os.path.getmtime(pt) + 1   # lotes de antes de la huella


def _motivo(salida):
    """Las líneas que dicen qué ha pasado (sin el detalle técnico)."""
    lineas = [l.strip() for l in salida.splitlines() if l.strip()]
    utiles = [l[2:] for l in lineas if l.startswith("- ")] + [l for l in lineas if l.startswith("ERROR")]
    utiles += [l for l in lineas if l.startswith(("No ", "Algo ", "Ya se", "Parado", "El render")) and not l.startswith("No genero")] if not utiles else []
    return (utiles or lineas[-3:])[:8]


def uno(carpeta_cliente, opciones, todos):
    nombre = os.path.basename(carpeta_cliente)
    r = {"cliente": nombre, "lote": None, "estado": "", "detalle": [], "segundos": 0}
    lote = ultimo_lote(carpeta_cliente)
    if not lote:
        r.update(estado="sin lote", detalle=["Falta escribir los ángulos y textos de su lote (skill angulos-y-textos)."])
        return r
    r["lote"] = os.path.basename(lote)
    if not todos and not pendiente(lote):
        r.update(estado="sin cambios", detalle=["Ya estaba generado y no ha cambiado nada (--todos para rehacerlo)."])
        return r
    t0 = time.time()
    cmd = [sys.executable, GENERAR, lote, "--motor", opciones["motor"], "--paralelo", str(opciones["paralelo"])]
    # Su propio grupo de procesos: si se cuelga, se para entero (también el Chrome o el Playwright que haya lanzado).
    p = subprocess.Popen(cmd, cwd=RAIZ, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=(os.name == "posix"))
    try:
        out, err = p.communicate(timeout=opciones["limite"] * 60)
        codigo, salida = p.returncode, out + ("\n" + err if err.strip() else "")
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL) if os.name == "posix" else p.kill()
        except OSError:
            p.kill()
        out, _ = p.communicate()
        codigo = None
        salida = (out or "") + f"\nNo ha terminado en {opciones['limite']} minutos: lo he parado. El lote anterior sigue como estaba."
    r["segundos"] = round(time.time() - t0, 1)
    r["salida"] = salida[-6000:]
    if codigo == generar_lote.LISTO:
        t = seguro.leer_json(os.path.join(lote, "tiempos.json"))
        rv = seguro.leer_json(os.path.join(lote, "revision.json"))
        r.update(estado="bien", png=t.get("png"), errores=rv["totales"]["errores"], avisos=rv["totales"]["avisos"],
                 detalle=[f"{t.get('png')} PNG · {rv['totales']['avisos']} avisos para una persona · galería: {os.path.relpath(os.path.join(lote, 'galeria.html'), RAIZ)}"])
    elif codigo == generar_lote.CON_ERRORES:
        r.update(estado="con errores", detalle=_motivo(salida) + ["Corrige el lote (skill revisar-lote) y vuelve a lanzarlo."])
    else:
        r.update(estado="fallo", detalle=_motivo(salida))
    return r


def leer_opciones(args):
    o = {"motor": "auto", "paralelo": 4, "a_la_vez": 2, "limite": 20, "todos": False, "nombres": []}
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--todos":
            o["todos"] = True
        elif a in ("--motor", "--paralelo", "--a-la-vez", "--limite"):
            if i + 1 >= len(args):
                raise ValueError(f"Falta el valor después de {a}.")
            v = args[i + 1]
            i += 1
            if a == "--motor":
                if v not in ("auto", "playwright", "chrome", "ninguno"):
                    raise ValueError(f"--motor tiene que ser auto, playwright, chrome o ninguno (no «{v}»).")
                o["motor"] = v
            else:
                try:
                    n = int(v)
                    assert n >= 1
                except (ValueError, AssertionError):
                    raise ValueError(f"{a} tiene que ser un número entero mayor que 0 (no «{v}»).")
                o[a.lstrip("-").replace("-", "_")] = n
        elif a.startswith("--"):
            raise ValueError(f"No conozco la opción {a}. Mira: python3 herramientas/noche.py --help")
        else:
            o["nombres"].append(os.path.basename(os.path.normpath(a)))
        i += 1
    return o


ETIQUETA = {"bien": "bien", "con errores": "CON ERRORES", "fallo": "FALLO", "sin cambios": "sin cambios", "sin lote": "sin lote"}


def main():
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    try:
        o = leer_opciones(args)
    except ValueError as e:
        print(e)
        return 2
    cs, no_estan = clientes(o["nombres"])
    if no_estan:
        print(f"No encuentro en clientes/: {', '.join(no_estan)}. Están: {', '.join(os.path.basename(c) for c in clientes()[0]) or 'ninguno'}.")
        return 2
    if not cs:
        print("No hay ningún cliente en clientes/. Pide a Claude «nuevo cliente».")
        return 2
    inicio = datetime.datetime.now()
    print(f"Tanda de la noche · {len(cs)} cliente(s) · {o['a_la_vez']} a la vez · motor {o['motor']}")
    ancho = max(len(os.path.basename(c)) for c in cs)
    cerrojo = threading.Lock()
    resultados = []

    def tarea(c):
        try:
            r = uno(c, o, o["todos"])
        except Exception as e:   # pase lo que pase con un cliente, la tanda sigue con los demás
            r = {"cliente": os.path.basename(c), "lote": None, "estado": "fallo", "detalle": [f"Algo ha fallado: {e}"], "segundos": 0}
        with cerrojo:
            resultados.append(r)
            print(f"  {ETIQUETA[r['estado']]:<12} {r['cliente']:<{ancho}}  {(r['lote'] or '—'):<10}  {r['detalle'][0] if r['detalle'] else ''}"
                  + (f"  ({r['segundos']:.1f} s)" if r.get("segundos") else ""), flush=True)
            for linea in r["detalle"][1:]:
                print(f"  {'':<12} {'':<{ancho}}  {'':<10}  {linea}", flush=True)
        return r

    with ThreadPoolExecutor(max(1, min(o["a_la_vez"], len(cs)))) as ex:
        list(ex.map(tarea, cs))

    resultados.sort(key=lambda r: r["cliente"])
    cuenta = {e: [r["cliente"] for r in resultados if r["estado"] == e] for e in ETIQUETA}
    partes = [f"{len(cuenta['bien'])} bien"]
    if cuenta["sin cambios"]:
        partes.append(f"{len(cuenta['sin cambios'])} sin cambios")
    for e in ("con errores", "fallo", "sin lote"):
        if cuenta[e]:
            partes.append(f"{len(cuenta[e])} {e} ({', '.join(cuenta[e])})")
    print()
    print(" · ".join(partes) + ".")
    problemas = cuenta["con errores"] + cuenta["fallo"]
    if problemas:
        print(f"Necesita a una persona: {', '.join(problemas)}. Los demás clientes han seguido y no se han tocado.")
    resumen = {"inicio": inicio.isoformat(timespec="seconds"), "fin": datetime.datetime.now().isoformat(timespec="seconds"),
               "opciones": {k: v for k, v in o.items() if k != "nombres"}, "clientes": resultados,
               "cuenta": {e: v for e, v in cuenta.items() if v}}
    ruta = os.path.join(RAIZ, "tandas", inicio.strftime("%Y-%m-%d_%H%M%S") + ".json")
    if os.path.exists(ruta):   # dos tandas en el mismo segundo: no pisar la otra
        ruta = ruta[:-5] + f"_{os.getpid()}.json"
    seguro.escribir_json(ruta, resumen)
    print(f"Resumen guardado en {os.path.relpath(ruta, RAIZ)}")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
