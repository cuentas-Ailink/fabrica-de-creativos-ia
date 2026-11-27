#!/usr/bin/env python3
"""Comprueba que la fábrica está bien montada. Uso: python3 herramientas/comprobar.py
Sale una lista de OK / ERROR (y algún AVISO). Cada ERROR dice qué hacer."""
import glob, json, os, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
import revisar_lote
import generar_lote

RAIZ = kitmod.RAIZ
fallos = 0


def ok(msg): print(f"\033[32mOK\033[0m     {msg}")
def aviso(msg): print(f"\033[33mAVISO\033[0m  {msg}")
def error(msg, que_hacer):
    global fallos
    fallos += 1
    print(f"\033[31mERROR\033[0m  {msg}\n       → {que_hacer}")


# 1. Archivos de la fábrica
for ruta in ["CLAUDE.md", "README.md", "INSTALAR.md", "contrato-de-tarea.md", "DEMO.html", ".claude/settings.json", "perfiles/generico.md", "plantillas/fuentes/LICENCIAS.txt", "plantillas/plantillas.js", "plantillas/piezas.css", "plantillas/galeria.html",
             "plantillas/galeria.js", "plantillas/galeria.css", "plantillas/temas.json", "herramientas/generar_lote.py", "herramientas/render.cjs",
             "herramientas/revisar_lote.py", "herramientas/kit.py", "herramientas/estado.py"] + \
            [f".claude/skills/{s}/SKILL.md" for s in ("empezar", "angulos-y-textos", "generar-lote", "revisar-lote", "adaptar-negocio")] + \
            [f"plantillas/fuentes/{f}" for f in ("fraunces.woff2", "dmsans.woff2", "instrumentsans.woff2", "geist.woff2", "geistmono.woff2")]:
    (ok(f"Existe {ruta}") if os.path.exists(os.path.join(RAIZ, ruta)) else error(f"Falta {ruta}", "Vuelve a descargar la fábrica."))

# 2. Las 14 plantillas están en el código
js = open(os.path.join(RAIZ, "plantillas", "plantillas.js"), encoding="utf-8").read()
faltan = [p for p in revisar_lote.OBLIGATORIOS if f"P['{p}']" not in js]
(ok(f"Las {len(revisar_lote.OBLIGATORIOS)} plantillas están en plantillas.js") if not faltan
 else error(f"Faltan plantillas: {', '.join(faltan)}", "Vuelve a descargar plantillas/plantillas.js."))
if shutil.which("node"):
    for f in ("plantillas.js", "galeria.js"):
        r = subprocess.run(["node", "--check", os.path.join(RAIZ, "plantillas", f)], capture_output=True, text=True)
        (ok(f"{f} sin errores de sintaxis") if r.returncode == 0 else error(f"{f} tiene un error: {r.stderr.strip()[:200]}", "Revisa el último cambio en ese archivo."))

# 3. Cada cliente
temas = json.load(open(os.path.join(RAIZ, "plantillas", "temas.json"), encoding="utf-8"))
clientes = sorted(d for d in glob.glob(os.path.join(RAIZ, "clientes", "*")) if os.path.isdir(d))
if not clientes:
    error("No hay ningún cliente en clientes/", "Pide a Claude «nuevo cliente» (skill adaptar-negocio).")
for c in clientes:
    n = os.path.basename(c)
    p = os.path.join(c, "cliente.md")
    if not os.path.exists(p):
        error(f"{n}: falta cliente.md", "Pide a Claude «adapta la fábrica a mi cliente».")
    else:
        t = open(p, encoding="utf-8").read()
        for s in ("## El negocio", "## Precios", "## La oferta de este lote", "## Datos que se pueden decir tal cual", "## Reglas de este cliente"):
            (ok(f"{n}: cliente.md tiene «{s[3:]}»") if s in t else error(f"{n}: a cliente.md le falta «{s[3:]}»", "Cópiala de clientes/nucleo-pilates/cliente.md."))
        if "{{" in t:
            error(f"{n}: cliente.md tiene huecos sin rellenar", "Rellénalos o pide a Claude que lo haga.")
    try:
        k = kitmod.cargar(c)
        ok(f"{n}: kit de marca leído ({os.path.relpath(k['ruta'], 'clientes')}, {k['fuentes']['titulares'].split(',')[0]} + {k['fuentes']['texto'].split(',')[0]})")
        ok(f"{n}: logo en SVG ({len(k['logo'])} caracteres)") if "<svg" in k["logo"] else error(f"{n}: el logo no es un SVG", "Pon el logo en SVG en el kit.")
        for nombre, t in temas.items():
            if nombre.startswith("_"):
                continue
            col = revisar_lote.pintar_tema(t, k["colores"])
            r = kitmod.contraste(col["tx"], col["bg"])
            if r < 3:
                error(f"{n}: el fondo «{nombre}» tiene poco contraste ({r:.2f}:1)", "Cambia ese color del kit o no uses ese fondo en sus lotes.")
            elif r < 4.5:
                aviso(f"{n}: el fondo «{nombre}» solo da {r:.2f}:1 (vale para letra grande)")
        ok(f"{n}: contraste de los 5 fondos revisado")
    except Exception as e:
        error(f"{n}: el kit no se puede leer ({e})", "Copia la carpeta kit/ del Kit de marca IA o pide a Claude que cree kit.json.")
    for lj in sorted(glob.glob(os.path.join(c, "lotes", "*", "lote.json"))):
        try:
            json.load(open(lj, encoding="utf-8"))
        except Exception as e:
            error(f"{os.path.relpath(lj, RAIZ)} no es válido: {e}", "Pide a Claude que lo arregle (skill revisar-lote).")

