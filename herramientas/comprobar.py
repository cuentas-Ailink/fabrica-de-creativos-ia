#!/usr/bin/env python3
"""Comprueba que la fábrica está bien montada. Uso: python3 herramientas/comprobar.py [--sin-prueba]
Sale una lista de OK / ERROR (y algún AVISO). Cada ERROR dice qué hacer.
Al final pasa la prueba con varios clientes (pruebas/prueba_varios_clientes.py --rapida, en una copia: no toca nada);
--sin-prueba se la salta (lo usa estado.py para ir rápido)."""
import glob, json, os, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
import revisar_lote
import generar_lote
import validar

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
             "herramientas/revisar_lote.py", "herramientas/kit.py", "herramientas/estado.py", "herramientas/recortar.py", "herramientas/banco.py",
             "herramientas/seguro.py", "herramientas/validar.py", "herramientas/noche.py", "herramientas/nuevo_cliente.py", "pruebas/prueba_varios_clientes.py",
             "instalar.sh", "herramientas/panel.py", "herramientas/conexiones.py", "herramientas/escribir_lote.py", "herramientas/meta.py",
             "herramientas/navegador.py", "herramientas/video.py", "video/package.json", "video/package-lock.json", "video/src/Anuncio.tsx", "panel/index.html", "panel/panel.css", "panel/panel.js", "pruebas/prueba_panel.py",
             ".claude/skills/creativos-que-funcionan/references/fuentes.md", ".claude/skills/creativos-que-funcionan/references/metaforas-y-fotos.md"] + \
            [f".claude/skills/{s}/SKILL.md" for s in ("empezar", "angulos-y-textos", "generar-lote", "revisar-lote", "adaptar-negocio", "videos-9-16",
                                                       "diseno-grafico", "arquitectura-de-conversion", "ux-ui", "creativos-que-funcionan")] + \
            [f"plantillas/fuentes/{f}" for f in ("dmsans.woff2", "instrumentsans.woff2", "geist.woff2", "geistmono.woff2")]:
    (ok(f"Existe {ruta}") if os.path.exists(os.path.join(RAIZ, ruta)) else error(f"Falta {ruta}", "Vuelve a descargar la fábrica."))

# 1b. El criterio de diseño se aplica siempre: CLAUDE.md y las skills de trabajo cargan las skills de diseño
claude = open(os.path.join(RAIZ, "CLAUDE.md"), encoding="utf-8").read()
for sk in ("diseno-grafico", "arquitectura-de-conversion", "ux-ui", "creativos-que-funcionan"):
    (ok(f"CLAUDE.md aplica la skill {sk}") if f"`{sk}`" in claude and os.path.exists(os.path.join(RAIZ, ".claude", "skills", sk, "SKILL.md"))
     else error(f"CLAUDE.md no enlaza la skill {sk} (o la skill no existe)", "Añádela en «Criterio de diseño» con su nombre exacto entre comillas invertidas."))
for sk in ("angulos-y-textos", "generar-lote", "revisar-lote"):
    t = open(os.path.join(RAIZ, ".claude", "skills", sk, "SKILL.md"), encoding="utf-8").read()
    (ok(f"La skill {sk} carga las de diseño") if "diseno-grafico" in t or "arquitectura-de-conversion" in t
     else error(f"La skill {sk} no carga las skills de diseño", "Añade al principio: «carga diseno-grafico y arquitectura-de-conversion»."))
    (ok(f"La skill {sk} enlaza creativos-que-funcionan") if "`creativos-que-funcionan`" in t
     else error(f"La skill {sk} no enlaza creativos-que-funcionan", "Añade al principio que cargue la skill `creativos-que-funcionan`."))
cq = os.path.join(RAIZ, ".claude", "skills", "creativos-que-funcionan", "SKILL.md")
if os.path.exists(cq):
    t = open(cq, encoding="utf-8").read()
    for ref in ("references/fuentes.md", "references/metaforas-y-fotos.md"):
        (ok(f"creativos-que-funcionan enlaza {ref}") if ref in t and os.path.exists(os.path.join(os.path.dirname(cq), ref))
         else error(f"creativos-que-funcionan no enlaza {ref} o no existe", "Vuelve a descargar la skill."))

