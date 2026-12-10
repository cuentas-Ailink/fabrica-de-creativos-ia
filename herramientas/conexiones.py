#!/usr/bin/env python3
"""Las conexiones de la fábrica: la clave de Claude (API de Anthropic) y el token de Meta (API de Marketing).

Las dos son opcionales:
  · Sin clave de Claude, los ángulos y los textos los escribe Claude desde su app (con el plan Pro o Max).
    Con clave, el panel escribe el lote con un botón y la tanda de la noche funciona sin la app abierta.
  · Sin token de Meta, los resultados se exportan a mano del Administrador de anuncios (CSV). Con token, se bajan solos.

Se guardan en ajustes/conexiones.json, solo legible por tu usuario (permisos 600) y fuera de git. Ese archivo es una
clave: nunca se lee, se muestra, se copia ni se sube. El panel solo enseña los 4 últimos caracteres.

Nada de esto publica ni cambia nada en Meta: la fábrica solo LEE (cuentas y resultados).

Uso (lo usa el panel; a mano solo para comprobar):
    python3 herramientas/conexiones.py estado
"""
import datetime, json, os, ssl, stat, sys, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import seguro

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AJUSTES = os.path.join(RAIZ, "ajustes")
ARCHIVO = os.path.join(AJUSTES, "conexiones.json")

# Claude (API de Anthropic): versión de la API y modelos, de mejor a alternativo.
ANTHROPIC_VERSION = "2026-10-21"
MODELOS_CLAUDE = ["claude-opus-5-5", "claude-sonnet-5-5"]
# Meta: la versión de la API de Marketing (Graph API v26.0, julio de 2026).
META_VERSION = "v26.0"


def _url_claude():
    # Solo las pruebas (pruebas/prueba_panel.py) cambian a dónde se llama, y solo con FABRICA_PRUEBAS=1.
    if os.environ.get("FABRICA_PRUEBAS") == "1" and os.environ.get("FABRICA_URL_CLAUDE"):
        return os.environ["FABRICA_URL_CLAUDE"].rstrip("/")
    return "https://api.anthropic.com"


def _url_meta():
    if os.environ.get("FABRICA_PRUEBAS") == "1" and os.environ.get("FABRICA_URL_META"):
        return os.environ["FABRICA_URL_META"].rstrip("/")
    return "https://graph.facebook.com"


class ErrorConexion(Exception):
    """Un error que se puede enseñar tal cual a la persona (en español, con qué hacer)."""


# ─── Guardar y leer ─────────────────────────────────────────────────────────────────────────────────

def leer():
    try:
        with open(ARCHIVO, encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}


def guardar(datos):
    os.makedirs(AJUSTES, exist_ok=True)
    try:
        os.chmod(AJUSTES, stat.S_IRWXU)
    except OSError:
        pass
    seguro.escribir_json(ARCHIVO, datos)
    try:
        os.chmod(ARCHIVO, stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass


def _final(secreto):
    return secreto[-4:] if secreto and len(secreto) > 8 else ""


def ahora():
    return datetime.datetime.now().isoformat(timespec="seconds")


def resumen():
    """Lo que el panel puede enseñar: nunca la clave ni el token enteros."""
    d = leer()
    c, m = d.get("claude") or {}, d.get("meta") or {}
    return {
        "claude": {"modo": c.get("modo") or "", "termina": _final(c.get("clave", "")), "modelo": c.get("modelo", ""),
                   "comprobada": c.get("comprobada", "")},
        "meta": {"conectado": bool(m.get("token")), "termina": _final(m.get("token", "")), "nombre": m.get("nombre", ""),
                 "comprobado": m.get("comprobado", ""), "cuentas": m.get("cuentas", [])},
    }


def clave_claude():
    c = leer().get("claude") or {}
    return c.get("clave") if c.get("modo") == "clave" else None


def modelo_claude():
    return (leer().get("claude") or {}).get("modelo") or MODELOS_CLAUDE[0]


def token_meta():
    return (leer().get("meta") or {}).get("token")


# ─── HTTP ───────────────────────────────────────────────────────────────────────────────────────────

def _contexto_ssl():
    try:
        return ssl.create_default_context()
    except Exception:
        return None


def pedir(url, cabeceras=None, cuerpo=None, metodo=None, tiempo=60):
    """Devuelve (estado, json). Un fallo de red lanza ErrorConexion con un mensaje claro."""
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    cab = dict(cabeceras or {})
    if datos is not None:
        cab["content-type"] = "application/json"
    req = urllib.request.Request(url, data=datos, headers=cab, method=metodo or ("POST" if datos else "GET"))
    try:
        with urllib.request.urlopen(req, timeout=tiempo, context=_contexto_ssl()) as r:
            return r.status, json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode() or "{}")
        except ValueError:
            return e.code, {}
    except urllib.error.URLError as e:
        motivo = str(getattr(e, "reason", e))
        if "CERTIFICATE_VERIFY_FAILED" in motivo:
            raise ErrorConexion("Este Python no tiene los certificados de internet. Si lo instalaste desde python.org, abre "
                                "Aplicaciones → Python 3.x → «Install Certificates.command» y vuelve a probar.")
        raise ErrorConexion("No hay conexión con internet (o algo la bloquea). Compruébala y vuelve a probar.")
    except (TimeoutError, OSError):
        raise ErrorConexion("La conexión ha tardado demasiado. Vuelve a probar en un momento.")


