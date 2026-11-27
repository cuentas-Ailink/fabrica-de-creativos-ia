#!/usr/bin/env python3
"""Genera un lote completo: galería, PNG ordenados por formato, textos-del-anuncio.csv y revisión.

Uso:
    python3 herramientas/generar_lote.py clientes/nucleo-pilates                 → el lote más reciente
    python3 herramientas/generar_lote.py clientes/nucleo-pilates/lotes/2026-11-30
Opciones:
    --motor auto|playwright|chrome|ninguno   cómo se hacen los PNG (auto: el primero que haya)
    --demo                                    además escribe DEMO.html en la raíz
    --paralelo N                              piezas a la vez (por defecto 4)

Motores para los PNG, de más rápido a más sencillo:
  playwright  si Node y Playwright ya están instalados (la nube de Claude los trae).
  chrome      Google Chrome, Chromium, Edge o Brave instalados: los usa sin ventana. Nada que instalar.
  ninguno     solo la galería: los PNG se descargan desde ella con «Descargar PNG» (en Chrome).
"""
import base64, csv, datetime, glob, html, io, json, os, platform, random, re, shutil, struct, subprocess, sys, tempfile, time, zlib
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
import revisar_lote

RAIZ = kitmod.RAIZ
PLANT = os.path.join(RAIZ, "plantillas")
FORMATOS = {"cuadrado": (1080, 1080), "vertical": (1080, 1350), "historia": (1080, 1920), "carrusel": (1080, 1080)}
CHROMES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]


def carpeta_del_lote(arg):
    p = os.path.abspath(arg if os.path.exists(arg) else os.path.join(RAIZ, "clientes", arg))
    if os.path.exists(os.path.join(p, "lote.json")):
        return p
    lotes = sorted(glob.glob(os.path.join(p, "lotes", "*", "lote.json")))
    if not lotes:
        sys.exit(f"No encuentro ningún lote en {p}. Primero escribe los ángulos y textos (skill angulos-y-textos).")
    return os.path.dirname(lotes[-1])


def piezas(lote):
    out = []
    for c in lote.get("creativos", []):
        for f in c.get("formatos", []):
            n = len((c.get("imagen") or {}).get("laminas", [])) if f == "carrusel" else 1
            for l in range(n):
                w, h = FORMATOS[f]
                out.append({"id": c["id"], "formato": f, "lamina": l, "w": w, "h": h,
                            "archivo": f"{f}/{c['id']}_{c['angulo']}" + (f"_{l + 1}" if n > 1 else "") + ".png"})
    return out


def comprimir_jpg(origen, destino, lado, calidad):
    """Copia reducida en JPG (sips en Mac, ImageMagick o ffmpeg). Devuelve True si la ha hecho."""
    pruebas = []
    if shutil.which("sips"):
        pruebas.append(["sips", "-s", "format", "jpeg", "-Z", str(lado), "-s", "formatOptions", str(calidad), origen, "--out", destino])
    for im in ("magick", "convert"):
        if shutil.which(im):
            pruebas.append([im, origen, "-resize", f"{lado}x{lado}>", "-strip", "-quality", str(calidad), destino])
    if shutil.which("ffmpeg"):
        q = max(2, min(12, round((100 - calidad) / 6)))
        pruebas.append(["ffmpeg", "-y", "-loglevel", "error", "-i", origen, "-vf",
                        f"scale='if(gt(iw,ih),min({lado},iw),-2)':'if(gt(iw,ih),-2,min({lado},ih))'", "-q:v", str(q), destino])
    for cmd in pruebas:
        try:
            if subprocess.run(cmd, capture_output=True, timeout=60).returncode == 0 and os.path.exists(destino):
                return True
        except Exception:
            pass
    return False


