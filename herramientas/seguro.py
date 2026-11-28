#!/usr/bin/env python3
"""Lo que hace que la fábrica aguante con varios clientes a la vez: escrituras seguras, lectura de JSON con
mensajes claros, un cerrojo por lote y nombres de carpeta que no se pisan. Solo librería estándar.

- escribir(ruta, contenido): escribe en un archivo temporal de la misma carpeta y luego lo renombra. Si algo
  se corta a mitad (se apaga el ordenador, falla el disco), queda el archivo de antes, nunca uno a medias.
- leer_json(ruta): lee un JSON y, si está roto, dice en español en qué línea y qué le pasa.
- Cerrojo(carpeta): impide que dos procesos generen el mismo lote a la vez.
- nombre_corto(texto): «Café La Lonja» → «cafe-la-lonja».
"""
import json, os, re, tempfile, time, unicodedata


class DatosRotos(ValueError):
    """Datos de entrada que no se pueden usar. El mensaje ya está en español y dice qué hacer."""


class Ocupado(RuntimeError):
    """Otro proceso está generando ese mismo lote."""


_UMASK = os.umask(0o022)
os.umask(_UMASK)


def escribir(ruta, contenido, encoding="utf-8"):
    """Escritura segura: temporal en la misma carpeta + renombrar (os.replace es atómico)."""
    carpeta = os.path.dirname(os.path.abspath(ruta))
    os.makedirs(carpeta, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + os.path.basename(ruta) + ".", suffix=".tmp", dir=carpeta)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(contenido.encode(encoding) if isinstance(contenido, str) else contenido)
            f.flush()
            os.fsync(f.fileno())
        # el temporal nace solo para su dueño (0600): que quede con los permisos normales de un archivo, o los que ya tenía
        os.chmod(tmp, os.stat(ruta).st_mode & 0o777 if os.path.exists(ruta) else 0o666 & ~_UMASK)
        os.replace(tmp, ruta)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def escribir_json(ruta, datos, **kw):
    kw.setdefault("ensure_ascii", False)
    kw.setdefault("indent", 1)
    escribir(ruta, json.dumps(datos, **kw))


def ruta_temporal(ruta):
    """Un nombre temporal junto a «ruta» (para programas que escriben ellos mismos el archivo, como sips o ffmpeg)."""
    base, ext = os.path.splitext(ruta)
    return f"{os.path.dirname(ruta)}/.{os.path.basename(base)}.{os.getpid()}.{int(time.time() * 1000) % 100000}{ext}"


_JSON = [
    ("Expecting property name enclosed in double quotes", "falta un nombre entre comillas dobles (¿sobra una coma antes de «}» o hay comillas simples?)"),
    ("Expecting ',' delimiter", "falta una coma entre dos elementos"),
    ("Expecting ':' delimiter", "faltan los dos puntos entre un nombre y su valor"),
    ("Expecting value", "falta un valor (¿sobra una coma, o el archivo está vacío o cortado?)"),
    ("Unterminated string", "hay un texto con la comilla sin cerrar"),
    ("Invalid control character", "hay un salto de línea dentro de un texto (escríbelo como \\n)"),
    ("Extra data", "hay algo de más después del final"),
    ("Invalid \\escape", "hay una barra invertida \\ suelta dentro de un texto"),
]


def leer_json(ruta, que=None):
    """Lee un JSON. Si falta o está roto, lanza DatosRotos con un mensaje claro (archivo, línea y qué le pasa)."""
    nombre = que or os.path.basename(ruta)
    if not os.path.isfile(ruta):
        raise DatosRotos(f"Falta {nombre} ({ruta}).")
    try:
        with open(ruta, encoding="utf-8") as f:
            texto = f.read()
    except UnicodeDecodeError:
        raise DatosRotos(f"{nombre} no está guardado en UTF-8: ábrelo y guárdalo otra vez en UTF-8.")
    if not texto.strip():
        raise DatosRotos(f"{nombre} está vacío.")
    try:
        return json.loads(texto)
    except json.JSONDecodeError as e:
        que_pasa = next((es for en, es in _JSON if e.msg.startswith(en)), e.msg)
        linea = texto.splitlines()[e.lineno - 1].strip() if 0 < e.lineno <= len(texto.splitlines()) else ""
        raise DatosRotos(f"{nombre} no se puede leer: en la línea {e.lineno}, columna {e.colno}, {que_pasa}."
                         + (f" La línea es: «{linea[:80]}»." if linea else ""))


def nombre_corto(texto):
    """Nombre de carpeta: minúsculas, sin tildes, con guiones. «Café La Lonja (Gràcia)» → «cafe-la-lonja-gracia»."""
    t = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode().lower()
    t = re.sub(r"[^a-z0-9]+", "-", t).strip("-")
    return re.sub(r"-{2,}", "-", t)[:48].strip("-")


NOMBRE_VALIDO = re.compile(r"^[a-z0-9][a-z0-9-]{0,47}$")


def dentro_de(ruta, carpeta):
    """True si «ruta» está dentro de «carpeta» (así la foto de un cliente nunca sale de la carpeta de otro)."""
    r, c = os.path.realpath(ruta), os.path.realpath(carpeta)
    return r == c or r.startswith(c.rstrip(os.sep) + os.sep)


def _vivo(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except (PermissionError, OSError):
        return True
    return True


class Cerrojo:
    """Un archivo «.generando» en la carpeta del lote mientras se genera. Si ya hay uno de un proceso vivo
    (y de hace menos de 2 horas), no deja empezar otro. Si es de un proceso que ya no existe, lo quita."""
    MAX_SEGUNDOS = 2 * 3600

    def __init__(self, carpeta, nombre=".generando"):
        self.ruta = os.path.join(carpeta, nombre)

    def __enter__(self):
        for _ in range(2):
            try:
                fd = os.open(self.ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                with os.fdopen(fd, "w") as f:
                    f.write(f"{os.getpid()} {int(time.time())}\n")
                return self
            except FileExistsError:
                try:
                    pid, desde = (int(x) for x in open(self.ruta).read().split()[:2])
                except Exception:
                    pid, desde = 0, 0
                if pid and _vivo(pid) and time.time() - desde < self.MAX_SEGUNDOS:
                    raise Ocupado(f"Ya se está generando este lote (lo empezó otro proceso a las "
                                  f"{time.strftime('%H:%M', time.localtime(desde))}). Espera a que acabe y vuelve a lanzarlo.")
                try:
                    os.remove(self.ruta)   # de un proceso que se cortó: fuera
                except FileNotFoundError:
                    pass
        raise Ocupado("No puedo marcar el lote como «en curso»: vuelve a lanzarlo.")

    def __exit__(self, *exc):
        try:
            os.remove(self.ruta)
        except FileNotFoundError:
            pass
        return False