# ─── Claude ─────────────────────────────────────────────────────────────────────────────────────────

def _cabeceras_claude(clave):
    return {"x-api-key": clave, "anthropic-version": ANTHROPIC_VERSION}


def _error_claude(estado, cuerpo):
    err = (cuerpo or {}).get("error") or {}
    tipo = err.get("type", "")
    if estado == 401 or tipo == "authentication_error":
        return "Esa clave no vale: cópiala otra vez entera desde platform.claude.com → API Keys (empieza por «sk-ant-»)."
    if estado == 402 or tipo == "billing_error" or "credit" in (err.get("message") or "").lower():
        return "La clave está bien, pero la cuenta no tiene saldo. Añádelo en platform.claude.com → Billing y vuelve a probar."
    if estado == 403 or tipo == "permission_error":
        return "Esa clave no tiene permiso para usar Claude. Crea otra en platform.claude.com → API Keys."
    if estado == 429 or tipo == "rate_limit_error":
        return "La cuenta de Claude ha llegado a su límite por ahora. Espera un minuto (o revisa el límite de gasto) y vuelve a probar."
    if estado in (500, 502, 503, 504, 529) or tipo in ("api_error", "overloaded_error", "timeout_error"):
        return "Claude está saturado en este momento. Vuelve a probar en unos minutos."
    return f"Claude ha respondido con un error ({estado}{' · ' + tipo if tipo else ''}). Vuelve a probar en un momento."


def comprobar_claude(clave):
    """Comprueba la clave y el saldo con una petición mínima (cuesta una fracción de céntimo).
    Devuelve el modelo que se puede usar. Lanza ErrorConexion si algo falla."""
    clave = (clave or "").strip()
    if not clave.startswith("sk-ant-") or len(clave) < 20 or any(ch.isspace() for ch in clave):
        raise ErrorConexion("Eso no parece una clave de Claude: empieza por «sk-ant-». Cópiala entera desde platform.claude.com → API Keys.")
    ultimo = None
    for modelo in MODELOS_CLAUDE:
        estado, cuerpo = pedir(_url_claude() + "/v1/messages", _cabeceras_claude(clave),
                               {"model": modelo, "max_tokens": 16, "messages": [{"role": "user", "content": "Di «hola»."}]}, tiempo=60)
        if estado == 200:
            return modelo
        tipo = ((cuerpo or {}).get("error") or {}).get("type", "")
        if estado == 404 or tipo == "not_found_error":   # ese modelo no está en esta cuenta: se prueba el siguiente
            ultimo = (estado, cuerpo)
            continue
        raise ErrorConexion(_error_claude(estado, cuerpo))
    raise ErrorConexion("Tu cuenta de Claude no tiene acceso a los modelos que usa la fábrica (" + ", ".join(MODELOS_CLAUDE) + "). "
                        "Revisa en platform.claude.com que la cuenta está activa.") if ultimo else ErrorConexion("No se ha podido comprobar la clave.")


def guardar_claude(modo, clave=None):
    d = leer()
    if modo == "app":
        d["claude"] = {"modo": "app", "comprobada": ahora()}
    elif modo == "clave":
        modelo = comprobar_claude(clave)
        d["claude"] = {"modo": "clave", "clave": clave.strip(), "modelo": modelo, "comprobada": ahora()}
    elif modo == "quitar":
        d.pop("claude", None)
    else:
        raise ErrorConexion("Modo desconocido.")
    guardar(d)
    return resumen()["claude"]


