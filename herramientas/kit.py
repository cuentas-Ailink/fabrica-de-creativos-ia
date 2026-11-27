#!/usr/bin/env python3
"""Lee el kit de marca de un cliente (kit.json) y lo deja en la forma que usan las plantillas.

Busca el kit en clientes/<cliente>/kit.json o en clientes/<cliente>/kit/kit.json (la carpeta «kit» tal cual
la entrega el sistema «Kit de marca IA», formato kit-de-marca/1: roles, tipografias, logo.archivos, voz).
También acepta kits hechos a mano: colores como {"rol": "#hex"}, {"rol": {"hex": …}} o una lista
[{"nombre", "hex", "rol"}]; nombres de rol en español o en inglés. Si falta un color, lo saca de los que hay.
Uso suelto:
    python3 herramientas/kit.py clientes/nucleo-pilates     → enseña el kit ya normalizado
"""
import base64, json, os, re, sys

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

# Fuentes que trae la fábrica (libres, licencia OFL). Si el kit pide otra y no trae el archivo, se usa la más parecida.
INCLUIDAS = {
    "fraunces": ("Fraunces", "fraunces.woff2", "serif"),
    "dm sans": ("DM Sans", "dmsans.woff2", "sans"),
    "instrument sans": ("Instrument Sans", "instrumentsans.woff2", "sans"),
    "geist": ("Geist", "geist.woff2", "sans"),
    "geist mono": ("Geist Mono", "geistmono.woff2", "mono"),
}
SERIF_POR_DEFECTO, SANS_POR_DEFECTO = "fraunces", "dm sans"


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


def _fuente(cfg, tipo, carpeta):
    """Devuelve (pila CSS, [(familia, ruta_woff2)])."""
    if isinstance(cfg, str):
        cfg = {"familia": cfg}
    cfg = cfg or {}
    familia = (cfg.get("familia") or cfg.get("family") or cfg.get("nombre") or "").strip()
    respaldo = cfg.get("respaldo") or cfg.get("fallback") or ("Georgia, serif" if tipo == "titulares" else "Helvetica, Arial, sans-serif")
    caras = []
    archivo = cfg.get("archivo") or cfg.get("file") or cfg.get("woff2")
    for base in (carpeta, RAIZ):
        if archivo and os.path.exists(os.path.join(base, archivo)):
            caras.append((familia or "Marca " + tipo, os.path.join(base, archivo)))
            break
    if not caras:
        clave = familia.lower()
        if clave not in INCLUIDAS:
            clave = SERIF_POR_DEFECTO if tipo == "titulares" and "sans" not in clave else SANS_POR_DEFECTO
        nombre, fichero, _ = INCLUIDAS[clave]
        if familia and familia.lower() != clave:
            respaldo = f"'{nombre}', {respaldo}"   # la pedida primero (por si está instalada), la incluida detrás
        else:
            familia = nombre
        caras.append((nombre, os.path.join(FUENTES, fichero)))
    return f"'{familia}', {respaldo}", caras


def _svg_de(lg, carpeta, claves):
    archivos = lg.get("archivos") if isinstance(lg.get("archivos"), dict) else {}
    for clave in claves:
        ruta = archivos.get(clave) or lg.get(clave)
        if isinstance(ruta, dict):
            ruta = ruta.get("archivo") or ruta.get("svg")
        if isinstance(ruta, str) and ruta.endswith(".svg"):
            for base in (carpeta, RAIZ):
                p = os.path.join(base, ruta)
                if os.path.exists(p):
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
    kit = json.load(open(ruta, encoding="utf-8"))
    marca = kit.get("marca") or {}
    if isinstance(marca, str):
        marca = {"nombre": marca}
    contacto = marca.get("contacto") or {}
    tipo = kit.get("tipografias") or kit.get("tipografia") or kit.get("fuentes") or kit.get("typography") or {}
    cfg_t = tipo.get("titulares") or tipo.get("titulos") or tipo.get("display") or tipo.get("headings")
    tit, caras_t = _fuente(cfg_t, "titulares", carpeta_kit)
    txt, caras_x = _fuente(tipo.get("texto") or tipo.get("cuerpo") or tipo.get("body"), "texto", carpeta_kit)
    ajustes = (cfg_t or {}).get("ajustes") if isinstance(cfg_t, dict) else None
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
    return {
        "nombre": marca.get("nombre") or kit.get("nombre") or os.path.basename(carpeta_cliente),
        "nombre_corto": marca.get("nombre_corto") or marca.get("nombre") or kit.get("nombre"),
        "usuario": usuario.lstrip("@"),
        "web": marca.get("web") or contacto.get("web", ""),
        "colores": colores,
        "nombres_colores": nombres,
        "fuentes": {"titulares": tit, "texto": txt, "ajustes_titulares": ajustes or '"opsz" 144'},
        "caras": caras_t + [c for c in caras_x if c not in caras_t],
        "logo": _logo(kit, carpeta_kit),
        "avatar": re.sub(r"<title>.*?</title>", "", avatar, flags=re.S) if avatar else "",
        "tono": voz,
        "lema": (kit.get("frases") or {}).get("lema", "") if isinstance(kit.get("frases"), dict) else "",
        "formato": kit.get("formato", "a mano"),
        "ejemplo": bool(kit.get("ejemplo")) or "ejemplo" in json.dumps(kit.get("marca", ""), ensure_ascii=False).lower(),
        "ruta": os.path.relpath(ruta, RAIZ),
    }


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
        css.append(f"@font-face{{font-family:'{familia}';src:url(data:font/woff2;base64,{b64}) format('woff2');"
                   f"font-weight:100 900;font-style:normal;font-display:block}}")
    return "\n".join(css)


if __name__ == "__main__":
    carpeta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "clientes", "nucleo-pilates")
    k = cargar(carpeta)
    k["logo"] = k["logo"][:80] + "…"
    k["caras"] = [(f, os.path.relpath(r, RAIZ)) for f, r in k["caras"]]
    print(json.dumps(k, ensure_ascii=False, indent=2))
