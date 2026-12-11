#!/usr/bin/env python3
"""Monta los vídeos 9:16 de un lote: la imagen la pone un clip o una foto, y encima, siempre del kit, el logo,
las letras, el precio y el cierre (con Remotion, en video/). La IA nunca escribe texto ni dibuja el logo.

Uso:
    python3 herramientas/video.py clientes/<cliente>                 → los vídeos del último lote que tenga videos.json
    python3 herramientas/video.py clientes/<cliente> --lote 2026-12-11
    python3 herramientas/video.py clientes/<cliente> --solo V01      → solo ese vídeo
    python3 herramientas/video.py clientes/<cliente> --comprobar     → revisa videos.json sin montar nada

Lee clientes/<cliente>/lotes/<fecha>/videos.json y deja cada vídeo en lotes/<fecha>/video/<id>.mp4, con una
imagen fija (<id>.jpg) y textos-de-los-videos.csv para Meta. La primera vez instala Remotion en video/ (npm, unos
200 MB) y necesita Node.js 18 o superior. Nada de esto es de pago ni lanza generaciones: los clips de IA se hacen
aparte, solo con el OK de una persona, y se guardan en clientes/<cliente>/videos/ con su CREDITOS.md.
"""
import csv, glob, html, json, os, re, shutil, subprocess, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
import revisar_lote
import seguro

RAIZ = kitmod.RAIZ
VIDEO = os.path.join(RAIZ, "video")
ANCHO, ALTO, FPS = 1080, 1920, 30
TIPOS = ("clip", "foto", "color")
POSICIONES = ("arriba", "centro", "abajo")
ZOOMS = ("entra", "sale", "golpe", "quieto")
ROLES = ("fondo", "texto", "primario", "secundario", "claro")
EXT_CLIP = (".mp4", ".mov", ".webm")
EXT_FOTO = (".jpg", ".jpeg", ".png", ".webp")
# Lo que dice un anuncio de vídeo que funciona: un mensaje, pocas palabras y que se entienda sin sonido.
MAX_PALABRAS_LINEA, MAX_PALABRAS_VIDEO, MIN_SEG, MAX_SEG = 9, 30, 4, 60


def carpeta_lote(carpeta_cliente, fecha=None):
    lotes = os.path.join(carpeta_cliente, "lotes")
    if fecha:
        c = fecha if os.path.isdir(fecha) else os.path.join(lotes, fecha)
        if not os.path.exists(os.path.join(c, "videos.json")):
            raise FileNotFoundError(f"No hay videos.json en {os.path.relpath(c, RAIZ)}.")
        return c
    if os.path.isdir(lotes):
        for d in sorted(os.listdir(lotes), reverse=True):
            if os.path.exists(os.path.join(lotes, d, "videos.json")):
                return os.path.join(lotes, d)
    raise FileNotFoundError(f"Ningún lote de {os.path.basename(carpeta_cliente)} tiene videos.json (escríbelo con la skill videos-9-16).")


def resolver(src, carpeta_cliente, kit):
    """Una foto del kit por su id, o una ruta dentro del cliente. Nunca un archivo de otro cliente."""
    if src in kit["fotos"]:
        return kit["fotos"][src]["ruta"], kit["fotos"][src]["foco"]
    ruta = os.path.normpath(os.path.join(carpeta_cliente, src))
    if not seguro.dentro_de(ruta, carpeta_cliente):
        raise ValueError(f"«{src}» no está en la carpeta del cliente: cada cliente, solo lo suyo.")
    return ruta, None


def textos_de(v):
    out = [l.get("texto", "") for e in v.get("escenas", []) for l in e.get("lineas", [])]
    c = v.get("cierre") or {}
    out += [c.get(k, "") for k in ("antetitulo", "titular", "precio", "cta", "pie")]
    a = v.get("anuncio") or {}
    out += [a.get(k, "") for k in ("texto_principal", "titular", "descripcion")]
    return [t for t in out if t]