# 4. La revisión automática pilla lo que tiene que pillar (casos conocidos)
tmp = tempfile.mkdtemp()
try:
    cli = os.path.join(tmp, "clientes", "prueba")
    os.makedirs(os.path.join(cli, "lotes", "2099-01-01"))
    open(os.path.join(cli, "cliente.md"), "w", encoding="utf-8").write("# Cliente · Prueba\n\n| Clase | 18 € |\n")
    json.dump({"formato": "kit-de-marca/1", "marca": {"nombre": "Prueba"}, "colores": {"fondo": "#F7F3EC", "texto": "#2F3A2B", "primario": "#A24A30"},
               "tono": {"palabras_no": ["quema"]}}, open(os.path.join(cli, "kit.json"), "w"))
    base = {"id": "C01", "angulo": "oferta", "plantilla": "tipografica", "formatos": ["cuadrado"], "imagen": {"titular": "Tu primera clase, 18 €"},
            "anuncio": {"titular": "Clase de prueba", "texto_principal": "Ven a probar.", "descripcion": "Ruzafa", "cta": "Reservar"}}
    casos = [
        ("lote correcto", {}, None),
        ("precio inventado", {"imagen": {"titular": "Ahora por 12 €"}}, "precio"),
        ("promesa de peso", {"anuncio": dict(base["anuncio"], texto_principal="Pierde 5 kilos en un mes.")}, "meta"),
        ("rasgo personal", {"imagen": {"titular": "¿Te duele la espalda?"}}, "meta"),
        ("palabra vetada por la marca", {"anuncio": dict(base["anuncio"], texto_principal="Quema calorías con nosotras.")}, "tono"),
        ("botón que no es de Meta", {"anuncio": dict(base["anuncio"], cta="Apúntate ya")}, "cta"),
        ("falta el titular", {"imagen": {"subtitulo": "Hola"}}, "titular"),
    ]
    for nombre, cambio, campo in casos:
        cre = dict(base, **cambio)
        json.dump({"cliente": "prueba", "fecha": "2099-01-01", "creativos": [cre]}, open(os.path.join(cli, "lotes", "2099-01-01", "lote.json"), "w"))
        r = revisar_lote.revisar(os.path.join(cli, "lotes", "2099-01-01"))
        errs = [x for x in r["por_creativo"].get("C01", []) if x["nivel"] == "error"]
        if campo is None:
            (ok(f"Revisión: {nombre} → sin errores") if not errs else error(f"Revisión: {nombre} da errores: {errs}", "Revisa herramientas/revisar_lote.py."))
        else:
            (ok(f"Revisión: {nombre} → lo detecta") if any(x["campo"] == campo for x in errs)
             else error(f"Revisión: {nombre} no se detecta", "Revisa herramientas/revisar_lote.py."))
    csv = generar_lote.hacer_csv({"fecha": "2099-01-01", "url": "https://ejemplo.es", "creativos": [base]}, None)
    (ok("CSV para Meta: columnas y botón BOOK_TRAVEL") if csv.startswith("Ad Name,Title,Body") and "BOOK_TRAVEL" in csv and "utm_content=C01-oferta" in csv
     else error("El CSV para Meta no sale bien", "Revisa hacer_csv en herramientas/generar_lote.py."))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# 5. El lote de ejemplo pasa la revisión
ej = os.path.join(RAIZ, "clientes", "nucleo-pilates", "lotes", "2026-11-30")
if os.path.exists(os.path.join(ej, "lote.json")):
    r = revisar_lote.revisar(ej)
    (ok(f"Lote de ejemplo: {r['totales']['comprobaciones']} comprobaciones, 0 errores") if not r["totales"]["errores"]
     else error(f"El lote de ejemplo tiene {r['totales']['errores']} errores", "Ejecuta python3 herramientas/revisar_lote.py clientes/nucleo-pilates/lotes/2026-11-30."))

# 6. La demo lleva los datos dentro (doble clic, sin internet)
d = os.path.join(RAIZ, "DEMO.html")
if os.path.exists(d):
    t = open(d, encoding="utf-8").read()
    (ok(f"DEMO.html autocontenida ({len(t) // 1024} KB, sin enlaces de fuera)") if "window.DATOS" in t and "https://fonts" not in t and "<script src" not in t
     else error("DEMO.html no está completa o carga cosas de internet", "Regenérala: python3 herramientas/generar_lote.py clientes/nucleo-pilates --demo"))

# 7. Cómo se harán los PNG aquí (informativo)
if generar_lote.hay_playwright():
    ok("PNG: Playwright disponible (el más rápido)")
elif generar_lote.buscar_chrome():
    ok(f"PNG: Chrome sin ventana ({generar_lote.buscar_chrome()})")
else:
    aviso("PNG: no hay Chrome, Edge ni Brave. Las piezas se descargan desde la galería con «Descargar PNG».")

print()
print("Sin errores." if not fallos else f"{fallos} error(es). Arregla lo que dice cada ERROR y vuelve a ejecutarlo.")
sys.exit(1 if fallos else 0)