def pedir_claude(sistema, mensajes, max_tokens=64000, esfuerzo="medium", al_avanzar=None):
    """Llama a Claude en streaming y devuelve (texto, uso). Lanza ErrorConexion con un mensaje claro.
    sistema: lista de bloques (el último con cache_control para reutilizar la parte fija entre lotes)."""
    clave = clave_claude()
    if not clave:
        raise ErrorConexion("No hay clave de Claude. Pégala en el panel: Conexiones → Claude.")
    cuerpo = {"model": modelo_claude(), "max_tokens": max_tokens, "stream": True, "system": sistema, "messages": mensajes,
              "thinking": {"type": "adaptive"}, "output_config": {"effort": esfuerzo}, "fallbacks": "default"}
    cab = _cabeceras_claude(clave)
    cab["anthropic-beta"] = "server-side-fallback-2026-07-01"
    cab["content-type"] = "application/json"
    req = urllib.request.Request(_url_claude() + "/v1/messages", data=json.dumps(cuerpo).encode(), headers=cab, method="POST")
    try:
        r = urllib.request.urlopen(req, timeout=600, context=_contexto_ssl())
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode() or "{}")
        except ValueError:
            err = {}
        raise ErrorConexion(_error_claude(e.code, err))
    except urllib.error.URLError:
        raise ErrorConexion("No hay conexión con internet (o algo la bloquea). Compruébala y vuelve a probar.")
    texto, uso, parada, evento = [], {}, None, None
    with r:
        for linea in r:
            linea = linea.decode("utf-8", "replace").rstrip("\n")
            if linea.startswith("event:"):
                evento = linea[6:].strip()
                continue
            if not linea.startswith("data:"):
                continue
            try:
                d = json.loads(linea[5:].strip())
            except ValueError:
                continue
            t = d.get("type")
            if t == "message_start":
                uso.update((d.get("message") or {}).get("usage") or {})
            elif t == "content_block_start" and (d.get("content_block") or {}).get("type") == "fallback":
                texto = []   # el modelo de respaldo empieza de nuevo: lo escrito antes no cuenta
            elif t == "content_block_delta" and (d.get("delta") or {}).get("type") == "text_delta":
                texto.append(d["delta"].get("text", ""))
                if al_avanzar:
                    al_avanzar(sum(len(x) for x in texto))
            elif t == "message_delta":
                parada = (d.get("delta") or {}).get("stop_reason") or parada
                uso.update(d.get("usage") or {})
            elif t == "error" or evento == "error":
                raise ErrorConexion(_error_claude(529 if (d.get("error") or {}).get("type") == "overloaded_error" else 500, d))
    if parada == "refusal":
        raise ErrorConexion("Claude no ha querido escribir este lote. Revisa que la ficha del cliente no pida nada raro y vuelve a probar.")
    if parada == "max_tokens":
        raise ErrorConexion("El lote ha salido demasiado largo y se ha cortado. Vuelve a probar.")
    return "".join(texto), uso


def coste_aproximado(uso, modelo=None):
    """Euros aproximados (precios por millón de tokens de la API, en dólares ≈ euros)."""
    precios = {"claude-opus-5-5": (4.0, 20.0, 0.20), "claude-sonnet-5-5": (2.0, 10.0, 0.10)}
    entrada, salida, cache = precios.get(modelo or modelo_claude(), precios["claude-opus-5-5"])
    e = uso.get("input_tokens", 0) or 0
    escrita = uso.get("cache_creation_input_tokens", 0) or 0
    leida = uso.get("cache_read_input_tokens", 0) or 0
    s = uso.get("output_tokens", 0) or 0
    return (e * entrada + escrita * entrada * 1.25 + leida * cache + s * salida) / 1_000_000


# ─── Meta (API de Marketing, solo lectura) ─────────────────────────────────────────────────────────