def comprobar(videos, carpeta_cliente, kit):
    """Devuelve [(id, 'error'|'aviso', texto)]. Las cuentas las hace este programa, no la IA."""
    notas = []
    ruta_cliente = os.path.join(carpeta_cliente, "cliente.md")
    cliente_txt = open(ruta_cliente, encoding="utf-8").read() if os.path.exists(ruta_cliente) else ""
    precios_ok = set(re.findall(r"(\d+(?:[.,]\d+)?)\s*€", cliente_txt))
    vetadas = [w.lower() for w in (kit.get("tono") or {}).get("palabras_no", [])]
    vistos = set()
    if not isinstance(videos, list) or not videos:
        return [("videos.json", "error", "Tiene que ser una lista de vídeos: {\"videos\": [ … ]}.")]
    for v in videos:
        vid = str(v.get("id") or "?")
        nota = lambda nivel, txt: notas.append((vid, nivel, txt))
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", vid):
            nota("error", "Falta el id (V01, V02…) o lleva caracteres raros.")
        if vid in vistos:
            nota("error", "Id repetido.")
        vistos.add(vid)
        if v.get("angulo") not in revisar_lote.ANGULOS:
            nota("error", f"Ángulo «{v.get('angulo')}» desconocido: {', '.join(revisar_lote.ANGULOS)}.")
        escenas = v.get("escenas")
        if not isinstance(escenas, list) or not escenas:
            nota("error", "Faltan las escenas.")
            continue
        total, palabras, hay_ia = 0.0, 0, False
        for i, e in enumerate(escenas, 1):
            q = f"escena {i}"
            if e.get("tipo") not in TIPOS:
                nota("error", f"{q}: el tipo tiene que ser {', '.join(TIPOS)}.")
                continue
            d = e.get("dura")
            if not isinstance(d, (int, float)) or not 0.5 <= d <= 15:
                nota("error", f"{q}: «dura» va en segundos, de 0,5 a 15.")
                d = 0
            total += d or 0
            if e.get("posicion", "centro") not in POSICIONES:
                nota("error", f"{q}: la posición es {', '.join(POSICIONES)}.")
            if e.get("zoom", "quieto") not in ZOOMS:
                nota("error", f"{q}: el zoom es {', '.join(ZOOMS)}.")
            if e["tipo"] == "color" and e.get("fondo", "texto") not in ROLES:
                nota("error", f"{q}: el fondo es un color del kit: {', '.join(ROLES)}.")
            if e["tipo"] in ("clip", "foto"):
                try:
                    ruta, _ = resolver(str(e.get("src", "")), carpeta_cliente, kit)
                except ValueError as err:
                    nota("error", f"{q}: {err}")
                    continue
                ext = EXT_CLIP if e["tipo"] == "clip" else EXT_FOTO
                if not os.path.isfile(ruta):
                    nota("error", f"{q}: no encuentro «{e.get('src')}».")
                elif not ruta.lower().endswith(ext):
                    nota("error", f"{q}: «{e.get('src')}» no es {'un vídeo' if e['tipo'] == 'clip' else 'una foto'} ({', '.join(ext)}).")
                if e["tipo"] == "clip" and os.sep + "videos" + os.sep in ruta:
                    hay_ia = True
            for l in e.get("lineas") or []:
                t = str(l.get("texto", ""))
                n = len(re.findall(r"\w+", t.replace("*", "")))
                palabras += n
                if n > MAX_PALABRAS_LINEA and not l.get("cuerpo"):
                    nota("aviso", f"{q}: «{t[:50]}» tiene {n} palabras; en vídeo se leen 5 a 7 por golpe.")
                if not isinstance(l.get("desde"), (int, float)) or not 0 <= l["desde"] < (d or 99):
                    nota("error", f"{q}: «desde» de «{t[:40]}» tiene que caer dentro de la escena (0 a {d} s).")
                if t.count("*") % 2:
                    nota("error", f"{q}: «{t[:40]}» tiene un asterisco sin cerrar.")
        c = v.get("cierre") or {}
        if not c.get("titular") or not c.get("cta"):
            nota("error", "El cierre necesita titular y cta (la marca, el producto y qué hacer).")
        if c.get("foto"):
            try:
                ruta, _ = resolver(str(c["foto"]), carpeta_cliente, kit)
                if not os.path.isfile(ruta) or not ruta.lower().endswith(EXT_FOTO):
                    nota("error", f"cierre: no encuentro la foto «{c['foto']}».")
            except ValueError as err:
                nota("error", f"cierre: {err}")
        total += c.get("dura", 2.5) if isinstance(c.get("dura", 2.5), (int, float)) else 0
        if not MIN_SEG <= total <= MAX_SEG:
            nota("error", f"Dura {total:.1f} s: un anuncio de vídeo va de {MIN_SEG} a {MAX_SEG} s (lo que mejor funciona, 6 a 15).")
        elif total > 20:
            nota("aviso", f"Dura {total:.1f} s: los que mejor retienen van de 6 a 15 s.")
        if palabras > MAX_PALABRAS_VIDEO:
            nota("aviso", f"Lleva {palabras} palabras en pantalla: con más de {MAX_PALABRAS_VIDEO} ya no se lee sin pausar.")
        if escenas and escenas[0].get("lineas") and min(l.get("desde", 9) for l in escenas[0]["lineas"]) > 1:
            nota("aviso", "El gancho llega tarde: la primera frase tiene que salir antes del segundo 1.")
        todo = " ".join(textos_de(v))
        for patron, motivo in revisar_lote.VETADAS:
            m = re.search(patron, todo, re.I)
            if m:
                nota("error", f"«{m.group(0)}»: {motivo}")
        for w in vetadas:
            if re.search(r"\b" + re.escape(w) + r"\w*", todo, re.I):
                nota("error", f"Usa «{w}», que el cliente no quiere (kit → tono → palabras_no).")
        for p in set(re.findall(r"(\d+(?:[.,]\d+)?)\s*€", todo)):
            if p not in precios_ok:
                nota("error", f"El precio {p} € no está en cliente.md: no se inventan precios.")
        a = v.get("anuncio") or {}
        for campo, largo in revisar_lote.LARGOS.items():
            if len(a.get(campo, "")) > largo:
                nota("aviso", f"El {campo.replace('_', ' ')} del anuncio pasa de {largo} caracteres: Meta lo corta.")
        if a.get("cta") and a["cta"] not in revisar_lote.CTAS:
            nota("error", f"El botón «{a['cta']}» no es de Meta: {', '.join(revisar_lote.CTAS)}.")
        if hay_ia:
            if not v.get("ia"):
                nota("error", "Usa un clip de clientes/<cliente>/videos/ (hecho con IA): pon \"ia\": true para que nadie lo pase por grabado.")
            nota("aviso", "Lleva un clip hecho con IA: Meta puede marcarlo como «Hecho con IA». Sin caras generadas: como mucho manos, brazos o torso.")
        if not v.get("competencia"):
            nota("aviso", "Sin anuncio de referencia de la competencia (\"competencia\": [\"A8\"]): cada vídeo parte de uno ganador.")
        if v.get("ejemplo"):
            nota("aviso", v["ejemplo"] if isinstance(v["ejemplo"], str) else "Contenido de ejemplo.")
    return notas


