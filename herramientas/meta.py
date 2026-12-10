#!/usr/bin/env python3
"""Baja los resultados de los anuncios de un cliente desde Meta (API de Marketing, solo lectura) y los deja como el CSV
que lee medir.py. Lo mismo que exportar a mano el informe por anuncio y por día del Administrador de anuncios.

Uso:
    python3 herramientas/meta.py clientes/<cliente>            → baja los últimos 14 días y mide (medir.py)
    python3 herramientas/meta.py clientes/<cliente> --dias 28
    python3 herramientas/meta.py clientes/<cliente> --sin-medir

Necesita el token de Meta (panel → Conexiones → Meta) y la cuenta publicitaria del cliente en clientes/<cliente>/meta.json:
    {"cuenta": "act_123…", "nombre": "…", "resultado": "conversaciones"}
«resultado» dice qué cuenta como resultado: formularios, conversaciones, compras, registros o clics.

Deja clientes/<cliente>/resultados/meta-api.csv con todos los días que ha ido bajando (cada día y anuncio una sola vez:
si vuelve a bajar un día, lo sustituye). Nunca cambia nada en Meta: ni pausa, ni sube presupuesto, ni publica.

Sale con: 0 listo · 2 falta algo (token, cuenta) · 4 Meta ha dado un error.
"""
import csv, io, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conexiones
import seguro

RAIZ = conexiones.RAIZ
# Qué cuenta como «resultado» (el primer tipo de acción que traiga cada fila).
RESULTADOS = {
    "formularios": ("Formularios (clientes potenciales)", ["lead", "onsite_conversion.lead_grouped", "offsite_conversion.fb_pixel_lead"]),
    "conversaciones": ("Conversaciones por WhatsApp, Messenger o Instagram", ["onsite_conversion.messaging_conversation_started_7d"]),
    "compras": ("Compras en la web", ["purchase", "offsite_conversion.fb_pixel_purchase", "omni_purchase"]),
    "registros": ("Reservas o registros en la web", ["complete_registration", "offsite_conversion.fb_pixel_complete_registration", "schedule"]),
    "clics": ("Clics en el enlace", ["link_click"]),
}
COLUMNAS = ["Día", "Nombre del anuncio", "Importe gastado", "Impresiones", "Clics en el enlace", "Resultados", "Frecuencia", "Identificador del anuncio"]


def leer_config(carpeta_cliente):
    p = os.path.join(carpeta_cliente, "meta.json")
    if not os.path.exists(p):
        return {}
    try:
        return seguro.leer_json(p)
    except Exception:
        return {}


def guardar_config(carpeta_cliente, cuenta, nombre="", resultado="conversaciones"):
    if resultado not in RESULTADOS:
        raise ValueError("Ese tipo de resultado no existe.")
    seguro.escribir_json(os.path.join(carpeta_cliente, "meta.json"), {"cuenta": cuenta, "nombre": nombre, "resultado": resultado})


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def _coma(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")


def filas_csv(datos, resultado):
    tipos = RESULTADOS.get(resultado, RESULTADOS["conversaciones"])[1]
    out = []
    for r in datos:
        acciones = {a.get("action_type"): _num(a.get("value")) for a in (r.get("actions") or [])}
        res = next((acciones[t] for t in tipos if t in acciones), 0.0)
        out.append({"Día": (r.get("date_start") or "")[:10], "Nombre del anuncio": (r.get("ad_name") or "").strip(),
                    "Importe gastado": _coma(_num(r.get("spend"))), "Impresiones": str(int(_num(r.get("impressions")))),
                    "Clics en el enlace": str(int(_num(r.get("inline_link_clicks")))), "Resultados": str(int(res)),
                    "Frecuencia": _coma(_num(r.get("frequency"))), "Identificador del anuncio": str(r.get("ad_id") or "")})
    return out


def juntar(ruta, nuevas):
    """Las filas que ya había más las nuevas; un día y un anuncio, una sola vez (gana la nueva)."""
    viejas = []
    if os.path.exists(ruta):
        with open(ruta, encoding="utf-8-sig") as f:
            viejas = list(csv.DictReader(f, delimiter=";"))
    clave = lambda r: (r.get("Día", ""), r.get("Identificador del anuncio") or r.get("Nombre del anuncio", ""))
    todas = {clave(r): r for r in viejas}
    for r in nuevas:
        todas[clave(r)] = r
    return sorted(todas.values(), key=lambda r: (r.get("Día", ""), r.get("Nombre del anuncio", "")))


def bajar(carpeta_cliente, dias=14):
    cfg = leer_config(carpeta_cliente)
    if not cfg.get("cuenta"):
        raise conexiones.ErrorConexion("Este cliente no tiene cuenta publicitaria elegida. Elígela en el panel (Meta → cuenta del cliente).")
    datos = conexiones.resultados_meta(cfg["cuenta"], dias)
    nuevas = filas_csv(datos, cfg.get("resultado", "conversaciones"))
    rdir = os.path.join(carpeta_cliente, "resultados")
    os.makedirs(rdir, exist_ok=True)
    ruta = os.path.join(rdir, "meta-api.csv")
    filas = juntar(ruta, nuevas)
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNAS, delimiter=";", extrasaction="ignore")
    w.writeheader()
    for r in filas:
        w.writerow(r)
    seguro.escribir(ruta, buf.getvalue())
    return {"filas": len(nuevas), "anuncios": len({r["Nombre del anuncio"] for r in nuevas}), "total": len(filas), "ruta": ruta}


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cliente = os.path.abspath(args[0] if os.path.isdir(args[0]) else os.path.join(RAIZ, "clientes", args[0]))
    if not os.path.isdir(cliente):
        print(f"No encuentro el cliente {args[0]}.")
        return 2
    dias = int(args[args.index("--dias") + 1]) if "--dias" in args else 14
    try:
        r = bajar(cliente, dias)
    except conexiones.ErrorConexion as e:
        print(str(e))
        return 2 if "no tiene" in str(e) or "No hay token" in str(e) else 4
    print(f"Bajados de Meta: {r['filas']} filas de {r['anuncios']} anuncios (últimos {dias} días). "
          f"En total hay {r['total']} filas en resultados/meta-api.csv.")
    if r["filas"] and "--sin-medir" not in args:
        m = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "medir.py"), cliente], capture_output=True, text=True)
        print(m.stdout.strip() or m.stderr.strip())
    elif not r["filas"]:
        print("Esa cuenta no tiene anuncios con gasto en esos días: no hay nada que medir todavía.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
