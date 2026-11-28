#!/usr/bin/env python3
"""Lee el kit de marca de un cliente (kit.json) y lo deja en la forma que usan las plantillas.

Busca el kit en clientes/<cliente>/kit.json o en clientes/<cliente>/kit/kit.json (la carpeta «kit» tal cual
la entrega el sistema «Kit de marca IA», formato kit-de-marca/1 o /2: roles, tipografias con su archivo, logo.archivos,
voz y, en /2, «estilo» (pesos, alineación, esquinas, botón, grafismo, fotos) y «fotos» (id, archivo, foco, alt)).
El «estilo» es lo que hace que las piezas de un negocio no se parezcan a las de otro: sin él salen con un estilo
neutro y la revisión lo avisa.
También acepta kits hechos a mano: colores como {"rol": "#hex"}, {"rol": {"hex": …}} o una lista
[{"nombre", "hex", "rol"}]; nombres de rol en español o en inglés. Si falta un color, lo saca de los que hay.
Uso suelto:
    python3 herramientas/kit.py clientes/nucleo-pilates     → enseña el kit ya normalizado
"""
import base64, glob, json, os, re, shutil, sys, tempfile, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seguro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTES = os.path.join(RAIZ, "plantillas", "fuentes")

ROLES = {
    "fondo": ["fondo", "background", "bg", "base", "papel", "arena"],
    "claro": ["claro", "blanco", "light", "crema", "lino", "white", "sobre_oscuro", "on_dark"],
    "superficie": ["superficie", "surface", "tarjeta", "card", "fondo_2", "fondo_alt"],
    "texto": ["texto", "text", "tinta", "ink", "oscuro", "dark", "negro", "foreground"],
    "primario": ["primario", "primary", "principal", "marca", "brand", "terracota"],
    "secundario": ["secundario", "secondary", "complementario", "salvia"],
    "acento": ["acento_claro", "acento", "accent", "destacado", "highlight", "tercero", "terciario"],
}

# Fuentes que trae la fábrica (libres, licencia OFL), solo de respaldo. Lo normal es que la fuente venga en el kit
# («archivo») o que se descargue de Google Fonts la primera vez (se guarda en plantillas/fuentes/).
INCLUIDAS = {
    "dm sans": ("DM Sans", "dmsans.woff2", "sans"),
    "instrument sans": ("Instrument Sans", "instrumentsans.woff2", "sans"),
    "geist": ("Geist", "geist.woff2", "sans"),
    "geist mono": ("Geist Mono", "geistmono.woff2", "mono"),
}
SANS_POR_DEFECTO = "dm sans"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"

# Estilo neutro, solo si el kit no trae «estilo». Cada negocio debería traer el suyo (ver skill adaptar-negocio).
ESTILO_NEUTRO = {
    "titulares": {"peso": 700, "interlineado": 1.0, "espaciado_em": -0.02, "mayusculas": False},
    "etiquetas": {"peso": 600, "espaciado_em": 0.08, "mayusculas": True},
    "alineacion": "izquierda", "esquinas": 6, "boton": "bloque", "grafismo": "ninguno",
    "fotos": "a-sangre", "filete": 2, "fondo_destacado": "profundo",
}