def foto_ligera(ruta, lado=1400, calidad=80):
    """Copia reducida de la foto para la galería (fotos/.ligeras/, no se sube al repositorio). Sin herramienta, la original."""
    if os.path.splitext(ruta)[1].lower() not in (".jpg", ".jpeg", ".png", ".webp"):
        return ruta
    carpeta = os.path.join(os.path.dirname(ruta), ".ligeras")
    destino = os.path.join(carpeta, f"{lado}-{os.path.splitext(os.path.basename(ruta))[0]}.jpg")
    if os.path.exists(destino) and os.path.getmtime(destino) >= os.path.getmtime(ruta):
        return destino
    os.makedirs(carpeta, exist_ok=True)
    return destino if comprimir_jpg(ruta, destino, lado, calidad) else ruta


def resolver_foto(clave, carpeta_cliente, kit):
    """Una foto del lote se cita por su id del kit («grupo») o por su ruta («fotos/grupo.jpg»). Devuelve (ruta, foco, alt)."""
    f = (kit.get("fotos") or {}).get(clave)
    if f:
        return f["ruta"], f["foco"], f["alt"]
    for ruta in (os.path.join(carpeta_cliente, clave), os.path.join(carpeta_cliente, "fotos", clave)):
        if os.path.isfile(ruta):
            return ruta, [0.5, 0.5], ""
    return None, None, None


def claves_de_fotos(lote):
    out = []
    for c in lote.get("creativos", []):
        for x in [c, c.get("imagen") or {}] + list((c.get("imagen") or {}).get("laminas") or []):
            if isinstance(x, dict) and x.get("foto") and x["foto"] not in out:
                out.append(x["foto"])
    return out


def fotos(lote, carpeta_cliente, kit, lado=1400, calidad=80):
    datos, focos, alts = {}, {}, {}
    tipos = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
    for clave in claves_de_fotos(lote):
        ruta, foco, alt = resolver_foto(clave, carpeta_cliente, kit)
        if not ruta:
            print(f"  aviso: el lote pide la foto «{clave}», que no está en el kit ni en {os.path.relpath(carpeta_cliente, RAIZ)}/fotos. Sale el campo de color de la marca.")
            continue
        ligera = foto_ligera(ruta, lado, calidad)
        ext = os.path.splitext(ligera)[1].lower()
        datos[clave] = f"data:{tipos.get(ext, 'image/jpeg')};base64," + base64.b64encode(open(ligera, "rb").read()).decode()
        focos[clave], alts[clave] = foco, alt
    return datos, focos, alts


def claves_de_recortes(lote):
    out = []
    for c in lote.get("creativos", []):
        for x in [c, c.get("imagen") or {}] + list((c.get("imagen") or {}).get("laminas") or []):
            if isinstance(x, dict) and x.get("recorte") and x["recorte"] not in out:
                out.append(x["recorte"])
    return out


def ruta_recorte(carpeta_cliente, clave):
    """El recorte que ya hay en fotos/recortes/ (el de recortar.py en WebP o el PNG bajado de Photoroom o Canva).
    Si hay los dos, el más reciente: el que se ha repasado a mano gana. Nunca se vuelve a recortar aquí."""
    base = os.path.join(carpeta_cliente, "fotos", "recortes", clave)
    hay = [base + e for e in (".webp", ".png") if os.path.isfile(base + e)]
    return max(hay, key=os.path.getmtime) if hay else None


def recortes(lote, carpeta_cliente):
    """Recortes con transparencia (lenguajes D y E), incrustados tal cual: sin pasar a JPG, que perdería el fondo transparente."""
    datos = {}
    for clave in claves_de_recortes(lote):
        ruta = ruta_recorte(carpeta_cliente, clave)
        if not ruta:
            print(f"  aviso: el lote pide el recorte «{clave}», que no está en {os.path.relpath(carpeta_cliente, RAIZ)}/fotos/recortes/. "
                  f"Hazlo con herramientas/recortar.py o a mano (Photoroom, Canva) y guárdalo como {clave}.png.")
            continue
        if ruta.endswith(".png") and os.path.getsize(ruta) > 900_000:   # un PNG de Photoroom pesa mucho: copia en WebP
            ligera = os.path.join(os.path.dirname(ruta), ".ligeras", clave + ".webp")
            try:
                if not (os.path.exists(ligera) and os.path.getmtime(ligera) >= os.path.getmtime(ruta)):
                    from PIL import Image
                    import recortar
                    os.makedirs(os.path.dirname(ligera), exist_ok=True)
                    recortar.guardar(recortar.ajustar(Image.open(ruta)), ligera)
                ruta = ligera
            except Exception:
                pass
        tipo = "image/webp" if ruta.endswith(".webp") else "image/png"
        datos[clave] = f"data:{tipo};base64," + base64.b64encode(open(ruta, "rb").read()).decode()
    return datos