def preparar_remotion():
    if not shutil.which("node") or not shutil.which("npm"):
        raise RuntimeError("Hace falta Node.js 18 o superior para montar los vídeos: nodejs.org/es/download (el instalador para Mac).")
    if not os.path.isdir(os.path.join(VIDEO, "node_modules", "remotion")):
        print("Instalando Remotion en video/ (solo la primera vez, unos minutos)…", flush=True)
        orden = ["npm", "ci", "--no-audit", "--no-fund"] if os.path.exists(os.path.join(VIDEO, "package-lock.json")) else ["npm", "install", "--no-audit", "--no-fund"]
        r = subprocess.run(orden, cwd=VIDEO, capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"No se pudo instalar Remotion: {(r.stderr or r.stdout)[-600:]}")


def props(v, carpeta_cliente, kit, publico, clave):
    """Las props de Remotion: copia los clips y fotos a video/public/<clave>/ y pone el kit entero."""
    dest = os.path.join(publico, clave)
    os.makedirs(dest, exist_ok=True)
    escenas = []
    for i, e in enumerate(v["escenas"]):
        x = {"tipo": e["tipo"], "dura": e["dura"], "posicion": e.get("posicion", "centro"), "zoom": e.get("zoom", "quieto"),
             "lineas": [{k: l[k] for k in ("texto", "desde", "hasta", "tamano", "cuerpo") if k in l} for l in e.get("lineas") or []]}
        for k_json, k_props in (("velocidad", "velocidad"), ("desde_clip", "desdeClip"), ("oscurecer", "oscurecer"), ("fondo", "fondo")):
            if k_json in e:
                x[k_props] = e[k_json]
        if e["tipo"] in ("clip", "foto"):
            ruta, foco = resolver(str(e["src"]), carpeta_cliente, kit)
            nombre = f"{i:02d}{os.path.splitext(ruta)[1].lower()}"
            shutil.copyfile(ruta, os.path.join(dest, nombre))
            x["src"] = f"{clave}/{nombre}"
            if e.get("foco") or foco:
                x["foco"] = e.get("foco") or foco
        escenas.append(x)
    c = dict(v["cierre"])
    if c.get("foto"):
        ruta, foco = resolver(str(c["foto"]), carpeta_cliente, kit)
        nombre = f"cierre{os.path.splitext(ruta)[1].lower()}"
        shutil.copyfile(ruta, os.path.join(dest, nombre))
        c["src"], c["foco"] = f"{clave}/{nombre}", c.get("foco") or foco or [0.5, 0.5]
    est = kit["estilo"]
    return {
        "ancho": ANCHO, "alto": ALTO, "fps": FPS,
        "css": kitmod.font_face_css(kit["caras"]),
        "colores": {"fondo": kit["colores"]["fondo"], "texto": kit["colores"]["texto"], "primario": kit["colores"]["primario"],
                    "secundario": kit["colores"].get("secundario") or kit["colores"]["primario"], "claro": kit["colores"].get("claro", "#FFFFFF")},
        "fuentes": {"titulares": kit["fuentes"]["titulares"], "texto": kit["fuentes"]["texto"],
                    "mayusculas": bool(est["titulares"].get("mayusculas")), "pesoTitulares": int(est["titulares"].get("peso", 700))},
        "logo": kit["logo"], "simbolo": kit.get("simbolo") or "", "marca": kit["nombre"],
        "escenas": escenas,
        "cierre": {"dura": c.get("dura", 2.5), **{k: c[k] for k in ("antetitulo", "titular", "precio", "cta", "pie", "src", "foco") if c.get(k)}},
    }


