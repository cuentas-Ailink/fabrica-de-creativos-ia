#!/usr/bin/env python3
"""Instala el navegador que hace los PNG si el ordenador no tiene Chrome, Edge ni Brave (por ejemplo, un Mac solo con Safari).

Baja «Chrome Headless Shell», la versión sin ventanas de Chrome que publica Google para hacer capturas
(Chrome for Testing: https://googlechromelabs.github.io/chrome-for-testing/), unos 90 MB, y la deja dentro de la
fábrica, en .herramientas/navegador/. No toca el resto del ordenador ni se instala en Aplicaciones: para quitarla,
basta con borrar esa carpeta. generar_lote.py la usa sola si no encuentra otro navegador.

Uso:
    python3 herramientas/navegador.py            → la instala (si hace falta)
    python3 herramientas/navegador.py --ver      → dice qué navegador usará la fábrica
"""
import json, os, platform, shutil, subprocess, sys, tempfile, urllib.request, zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA = os.path.join(RAIZ, ".herramientas", "navegador")
INDICE = "https://googlechromelabs.github.io/chrome-for-testing/last-known-good-versions-with-downloads.json"


def plataforma():
    s, m = platform.system(), platform.machine().lower()
    if s == "Darwin":
        return "mac-arm64" if m in ("arm64", "aarch64") else "mac-x64"
    if s == "Linux":
        return "linux64"
    if s == "Windows":
        return "win64" if "64" in m else "win32"
    return None


def instalado():
    """La ruta del navegador que bajó este programa, o None."""
    plat = plataforma()
    if not plat:
        return None
    nombre = "chrome-headless-shell.exe" if plat.startswith("win") else "chrome-headless-shell"
    ruta = os.path.join(CARPETA, f"chrome-headless-shell-{plat}", nombre)
    return ruta if os.path.isfile(ruta) and os.access(ruta, os.X_OK) else None


def _descomprimir(zip_ruta, destino):
    # En un Mac, ditto respeta los permisos y los enlaces del zip; si no, unzip; si tampoco, Python.
    if platform.system() == "Darwin" and shutil.which("ditto"):
        if subprocess.run(["ditto", "-x", "-k", zip_ruta, destino], capture_output=True).returncode == 0:
            return
    if shutil.which("unzip"):
        if subprocess.run(["unzip", "-q", "-o", zip_ruta, "-d", destino], capture_output=True).returncode == 0:
            return
    with zipfile.ZipFile(zip_ruta) as z:
        z.extractall(destino)
        for info in z.infolist():
            modo = (info.external_attr >> 16) & 0o777
            if modo:
                os.chmod(os.path.join(destino, info.filename), modo)


def instalar(al_avanzar=None):
    """Baja e instala el navegador. al_avanzar(texto) recibe el progreso. Devuelve la ruta."""
    ya = instalado()
    if ya:
        return ya
    plat = plataforma()
    if not plat:
        raise RuntimeError("No sé qué navegador bajar para este sistema. Instala Google Chrome desde google.com/chrome.")
    aviso = al_avanzar or (lambda t: None)
    aviso("Buscando la última versión de Chrome Headless Shell…")
    try:
        indice = json.loads(urllib.request.urlopen(INDICE, timeout=30).read().decode())
        estable = indice["channels"]["Stable"]
        url = next(d["url"] for d in estable["downloads"]["chrome-headless-shell"] if d["platform"] == plat)
    except Exception:
        raise RuntimeError("No he podido consultar la descarga de Google. Comprueba la conexión a internet y vuelve a probar "
                           "(o instala Google Chrome desde google.com/chrome).")
    if not url.startswith("https://storage.googleapis.com/chrome-for-testing-public/"):
        raise RuntimeError("La dirección de descarga no es la de Google. No bajo nada.")
    os.makedirs(CARPETA, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".bajando-", dir=CARPETA)
    try:
        zip_ruta = os.path.join(tmp, "navegador.zip")
        with urllib.request.urlopen(url, timeout=60) as r, open(zip_ruta, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            hecho, ultimo = 0, -1
            while True:
                trozo = r.read(1 << 20)
                if not trozo:
                    break
                f.write(trozo)
                hecho += len(trozo)
                pct = int(100 * hecho / total) if total else 0
                if pct // 5 != ultimo:
                    ultimo = pct // 5
                    aviso(f"Bajando el navegador: {hecho // (1 << 20)} de {total // (1 << 20) if total else '?'} MB")
        aviso("Descomprimiendo…")
        _descomprimir(zip_ruta, tmp)
        origen = os.path.join(tmp, f"chrome-headless-shell-{plat}")
        if not os.path.isdir(origen):
            raise RuntimeError("La descarga no trae lo que esperaba. Vuelve a probar en un rato.")
        final = os.path.join(CARPETA, f"chrome-headless-shell-{plat}")
        if os.path.exists(final):
            shutil.rmtree(final)
        os.replace(origen, final)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ruta = instalado()
    if not ruta:
        raise RuntimeError("El navegador se ha bajado pero no arranca. Instala Google Chrome desde google.com/chrome.")
    if platform.system() == "Darwin":
        # Bajado por la fábrica (no por un navegador), no lleva la marca de cuarentena; por si acaso, se quita.
        subprocess.run(["xattr", "-dr", "com.apple.quarantine", os.path.dirname(ruta)], capture_output=True)
    aviso("Navegador listo.")
    return ruta


def main():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if "--ver" in sys.argv:
        from generar_lote import buscar_chrome, hay_playwright
        c = buscar_chrome()
        print("Playwright" if hay_playwright() else (c or "ninguno: los PNG se descargan desde la galería"))
        return 0
    try:
        print(instalar(print))
    except RuntimeError as e:
        print(str(e))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
