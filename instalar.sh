#!/bin/bash
# Instala o actualiza la Fábrica de anuncios con una sola línea, y abre su panel en el navegador.
#
#   curl -fsSL https://raw.githubusercontent.com/cuentas-Ailink/fabrica-de-creativos-ia/main/instalar.sh | bash
#   bash instalar.sh                  dentro de una copia de la fábrica: la prepara ahí mismo
#   bash instalar.sh --sin-arrancar   lo deja todo listo sin abrir el panel (para las pruebas)
#
# Fuera de una copia descarga la fábrica en ~/fabrica-de-anuncios (o en FABRICA_DIR) sin git. Volver
# a ejecutarlo actualiza el código y nunca toca lo tuyo: ajustes/ (tu clave y tu token), tus clientes
# (todo clientes/ menos los de ejemplo), rutina.txt ni lo que el panel haya instalado (.herramientas/).
# FABRICA_TARBALL cambia de dónde se descarga (una dirección o un archivo).
#
# Solo necesita Python 3.9 o superior, que en el Mac viene con las herramientas de línea de comandos
# de Apple: si faltan, abre su instalador y pide volver a pegar el comando. Lo demás (el navegador que
# hace las piezas, las letras de cada marca y, si lo quieres, el recortador de fotos) lo instala el
# panel con un botón.
#
# Funciona con el bash 3.2 del Mac. Todo va dentro de funciones y la última línea es «main "$@"»:
# con «curl … | bash» bash lee el script entero antes de ejecutar nada, y una descarga cortada no
# ejecuta nada. En ese caso la entrada estándar es el propio script, así que nada lee de ella.

set -u

URL_TARBALL="https://codeload.github.com/cuentas-Ailink/fabrica-de-creativos-ia/tar.gz/refs/heads/main"
CARPETA=""
MODO=""
ARRANCAR=1
TEMPORAL=""
PYTHON=""

ok() {
  printf '\033[32m✓\033[0m %s\n' "$1"
}

fallar() {
  printf '\033[31m✗ %s\033[0m\n' "$1"
  exit "${2:-1}"
}

# Cómo se pide volver a probar: en una copia se ejecuta el archivo; si no, se pega otra vez el comando.
volver() {
  if [ "$MODO" = "copia" ]; then
    printf 'vuelve a ejecutar: bash instalar.sh'
  else
    printf 'vuelve a pegar el comando'
  fi
}

# Lo mismo al final de una frase: tras el comando no va punto, para que se pueda copiar tal cual.
volver_fin() {
  if [ "$MODO" = "copia" ]; then
    volver
  else
    printf '%s.' "$(volver)"
  fi
}

limpiar() {
  if [ -n "$TEMPORAL" ] && [ -d "$TEMPORAL" ]; then
    rm -rf "$TEMPORAL"
  fi
  TEMPORAL=""
}

leer_opciones() {
  while [ $# -gt 0 ]; do
    case "$1" in
      --sin-arrancar) ARRANCAR=0 ;;
      *) fallar "No conozco la opción $1." 2 ;;
    esac
    shift
  done
}

# «copia» si este archivo está dentro de una copia de la fábrica; si no, «descarga» en FABRICA_DIR.
elegir_carpeta() {
  local fuente="${BASH_SOURCE[0]:-}"
  local carpeta
  if [ -n "$fuente" ] && [ -f "$fuente" ]; then
    carpeta="$(cd "$(dirname "$fuente")" && pwd)"
    if [ -f "$carpeta/herramientas/panel.py" ] && [ -f "$carpeta/herramientas/generar_lote.py" ]; then
      MODO="copia"
      CARPETA="$carpeta"
      return
    fi
  fi
  MODO="descarga"
  CARPETA="${FABRICA_DIR:-$HOME/fabrica-de-anuncios}"
}

# En el Mac, python3 existe siempre, pero sin las herramientas de Apple es solo un aviso que pide
# instalarlas. Se mira antes de usarlo para no dejar a nadie con una ventana que no entiende.
comprobar_python() {
  if [ "$(uname -s)" = "Darwin" ] && ! xcode-select -p >/dev/null 2>&1; then
    xcode-select --install </dev/null >/dev/null 2>&1 || true
    fallar "Falta una pieza de Apple (las herramientas de línea de comandos, trae Python). Se ha abierto su instalador: pulsa «Instalar», espera a que acabe (unos minutos) y $(volver_fin)"
  fi
  if command -v python3 >/dev/null 2>&1; then
    PYTHON="python3"
  elif command -v python >/dev/null 2>&1; then
    PYTHON="python"
  else
    fallar "Falta Python 3.9 o superior. Instálalo desde https://www.python.org/downloads/ y $(volver_fin)"
  fi
  if ! "$PYTHON" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' </dev/null >/dev/null 2>&1; then
    fallar "Tu Python es antiguo: hace falta el 3.9 o superior. Instálalo desde https://www.python.org/downloads/ y $(volver_fin)"
  fi
}