def descargar_fuente(familia, ejes=None):
    """Baja de Google Fonts el subconjunto latino de una familia (todos los pesos, o los ejes que pida el kit).
    Devuelve la lista de archivos o [] (sin internet, o si la familia no está en Google Fonts)."""
    nombre = familia.replace(" ", "")
    ya = sorted(glob.glob(os.path.join(FUENTES, f"{nombre}-*.woff2")))
    if ya:
        return ya
    fam = familia.replace(" ", "+")
    urls = ([f"https://fonts.googleapis.com/css2?family={fam}:{ejes}&display=swap"] if ejes else []) + [
        f"https://fonts.googleapis.com/css2?family={fam}:wght@100..900&display=swap",
        f"https://fonts.googleapis.com/css2?family={fam}:wght@400;500;600;700;800;900&display=swap",
        f"https://fonts.googleapis.com/css2?family={fam}:wght@400;500;600;700&display=swap",
        f"https://fonts.googleapis.com/css2?family={fam}&display=swap"]
    for url in urls:
        try:
            css = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=15).read().decode()
            bloques = re.findall(r"/\* latin \*/\s*@font-face \{(.*?)\}", css, re.S)
            if not bloques:
                continue
            # Se bajan todas a una carpeta temporal y solo después se colocan (renombrando): si dos clientes piden
            # la misma letra a la vez, o se corta la conexión, nunca queda una fuente a medias.
            tmp = tempfile.mkdtemp(prefix=".bajando-", dir=FUENTES)
            try:
                bajadas = []
                for bloque in bloques:
                    src = re.search(r"url\((.*?)\)", bloque).group(1)
                    peso = re.search(r"font-weight: ([^;]+);", bloque).group(1).replace(" ", "-")
                    parcial = os.path.join(tmp, f"{nombre}-{peso}.woff2")
                    urllib.request.urlretrieve(src, parcial)
                    bajadas.append(parcial)
                hechos = []
                for parcial in bajadas:
                    destino = os.path.join(FUENTES, os.path.basename(parcial))
                    os.replace(parcial, destino)
                    hechos.append(destino)
                return hechos
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        except Exception:
            continue
    return []


def _hex(v):
    if isinstance(v, dict):
        v = v.get("hex") or v.get("valor") or v.get("value") or v.get("color")
    if not isinstance(v, str):
        return None
    v = v.strip()
    if re.fullmatch(r"#?[0-9a-fA-F]{6}", v):
        return "#" + v.lstrip("#").upper()
    if re.fullmatch(r"#?[0-9a-fA-F]{3}", v):
        return "#" + "".join(c * 2 for c in v.lstrip("#")).upper()
    return None


def mezcla(a, b, k):
    x = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    y = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p * k + q * (1 - k)):02X}" for p, q in zip(x, y))


