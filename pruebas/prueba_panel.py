#!/usr/bin/env python3
"""Prueba del panel de punta a punta, con Claude y Meta simulados. No toca la fábrica de verdad ni internet de pago:
trabaja en una copia temporal, y Claude y Meta son dos servidores falsos en este ordenador.

Uso:
    python3 pruebas/prueba_panel.py            → con los PNG (Playwright o Chrome, si los hay)
    python3 pruebas/prueba_panel.py --rapida   → sin PNG (lo que usa comprobar.py: unos segundos)

Qué comprueba:
 1. Seguridad: el panel solo atiende a este ordenador (Host), las peticiones que cambian algo necesitan su cabecera
    y venir del propio panel, y nunca enseña ajustes/ ni archivos ocultos.
 2. Claude: una clave mal copiada se rechaza sin llamar a nadie; una buena se comprueba y se guarda solo para tu
    usuario (permisos 600), y el panel nunca la devuelve entera. «Con la app» no guarda ninguna clave.
 3. Un cliente nuevo desde el panel (con logo PNG y una foto): carpeta, kit, ficha y logo válidos, sin pisar a nadie.
 4. La oferta: se cambia y avisa si lleva un precio que no está en la ficha.
 5. Escribir el lote con la clave: Claude (falso) escribe un lote con un precio inventado, la revisión lo pilla,
    se lo devuelve a Claude y la segunda versión sale sin errores. Queda el coste medido.
 6. Meta: el token se comprueba y trae las cuentas; la cuenta del cliente se elige; los resultados se bajan al CSV
    (sin repetir días si se bajan dos veces) y medir.py los lee. El token nunca sale del panel.
Sale con 0 si todo va bien.
"""
import base64, glob, http.client, http.server, json, os, shutil, socket, struct, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request, zlib

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAPIDA = "--rapida" in sys.argv
fallos = []
CLAVE = "sk-ant-api03-prueba-" + "x" * 40 + "FIN1"
TOKEN = "EAAprueba" + "y" * 60 + "TOK9"


def ok(msg):
    print(f"  ok     {msg}")


def mal(msg):
    fallos.append(msg)
    print(f"  FALLO  {msg}")


def comprobar(cond, msg):
    (ok if cond else mal)(msg)
    return cond


def puerto():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def png_pequeno(color=(232, 64, 42)):
    """Un PNG de 8×8 con fondo transparente y un cuadrado de color (sin librerías)."""
    filas = b""
    for y in range(8):
        filas += b"\x00" + b"".join(bytes(color + ((255,) if 2 <= x <= 5 and 2 <= y <= 5 else (0,))) for x in range(8))
    def trozo(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 8, 6, 0, 0, 0))
            + trozo(b"IDAT", zlib.compress(filas)) + trozo(b"IEND", b""))


# ─── Claude y Meta falsos ───────────────────────────────────────────────────────────────────────────

class Falsos:
    lote = None            # el lote que «escribe» Claude
    llamadas_claude = []   # cuerpos recibidos
    llamadas_meta = []     # rutas recibidas