def _meta(ruta, token, params=None):
    q = dict(params or {})
    q["access_token"] = token
    url = f"{_url_meta()}/{META_VERSION}/{ruta.lstrip('/')}?{urllib.parse.urlencode(q)}"
    estado, cuerpo = pedir(url, tiempo=60)
    if estado != 200:
        err = (cuerpo or {}).get("error") or {}
        codigo = err.get("code")
        if codigo == 190 or estado == 401:
            raise ErrorConexion("Ese token de Meta no vale o ha caducado. Genera uno nuevo (Configuración del negocio → Usuarios del sistema → "
                                "Generar token, con el permiso ads_read) y pégalo otra vez.")
        if codigo in (10, 200) or estado == 403:
            raise ErrorConexion("El token no tiene permiso para leer esa cuenta publicitaria. Al generarlo, marca ads_read y asigna la cuenta "
                                "al usuario del sistema (Configuración del negocio → Cuentas publicitarias → Asignar personas).")
        if codigo in (4, 17, 32, 613, 80000, 80004) or estado == 429:
            raise ErrorConexion("Meta pide esperar: demasiadas consultas seguidas. Vuelve a probar en unos minutos.")
        raise ErrorConexion(f"Meta ha respondido con un error ({estado}{' · código ' + str(codigo) if codigo else ''}). Vuelve a probar en un momento.")
    return cuerpo


def comprobar_meta(token):
    """Comprueba el token y devuelve (nombre, cuentas). Solo lee."""
    token = (token or "").strip()
    if len(token) < 30 or any(ch.isspace() for ch in token):
        raise ErrorConexion("Eso no parece un token de Meta: es una cadena larga de letras y números (empieza por «EAA»). Cópiala entera.")
    yo = _meta("me", token, {"fields": "id,name"})
    cuentas, ruta, params = [], "me/adaccounts", {"fields": "name,account_id,currency,account_status", "limit": 100}
    while ruta and len(cuentas) < 500:
        r = _meta(ruta, token, params)
        for c in r.get("data", []):
            cuentas.append({"id": "act_" + str(c.get("account_id") or str(c.get("id", "")).replace("act_", "")),
                            "nombre": c.get("name") or "Sin nombre", "moneda": c.get("currency") or "",
                            "activa": c.get("account_status") == 1})
        siguiente = ((r.get("paging") or {}).get("cursors") or {}).get("after") if (r.get("paging") or {}).get("next") else None
        ruta, params = (("me/adaccounts", dict(params, after=siguiente)) if siguiente else (None, None))
    return yo.get("name") or "tu usuario", cuentas


def guardar_meta(token=None, quitar=False):
    d = leer()
    if quitar:
        d.pop("meta", None)
    else:
        nombre, cuentas = comprobar_meta(token)
        d["meta"] = {"token": token.strip(), "nombre": nombre, "cuentas": cuentas, "comprobado": ahora()}
    guardar(d)
    return resumen()["meta"]


def resultados_meta(cuenta, dias=14):
    """Los resultados por anuncio y por día de los últimos días: lista de filas (dict). Solo lee."""
    token = token_meta()
    if not token:
        raise ErrorConexion("No hay token de Meta. Pégalo en el panel: Conexiones → Meta.")
    if not str(cuenta).startswith("act_") or not str(cuenta)[4:].isdigit():
        raise ErrorConexion("Esa cuenta publicitaria no es válida. Elígela otra vez en el panel.")
    hoy = datetime.date.today()
    desde = hoy - datetime.timedelta(days=dias)
    params = {"level": "ad", "time_increment": 1, "limit": 500,
              "time_range": json.dumps({"since": desde.isoformat(), "until": (hoy - datetime.timedelta(days=1)).isoformat()}),
              "fields": "date_start,ad_id,ad_name,spend,impressions,inline_link_clicks,frequency,actions"}
    filas, ruta = [], f"{cuenta}/insights"
    for _ in range(40):
        r = _meta(ruta, token, params)
        filas.extend(r.get("data", []))
        siguiente = ((r.get("paging") or {}).get("cursors") or {}).get("after") if (r.get("paging") or {}).get("next") else None
        if not siguiente:
            break
        params = dict(params, after=siguiente)
    return filas


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "estado":
        r = resumen()
        c, m = r["claude"], r["meta"]
        print("Claude: " + ({"clave": f"clave que termina en …{c['termina']} ({c['modelo']})", "app": "con la app de Claude (sin clave)"}.get(c["modo"], "sin elegir")))
        print("Meta: " + (f"conectado como {m['nombre']}, {len(m['cuentas'])} cuentas publicitarias" if m["conectado"] else "sin conectar (opcional)"))
        return 0
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
