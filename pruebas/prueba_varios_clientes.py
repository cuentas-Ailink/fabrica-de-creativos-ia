#!/usr/bin/env python3
"""Prueba de punta a punta con varios clientes a la vez. No toca la fábrica de verdad: trabaja en una copia temporal.

Uso:
    python3 pruebas/prueba_varios_clientes.py            → con los PNG (Playwright o Chrome, si los hay)
    python3 pruebas/prueba_varios_clientes.py --rapida   → sin PNG (lo que usa comprobar.py: unos segundos)

Qué comprueba:
 1. La tanda de la noche pone al día a todos los clientes que haya.
 2. Dar de alta un cliente nuevo crea su carpeta y nunca pisa otra (tampoco con otras mayúsculas o tildes).
 3. Con el cliente nuevo y dos clientes rotos (un lote.json mal escrito y una foto que falta), la noche sigue:
    el nuevo sale bien, los rotos se avisan con un mensaje claro y los que ya estaban no cambian ni un byte.
 4. Rehaciendo todos a la vez (varios clientes en paralelo), cada uno sale con lo suyo: sus PNG, su CSV y una
    galería sin datos de otro. Lo que entra (fichas, kits, fotos, lotes) no cambia.
 5. Un lote que falla (datos rotos, render que se corta, otro proceso generándolo) se queda como estaba.
 6. La demo enseña a todos los clientes de ejemplo y a ninguno que no lo sea.
Sale con 0 si todo va bien.
"""
import glob, hashlib, json, os, shutil, subprocess, sys, tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAPIDA = "--rapida" in sys.argv
fallos = []


def ok(msg):
    print(f"  ok     {msg}")


def mal(msg):
    fallos.append(msg)
    print(f"  FALLO  {msg}")


def comprobar(cond, msg):
    (ok if cond else mal)(msg)
    return cond


def huellas(carpeta, solo_entradas=False):
    """sha256 de cada archivo de la carpeta (las de entrada: ficha, kit, fotos y lote.json)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(carpeta, "**", "*"), recursive=True)):
        if not os.path.isfile(p):
            continue
        rel = os.path.relpath(p, carpeta)
        if solo_entradas and not (rel in ("cliente.md", "kit.json", "logo.svg", "simbolo.svg") or rel.startswith(("kit" + os.sep, "fotos" + os.sep))
                                  or rel.endswith("lote.json")):
            continue
        out[rel] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def correr(copia, *args, env=None):
    r = subprocess.run([sys.executable, *args], cwd=copia, capture_output=True, text=True, env=env, timeout=900)
    return r.returncode, r.stdout + r.stderr


def ultima_tanda(copia):
    return json.load(open(sorted(glob.glob(os.path.join(copia, "tandas", "*.json")))[-1], encoding="utf-8"))


def estado(tanda, cliente):
    return next((r for r in tanda["clientes"] if r["cliente"] == cliente), {}).get("estado")


KIT = {"formato": "kit-de-marca/2", "marca": {"nombre": "Ferretería Norte", "nombre_corto": "Ferretería Norte", "usuario_instagram": "ferreterianorte"},
       "colores": {"fondo": "#F2F2F0", "texto": "#1B1D21", "primario": "#1F55C8", "secundario": "#2B3A4A", "acento": "#9FB7E6", "superficie": "#E4E4E0"},
       "estilo": {"alineacion": "izquierda", "esquinas": 0, "boton": "bloque", "grafismo": "bandas", "fotos": "a-sangre"},
       "tono": {"trato": "tú", "palabras_si": ["al momento"], "palabras_no": ["barato"]}}
FICHA = """# Cliente · Ferretería Norte

## El negocio
- **Nombre:** Ferretería Norte (cliente de prueba de la comprobación automática).
- **Qué hace:** ferretería de barrio: llaves, herramientas y pequeñas reparaciones.

## Precios
| Qué | Precio |
| --- | --- |
| Copia de llave | 3 € |
| Afilado de cuchillos | 5 € |

## La oferta de este lote
Copia de llave a 3 €, al momento.

## Datos que se pueden decir tal cual
- Abierta desde 1987.

