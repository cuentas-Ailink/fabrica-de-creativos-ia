#!/usr/bin/env python3
"""El panel de la fábrica: la puesta en marcha paso a paso y el día a día, en el navegador, sin abrir ningún archivo.

Uso:
    python3 herramientas/panel.py                 → abre el panel en el navegador (http://127.0.0.1:8300)
    python3 herramientas/panel.py --sin-abrir     → arranca sin abrir el navegador
    python3 herramientas/panel.py --comprobar     → solo mira que todo carga en este ordenador (lo usa instalar.sh)
    FABRICA_PUERTO=8400 python3 herramientas/panel.py

Lo normal es abrirlo con doble clic en «Abrir fábrica» (lo crea instalar.sh). Para pararlo, Ctrl+C en su ventana.

Qué hace: comprueba el ordenador e instala lo que falta (el navegador que hace los PNG y, si se quiere, el recortador),
guarda la clave de Claude y el token de Meta (opcionales, en ajustes/conexiones.json, solo para tu usuario), da de alta
clientes con su marca y sus fotos, escribe y genera lotes y baja los resultados de Meta. Nunca publica nada en Meta.

Seguridad: solo escucha en este ordenador (127.0.0.1), comprueba el Host de cada petición y las peticiones que cambian
algo necesitan una cabecera propia del panel (una web de fuera no puede mandarlas). Nunca devuelve la clave ni el token.
Solo usa la librería estándar de Python.
"""
import base64, glob, http.server, json, mimetypes, os, platform, re, shutil, socket, subprocess, sys, threading, time, urllib.parse, urllib.request, uuid, webbrowser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conexiones
import kit as kitmod
import leer_marca
import meta as metamod
import navegador
import nuevo_cliente
import seguro
import validar

RAIZ = kitmod.RAIZ
PANEL = os.path.join(RAIZ, "panel")
CLIENTES = os.path.join(RAIZ, "clientes")
PUERTO = int(os.environ.get("FABRICA_PUERTO", "8300"))
MAX_CUERPO = 60 * 1024 * 1024
PY = sys.executable or "python3"

# Letras de Google Fonts (libres) que se ofrecen al dar de alta un cliente: titulares + texto.
LETRAS = {
    "barlow": ("Barlow Condensed", "Barlow", "Condensada y directa (talleres, obras, deporte)"),
    "plex": ("IBM Plex Sans Condensed", "IBM Plex Sans", "Seria y ordenada (gestorías, despachos, clínicas)"),
    "schibsted": ("Schibsted Grotesk", "Schibsted Grotesk", "Cercana y moderna (peluquerías, tiendas, estudios)"),
    "archivo": ("Archivo Black", "Archivo", "Gruesa y con presencia (restaurantes, comercios)"),
    "bungee": ("Bungee", "Archivo", "Gamberra, de rótulo (hamburgueserías, bares, ocio)"),
    "bricolage": ("Bricolage Grotesque", "Inter", "Con carácter y fácil de leer (academias, servicios)"),
}
# Carácter de las piezas: el «estilo» del kit (kit-de-marca/2).
CARACTERES = {
    "contundente": {"titulares": {"peso": 800, "interlineado": 0.9, "espaciado_em": -0.005, "mayusculas": True},
                    "etiquetas": {"peso": 700, "espaciado_em": 0.06, "mayusculas": True}, "alineacion": "izquierda", "esquinas": 0,
                    "boton": "bloque", "grafismo": "bandas", "fotos": "a-sangre", "filete": 3, "fondo_destacado": "texto"},
    "cercano": {"titulares": {"peso": 800, "interlineado": 0.92, "espaciado_em": -0.035, "mayusculas": False},
                "etiquetas": {"peso": 600, "espaciado_em": 0.02, "mayusculas": False}, "alineacion": "izquierda", "esquinas": 0,
                "boton": "pildora", "grafismo": "ninguno", "fotos": "a-sangre", "filete": 2, "fondo_destacado": "primario"},
    "sobrio": {"titulares": {"peso": 700, "interlineado": 0.95, "espaciado_em": -0.02, "mayusculas": False},
               "etiquetas": {"peso": 600, "espaciado_em": 0.04, "mayusculas": True}, "alineacion": "izquierda", "esquinas": 0,
               "boton": "bloque", "grafismo": "reticula", "fotos": "a-sangre", "filete": 2, "fondo_destacado": "texto"},
}
PERFILES = {os.path.splitext(os.path.basename(p))[0]: p for p in glob.glob(os.path.join(RAIZ, "perfiles", "*.md"))}


# ─── Tareas largas (descargas, lotes): corren aparte y el panel pregunta cómo van ──────────────────

TAREAS = {}
CANDADO = threading.Lock()


