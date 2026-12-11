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
  chrome      Google Chrome, Chromium, Edge o Brave instalados: los usa sin ventana. Nada que instalar. Si no hay
              ninguno, el que instala el panel en .herramientas/navegador/ (herramientas/navegador.py).
  ninguno     solo la galería: los PNG se descargan desde ella con «Descargar PNG» (en Chrome).

Seguro con varios clientes: antes de nada valida los datos (validar.py) y, si algo está roto, para y dice qué.
Las piezas se hacen en una carpeta de trabajo dentro del lote y solo se colocan cuando están todas: si el render
falla a mitad, el lote anterior queda como estaba. Cada archivo se escribe con un temporal que luego se renombra.
Un cerrojo impide generar el mismo lote dos veces a la vez. Solo toca la carpeta de su cliente.

Sale con: 0 listo · 1 la revisión encuentra errores · 2 datos rotos · 3 ese lote ya se está generando · 4 otro fallo.
"""
import base64, csv, datetime, glob, hashlib, html, io, json, os, platform, random, re, shutil, struct, subprocess, sys, tempfile, time, traceback, zlib
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
import revisar_lote
import seguro
import validar

LISTO, CON_ERRORES, DATOS_ROTOS, OCUPADO, FALLO = 0, 1, 2, 3, 4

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


def es_variacion(carpeta_lote):
    """Un lote de variaciones (herramientas/variar.py) no es el lote principal de la semana: la demo no lo elige."""
    try:
        return bool(seguro.leer_json(os.path.join(carpeta_lote, "lote.json")).get("variaciones_de"))
    except Exception:
        return False


def carpeta_del_lote(arg, principal=False):
    """clientes/<cliente> → su lote más reciente; clientes/<cliente>/lotes/<fecha> → ese. Siempre dentro de clientes/.
    principal=True: el más reciente que no sea de variaciones (para la demo)."""
    p = os.path.abspath(arg if os.path.exists(arg) else os.path.join(RAIZ, "clientes", arg))
    if not os.path.isdir(p):
        raise seguro.DatosRotos(f"No existe {arg}. Los clientes están en clientes/<nombre> (por ejemplo clientes/nucleo-pilates).")
    if not os.path.exists(os.path.join(p, "lote.json")):
        lotes = sorted(glob.glob(os.path.join(p, "lotes", "*", "lote.json")))
        if principal:
            lotes = [x for x in lotes if not es_variacion(os.path.dirname(x))] or lotes
        if not lotes:
            raise seguro.DatosRotos(f"No encuentro ningún lote en {os.path.relpath(p, RAIZ)}. Primero escribe los ángulos y textos (skill angulos-y-textos).")
        p = os.path.dirname(lotes[-1])
    # El cliente se deduce de la ruta (clientes/<cliente>/lotes/<fecha>): fuera de ahí se mezclarían kit, fotos y lote.
    if os.path.basename(os.path.dirname(p)) != "lotes" or not os.path.isdir(os.path.dirname(os.path.dirname(p))):
        raise seguro.DatosRotos(f"El lote tiene que estar en clientes/<cliente>/lotes/<fecha>/, y está en {p}.")
    return p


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
    tmp = seguro.ruta_temporal(destino)   # el programa escribe el temporal y luego se renombra: nunca una foto a medias
    try:
        if comprimir_jpg(ruta, tmp, lado, calidad):
            os.replace(tmp, destino)
            return destino
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return ruta


def resolver_foto(clave, carpeta_cliente, kit):
    """Una foto del lote se cita por su id del kit («grupo») o por su ruta («fotos/grupo.jpg»). Devuelve (ruta, foco, alt)."""
    f = (kit.get("fotos") or {}).get(clave)
    if f:
        return f["ruta"], f["foco"], f["alt"]
    for ruta in (os.path.join(carpeta_cliente, clave), os.path.join(carpeta_cliente, "fotos", clave)):
        if os.path.isfile(ruta) and seguro.dentro_de(ruta, carpeta_cliente):   # nunca la foto de otro cliente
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
                    tmp = seguro.ruta_temporal(ligera)
                    recortar.guardar(recortar.ajustar(Image.open(ruta)), tmp)
                    os.replace(tmp, ligera)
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
    return seguro.leer_json(p) if os.path.exists(p) else []


UI = [("Geist", os.path.join(PLANT, "fuentes", "geist.woff2")), ("Geist Mono", os.path.join(PLANT, "fuentes", "geistmono.woff2"))]


def datos_galeria(carpeta_lote, demo=False, tiempos=None):
    """Lo que lleva dentro la galería de un lote: solo su lote, su kit y sus fotos (nunca los de otro cliente)."""
    lote = seguro.leer_json(os.path.join(carpeta_lote, "lote.json"))
    carpeta_cliente = os.path.dirname(os.path.dirname(os.path.abspath(carpeta_lote)))
    k = kitmod.cargar(carpeta_cliente)
    rev = None
    pr = os.path.join(carpeta_lote, "revision.json")
    if os.path.exists(pr):
        try:
            rev = seguro.leer_json(pr)
        except seguro.DatosRotos:
            rev = None   # se rehace al revisar
    kit_js = {x: k[x] for x in ("nombre", "nombre_corto", "usuario", "web", "colores", "nombres_colores", "fuentes", "logo", "avatar", "tono", "lema", "ejemplo",
                                "estilo", "estilo_del_kit", "simbolo")}
    fs, focos, alts = fotos(lote, carpeta_cliente, k, *((1080, 72) if demo else (1400, 80)))
    datos = {"lote": lote, "kit": kit_js, "temas": seguro.leer_json(os.path.join(PLANT, "temas.json")),
             "fotos": fs, "focos": focos, "alts": alts, "recortes": recortes(lote, carpeta_cliente), "logo": k["logo"], "revision": rev,
             "csv": hacer_csv(lote, k), "tiempos": tiempos, "demo": demo, "mediciones": mediciones(carpeta_lote),
             "inteligencia": inteligencia(carpeta_cliente), "videos": videos_del_lote(carpeta_lote)}
    return datos, k, lote


def videos_del_lote(carpeta_lote):
    """Los vídeos 9:16 montados para este lote (video.py), para la pestaña «Vídeos» de la galería. None si no hay."""
    salida = os.path.join(carpeta_lote, "video")
    csv_ruta = os.path.join(salida, "textos-de-los-videos.csv")
    if not os.path.exists(csv_ruta):
        return None
    ideas = {}
    pj = os.path.join(carpeta_lote, "videos.json")
    if os.path.exists(pj):
        try:
            ideas = {v.get("id"): v for v in (seguro.leer_json(pj).get("videos") or []) if isinstance(v, dict)}
        except (seguro.DatosRotos, AttributeError):
            ideas = {}
    raiz = os.path.relpath(salida, RAIZ).replace(os.sep, "/")
    items = []
    with open(csv_ruta, encoding="utf-8", newline="") as f:
        for fila in csv.DictReader(f):
            mp4 = fila.get("archivo") or ""
            if not mp4 or not os.path.exists(os.path.join(salida, mp4)):
                continue
            portada = os.path.splitext(mp4)[0] + ".jpg"
            v = ideas.get(fila.get("video"), {})
            items.append({"id": fila.get("video"), "archivo": mp4, "portada": portada if os.path.exists(os.path.join(salida, portada)) else "",
                          "angulo": fila.get("angulo", ""), "texto_principal": fila.get("texto_principal", ""), "titular": fila.get("titular", ""),
                          "descripcion": fila.get("descripcion", ""), "cta": fila.get("cta", ""), "ia": fila.get("hecho_con_ia") == "sí",
                          "referencia": fila.get("referencia", ""), "idea": v.get("idea", ""),
                          "segundos": round(sum(e.get("dura", 0) for e in v.get("escenas") or []) + (v.get("cierre") or {}).get("dura", 0), 1) or None})
    if not items:
        return None
    return {"desde_lote": "video/", "desde_raiz": raiz + "/", "pagina": "videos.html", "items": items}


def inteligencia(carpeta_cliente):
    """Competencia (competencia.py), resultados y propuestas (medir.py) y el último lote de variaciones (variar.py)
    del cliente, si los hay. Solo de este cliente."""
    out = {}
    est = sorted(glob.glob(os.path.join(carpeta_cliente, "competencia", "*", "informe.json")))
    if est:
        out["competencia"] = seguro.leer_json(est[-1])
    ri = os.path.join(carpeta_cliente, "resultados", "informe.json")
    if os.path.exists(ri):
        out["resultados"] = seguro.leer_json(ri)
    for lj in sorted(glob.glob(os.path.join(carpeta_cliente, "lotes", "*", "lote.json")), reverse=True):
        lv = seguro.leer_json(lj)
        if lv.get("variaciones_de"):
            d = os.path.dirname(lj)
            out["variaciones"] = {"lote": os.path.basename(d), "de": lv["variaciones_de"],
                                  "galeria_desde_lote": f"../{os.path.basename(d)}/galeria.html",
                                  "galeria_desde_raiz": os.path.relpath(os.path.join(d, "galeria.html"), RAIZ).replace(os.sep, "/"),
                                  "hecha": os.path.exists(os.path.join(d, "galeria.html")),
                                  "items": [{"id": c["id"], "de": c.get("de"), "variacion": c.get("variacion", ""), "por_que": c.get("por_que", "")}
                                            for c in lv["creativos"]]}
            break
    return out or None


def _html(titulo, caras, datos_js):
    leer = lambda n: open(os.path.join(PLANT, n), encoding="utf-8").read()
    trozos = {
        "__TITULO__": html.escape(titulo),
        "__CSS_FUENTES__": kitmod.font_face_css(caras, UI),
        "__CSS_PIEZAS__": leer("piezas.css"),
        "__CSS_GALERIA__": leer("galeria.css"),
        "__DATOS__": datos_js,
        "__JS_PLANTILLAS__": leer("plantillas.js"),
        "__JS_GALERIA__": leer("galeria.js"),
    }
    return re.sub("|".join(trozos), lambda m: trozos[m.group(0)], leer("galeria.html"))


def _js(datos):
    return json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")


def montar_galeria(carpeta_lote, destino, demo=False, tiempos=None):
    datos, k, lote = datos_galeria(carpeta_lote, demo, tiempos)
    seguro.escribir(destino, _html(f"{k['nombre']} · {lote.get('nombre', 'Lote')}", k["caras"], _js(datos)))
    return lote, k


def es_ejemplo(carpeta_cliente):
    """Un cliente de ejemplo (ficticio) lleva «<!-- Ejemplo» en su cliente.md. Solo esos entran en DEMO.html."""
    p = os.path.join(carpeta_cliente, "cliente.md")
    try:
        return "<!-- ejemplo" in open(p, encoding="utf-8").read().lower()
    except OSError:
        return False


def lotes_para_la_demo(primero):
    """El lote pedido y el último lote generado de cada otro cliente de ejemplo. Los clientes reales nunca entran:
    la demo se enseña y se comparte, y no debe llevar datos de nadie."""
    out = [os.path.abspath(primero)]
    for c in sorted(glob.glob(os.path.join(RAIZ, "clientes", "*"))):
        if not os.path.isdir(c) or not es_ejemplo(c) or os.path.abspath(c) == os.path.dirname(os.path.dirname(out[0])):
            continue
        hechos = [os.path.dirname(p) for p in sorted(glob.glob(os.path.join(c, "lotes", "*", "tiempos.json")))]
        hechos = [h for h in hechos if not es_variacion(h)] or hechos
        if hechos and not validar.validar(c, hechos[-1])[2]:
            out.append(hechos[-1])
    return out


def montar_demo(primero, destino=None):
    """DEMO.html: los lotes de todos los clientes de ejemplo en un solo archivo (doble clic, sin internet), con un
    selector de cliente. Cada cliente sale con sus datos, su kit y sus fotos, como en su propia galería."""
    destino = destino or os.path.join(RAIZ, "DEMO.html")
    paquetes, caras = [], []
    for carpeta in lotes_para_la_demo(primero):
        pt = os.path.join(carpeta, "tiempos.json")
        tiempos = seguro.leer_json(pt) if os.path.exists(pt) else None
        datos, k, lote = datos_galeria(carpeta, demo=True, tiempos=tiempos)
        datos["cliente"] = {"id": os.path.basename(os.path.dirname(os.path.dirname(carpeta))), "nombre": k["nombre"],
                            "lote": lote.get("nombre", ""), "png": (tiempos or {}).get("png") or len(piezas(lote))}
        paquetes.append(datos)
        caras += [c for c in k["caras"] if c not in caras]
    if len(paquetes) == 1:
        js = _js(paquetes[0])
    else:   # se elige el cliente con #<id> en la dirección (el selector de la demo la cambia y recarga)
        js = ("(function () { var T = " + _js(paquetes) + ";\n"
              "  var h = decodeURIComponent((location.hash || '').slice(1)), i = 0;\n"
              "  T.forEach(function (d, j) { if (d.cliente.id === h) i = j; });\n"
              "  window.CLIENTES = T.map(function (d) { return d.cliente; }); window.CLIENTE = i;\n"
              "  return T[i]; })()")
    k0 = paquetes[0]["kit"]
    seguro.escribir(destino, _html(f"{k0['nombre']} · {paquetes[0]['lote'].get('nombre', 'Lote')}", caras, js))
    return [p["cliente"]["id"] for p in paquetes]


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
    # El que instala el panel (herramientas/navegador.py) si el ordenador no tiene ninguno.
    import navegador
    return navegador.instalado()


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
    try:
        with ThreadPoolExecutor(paralelo) as ex:
            list(ex.map(lambda g: [uno(x) for x in g], grupos))
        # Medidas (si el texto cabe), con una pasada que mide todas las piezas.
        t0 = time.time()
        r = subprocess.run(_chrome_args(chrome, os.path.join(tmp, "medir")) + ["--virtual-time-budget=15000", "--dump-dom", url + "?medir=1"],
                           capture_output=True, text=True, timeout=300)
        m = re.search(r'<pre id="medidas"[^>]*>(.*?)</pre>', r.stdout, re.S)
        medidas = json.loads(html.unescape(m.group(1))) if m and m.group(1).strip() else {}
        seguro.escribir_json(os.path.join(salida, "medidas.json"), medidas)
        return time.time() - t0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def huella(carpeta_lote):
    """Resumen de lo que entra en el lote (lote.json, cliente.md y kit): si no cambia, no hace falta volver a generarlo."""
    carpeta_cliente = os.path.dirname(os.path.dirname(os.path.abspath(carpeta_lote)))
    h = hashlib.sha256()
    for p in (os.path.join(carpeta_lote, "lote.json"), os.path.join(carpeta_cliente, "cliente.md"), kitmod.ruta_kit(carpeta_cliente)):
        if p and os.path.exists(p):
            h.update(open(p, "rb").read())
        h.update(b"\0")
    return h.hexdigest()[:16]


def colocar(obra, carpeta):
    """Pone las piezas nuevas en su sitio de golpe: aparta las anteriores, mete las nuevas y, si algo falla a mitad,
    devuelve las anteriores. Así nunca queda un lote con unas piezas viejas y otras nuevas."""
    apartado = tempfile.mkdtemp(prefix=".anterior-", dir=carpeta)
    movidos, puestos = [], []
    try:
        for nombre in list(FORMATOS) + ["medidas.json"]:
            actual = os.path.join(carpeta, nombre)
            if os.path.exists(actual):
                os.replace(actual, os.path.join(apartado, nombre))
                movidos.append(nombre)
        for nombre in list(FORMATOS) + ["medidas.json"]:
            nuevo = os.path.join(obra, nombre)
            if os.path.exists(nuevo):
                os.replace(nuevo, os.path.join(carpeta, nombre))
                puestos.append(nombre)
    except BaseException:
        for nombre in puestos:
            ruta = os.path.join(carpeta, nombre)
            if os.path.isdir(ruta):
                shutil.rmtree(ruta, ignore_errors=True)
            elif os.path.exists(ruta):
                os.remove(ruta)
        for nombre in movidos:
            os.replace(os.path.join(apartado, nombre), os.path.join(carpeta, nombre))
        raise
    finally:
        shutil.rmtree(apartado, ignore_errors=True)


def limpiar_restos(carpeta):
    """Carpetas de trabajo de una generación que se cortó de golpe (se apagó el ordenador): fuera."""
    for resto in glob.glob(os.path.join(carpeta, ".generando-*")) + glob.glob(os.path.join(carpeta, ".anterior-*")):
        shutil.rmtree(resto, ignore_errors=True)
    for resto in glob.glob(os.path.join(carpeta, ".*.tmp")):
        try:
            os.remove(resto)
        except OSError:
            pass


def generar(carpeta, lote, motor, paralelo, demo):
    pasos, T0 = [], time.time()
    t = time.time()
    trabajos = piezas(lote)
    # Revisión rápida antes de gastar tiempo en el render (sin las medidas del render anterior y sin tocar nada).
    pre = revisar_lote.revisar(carpeta, usar_medidas=False, guardar=False)
    if pre["totales"]["errores"]:
        revisar_lote.imprimir(pre)
        print("\nHay errores en el lote: corrígelos en lote.json antes de generar (o pide a Claude «revisa el lote»). "
              "No he tocado nada: el lote anterior sigue como estaba.")
        return CON_ERRORES
    limpiar_restos(carpeta)
    galeria = os.path.join(carpeta, "galeria.html")
    obra = tempfile.mkdtemp(prefix=".generando-", dir=carpeta)   # carpeta de trabajo: las piezas se hacen aquí
    try:
        galeria_obra = os.path.join(obra, "galeria.html")
        montar_galeria(carpeta, galeria_obra)
        pasos.append(["Leer kit y lote, montar la galería", time.time() - t])

        if motor == "auto":
            motor = "playwright" if hay_playwright() else ("chrome" if buscar_chrome() else "ninguno")
        nombres = {"playwright": "Playwright", "chrome": "Chrome sin ventana", "ninguno": "sin render"}
        print(f"Lote {os.path.relpath(carpeta, RAIZ)} · {len(lote['creativos'])} conceptos · {len(trabajos)} PNG · motor: {nombres.get(motor, motor)}")

        t = time.time()
        if motor == "playwright":
            tj = os.path.join(obra, ".trabajos.json")
            seguro.escribir_json(tj, trabajos)
            r = subprocess.run(["node", os.path.join(RAIZ, "herramientas", "render.cjs"), galeria_obra, tj, obra, str(paralelo)], cwd=RAIZ)
            if r.returncode:
                raise RuntimeError("el render con Playwright ha fallado (prueba con: --motor chrome)")
            pasos.append([f"Render de {len(trabajos)} PNG y medidas", time.time() - t])
        elif motor == "chrome":
            chrome = buscar_chrome()
            if not chrome:
                raise RuntimeError("no encuentro Chrome, Chromium, Edge ni Brave (abre galeria.html y usa «Descargar PNG»)")
            tm = render_chrome(chrome, galeria_obra, trabajos, obra, paralelo)
            pasos.append([f"Render de {len(trabajos)} PNG", time.time() - t - tm])
            pasos.append(["Medir que todo el texto cabe", tm])
        else:
            print("Sin motor de render: abre galeria.html en Chrome y pulsa «Descargar PNG».")
        if motor != "ninguno":
            hechos = len(glob.glob(os.path.join(obra, "*", "*.png")))
            if hechos != len(trabajos):
                raise RuntimeError(f"el render ha hecho {hechos} de {len(trabajos)} PNG")
        colocar(obra, carpeta)   # todas las piezas nuevas a la vez (con motor «ninguno», quita las viejas, que ya no valen)
    finally:
        shutil.rmtree(obra, ignore_errors=True)

    t = time.time()
    seguro.escribir(os.path.join(carpeta, "textos-del-anuncio.csv"), "\ufeff" + hacer_csv(lote, None))
    res = revisar_lote.revisar(carpeta)
    pasos.append(["CSV para Meta y revisión automática", time.time() - t])

    total = time.time() - T0
    hechos = len(glob.glob(os.path.join(carpeta, "*", "*.png")))
    maquina = f"{platform.system().replace('Darwin', 'macOS')} · {os.cpu_count()} núcleos"
    tiempos = {"pasos": [[p, round(s, 2)] for p, s in pasos], "total": round(total, 2), "motor": motor, "motor_nombre": nombres.get(motor, motor),
               "png": hechos, "maquina": maquina, "fecha": datetime.datetime.now().isoformat(timespec="seconds"), "huella": huella(carpeta)}
    montar_galeria(carpeta, galeria, tiempos=tiempos)   # la galería final ya lleva la revisión y los tiempos
    seguro.escribir_json(os.path.join(carpeta, "tiempos.json"), tiempos)   # el último: si está, el lote está completo
    if demo:
        en_demo = montar_demo(carpeta)

    print()
    for p, s in pasos:
        print(f"  {s:6.1f} s  {p}")
    print(f"  {total:6.1f} s  Total ({hechos} PNG, {maquina})")
    print()
    revisar_lote.imprimir(res)
    print(f"\nListo: {os.path.relpath(galeria, RAIZ)}" + (f" y DEMO.html ({len(en_demo)} clientes de ejemplo: {', '.join(en_demo)})" if demo else ""))
    return CON_ERRORES if res["totales"]["errores"] else LISTO


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    motor, paralelo = "auto", 4
    # Solo las pruebas (pruebas/prueba_panel.py) eligen el motor sin argumento, y solo con FABRICA_PRUEBAS=1.
    if os.environ.get("FABRICA_PRUEBAS") == "1" and os.environ.get("FABRICA_MOTOR"):
        motor = os.environ["FABRICA_MOTOR"]
    demo = "--demo" in args
    try:
        if "--motor" in args:
            motor = args[args.index("--motor") + 1]
            if motor not in ("auto", "playwright", "chrome", "ninguno"):
                raise ValueError(f"--motor tiene que ser auto, playwright, chrome o ninguno (no «{motor}»).")
        if "--paralelo" in args:
            paralelo = int(args[args.index("--paralelo") + 1])
            if not 1 <= paralelo <= 32:
                raise ValueError
    except IndexError:
        print("Falta el valor después de --motor o --paralelo.")
        return DATOS_ROTOS
    except ValueError as e:
        print(str(e) or "--paralelo tiene que ser un número entre 1 y 32.")
        return DATOS_ROTOS
    try:
        carpeta = carpeta_del_lote(args[0], principal=demo)
    except seguro.DatosRotos as e:
        print(e)
        return DATOS_ROTOS
    carpeta_cliente = os.path.dirname(os.path.dirname(carpeta))
    nombre = os.path.basename(carpeta_cliente)
    _, lote, errores = validar.validar(carpeta_cliente, carpeta)
    if errores:
        print(f"No genero el lote de {nombre}: hay datos que no se pueden usar.")
        for e in errores:
            print(f"  - {e}")
        print("No he tocado nada (ni este lote ni los de otros clientes). Corrígelo y vuelve a lanzarlo.")
        return DATOS_ROTOS
    try:
        with seguro.Cerrojo(carpeta):
            return generar(carpeta, lote, motor, paralelo, demo)
    except seguro.Ocupado as e:
        print(e)
        return OCUPADO
    except seguro.DatosRotos as e:
        print(f"No genero el lote de {nombre}: {e}")
        return DATOS_ROTOS
    except KeyboardInterrupt:
        print(f"\nParado. El lote de {nombre} sigue como estaba antes.")
        return FALLO
    except Exception as e:
        print(f"Algo ha fallado al generar el lote de {nombre}: {e}. El lote anterior sigue como estaba.")
        print("".join(traceback.format_exception(type(e), e, e.__traceback__)[-3:]), file=sys.stderr)
        return FALLO


if __name__ == "__main__":
    sys.exit(main())