def luminancia(h):
    def canal(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * canal(r) + 0.7152 * canal(g) + 0.0722 * canal(b)


def contraste(a, b):
    x, y = sorted([luminancia(a), luminancia(b)])
    return (y + 0.05) / (x + 0.05)


# Kit de marca IA (kit-de-marca/1): sus roles → los de la fábrica.
ROLES_KIT_DE_MARCA = {"fondo": "fondo", "superficie": "superficie", "primario": "primario", "texto": "profundo",
                      "secundario": "acento", "acento": "acento_claro"}


def _colores(bruto, roles=None):
    if roles:
        out = {mio: _hex(roles[suyo]) for mio, suyo in ROLES_KIT_DE_MARCA.items() if _hex(roles.get(suyo))}
        if "texto" not in out and _hex(roles.get("tinta")):
            out["texto"] = _hex(roles["tinta"])
        if len(out) >= 4:
            return _completar(out, [])
    planos = {}
    if isinstance(bruto, list):
        for c in bruto:
            if isinstance(c, dict):
                clave = (c.get("rol") or c.get("uso") or c.get("role") or c.get("nombre") or "").lower()
                planos[clave] = c
    elif isinstance(bruto, dict):
        for k, v in bruto.items():
            if isinstance(v, dict) and not _hex(v) and any(_hex(x) for x in v.values()):
                for k2, v2 in v.items():   # agrupados: {"principales": {...}, "neutros": {...}}
                    planos[k2.lower()] = v2
            else:
                planos[k.lower()] = v
    out = {}
    for rol, alias in ROLES.items():
        for a in alias:
            for k, v in planos.items():
                if (k == a or k.startswith(a)) and _hex(v):
                    out.setdefault(rol, _hex(v))
    return _completar(out, [h for h in (_hex(v) for v in planos.values()) if h])


def _completar(out, hexes):
    """Lo que falte se deduce de lo que hay."""
    if "fondo" not in out:
        out["fondo"] = max(hexes, key=luminancia) if hexes else "#F4F1EC"
    if "texto" not in out:
        out["texto"] = min(hexes, key=luminancia) if hexes else "#1F1F1F"
    if "primario" not in out:
        resto = [h for h in hexes if h not in out.values()]
        out["primario"] = resto[0] if resto else out["texto"]
    out.setdefault("claro", mezcla(out["fondo"], "#FFFFFF", 0.4))
    out.setdefault("superficie", mezcla(out["fondo"], out["texto"], 0.9))
    out.setdefault("secundario", mezcla(out["primario"], out["texto"], 0.6))
    out.setdefault("acento", mezcla(out["primario"], out["fondo"], 0.45))
    return out


def _ajeno(ruta, carpeta):
    """True si «ruta» es de la carpeta de otro cliente: un kit nunca usa el logo, las letras o las fotos de otro."""
    cliente = os.path.dirname(carpeta) if os.path.basename(os.path.normpath(carpeta)) == "kit" else carpeta
    return seguro.dentro_de(ruta, os.path.join(RAIZ, "clientes")) and not seguro.dentro_de(ruta, cliente)


def _fuente(cfg, tipo, carpeta):
    """Devuelve (pila CSS, [(familia, ruta_woff2)])."""
    if isinstance(cfg, str):
        cfg = {"familia": cfg}
    cfg = cfg or {}
    familia = (cfg.get("familia") or cfg.get("family") or cfg.get("nombre") or "").strip()
    respaldo = cfg.get("respaldo") or cfg.get("fallback") or "Helvetica, Arial, sans-serif"
    caras = []
    archivo = cfg.get("archivo") or cfg.get("file") or cfg.get("woff2")
    # Todos los archivos del kit (una familia estática trae uno por peso: «Barlow-400.woff2», «Barlow-700.woff2»).
    for nombre_arch in [archivo] + list(cfg.get("archivos") or []):
        for base in (carpeta, RAIZ):
            ruta = nombre_arch and os.path.join(base, str(nombre_arch))
            if ruta and os.path.isfile(ruta) and not _ajeno(ruta, carpeta) and (familia or "Marca " + tipo, ruta) not in caras:
                caras.append((familia or "Marca " + tipo, ruta))
                break
    if not caras and familia and familia.lower() not in INCLUIDAS:
        for bajada in descargar_fuente(familia, cfg.get("ejes")) or []:
            caras.append((familia, bajada))
    if not caras:
        clave = familia.lower()
        if clave not in INCLUIDAS:
            clave = SANS_POR_DEFECTO
        nombre, fichero, _ = INCLUIDAS[clave]
        if familia and familia.lower() != clave:
            respaldo = f"'{nombre}', {respaldo}"   # la pedida primero (por si está instalada), la incluida detrás
        else:
            familia = nombre
        caras.append((nombre, os.path.join(FUENTES, fichero)))
    return f"'{familia}', {respaldo}", caras


# Hermanas estrechas de familias de Google Fonts: los lenguajes sin foto (letra enorme a sangre) piden una letra
# de cartel. Si el kit no trae «display», se usa la estrecha de su familia de titulares; si no hay, la misma.
ESTRECHAS = {"barlow": "Barlow Condensed", "roboto": "Roboto Condensed", "ibm plex sans": "IBM Plex Sans Condensed",
             "fira sans": "Fira Sans Condensed", "encode sans": "Encode Sans Condensed", "saira": "Saira Condensed",
             "pt sans": "PT Sans Narrow", "asap": "Asap Condensed", "sofia sans": "Sofia Sans Condensed",
             "open sans": "Open Sans Condensed"}
CON_ANCHO = {"archivo", "roboto flex", "anybody", "big shoulders display", "encode sans", "familjen grotesk", "inter tight", "bricolage grotesque"}


def _display(tipo, cfg_t, carpeta, tit, caras_t, peso_tit):
    """Letra de cartel para los lenguajes A (letra enorme) y E (palabra gigante). Devuelve (pila, caras, ajustes, peso)."""
    def peso_max(caras):   # el peso más alto que hay de verdad en los archivos (800 si la fuente es variable)
        pesos = [int(m.group(2) or m.group(1)) for _, r in caras for m in [re.search(r"-(\d{3})(?:-(\d{3}))?\.woff2$", os.path.basename(r))] if m]
        return max(pesos) if pesos else 900
    def peso(caras):
        return min(max(peso_tit, 800), peso_max(caras))
    cfg = tipo.get("display") or tipo.get("cartel")
    if isinstance(cfg, str):
        cfg = {"familia": cfg}
    base = ((cfg_t or {}).get("familia") if isinstance(cfg_t, dict) else cfg_t) or ""
    if not cfg:
        clave = base.lower().strip()
        if clave in ESTRECHAS:
            cfg = {"familia": ESTRECHAS[clave]}
        elif clave in CON_ANCHO:
            return tit, [], "'wdth' 70", peso(caras_t)
        else:   # ya estrecha, o sin hermana estrecha: la misma de titulares, en su peso más alto
            return tit, [], None, peso(caras_t)
    pila, caras = _fuente(cfg, "display", carpeta)
    if not caras or caras[0][0] != cfg.get("familia"):   # no se pudo bajar: la de titulares
        return tit, [], None, peso(caras_t)
    return pila, caras, cfg.get("ajustes") or "normal", int(cfg.get("peso") or peso(caras))


def _svg_de(lg, carpeta, claves):
    archivos = lg.get("archivos") if isinstance(lg.get("archivos"), dict) else {}
    for clave in claves:
        ruta = archivos.get(clave) or lg.get(clave)
        if isinstance(ruta, dict):
            ruta = ruta.get("archivo") or ruta.get("svg")
        if isinstance(ruta, str) and ruta.endswith(".svg"):
            for base in (carpeta, RAIZ):
                p = os.path.join(base, ruta)
                if os.path.isfile(p) and not _ajeno(p, carpeta):
                    return open(p, encoding="utf-8").read()
    return None


def _monocromo(svg):
    """Quita fondo y título y pasa los colores a currentColor: el logo toma el color del texto de cada pieza."""
    svg = re.sub(r"<\?xml.*?\?>", "", svg).strip()
    svg = re.sub(r"<title>.*?</title>", "", svg, flags=re.S)
    vb = re.search(r'viewBox="([-\d.\s]+)"', svg)
    if vb:   # un rectángulo que ocupa todo el viewBox es el fondo: fuera
        x, y, w, h = vb.group(1).split()
        svg = re.sub(r'<rect[^>]*x="%s"[^>]*y="%s"[^>]*width="%s"[^>]*height="%s"[^>]*/>' % tuple(map(re.escape, (x, y, w, h))), "", svg)
    svg = re.sub(r'\s(width|height)="[\d.]+"(?=[^>]*viewBox)', "", svg, count=2)
    # cualquier color (#hex, rgb(), black, white…) pasa a currentColor; «none», «transparent» y degradados se quedan
    svg = re.sub(r'(fill|stroke)="(?!none|currentColor|transparent|url\()[^"]+"', r'\1="currentColor"', svg)
    svg = re.sub(r'(fill|stroke):\s*(?!none|currentColor|transparent|url\()(#[0-9a-fA-F]{3,8}|rgba?\([^)]*\)|[a-zA-Z]+)', r'\1:currentColor', svg)
    # sin color en la raíz, el texto y las formas salen en negro por defecto: que hereden el color de la pieza
    svg = re.sub(r'<svg\b(?![^>]*\sfill=)', '<svg fill="currentColor"', svg, count=1)
    return svg


def _logo(kit, carpeta):
    lg = kit.get("logo") or {}
    if isinstance(lg, str):
        lg = {"archivo": lg} if lg.endswith(".svg") else {"svg": lg}
    svg = lg.get("svg") or _svg_de(lg, carpeta, ("horizontal", "monocromo", "archivo", "principal"))
    for clave in ():
        if svg:
            break
        ruta = lg.get(clave)
        if isinstance(ruta, dict):
            ruta = ruta.get("archivo") or ruta.get("svg")
        if isinstance(ruta, str) and ruta.endswith(".svg"):
            for base in (carpeta, RAIZ):
                p = os.path.join(base, ruta)
                if os.path.exists(p):
                    svg = open(p, encoding="utf-8").read()
                    break
    if not svg and os.path.exists(os.path.join(carpeta, "logo.svg")):
        svg = open(os.path.join(carpeta, "logo.svg"), encoding="utf-8").read()
    if not svg:
        nombre = (kit.get("marca") or {}).get("nombre", "Marca")
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 80"><text x="0" y="56" fill="currentColor" '
               f'font-size="48" font-family="Georgia, serif">{nombre}</text></svg>')
    return _monocromo(svg)