def montar(v, carpeta_cliente, kit, salida, navegador=None):
    publico = os.path.join(VIDEO, "public")
    clave = f"trabajo-{os.getpid()}-{v['id']}"
    os.makedirs(publico, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="video-")
    try:
        p = props(v, carpeta_cliente, kit, publico, clave)
        ruta_props = os.path.join(tmp, "props.json")
        seguro.escribir_json(ruta_props, p, ensure_ascii=False)
        mp4 = os.path.join(salida, f"{v['id']}.mp4")
        parcial = os.path.join(tmp, f"{v['id']}.mp4")
        extra = ["--browser-executable", navegador] if navegador else []
        npx = shutil.which("npx") or "npx"
        r = subprocess.run([npx, "remotion", "render", "src/index.ts", "Anuncio", parcial, f"--props={ruta_props}", "--codec=h264",
                            "--crf=21", "--log=error"] + extra, cwd=VIDEO, capture_output=True, text=True)
        if r.returncode or not os.path.exists(parcial):
            raise RuntimeError(f"Remotion no pudo montar {v['id']}: {(r.stderr or r.stdout)[-800:]}")
        shutil.move(parcial, mp4)
        # La imagen fija (para la galería y la miniatura): el fotograma del segundo 1, donde ya se lee el gancho.
        jpg = os.path.join(salida, f"{v['id']}.jpg")
        r = subprocess.run([npx, "remotion", "still", "src/index.ts", "Anuncio", jpg, f"--props={ruta_props}", "--frame=30",
                            "--image-format=jpeg", "--jpeg-quality=85", "--log=error"] + extra, cwd=VIDEO, capture_output=True, text=True)
        if r.returncode:
            print(f"  (sin imagen fija de {v['id']}: {(r.stderr or r.stdout)[-200:]})")
        return mp4
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(os.path.join(publico, clave), ignore_errors=True)