def tarea(nombre, funcion):
    tid = uuid.uuid4().hex[:12]
    t = {"id": tid, "nombre": nombre, "estado": "en-marcha", "lineas": [], "resultado": None, "inicio": time.time()}
    with CANDADO:
        TAREAS[tid] = t
        # Solo se guardan las 30 últimas.
        for viejo in sorted(TAREAS, key=lambda k: TAREAS[k]["inicio"])[:-30]:
            TAREAS.pop(viejo, None)

    def decir(texto):
        with CANDADO:
            t["lineas"].append(str(texto))
            del t["lineas"][:-200]

    def correr():
        try:
            t["resultado"] = funcion(decir)
            t["estado"] = "hecho"
        except Exception as e:   # el mensaje ya está en español
            decir(str(e))
            t["estado"] = "error"
            t["resultado"] = {"error": str(e)}
    threading.Thread(target=correr, daemon=True).start()
    return tid


def programa(args, decir, ok=(0,)):
    """Ejecuta un programa de la fábrica y pasa su salida, línea a línea, a la tarea."""
    p = subprocess.Popen([PY] + args, cwd=RAIZ, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
                         env=dict(os.environ, PYTHONUNBUFFERED="1"))
    for linea in p.stdout:
        linea = re.sub(r"\x1b\[[0-9;]*m", "", linea.rstrip())
        if linea:
            decir(linea)
    p.wait()
    if p.returncode not in ok:
        raise RuntimeError(f"No ha salido bien (código {p.returncode}). Lo de arriba dice por qué.")
    return {"codigo": p.returncode}


# ─── El ordenador ───────────────────────────────────────────────────────────────────────────────────

_INTERNET = {"cuando": 0, "ok": None}


def hay_internet():
    if time.time() - _INTERNET["cuando"] < 60 and _INTERNET["ok"] is not None:
        return _INTERNET["ok"]
    try:
        urllib.request.urlopen(urllib.request.Request("https://fonts.googleapis.com/css2?family=Inter", method="HEAD"), timeout=6)
        ok = True
    except Exception:
        ok = False
    _INTERNET.update(cuando=time.time(), ok=ok)
    return ok


def node_version():
    """(mayor, texto) de Node.js, o (0, "") si no está."""
    if not shutil.which("node"):
        return 0, ""
    try:
        r = subprocess.run(["node", "-v"], capture_output=True, text=True, timeout=10)
        t = r.stdout.strip()
        return int(t.lstrip("v").split(".")[0]), t
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0, ""


def hay_remotion():
    return os.path.isfile(os.path.join(RAIZ, "video", "node_modules", "remotion", "package.json"))


