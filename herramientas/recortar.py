#!/usr/bin/env python3
"""Recorta el producto (u objeto) de una foto del cliente y lo deja con el fondo transparente, para los
lenguajes D (metáfora visual) y E (producto recortado sobre color). Gratis y en el ordenador: nada de
generaciones de pago ni de servicios de fuera.

Uso:
    python3 herramientas/recortar.py clientes/<cliente> <foto> [--id nombre] [--modelo MODELO]
    python3 herramientas/recortar.py clientes/<cliente> --revisar        → solo mide los recortes que ya hay
    <foto> es el id de la foto en el kit («muelles») o su ruta («fotos/muelles.jpg»).
Deja clientes/<cliente>/fotos/recortes/<id>.webp (recortado al objeto, con un margen pequeño). En el lote se cita
con "recorte": "<id>". Si ya hay un recorte con ese id (por ejemplo, un PNG repasado a mano), no lo pisa: usa --rehacer.

Cómo recorta, de mejor a más sencillo:
  1. rembg (libre, licencia MIT) con el modelo BiRefNet (licencia MIT), si está instalado: pip3 install "rembg[cpu]".
     La primera vez baja el modelo (a ~/.u2net o ~/.rembg) y después funciona sin internet. Modelos, probados con
     las fotos del ejemplo (muelles, toalla y calcetines, manos en la barra) sobre un color plano:
       birefnet-general-lite  por defecto: objeto entero y borde limpio; unos 8 s por foto y 220 MB de modelo.
       birefnet-general       el borde más fino (pelo, desenfoque), pero 970 MB y mucha memoria: solo en un
                              ordenador con 16 GB libres o más.
       isnet-general-use, u2net  los antiguos: rápidos, pero se dejan trozos (la barra, un calcetín) o un velo.
  2. A mano y también gratis, si el borde no queda bien (el programa lo avisa: «repasar recorte en Photoroom»):
     · Photoroom en la web (https://www.photoroom.com/es/tools/background-remover): subes la foto original,
       descargas el PNG y lo guardas como clientes/<cliente>/fotos/recortes/<id>.png. La web es gratis; su API es
       de pago y la fábrica no la usa.
     · Canva («Quitar fondo») o, en un Mac, Vista Previa → Herramientas → «Eliminar fondo» (o en Fotos: clic derecho
       → «Copiar sujeto»). Igual: el PNG a fotos/recortes/<id>.png.
     Después: python3 herramientas/recortar.py clientes/<cliente> fotos/recortes/<id>.png --id <id> --solo-ajustar
     (lo recorta al borde y lo mide). generar_lote.py usa el recorte que haya; si hay dos, el más reciente.
Nunca se usan servicios de pago ni APIs de imagen: ni para recortar ni para generar.
Mira siempre el recorte que sale: que no falte ni sobre nada.
"""
import io, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod

MODELO = "birefnet-general-lite"
AYUDA_SIN_REMBG = """No está rembg (el recortador libre). Dos caminos, los dos gratis:
  · Instálalo una vez: pip3 install "rembg[cpu]"   (la primera vez baja el modelo, unos 220 MB)
  · O a mano: sube la foto a https://www.photoroom.com/es/tools/background-remover (web gratis), a Canva («Quitar
    fondo») o, en un Mac, ábrela en Vista Previa → Herramientas → «Eliminar fondo». Guarda el PNG en
    fotos/recortes/<id>.png y ejecuta:
        python3 herramientas/recortar.py {cliente} fotos/recortes/<id>.png --id <id> --solo-ajustar"""


def calidad(im):
    """Mide el borde del recorte. Devuelve (nivel, motivo): «ok» o «repasar».
    Un buen recorte tiene un borde continuo y suave (una franja de semitransparencia de 1 a 3 px) y una sola pieza.
    Mal recorte: borde de escalera (sin semitransparencia), restos de fondo sueltos (muchas islas) o mucho velo
    semitransparente (sombra o fondo a medias)."""
    a = im.convert("RGBA").getchannel("A")
    a.thumbnail((600, 600))
    w, h = a.size
    px = a.load()
    solido = semi = borde = 0
    for y in range(h):
        for x in range(w):
            v = px[x, y]
            if v > 230:
                solido += 1
            elif v > 25:
                semi += 1
            if v > 127 and (x == 0 or y == 0 or x == w - 1 or y == h - 1 or min(px[x - 1, y], px[x + 1, y], px[x, y - 1], px[x, y + 1]) <= 127):
                borde += 1
    if not solido:
        return "repasar", "no queda nada del objeto"
    # islas: trozos sueltos de más del 0,2 % del objeto
    vistos, islas = set(), []
    for y in range(h):
        for x in range(w):
            if px[x, y] > 127 and (x, y) not in vistos:
                pila, n = [(x, y)], 0
                vistos.add((x, y))
                while pila:
                    cx, cy = pila.pop()
                    n += 1
                    for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                        if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in vistos and px[nx, ny] > 127:
                            vistos.add((nx, ny))
                            pila.append((nx, ny))
                islas.append(n)
    total = sum(islas)
    sueltas = [n for n in islas if total * 0.002 < n < total * 0.5]
    velo = semi / max(1, solido + semi)
    suave = semi / max(1, borde)
    if len(sueltas) > 3:
        return "repasar", f"{len(sueltas)} trozos sueltos (restos de fondo)"
    if velo > 0.18:
        return "repasar", f"el {round(velo * 100)} % del recorte es semitransparente (sombra o fondo a medias)"
    if suave < 0.35:
        return "repasar", "el borde sale en escalera"
    if borde > 4.5 * (solido ** 0.5) * 4:
        return "repasar", "el borde es muy irregular"
    return "ok", ""