def utm(url, lote, c):
    if not url:
        return ""
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}utm_source=meta&utm_medium=paid_social&utm_campaign=lote-{lote.get('fecha', '')}&utm_content={c['id']}-{c['angulo']}"


def hacer_csv(lote, kit):
    """Una fila por anuncio. Columnas con los nombres de la importación masiva de Meta Ads Manager."""
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["Ad Name", "Title", "Body", "Link Description", "Call to Action", "Link",
                "Image 1:1", "Image 4:5", "Image 9:16", "Carousel Images", "Angle", "Notes"])
    ps = piezas(lote)
    for c in lote.get("creativos", []):
        an = c.get("anuncio") or {}
        de = lambda f: next((p["archivo"] for p in ps if p["id"] == c["id"] and p["formato"] == f), "")
        car = "; ".join(p["archivo"] for p in ps if p["id"] == c["id"] and p["formato"] == "carrusel")
        nombre = f"{lote.get('fecha', '')} · {c['id']} · {c['angulo']} · {an.get('titular', '')}"[:100]
        w.writerow([nombre, an.get("titular", ""), an.get("texto_principal", ""), an.get("descripcion", ""),
                    revisar_lote.CTAS.get(an.get("cta"), an.get("cta", "")), utm(lote.get("url", ""), lote, c),
                    de("cuadrado"), de("vertical"), de("historia"), car, c["angulo"],
                    "Contenido de ejemplo" if c.get("ejemplo") else ""])
    return buf.getvalue()