class ClaudeFalso(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        cuerpo = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        Falsos.llamadas_claude.append({"cabeceras": {k.lower(): v for k, v in self.headers.items()}, "cuerpo": cuerpo})
        if self.headers.get("x-api-key") != CLAVE:
            return self._json(401, {"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}})
        if not cuerpo.get("stream"):
            return self._json(200, {"type": "message", "content": [{"type": "text", "text": "hola"}], "usage": {"input_tokens": 10, "output_tokens": 2}})
        sistema = json.dumps(cuerpo.get("system", []), ensure_ascii=False)
        if "sacas la ficha" in sistema:   # «Ya tiene su marca»: devuelve la ficha leída
            Falsos.ficha_pedida = cuerpo
            ficha = {"nombre": "Pizzería Forno", "perfil": "restaurante-cafeteria", "que_hace": "Pizza napolitana al horno de leña.",
                     "precios": [{"que": "Margarita", "precio": "9,50", "condiciones": ""}], "colores": {"fondo": "#fff8ee", "texto": "#1A1A1A", "primario": "C8102E", "acento": "#zzz"},
                     "letras": "archivo", "caracter": "cercano", "trato": "tu", "imagenes": [{"n": 1, "uso": "logo", "alt": "logo"}, {"n": 2, "uso": "foto", "alt": "una pizza"}],
                     "faltan": ["dirección"], "notas": "Colores sacados del logo."}
            texto = "```json\n" + json.dumps(ficha, ensure_ascii=False) + "\n```"
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.end_headers()
            for nombre, d in [("message_start", {"type": "message_start", "message": {"usage": {"input_tokens": 3000}}}),
                              ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": texto}}),
                              ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 400}})]:
                self.wfile.write(f"event: {nombre}\ndata: {json.dumps(d, ensure_ascii=False)}\n\n".encode())
            return
        # Primera vez: un lote con un precio inventado. Cuando le devuelven los errores: el lote bueno.
        lote = json.loads(json.dumps(Falsos.lote))
        if len(cuerpo.get("messages", [])) == 1:
            c = lote["creativos"][0]
            c["anuncio"]["texto_principal"] = c["anuncio"]["texto_principal"] + " Ahora por 99,99 €."
        else:
            lote.setdefault("revision_claude", []).append({"id": lote["creativos"][0]["id"], "campo": "anuncio.texto_principal",
                                                           "antes": "… 99,99 €", "despues": "sin ese precio", "motivo": "precio que no está en la ficha"})
        texto = "Aquí está el lote.\n```json\n" + json.dumps(lote, ensure_ascii=False, indent=1) + "\n```\n"
        eventos = [("message_start", {"type": "message_start", "message": {"usage": {"input_tokens": 1200, "cache_read_input_tokens": 9000}}}),
                   ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking", "thinking": ""}}),
                   ("content_block_stop", {"type": "content_block_stop", "index": 0}),
                   ("content_block_start", {"type": "content_block_start", "index": 1, "content_block": {"type": "text", "text": ""}})]
        for i in range(0, len(texto), 700):
            eventos.append(("content_block_delta", {"type": "content_block_delta", "index": 1, "delta": {"type": "text_delta", "text": texto[i:i + 700]}}))
        eventos += [("content_block_stop", {"type": "content_block_stop", "index": 1}),
                    ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 5000}}),
                    ("message_stop", {"type": "message_stop"})]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for nombre, d in eventos:
            self.wfile.write(f"event: {nombre}\ndata: {json.dumps(d, ensure_ascii=False)}\n\n".encode())
            self.wfile.flush()

    def _json(self, codigo, d):
        datos = json.dumps(d).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)


class MetaFalso(ClaudeFalso):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(u.query))
        Falsos.llamadas_meta.append(u.path)
        if self.command != "GET" or q.get("access_token") != TOKEN:
            return self._json(400, {"error": {"message": "Invalid OAuth access token.", "type": "OAuthException", "code": 190}})
        if u.path == "/v26.0/me":
            return self._json(200, {"id": "1", "name": "Usuario del sistema de prueba"})
        if u.path == "/v26.0/me/adaccounts":
            if q.get("after") != "p2":
                return self._json(200, {"data": [{"account_id": "111", "name": "Cuenta uno", "currency": "EUR", "account_status": 1}],
                                        "paging": {"cursors": {"after": "p2"}, "next": "https://graph/siguiente"}})
            return self._json(200, {"data": [{"account_id": "222", "name": "Cuenta dos", "currency": "EUR", "account_status": 2}]})
        if u.path == "/v26.0/act_111/insights":
            dias = ["2026-12-01", "2026-12-02", "2026-12-03"]
            datos = []
            for n, nombre in enumerate(["C01 · cuadrado", "C02 · historia"]):
                for d in dias:
                    datos.append({"date_start": d, "ad_id": f"9{n}", "ad_name": nombre, "spend": "4.50", "impressions": "1500",
                                  "inline_link_clicks": "30", "frequency": "1.2",
                                  "actions": [{"action_type": "onsite_conversion.messaging_conversation_started_7d", "value": str(3 - n)}]})
            return self._json(200, {"data": datos})
        return self._json(404, {"error": {"message": "no", "code": 803}})

    def do_POST(self):
        self.do_GET()


def servir(clase):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), clase)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


# ─── El panel ───────────────────────────────────────────────────────────────────────────────────────