def instalar_remotion(decir):
    """npm ci en video/ y el navegador de Remotion: lo que hace falta para montar los vídeos 9:16."""
    mayor, _ = node_version()
    if mayor < 18 or not shutil.which("npm"):
        raise RuntimeError("Primero instala Node.js (18 o superior) desde nodejs.org/es/download y vuelve a pulsar «Instalar».")
    carpeta = os.path.join(RAIZ, "video")
    orden = ["npm", "ci", "--no-audit", "--no-fund"] if os.path.exists(os.path.join(carpeta, "package-lock.json")) else ["npm", "install", "--no-audit", "--no-fund"]
    for paso, que in ((orden, "Instalando Remotion (unos minutos, solo la primera vez)…"),
                      (["npx", "--no-install", "remotion", "browser", "ensure"], "Bajando el navegador con el que Remotion monta los vídeos…")):
        decir(que)
        p = subprocess.Popen(paso, cwd=carpeta, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        for linea in p.stdout:
            linea = re.sub(r"\x1b\[[0-9;]*m", "", linea.rstrip())
            if linea:
                decir(linea[:300])
        if p.wait():
            raise RuntimeError("No se ha podido instalar. Lo de arriba dice por qué; con internet, vuelve a probar.")
    decir("Listo: ya se pueden montar vídeos 9:16.")
    return {"ok": True}


def hay_recortador():
    r = subprocess.run([PY, "-c", "import rembg"], capture_output=True)
    return r.returncode == 0


def ordenador():
    from generar_lote import buscar_chrome, hay_playwright
    chrome = buscar_chrome()
    propio = navegador.instalado()
    if hay_playwright():
        nav = {"ok": True, "texto": "Playwright (el más rápido)"}
    elif chrome and chrome != propio:
        nav = {"ok": True, "texto": os.path.basename(chrome).replace(".exe", "")}
    elif propio:
        nav = {"ok": True, "texto": "Chrome sin ventanas (instalado por la fábrica)"}
    else:
        nav = {"ok": False, "texto": "No hay Chrome, Edge ni Brave"}
    v = sys.version_info
    return {
        "python": {"ok": v >= (3, 9), "texto": f"Python {v.major}.{v.minor}.{v.micro}"},
        "navegador": nav,
        "internet": {"ok": hay_internet(), "texto": "Conexión con Google Fonts (las letras de cada marca)"},
        "recortador": {"ok": hay_recortador(), "texto": "Recortador de fotos (opcional)"},
        "videos": {"ok": node_version()[0] >= 18 and hay_remotion(), "node": node_version()[1], "remotion": hay_remotion()},
        "sistema": platform.system(),
    }


# ─── Clientes ───────────────────────────────────────────────────────────────────────────────────────

def _leer(p):
    try:
        with open(p, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return ""


def es_ejemplo(carpeta):
    return "<!-- ejemplo" in _leer(os.path.join(carpeta, "cliente.md")).lower()


def oferta_de(texto):
    m = re.search(r"## La oferta de este lote\s*\n(.*?)(?=\n## |\Z)", texto, re.S)
    return m.group(1).strip() if m else ""


def info_cliente(carpeta):
    nombre = os.path.basename(carpeta)
    ficha = _leer(os.path.join(carpeta, "cliente.md"))
    k, errores = validar.validar_cliente(carpeta)
    titulo = re.search(r"^# Cliente · (.+)$", ficha, re.M)
    lotes = []
    for p in sorted(glob.glob(os.path.join(carpeta, "lotes", "*", "lote.json")))[-6:]:
        d = os.path.dirname(p)
        rv = {}
        if os.path.exists(os.path.join(d, "revision.json")):
            try:
                rv = seguro.leer_json(os.path.join(d, "revision.json")).get("totales", {})
            except Exception:
                rv = {}
        png = len(glob.glob(os.path.join(d, "*", "*.png")))
        api = {}
        if os.path.exists(os.path.join(d, "escrito-con-api.json")):
            try:
                api = seguro.leer_json(os.path.join(d, "escrito-con-api.json"))
            except Exception:
                api = {}
        lotes.append({"fecha": os.path.basename(d), "png": png, "errores": rv.get("errores"), "avisos": rv.get("avisos"),
                      "creativos": rv.get("creativos"), "galeria": f"/ver/clientes/{nombre}/lotes/{os.path.basename(d)}/galeria.html"
                      if os.path.exists(os.path.join(d, "galeria.html")) else "", "coste": api.get("coste_aproximado"),
                      "videos": f"/ver/clientes/{nombre}/lotes/{os.path.basename(d)}/video/videos.html"
                      if os.path.exists(os.path.join(d, "video", "videos.html")) else ""})
    fotos = []
    if k:
        for i, f in k["fotos"].items():
            fotos.append({"id": i, "alt": f.get("alt", ""), "url": "/ver/" + os.path.relpath(f["ruta"], RAIZ).replace(os.sep, "/")})
    informe = os.path.join(carpeta, "resultados", "informe.json")
    medido = None
    if os.path.exists(informe):
        try:
            inf = seguro.leer_json(informe)
            medido = {"anuncios": len(inf.get("anuncios", [])), "propuestas": len([p for p in inf.get("propuestas", []) if p.get("estado") == "propuesta"])}
        except Exception:
            medido = None
    return {
        "carpeta": nombre, "nombre": (k or {}).get("nombre") or (titulo.group(1).strip() if titulo else nombre),
        "ejemplo": es_ejemplo(carpeta), "errores": errores, "listo": not errores,
        "oferta": oferta_de(ficha), "fotos": fotos, "lotes": list(reversed(lotes)),
        "colores": (k or {}).get("colores", {}), "letras": [(k or {}).get("fuentes", {}).get("titulares", ""), (k or {}).get("fuentes", {}).get("texto", "")],
        "logo": (k or {}).get("logo", ""), "meta": metamod.leer_config(carpeta), "medido": medido,
    }


def lista_clientes():
    cs = sorted(d for d in glob.glob(os.path.join(CLIENTES, "*")) if os.path.isdir(d))
    return [info_cliente(c) for c in cs]


def _precio(texto):
    """«12.5» / «12,50 €» / «12» → «12,50 €». None si no es un número."""
    t = str(texto).replace("€", "").replace("EUR", "").strip().replace(" ", "")
    if not re.fullmatch(r"\d{1,6}([.,]\d{1,2})?", t):
        return None
    n = float(t.replace(",", "."))
    return (f"{n:.2f}".replace(".", ",") if n != int(n) else str(int(n))) + " €"


def _linea(t):
    return " ".join(str(t or "").split())


def ficha_md(d):
    precios = []
    for p in d.get("precios") or []:
        que, precio = _linea(p.get("que")), _precio(p.get("precio", ""))
        if que and precio:
            precios.append(f"| {que} | {precio} | {_linea(p.get('condiciones')) or '—'} |")
    datos = [f"- {_linea(x)}" for x in (d.get("datos") or "").splitlines() if _linea(x)]
    reglas = [f"- {_linea(x)}" for x in (d.get("reglas") or "").splitlines() if _linea(x)]
    si = ", ".join(_linea(x) for x in (d.get("palabras_si") or "").split(",") if _linea(x))
    no = ", ".join(_linea(x) for x in (d.get("palabras_no") or "").split(",") if _linea(x))
    trato = "de usted" if d.get("trato") == "usted" else "de tú"
    perfil = d.get("perfil") if d.get("perfil") in PERFILES else "generico"
    fotos = d.get("_fotos") or []
    return "\n".join([
        f"<!-- perfil: {perfil} -->",
        f"# Cliente · {_linea(d['nombre'])}",
        "",
        "## El negocio",
        f"- **Nombre:** {_linea(d['nombre'])}.",
        f"- **Qué hace:** {_linea(d.get('que_hace'))}",
        f"- **Dónde:** {_linea(d.get('donde')) or 'Sin dirección todavía.'}",
        f"- **Contacto:** {_linea(d.get('contacto')) or 'Sin contacto todavía.'}" + (f" · Instagram @{_linea(d.get('instagram')).lstrip('@')}" if _linea(d.get("instagram")) else ""),
        f"- **Enlace de los anuncios:** {_linea(d.get('enlace')) or 'Sin enlace todavía.'}",
        "",
        "## A quién le habla",
        f"- {_linea(d.get('a_quien')) or 'Gente del barrio y de la zona.'}",
        "",
        "## Precios",
        "| Qué | Precio | Condiciones |",
        "| --- | --- | --- |",
        *(precios or ["| (sin precios todavía: los anuncios no dirán ninguno) | — | — |"]),
        "",
        "## La oferta de este lote",
        _linea(d.get("oferta")) or "Sin oferta concreta: anunciar el negocio y su servicio principal, sin precios.",
        "",
        "## Datos que se pueden decir tal cual",
        *(datos or ["- Ninguno todavía (solo datos reales: años, reseñas, horarios)."]),
        "",
        "## Testimonios",
        "- Ninguno todavía (solo reales y con permiso).",
        "",
        "## Cómo suena",
        f"- {trato.capitalize()}, directo y sin relleno." + (f" Palabras que sí: {si}." if si else "") + (f" Palabras que no: {no}." if no else ""),
        "",
        "## Reglas de este cliente",
        "- No prometer precios ni datos que no estén en esta ficha.",
        *reglas,
        "",
        "## Fotos",
        (f"- {len(fotos)} fotos del negocio en fotos/, con permiso de quien sale." if fotos else "- Ninguna todavía: las piezas salen con el color y la letra de su marca. Pedir fotos del sitio y del trabajo."),
        "",
    ])


def _hexok(h, defecto):
    h = str(h or "").strip()
    return h.upper() if re.fullmatch(r"#[0-9a-fA-F]{6}", h) else defecto


def _mezcla(a, b, k):
    a, b = a.lstrip("#"), b.lstrip("#")
    c = [round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (0, 2, 4)]
    return "#" + "".join(f"{x:02X}" for x in c)


def logo_texto(nombre, familia):
    """Sin logo: el nombre con la letra de los titulares (un SVG de un color, que toma el color de cada pieza)."""
    n = _linea(nombre).upper()[:28] or "MARCA"
    ancho = max(120, int(len(n) * 34))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {ancho} 64"><text x="0" y="50" fill="#111111" '
            f"font-family=\"'{familia}', Helvetica, Arial, sans-serif\" font-weight=\"800\" font-size=\"54\" textLength=\"{ancho - 4}\" "
            f'lengthAdjust="spacingAndGlyphs">{n.replace("&", "&amp;").replace("<", "")}</text></svg>')


def logo_de_png(datos, ident):
    """Un PNG con fondo transparente → SVG de un color (su silueta), para que el logo cambie de color en cada fondo."""
    w = h = 0
    if datos[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = int.from_bytes(datos[16:20], "big"), int.from_bytes(datos[20:24], "big")
    if not w or not h:
        raise ValueError("El logo tiene que ser SVG o PNG.")
    b64 = base64.b64encode(datos).decode()
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 {w} {h}">'
            f'<defs><mask id="logo-{ident}" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">'
            f'<image href="data:image/png;base64,{b64}" width="{w}" height="{h}"/></mask></defs>'
            f'<path d="M0 0H{w}V{h}H0Z" fill="#111111" mask="url(#logo-{ident})"/></svg>')


def _datos_archivo(a):
    """{"nombre", "datos": "data:…;base64,…"} → (nombre, bytes)."""
    dato = a.get("datos") or ""
    if "," in dato:
        dato = dato.split(",", 1)[1]
    return a.get("nombre") or "archivo", base64.b64decode(dato)


def guardar_fotos(carpeta, fotos, decir=None):
    """Guarda las fotos en fotos/ (como mucho 2000 px de lado, con sips en un Mac) y devuelve [{id, archivo, alt}]."""
    out = []
    os.makedirs(os.path.join(carpeta, "fotos"), exist_ok=True)
    for i, f in enumerate(fotos or [], 1):
        nombre, datos = _datos_archivo(f)
        if len(datos) > 25 * 1024 * 1024:
            raise ValueError(f"La foto {nombre} pasa de 25 MB: expórtala más pequeña.")
        ext = ".png" if datos[:8] == b"\x89PNG\r\n\x1a\n" else (".webp" if datos[8:12] == b"WEBP" else ".jpg")
        if ext == ".jpg" and datos[:2] != b"\xff\xd8":
            raise ValueError(f"{nombre} no es una foto JPG, PNG ni WebP (las HEIC del iPhone: expórtalas como JPG).")
        base = seguro.nombre_corto(os.path.splitext(nombre)[0])[:30] or f"foto-{i}"
        ident, n = base, 2
        while os.path.exists(os.path.join(carpeta, "fotos", ident + ext)) or any(o["id"] == ident for o in out):
            ident, n = f"{base}-{n}", n + 1
        destino = os.path.join(carpeta, "fotos", ident + ext)
        seguro.escribir(destino, datos)
        if shutil.which("sips") and ext in (".jpg", ".png"):
            subprocess.run(["sips", "-Z", "2000", destino], capture_output=True)
        out.append({"id": ident, "archivo": f"fotos/{ident}{ext}", "alt": _linea(f.get("alt")) or ident.replace("-", " "), "foco": [0.5, 0.5]})
        if decir:
            decir(f"Foto guardada: {ident}{ext}")
    return out


def crear_cliente(d, decir):
    nombre = _linea(d.get("nombre"))
    if not nombre:
        raise ValueError("Falta el nombre del negocio.")
    if not _linea(d.get("que_hace")):
        raise ValueError("Falta a qué se dedica, en una frase.")
    carpeta = nuevo_cliente.crear(nombre)
    corto = os.path.basename(carpeta)
    decir(f"Carpeta del cliente: clientes/{corto}/")
    try:
        fotos = guardar_fotos(carpeta, d.get("fotos"), decir)
        d["_fotos"] = fotos
        par = LETRAS.get(d.get("letras")) or LETRAS["schibsted"]
        titulares, texto = (par[0], par[1])
        if d.get("letras") == "otra" and _linea(d.get("letra_titulares")):
            titulares, texto = _linea(d.get("letra_titulares")), _linea(d.get("letra_texto")) or _linea(d.get("letra_titulares"))
        col = d.get("colores") or {}
        fondo = _hexok(col.get("fondo"), "#F4F2EE")
        tinta = _hexok(col.get("texto"), "#141414")
        primario = _hexok(col.get("primario"), "#E8402A")
        acento = _hexok(col.get("acento"), primario)
        kit = {
            "formato": "kit-de-marca/2",
            "marca": {"nombre": nombre, "nombre_corto": nombre, "usuario_instagram": _linea(d.get("instagram")).lstrip("@") or corto.replace("-", "")},
            "colores": {"fondo": fondo, "texto": tinta, "primario": primario, "secundario": tinta, "acento": acento,
                        "superficie": _mezcla(fondo, tinta, 0.08), "claro": "#FFFFFF"},
            "tipografia": {"titulares": {"familia": titulares}, "texto": {"familia": texto}},
            "estilo": CARACTERES.get(d.get("caracter")) or CARACTERES["cercano"],
            "logo": {"archivo": "logo.svg"},
            "fotos": fotos,
            "tono": {"trato": "usted" if d.get("trato") == "usted" else "tú",
                     "palabras_si": [_linea(x) for x in (d.get("palabras_si") or "").split(",") if _linea(x)],
                     "palabras_no": [_linea(x) for x in (d.get("palabras_no") or "").split(",") if _linea(x)]},
        }
        logo = d.get("logo")
        if logo:
            nom, datos = _datos_archivo(logo)
            if nom.lower().endswith(".svg") or datos.lstrip()[:5] in (b"<?xml", b"<svg "):
                svg = datos.decode("utf-8", "replace")
                if "<svg" not in svg:
                    raise ValueError("Ese SVG no se puede leer.")
            else:
                svg = logo_de_png(datos, corto)
            decir("Logo guardado.")
        else:
            svg = logo_texto(nombre, titulares)
            decir("Sin logo: uso el nombre con la letra de los titulares.")
        seguro.escribir(os.path.join(carpeta, "logo.svg"), svg)
        seguro.escribir_json(os.path.join(carpeta, "kit.json"), kit)
        seguro.escribir(os.path.join(carpeta, "cliente.md"), ficha_md(d))
        decir(f"Bajando las letras {titulares} y {texto} de Google Fonts…")
        for fam in {titulares, texto}:
            ok = kitmod.descargar_fuente(fam)
            decir(f"  {fam}: " + ("lista." if ok else "no se ha podido bajar (sin internet, o no está en Google Fonts): se usará una de respaldo."))
    except Exception:
        # Que no quede un cliente a medias: se aparta la carpeta (nunca se borra nada del usuario).
        apartada = os.path.join(RAIZ, "clientes", f".{corto}-incompleto-{int(time.time())}")
        try:
            os.replace(carpeta, apartada)
        except OSError:
            pass
        raise
    _, errores = validar.validar_cliente(carpeta)
    if errores:
        decir("Revisa: " + " · ".join(errores))
    decir(f"Hecho: {nombre} está listo.")
    return {"carpeta": corto}


def cambiar_oferta(carpeta, oferta):
    ruta = os.path.join(carpeta, "cliente.md")
    texto = _leer(ruta)
    oferta = oferta.strip()
    if not oferta:
        raise ValueError("Escribe la oferta: qué se anuncia esta vez, con precio y condiciones.")
    if "## La oferta de este lote" in texto:
        texto = re.sub(r"(## La oferta de este lote\s*\n)(.*?)(?=\n## |\Z)", lambda m: m.group(1) + oferta + "\n", texto, count=1, flags=re.S)
    else:
        texto = texto.rstrip() + "\n\n## La oferta de este lote\n" + oferta + "\n"
    seguro.escribir(ruta, texto)
    # Los precios con € de la oferta tienen que estar también en la ficha (la revisión solo deja pasar esos).
    faltan = [p for p in re.findall(r"(\d+(?:[.,]\d+)?)\s*€", oferta) if not re.search(re.escape(p) + r"\s*€", texto.replace(oferta, ""))]
    return {"aviso": ("Ojo: " + ", ".join(f"{p} €" for p in faltan) + " no está en los precios de la ficha. Si es un precio nuevo, añádelo "
                      "a la tabla de precios de cliente.md (o pídeselo a Claude): la revisión no deja pasar precios que no estén ahí.") if faltan else ""}


def cliente_por_nombre(nombre):
    nombre = str(nombre or "")
    if not seguro.NOMBRE_VALIDO.match(nombre):
        raise ValueError("Ese cliente no existe.")
    c = os.path.join(CLIENTES, nombre)
    if not os.path.isdir(c):
        raise ValueError("Ese cliente no existe.")
    return c


# ─── Estado general ─────────────────────────────────────────────────────────────────────────────────

def estado():
    con = conexiones.resumen()
    cs = lista_clientes()
    propios = [c for c in cs if not c["ejemplo"]]
    rutina = _leer(os.path.join(RAIZ, "rutina.txt")).strip()
    return {
        "ordenador": ordenador(),
        "conexiones": con,
        "clientes": cs,
        "perfiles": sorted(PERFILES),
        "letras": {k: {"titulares": v[0], "texto": v[1], "para": v[2]} for k, v in LETRAS.items()},
        "resultados_meta": {k: v[0] for k, v in metamod.RESULTADOS.items()},
        "rutina": rutina,
        "pasos": {
            "ordenador": True,
            "claude": bool(con["claude"]["modo"]),
            "cliente": bool(propios),
            "lote": any(l["png"] for c in propios for l in c["lotes"]),
            "meta": con["meta"]["conectado"],
            "noche": bool(rutina),
        },
        "carpeta": RAIZ,
    }


# ─── Servidor ───────────────────────────────────────────────────────────────────────────────────────

class Panel(http.server.BaseHTTPRequestHandler):
    server_version = "Fabrica/1"

    def log_message(self, *a):
        pass

    def _host_ok(self):
        host = (self.headers.get("Host") or "").lower()
        return host in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")

    def _enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8", extra=None):
        datos = cuerpo if isinstance(cuerpo, bytes) else json.dumps(cuerpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(datos)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(datos)

    def _archivo(self, ruta):
        if not os.path.isfile(ruta):
            return self._enviar(404, {"error": "No existe."})
        tipo = mimetypes.guess_type(ruta)[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo in ("application/javascript", "application/json", "image/svg+xml"):
            tipo += "; charset=utf-8"
        tam = os.path.getsize(ruta)
        rango = re.fullmatch(r"bytes=(\d*)-(\d*)", (self.headers.get("Range") or "").strip())
        if rango and tipo.startswith(("video/", "audio/")):
            # Safari solo reproduce un vídeo si el servidor le da los trozos que pide (Range).
            a, b = rango.groups()
            ini = int(a) if a else max(0, tam - int(b or 0))
            fin = min(int(b), tam - 1) if a and b else tam - 1
            if ini > fin or ini >= tam:
                return self._enviar(416, b"", tipo, {"Content-Range": f"bytes */{tam}"})
            with open(ruta, "rb") as f:
                f.seek(ini)
                return self._enviar(206, f.read(fin - ini + 1), tipo, {"Content-Range": f"bytes {ini}-{fin}/{tam}", "Accept-Ranges": "bytes"})
        with open(ruta, "rb") as f:
            self._enviar(200, f.read(), tipo, {"Accept-Ranges": "bytes"} if tipo.startswith(("video/", "audio/")) else None)

    def do_GET(self):
        if not self._host_ok():
            return self._enviar(403, {"error": "Solo desde este ordenador."})
        u = urllib.parse.urlparse(self.path)
        ruta = urllib.parse.unquote(u.path)
        if ruta in ("/", "/index.html"):
            return self._archivo(os.path.join(PANEL, "index.html"))
        if ruta.startswith("/panel/"):
            p = os.path.normpath(os.path.join(PANEL, ruta[len("/panel/"):]))
            return self._archivo(p) if seguro.dentro_de(p, PANEL) else self._enviar(404, {"error": "No existe."})
        if ruta.startswith("/fuentes/"):
            p = os.path.normpath(os.path.join(RAIZ, "plantillas", "fuentes", ruta[len("/fuentes/"):]))
            return self._archivo(p) if seguro.dentro_de(p, os.path.join(RAIZ, "plantillas", "fuentes")) else self._enviar(404, {"error": "No existe."})
        if ruta.startswith("/ver/"):
            # Solo lo que se enseña: la demo, las galerías y fotos de los clientes y las plantillas. Nunca ajustes/ ni archivos ocultos.
            rel = ruta[len("/ver/"):]
            p = os.path.normpath(os.path.join(RAIZ, rel))
            partes = os.path.relpath(p, RAIZ).split(os.sep)
            permitido = (seguro.dentro_de(p, RAIZ) and not any(x.startswith(".") for x in partes)
                         and (partes[0] in ("clientes", "plantillas") or partes == ["DEMO.html"]))
            if not permitido:
                return self._enviar(404, {"error": "No existe."})
            return self._archivo(p)
        if ruta == "/api/estado":
            return self._enviar(200, estado())
        if ruta.startswith("/api/tareas/"):
            t = TAREAS.get(ruta.rsplit("/", 1)[-1])
            if not t:
                return self._enviar(404, {"error": "Esa tarea ya no existe."})
            with CANDADO:
                return self._enviar(200, {k: t[k] for k in ("id", "nombre", "estado", "lineas", "resultado")})
        return self._enviar(404, {"error": "No existe."})

    def do_POST(self):
        if not self._host_ok():
            return self._enviar(403, {"error": "Solo desde este ordenador."})
        # Una web de fuera no puede poner esta cabecera sin permiso (CORS), y el panel no da ese permiso a nadie.
        if self.headers.get("X-Fabrica") != "1" or not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._enviar(403, {"error": "Petición no permitida."})
        origen = self.headers.get("Origin")
        if origen and urllib.parse.urlparse(origen).netloc.lower() not in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"):
            return self._enviar(403, {"error": "Petición no permitida."})
        largo = int(self.headers.get("Content-Length") or 0)
        if largo > MAX_CUERPO:
            return self._enviar(413, {"error": "Demasiado grande: sube las fotos en tandas más pequeñas (60 MB como mucho)."})
        try:
            d = json.loads(self.rfile.read(largo).decode() or "{}")
        except ValueError:
            return self._enviar(400, {"error": "Petición rota."})
        ruta = urllib.parse.urlparse(self.path).path
        try:
            return self._enviar(200, self.accion(ruta, d))
        except (ValueError, FileExistsError, conexiones.ErrorConexion, seguro.DatosRotos) as e:
            return self._enviar(400, {"error": str(e)})
        except Exception as e:
            return self._enviar(500, {"error": f"Algo ha fallado: {e}"})

    def accion(self, ruta, d):
        if ruta == "/api/claude":
            return {"claude": conexiones.guardar_claude(d.get("modo"), d.get("clave"))}
        if ruta == "/api/meta":
            return {"meta": conexiones.guardar_meta(d.get("token"), quitar=bool(d.get("quitar")))}
        if ruta == "/api/meta/cuenta":
            c = cliente_por_nombre(d.get("cliente"))
            cuentas = {x["id"]: x for x in conexiones.resumen()["meta"]["cuentas"]}
            if not d.get("cuenta"):
                p = os.path.join(c, "meta.json")
                if os.path.exists(p):
                    os.replace(p, os.path.join(c, ".meta.json.quitado"))
                return {"ok": True}
            if d.get("cuenta") not in cuentas:
                raise ValueError("Esa cuenta publicitaria no está en tu token de Meta.")
            metamod.guardar_config(c, d["cuenta"], cuentas[d["cuenta"]]["nombre"], d.get("resultado") or "conversaciones")
            return {"ok": True}
        if ruta == "/api/meta/resultados":
            c = cliente_por_nombre(d.get("cliente"))
            return {"tarea": tarea("Bajar resultados de Meta", lambda decir: programa(["herramientas/meta.py", c], decir))}
        if ruta == "/api/ordenador/navegador":
            return {"tarea": tarea("Instalar el navegador", lambda decir: {"ruta": navegador.instalar(decir)})}
        if ruta == "/api/ordenador/remotion":
            return {"tarea": tarea("Instalar Remotion", instalar_remotion)}
        if ruta == "/api/ordenador/recortador":
            def instalar_recortador(decir):
                decir("Instalando el recortador libre (rembg). Tarda unos minutos…")
                return programa(["-m", "pip", "install", "--user", "--disable-pip-version-check", "rembg[cpu]"], decir)
            return {"tarea": tarea("Instalar el recortador", instalar_recortador)}
        if ruta == "/api/cliente":
            return {"tarea": tarea("Dar de alta el cliente", lambda decir: crear_cliente(d, decir))}
        if ruta == "/api/cliente/leer":
            # «Ya tengo su marca»: Claude lee su presentación, su manual o su carta y devuelve la ficha para revisarla.
            archivos = d.get("archivos") or []
            if not conexiones.clave_claude():
                raise ValueError("Para leer los archivos desde aquí hace falta la clave de Claude. Sin clave: «Guardar para Claude».")
            for a in archivos:
                leer_marca.tipo_de(str(a.get("nombre") or ""))
            return {"tarea": tarea("Leer lo que ya tiene", lambda decir: leer_marca.leer(archivos, PERFILES, LETRAS, decir))}
        if ruta == "/api/cliente/entrada":
            # Sin clave: los archivos van a entrada/ y se le pide a Claude en su app que dé de alta el cliente con ellos.
            return {"carpeta": leer_marca.guardar_entrada(d.get("archivos") or [], decir=lambda t: None)}
        if ruta == "/api/cliente/oferta":
            return cambiar_oferta(cliente_por_nombre(d.get("cliente")), str(d.get("oferta") or ""))
        if ruta == "/api/cliente/fotos":
            c = cliente_por_nombre(d.get("cliente"))
            if es_ejemplo(c):
                raise ValueError("Los clientes de ejemplo no se tocan: da de alta uno tuyo.")
            def subir(decir):
                nuevas = guardar_fotos(c, d.get("fotos"), decir)
                ruta_kit = kitmod.ruta_kit(c)
                kit = seguro.leer_json(ruta_kit)
                base = os.path.dirname(ruta_kit)
                kit["fotos"] = (kit.get("fotos") or []) + [dict(f, archivo=os.path.relpath(os.path.join(c, f["archivo"]), base)) for f in nuevas]
                seguro.escribir_json(ruta_kit, kit)
                return {"fotos": len(nuevas)}
            return {"tarea": tarea("Subir fotos", subir)}
        if ruta == "/api/lote/escribir":
            c = cliente_por_nombre(d.get("cliente"))
            return {"tarea": tarea("Escribir y generar el lote", lambda decir: programa(["herramientas/escribir_lote.py", c], decir, ok=(0, 1)))}
        if ruta == "/api/lote/generar":
            c = cliente_por_nombre(d.get("cliente"))
            return {"tarea": tarea("Generar las piezas", lambda decir: programa(["herramientas/generar_lote.py", c], decir, ok=(0, 1)))}
        if ruta == "/api/rutina":
            texto = _linea(d.get("rutina"))[:60]
            p = os.path.join(RAIZ, "rutina.txt")
            if texto:
                seguro.escribir(p, texto + "\n")
            elif os.path.exists(p):
                os.replace(p, os.path.join(RAIZ, ".rutina.txt.quitada"))
            return {"ok": True}
        if ruta == "/api/abrir":
            # Abre la carpeta de un lote en el Finder (o el explorador). Solo carpetas de clientes.
            c = cliente_por_nombre(d.get("cliente"))
            p = os.path.join(c, "lotes", str(d.get("lote") or "")) if d.get("lote") else c
            if not seguro.dentro_de(p, c) or not os.path.isdir(p):
                raise ValueError("Esa carpeta no existe.")
            if platform.system() == "Darwin":
                subprocess.Popen(["open", p])
            elif platform.system() == "Windows":
                os.startfile(p)   # noqa
            else:
                subprocess.Popen(["xdg-open", p])
            return {"ok": True}
        raise ValueError("No sé hacer eso.")


class Servidor(http.server.ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def puerto_libre(p):
    with socket.socket() as s:
        try:
            s.bind(("127.0.0.1", p))
            return True
        except OSError:
            return False


def ya_abierto(p):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{p}/api/estado", timeout=2) as r:
            return r.status == 200 and b'"ordenador"' in r.read(400000)
    except Exception:
        return False


def comprobar():
    """Que los programas cargan y el panel tiene sus archivos, sin abrir nada ni tocar internet."""
    import conexiones, escribir_lote, meta, navegador, generar_lote, revisar_lote, validar  # noqa: F401
    faltan = [n for n in ("index.html", "panel.css", "panel.js") if not os.path.isfile(os.path.join(RAIZ, "panel", n))]
    if faltan:
        print("Faltan archivos del panel: " + ", ".join(faltan))
        return 1
    return 0


def main():
    if "--comprobar" in sys.argv:
        return comprobar()
    abrir = "--sin-abrir" not in sys.argv
    url = f"http://127.0.0.1:{PUERTO}/"
    if not puerto_libre(PUERTO):
        if ya_abierto(PUERTO):
            print(f"La fábrica ya estaba abierta: {url}")
            if abrir:
                webbrowser.open(url)
            return 0
        print(f"El puerto {PUERTO} está ocupado por otro programa. Ciérralo o abre la fábrica en otro: FABRICA_PUERTO=8301 python3 herramientas/panel.py")
        return 1
    srv = Servidor(("127.0.0.1", PUERTO), Panel)
    print(f"Fábrica abierta en {url}  ·  Deja esta ventana abierta; para cerrarla, Ctrl+C.", flush=True)
    if abrir:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nFábrica cerrada.")
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
