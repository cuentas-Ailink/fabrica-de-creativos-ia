#!/usr/bin/env python3
"""Busca y baja fotos de banco libre (Openverse y, si no responde, Wikimedia Commons) con una licencia que
permita usarlas en un anuncio, y apunta su crédito en clientes/<cliente>/fotos/banco/CREDITOS.md.
Gratis y sin claves: nada de bancos de pago ni de imágenes generadas.

Uso:
    python3 herramientas/banco.py clientes/<cliente> buscar "brake disc" [--n 12] [--fuente openverse|commons] [--sitio flickr,wikimedia]
        → lista las fotos que se pueden usar (id, licencia, autor, tamaño) y deja una hoja de miniaturas en
          clientes/<cliente>/fotos/banco/.vistas/<busqueda>.jpg para mirarlas antes de elegir. Con --sitio, solo
          fotos de esos sitios de Openverse (útil si la red solo deja abrir algunos, por ejemplo flickr y wikimedia).
    python3 herramientas/banco.py clientes/<cliente> bajar <id> --nombre disco-freno
        → baja el original (JPG de 1920 a 2000 px por el lado largo, sin metadatos) a fotos/banco/disco-freno.jpg y
          añade su línea a CREDITOS.md (archivo, licencia, autor y enlace).
    <id> es el que da «buscar»: «ov:<id de Openverse>» o «wc:<id de página de Commons>».

Licencias que admite (uso comercial y sin obligar a compartir el anuncio con la misma licencia):
    CC0, dominio público (PDM, «Public domain») y CC BY (cualquier versión, con atribución).
Rechaza todo lo demás: NC (no comercial), ND (sin obras derivadas: un anuncio recorta y pone texto), SA
(compartir igual), GFDL, «todos los derechos reservados» o licencia desconocida. Y en Commons, las que llevan
avisos de marca registrada o de derechos de imagen de una persona.

Antes de usar una foto, mírala: un objeto, una herramienta, unas manos, un material o un ambiente; sin caras que
se reconozcan, sin logos de otros, y nunca presentada como del cliente («nuestro taller»). En el lote, el concepto
lleva "origen": "banco libre". Si el banco no se puede abrir, no se busca otro camino: las piezas salen sin foto.
"""
import html, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

AGENTE = "fabrica-de-creativos/1.0 (herramienta local de fotos libres)"
OPENVERSE = "https://api.openverse.org/v1/images/"
COMMONS = "https://commons.wikimedia.org/w/api.php"
LADO = 2000
ANCHO_COMMONS = 1920   # Commons solo sirve rápido sus tamaños estándar (330, 500, 960, 1280, 1920…)


class Bloqueado(Exception):
    pass


def pedir(url, binario=False, intento=0):
    """Pide una URL. Si el banco responde «demasiadas peticiones» o «prohibido», espera y vuelve a probar
    (5, 15 y 30 s); si sigue igual, lo da por bloqueado."""
    req = urllib.request.Request(url, headers={"User-Agent": AGENTE, "Accept": "*/*" if binario else "application/json"})
    sitio = urllib.parse.urlparse(url).netloc
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            datos = r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429, 503):
            esperas = (5, 15, 30)
            if intento < len(esperas):
                ra = (e.headers or {}).get("Retry-After") or ""
                espera = min(60, int(ra)) if ra.isdigit() else esperas[intento]   # el banco dice cuánto esperar
                print(f"  ({sitio} responde {e.code}; vuelvo a probar en {espera} s)", file=sys.stderr)
                time.sleep(espera)
                return pedir(url, binario, intento + 1)
            raise Bloqueado(f"{sitio} responde {e.code}")
        raise
    except urllib.error.URLError as e:
        raise Bloqueado(f"{sitio}: {e.reason}")
    return datos if binario else json.loads(datos)


# ── Licencias ────────────────────────────────────────────────────────────────────────────────────────────────

def licencia_valida(texto):
    """Devuelve el nombre normalizado de la licencia si se puede usar en un anuncio, o None."""
    t = (texto or "").strip().lower().replace("-", " ").replace("_", " ")
    t = re.sub(r"\s+", " ", t)
    if not t:
        return None
    if any(p in t.split() or p in t for p in (" nc", "nc ", "noncommercial", " nd", "nd ", "noderiv", " sa", "sa ", "sharealike", "share alike", "gfdl", "all rights", "copyright")):
        return None
    if t in ("cc0", "cc0 1.0", "cc zero") or t.startswith("cc0"):
        return "CC0"
    if t in ("pdm", "public domain", "pd", "dominio público", "public domain mark") or t.startswith("pd ") or t.startswith("public domain"):
        return "Dominio público"
    m = re.fullmatch(r"(?:cc )?by(?: (\d(?:\.\d)?))?", t)
    if m:
        return "CC BY" + (f" {m.group(1)}" if m.group(1) else "")
    return None