def cargar(carpeta_cliente):
    """Lee clientes/<cliente>/kit.json y devuelve el kit normalizado."""
    ruta = ruta_kit(carpeta_cliente)
    if not ruta:
        raise FileNotFoundError(f"Falta el kit de marca en {carpeta_cliente} (kit.json o kit/kit.json). Pide a Claude «prepara el kit de marca» o copia la carpeta «kit» del sistema Kit de marca IA.")
    carpeta_kit = os.path.dirname(ruta)
    kit = seguro.leer_json(ruta, f"el kit de {os.path.basename(os.path.abspath(carpeta_cliente))} ({os.path.relpath(ruta, carpeta_cliente)})")
    if not isinstance(kit, dict):
        raise seguro.DatosRotos(f"El kit de {os.path.basename(os.path.abspath(carpeta_cliente))} tiene que ser un objeto {{…}} con marca, colores y tipografía.")
    marca = kit.get("marca") or {}
    if isinstance(marca, str):
        marca = {"nombre": marca}
    contacto = marca.get("contacto") or {}
    tipo = kit.get("tipografias") or kit.get("tipografia") or kit.get("fuentes") or kit.get("typography") or {}
    cfg_t = tipo.get("titulares") or tipo.get("titulos") or tipo.get("display") or tipo.get("headings")
    tit, caras_t = _fuente(cfg_t, "titulares", carpeta_kit)
    txt, caras_x = _fuente(tipo.get("texto") or tipo.get("cuerpo") or tipo.get("body"), "texto", carpeta_kit)
    ajustes = (cfg_t or {}).get("ajustes") if isinstance(cfg_t, dict) else None
    estilo_previo = _estilo(kit.get("estilo"))
    disp, caras_d, ajustes_d, peso_d = _display(tipo, cfg_t, carpeta_kit, tit, caras_t, int(estilo_previo["titulares"]["peso"]))
    colores_brutos = kit.get("colores") or kit.get("colors") or kit.get("paleta") or {}
    colores = _colores(colores_brutos, kit.get("roles") if isinstance(kit.get("roles"), dict) else None)
    nombres = {}
    lista = colores_brutos if isinstance(colores_brutos, list) else [dict(v, rol=k) if isinstance(v, dict) else {"rol": k, "hex": v} for k, v in colores_brutos.items()]
    for rol, hx in colores.items():
        for c in lista:
            if isinstance(c, dict) and _hex(c) == hx and c.get("nombre"):
                nombres[rol] = c["nombre"]
                break
    voz = kit.get("tono") or kit.get("voz") or {}
    if isinstance(voz, dict) and "palabras_no" not in voz and isinstance(voz.get("no"), list):
        voz = dict(voz, palabras_no=voz["no"], palabras_si=voz.get("si", []))
    usuario = marca.get("usuario_instagram") or marca.get("instagram") or contacto.get("instagram") or re.sub(r"[^a-z0-9]", "", (marca.get("nombre") or "marca").lower())[:20]
    lg = kit.get("logo") if isinstance(kit.get("logo"), dict) else {}
    avatar = _svg_de(lg, carpeta_kit, ("avatar",))
    simbolo = _svg_de(lg, carpeta_kit, ("simbolo",))
    estilo = _estilo(kit.get("estilo"))
    roles = kit.get("roles") if isinstance(kit.get("roles"), dict) else {}
    destacado = _hex(roles.get(estilo["fondo_destacado"])) or colores.get(estilo["fondo_destacado"]) or colores["texto"]
    colores["destacado"] = destacado
    fotos = {}
    for f in kit.get("fotos") or []:
        if isinstance(f, dict) and f.get("id") and f.get("archivo"):
            ruta_foto = os.path.normpath(os.path.join(carpeta_kit, str(f["archivo"])))   # (no «ruta»: esa es la del kit)
            if os.path.isfile(ruta_foto) and seguro.dentro_de(ruta_foto, carpeta_cliente):   # cada cliente, solo sus fotos
                fotos[f["id"]] = {"ruta": ruta_foto, "foco": f.get("foco") or [0.5, 0.5], "alt": f.get("alt", "")}
    return {
        "nombre": marca.get("nombre") or kit.get("nombre") or os.path.basename(carpeta_cliente),
        "nombre_corto": marca.get("nombre_corto") or marca.get("nombre") or kit.get("nombre"),
        "usuario": usuario.lstrip("@"),
        "web": marca.get("web") or contacto.get("web", ""),
        "colores": colores,
        "nombres_colores": nombres,
        "fuentes": {"titulares": tit, "texto": txt, "ajustes_titulares": ajustes or "normal",
                    "display": disp, "ajustes_display": ajustes_d or ajustes or "normal", "peso_display": peso_d},
        "estilo": estilo,
        "estilo_del_kit": bool(kit.get("estilo")),
        "fotos": fotos,
        "simbolo": _monocromo(simbolo) if simbolo else "",
        "caras": caras_t + [c for c in caras_x if c not in caras_t] + [c for c in caras_d if c not in caras_t and c not in caras_x],
        "logo": _logo(kit, carpeta_kit),
        "avatar": re.sub(r"<title>.*?</title>", "", avatar, flags=re.S) if avatar else "",
        "tono": voz,
        "lema": (kit.get("frases") or {}).get("lema", "") if isinstance(kit.get("frases"), dict) else "",
        "formato": kit.get("formato", "a mano"),
        "ejemplo": bool(kit.get("ejemplo")) or "ejemplo" in json.dumps(kit.get("marca", ""), ensure_ascii=False).lower(),
        "ruta": os.path.relpath(ruta, RAIZ),
    }


