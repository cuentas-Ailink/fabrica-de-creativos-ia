#!/usr/bin/env python3
"""Reserva la carpeta de un cliente nuevo sin pisar nunca la de otro.

Uso:
    python3 herramientas/nuevo_cliente.py "Café La Lonja"                 → clientes/cafe-la-lonja/
    python3 herramientas/nuevo_cliente.py "Café La Lonja" --carpeta lonja → clientes/lonja/

Crea clientes/<nombre>/ con fotos/, lotes/ y un cliente.md con las secciones y los huecos {{…}} que hay que rellenar
(skill adaptar-negocio). Si ya hay un cliente con ese nombre (también si solo cambian las mayúsculas o las tildes,
que en un Mac son la misma carpeta), no toca nada y lo dice: sale con 3.
"""
import glob, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as kitmod
import seguro

RAIZ = kitmod.RAIZ
CLIENTES = os.path.join(RAIZ, "clientes")

FICHA = """# Cliente · {nombre}

## El negocio
- **Nombre:** {nombre}.
- **Qué hace:** {{{{a qué se dedica, en una frase}}}}
- **Dónde:** {{{{dirección, barrio y ciudad}}}}
- **Contacto:** {{{{correo, teléfono o WhatsApp, Instagram}}}}
- **Enlace de los anuncios:** {{{{la página a la que llevan los anuncios}}}}

## A quién le habla
{{{{quién compra y qué le frena}}}}

## Precios
| Qué | Precio |
| --- | --- |
| {{{{servicio o producto}}}} | {{{{precio con €}}}} |

## La oferta de este lote
{{{{qué se anuncia esta vez, con precio y condiciones}}}}

## Datos que se pueden decir tal cual
- {{{{reseñas, años, plazas, horarios: solo datos reales}}}}

## Testimonios
- Ninguno todavía (solo reales y con permiso).

## Cómo suena
{{{{tú o usted, palabras que sí y que no}}}}

## Reglas de este cliente
- {{{{lo que no se dice nunca}}}}

## Fotos
- Ninguna todavía.
"""


def ocupado(nombre):
    """El cliente que ya usa ese nombre (comparando sin mayúsculas ni tildes), o None."""
    clave = seguro.nombre_corto(nombre)
    for d in glob.glob(os.path.join(CLIENTES, "*")):
        b = os.path.basename(d)
        if b.lower() == nombre.lower() or seguro.nombre_corto(b) == clave:
            return b
    return None


def crear(nombre_negocio, carpeta=None):
    """Devuelve la carpeta creada. Lanza FileExistsError (con mensaje) si ya existe, ValueError si el nombre no vale."""
    nombre_negocio = " ".join(str(nombre_negocio).split())
    if not nombre_negocio:
        raise ValueError("Falta el nombre del negocio: python3 herramientas/nuevo_cliente.py \"Café La Lonja\"")
    corto = seguro.nombre_corto(carpeta or nombre_negocio)
    if not seguro.NOMBRE_VALIDO.match(corto or ""):
        raise ValueError(f"«{carpeta or nombre_negocio}» no sirve como nombre de carpeta: usa letras y números (por ejemplo «cafe-la-lonja»).")
    os.makedirs(CLIENTES, exist_ok=True)
    ya = ocupado(corto)
    if ya:
        raise FileExistsError(f"Ya hay un cliente en clientes/{ya}/. No lo toco. Si es el mismo, usa esa carpeta; "
                              f"si es otro negocio, dale otro nombre: --carpeta {corto}-2 (o el barrio: {corto}-centro).")
    final = os.path.join(CLIENTES, corto)
    try:
        os.mkdir(final)   # atómico: si otro proceso la acaba de crear, falla aquí y no se pisa nada
    except FileExistsError:
        raise FileExistsError(f"Ya hay un cliente en clientes/{corto}/ (se acaba de crear). No lo toco: elige otro nombre.")
    for sub in ("fotos", "lotes"):
        os.makedirs(os.path.join(final, sub), exist_ok=True)
    seguro.escribir(os.path.join(final, "cliente.md"), FICHA.format(nombre=nombre_negocio))
    return final


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    carpeta = None
    if "--carpeta" in args:
        i = args.index("--carpeta")
        if i + 1 >= len(args):
            print("Falta el nombre después de --carpeta.")
            return 2
        carpeta = args[i + 1]
        args = args[:i] + args[i + 2:]
    try:
        final = crear(" ".join(args), carpeta)
    except FileExistsError as e:
        print(e)
        return 3
    except ValueError as e:
        print(e)
        return 2
    print(f"Hecho: clientes/{os.path.basename(final)}/ con fotos/, lotes/ y cliente.md (con huecos {{{{…}}}} por rellenar).")
    print("Siguiente: rellenar cliente.md y el kit de marca (skill adaptar-negocio). Los demás clientes no se han tocado.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