def limpio(s):
    s = re.sub(r"<[^>]+>", "", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip() or "Autor sin nombre"


# ── Fuentes ──────────────────────────────────────────────────────────────────────────────────────────────────

def ov_ficha(r):
    lic = licencia_valida(f"{r.get('license', '')} {r.get('license_version') or ''}".strip()) if r.get("license") not in ("pdm",) else "Dominio público"
    return {"id": "ov:" + r["id"], "titulo": limpio(r.get("title")), "autor": limpio(r.get("creator")),
            "licencia": lic, "licencia_texto": f"{r.get('license')} {r.get('license_version') or ''}".strip(),
            "enlace": r.get("foreign_landing_url") or r.get("url"), "original": r.get("url"),
            # la miniatura de Openverse gasta peticiones de su API; la foto de Flickr va directa
            "miniatura": r.get("url") if "staticflickr.com" in (r.get("url") or "") else (r.get("thumbnail") or r.get("url")), "ancho": r.get("width"), "alto": r.get("height"),
            "fuente": f"Openverse ({r.get('source') or r.get('provider')})", "avisos": ""}


SITIOS = ""   # --sitio flickr,wikimedia: solo fotos de esos sitios (si la red solo deja abrir algunos)


def ov_buscar(q, n):
    extra = {"source": SITIOS} if SITIOS else {}
    url = OPENVERSE + "?" + urllib.parse.urlencode({**extra, "q": q, "license": "cc0,pdm,by", "license_type": "commercial,modification",
                                                    "page_size": max(n, 20), "mature": "false", "category": "photograph"})
    return [ov_ficha(r) for r in pedir(url).get("results", [])]


def ov_uno(i):
    return ov_ficha(pedir(OPENVERSE + urllib.parse.quote(i) + "/"))


def wc_url(u):
    """Las miniaturas de Commons se sirven también desde upload.wikimedia.org (la misma ruta, sin parámetros)."""
    u = (u or "").split("?")[0]
    return u.replace("://thumb.wikimedia.org/", "://upload.wikimedia.org/")


def wc_ficha(p):
    ii = (p.get("imageinfo") or [{}])[0]
    em = ii.get("extmetadata") or {}
    g = lambda k: (em.get(k) or {}).get("value", "")
    lic_txt = g("LicenseShortName") or g("License")
    avisos = limpio(g("Restrictions")) if g("Restrictions") else ""
    lic = licencia_valida(lic_txt)
    if avisos and any(w in avisos.lower() for w in ("trademark", "personality", "insignia")):
        lic = None
    return {"id": f"wc:{p['pageid']}", "titulo": p.get("title", "").replace("File:", ""), "autor": limpio(g("Artist")),
            "licencia": lic, "licencia_texto": lic_txt, "enlace": ii.get("descriptionurl"),
            "original": wc_url(ii.get("thumburl") if (ii.get("width") or 0) > ANCHO_COMMONS else ii.get("url")),
            "miniatura": wc_url(re.sub(r"/\d+px-", "/330px-", ii.get("thumburl") or "") or ii.get("url")), "ancho": ii.get("width"), "alto": ii.get("height"),
            "fuente": "Wikimedia Commons", "avisos": avisos}


def wc_params(**kw):
    base = {"action": "query", "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": ANCHO_COMMONS, "format": "json"}
    base.update(kw)
    return COMMONS + "?" + urllib.parse.urlencode(base)


def wc_buscar(q, n):
    d = pedir(wc_params(generator="search", gsrsearch=f"{q} filetype:bitmap", gsrnamespace=6, gsrlimit=max(n, 20)))
    paginas = sorted((d.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    return [wc_ficha(p) for p in paginas if (p.get("imageinfo") or [{}])[0].get("mime") in ("image/jpeg", "image/png", "image/webp")]


def wc_uno(i):
    d = pedir(wc_params(pageids=i))
    return wc_ficha(next(iter(d["query"]["pages"].values())))


def buscar(q, n, fuente=None):
    errores = []
    for nombre, fn in (("openverse", ov_buscar), ("commons", wc_buscar)):
        if fuente and fuente != nombre:
            continue
        try:
            res = fn(q, n)
        except Bloqueado as e:
            errores.append(str(e))
            continue
        validas = [r for r in res if r["licencia"] and (r["ancho"] or 0) >= 900]
        if validas:
            return validas[:n], errores
        errores.append(f"{nombre}: nada con licencia válida y 900 px o más")
    return [], errores


# ── Órdenes ──────────────────────────────────────────────────────────────────────────────────────────────────

def hoja(fichas, destino):
    from PIL import Image, ImageDraw
    lado, cols = 300, 4
    filas = (len(fichas) + cols - 1) // cols
    h = Image.new("RGB", (cols * lado, filas * (lado + 34)), "white")
    d = ImageDraw.Draw(h)
    try:   # una letra con tildes; si no está, la de Pillow
        from PIL import ImageFont
        letra = ImageFont.truetype("DejaVuSans.ttf", 12)
    except Exception:
        letra = None
    for k, f in enumerate(fichas):
        x, y = (k % cols) * lado, (k // cols) * (lado + 34)
        try:
            time.sleep(1)
            im = Image.open(io.BytesIO(pedir(f["miniatura"], binario=True, intento=3))).convert("RGB")
            im.thumbnail((lado - 8, lado - 8))
            h.paste(im, (x + (lado - im.width) // 2, y + (lado - im.height) // 2))
        except Exception:
            d.text((x + 10, y + 10), "sin miniatura", fill="black")
        d.text((x + 6, y + lado + 4), f"{k + 1}. {f['id'][:28]}", fill="black", font=letra)
        d.text((x + 6, y + lado + 18), f"{f['licencia']} · {f['ancho']}x{f['alto']}", fill="gray", font=letra)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    h.save(destino, quality=82)


def slug(s):
    s = s.lower()
    for a, b in zip("áéíóúüñ", "aeiouun"):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "foto"


def creditos(carpeta):
    p = os.path.join(carpeta, "fotos", "banco", "CREDITOS.md")
    if not os.path.exists(p):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(
            "# Fotos de banco libre\n\n"
            "Fotos de bancos libres con licencia que permite usarlas en anuncios (CC0, dominio público o CC BY con "
            "atribución). **No son del negocio**: nunca se presentan como su local, su equipo, su trabajo ni sus "
            "clientes. Si la licencia pide atribución, se cita al autor (en el texto del anuncio o en la web).\n\n"
            "| Archivo | Licencia | Autor | Enlace | Fuente |\n| --- | --- | --- | --- | --- |\n")
    return p


def bajar(carpeta, ident, nombre):
    from PIL import Image
    fuente, _, i = ident.partition(":")
    f = {"ov": ov_uno, "wc": wc_uno}.get(fuente)
    if not f or not i:
        sys.exit(f"Id no válido: «{ident}». Usa el que da «buscar» (ov:… o wc:…).")
    ficha = f(i)
    if not ficha["licencia"]:
        sys.exit(f"No se puede usar: licencia «{ficha['licencia_texto'] or 'desconocida'}»{' · ' + ficha['avisos'] if ficha['avisos'] else ''}. "
                 "Solo CC0, dominio público o CC BY.")
    im = Image.open(io.BytesIO(pedir(ficha["original"], binario=True)))
    im = im.convert("RGB")
    im.thumbnail((LADO, LADO))
    archivo = slug(nombre) + ".jpg"
    destino = os.path.join(carpeta, "fotos", "banco", archivo)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    im.save(destino, quality=85, optimize=True)  # sin exif: Pillow no lo copia si no se pasa
    p = creditos(carpeta)
    lineas = [l for l in open(p, encoding="utf-8").read().splitlines() if not l.startswith(f"| {archivo} |")]
    lineas.append(f"| {archivo} | {ficha['licencia']} | {ficha['autor'].replace('|', '/')} | {ficha['enlace']} | {ficha['fuente']} |")
    open(p, "w", encoding="utf-8").write("\n".join(lineas) + "\n")
    print(f"✓ fotos/banco/{archivo} ({im.width}×{im.height}) · {ficha['licencia']} · {ficha['autor']}")
    print(f"  Apuntada en fotos/banco/CREDITOS.md. Mírala antes de usarla: sin caras ni logos de otros.")
    print(f"  Para recortarla: python3 herramientas/recortar.py {carpeta} fotos/banco/{archivo} --id {slug(nombre)}")


def main():
    a = sys.argv[1:]
    if len(a) < 3 or a[1] not in ("buscar", "bajar"):
        sys.exit(__doc__)
    carpeta, orden, valor = a[0].rstrip("/"), a[1], a[2]
    opc = lambda k, d=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else d
    if not os.path.isdir(carpeta):
        sys.exit(f"No existe {carpeta}")
    if orden == "bajar":
        nombre = opc("--nombre")
        if not nombre:
            sys.exit("Falta --nombre (por ejemplo, --nombre disco-freno).")
        try:
            bajar(carpeta, valor, nombre)
        except Bloqueado as e:
            sys.exit(f"El banco no se puede abrir ({e}). No se busca otro camino: las piezas salen sin foto y el resumen lo dice.")
        return
    global SITIOS
    SITIOS = opc("--sitio", "")
    n = int(opc("--n", 12))
    fichas, errores = buscar(valor, n, opc("--fuente"))
    for e in errores:
        print(f"  aviso: {e}", file=sys.stderr)
    if not fichas:
        sys.exit("Nada que se pueda usar. Si el banco no se puede abrir, las piezas salen sin foto (A a D) y el resumen lo dice.")
    for k, f in enumerate(fichas, 1):
        print(f"{k:>2}. {f['id']:<44} {f['licencia']:<16} {f['ancho']}×{f['alto']:<6} {f['autor'][:24]:<24} {f['fuente'][:26]:<26} {f['titulo'][:44]}")
    destino = os.path.join(carpeta, "fotos", "banco", ".vistas", slug(valor) + ".jpg")
    hoja(fichas, destino)
    print(f"\nMiniaturas: {destino}  (míralas: un objeto o un ambiente, sin caras ni logos de otros)")
    print(f"Para bajar una: python3 herramientas/banco.py {carpeta} bajar <id> --nombre <nombre-corto>")


if __name__ == "__main__":
    main()