def mediciones(carpeta_lote):
    """Tiempos medidos con otros motores (los apunta Claude al probar el lote: [[«qué», segundos], …])."""
    p = os.path.join(carpeta_lote, "mediciones.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []


def montar_galeria(carpeta_lote, destino, demo=False, tiempos=None):
    lote = json.load(open(os.path.join(carpeta_lote, "lote.json"), encoding="utf-8"))
    carpeta_cliente = os.path.dirname(os.path.dirname(carpeta_lote))
    k = kitmod.cargar(carpeta_cliente)
    rev = None
    pr = os.path.join(carpeta_lote, "revision.json")
    if os.path.exists(pr):
        rev = json.load(open(pr, encoding="utf-8"))
    ui = [("Geist", os.path.join(PLANT, "fuentes", "geist.woff2")), ("Geist Mono", os.path.join(PLANT, "fuentes", "geistmono.woff2"))]
    kit_js = {x: k[x] for x in ("nombre", "nombre_corto", "usuario", "web", "colores", "nombres_colores", "fuentes", "logo", "avatar", "tono", "lema", "ejemplo",
                                "estilo", "estilo_del_kit", "simbolo")}
    fs, focos, alts = fotos(lote, carpeta_cliente, k, *((1080, 72) if demo else (1400, 80)))
    datos = {"lote": lote, "kit": kit_js, "temas": json.load(open(os.path.join(PLANT, "temas.json"), encoding="utf-8")),
             "fotos": fs, "focos": focos, "alts": alts, "recortes": recortes(lote, carpeta_cliente), "logo": k["logo"], "revision": rev,
             "csv": hacer_csv(lote, k), "tiempos": tiempos, "demo": demo, "mediciones": mediciones(carpeta_lote)}
    leer = lambda n: open(os.path.join(PLANT, n), encoding="utf-8").read()
    trozos = {
        "__TITULO__": html.escape(f"{k['nombre']} · {lote.get('nombre', 'Lote')}"),
        "__CSS_FUENTES__": kitmod.font_face_css(k["caras"], ui),
        "__CSS_PIEZAS__": leer("piezas.css"),
        "__CSS_GALERIA__": leer("galeria.css"),
        "__DATOS__": json.dumps(datos, ensure_ascii=False).replace("</", "<\\/"),
        "__JS_PLANTILLAS__": leer("plantillas.js"),
        "__JS_GALERIA__": leer("galeria.js"),
    }
    plantilla = leer("galeria.html")
    salida = re.sub("|".join(trozos), lambda m: trozos[m.group(0)], plantilla)
    open(destino, "w", encoding="utf-8").write(salida)
    return lote, k


def hay_playwright():
    if not shutil.which("node"):
        return False
    r = subprocess.run(["node", "-e", "require('playwright')"], cwd=RAIZ, capture_output=True)
    return r.returncode == 0


def buscar_chrome():
    for c in CHROMES:
        if os.path.isabs(c) and os.path.exists(c):
            return c
        if not os.path.isabs(c) and shutil.which(c):
            return shutil.which(c)
    return None


def _chrome_args(chrome, perfil):
    a = [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", "--no-first-run",
         "--no-default-browser-check", "--disable-extensions", "--allow-file-access-from-files", f"--user-data-dir={perfil}"]
    if platform.system() == "Linux" and hasattr(os, "geteuid") and os.geteuid() == 0:
        a.append("--no-sandbox")
    return a


def render_chrome(chrome, galeria, trabajos, salida, paralelo):
    url = "file://" + quote(os.path.abspath(galeria))
    tmp = tempfile.mkdtemp(prefix="fabrica-")
    def uno(i_t):
        i, t = i_t
        destino = os.path.join(salida, t["archivo"])
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        perfil = os.path.join(tmp, f"p{i % paralelo}")
        args = _chrome_args(chrome, perfil) + [f"--window-size={t['w']},{t['h']}", f"--screenshot={destino}", "--virtual-time-budget=4000",
                                               f"{url}?solo={t['id']}&f={t['formato']}&l={t['lamina']}"]
        r = subprocess.run(args, capture_output=True, text=True, timeout=120)
        if not os.path.exists(destino):
            raise RuntimeError(f"Chrome no hizo {t['archivo']}: {r.stderr[-400:]}")
    # Cada hilo usa su propio perfil de Chrome; el reparto por i % paralelo evita que dos compartan perfil a la vez.
    grupos = [[(i, t) for i, t in enumerate(trabajos) if i % paralelo == g] for g in range(paralelo)]
    with ThreadPoolExecutor(paralelo) as ex:
        list(ex.map(lambda g: [uno(x) for x in g], grupos))
    # Medidas (si el texto cabe), con una pasada que mide todas las piezas.
    t0 = time.time()
    r = subprocess.run(_chrome_args(chrome, os.path.join(tmp, "medir")) + ["--virtual-time-budget=15000", "--dump-dom", url + "?medir=1"],
                       capture_output=True, text=True, timeout=300)
    m = re.search(r'<pre id="medidas"[^>]*>(.*?)</pre>', r.stdout, re.S)
    medidas = json.loads(html.unescape(m.group(1))) if m and m.group(1).strip() else {}
    json.dump(medidas, open(os.path.join(salida, "medidas.json"), "w"), indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    return time.time() - t0


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    motor = "auto"
    demo = "--demo" in args
    paralelo = 4
    if "--motor" in args:
        motor = args[args.index("--motor") + 1]
    if "--paralelo" in args:
        paralelo = int(args[args.index("--paralelo") + 1])
    carpeta = carpeta_del_lote(args[0])
    pasos, T0 = [], time.time()

    t = time.time()
    lote = json.load(open(os.path.join(carpeta, "lote.json"), encoding="utf-8"))
    trabajos = piezas(lote)
    for f in FORMATOS:   # limpia los PNG de una pasada anterior
        shutil.rmtree(os.path.join(carpeta, f), ignore_errors=True)
    for viejo in ("medidas.json", "revision.json"):
        if os.path.exists(os.path.join(carpeta, viejo)):
            os.remove(os.path.join(carpeta, viejo))
    pre = revisar_lote.revisar(carpeta)   # revisión rápida antes de gastar tiempo en el render
    if pre["totales"]["errores"]:
        revisar_lote.imprimir(pre)
        print("\nHay errores en el lote: corrígelos en lote.json antes de generar (o pide a Claude «revisa el lote»).")
        return 1
    galeria = os.path.join(carpeta, "galeria.html")
    montar_galeria(carpeta, galeria)
    pasos.append(["Leer kit y lote, montar la galería", time.time() - t])

    if motor == "auto":
        motor = "playwright" if hay_playwright() else ("chrome" if buscar_chrome() else "ninguno")
    nombres = {"playwright": "Playwright", "chrome": "Chrome sin ventana", "ninguno": "sin render"}
    print(f"Lote {os.path.relpath(carpeta, RAIZ)} · {len(lote['creativos'])} conceptos · {len(trabajos)} PNG · motor: {nombres.get(motor, motor)}")

    t = time.time()
    if motor == "playwright":
        tj = os.path.join(carpeta, ".trabajos.json")
        json.dump(trabajos, open(tj, "w"))
        r = subprocess.run(["node", os.path.join(RAIZ, "herramientas", "render.cjs"), galeria, tj, carpeta, str(paralelo)], cwd=RAIZ)
        os.remove(tj)
        if r.returncode:
            print("El render con Playwright ha fallado. Prueba con: --motor chrome")
            return 1
        pasos.append([f"Render de {len(trabajos)} PNG y medidas", time.time() - t])
    elif motor == "chrome":
        chrome = buscar_chrome()
        if not chrome:
            print("No encuentro Chrome, Chromium, Edge ni Brave. Abre galeria.html y usa «Descargar PNG».")
            return 1
        tm = render_chrome(chrome, galeria, trabajos, carpeta, paralelo)
        pasos.append([f"Render de {len(trabajos)} PNG", time.time() - t - tm])
        pasos.append(["Medir que todo el texto cabe", tm])
    else:
        print("Sin motor de render: abre galeria.html en Chrome y pulsa «Descargar PNG».")

    t = time.time()
    open(os.path.join(carpeta, "textos-del-anuncio.csv"), "w", encoding="utf-8-sig").write(hacer_csv(lote, None))
    res = revisar_lote.revisar(carpeta)
    pasos.append(["CSV para Meta y revisión automática", time.time() - t])

    total = time.time() - T0
    hechos = len(glob.glob(os.path.join(carpeta, "*", "*.png")))
    maquina = f"{platform.system().replace('Darwin', 'macOS')} · {os.cpu_count()} núcleos"
    tiempos = {"pasos": [[p, round(s, 2)] for p, s in pasos], "total": round(total, 2), "motor": motor, "motor_nombre": nombres.get(motor, motor),
               "png": hechos, "maquina": maquina, "fecha": datetime.datetime.now().isoformat(timespec="seconds")}
    json.dump(tiempos, open(os.path.join(carpeta, "tiempos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    montar_galeria(carpeta, galeria, tiempos=tiempos)   # la galería final ya lleva la revisión y los tiempos
    if demo:
        montar_galeria(carpeta, os.path.join(RAIZ, "DEMO.html"), demo=True, tiempos=tiempos)

    print()
    for p, s in pasos:
        print(f"  {s:6.1f} s  {p}")
    print(f"  {total:6.1f} s  Total ({hechos} PNG, {maquina})")
    print()
    revisar_lote.imprimir(res)
    print(f"\nListo: {os.path.relpath(galeria, RAIZ)}" + (" y DEMO.html" if demo else ""))
    return 1 if res["totales"]["errores"] else 0


if __name__ == "__main__":
    sys.exit(main())
