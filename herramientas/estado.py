#!/usr/bin/env python3
"""Dice en qué punto de la puesta en marcha está la fábrica. Uso: python3 herramientas/estado.py

Lo usa la skill «empezar»: cada paso sale como «Hecho», «Ejemplo» o «Falta», con lo que hay que hacer.
"""
import glob, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
from generar_lote import buscar_chrome, hay_playwright

RAIZ = kitmod.RAIZ


def clientes():
    return sorted(d for d in glob.glob(os.path.join(RAIZ, "clientes", "*")) if os.path.isdir(d))


def es_ejemplo(c):
    p = os.path.join(c, "cliente.md")
    return os.path.exists(p) and "<!-- ejemplo" in open(p, encoding="utf-8").read().lower()


def main():
    cs = clientes()
    propios = [c for c in cs if not es_ejemplo(c)]
    ejemplos = [c for c in cs if es_ejemplo(c)]
    principal = next((c for c in ejemplos if os.path.basename(c) == "nucleo-pilates"), ejemplos[0] if ejemplos else None)
    activo = propios[0] if propios else (principal or (cs[0] if cs else None))
    nombre = os.path.basename(activo) if activo else "—"
    pasos = []

    if not cs:
        pasos.append(("Tu cliente", "falta", "No hay ningún cliente. Dime a qué se dedica en una frase y lo preparo."))
    elif propios:
        pasos.append(("Tu cliente", "hecho", ", ".join(os.path.basename(c) for c in propios) + (f" (el estado de abajo es de {os.path.basename(activo)}; la tanda de la noche hace todos)" if len(propios) > 1 else "")))
    else:
        otros = f" y {len(ejemplos) - 1} más de ejemplo ({', '.join(os.path.basename(c) for c in ejemplos if c != principal)})" if len(ejemplos) > 1 else ""
        pasos.append(("Tu cliente", "ejemplo", f"{os.path.basename(activo)} (el de ejemplo){otros}. Falta elegir: probar con él o con un cliente tuyo."))

    if activo:
        try:
            k = kitmod.cargar(activo)
            origen = "del Kit de marca IA" if k["ruta"].endswith(os.path.join("kit", "kit.json")) else "hecho a mano"
            pasos.append(("Su marca", "ejemplo" if not propios else "hecho", f"{k['nombre']}: kit {origen}, {len(k['colores'])} colores, {k['fuentes']['titulares'].split(',')[0]}."))
        except Exception as e:
            pasos.append(("Su marca", "falta", str(e)))
        txt = open(os.path.join(activo, "cliente.md"), encoding="utf-8").read() if os.path.exists(os.path.join(activo, "cliente.md")) else ""
        if "## La oferta de este lote" in txt and "{{" not in txt:
            pasos.append(("La oferta", "ejemplo" if not propios else "hecho", "Escrita en la ficha del cliente."))
        else:
            pasos.append(("La oferta", "falta", "Dime qué quiere anunciar esta vez (oferta, precio y condiciones)."))
        lotes = sorted(glob.glob(os.path.join(activo, "lotes", "*", "lote.json")))
        if lotes:
            carpeta = os.path.dirname(lotes[-1])
            png = len(glob.glob(os.path.join(carpeta, "*", "*.png")))
            t = os.path.join(carpeta, "tiempos.json")
            tiempo = f", {json.load(open(t))['total']:.1f} s" if os.path.exists(t) else ""
            estado = ("hecho" if propios else "ejemplo") if png else "falta"
            pasos.append(("Primer lote", estado, f"Último: {os.path.basename(carpeta)} · {png} PNG{tiempo}." if png else f"Lote {os.path.basename(carpeta)} escrito, sin generar todavía."))
            r = os.path.join(carpeta, "revision.json")
            if not png:
                pasos.append(("Revisar y entregar", "falta", "Después de generar el lote."))
            elif os.path.exists(r):
                rv = json.load(open(r, encoding="utf-8"))
                e, a = rv["totales"]["errores"], rv["totales"]["avisos"]
                corr = len(json.load(open(lotes[-1], encoding="utf-8")).get("revision_claude", []))
                pasos.append(("Revisar y entregar", ("hecho" if propios else "ejemplo") if not e else "falta", f"{e} errores, {a} avisos, {corr} correcciones de Claude."))
            else:
                pasos.append(("Revisar y entregar", "falta", "Falta revisar el lote."))
        else:
            pasos.append(("Primer lote", "falta", "Escribo los ángulos y textos y genero las piezas."))
            pasos.append(("Revisar y entregar", "falta", "Después del primer lote."))
    rutina = os.path.join(RAIZ, "rutina.txt")
    hora = open(rutina).read().strip() if os.path.exists(rutina) else ""
    pasos.append(("Cada noche, solo", "hecho" if hora else "falta", f"Cada {hora}, con la app de Claude abierta." if hora else "Se crea en la app de Claude (o te la creo yo)."))

    marca = {"hecho": "\033[32mHecho\033[0m  ", "ejemplo": "\033[33mEjemplo\033[0m", "falta": "\033[33mFalta\033[0m  "}
    for i, (n, e, d) in enumerate(pasos, 1):
        print(f"{i}. {marca[e]} {n}: {d}")
    print()
    motor = "Playwright" if hay_playwright() else ("Chrome sin ventana" if buscar_chrome() else "ninguno: los PNG se descargan desde la galería")
    print(f"Cómo se hacen los PNG en este ordenador: {motor}.")
    tandas = sorted(glob.glob(os.path.join(RAIZ, "tandas", "*.json")))
    if tandas:
        try:
            t = json.load(open(tandas[-1], encoding="utf-8"))
            cuenta = t.get("cuenta", {})
            mal = cuenta.get("fallo", []) + cuenta.get("con errores", [])
            print(f"Última tanda de la noche ({t['inicio'][:16].replace('T', ' ')}): {len(cuenta.get('bien', []))} lotes hechos"
                  + (f", necesitan a una persona: {', '.join(mal)}." if mal else ", sin fallos."))
        except Exception:
            pass
    r = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "comprobar.py"), "--sin-prueba"], capture_output=True, text=True)
    print("Todo bien montado." if "Sin errores" in r.stdout else "Hay algo mal montado: ejecuta python3 herramientas/comprobar.py.")


if __name__ == "__main__":
    main()