## Reglas de este cliente
- Nada de «barato».
"""
ANUNCIO = {"titular": "Copias de llaves al momento", "texto_principal": "Te hacemos la copia mientras esperas.", "descripcion": "Barrio norte", "cta": "Más información"}
LOTE = {"cliente": "ferreteria-norte", "fecha": "2099-01-04", "nombre": "Lote de prueba", "url": "https://ejemplo.es/llaves",
        "creativos": [
            {"id": "C01", "angulo": "oferta", "plantilla": "tipografica", "formatos": ["cuadrado", "historia"],
             "imagen": {"titular": "Tu copia de llave, *al momento*", "cta": "Pide tu copia"}, "anuncio": ANUNCIO},
            {"id": "C02", "angulo": "prueba-social", "plantilla": "dato", "formatos": ["cuadrado"],
             "imagen": {"cifra": "1987", "titular": "Abierta desde entonces", "cta": "Pide tu copia"},
             "anuncio": dict(ANUNCIO, titular="Abierta desde 1987")},
            {"id": "C03", "angulo": "dolor", "plantilla": "tipografica", "formatos": ["vertical"],
             "imagen": {"titular": "Una llave sola es un problema", "cta": "Pide tu copia"},
             "anuncio": dict(ANUNCIO, titular="Que no te pase")},
        ]}


def main():
    print(f"Prueba con varios clientes ({'rápida, sin PNG' if RAPIDA else 'con PNG'})")
    tmp = tempfile.mkdtemp(prefix="fabrica-prueba-")
    copia = os.path.join(tmp, "fabrica")
    try:
        shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns(".git", "capturas", "tandas", "__pycache__", ".generando*", "fabrica-prueba-*"))
        motor = ["--motor", "ninguno"] if RAPIDA else []
        de_ejemplo = sorted(os.path.basename(c) for c in glob.glob(os.path.join(copia, "clientes", "*")) if os.path.isdir(c))
        comprobar(len(de_ejemplo) >= 1, f"Clientes de partida: {', '.join(de_ejemplo)}")

        # 1. Todos al día
        cod, sal = correr(copia, "herramientas/noche.py", *motor, "--a-la-vez", "3")
        t = ultima_tanda(copia)
        comprobar(cod == 0 and all(r["estado"] in ("bien", "sin cambios") for r in t["clientes"]),
                  f"La noche pone al día a los {len(de_ejemplo)} clientes de partida" + ("" if cod == 0 else f" (salida: {sal[-400:]})"))
        antes = {c: huellas(os.path.join(copia, "clientes", c)) for c in de_ejemplo}

        # 2. Alta de un cliente nuevo, sin pisar a nadie
        cod, sal = correr(copia, "herramientas/nuevo_cliente.py", "Ferretería Norte")
        nueva = os.path.join(copia, "clientes", "ferreteria-norte")
        comprobar(cod == 0 and os.path.isdir(os.path.join(nueva, "fotos")) and os.path.isdir(os.path.join(nueva, "lotes")),
                  "Alta de «Ferretería Norte» → clientes/ferreteria-norte/ con fotos/ y lotes/")
        cod, sal = correr(copia, "herramientas/nuevo_cliente.py", "FERRETERIA norte")
        comprobar(cod == 3 and "Ya hay un cliente" in sal, "Otra alta con el mismo nombre (otras mayúsculas, sin tilde) → se niega y lo dice")
        cod, sal = correr(copia, "herramientas/nuevo_cliente.py", de_ejemplo[0].replace("-", " ").title())
        comprobar(cod == 3, f"Alta con el nombre de un cliente que ya está ({de_ejemplo[0]}) → se niega")
        comprobar(huellas(os.path.join(copia, "clientes", de_ejemplo[0])) == antes[de_ejemplo[0]], f"{de_ejemplo[0]} sigue intacto después de los intentos")
        cod, sal = correr(copia, "herramientas/validar.py", "ferreteria-norte")
        comprobar(cod == 2 and "huecos" in sal, "La ficha recién creada tiene huecos y la validación lo dice")
        open(os.path.join(nueva, "cliente.md"), "w", encoding="utf-8").write(FICHA)
        json.dump(KIT, open(os.path.join(nueva, "kit.json"), "w", encoding="utf-8"), ensure_ascii=False)
        os.makedirs(os.path.join(nueva, "lotes", "2099-01-04"))
        json.dump(LOTE, open(os.path.join(nueva, "lotes", "2099-01-04", "lote.json"), "w", encoding="utf-8"), ensure_ascii=False)

        # 3. Dos clientes rotos: un lote.json mal escrito y una foto que falta
        for nombre in ("prueba-json-roto", "prueba-sin-foto"):
            c = os.path.join(copia, "clientes", nombre)
            os.makedirs(os.path.join(c, "lotes", "2099-01-04"))
            shutil.copy(os.path.join(nueva, "cliente.md"), c)
            shutil.copy(os.path.join(nueva, "kit.json"), c)
        open(os.path.join(copia, "clientes", "prueba-json-roto", "lotes", "2099-01-04", "lote.json"), "w").write('{"creativos": [{"id": "C01",, }]}')
        sin_foto = json.loads(json.dumps(LOTE))
        sin_foto["cliente"] = "prueba-sin-foto"
        sin_foto["creativos"][0]["foto"] = "fotos/no-existe.jpg"
        json.dump(sin_foto, open(os.path.join(copia, "clientes", "prueba-sin-foto", "lotes", "2099-01-04", "lote.json"), "w"), ensure_ascii=False)

        cod, sal = correr(copia, "herramientas/noche.py", *motor, "--a-la-vez", "3")
        t = ultima_tanda(copia)
        comprobar(cod == 1, "La noche termina y avisa de que alguno necesita a una persona (sale con 1)")
        comprobar(estado(t, "ferreteria-norte") == "bien", "El cliente nuevo sale bien" + ("" if estado(t, "ferreteria-norte") == "bien" else f": {sal[-600:]}"))
        roto = next(r for r in t["clientes"] if r["cliente"] == "prueba-json-roto")
        comprobar(roto["estado"] == "fallo" and any("línea 1" in d and "no se puede leer" in d for d in roto["detalle"]),
                  f"El lote.json mal escrito se avisa en claro: «{(roto['detalle'] or [''])[0][:90]}…»")
        sf = next(r for r in t["clientes"] if r["cliente"] == "prueba-sin-foto")
        comprobar(sf["estado"] == "con errores" and any("Falta la foto" in d for d in sf["detalle"]), "La foto que falta se avisa (y ese lote no se genera)")
        comprobar(not glob.glob(os.path.join(copia, "clientes", "prueba-sin-foto", "lotes", "*", "*.png"))
                  and not os.path.exists(os.path.join(copia, "clientes", "prueba-sin-foto", "lotes", "2099-01-04", "galeria.html")),
                  "Del cliente con la foto que falta no queda ningún lote a medias")
        comprobar(all(estado(t, c) == "sin cambios" for c in de_ejemplo), "Los clientes que ya estaban no se vuelven a generar")
        cambiados = [c for c in de_ejemplo if huellas(os.path.join(copia, "clientes", c)) != antes[c]]
        comprobar(not cambiados, "Los clientes que ya estaban no cambian ni un byte" + (f" (cambian: {', '.join(cambiados)})" if cambiados else ""))
        for c in de_ejemplo + ["ferreteria-norte"]:
            for fecha in os.listdir(os.path.join(copia, "clientes", c, "lotes")):
                restos = glob.glob(os.path.join(copia, "clientes", c, "lotes", fecha, ".*"))
                if restos:
                    mal(f"{c}: quedan archivos de trabajo ({', '.join(os.path.basename(r) for r in restos)})")

        # 4. Todos a la vez otra vez (--todos): cada uno con lo suyo
        entradas = {c: huellas(os.path.join(copia, "clientes", c), solo_entradas=True) for c in de_ejemplo + ["ferreteria-norte"]}
        nueva_antes = huellas(nueva)
        # el cliente nuevo se rompe ahora: tiene que quedarse con su lote anterior entero
        roto_ahora = json.loads(json.dumps(LOTE))
        roto_ahora["creativos"][1]["formatos"] = ["cuadradito"]
        lote_nuevo = os.path.join(nueva, "lotes", "2099-01-04", "lote.json")
        json.dump(roto_ahora, open(lote_nuevo, "w", encoding="utf-8"), ensure_ascii=False)
        cod, sal = correr(copia, "herramientas/noche.py", *motor, "--todos", "--a-la-vez", "4")
        t = ultima_tanda(copia)
        bien = [c for c in de_ejemplo if estado(t, c) == "bien"]
        comprobar(len(bien) == len(de_ejemplo), f"Rehechos a la vez, los {len(de_ejemplo)} de partida salen bien" + ("" if len(bien) == len(de_ejemplo) else f": {sal[-600:]}"))
        fr = next(r for r in t["clientes"] if r["cliente"] == "ferreteria-norte")
        comprobar(fr["estado"] == "fallo" and any("cuadradito" in d for d in fr["detalle"]), "El cliente nuevo, ahora roto, se avisa con el formato que no existe")
        nueva_despues = huellas(nueva)
        nueva_despues.pop(os.path.join("lotes", "2099-01-04", "lote.json"))
        nueva_antes.pop(os.path.join("lotes", "2099-01-04", "lote.json"))
        comprobar(nueva_despues == nueva_antes, "…y su lote anterior se queda entero, como estaba")
        json.dump(LOTE, open(lote_nuevo, "w", encoding="utf-8"), ensure_ascii=False)
        cambiados = [c for c, h in entradas.items() if huellas(os.path.join(copia, "clientes", c), solo_entradas=True) != h and c != "ferreteria-norte"]
        comprobar(not cambiados, "Lo que entra (fichas, kits, fotos y lotes) no cambia al generar" + (f" (cambia: {', '.join(cambiados)})" if cambiados else ""))
        nombres = {}
        sys.path.insert(0, os.path.join(copia, "herramientas"))
        import generar_lote as gl   # el de la copia
        for c in de_ejemplo + ["ferreteria-norte"]:
            nombres[c] = gl.kitmod.cargar(os.path.join(copia, "clientes", c))["nombre"]
        for c in de_ejemplo:
            carpeta = gl.carpeta_del_lote(os.path.join(copia, "clientes", c))
            lote = json.load(open(os.path.join(carpeta, "lote.json"), encoding="utf-8"))
            esperados = sorted(p["archivo"] for p in gl.piezas(lote))
            hechos = sorted(os.path.relpath(p, carpeta) for p in glob.glob(os.path.join(carpeta, "*", "*.png")))
            comprobar(hechos == ([] if RAPIDA else esperados), f"{c}: {len(hechos)} PNG, justo los de su lote")
            gal = open(os.path.join(carpeta, "galeria.html"), encoding="utf-8").read()
            ajenos = [n for o, n in nombres.items() if o != c and n not in nombres[c] and n in gal]
            comprobar(nombres[c] in gal and not ajenos, f"{c}: su galería es suya" + (f" (lleva datos de {', '.join(ajenos)})" if ajenos else ""))
            filas = open(os.path.join(carpeta, "textos-del-anuncio.csv"), encoding="utf-8-sig").read().splitlines()[1:]
            comprobar(len(filas) == len(lote["creativos"]), f"{c}: su CSV lleva sus {len(lote['creativos'])} anuncios")
            rv = json.load(open(os.path.join(carpeta, "revision.json"), encoding="utf-8"))
            comprobar(rv["totales"]["errores"] == 0, f"{c}: revisión sin errores")

        # 5. Más formas de fallar sin romper nada
        lote_f = os.path.dirname(lote_nuevo)
        cod, sal = correr(copia, "herramientas/generar_lote.py", "clientes/ferreteria-norte", *motor)
        comprobar(cod == 0, "El cliente nuevo, arreglado, vuelve a salir bien")
        foto = huellas(lote_f)
        open(os.path.join(lote_f, ".generando"), "w").write(f"{os.getpid()} {int(__import__('time').time())}\n")
        cod, sal = correr(copia, "herramientas/generar_lote.py", "clientes/ferreteria-norte", *motor)
        os.remove(os.path.join(lote_f, ".generando"))
        comprobar(cod == 3 and "Ya se está generando" in sal and huellas(lote_f) == foto, "Si otro proceso está generando ese lote, no se pisa (y no cambia nada)")
        open(os.path.join(lote_f, ".generando"), "w").write("999999999 1\n")
        cod, sal = correr(copia, "herramientas/generar_lote.py", "clientes/ferreteria-norte", *motor)
        comprobar(cod == 0 and not os.path.exists(os.path.join(lote_f, ".generando")), "Un cerrojo viejo (de un proceso que ya no existe) no bloquea")
        if not RAPIDA:
            foto = huellas(lote_f)
            cod, sal = correr(copia, "herramientas/generar_lote.py", "clientes/ferreteria-norte", "--motor", "playwright",
                              env=dict(os.environ, PATH=os.path.join(tmp, "sin-programas")))
            comprobar(cod == 4 and huellas(lote_f) == foto and not glob.glob(os.path.join(lote_f, ".generando*")),
                      "Si el render se corta, el lote anterior se queda entero y no quedan restos")

        # 6. La demo: todos los de ejemplo, ninguno más
        ejemplos = [c for c in de_ejemplo if gl.es_ejemplo(os.path.join(copia, "clientes", c))]
        en_demo = gl.montar_demo(gl.carpeta_del_lote(os.path.join(copia, "clientes", ejemplos[0])), os.path.join(tmp, "DEMO.html")) if ejemplos else []
        demo = open(os.path.join(tmp, "DEMO.html"), encoding="utf-8").read() if ejemplos else ""
        comprobar(sorted(en_demo) == sorted(ejemplos) and all(nombres[c] in demo for c in ejemplos),
                  f"La demo enseña a los {len(ejemplos)} clientes de ejemplo ({', '.join(en_demo)})")
        comprobar("Ferretería Norte" not in demo, "La demo no lleva clientes que no son de ejemplo")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print()
    print("Sin errores." if not fallos else f"{len(fallos)} fallo(s).")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(main())