# Lo que es del usuario y una actualización nunca escribe ni borra. Un cliente es de ejemplo si la
# versión nueva lo trae marcado como tal («<!-- Ejemplo» en su cliente.md): esos sí se actualizan.
protegido() {
  local cliente
  case "$1" in
    ajustes/* | .herramientas/* | rutina.txt | tandas/*) return 0 ;;
    clientes/*/*)
      cliente="${1#clientes/}"
      cliente="${cliente%%/*}"
      if [ -n "$TEMPORAL" ] && [ -f "$TEMPORAL/codigo/clientes/$cliente/cliente.md" ] &&
        grep -q '<!-- Ejemplo' "$TEMPORAL/codigo/clientes/$cliente/cliente.md" </dev/null; then
        return 1
      fi
      return 0
      ;;
  esac
  return 1
}

# Descarga la versión nueva y la copia en $1 archivo a archivo, sin tocar lo protegido. Borra lo que
# la versión anterior instaló y la nueva ya no trae. Lo que el usuario añadió nunca está en la lista.
descargar_en() {
  local destino="$1"
  local origen="${FABRICA_TARBALL:-$URL_TARBALL}"
  local archivo relativo linea
  local error="No se ha podido descargar la fábrica. Comprueba la conexión a internet y $(volver_fin)"
  TEMPORAL="$(mktemp -d)" || fallar "$error"
  mkdir -p "$TEMPORAL/codigo"
  case "$origen" in
    http://* | https://*) curl -fsSL --retry 2 -o "$TEMPORAL/fabrica.tar.gz" "$origen" </dev/null >/dev/null 2>&1 ;;
    *) cp "$origen" "$TEMPORAL/fabrica.tar.gz" </dev/null >/dev/null 2>&1 ;;
  esac &&
    tar -xzf "$TEMPORAL/fabrica.tar.gz" --strip-components=1 -C "$TEMPORAL/codigo" </dev/null >/dev/null 2>&1 &&
    [ -f "$TEMPORAL/codigo/herramientas/panel.py" ] ||
    fallar "$error"

  mkdir -p "$destino" || fallar "$error"
  : >"$TEMPORAL/nuevos"
  while IFS= read -r -d '' archivo; do
    relativo="${archivo#./}"
    if protegido "$relativo" && { [ -e "$destino/$relativo" ] || [ -L "$destino/$relativo" ]; }; then
      continue
    fi
    mkdir -p "$destino/$(dirname "$relativo")" &&
      cp -p "$TEMPORAL/codigo/$relativo" "$destino/$relativo" </dev/null ||
      fallar "$error"
    printf '%s\n' "$relativo" >>"$TEMPORAL/nuevos"
  done < <(cd "$TEMPORAL/codigo" && find . \( -type f -o -type l \) -print0)

  if [ -f "$destino/.fabrica-archivos" ]; then
    sort -u "$destino/.fabrica-archivos" >"$TEMPORAL/antes"
    sort -u "$TEMPORAL/nuevos" >"$TEMPORAL/ahora"
    while IFS= read -r linea; do
      case "$linea" in
        "" | /* | ../* | */../* | *"/.." | ..) continue ;;
      esac
      protegido "$linea" && continue
      if [ -f "$destino/$linea" ] || [ -L "$destino/$linea" ]; then
        rm -f "$destino/$linea"
      fi
    done < <(comm -23 "$TEMPORAL/antes" "$TEMPORAL/ahora")
  fi
  cp "$TEMPORAL/nuevos" "$destino/.fabrica-archivos"
  limpiar
}

# Un doble clic en este archivo abre el panel. Usa el mismo Python que ha comprobado la instalación.
escribir_lanzador() {
  local lanzador="$CARPETA/Abrir fábrica.command"
  printf '#!/bin/bash\ncd "$(dirname "$0")" && exec %s herramientas/panel.py\n' "$PYTHON" >"$lanzador"
  chmod +x "$lanzador"
  if [ "$(uname -s)" = "Darwin" ]; then
    xattr -d com.apple.quarantine "$lanzador" </dev/null >/dev/null 2>&1 || true
  fi
}

# Que los programas y el panel funcionan en este ordenador, sin abrir nada ni tocar internet.
comprobar_fabrica() {
  cd "$CARPETA" || fallar "No se ha podido abrir la carpeta $CARPETA."
  "$PYTHON" herramientas/panel.py --comprobar </dev/null ||
    fallar "La fábrica no arranca en este ordenador. Escríbenos con lo que sale encima de esta línea."
}

main() {
  leer_opciones "$@"
  elegir_carpeta
  comprobar_python
  ok "Python listo ($("$PYTHON" -c 'import platform; print(platform.python_version())' </dev/null))"
  trap limpiar EXIT
  if [ "$MODO" = "descarga" ]; then
    descargar_en "$CARPETA"
    ok "Fábrica descargada en $CARPETA"
  fi
  comprobar_fabrica
  escribir_lanzador
  ok "Para abrirla otro día: doble clic en «Abrir fábrica» dentro de esa carpeta"
  [ "$ARRANCAR" = "1" ] || exit 0
  printf 'Abriendo tu fábrica en el navegador… Deja esta ventana abierta; para cerrarla, Ctrl+C\n'
  cd "$CARPETA" || exit 1
  exec "$PYTHON" herramientas/panel.py </dev/null
}

main "$@"