# 2. Las plantillas están en el código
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
        ok(f"{n}: contraste de los {len([x for x in temas if not x.startswith('_')])} fondos revisado")
        (ok(f"{n}: el kit trae su estilo (botón {k['estilo']['boton']}, grafismo {k['estilo']['grafismo']}, esquinas {k['estilo']['esquinas']})") if k.get("estilo_del_kit")
         else aviso(f"{n}: el kit no trae «estilo»: sus piezas salen con el estilo neutro (skill adaptar-negocio)"))
        fotos_dir = [f for f in glob.glob(os.path.join(c, "fotos", "*")) if os.path.splitext(f)[1].lower() in (".jpg", ".jpeg", ".png", ".webp")]
        if fotos_dir:
            grandes = [os.path.basename(f) for f in fotos_dir if os.path.getsize(f) > 3 * 1024 * 1024]
            (ok(f"{n}: {len(fotos_dir)} fotos ({sum(os.path.getsize(f) for f in fotos_dir) // 1024} KB), {len(k['fotos'])} en el kit")
             if not grandes else aviso(f"{n}: fotos de más de 3 MB ({', '.join(grandes)}): redúcelas a unos 2000 px"))
            if n == "nucleo-pilates" and not os.path.exists(os.path.join(c, "fotos", "CREDITOS.md")):
                error("nucleo-pilates: faltan los créditos de las fotos de ejemplo", "Añade fotos/CREDITOS.md.")
    except Exception as e:
        error(f"{n}: el kit no se puede leer ({e})", "Copia la carpeta kit/ del Kit de marca IA o pide a Claude que cree kit.json.")
    banco = [f for f in glob.glob(os.path.join(c, "fotos", "banco", "*")) if os.path.splitext(f)[1].lower() in (".jpg", ".jpeg", ".png", ".webp")]
    if banco:
        cred = os.path.join(c, "fotos", "banco", "CREDITOS.md")
        texto = open(cred, encoding="utf-8").read() if os.path.exists(cred) else ""
        sin = [os.path.basename(f) for f in banco if os.path.basename(f) not in texto]
        (ok(f"{n}: {len(banco)} fotos de banco libre, todas con su crédito") if not sin
         else error(f"{n}: fotos de banco sin crédito ({', '.join(sin)})", "Apunta licencia, autor y enlace en fotos/banco/CREDITOS.md o quítalas."))
    cal = os.path.join(c, "fotos", "recortes", "calidad.json")
    if os.path.exists(cal):
        malos = [k_ for k_, v in json.load(open(cal, encoding="utf-8")).items() if v.get("nivel") == "repasar"]
        (ok(f"{n}: recortes con el borde bien") if not malos else aviso(f"{n}: repasar en Photoroom los recortes {', '.join(malos)}"))
    _, rotos = validar.validar_cliente(c)
    for e in rotos:
        if "huecos" not in e and "falta cliente.md" not in e and "el kit no se puede usar" not in e:   # esos ya salen arriba
            error(e, "Corrígelo en la carpeta del cliente (o pide a Claude «revisa los datos de <cliente>»).")
    for lj in sorted(glob.glob(os.path.join(c, "lotes", "*", "lote.json"))):
        _, rotos = validar.validar_lote(os.path.dirname(lj))
        if not rotos:
            ok(f"{os.path.relpath(os.path.dirname(lj), RAIZ)}: los datos del lote se pueden usar")
        for e in rotos:
            error(e, "Pide a Claude que lo arregle (skill revisar-lote).")