class Panel:
    def __init__(self, puerto_):
        self.base = f"http://127.0.0.1:{puerto_}"

    def pedir(self, ruta, cuerpo=None, cabeceras=None, host=None):
        cab = {"Host": host or self.base[7:]}
        datos = None
        if cuerpo is not None:
            datos = json.dumps(cuerpo).encode()
            cab.update({"Content-Type": "application/json", "X-Fabrica": "1"})
        cab.update(cabeceras or {})
        req = urllib.request.Request(self.base + ruta, data=datos, headers=cab, method="POST" if datos is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def json(self, ruta, cuerpo=None):
        cod, datos = self.pedir(ruta, cuerpo)
        try:
            return cod, json.loads(datos)
        except ValueError:
            return cod, {"crudo": datos[:300]}

    def esperar(self, tid, limite=600):
        t0 = time.time()
        while time.time() - t0 < limite:
            _, t = self.json(f"/api/tareas/{tid}")
            if t.get("estado") != "en-marcha":
                return t
            time.sleep(0.3)
        return {"estado": "colgada", "lineas": []}


def main():
    print(f"Prueba del panel con Claude y Meta simulados ({'rápida, sin PNG' if RAPIDA else 'con PNG'})")
    tmp = tempfile.mkdtemp(prefix="fabrica-panel-")
    claude, meta, proc = servir(ClaudeFalso), servir(MetaFalso), None
    try:
        copia = os.path.join(tmp, "fabrica")
        shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns(".git", "capturas", "tandas", "__pycache__", ".generando*", "ajustes",
                                                                   ".herramientas", "rutina.txt", "fabrica-prueba-*"))
        p = puerto()
        env = dict(os.environ, FABRICA_PRUEBAS="1", FABRICA_PUERTO=str(p),
                   FABRICA_URL_CLAUDE=f"http://127.0.0.1:{claude.server_port}", FABRICA_URL_META=f"http://127.0.0.1:{meta.server_port}")
        if RAPIDA:
            env["FABRICA_MOTOR"] = "ninguno"
        proc = subprocess.Popen([sys.executable, "herramientas/panel.py", "--sin-abrir"], cwd=copia, env=env,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        panel = Panel(p)
        for _ in range(100):
            try:
                if panel.pedir("/api/estado")[0] == 200:
                    break
            except OSError:
                pass
            time.sleep(0.1)
        cod, est = panel.json("/api/estado")
        if not comprobar(cod == 200 and "ordenador" in est, "El panel arranca y responde"):
            return 1

        # 1. Seguridad
        comprobar(panel.pedir("/api/estado", host="evil.example")[0] == 403, "Seguridad: otro Host → 403 (nada de DNS rebinding)")
        comprobar(panel.pedir("/api/rutina", {"rutina": "x"}, cabeceras={"X-Fabrica": "0"})[0] == 403, "Seguridad: sin la cabecera del panel → 403")
        comprobar(panel.pedir("/api/rutina", {"rutina": "x"}, cabeceras={"Origin": "https://evil.example"})[0] == 403, "Seguridad: desde otra web → 403")
        os.makedirs(os.path.join(copia, "ajustes"), exist_ok=True)
        with open(os.path.join(copia, "ajustes", "nota.txt"), "w") as f:
            f.write("privado")
        bloqueadas = ["/ver/ajustes/nota.txt", "/ver/herramientas/panel.py", "/ver/clientes/../ajustes/nota.txt",
                      "/ver/clientes/%2e%2e/ajustes/nota.txt", "/panel/../ajustes/nota.txt", "/fuentes/../../ajustes/nota.txt"]
        comprobar(all(panel.pedir(r)[0] == 404 for r in bloqueadas), "Seguridad: ajustes/, herramientas/ y rutas con «..» no se sirven")
        comprobar(panel.pedir("/ver/DEMO.html")[0] == 200, "La demo se ve desde el panel")

        # 2. Claude
        n = len(Falsos.llamadas_claude)
        cod, r = panel.json("/api/claude", {"modo": "clave", "clave": "hola que tal"})
        comprobar(cod == 400 and "sk-ant-" in r.get("error", "") and len(Falsos.llamadas_claude) == n, "Claude: una clave mal copiada se rechaza sin llamar a nadie")
        cod, r = panel.json("/api/claude", {"modo": "clave", "clave": "sk-ant-api03-mala-" + "z" * 30})
        comprobar(cod == 400 and "no vale" in r.get("error", ""), "Claude: una clave que no vale se explica en español")
        cod, r = panel.json("/api/claude", {"modo": "clave", "clave": "  " + CLAVE + "\n"})
        comprobar(cod == 200 and r.get("claude", {}).get("modo") == "clave" and r["claude"].get("termina") == "FIN1", "Claude: la clave buena se comprueba y se guarda")
        ruta_aj = os.path.join(copia, "ajustes", "conexiones.json")
        comprobar(os.path.exists(ruta_aj) and (os.stat(ruta_aj).st_mode & 0o777) == 0o600, "Claude: ajustes/conexiones.json solo para tu usuario (600)")
        _, crudo = panel.pedir("/api/estado")
        comprobar(CLAVE.encode() not in crudo and CLAVE[:24].encode() not in crudo, "Claude: el panel nunca devuelve la clave")
        cab = Falsos.llamadas_claude[-1]["cabeceras"]
        comprobar(cab.get("anthropic-version") == "2026-10-21", "Claude: llama con la versión de la API de hoy")

        # 3. Cliente nuevo
        logo = "data:image/png;base64," + base64.b64encode(png_pequeno()).decode()
        foto = "data:image/png;base64," + base64.b64encode(png_pequeno((40, 40, 40))).decode()
        alta = {"nombre": "Bar La Prueba", "que_hace": "Tapas y vermut en el barrio.", "tipo": "generico", "donde": "Calle Mayor 1, Valencia",
                "contacto": "WhatsApp 600 000 000", "precios": [{"que": "Vermut con tapa", "precio": "4,5", "condiciones": "de lunes a jueves"},
                                                              {"que": "Menú del día", "precio": "12,90 €"}],
                "oferta": "Vermut con tapa a 4,50 €, de lunes a jueves.", "datos": "Abierto desde 1998",
                "colores": {"fondo": "#F7EFE2", "texto": "#17130F", "primario": "#FFB21A", "acento": "#E8402A"},
                "letras": "archivo", "caracter": "contundente", "logo": {"nombre": "logo.png", "datos": logo},
                "fotos": [{"nombre": "barra.png", "datos": foto, "alt": "La barra con vermut"}], "trato": "tú",
                "palabras_si": "vermut, barrio", "palabras_no": "gourmet"}
        cod, r = panel.json("/api/cliente", alta)
        t = panel.esperar(r.get("tarea", "")) if cod == 200 else {"estado": "error", "lineas": [str(r)]}
        cdir = os.path.join(copia, "clientes", "bar-la-prueba")
        if comprobar(t["estado"] == "hecho" and os.path.isdir(cdir), f"Cliente nuevo: dado de alta desde el panel ({t['lineas'][-1] if t['lineas'] else ''})"):
            sys.path.insert(0, os.path.join(copia, "herramientas"))
            import validar
            _, errs = validar.validar_cliente(cdir)
            comprobar(not errs, f"Cliente nuevo: kit, ficha, logo y fotos válidos {errs or ''}")
            ficha = open(os.path.join(cdir, "cliente.md"), encoding="utf-8").read()
            comprobar("4,50 €" in ficha and "12,90 €" in ficha and "## La oferta de este lote" in ficha, "Cliente nuevo: precios normalizados en la ficha")
            svg = open(os.path.join(cdir, "logo.svg"), encoding="utf-8").read()
            comprobar("<svg" in svg and "mask" in svg, "Cliente nuevo: el logo PNG pasa a SVG que toma el color de la pieza")
        cod, r = panel.json("/api/cliente", alta)
        t = panel.esperar(r.get("tarea", "")) if cod == 200 else {"estado": "error", "lineas": []}
        comprobar(t["estado"] == "error" and not os.path.exists(os.path.join(copia, "clientes", "bar-la-prueba-2")),
                  "Cliente nuevo: el mismo nombre otra vez no pisa ni duplica")

        # 3b. «Ya tiene su marca»: Claude lee sus archivos y devuelve la ficha para revisarla
        archivos = [{"nombre": "presentacion.txt", "datos": "data:text/plain;base64," + base64.b64encode("Pizzería Forno. Margarita 9,50 €".encode()).decode()},
                    {"nombre": "logo.png", "datos": logo}, {"nombre": "pizza.png", "datos": foto}]
        cod, r = panel.json("/api/cliente/leer", {"archivos": [{"nombre": "carta.doc", "datos": logo}]})
        comprobar(cod == 400 and "PDF" in r.get("error", ""), "Ya tiene su marca: un .doc antiguo se rechaza con una salida clara")
        cod, r = panel.json("/api/cliente/leer", {"archivos": archivos})
        t = panel.esperar(r.get("tarea", "")) if cod == 200 else {"estado": "error", "lineas": [str(r)], "resultado": {}}
        f = t.get("resultado") or {}
        usos = {i["nombre"]: i["uso"] for i in f.get("imagenes", [])}
        comprobar(t["estado"] == "hecho" and f.get("nombre") == "Pizzería Forno" and f["colores"]["primario"] == "#C8102E" and f["colores"]["acento"] == ""
                  and usos == {"logo.png": "logo", "pizza.png": "foto"} and f["precios"][0]["precio"] == "9,50",
                  f"Ya tiene su marca: Claude rellena la ficha, logo y foto ({' / '.join(t['lineas'][-2:])})")
        bloques = (getattr(Falsos, "ficha_pedida", {}) or {}).get("messages", [{}])[0].get("content", [])
        comprobar(sum(1 for b in bloques if b.get("type") == "image") == 2 and any("9,50" in (b.get("text") or "") for b in bloques),
                  "Ya tiene su marca: a Claude le llegan el texto y las dos imágenes")
        cod, r = panel.json("/api/cliente/entrada", {"archivos": archivos})
        ent = os.path.join(copia, r.get("carpeta", "nada"))
        comprobar(cod == 200 and r.get("carpeta", "").startswith("entrada/") and sorted(os.listdir(ent)) == ["logo.png", "pizza.png", "presentacion.txt"],
                  "Sin clave: los archivos se guardan en entrada/ para la app de Claude")

        # 3c. Vídeos: el panel da los trozos que pide Safari (Range)
        mp4 = sorted(glob.glob(os.path.join(copia, "clientes", "mala-pinta", "lotes", "*", "video", "V01.mp4")))
        if mp4:
            rel = os.path.relpath(mp4[-1], copia).replace(os.sep, "/")
            c = http.client.HTTPConnection("127.0.0.1", p, timeout=10)
            c.request("GET", "/ver/" + rel, headers={"Range": "bytes=0-99", "Host": f"127.0.0.1:{p}"})
            rr = c.getresponse(); cuerpo_v = rr.read()
            comprobar(rr.status == 206 and len(cuerpo_v) == 100 and rr.getheader("Content-Range", "").startswith("bytes 0-99/"), "Vídeos: el panel sirve trozos (Range) para que Safari los reproduzca")
        _, est = panel.json("/api/estado")
        comprobar("videos" in est["ordenador"], "Tu ordenador: dice si están Node.js y Remotion para los vídeos")

        # 4. Oferta
        cod, r = panel.json("/api/cliente/oferta", {"cliente": "bar-la-prueba", "oferta": "Menú del día a 12,90 € y vermut a 3 €."})
        comprobar(cod == 200 and "3 €" in r.get("aviso", "") and "12,90" not in r.get("aviso", ""), "Oferta: avisa del precio que no está en la ficha")
        cod, r = panel.json("/api/cliente/oferta", {"cliente": "nucleo-pilates/../bar-la-prueba", "oferta": "x"})
        comprobar(cod == 400, "Oferta: un nombre de cliente raro se rechaza")

        # 5. Escribir el lote con la clave (sobre un cliente de ejemplo con oferta y fotos)
        ejemplo = os.path.join(copia, "clientes", "nucleo-pilates")
        ultimo = sorted(d for d in os.listdir(os.path.join(ejemplo, "lotes")) if d[:2] == "20")[-1]
        Falsos.lote = json.load(open(os.path.join(ejemplo, "lotes", ultimo, "lote.json"), encoding="utf-8"))
        Falsos.lote.pop("revision_claude", None)
        antes = set(os.listdir(os.path.join(ejemplo, "lotes")))
        n = len(Falsos.llamadas_claude)
        cod, r = panel.json("/api/lote/escribir", {"cliente": "nucleo-pilates"})
        t = panel.esperar(r.get("tarea", "")) if cod == 200 else {"estado": "error", "lineas": [str(r)]}
        nuevos = sorted(set(os.listdir(os.path.join(ejemplo, "lotes"))) - antes)
        llamadas = Falsos.llamadas_claude[n:]
        if comprobar(t["estado"] == "hecho" and len(nuevos) == 1, f"Lote con la clave: escrito y generado ({' / '.join(t['lineas'][-3:])})"):
            ldir = os.path.join(ejemplo, "lotes", nuevos[0])
            comprobar(len(llamadas) == 2 and any("99,99" in x for x in t["lineas"] + [json.dumps(llamadas[1]["cuerpo"], ensure_ascii=False)]),
                      "Lote con la clave: la revisión pilla el precio inventado y Claude lo corrige en la segunda vuelta")
            primero = llamadas[0]["cuerpo"] if llamadas else {}
            comprobar(primero.get("thinking") == {"type": "adaptive"} and primero.get("stream") is True and primero.get("fallbacks") == "default"
                      and any(b.get("cache_control") for b in primero.get("system", [])), "Lote con la clave: pensamiento adaptativo, streaming y caché del sistema")
            lote = json.load(open(os.path.join(ldir, "lote.json"), encoding="utf-8"))
            comprobar("99,99" not in json.dumps(lote["creativos"], ensure_ascii=False) and lote.get("revision_claude") and lote["cliente"] == "nucleo-pilates",
                      "Lote con la clave: el lote final no tiene el precio y apunta la corrección")
            gasto = json.load(open(os.path.join(ldir, "escrito-con-api.json"), encoding="utf-8"))
            comprobar(gasto.get("coste_aproximado", 0) > 0 and gasto["uso"].get("output_tokens") == 10000, "Lote con la clave: queda el coste medido")
            comprobar(os.path.exists(os.path.join(ldir, "galeria.html")) and os.path.exists(os.path.join(ldir, "textos-del-anuncio.csv")),
                      "Lote con la clave: galería y CSV para Meta")
            if not RAPIDA:
                pngs = [f for _, _, fs in os.walk(ldir) for f in fs if f.endswith(".png")]
                comprobar(len(pngs) >= 20, f"Lote con la clave: {len(pngs)} PNG")
            _, est = panel.json("/api/estado")
            nucleo = next((c for c in est["clientes"] if c["carpeta"] == "nucleo-pilates"), {})
            comprobar(any(l["fecha"] == nuevos[0] and l.get("coste") for l in nucleo.get("lotes", [])), "Lote con la clave: el panel enseña el lote y su coste")

        # 6. Meta
        cod, r = panel.json("/api/meta", {"token": "EAAmalo" + "q" * 40})
        comprobar(cod == 400 and "caducado" in r.get("error", ""), "Meta: un token que no vale se explica en español")
        cod, r = panel.json("/api/meta", {"token": TOKEN})
        cuentas = r.get("meta", {}).get("cuentas", [])
        comprobar(cod == 200 and [c["id"] for c in cuentas] == ["act_111", "act_222"] and cuentas[1]["activa"] is False,
                  "Meta: el token trae todas las cuentas (también la segunda página)")
        cod, r = panel.json("/api/meta/cuenta", {"cliente": "bar-la-prueba", "cuenta": "act_999"})
        comprobar(cod == 400, "Meta: una cuenta que no está en el token se rechaza")
        cod, r = panel.json("/api/meta/cuenta", {"cliente": "bar-la-prueba", "cuenta": "act_111", "resultado": "conversaciones"})
        comprobar(cod == 200 and os.path.exists(os.path.join(cdir, "meta.json")), "Meta: la cuenta del cliente se guarda")
        for vez in (1, 2):
            cod, r = panel.json("/api/meta/resultados", {"cliente": "bar-la-prueba"})
            t = panel.esperar(r.get("tarea", "")) if cod == 200 else {"estado": "error", "lineas": [str(r)]}
        csv_ruta = os.path.join(cdir, "resultados", "meta-api.csv")
        filas = open(csv_ruta, encoding="utf-8").read().strip().splitlines() if os.path.exists(csv_ruta) else []
        comprobar(t["estado"] == "hecho" and len(filas) == 7, f"Meta: resultados al CSV, sin repetir días al bajar dos veces ({len(filas) - 1} filas)")
        comprobar(any("C01" in x for x in t["lineas"]), "Meta: medir.py lee lo que se ha bajado")
        comprobar(all(p.startswith("/v26.0/") for p in Falsos.llamadas_meta), "Meta: solo lee (API v26.0)")
        _, crudo = panel.pedir("/api/estado")
        comprobar(TOKEN.encode() not in crudo and TOKEN[:20].encode() not in crudo, "Meta: el panel nunca devuelve el token")
        cod, r = panel.json("/api/meta", {"quitar": True})
        comprobar(cod == 200 and r.get("meta", {}).get("conectado") is False, "Meta: el token se puede quitar")
    finally:
        if proc:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        claude.shutdown()
        meta.shutdown()
        shutil.rmtree(tmp, ignore_errors=True)
    print()
    print("Todo bien." if not fallos else f"{len(fallos)} fallo(s).")
    return 1 if fallos else 0


if __name__ == "__main__":
    import urllib.parse   # noqa: E402  (lo usa MetaFalso)
    sys.exit(main())