def apuntar_calidad(carpeta, nombre, nivel, motivo):
    """Guarda la nota en fotos/recortes/calidad.json: la revisión del lote avisa de los que hay que repasar."""
    import json
    ruta = os.path.join(carpeta, "calidad.json")
    datos = json.load(open(ruta, encoding="utf-8")) if os.path.exists(ruta) else {}
    datos[nombre] = {"nivel": nivel, "motivo": motivo}
    json.dump(datos, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def revisar_carpeta(cliente):
    from PIL import Image
    carpeta = os.path.join(cliente, "fotos", "recortes")
    vistos = {}
    for f in sorted(os.listdir(carpeta)) if os.path.isdir(carpeta) else []:
        base, ext = os.path.splitext(f)
        if ext.lower() in (".webp", ".png"):
            ruta = os.path.join(carpeta, f)
            if base not in vistos or os.path.getmtime(ruta) > os.path.getmtime(vistos[base]):
                vistos[base] = ruta
    for base, ruta in vistos.items():
        nivel, motivo = calidad(Image.open(ruta))
        apuntar_calidad(carpeta, base, nivel, motivo)
        print(f"  {base}: {'bien' if nivel == 'ok' else 'repasar recorte en Photoroom (' + motivo + ')'}")
    return 0


def ajustar(im, margen=0.04, lado=1400):
    """Recorta al objeto (lo que no es transparente), deja un margen pequeño y limita el lado mayor."""
    from PIL import Image
    im = im.convert("RGBA")
    caja = im.getchannel("A").point(lambda a: 255 if a > 24 else 0).getbbox()
    if caja:
        x0, y0, x1, y1 = caja
        m = round(max(x1 - x0, y1 - y0) * margen)
        im = im.crop((max(0, x0 - m), max(0, y0 - m), min(im.width, x1 + m), min(im.height, y1 + m)))
    if max(im.size) > lado:
        k = lado / max(im.size)
        im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    return im


def guardar(im, destino):
    """WebP con transparencia: pesa unas diez veces menos que un PNG y Chrome lo lee igual."""
    im.save(destino, "WEBP", quality=86, method=6)


def main():
    args = sys.argv[1:]
    if len(args) < 2 or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cliente, foto = os.path.abspath(args[0]), args[1]
    if foto == "--revisar":
        return revisar_carpeta(cliente)
    modelo = args[args.index("--modelo") + 1] if "--modelo" in args else MODELO
    k = kitmod.cargar(cliente)
    origen = (k.get("fotos") or {}).get(foto, {}).get("ruta")
    for r in (foto, os.path.join(cliente, foto), os.path.join(cliente, "fotos", foto)):
        for e in ("", ".jpg", ".jpeg", ".png", ".webp"):
            if not origen and os.path.isfile(r + e):
                origen = r + e
    if not origen:
        sys.exit(f"No encuentro la foto «{foto}» en el kit ni en {cliente}/fotos.")
    nombre = args[args.index("--id") + 1] if "--id" in args else os.path.splitext(os.path.basename(foto))[0]
    destino = os.path.join(cliente, "fotos", "recortes", nombre + ".webp")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    try:
        from PIL import Image
    except ImportError:
        sys.exit("Falta Pillow (pip3 install pillow).\n" + AYUDA_SIN_REMBG.format(destino=os.path.relpath(destino, kitmod.RAIZ), cliente=os.path.relpath(cliente, kitmod.RAIZ)))
    def informe(im):
        nivel, motivo = calidad(im)
        apuntar_calidad(os.path.dirname(destino), nombre, nivel, motivo)
        return " Borde: bien." if nivel == "ok" else f" Borde dudoso ({motivo}): repasar recorte en Photoroom (web gratis) y guardarlo como fotos/recortes/{nombre}.png."
    if "--solo-ajustar" in args:
        im = ajustar(Image.open(origen))
        guardar(im, destino)
        print(f"Listo: {os.path.relpath(destino, kitmod.RAIZ)}." + informe(im))
        return 0
    ya = [destino[:-5] + e for e in (".webp", ".png") if os.path.isfile(destino[:-5] + e)]
    if ya and "--rehacer" not in args:
        print(f"Ya hay un recorte «{nombre}» ({os.path.relpath(ya[0], kitmod.RAIZ)}): no lo piso. Para hacerlo de nuevo, añade --rehacer.")
        return 0
    try:
        from rembg import new_session, remove
    except ImportError:
        print(AYUDA_SIN_REMBG.format(destino=os.path.relpath(destino, kitmod.RAIZ), cliente=os.path.relpath(cliente, kitmod.RAIZ)))
        return 1
    sesion = new_session(modelo)
    foto_rgb = Image.open(origen).convert("RGB")
    foto_rgb.thumbnail((2000, 2000))
    sin_fondo = remove(foto_rgb, session=sesion)
    im = ajustar(sin_fondo)
    guardar(im, destino)
    print(f"Listo: {os.path.relpath(destino, kitmod.RAIZ)} (modelo {modelo}).{informe(im)} Míralo antes de usarlo: que no falte ni sobre nada.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