def hacer_csv(videos, salida, url):
    ruta = os.path.join(salida, "textos-de-los-videos.csv")
    with open(ruta, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["video", "archivo", "angulo", "texto_principal", "titular", "descripcion", "cta", "cta_meta", "url", "hecho_con_ia", "referencia"])
        for v in videos:
            a = v.get("anuncio") or {}
            w.writerow([v["id"], f"{v['id']}.mp4", v.get("angulo", ""), a.get("texto_principal", ""), a.get("titular", ""), a.get("descripcion", ""),
                        a.get("cta", ""), revisar_lote.CTAS.get(a.get("cta", ""), ""), url, "sí" if v.get("ia") else "no", " ".join(v.get("competencia") or [])])
    return ruta


def referencias(carpeta_cliente):
    """Los anuncios de la competencia del último estudio, por id (A1, A2…), para decir de cuál parte cada vídeo."""
    out = {}
    for ruta in sorted(glob.glob(os.path.join(carpeta_cliente, "competencia", "*", "anuncios.json"))):
        try:
            d = seguro.leer_json(ruta)
        except Exception:
            continue
        for a in (d.get("anuncios") if isinstance(d, dict) else d) or []:
            if isinstance(a, dict) and a.get("id"):
                out[a["id"]] = a
    return out


def hacer_pagina(datos, salida, carpeta_cliente, kit):
    """video/videos.html: los vídeos con su referencia y sus textos, para enseñarlos al cliente (se abre con doble clic)."""
    refs = referencias(carpeta_cliente)
    e = html.escape
    tarjetas = []
    for v in datos["videos"]:
        if not os.path.exists(os.path.join(salida, f"{v['id']}.mp4")):
            continue
        a = v.get("anuncio") or {}
        rs = "".join(f"<li><b>{e(refs[r].get('anunciante', r))}</b> · {e(refs[r].get('gancho', ''))} <span>({e(r)}, activo desde {e(refs[r].get('inicio') or '¿?')})</span></li>"
                     if r in refs else f"<li>{e(r)}</li>" for r in v.get("competencia") or [])
        tarjetas.append(f"""<article><video src="{e(v['id'])}.mp4" poster="{e(v['id'])}.jpg" controls muted loop playsinline preload="metadata"></video>
<div class="info"><p class="eti">{e(v['id'])} · {e(v.get('angulo', ''))}{' · <em>clip hecho con IA</em>' if v.get('ia') else ' · fotos reales'}</p>
<p class="idea">{e(v.get('idea', ''))}</p>{f'<p class="t">Parte de</p><ul>{rs}</ul>' if rs else ''}
<p class="t">Texto del anuncio</p><p>{e(a.get('texto_principal', ''))}</p><p class="peq"><b>{e(a.get('titular', ''))}</b> · {e(a.get('descripcion', ''))} · botón «{e(a.get('cta', ''))}»</p></div></article>""")
    c = kit["colores"]
    pagina = f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vídeos · {e(kit['nombre'])}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#f5f5f3;color:#17171a;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif}}