# 4. La revisión automática pilla lo que tiene que pillar (casos conocidos)
tmp = tempfile.mkdtemp()
try:
    cli = os.path.join(tmp, "clientes", "prueba")
    os.makedirs(os.path.join(cli, "lotes", "2099-01-01"))
    open(os.path.join(cli, "cliente.md"), "w", encoding="utf-8").write("# Cliente · Prueba\n\n| Clase | 18 € |\n")
    json.dump({"formato": "kit-de-marca/1", "marca": {"nombre": "Prueba"}, "colores": {"fondo": "#F2F2F0", "texto": "#1B1D21", "primario": "#1F55C8"},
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
        ("recorte que no está", {"plantilla": "producto", "imagen": {"recorte": "nada", "palabra": "Hola"}}, "recorte"),
        ("foto de banco sin crédito", {"origen": "banco libre", "foto": "fotos/banco/llave.jpg"}, "banco"),
        ("foto que no está", {"foto": "fotos/no-existe.jpg"}, "foto"),
        ("foto de banco presentada como del cliente", {"origen": "banco libre", "imagen": {"titular": "Así es nuestro taller por dentro"}}, "banco"),
        ("juego con el logo desconocido", {"juego": "bailar"}, "juego"),
        ("juego con el símbolo y el kit sin símbolo", {"juego": "gigante"}, "juego"),
        ("firma con el logotipo (no pide símbolo)", {"juego": "firma"}, None),
    ]
    # Lo que mide el render (arquitectura-de-conversion), con medidas de prueba
    buena = {"ctas": 1, "palabras": 12, "area": 0.12, "min_px": 30, "min_texto": "", "boton": {"texto": 5.1, "contra_fondo": 4.2, "alto": 104}}
    medidos = [
        ("dos llamadas a la acción", dict(buena, ctas=2), "cta"),
        ("letra de 22 px", dict(buena, min_px=22, min_texto="pie"), "tamano"),
        ("demasiado texto (60 palabras, 45 %)", dict(buena, palabras=60, area=0.45), "texto"),
        ("texto del botón sin contraste", dict(buena, boton={"texto": 2.9, "contra_fondo": 4.2, "alto": 104}), "cta"),
        ("botón que no se ve sobre el fondo", dict(buena, boton={"texto": 5.1, "contra_fondo": 1.6, "alto": 104}), "cta"),
        ("titular sin contraste con su fondo", dict(buena, titular_contraste=2.1), "contraste"),
    ]
    casos += [(n_, {"_medida": m_}, c_) for n_, m_, c_ in medidos] + [("pieza medida correcta", {"_medida": buena}, None)]
    for nombre, cambio, campo in casos:
        medida = cambio.pop("_medida", None) if isinstance(cambio, dict) else None
        cre = dict(base, **cambio)
        json.dump({"cliente": "prueba", "fecha": "2099-01-01", "creativos": [cre]}, open(os.path.join(cli, "lotes", "2099-01-01", "lote.json"), "w"))
        pm = os.path.join(cli, "lotes", "2099-01-01", "medidas.json")
        if medida:
            json.dump({"C01|cuadrado|0": {"ajustes": [], "zona": [], "medida": medida}}, open(pm, "w"))
        elif os.path.exists(pm):
            os.remove(pm)
        r = revisar_lote.revisar(os.path.join(cli, "lotes", "2099-01-01"))
        errs = [x for x in r["por_creativo"].get("C01", []) if x["nivel"] == "error"]
        if campo is None:
            (ok(f"Revisión: {nombre} → sin errores") if not errs else error(f"Revisión: {nombre} da errores: {errs}", "Revisa herramientas/revisar_lote.py."))
        else:
            (ok(f"Revisión: {nombre} → lo detecta") if any(x["campo"] == campo for x in errs)
             else error(f"Revisión: {nombre} no se detecta", "Revisa herramientas/revisar_lote.py."))
    # El juego con el logo, solo en una parte del lote
    json.dump({"cliente": "prueba", "fecha": "2099-01-01", "creativos": [dict(base, id=f"C0{i}", juego="firma") for i in range(1, 4)]},
              open(os.path.join(cli, "lotes", "2099-01-01", "lote.json"), "w"))
    r = revisar_lote.revisar(os.path.join(cli, "lotes", "2099-01-01"))
    (ok("Revisión: juego con el logo en todo el lote → lo avisa") if any("juego con el logo" in g["mensaje"] for g in r["generales"])
     else error("Revisión: el juego con el logo en todo el lote no se avisa", "Revisa JUEGO_MAX en herramientas/revisar_lote.py."))
    csv = generar_lote.hacer_csv({"fecha": "2099-01-01", "url": "https://ejemplo.es", "creativos": [base]}, None)
    (ok("CSV para Meta: columnas y botón BOOK_TRAVEL") if csv.startswith("Ad Name,Title,Body") and "BOOK_TRAVEL" in csv and "utm_content=C01-oferta" in csv
     else error("El CSV para Meta no sale bien", "Revisa hacer_csv en herramientas/generar_lote.py."))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# Fotos de banco: solo licencias que permiten un anuncio (sin conexión: solo la regla)
import banco
lic = {"CC0": True, "pdm": True, "Public domain": True, "CC BY 4.0": True, "by 2.0": True,
       "CC BY-SA 4.0": False, "by-nc 2.0": False, "by-nd 4.0": False, "GFDL": False, "": False}
malas = [k for k, v in lic.items() if bool(banco.licencia_valida(k)) != v]
(ok("Banco libre: admite CC0, dominio público y CC BY; rechaza NC, ND, SA y GFDL") if not malas
 else error(f"Banco libre: licencias mal clasificadas ({', '.join(malas) or 'vacía'})", "Revisa licencia_valida en herramientas/banco.py."))

# 5. El lote de ejemplo pasa la revisión
ej = os.path.join(RAIZ, "clientes", "nucleo-pilates", "lotes", "2026-11-30")
if os.path.exists(os.path.join(ej, "lote.json")):
    r = revisar_lote.revisar(ej, guardar=False)   # comprobar no cambia nada
    # Las fechas del ejemplo (plazas «hasta el …») caducan con el calendario: eso es la revisión funcionando, no un fallo.
    errs = [x for v in r["por_creativo"].values() for x in v if x["nivel"] == "error" and x["campo"] != "caduca"]
    errs += [x for x in r["contraste"] if x["nivel"] == "error"]
    (ok(f"Lote de ejemplo: {r['totales']['comprobaciones']} comprobaciones, 0 errores (sin contar fechas caducadas del ejemplo)") if not errs
     else error(f"El lote de ejemplo tiene {len(errs)} errores", "Ejecuta python3 herramientas/revisar_lote.py clientes/nucleo-pilates/lotes/2026-11-30."))

# 6. La demo lleva los datos dentro (doble clic, sin internet)
d = os.path.join(RAIZ, "DEMO.html")
if os.path.exists(d):
    t = open(d, encoding="utf-8").read()
    (ok(f"DEMO.html autocontenida ({len(t) // 1024} KB, sin enlaces de fuera)") if "window.DATOS" in t and "https://fonts" not in t and "<script src" not in t
     else error("DEMO.html no está completa o carga cosas de internet", "Regenérala: python3 herramientas/generar_lote.py clientes/nucleo-pilates --demo"))

# 6b. Datos rotos: mensajes claros, sin que el programa se caiga
tmp = tempfile.mkdtemp()
try:
    lf = os.path.join(tmp, "clientes", "prueba", "lotes", "2099-01-01")
    os.makedirs(lf)
    rotos = [
        ("JSON mal escrito", '{"creativos": [{"id": "C01",, }]}', "línea 1"),
        ("concepto sin formatos", json.dumps({"creativos": [{"id": "C01", "angulo": "oferta", "plantilla": "precio"}]}), "formatos"),
        ("formato que no existe", json.dumps({"creativos": [{"id": "C01", "angulo": "oferta", "plantilla": "precio", "formatos": ["cuadradito"]}]}), "cuadradito"),
        ("ids repetidos", json.dumps({"creativos": [{"id": "C01", "angulo": "oferta", "plantilla": "precio", "formatos": ["cuadrado"]},
                                                     {"id": "c01", "angulo": "dolor", "plantilla": "tipografica", "formatos": ["cuadrado"]}]}), "se repite"),
        ("foto de otra carpeta", json.dumps({"creativos": [{"id": "C01", "angulo": "oferta", "plantilla": "precio", "formatos": ["cuadrado"],
                                                           "foto": "../../otro-cliente/fotos/a.jpg"}]}), "fuera de la carpeta"),
        ("lote en la carpeta de otro cliente", json.dumps({"cliente": "otro", "creativos": [{"id": "C01", "angulo": "oferta", "plantilla": "precio", "formatos": ["cuadrado"]}]}), "carpeta de"),
        ("imagen que no es un objeto", json.dumps({"creativos": [{"id": "C01", "angulo": "oferta", "plantilla": "precio", "formatos": ["cuadrado"], "imagen": "hola"}]}), "imagen"),
    ]
    for nombre, texto, clave in rotos:
        open(os.path.join(lf, "lote.json"), "w", encoding="utf-8").write(texto)
        try:
            _, errs = validar.validar_lote(lf)
            (ok(f"Datos rotos: {nombre} → mensaje claro") if any(clave in e for e in errs)
             else error(f"Datos rotos: {nombre} no se detecta ({errs})", "Revisa herramientas/validar.py."))
        except Exception as e:
            error(f"Datos rotos: {nombre} hace caer el programa ({e})", "Revisa herramientas/validar.py.")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

# 7. Cómo se harán los PNG aquí (informativo)
if generar_lote.hay_playwright():
    ok("PNG: Playwright disponible (el más rápido)")
elif generar_lote.buscar_chrome():
    ok(f"PNG: Chrome sin ventana ({generar_lote.buscar_chrome()})")
else:
    aviso("PNG: no hay Chrome, Edge ni Brave. Las piezas se descargan desde la galería con «Descargar PNG».")

# 8. Varios clientes a la vez (en una copia: no toca nada de aquí)
if "--sin-prueba" not in sys.argv:
    r = subprocess.run([sys.executable, os.path.join(RAIZ, "pruebas", "prueba_varios_clientes.py"), "--rapida"], capture_output=True, text=True, timeout=600)
    pasos = [l for l in r.stdout.splitlines() if l.startswith("  ok")]
    if r.returncode == 0:
        ok(f"Varios clientes a la vez: {len(pasos)} comprobaciones (alta sin pisar, noche con clientes rotos, cada uno con lo suyo, demo)")
    else:
        for l in r.stdout.splitlines():
            if l.startswith("  FALLO"):
                error(f"Varios clientes: {l[9:]}", "Ejecuta python3 pruebas/prueba_varios_clientes.py para ver el detalle.")
        if "FALLO" not in r.stdout:
            error(f"La prueba con varios clientes no ha terminado: {(r.stdout + r.stderr)[-300:]}", "Ejecuta python3 pruebas/prueba_varios_clientes.py.")

# 9. El panel, con Claude y Meta simulados (en una copia: no toca nada de aquí ni llama a nadie de verdad)
if "--sin-prueba" not in sys.argv:
    r = subprocess.run([sys.executable, os.path.join(RAIZ, "pruebas", "prueba_panel.py"), "--rapida"], capture_output=True, text=True, timeout=600)
    pasos = [l for l in r.stdout.splitlines() if l.startswith("  ok")]
    if r.returncode == 0:
        ok(f"Panel: {len(pasos)} comprobaciones (seguridad, clave de Claude, cliente nuevo, lote con la clave, Meta)")
    else:
        for l in r.stdout.splitlines():
            if l.startswith("  FALLO"):
                error(f"Panel: {l[9:]}", "Ejecuta python3 pruebas/prueba_panel.py para ver el detalle.")
        if "FALLO" not in r.stdout:
            error(f"La prueba del panel no ha terminado: {(r.stdout + r.stderr)[-300:]}", "Ejecuta python3 pruebas/prueba_panel.py.")

# 9b. Vídeos 9:16: el videos.json de cada lote se revisa con las mismas reglas (precios, Meta, tono, IA marcada)
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
import video as videomod
for vj in sorted(glob.glob(os.path.join(RAIZ, "clientes", "*", "lotes", "*", "videos.json"))):
    cc = os.path.dirname(os.path.dirname(os.path.dirname(vj)))
    nombre_v = os.path.relpath(vj, RAIZ)
    try:
        dv = json.load(open(vj, encoding="utf-8"))
        nv = videomod.comprobar(dv.get("videos"), cc, kitmod.cargar(cc))
        ev = [n for n in nv if n[1] == "error"]
        (ok(f"Vídeos: {nombre_v} ({len(dv['videos'])} vídeos, {len(nv)} avisos)") if not ev
         else error(f"Vídeos: {nombre_v}: {ev[0][0]} · {ev[0][2]}", "Ejecuta python3 herramientas/video.py <cliente> --comprobar."))
    except Exception as e:
        error(f"Vídeos: {nombre_v} no se puede leer ({e})", "Revisa ese videos.json.")
vg = open(os.path.join(RAIZ, ".gitignore"), encoding="utf-8").read()
(ok("Vídeos: lo que instala Remotion (video/node_modules) está fuera de git") if "video/node_modules/" in vg
 else error("video/node_modules/ no está en .gitignore", "Añade la línea video/node_modules/ a .gitignore."))
if shutil.which("node"):
    ok("Vídeos: Node.js instalado (herramientas/video.py puede montar los vídeos)")
else:
    aviso("Vídeos: sin Node.js no se montan los vídeos 9:16 (nodejs.org/es/download). Lo demás funciona igual.")

# 10. Tu clave y tu token: solo para tu usuario y nunca en git
aj = os.path.join(RAIZ, "ajustes", "conexiones.json")
if os.path.exists(aj) and os.name == "posix" and os.stat(aj).st_mode & 0o077:
    os.chmod(aj, 0o600)
    aviso("ajustes/conexiones.json se podía leer desde otros usuarios: ya solo lo lee el tuyo.")
gi = open(os.path.join(RAIZ, ".gitignore"), encoding="utf-8").read().split()
(ok("ajustes/ (tu clave y tu token) está fuera de git") if "ajustes/" in gi else error("ajustes/ no está en .gitignore", "Añade la línea ajustes/ a .gitignore."))

print()
print("Sin errores." if not fallos else f"{fallos} error(es). Arregla lo que dice cada ERROR y vuelve a ejecutarlo.")
sys.exit(1 if fallos else 0)