def _estilo(e):
    """El estilo del kit encima del neutro (los dos niveles: titulares y etiquetas, y el resto)."""
    out = json.loads(json.dumps(ESTILO_NEUTRO))
    for k, v in (e or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        elif k in out:
            out[k] = v
    return out


def ruta_kit(carpeta_cliente):
    for r in ("kit.json", os.path.join("kit", "kit.json")):
        p = os.path.join(carpeta_cliente, r)
        if os.path.exists(p):
            return p
    return None


def font_face_css(caras, extra=()):
    """@font-face con las fuentes incrustadas (sin archivos sueltos: así funciona con doble clic)."""
    css, vistos = [], set()
    for familia, ruta in list(caras) + list(extra):
        if (familia, ruta) in vistos or not os.path.exists(ruta):
            continue
        vistos.add((familia, ruta))
        b64 = base64.b64encode(open(ruta, "rb").read()).decode()
        # El peso sale del nombre: «Familia-700.woff2» es un peso; «Familia-100-900.woff2», variable; sin número, todos.
        m = re.search(r"-(\d{3})(?:-(\d{3}))?\.woff2$", os.path.basename(ruta))
        peso = f"{m.group(1)} {m.group(2)}" if m and m.group(2) else (m.group(1) if m else "100 900")
        css.append(f"@font-face{{font-family:'{familia}';src:url(data:font/woff2;base64,{b64}) format('woff2');"
                   f"font-weight:{peso};font-style:normal;font-display:block}}")
    return "\n".join(css)


if __name__ == "__main__":
    carpeta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "clientes", "nucleo-pilates")
    k = cargar(carpeta)
    k["logo"] = k["logo"][:80] + "…"
    k["simbolo"] = k["simbolo"][:60] + "…"
    k["fotos"] = {i: dict(f, ruta=os.path.relpath(f["ruta"], RAIZ)) for i, f in k["fotos"].items()}
    k["caras"] = [(f, os.path.relpath(r, RAIZ)) for f, r in k["caras"]]
    print(json.dumps(k, ensure_ascii=False, indent=2))