header{{padding:40px 32px 8px;max-width:1280px;margin:auto}}h1{{font-size:28px;margin:0 0 4px;letter-spacing:-.01em}}header p{{margin:0;color:#5b5b63}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:24px;padding:24px 32px 56px;max-width:1280px;margin:auto}}
article{{background:#fff;border:1px solid #e4e4e0;border-radius:14px;overflow:hidden}}video{{display:block;width:100%;aspect-ratio:9/16;background:{c['texto']}}}
.info{{padding:16px 18px 20px}}.info p{{margin:0 0 8px}}.eti{{font-size:13px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;color:#5b5b63}}
.eti em{{font-style:normal;color:#b4231b}}.idea{{font-size:15px}}.t{{font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;color:#5b5b63;margin-top:14px!important}}
ul{{margin:0 0 8px;padding-left:18px;font-size:14px}}li span{{color:#8a8a92}}.peq{{font-size:14px;color:#3b3b42}}</style></head><body>
<header><h1>Vídeos 9:16 · {e(kit['nombre'])}</h1><p>{e(datos.get('nota', ''))}</p></header><main>{''.join(tarjetas)}</main></body></html>"""
    seguro.escribir(os.path.join(salida, "videos.html"), pagina)


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    carpeta_cliente = os.path.abspath(args[0])
    fecha = args[args.index("--lote") + 1] if "--lote" in args else None
    solo = args[args.index("--solo") + 1] if "--solo" in args else None
    navegador = args[args.index("--navegador") + 1] if "--navegador" in args else os.environ.get("FABRICA_NAVEGADOR_VIDEO")
    lote_dir = carpeta_lote(carpeta_cliente, fecha)
    datos = seguro.leer_json(os.path.join(lote_dir, "videos.json"), "videos.json")
    videos = datos.get("videos") if isinstance(datos, dict) else None
    kit = kitmod.cargar(carpeta_cliente)
    notas = comprobar(videos, carpeta_cliente, kit)
    errores = [n for n in notas if n[1] == "error"]
    for vid, nivel, txt in notas:
        print(f"  {'✗' if nivel == 'error' else '·'} {vid}: {txt}")
    if errores:
        print(f"{len(errores)} errores en videos.json: corrígelos y vuelve a ejecutar.")
        return 1
    if "--comprobar" in args:
        print(f"videos.json bien: {len(videos)} vídeos, {len(notas)} avisos.")
        return 0
    if solo:
        videos = [v for v in videos if v["id"] == solo]
        if not videos:
            print(f"No hay ningún vídeo {solo}.")
            return 1
    preparar_remotion()
    salida = os.path.join(lote_dir, "video")
    os.makedirs(salida, exist_ok=True)
    t0 = time.time()
    for v in videos:
        t = time.time()
        mp4 = montar(v, carpeta_cliente, kit, salida, navegador)
        print(f"  ✓ {v['id']} → {os.path.relpath(mp4, RAIZ)} ({time.time() - t:.0f} s)", flush=True)
    todos = datos["videos"]
    hacer_csv(todos, salida, datos.get("url", ""))
    hacer_pagina(datos, salida, carpeta_cliente, kit)
    if os.path.exists(os.path.join(lote_dir, "galeria.html")) and os.path.exists(os.path.join(lote_dir, "lote.json")):
        import generar_lote   # la galería del lote enseña los vídeos en su pestaña «Vídeos»
        try:
            generar_lote.montar_galeria(lote_dir, os.path.join(lote_dir, "galeria.html"),
                                        tiempos=seguro.leer_json(os.path.join(lote_dir, "tiempos.json")) if os.path.exists(os.path.join(lote_dir, "tiempos.json")) else None)
            print("  · La galería del lote ya enseña los vídeos (pestaña «Vídeos»).")
        except (OSError, ValueError, seguro.DatosRotos) as e:
            print(f"  · No he podido poner los vídeos en la galería ({e}): vuelve a generar el lote.")
    print(f"{len(videos)} vídeos en {os.path.relpath(salida, RAIZ)} ({time.time() - t0:.0f} s), {len(notas)} avisos para una persona.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (FileNotFoundError, ValueError, RuntimeError, seguro.DatosRotos) as e:
        print(f"✗ {e}")
        sys.exit(1)
