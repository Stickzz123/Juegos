# -*- coding: utf-8 -*-
"""
SALMAN  -  plataformas de acción con pinturas
=============================================
Corre, salta, planea, pega puñetazos y rescata a las Gotitas azules en cuadros mágicos.

Se abre con:   python3 salman.py --usuario NOMBRE
Tu progreso se guarda en  partidas/NOMBRE.json  (al acabar un nivel y al cerrar la ventana).

CONTROLES (jugador 1)                    (jugador 2, mismo teclado)
  W A S D  moverse                        flechas  moverse
  Espacio  saltar (púlsalo otra vez en el aire y mantenlo para PLANEAR)      /  saltar
  O  puñetazo (mantén y suelta = puñetazo cargado)      .  puñetazo
  Mayús  correr (tras un rato, ¡carrera a tope!)        ,  correr
  El puñetazo va hacia donde apuntas: A/D = a un lado (también hacia atrás), W = hacia arriba,
  S + O quieto = patada baja.   En el aire el golpe es una patada.
  Corriendo + O (en el suelo) = VUELTA: giras golpeando a los dos lados, con impulso
  A/D y luego S = barrido (te tiras al suelo).  S en el aire = te tiras de cabeza.  S + O en el aire = picado.
  Salto contra una pared = salto de pared.   Mayús quieto = preparado.   W / S quieto = mirar arriba / abajo.
  P = Murfy (la mosca amiga: pendiente de hacer).   Esc = pausa.
  Las teclas se pueden cambiar en "Controles" (menú del título).

PREPARADO PARA JUGAR ONLINE (1 persona más):
  Toda la lógica está en la clase Mundo y es determinista: Mundo.paso(entradas) solo necesita
  las teclas de cada jugador en cada paso (60 por segundo). Cada jugador usa un "mando":
  MandoTeclado (este teclado) o MandoRemoto (las teclas que llegarían por la red).
"""

import json
import math
import os
import random
import sys
import time
import tkinter as tk

# ============================================================== CONSTANTES
ANCHO, ALTO, FPS = 960, 544, 60
T = 32                       # lado de una baldosa
FILAS = 17                   # filas de un nivel (17 * 32 = 544 = ALTO)
ANCHO_TROZO = 16             # columnas de un trozo de nivel
# todos los personajes miden y valen lo mismo: solo cambia cómo se ven y cómo se mueven

# física del personaje (por paso de 1/60 s)
GRAV = 0.58
CAIDA_MAX = 13.0
ANDAR = 3.3
CORRER = 5.5
CORRER_TOPE = 7.0            # tras correr un rato seguido, carrera a tope
RACHA_TOPE = 50              # pasos corriendo para llegar al tope
LANCE_V = 9.6                # impulso de la vuelta (ataque corriendo)
DUR_GOLPE = {1: 12, 2: 18, 3: 16, 4: 14, 5: 14}          # 1 normal, 2 cargado, 3 vuelta (corriendo), 4 hacia arriba, 5 barrido
CD_GOLPE = {1: 14, 2: 24, 3: 26, 4: 18, 5: 18}
ALC_GOLPE = {1: 36, 2: 64, 3: 74}
ACEL_SUELO = 0.6
ACEL_FRENO = 1.1             # al cambiar de sentido en el suelo frena más rápido
ACEL_AIRE = 0.38
SALTO = 11.8
PLANEO_V = 1.5               # velocidad máxima de caída planeando
PARED_V = 2.2                # caída deslizándose por una pared
RESORTE_V = 17.0

ACCIONES = ("izq", "der", "arriba", "abajo", "salto", "ataque", "correr", "murfy")
# Jugador 1: WASD moverse y apuntar, Espacio saltar, O pegar, Mayús correr, P = Murfy (aún por hacer)
# Todo se puede cambiar en el menú "Controles" (se guarda en la partida).
TECLAS_J1 = {"izq": ("a",), "der": ("d",), "arriba": ("w",), "abajo": ("s",), "salto": ("space",),
             "ataque": ("o",), "correr": ("shift_l", "shift_r"), "murfy": ("p",)}
# Jugador 2: flechas, "/" saltar, "." pegar, "," correr
TECLAS_J2 = {"izq": ("left",), "der": ("right",), "arriba": ("up",), "abajo": ("down",), "salto": ("slash",),
             "ataque": ("period",), "correr": ("comma",), "murfy": ()}

FUENTE = "DejaVu Sans"
NEGRO, BLANCO = "#14121f", "#ffffff"

# ============================================================== DATOS: personajes
PERSONAJES = [
    dict(id="salman", nombre="Salman", forma="salamandra", cuerpo="#6fcf5a", barriga="#f6efb8", bufanda="#ff9a3c",
         desc="Salamandra aventurera", salto="Cola en espiral", planeo="Alas de lagarto",
         golpe="Puño de fuego"),
    dict(id="pimienta", nombre="Pimienta", forma="gata", cuerpo="#5b4a7a", barriga="#efe6f7", bufanda="#2fc4a4",
         desc="Gata ninja", salto="Voltereta", planeo="Paraguas de papel", golpe="Zarpazo"),
    dict(id="nubi", nombre="Nubi", forma="nube", cuerpo="#f6faff", barriga="#ffffff", bufanda="#4f97ea",
         desc="Nubecilla juguetona", salto="Rebote elástico", planeo="Se hincha y flota",
         golpe="Ráfaga de viento"),
    dict(id="bolt", nombre="Bolt", forma="robot", cuerpo="#9fb0bf", barriga="#dde6ee", bufanda="#f2a33a",
         desc="Robot de taller", salto="Propulsores", planeo="Mochila cohete", golpe="Puño cohete"),
    dict(id="fresa", nombre="Fresa", forma="fresa", cuerpo="#e8546a", barriga="#ffd8c0", bufanda="#62b857",
         desc="Fresita valiente", salto="Lluvia de pétalos", planeo="Diente de león", golpe="Guante de hoja"),
]
PERSONAJE_IDS = [p["id"] for p in PERSONAJES]

# ============================================================== DATOS: capítulos
# cada capítulo = 3 niveles + jefe + nivel de ritmo.  "pide" = gotitas necesarias para abrirlo.
CAPITULOS = [
    dict(id="bosque", nombre="Bosque de Acuarela", pide=0,
         cielo=("#a6dcd0", "#f3f7c6"), suelo="#8b6b4a", suelo2="#6e523a", tapa="#6fbf4a", tapa2="#a4e36e",
         lejos="#bfe6c9", medio="#8fcb9e", cerca="#5f9f6a", brillo="#fff3b0",
         niveles=["Claro del Alba", "Sendero de Hojas", "Cascada Escondida"], semillas=[101, 202, 303],
         jefe="Roble Gruñón", ritmo="Ritmo del Arroyo", bpm=120),
    dict(id="desierto", nombre="Desierto de Óleo", pide=15,
         cielo=("#f5bf86", "#fff0c9"), suelo="#c4803a", suelo2="#a2652c", tapa="#e8b95a", tapa2="#f6dc8a",
         lejos="#f4c39a", medio="#e4a06c", cerca="#cf8750", brillo="#fff7d6",
         niveles=["Dunas Doradas", "Oasis Dibujado", "Ruinas de Arena"], semillas=[404, 505, 606],
         jefe="Escarabajo Dorado", ritmo="Samba de las Dunas", bpm=132),
    dict(id="cumbres", nombre="Cumbres de Tinta", pide=36,
         cielo=("#98b4e6", "#eaf2ff"), suelo="#5b6b8f", suelo2="#46547a", tapa="#e4f0ff", tapa2="#ffffff",
         lejos="#c8d7f4", medio="#a3b8e0", cerca="#7f97c9", brillo="#ffffff",
         niveles=["Ventisca Suave", "Puente de Hielo", "Pico del Trueno"], semillas=[707, 808, 909],
         jefe="Yeti Nubarrón", ritmo="Vals de la Nieve", bpm=144),
    dict(id="taller", nombre="Taller del Pincel", pide=60,
         cielo=("#3a2a66", "#c86cb8"), suelo="#3a2c58", suelo2="#2a1f45", tapa="#ff7eb6", tapa2="#ffc4de",
         lejos="#5d4192", medio="#7a58b2", cerca="#9a74cf", brillo="#ffe9a8",
         niveles=["Galería de Colores", "Almacén de Lienzos", "Torre de Pinceles"], semillas=[111, 222, 333],
         jefe="Maestro Pincel", ritmo="Gran Final de Pinceles", bpm=152),
]

# dentro de un capítulo hay 5 cuadros: 0,1,2 = niveles, 3 = jefe, 4 = ritmo
CUADROS_POR_CAP = 5
GOTITAS_NIVEL = 10           # por nivel: 8 normales + el Rey (8) y la Reina (9)
GOTITAS_CAP = 3 * GOTITAS_NIVEL + 3      # tres niveles + las 3 del jefe
SOLIDOS = "#xX"              # bloques que no se atraviesan (x se rompe, X pide puñetazo cargado o picado)
PISABLES = "#=xX"            # sobre lo que se puede andar


def id_cuadro(cap_i, k):
    nombre = ("n1", "n2", "n3", "jefe", "ritmo")[k]
    return f"{CAPITULOS[cap_i]['id']}-{nombre}"


# ============================================================== DATOS: trozos de nivel
# Cada trozo mide 16 columnas.  Las últimas 3 filas son el suelo; la fila de encima es "la fila
# por la que se anda".  Los trozos se pegan por abajo, así que pueden tener cualquier altura.
#   #  bloque     =  plataforma (se atraviesa desde abajo)     ^  pinchos      o  luz
#   G  jaula con una Gotita   g  Gotita libre   K  jaula del Rey   Q  jaula de la Reina
#   x  bloque que se rompe   X  bloque duro   b  trampolín   B  trampolín grande
#   e  bicho que anda   f  volador   h  erizo (solo se le vence a puñetazos)   j  saltarín
#   t  torreta   z  sierra que va y viene   Z  sierra que sube y baja
#   C  punto de control         P  inicio             F  final
def _suelo(*huecos):
    f = ["#"] * ANCHO_TROZO
    for ini, n in huecos:
        for i in range(ini, ini + n):
            f[i] = " "
    f = "".join(f)
    return [f, f, f]


def _tr(dif, arriba, huecos=()):
    return dif, [a.ljust(ANCHO_TROZO) for a in arriba] + _suelo(*huecos)


TROZOS = {
    "inicio": _tr(0, ["", "", "", "      ooo", "   P"]),
    "fin": _tr(0, ["", "", "      ooo", "", "           F"]),
    "control": _tr(0, ["", "", "", "      ooo", "        C"]),
    "llano": _tr(0, ["", "", "      ooo", "", "   o        o"]),
    "enemigo": _tr(0, ["", "", "", "    ooooo", "         e"]),
    "foso": _tr(0, ["", "", "", "      ooo", ""], [(6, 3)]),
    "colina": _tr(0, ["", "", "        oo", "       ####", "     ########"]),
    "plat_g": _tr(0, ["", "           G", "          ====", "   ===  o", "  o"]),
    "resorte": _tr(0, ["", "           G", "          ===", "       o", "    b"]),
    "muro": _tr(1, ["", "      ooo", "", "       #", "       #"]),
    "fila_enemigos": _tr(1, ["", "", "     ooo   ooo", "", " e     e    e"]),
    "pinchos": _tr(1, ["", "", "", "      ooo", "     o^^^o"]),
    "foso_ancho": _tr(1, ["", "", "     oooooo", "       ==", ""], [(5, 6)]),
    "fosos_rapidos": _tr(2, ["", "", "", "     o   o   o", ""], [(4, 2), (10, 2)]),
    "voladores": _tr(2, ["", "", "  ooo   f  ooo", "    f      f", ""]),
    "torre": _tr(2, ["", "", "      G", "    ======", "     #  #", "     #  #", "     #  #",
                     "  o        o", ""]),
    "pilares": _tr(2, ["", "", "      oo", "         ##", "    ##  ####"]),
    "pinchos_plat": _tr(3, ["", "", "     oo  oo", "     ==  ==", "    ^^^^^^^^"]),
    "foso_volador": _tr(3, ["", "", "      ooo", "       f", ""], [(5, 6)]),
    "tropa": _tr(3, ["", "", "    ooo  ooo", "        f", "  e    e     e"]),
    # --- trozos nuevos
    "pareja": _tr(0, ["", "", "     ooo   ooo", "", "    e       e"]),
    "escalera": _tr(1, ["", "", "       oo", "     ######", "   ##########", " ##############"]),
    "islas": _tr(2, ["", "", "    ooo ooo", "", "     ==  ==", ""], [(3, 10)]),
    "tunel": _tr(2, ["", "", "      o  o", "     ######", "     ######", "      o  o"]),
    "plat_enemigos": _tr(2, ["", "      ooooo", "", "    e    e", "  ===========", "  o  o  o"]),
    "pozo_jaula": _tr(1, ["", "", "             G", "            ===", "", "", "       ====", "        o", "", "  ===", "   o"]),
    "islas_jaula": _tr(2, ["", "        G", "       ====", "", "    ==    ==", ""], [(2, 12)]),
    # --- trozos con cosas que romper, trampolines y enemigos nuevos
    "muro_roto": _tr(1, ["        x", "        x", "        x", "        x", "        x", "  ooo   x   ooo"]),
    "muro_duro": _tr(2, ["        X", "        X", "        X", "        X", "        X", "  ooo   X   ooo"]),
    "trampolin": _tr(1, ["", "      ooooo", "     =======", "", "", "", "   B"]),
    "erizos": _tr(1, ["", "", "    ooo  ooo", "", "   h      h"]),
    "saltarines": _tr(2, ["", "", "   ooo  ooo", "", "  j       j"]),
    "torretas": _tr(2, ["", "", "      ooo", "", "         t"]),
    "sierra": _tr(2, ["", "", "    ooo   ooo", "", "      z"]),
    "sierras_vert": _tr(3, ["", "", "  ooo  ooo", "     Z", "        e  z"]),
    "pozo_secreto": _tr(0, ["", "", "    ooo  ooo", "", ""]),
    "puente_voladores": _tr(3, ["", "", "    f      f", "  ooo  ooo  ooo", "", ""], [(3, 3), (9, 3)]),
}
TROZOS_JAULA = ["plat_g", "resorte", "torre", "pozo_jaula", "islas_jaula"]
# cada capítulo repite más unos trozos para que se note su estilo
TEMAS = {
    "bosque": ["colina", "escalera", "pareja", "erizos", "trampolin", "saltarines"],
    "desierto": ["pinchos", "tunel", "fosos_rapidos", "sierra", "muro_roto", "erizos"],
    "cumbres": ["islas", "escalera", "pilares", "torretas", "muro_duro", "trampolin"],
    "taller": ["voladores", "plat_enemigos", "tropa", "sierra", "torretas", "saltarines", "muro_duro"],
}
TROZOS_ESPECIALES = {"inicio", "fin", "control", "pozo_secreto"} | set(TROZOS_JAULA)
TROZOS_RITMO = ["llano", "enemigo", "foso", "colina", "muro", "fila_enemigos", "pinchos",
                "fosos_rapidos", "voladores", "pilares", "islas"]

# jefes: nombre, ancho, alto, vida
JEFES = [
    dict(nombre="Roble Gruñón", w=92, h=124, vida=8, color="#7a5230", color2="#4f8a3c"),
    dict(nombre="Escarabajo Dorado", w=110, h=70, vida=9, color="#e0a526", color2="#a56a14"),
    dict(nombre="Yeti Nubarrón", w=100, h=120, vida=10, color="#e8f2ff", color2="#8fb0e0"),
    dict(nombre="Maestro Pincel", w=70, h=90, vida=12, color="#b04dd0", color2="#ffd34d"),
]


# ============================================================== UTILIDADES
def leer_usuario():
    """Lee --usuario NOMBRE de la línea de órdenes (si no llega, 'invitado')."""
    args = sys.argv[1:]
    nombre = ""
    for i, a in enumerate(args):
        if a == "--usuario" and i + 1 < len(args):
            nombre = args[i + 1]
        elif a.startswith("--usuario="):
            nombre = a.split("=", 1)[1]
    return nombre.strip() or "invitado"


CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_PARTIDAS = os.path.join(CARPETA, "partidas")
# el lanzador (Juegos.py) guarda las partidas en su carpeta; si este juego está en una
# subcarpeta, se usa la partidas/ de la carpeta de arriba para compartir el archivo.
if not os.path.isdir(CARPETA_PARTIDAS) and os.path.isdir(os.path.join(os.path.dirname(CARPETA), "partidas")):
    CARPETA_PARTIDAS = os.path.join(os.path.dirname(CARPETA), "partidas")


def ruta_partida(usuario):
    limpio = "".join(c if (c.isalnum() or c in "_-") else "_" for c in usuario)[:40]
    return os.path.join(CARPETA_PARTIDAS, (limpio or "invitado") + ".json")


def entero(v, minimo=0):
    return v if type(v) is int and v >= minimo else None


def nivel_nuevo():
    return {"hecho": False, "luces": 0, "gotitas": [], "mejor": None, "muertes": 0}


def datos_nuevos():
    return {"version": 1, "personaje": "salman", "personaje2": "pimienta", "niveles": {}, "teclas": {"j1": {}, "j2": {}}}


def todos_los_ids():
    return [id_cuadro(c, k) for c in range(len(CAPITULOS)) for k in range(CUADROS_POR_CAP)]


def limpiar_datos(leido):
    """Mezcla lo leído con los valores por defecto, sin fiarse de lo que haya en el archivo."""
    datos = datos_nuevos()
    if not isinstance(leido, dict):
        return datos
    tec = leido.get("teclas")
    if isinstance(tec, dict):
        for q in ("j1", "j2"):
            e = tec.get(q)
            if isinstance(e, dict):
                datos["teclas"][q] = {a: k for a, k in e.items()
                                      if a in ACCIONES and isinstance(k, str) and 0 < len(k) <= 20}
    for clave in ("personaje", "personaje2"):
        if leido.get(clave) in PERSONAJE_IDS:
            datos[clave] = leido[clave]
    niveles = leido.get("niveles") if isinstance(leido.get("niveles"), dict) else {}
    for nid in todos_los_ids():
        e = niveles.get(nid)
        if not isinstance(e, dict):
            continue
        d = nivel_nuevo()
        d["hecho"] = e.get("hecho") is True
        d["luces"] = entero(e.get("luces")) or 0
        d["muertes"] = entero(e.get("muertes")) or 0
        d["mejor"] = entero(e.get("mejor"), 1)
        if isinstance(e.get("gotitas"), list):
            d["gotitas"] = sorted({g for g in e["gotitas"] if type(g) is int and 0 <= g < GOTITAS_NIVEL})
        datos["niveles"][nid] = d
    return datos


def mapa_teclas(datos, q):
    """Teclas de cada acción del jugador q (0 o 1): las de fábrica, cambiadas por las que eligió."""
    mapa = dict(TECLAS_J1 if q == 0 else TECLAS_J2)
    for accion, tecla in datos["teclas"]["j%d" % (q + 1)].items():
        mapa[accion] = (tecla,)
    return mapa


NOMBRES_ACCION = {"izq": "Izquierda", "der": "Derecha", "arriba": "Arriba / apuntar", "abajo": "Abajo / agacharse",
                  "salto": "Saltar", "ataque": "Puñetazo", "correr": "Correr", "murfy": "Murfy (aún no hace nada)"}
NOMBRES_TECLA = {"space": "Espacio", "shift_l": "Mayús izq.", "shift_r": "Mayús der.", "left": "←", "right": "→",
                 "up": "↑", "down": "↓", "slash": "/", "period": ".", "comma": ",", "return": "Enter",
                 "control_l": "Ctrl izq.", "control_r": "Ctrl der.", "alt_l": "Alt izq.", "alt_r": "Alt der.",
                 "tab": "Tab", "backspace": "Retroceso"}


def nombre_tecla(k):
    return NOMBRES_TECLA.get(k, k.upper() if len(k) == 1 else k)


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            leido = json.load(f)
        return leido if isinstance(leido, dict) else {}
    except (OSError, ValueError):
        return {}                       # la primera vez no hay archivo


def cargar_datos(ruta):
    return limpiar_datos(leer_json(ruta).get("salman"))


def guardar_datos(ruta, datos):
    """Guarda sin romper nada: escribe en .tmp y luego lo cambia de golpe (os.replace).
    Respeta lo que otros juegos hayan guardado en el mismo archivo."""
    try:
        todo = leer_json(ruta)
        todo["salman"] = datos
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(todo, f, ensure_ascii=False, indent=1)
        os.replace(tmp, ruta)
        return True
    except (OSError, TypeError, ValueError) as e:
        print(f"No he podido guardar la partida: {e}")
        return False


def datos_de(datos, nid):
    return datos["niveles"].get(nid) or nivel_nuevo()


def total_gotitas(datos):
    return sum(len(d["gotitas"]) for d in datos["niveles"].values())


def total_luces(datos):
    return sum(d["luces"] for d in datos["niveles"].values())


def cap_abierto(datos, i):
    if i <= 0:
        return True
    if not datos_de(datos, id_cuadro(i - 1, 4))["hecho"]:
        return False
    # si ya habías jugado aquí con las reglas antiguas, no se vuelve a cerrar
    ya_jugado = any(datos_de(datos, id_cuadro(i, k))["hecho"] for k in range(CUADROS_POR_CAP))
    return ya_jugado or total_gotitas(datos) >= CAPITULOS[i]["pide"]


def cuadro_abierto(datos, cap_i, k):
    """¿Se puede entrar en este cuadro?"""
    if not cap_abierto(datos, cap_i):
        return False
    if k < 3:
        return True
    if k == 3:
        return all(datos_de(datos, id_cuadro(cap_i, n))["hecho"] for n in range(3))
    return datos_de(datos, id_cuadro(cap_i, 3))["hecho"]


def motivo_cerrado(datos, cap_i, k):
    if cap_i > 0 and not datos_de(datos, id_cuadro(cap_i - 1, 4))["hecho"]:
        return "Termina el ritmo anterior"
    if total_gotitas(datos) < CAPITULOS[cap_i]["pide"]:
        return f"Hacen falta {CAPITULOS[cap_i]['pide']} gotitas"
    if k == 3:
        return "Pasa los 3 niveles"
    return "Vence al jefe"


def mezclar(c1, c2, t):
    """Color a medio camino entre dos colores #rrggbb."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def choca(a, b):
    """¿Se tocan dos rectángulos (x, y, ancho, alto)?"""
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def tiempo_texto(pasos):
    s = pasos / FPS
    return f"{int(s // 60)}:{s % 60:04.1f}"


# ============================================================== NIVELES (mapas)
class Nivel:
    """Un mapa: baldosas fijas (# = ^ x X) y listas de cosas que se colocan al empezar."""

    TAM_ENEMIGO = {"e": (26, 26), "f": (26, 22), "h": (30, 24), "j": (26, 26), "t": (28, 28), "z": (30, 30),
                   "Z": (30, 30)}
    DESV_ENEMIGO = {"e": 6, "f": 5, "h": 8, "j": 6, "t": 4, "z": 1, "Z": 1}

    def __init__(self, filas):
        self.filas = filas
        self.h, self.w = len(filas), len(filas[0])
        self.celdas = []
        self.luces, self.jaulas, self.enemigos, self.libres = [], [], [], []
        self.resortes, self.controles = [], []
        self.inicio, self.fin = (2 * T, 12 * T), None
        self.ruta = []                      # ayuda para los bots de prueba
        sig = 0                             # número de la siguiente Gotita normal
        for r, fila in enumerate(filas):
            nueva = []
            for c, ch in enumerate(fila):
                nueva.append(ch if ch in "#=^xX" else " ")
                if ch == "o":
                    self.luces.append((c * T + 16, r * T + 16))
                elif ch == "G":
                    self.jaulas.append((c * T + 2, r * T + 2, min(sig, 7), "G"))
                    sig += 1
                elif ch == "g":
                    self.libres.append((c * T + 16, r * T + 16, min(sig, 7)))
                    sig += 1
                elif ch == "K":
                    self.jaulas.append((c * T + 2, r * T + 2, 8, "K"))
                elif ch == "Q":
                    self.jaulas.append((c * T + 2, r * T + 2, 9, "Q"))
                elif ch in self.TAM_ENEMIGO:
                    self.enemigos.append((ch, c * T + 3, r * T + self.DESV_ENEMIGO[ch]))
                elif ch == "b":
                    self.resortes.append((c, r, RESORTE_V))
                elif ch == "B":
                    self.resortes.append((c, r, RESORTE_V * 1.4))
                elif ch == "C":
                    self.controles.append((c * T, r * T))
                elif ch == "P":
                    self.inicio = (c * T + 5, r * T - 2)
                elif ch == "F":
                    self.fin = (c * T, r * T - 32)
            self.celdas.append(nueva)
        self._runs = None

    def tile(self, c, r):
        if c < 0 or c >= self.w:
            return "#"
        if r < 0 or r >= self.h:
            return " "
        return self.celdas[r][c]

    def runs(self):
        """Tiras de baldosas sólidas para dibujar: (c0, c1, fila, 'tapa' o 'dentro')."""
        if self._runs is None:
            runs = []
            for r in range(self.h):
                c = 0
                while c < self.w:
                    if self.celdas[r][c] != "#":
                        c += 1
                        continue
                    arriba = self.tile(c, r - 1) != "#"
                    c0 = c
                    while c + 1 < self.w and self.celdas[r][c + 1] == "#" and \
                            (self.tile(c + 1, r - 1) != "#") == arriba:
                        c += 1
                    runs.append((c0, c, r, arriba))
                    c += 1
            self._runs = runs
        return self._runs


def componer(trozos, filas_tot=FILAS):
    """Pega trozos (listas de filas) uno detrás de otro, alineados por abajo."""
    filas = [""] * filas_tot
    for tz in trozos:
        relleno = filas_tot - len(tz)
        for r in range(filas_tot):
            filas[r] += " " * ANCHO_TROZO if r < relleno else tz[r - relleno]
    return filas


def elegir(rng, nombres, evitar):
    opciones = [n for n in nombres if n != evitar] or nombres
    return rng.choice(opciones)


# ---- niveles con varios pisos: se baja por pozos, se sube por chimeneas y hay salas secretas
PISO_H = 14                  # filas de un piso: 11 de aire y 3 de suelo
ROCA = 4                     # filas de roca maciza entre un piso y el siguiente
SALA = (0, 4)                # columnas (del trozo final) de la sala secreta junto al pozo
POZO = (6, 11)               # columnas del pozo o chimenea dentro del último trozo


def _poner(g, r, c, ch):
    if 0 <= r < len(g) and 0 <= c < len(g[0]):
        g[r][c] = ch


def _variar_enemigos(rng, filas, dif):
    """Cambia algunos bichos normales por erizos y saltarines según la dificultad."""
    opciones = ["e", "e", "h"] if dif == 1 else (["e", "h", "j"] if dif >= 2 else ["e"])
    return ["".join(rng.choice(opciones) if ch == "e" else ch for ch in f) for f in filas]


def _fosos_con_pinchos(filas):
    """Los fosos tienen dos filas de profundidad y pinchos en el fondo (se sale saltando)."""
    f = [list(x) for x in filas]
    for c in range(len(f[0])):
        if f[11][c] == " " and f[12][c] == " " and f[13][c] == " ":
            f[13][c] = "#"
            f[12][c] = "^"
    return ["".join(x) for x in f]


def nivel_aventura(cap_i, k):
    """Un nivel de tres pisos. Cada piso se recorre en un sentido y se pasa al siguiente por un pozo
    (bajando) o una chimenea con repisas (subiendo). Tiene 8 Gotitas normales, el Rey y la Reina
    escondidos en salas secretas (una tras un bloque que se rompe a puñetazos, otra bajo el suelo)."""
    rng = random.Random(CAPITULOS[cap_i]["semillas"][k] + 4242)
    dif = min(4, cap_i + k)
    sube = (cap_i + k) % 2 == 1
    npisos, ntr = 3, 7 + dif // 3
    W = ANCHO_TROZO * ntr
    alto = 3 + npisos * PISO_H + (npisos - 1) * ROCA + 2
    g = [["#"] * W for _ in range(alto)]
    y0 = lambda p: 3 + p * (PISO_H + ROCA)
    orden = [2, 1, 0] if sube else [0, 1, 2]
    tema = TEMAS[CAPITULOS[cap_i]["id"]]
    jaulas_por_piso = [2, 2, 1]
    ax = lambda esp, l: W - 1 - l if esp else l
    pozo_sec = None
    for o, p in enumerate(orden):
        esp = o % 2 == 1
        medios = ntr - 2
        nombres = ["inicio" if o == 0 else "llano"] + [None] * medios + ["fin" if o == npisos - 1 else "llano"]
        libres = list(range(1, ntr - 1))
        rng.shuffle(libres)
        for i in libres[:jaulas_por_piso[o]]:
            nombres[i] = "jaula"
        resto = [i for i in libres[jaulas_por_piso[o]:]]
        if o == 1:
            pozo_sec = resto.pop(0)
            nombres[pozo_sec] = "pozo_secreto"
        nombres[resto.pop(0)] = "control"
        ultimo = None
        for i in range(1, ntr - 1):
            prog = (o * ntr + i) / (npisos * ntr)
            limite = min(dif, round(dif * prog * 1.15))
            if nombres[i] == "jaula":
                cand = [n for n in TROZOS_JAULA if TROZOS[n][0] <= max(limite, 1)]
                nombres[i] = elegir(rng, cand, ultimo)
            elif nombres[i] is None:
                comunes = [n for n, (d, _) in TROZOS.items() if d <= limite and n not in TROZOS_ESPECIALES]
                comunes += [n for n in tema if TROZOS[n][0] <= limite] * 2
                nombres[i] = elegir(rng, comunes, ultimo)
            ultimo = nombres[i]
        filas = componer([_variar_enemigos(rng, TROZOS[n][1], dif) for n in nombres], PISO_H)
        filas = _fosos_con_pinchos(filas)
        if esp:
            filas = [f[::-1] for f in filas]
        for r in range(PISO_H):
            for c in range(W):
                g[y0(p) + r][c] = filas[r][c]
    ruta = dict(orden=orden, W=W, y0=[y0(p) for p in range(npisos)], trans=[], sala=None)
    # ---- pasos de un piso a otro
    for o in range(npisos - 1):
        p, p2 = orden[o], orden[o + 1]
        esp = o % 2 == 1
        yu = y0(min(p, p2))
        col = lambda l: ax(esp, (ntr - 1) * ANCHO_TROZO + l)
        pozo = [col(l) for l in range(POZO[0], POZO[1] + 1)]
        for r in range(yu + 11, yu + 18):
            for c in pozo:
                g[r][c] = " "
        repisas = []
        if p2 < p:                                           # sube: chimenea con repisas cada 3 filas
            for kk in range(1, 6):
                lado = (9, 11) if kk in (1, 3) else (6, 8)
                fila = yu + 29 - 3 * kk
                for l in range(lado[0], lado[1] + 1):
                    g[fila][col(l)] = "="
                repisas.append((fila, min(col(lado[0]), col(lado[1])), max(col(lado[0]), col(lado[1]))))
        else:                                                # baja: una repisa pegada a la sala secreta
            for l in range(6, 9):
                g[yu + 17][col(l)] = "="
        for r in range(yu + 13, yu + 17):                    # sala secreta (bajo el suelo, junto al pozo)
            for l in range(SALA[0], SALA[1] + 1):
                g[r][col(l)] = " "
        for r in (yu + 15, yu + 16):
            g[r][col(5)] = "x"
        _poner(g, yu + 16, col(2), "K" if o == 0 else "g")
        for l in (1, 3, 4):
            _poner(g, yu + 15, col(l), "o")
        _poner(g, yu + 13, col(9), "g")                      # una Gotita flotando en el pozo
        ruta["trans"].append(dict(tipo="c" if p2 < p else "d", cols=(min(pozo), max(pozo)), yu=yu,
                                  repisas=repisas, esp=esp))
    # ---- sala secreta bajo el suelo del piso del medio (se entra rompiendo el suelo con un golpe en picado)
    esp, p = True, orden[1]
    y = y0(p)
    col = lambda l: ax(esp, pozo_sec * ANCHO_TROZO + l)
    for r in range(y + 12, y + 16):
        for l in range(3, 13):
            g[r][col(l)] = " "
    for l in (7, 8):
        g[y + 11][col(l)] = "x"
    for l in range(6, 10):
        g[y + 14][col(l)] = "="
    g[y + 15][col(11)] = "Q"
    for l in (4, 5):
        g[y + 15][col(l)] = "o"
    ruta["sala"] = dict(cols=(min(col(7), col(8)), max(col(7), col(8))), y=y)
    filas = ["".join(f) for f in g]
    # Cuento las cosas importantes: 8 Gotitas normales, el Rey y la Reina
    todo = "".join(filas)
    assert todo.count("G") + todo.count("g") == 8 and todo.count("K") == 1 and todo.count("Q") == 1, (cap_i, k)
    niv = Nivel(filas)
    niv.ruta = ruta
    return niv


def nivel_ritmo(cap_i):
    rng = random.Random(CAPITULOS[cap_i]["semillas"][0] + 77)
    compases = 18 + cap_i * 2
    secuencia, ultimo = ["inicio"], None
    for i in range(compases):
        n = elegir(rng, TROZOS_RITMO, ultimo)
        secuencia.append(n)
        ultimo = n
        if i == compases // 2:
            secuencia.append("control")
    secuencia.append("fin")
    return Nivel(componer([TROZOS[n][1] for n in secuencia]))


def nivel_arena():
    """Sala del jefe: 30 x 17 baldosas, sin scroll."""
    g = [[" "] * 30 for _ in range(FILAS)]
    for r in range(14):
        g[r][0] = g[r][29] = "#"
    for r in range(14, FILAS):
        g[r] = ["#"] * 30
    for c in list(range(3, 8)) + list(range(22, 27)):
        g[10][c] = "="
    for c in range(12, 18):
        g[7][c] = "="
    g[13][4] = "P"
    return Nivel(["".join(f) for f in g])


def nivel_galeria():
    """El pasillo de la galería: suelo plano; los cuadros se dibujan en la pared."""
    ancho = GALERIA_X0 + len(CAPITULOS) * CUADROS_POR_CAP * GALERIA_PASO + 6
    g = [[" "] * ancho for _ in range(FILAS)]
    for r in range(14, FILAS):
        g[r] = ["#"] * ancho
    g[13][3] = "P"
    return Nivel(["".join(f) for f in g])


# la galería (en baldosas): dónde empieza y cuánto ocupa cada cuadro
GALERIA_X0 = 28            # los capítulos empiezan aquí; antes hay dos cuadros de guía
GUIA_X0 = 12
GALERIA_PASO = 8


def cuadro_x(cap_i, k):
    """Posición x (píxeles) del centro del cuadro k del capítulo cap_i."""
    if cap_i < 0:                          # cuadros de la guía (k = 0 movimientos, 1 objetos)
        return (GUIA_X0 + k * GALERIA_PASO + GALERIA_PASO // 2) * T
    n = cap_i * CUADROS_POR_CAP + k
    return (GALERIA_X0 + n * GALERIA_PASO + GALERIA_PASO // 2) * T


# ============================================================== MANDOS (teclado ahora, red mañana)
class MandoTeclado:
    def __init__(self, teclado, mapa):
        self.teclado, self.mapa = teclado, mapa

    def leer(self):
        k = self.teclado.abajo
        return frozenset(a for a, teclas in self.mapa.items() if any(t in k for t in teclas))


class MandoRemoto:
    """Para el online: la red llama a fijar() con las teclas del otro jugador."""

    def __init__(self):
        self.acciones = frozenset()

    def fijar(self, acciones):
        self.acciones = frozenset(a for a in acciones if a in ACCIONES)

    def leer(self):
        return self.acciones


class Teclado:
    """Teclas pulsadas. Al soltar espera un instante, porque Linux manda 'soltar+pulsar'
    cuando se repite una tecla mantenida."""

    def __init__(self, root):
        self.root = root
        self.abajo, self.nuevas, self.pendientes = set(), set(), {}

    def pulsar(self, e):
        k = e.keysym.lower()
        if k in self.pendientes:
            self.root.after_cancel(self.pendientes.pop(k))
        if k not in self.abajo:
            self.nuevas.add(k)
        self.abajo.add(k)

    def soltar(self, e):
        k = e.keysym.lower()
        if k in self.pendientes:
            self.root.after_cancel(self.pendientes.pop(k))
        self.pendientes[k] = self.root.after(30, lambda: self.quitar(k))

    def quitar(self, k):
        self.pendientes.pop(k, None)
        self.abajo.discard(k)

    def limpiar(self, _e=None):
        for h in self.pendientes.values():
            self.root.after_cancel(h)
        self.pendientes.clear()
        self.abajo.clear()
        self.nuevas.clear()

    def toma(self, *teclas):
        """True si alguna de estas teclas se acaba de pulsar."""
        return any(t in self.nuevas for t in teclas)

    def fin_paso(self):
        self.nuevas.clear()


# ============================================================== COSAS DEL MUNDO
class Jugador:
    def __init__(self, num, pj, x, y):
        self.num, self.pj = num, pj
        self.x, self.y, self.w, self.h = x, y, 22, 34
        self.vx = self.vy = 0.0
        self.dir = 1
        self.suelo = False
        self.pared = 0
        self.coyote = self.buf = 0
        self.planeo = False
        self.desliz = 0
        self.golpe = self.golpe_tipo = self.cd = 0
        self.racha = 0                  # pasos seguidos corriendo
        self.heli = False               # ¿ha vuelto a pulsar salto en el aire? (solo así se planea)
        self.lance = 0                  # pasos que le quedan al ataque en carrera
        self.golpeados = set()
        self.carga = 0
        self.pic = False
        self.resorte = False
        self.bloqueo = 0
        self.caer_t = 0
        self.hp, self.inv = 3, 0
        self.estado = "vivo"            # vivo | burbuja
        self.burbuja_t = 0
        self.luces = 0
        self.muertes = 0
        self.anim = 0
        self.prev = frozenset()
        self.listo = False
        self.buceo = False
        self.plancha = False            # ha saltado desde un barrido: vuela tumbado (solo dibujo)
        self.aterriza = 0               # pasos aplastado tras aterrizar (solo para el dibujo)              # en el aire con abajo: se tira de cabeza hacia el suelo              # Mayús sin dirección: preparado para salir corriendo

    def rect(self):
        return (self.x, self.y, self.w, self.h)

    def rect_golpe(self):
        """Zona del puñetazo (solo mientras golpea)."""
        if self.golpe <= 0:
            return None
        if self.golpe_tipo == 3:                                   # vuelta: a los dos lados
            return (self.x - 54, self.y + 2, self.w + 108, self.h - 6)
        if self.golpe_tipo == 4:                                   # hacia arriba
            return (self.x - 8, self.y - 42, self.w + 16, 48)
        if self.golpe_tipo == 5:                                   # barrido a ras de suelo
            return (self.x - 46, self.y + self.h - 16, self.w + 92, 16)
        alc = ALC_GOLPE.get(self.golpe_tipo, 44)
        y = self.y + 3
        if self.desliz > 0:
            y = self.y
        if self.dir > 0:
            return (self.x + self.w - 4, y, alc, self.h - 10 if self.desliz == 0 else self.h)
        return (self.x + 4 - alc, y, alc, self.h - 10 if self.desliz == 0 else self.h)


class Enemigo:
    def __init__(self, tipo, x, y, fase=0.0):
        self.tipo, self.x, self.y = tipo, x, y
        self.x0, self.y0 = x, y
        self.w, self.h = Nivel.TAM_ENEMIGO[tipo]
        self.vx = -0.9 if tipo == "e" else (-0.6 if tipo == "h" else 0.0)
        self.vy = 0.0
        self.vivo = True
        self.fase = fase
        self.muerto_t = 0
        self.cd = 40 + int(fase * 17) % 50          # espera entre saltos o disparos
        self.dir = -1
        self.suelo = False
        self.inmortal = tipo in ("z", "Z")          # las sierras no se pueden vencer

    def rect(self):
        return (self.x, self.y, self.w, self.h)


class Proyectil:
    def __init__(self, tipo, x, y, vx, vy, r=9, grav=0.0, vida=400):
        self.tipo, self.x, self.y, self.vx, self.vy = tipo, x, y, vx, vy
        self.r, self.grav, self.vida = r, grav, vida

    def rect(self):
        if self.tipo == "onda":
            return (self.x - 14, self.y - 26, 28, 28)
        return (self.x - self.r, self.y - self.r, self.r * 2, self.r * 2)


# ============================================================== JEFES
class Jefe:
    """Un jefe por capítulo. Cada uno tiene su propia forma de atacar (ia0..ia3)."""

    def __init__(self, tipo, x, y_suelo):
        d = JEFES[tipo]
        self.tipo, self.d = tipo, d
        self.w, self.h = d["w"], d["h"]
        self.x = x - self.w / 2
        self.y_suelo = y_suelo
        self.y = y_suelo - self.h
        self.vx = self.vy = 0.0
        self.hp = self.hpmax = d["vida"]
        self.inv = 0
        self.estado, self.et = "espera", 60
        self.dir = -1
        self.vivo = True
        self.ciclo = 0
        self.avisos = []                # [x, tiempo] de los carámbanos
        self.puntos = [(150, 150), (480, 90), (800, 150), (480, 300)]
        self.punto = 1
        self.alfa = 1.0

    def rect(self):
        return (self.x + 6, self.y + 6, self.w - 12, self.h - 8)

    def centro(self):
        return self.x + self.w / 2, self.y + self.h / 2

    def herir(self, n, m):
        if self.inv > 0 or not self.vivo or self.alfa < 1.0:
            return False
        self.hp -= n
        self.inv = 45
        m.temblor = 10
        m.efecto_chispas(self.x + self.w / 2, self.y + self.h / 2, "#ffffff", 10)
        if self.hp <= 0:
            self.vivo = False
            m.jefe_vencido()
        return True

    def fase2(self):
        return self.hp <= self.hpmax // 2

    def cambia(self, estado, t):
        self.estado, self.et = estado, t

    def hacia_jugador(self, m):
        j = m.jugador_cercano(*self.centro())
        self.dir = 1 if j.x + j.w / 2 > self.x + self.w / 2 else -1
        return j

    def gravedad(self):
        self.vy += GRAV
        self.y += self.vy
        if self.y + self.h >= self.y_suelo:
            self.y = self.y_suelo - self.h
            aterriza = self.vy > 2
            self.vy = 0
            return aterriza
        return False

    def paso(self, m):
        if not self.vivo:
            return
        if self.inv > 0:
            self.inv -= 1
        self.et -= 1
        getattr(self, "ia%d" % self.tipo)(m)
        self.x = max(T + 2, min(ANCHO - T - 2 - self.w, self.x))

    # ---- 0: Roble Gruñón: camina, avisa y da un golpetazo que lanza ondas y bellotas
    def ia0(self, m):
        self.gravedad()
        if self.estado == "espera":
            if self.et <= 0:
                self.cambia("anda", 110)
        elif self.estado == "anda":
            self.hacia_jugador(m)
            self.x += self.dir * (1.5 if self.fase2() else 1.1)
            if self.et <= 0:
                self.cambia("avisa", 34)
        elif self.estado == "avisa":
            if self.et <= 0:
                cx = self.x + self.w / 2
                m.proyectiles.append(Proyectil("onda", cx, self.y_suelo, 4.2, 0, vida=300))
                m.proyectiles.append(Proyectil("onda", cx, self.y_suelo, -4.2, 0, vida=300))
                for _ in range(5 if self.fase2() else 3):
                    m.proyectiles.append(Proyectil("bellota", m.rng.randint(60, ANCHO - 60), -20,
                                                   0, 2, r=10, grav=0.18, vida=400))
                m.temblor = 14
                self.cambia("descansa", 80 if self.fase2() else 110)
        elif self.estado == "descansa":
            if self.et <= 0:
                self.cambia("anda", 100)

    # ---- 1: Escarabajo Dorado: embiste de pared a pared y salta lanzando arena
    def ia1(self, m):
        aterriza = self.gravedad()
        if self.estado == "espera":
            self.hacia_jugador(m)
            if self.et <= 0:
                self.ciclo += 1
                self.cambia("avisa" if self.ciclo % 2 else "avisa_salto", 40)
        elif self.estado == "avisa":
            self.hacia_jugador(m)
            if self.et <= 0:
                self.cambia("carga", 200)
        elif self.estado == "carga":
            self.x += self.dir * (8.0 if self.fase2() else 6.5)
            if self.x <= T + 3 or self.x >= ANCHO - T - 3 - self.w:
                m.temblor = 16
                for _ in range(3):
                    m.proyectiles.append(Proyectil("bellota", m.rng.randint(80, ANCHO - 80), -20,
                                                   0, 2, r=10, grav=0.18, vida=400))
                self.cambia("aturdido", 85)
        elif self.estado == "aturdido":
            if self.et <= 0:
                self.cambia("espera", 40)
        elif self.estado == "avisa_salto":
            if self.et <= 0:
                j = self.hacia_jugador(m)
                self.vy = -14.5
                self.vx = max(-6.0, min(6.0, (j.x - self.x) / 38.0))
                self.cambia("salta", 400)
        elif self.estado == "salta":
            self.x += self.vx
            if self.et == 395 or (self.fase2() and self.et == 380):
                cx, cy = self.centro()
                for dx in (-2.5, 0, 2.5):
                    m.proyectiles.append(Proyectil("bola", cx, cy, dx, -3, r=8, grav=0.16, vida=300))
            if aterriza:
                m.temblor = 14
                cx = self.x + self.w / 2
                m.proyectiles.append(Proyectil("onda", cx, self.y_suelo, 4.5, 0, vida=300))
                m.proyectiles.append(Proyectil("onda", cx, self.y_suelo, -4.5, 0, vida=300))
                self.cambia("espera", 60)

    # ---- 2: Yeti Nubarrón: bolas de nieve, carámbanos y saltos
    def ia2(self, m):
        aterriza = self.gravedad()
        if self.estado == "espera":
            self.hacia_jugador(m)
            if self.et <= 0:
                self.ciclo += 1
                tipo = self.ciclo % 3
                self.cambia(("lanza", "hielo", "salto")[tipo], 120 if tipo == 0 else 100)
        elif self.estado == "lanza":
            self.hacia_jugador(m)
            if self.et in (100, 60, 20):
                j = m.jugador_cercano(*self.centro())
                cx, cy = self.centro()
                t = 55.0
                vx = (j.x + j.w / 2 - cx) / t
                vy = (j.y - cy) / t - 0.5 * 0.2 * t
                m.proyectiles.append(Proyectil("nieve", cx, cy - 20, vx, vy, r=11, grav=0.2, vida=300))
            if self.et <= 0:
                self.cambia("espera", 50)
        elif self.estado == "hielo":
            if self.et == 99:
                n = 5 if self.fase2() else 3
                self.avisos = [[m.rng.randint(60, ANCHO - 60), 55] for _ in range(n)]
            for a in self.avisos:
                a[1] -= 1
                if a[1] == 0:
                    m.proyectiles.append(Proyectil("carambano", a[0], -30, 0, 8, r=9, vida=200))
            if self.et <= 0:
                self.avisos = []
                self.cambia("espera", 55)
        elif self.estado == "salto":
            if self.et == 99:
                j = self.hacia_jugador(m)
                self.vy = -15.5
                self.vx = max(-5.5, min(5.5, (j.x - self.x) / 40.0))
            if self.et < 99:
                self.x += self.vx
            if aterriza:
                m.temblor = 16
                cx = self.x + self.w / 2
                m.proyectiles.append(Proyectil("onda", cx, self.y_suelo, 5.0, 0, vida=300))
                m.proyectiles.append(Proyectil("onda", cx, self.y_suelo, -5.0, 0, vida=300))
                self.cambia("espera", 55)

    # ---- 3: Maestro Pincel: vuela, se teletransporta, dispara abanicos y llama a manchas
    def ia3(self, m):
        self.y = self.y + math.sin(m.t * 0.07) * 0.6
        if self.estado == "espera":
            self.hacia_jugador(m)
            if self.et <= 0:
                self.ciclo += 1
                self.cambia("desaparece", 22)
        elif self.estado == "desaparece":
            self.alfa = max(0.0, self.et / 22.0)
            if self.et <= 0:
                nuevo = m.rng.choice([i for i in range(4) if i != self.punto])
                self.punto = nuevo
                px, py = self.puntos[nuevo]
                self.x, self.y = px - self.w / 2, py - self.h / 2
                self.cambia("aparece", 22)
        elif self.estado == "aparece":
            self.alfa = 1.0 - max(0.0, self.et / 22.0)
            if self.et <= 0:
                self.alfa = 1.0
                self.hacia_jugador(m)
                self.cambia(("dispara", "dispara", "llama")[self.ciclo % 3], 70)
        elif self.estado == "dispara":
            veces = (50, 30, 10) if self.fase2() else (40, 10)
            if self.et in veces:
                j = self.hacia_jugador(m)
                cx, cy = self.centro()
                base = math.atan2(j.y + 17 - cy, j.x + 11 - cx)
                for k in range(-2, 3):
                    a = base + k * 0.28
                    m.proyectiles.append(Proyectil("pintura", cx, cy, math.cos(a) * 4.2,
                                                   math.sin(a) * 4.2, r=9, vida=260))
            if self.et <= 0:
                self.cambia("espera", 40 if self.fase2() else 60)
        elif self.estado == "llama":
            if self.et == 35:
                vivos = sum(1 for e in m.enemigos if e.vivo)
                for k in range(max(0, min(2, 3 - vivos))):
                    cx, cy = self.centro()
                    e = Enemigo("f", cx - 13 + (k * 2 - 1) * 30, cy)
                    e.x0, e.y0 = e.x, e.y
                    m.enemigos.append(e)
            if self.et <= 0:
                self.cambia("espera", 50)


# ============================================================== EL MUNDO (toda la lógica del juego)
class Mundo:
    """Un nivel en marcha. paso(entradas) avanza 1/60 s. 'entradas' = una lista con las acciones
    pulsadas por cada jugador (frozenset de ACCIONES). No dibuja nada y usa solo su propio
    generador aleatorio: dos ordenadores con las mismas entradas ven lo mismo (online)."""

    def __init__(self, nivel, personajes, modo="normal", semilla=1, auto=0.0, jefe_tipo=None):
        self.nivel, self.modo, self.auto = nivel, modo, auto
        self.rng = random.Random(semilla)
        self.rv = random.Random(7)             # solo para adornos (no cambia el juego)
        self.t = 0
        ix, iy = nivel.inicio
        self.jugadores = [Jugador(i, p, ix + i * 26, iy) for i, p in enumerate(personajes)]
        self.luces = [[x, y, False] for x, y in nivel.luces]
        self.jaulas = [[x, y, False, idx, tipo] for x, y, idx, tipo in nivel.jaulas]
        self.libres = [[x, y, False, idx] for x, y, idx in nivel.libres]
        self.enemigos = [Enemigo(t, x, y, i * 0.9) for i, (t, x, y) in enumerate(nivel.enemigos)]
        self.resortes = [[c, r, 0, pot] for c, r, pot in nivel.resortes]
        self.controles = [[x, y, False] for x, y in nivel.controles]
        self.proyectiles, self.efectos = [], []
        self.gotas = set()
        self.cp = None
        self.cam = self.camy = 0.0
        self.temblor = 0
        self.terminado = False
        self.fin_t = 0
        self.muertes = 0
        self.jefe = Jefe(jefe_tipo, ANCHO * 0.72, 14 * T) if jefe_tipo is not None else None
        self.luces_total = len(self.luces)
        self.centrar_camara()

    # ------------------------------------------------------------ utilidades
    def vivos(self):
        v = [j for j in self.jugadores if j.estado == "vivo"]
        return v or self.jugadores

    def jugador_cercano(self, x, y):
        return min(self.vivos(), key=lambda j: abs(j.x - x) + abs(j.y - y))

    def efecto(self, tipo, x, y, vx=0.0, vy=0.0, vida=20, color="#ffffff", r=4):
        if len(self.efectos) < 220:
            self.efectos.append([tipo, x, y, vx, vy, vida, vida, color, r])

    def efecto_chispas(self, x, y, color, n=8):
        for _ in range(n):
            a = self.rv.random() * 6.283
            v = 1 + self.rv.random() * 3.5
            self.efecto("chispa", x, y, math.cos(a) * v, math.sin(a) * v, 24, color, 3)

    def libre(self, x, y, w, h):
        """¿Cabe la caja sin tocar ningún bloque?"""
        for r in range(int(y // T), int((y + h - 0.01) // T) + 1):
            for c in range(int(x // T), int((x + w - 0.01) // T) + 1):
                if self.nivel.tile(c, r) in SOLIDOS:
                    return False
        return True

    # ------------------------------------------------------------ un paso
    def paso(self, entradas):
        self.t += 1
        for j, ent in zip(self.jugadores, entradas):
            self.mover_jugador(j, ent)
        for e in self.enemigos:
            self.mover_enemigo(e)
        self.enemigos = [e for e in self.enemigos if e.vivo or e.muerto_t < 20]
        if self.jefe:
            self.jefe.paso(self)
        self.mover_proyectiles()
        for j in self.jugadores:
            if j.estado == "vivo":
                self.tocar_cosas(j)
        self.mover_camara()
        if self.temblor > 0:
            self.temblor -= 1
        self.mover_efectos()
        if self.fin_t > 0:
            self.fin_t += 1
            if self.fin_t > 170:
                self.terminado = True

    # ------------------------------------------------------------ el jugador
    def mover_jugador(self, j, ent):
        nuevo = ent - j.prev
        j.prev = ent
        j.anim += 1
        if j.estado == "burbuja":
            self.mover_burbuja(j, nuevo)
            return
        if self.modo == "galeria":
            j.hp, j.inv = 3, 0
        for nombre in ("inv", "cd", "bloqueo", "golpe", "caer_t", "aterriza"):
            if getattr(j, nombre) > 0:
                setattr(j, nombre, getattr(j, nombre) - 1)
        if self.fin_t > 0:                     # fin de nivel: se quedan quietos celebrando
            ent, nuevo = frozenset(), frozenset()
        eje = (1 if "der" in ent else 0) - (1 if "izq" in ent else 0)
        if self.auto and self.fin_t == 0:
            eje = 1
        correr = "correr" in ent
        j.coyote = 7 if j.suelo else max(0, j.coyote - 1)
        j.buf = 8 if "salto" in nuevo else max(0, j.buf - 1)

        # deslizamiento
        if j.desliz > 0:
            j.desliz -= 1
            j.vx *= 0.965
            if j.desliz == 0:
                self.levantar(j)
        elif "abajo" in nuevo and j.suelo and abs(j.vx) > 1.0 and j.lance == 0 and "ataque" not in ent:
            tope = j.racha >= RACHA_TOPE                 # andando o corriendo + abajo: se tira al suelo
            if tope:
                self.empezar_desliz(j, 8.6, 32)
            elif abs(j.vx) > ANDAR + 0.4:
                self.empezar_desliz(j, 7.2, 26)
            else:
                self.empezar_desliz(j, 6.0, 22)
        # movimiento lateral
        if correr and eje != 0 and j.suelo and abs(j.vx) >= CORRER - 0.2 and j.desliz == 0:
            j.racha += 1
        elif eje == 0 or not correr or (j.suelo and abs(j.vx) < 3.0):
            j.racha = 0
        vmax = self.auto or (CORRER_TOPE if correr and j.racha >= RACHA_TOPE else (CORRER if correr else ANDAR))
        if j.racha == RACHA_TOPE and j.suelo:
            self.efecto_chispas(j.x + j.w / 2, j.y + j.h, "#ffffff", 6)
        j.listo = correr and eje == 0 and j.suelo and abs(j.vx) < 0.5 and j.golpe == 0 and j.desliz == 0
        if j.listo and self.t % 9 == 0:                   # escarba el suelo, impaciente
            self.efecto("polvo", j.x + j.w / 2 - j.dir * 10, j.y + j.h - 2, -j.dir * 1.2, -0.4, 14, "#e8dcc0", 4)
        if j.racha >= RACHA_TOPE and j.suelo and self.t % 4 == 0:
            self.efecto("polvo", j.x + j.w / 2 - j.dir * 8, j.y + j.h - 2, -j.dir * 1.5, -0.2, 14, "#f4ecd4", 5)
        if j.planeo:
            vmax *= 1.12
        if j.lance > 0 and "abajo" in nuevo and j.suelo:     # abajo en plena vuelta: pasa a barrido
            j.lance = j.golpe = 0
            self.empezar_desliz(j, max(abs(j.vx), 7.8), 30)
        if j.lance > 0:                                  # vuelta: sigue avanzando un poco y va frenando
            j.lance -= 1
            j.vx = j.dir * (CORRER + (LANCE_V - CORRER) * j.lance / DUR_GOLPE[3])     # impulso que se va gastando
            if self.t % 4 == 0:
                self.efecto("polvo", j.x + j.w / 2 - j.dir * 8, j.y + j.h - 3, -j.dir * 1.2, -0.2, 12, "#ffffff", 5)
            if j.lance == 0:
                j.vx = j.dir * (CORRER if correr else ANDAR)
        elif j.desliz == 0:
            if eje != 0:
                j.dir = eje
                acel = ACEL_SUELO if j.suelo else ACEL_AIRE
                if j.suelo and j.vx * eje < -1.0:             # girar en seco: derrape corto
                    acel = ACEL_FRENO
                    if self.t % 3 == 0:
                        self.efecto("polvo", j.x + j.w / 2, j.y + j.h - 2, -eje * 1.0, -0.3, 12, "#e8dcc0", 4)
                if j.bloqueo > 0:
                    acel *= 0.2
                objetivo = eje * vmax
                if not j.suelo and j.vx * eje > vmax:          # en el aire se conserva el impulso
                    j.vx *= 0.993
                elif j.vx < objetivo:
                    j.vx = min(objetivo, j.vx + acel)
                else:
                    j.vx = max(objetivo, j.vx - acel)
            elif j.suelo:
                j.vx = 0 if abs(j.vx) < 0.5 else j.vx - math.copysign(0.5, j.vx)
            else:
                j.vx *= 0.985
        # salto, salto desde una pared y atravesar plataformas
        if "abajo" in ent and "salto" in nuevo and j.suelo and self.pisa_plataforma(j):
            j.caer_t, j.vy, j.suelo, j.buf = 12, 2.0, False, 0
        elif j.buf > 0 and j.coyote > 0 and j.estado == "vivo":
            j.plancha = j.desliz > 0                     # saltar desde el barrido: sale tumbado
            if j.desliz > 0:
                j.desliz = 0
                self.levantar(j)
            if j.lance > 0:                              # saltar en plena vuelta: conserva el impulso
                j.lance = j.golpe = 0
            j.vy = -SALTO
            j.buf = j.coyote = 0
            j.suelo, j.resorte = False, False
            self.efecto("polvo", j.x + j.w / 2, j.y + j.h, 0, -0.4, 16, "#e8dcc0", 5)
        elif j.buf > 0 and j.pared != 0 and not j.suelo:
            j.vy = -10.6
            j.vx = -j.pared * 5.6
            j.dir = -j.pared
            j.bloqueo = 11
            j.buf = 0
            j.resorte = False
            self.efecto_chispas(j.x + (j.w if j.pared > 0 else 0), j.y + 14, "#ffffff", 5)
        if "salto" in nuevo and not j.suelo and j.buf > 0 and j.pared == 0:
            j.heli = True                               # nueva pulsación en el aire: ya puede planear
        if "salto" not in ent or j.suelo or j.pic:
            j.heli = False
        if "salto" not in ent and j.vy < -4.2 and not j.resorte:
            j.vy = -4.2                         # soltar el salto = salto más corto
        # abajo en el aire (ya bajando): se tira de cabeza; al tocar el suelo sigue deslizándose
        j.buceo = "abajo" in ent and not j.suelo and not j.pic and j.pared == 0 and j.vy > 0 and j.golpe == 0
        # gravedad y planeo
        j.planeo = False
        if j.pic:
            j.vy = 14.0
        elif j.buceo:
            j.vy = min(CAIDA_MAX + 1.5, j.vy + GRAV * 1.3)        # cae solo un poco más rápido
        elif not j.suelo and j.vy > 0 and j.heli and "salto" in ent and j.pared == 0 and j.bloqueo == 0:
            j.planeo = True
            tope = PLANEO_V
            j.vy = max(tope, j.vy - 1.2) if j.vy > tope else min(tope, j.vy + GRAV * 0.3)
        else:
            j.vy = min(CAIDA_MAX, j.vy + GRAV)          # física normal: arriba no se queda flotando
            if j.pared != 0 and j.vy > PARED_V:
                j.vy = PARED_V
        # puñetazo (pulsar) y puñetazo cargado (mantener y soltar)
        if "ataque" in nuevo and j.cd == 0 and not j.pic and correr and j.suelo and abs(j.vx) >= 4.2 \
                and j.desliz == 0 and j.lance == 0 and "arriba" not in ent and "abajo" not in ent:
            self.golpear(j, 3)                           # vuelta (solo en el suelo)
            j.lance = DUR_GOLPE[3]
            j.carga = 0
            self.temblor = max(self.temblor, 3)
            for k in (-1, 1):
                self.efecto("polvo", j.x + j.w / 2, j.y + j.h - 2, k * 2.2, -0.3, 16, "#ffffff", 6)
        elif "ataque" in nuevo and j.cd == 0 and not j.pic and "arriba" in ent:
            self.golpear(j, 4)                           # hacia arriba
            j.carga = 0
        elif "ataque" in nuevo and "abajo" in ent and not j.suelo and not j.pic and j.pared == 0:
            j.pic, j.planeo, j.vx = True, False, 0       # abajo en el aire: golpe en picado
            j.carga = 0
        elif "ataque" in nuevo and j.cd == 0 and not j.pic and "abajo" in ent and j.suelo and j.desliz == 0:
            self.golpear(j, 5)                           # barrido a ras de suelo
            j.carga = 0
        elif "ataque" in nuevo and j.cd == 0 and not j.pic:
            self.golpear(j, 1)
            j.carga = 1
            j.buceo = False
            if j.desliz == 0 and j.suelo and abs(j.vx) < 1.0:
                j.vx = j.dir * 1.6                       # pequeño paso al pegar
        elif "ataque" in ent and j.carga > 0:
            j.carga = min(70, j.carga + 1)
        if "ataque" not in ent and j.carga > 0:
            if j.carga >= 45 and not j.pic:
                self.golpear(j, 2)
                if j.suelo and j.desliz == 0:
                    j.vx = j.dir * 3.2                   # el golpe fuerte te echa un poco hacia delante
                self.temblor = max(self.temblor, 5)
            j.carga = 0
        if j.golpe > 0:
            self.golpe_activo(j)
        # mover y chocar
        suelo_antes = j.suelo
        vy_antes = j.vy
        self.mover_x(j, j.vx)
        self.mover_y(j)
        if j.suelo and not suelo_antes and j.buceo and not j.pic:
            j.buceo = False                              # cae de cabeza: sigue deslizándose (y más rápido)
            self.empezar_desliz(j, max(abs(j.vx) + 1.5, 7.8), 30)
        if j.suelo and not suelo_antes:
            if vy_antes > 4 and j.desliz == 0:
                j.aterriza = 7                           # se aplasta un momento al caer
            j.resorte = False
            self.efecto("polvo", j.x + j.w / 2, j.y + j.h, 0.8, -0.3, 14, "#e8dcc0", 5)
            if j.pic:
                self.impacto(j)
        if j.suelo:
            j.pic = False
            j.plancha = False
        j.pared = self.tocando_pared(j, eje)
        # adentro del escenario (2 jugadores) y fuera del mapa
        if self.modo in ("normal", "ritmo") and len(self.jugadores) > 1:
            j.x = max(self.cam + 2, min(self.cam + ANCHO - j.w - 2, j.x))
        if j.y > self.nivel.h * T + 90 and self.modo != "galeria":
            self.caer(j)
        elif j.y > self.nivel.h * T + 90:
            j.x, j.y = self.nivel.inicio
            j.vx = j.vy = 0

    def empezar_desliz(self, j, vel, dur):
        """Se tira al suelo con la panza y sale disparado hacia donde mira."""
        j.desliz = dur
        j.vx = j.dir * vel
        if j.h == 34:
            j.y += 14
            j.h = 20
        self.efecto("polvo", j.x + j.w / 2, j.y + j.h, -j.dir, -0.5, 18, "#e8dcc0", 6)

    def levantar(self, j):
        """Vuelve a ponerse de pie tras deslizarse (si hay sitio)."""
        if j.h == 34:
            return
        if self.libre(j.x, j.y - 14, j.w, 34):
            j.y -= 14
            j.h = 34
        else:
            j.desliz = 2

    def pisa_plataforma(self, j):
        r = int((j.y + j.h + 1) // T)
        return any(self.nivel.tile(c, r) == "=" for c in range(int(j.x // T), int((j.x + j.w - 1) // T) + 1)) \
            and not any(self.nivel.tile(c, r) in SOLIDOS for c in range(int(j.x // T), int((j.x + j.w - 1) // T) + 1))

    def mover_x(self, j, dx):
        j.x += dx
        if dx == 0:
            return
        for r in range(int(j.y // T), int((j.y + j.h - 0.01) // T) + 1):
            for c in range(int(j.x // T), int((j.x + j.w - 0.01) // T) + 1):
                t = self.nivel.tile(c, r)
                if t == "x" and j.desliz > 0 and abs(j.vx) > 3:
                    self.romper(c, r, False)          # deslizándote rompes los bloques blandos
                    t = self.nivel.tile(c, r)
                if t in SOLIDOS:
                    j.x = c * T - j.w if dx > 0 else (c + 1) * T
                    j.vx = 0
                    return

    def mover_y(self, j):
        antes = j.y + j.h
        j.y += j.vy
        j.suelo = False
        c0, c1 = int(j.x // T), int((j.x + j.w - 0.01) // T)
        if j.vy >= 0:
            fila = int((j.y + j.h) // T)
            for c in range(c0, c1 + 1):
                t = self.nivel.tile(c, fila)
                if t in SOLIDOS or (t == "=" and antes <= fila * T + 0.5 and j.caer_t == 0):
                    j.y = fila * T - j.h
                    j.vy = 0
                    j.suelo = True
                    return
        else:
            fila = int(j.y // T)
            for c in range(c0, c1 + 1):
                if self.nivel.tile(c, fila) in SOLIDOS:
                    j.y = (fila + 1) * T
                    j.vy = 0
                    return

    def tocando_pared(self, j, eje):
        if j.suelo or eje == 0:
            return 0
        x = int((j.x + j.w + 1) // T) if eje > 0 else int((j.x - 2) // T)
        for dy in (6, j.h / 2, j.h - 6):
            if self.nivel.tile(x, int((j.y + dy) // T)) in SOLIDOS:
                return eje
        return 0

    # ------------------------------------------------------------ ataques
    def golpear(self, j, tipo):
        j.golpe_tipo = tipo
        j.golpe = DUR_GOLPE[tipo]
        j.cd = CD_GOLPE[tipo]
        j.golpeados = set()
        self.efecto("golpe", j.x + j.w / 2 + j.dir * 14, j.y + 14, j.dir, 0, 10, "#ffffff", 8)

    def golpe_activo(self, j):
        zona = j.rect_golpe()
        if zona is None:
            return
        dano = (2 if j.golpe_tipo in (2, 3) else 1)
        self.romper_en(zona, j.golpe_tipo >= 2, j)
        for e in self.enemigos:
            if e.vivo and not e.inmortal and id(e) not in j.golpeados and choca(zona, e.rect()):
                j.golpeados.add(id(e))
                self.matar(e)
        for k, ja in enumerate(self.jaulas):
            if not ja[2] and ("j", k) not in j.golpeados and choca(zona, (ja[0], ja[1], 28, 28)):
                j.golpeados.add(("j", k))
                self.romper_jaula(k)
        if self.jefe and "jefe" not in j.golpeados and self.jefe.vivo and choca(zona, self.jefe.rect()):
            if self.jefe.herir(dano, self):
                j.golpeados.add("jefe")
        for o in self.jugadores:
            if o is not j and o.estado == "burbuja" and choca(zona, (o.x - 6, o.y - 6, o.w + 12, o.h + 12)):
                self.revivir(o, o.x, o.y)
        for p in self.proyectiles:
            if p.tipo in ("bola", "nieve", "pintura", "bellota") and choca(zona, p.rect()) and j.golpe_tipo >= 2:
                p.vida = 0
                self.efecto_chispas(p.x, p.y, "#ffffff", 5)

    def impacto(self, j):
        """Aterrizar con un golpe en picado: onda de choque."""
        self.temblor = 8
        cx, cy = j.x + j.w / 2, j.y + j.h
        for k in range(-1, 2, 2):
            for i in range(4):
                self.efecto("polvo", cx, cy, k * (1 + i * 0.8), -0.6, 20, "#ffffff", 6)
        zona = (cx - 74, cy - 40, 148, 44)
        self.romper_en(zona, True)
        for e in self.enemigos:
            if e.vivo and not e.inmortal and e.tipo != "h" and choca(zona, e.rect()):
                self.matar(e)
        for k, ja in enumerate(self.jaulas):
            if not ja[2] and choca(zona, (ja[0], ja[1], 28, 28)):
                self.romper_jaula(k)
        if self.jefe and self.jefe.vivo and choca(zona, self.jefe.rect()):
            self.jefe.herir(2, self)

    def romper_en(self, zona, fuerte, j=None):
        """Rompe los bloques rompibles que toca una zona de golpe."""
        for rr in range(int(zona[1] // T), int((zona[1] + zona[3] - 0.01) // T) + 1):
            for cc in range(int(zona[0] // T), int((zona[0] + zona[2] - 0.01) // T) + 1):
                t = self.nivel.tile(cc, rr)
                if t == "x" or (t == "X" and fuerte):
                    self.romper(cc, rr, fuerte)
                elif t == "X" and j is not None and ("X", cc, rr) not in j.golpeados:
                    j.golpeados.add(("X", cc, rr))
                    self.efecto_chispas(cc * T + 16, rr * T + 16, "#c9d3e0", 6)       # clang: este es duro

    def romper(self, c, r, fuerte):
        """Rompe un bloque rompible y los que estén pegados a él (hasta 24)."""
        n = self.nivel
        t = n.tile(c, r)
        if t not in ("x", "X") or (t == "X" and not fuerte):
            return False
        pila, hechos = [(c, r)], 0
        while pila and hechos < 24:
            cc, rr = pila.pop()
            if n.tile(cc, rr) != t:
                continue
            n.celdas[rr][cc] = " "
            hechos += 1
            self.efecto_chispas(cc * T + 16, rr * T + 16, "#c99a5b" if t == "x" else "#c9d3e0", 5)
            pila += [(cc + 1, rr), (cc - 1, rr), (cc, rr + 1), (cc, rr - 1)]
        self.temblor = max(self.temblor, 6)
        return True

    def matar(self, e):
        e.vivo = False
        e.muerto_t = 0
        self.efecto_chispas(e.x + e.w / 2, e.y + e.h / 2, "#ffe36e", 9)

    def romper_jaula(self, k):
        ja = self.jaulas[k]
        ja[2] = True
        self.gotas.add(ja[3])
        self.efecto_chispas(ja[0] + 14, ja[1] + 14, "#ffe36e" if ja[4] != "G" else "#7ad7ff", 14)
        self.efecto("gotita", ja[0] + 14, ja[1] + 10, 0, -1.4, 90, "#58c8f5", 12)

    # ------------------------------------------------------------ daño y vida
    def herir(self, j, empuje=0):
        if j.inv > 0 or j.estado != "vivo" or self.modo == "galeria" or self.fin_t > 0:
            return
        j.hp -= 1
        j.inv = 100
        j.pic = False
        j.vy = -6.0
        j.vx = empuje * 4.5
        j.bloqueo = 10
        j.desliz = 0
        self.levantar(j)
        self.temblor = 8
        self.efecto_chispas(j.x + j.w / 2, j.y + j.h / 2, "#ff6b6b", 8)
        if j.hp <= 0:
            self.perder(j)

    def caer(self, j):
        if j.inv > 100 - 1 or self.fin_t > 0:
            pass
        j.hp -= 1
        if j.hp <= 0:
            self.perder(j)
        else:
            self.reaparecer(j, conservar=True)

    def perder(self, j):
        j.muertes += 1
        self.muertes += 1
        otros = [o for o in self.jugadores if o is not j and o.estado == "vivo"]
        if otros and self.modo != "ritmo":
            j.estado, j.burbuja_t = "burbuja", 0
            j.vx = j.vy = 0
            j.hp = 0
        else:
            self.reaparecer(j)

    def reaparecer(self, j, conservar=False):
        if self.cp:
            x, y = self.cp
        else:
            x, y = self.nivel.inicio
        if not conservar:
            j.hp = 3
        j.x, j.y = x + j.num * 20, y
        j.vx = j.vy = 0
        j.estado, j.inv, j.pic, j.desliz = "vivo", 100, False, 0
        j.h = 34
        if self.modo in ("normal", "ritmo"):
            self.cam = max(0.0, x - ANCHO * 0.4)
            self.camy = self.objetivo_y(y)

    def revivir(self, j, x, y):
        j.estado, j.hp, j.inv = "vivo", 2, 100
        j.x, j.y, j.vx, j.vy = x, y, 0, -3
        self.efecto_chispas(x + 11, y + 17, "#ffffff", 12)

    def mover_burbuja(self, j, nuevo):
        j.burbuja_t += 1
        vivos = [o for o in self.jugadores if o.estado == "vivo"]
        if not vivos:
            self.reaparecer(j)
            return
        o = min(vivos, key=lambda p: abs(p.x - j.x))
        dx, dy = o.x - j.x, o.y - 40 - j.y
        d = max(1.0, math.hypot(dx, dy))
        j.x += dx / d * 2.6
        j.y += dy / d * 2.6
        if j.burbuja_t > 300 or (d < 34 and "salto" in nuevo):
            self.revivir(j, j.x, j.y)

    # ------------------------------------------------------------ enemigos y proyectiles
    def mover_enemigo(self, e):
        if not e.vivo:
            e.muerto_t += 1
            return
        n = self.nivel
        if e.tipo in ("e", "h"):                              # andan de un lado a otro
            e.x += e.vx
            e.dir = 1 if e.vx > 0 else -1
            frente = e.x + (e.w + 1 if e.vx > 0 else -1)
            c = int(frente // T)
            r = int((e.y + e.h - 1) // T)
            if n.tile(c, r) in SOLIDOS or n.tile(c, r + 1) not in PISABLES:
                e.vx = -e.vx
                e.x += e.vx * 2
        elif e.tipo == "f":                                   # vuela dibujando una curva
            e.x = e.x0 + math.sin(self.t * 0.025 + e.fase) * 62
            e.y = e.y0 + math.sin(self.t * 0.05 + e.fase) * 14
        elif e.tipo == "z":                                   # sierra que va y viene
            e.x = e.x0 + math.sin(self.t * 0.03 + e.fase) * 96
        elif e.tipo == "Z":                                   # sierra que sube y baja
            e.y = e.y0 + math.sin(self.t * 0.03 + e.fase) * 80
        elif e.tipo == "j":
            self.mover_saltarin(e)
        elif e.tipo == "t":
            self.mover_torreta(e)

    def mover_saltarin(self, e):
        """Se queda quieto, mira hacia ti y pega saltos."""
        n = self.nivel
        e.vy = min(CAIDA_MAX, e.vy + GRAV)
        e.y += e.vy
        e.suelo = False
        fila = int((e.y + e.h) // T)
        if e.vy >= 0 and n.tile(int((e.x + e.w / 2) // T), fila) in PISABLES:
            e.y = fila * T - e.h
            e.vy, e.vx, e.suelo = 0.0, 0.0, True
        if e.suelo:
            e.cd -= 1
            j = self.jugador_cercano(e.x, e.y)
            e.dir = 1 if j.x > e.x else -1
            if e.cd <= 0:
                if abs(j.x - e.x) < 320 and abs(j.y - e.y) < 200:
                    e.vy, e.vx, e.cd = -9.8, e.dir * 2.1, 75
                else:
                    e.cd = 25
        else:
            sig = e.x + e.vx
            if n.tile(int((sig + (e.w if e.vx > 0 else 0)) // T), int((e.y + e.h / 2) // T)) in SOLIDOS:
                e.vx = 0.0
            e.x += e.vx

    def mover_torreta(self, e):
        """No se mueve: dispara bolas hacia ti si estás cerca."""
        e.cd -= 1
        j = self.jugador_cercano(e.x, e.y)
        e.dir = 1 if j.x > e.x else -1
        if e.cd <= 0:
            dx, dy = j.x + 11 - (e.x + e.w / 2), j.y + 17 - (e.y + e.h / 2)
            d = math.hypot(dx, dy)
            if d < 460 and abs(dy) < 280:
                self.proyectiles.append(Proyectil("bola", e.x + e.w / 2, e.y + 8, dx / d * 3.2, dy / d * 3.2, r=7,
                                                  vida=220))
                self.efecto_chispas(e.x + e.w / 2, e.y + 8, "#ffd34d", 4)
                e.cd = 125
            else:
                e.cd = 20

    def mover_proyectiles(self):
        for p in self.proyectiles:
            p.vida -= 1
            p.vy += p.grav
            p.x += p.vx
            p.y += p.vy
            c, r = int(p.x // T), int(p.y // T)
            if p.tipo == "onda":
                if p.x < T or p.x > ANCHO - T:
                    p.vida = 0
            elif self.nivel.tile(c, r) in SOLIDOS and p.y > 0:
                p.vida = 0
                self.efecto_chispas(p.x, p.y, "#ffffff", 4)
            elif p.y > self.nivel.h * T + 40 or p.x < -40 or p.x > self.nivel.w * T + 40:
                p.vida = 0
        self.proyectiles = [p for p in self.proyectiles if p.vida > 0]

    # ------------------------------------------------------------ tocar cosas
    def tocar_cosas(self, j):
        r = j.rect()
        cx, cy = j.x + j.w / 2, j.y + j.h / 2
        for lz in self.luces:
            if not lz[2]:
                dx, dy = cx - lz[0], cy - lz[1]
                d2 = dx * dx + dy * dy
                if d2 < 80 * 80 and d2 > 100:
                    lz[0] += dx * 0.07
                    lz[1] += dy * 0.07
                if d2 < 24 * 24:
                    lz[2] = True
                    j.luces += 1
                    self.efecto("chispa", lz[0], lz[1], 0, -1.5, 16, "#ffe36e", 4)
        for ct in self.controles:
            if not ct[2] and choca(r, (ct[0] - 8, ct[1] - 24, 48, 56)):
                ct[2] = True
                self.cp = (ct[0] + 4, ct[1] - 2)
                self.efecto_chispas(ct[0] + 16, ct[1], "#8dffb0", 14)
                for o in self.jugadores:
                    if o.hp > 0:
                        o.hp = 3
        for rs in self.resortes:
            zona = (rs[0] * T, rs[1] * T + 16, T, 16)
            if choca(r, zona) and j.vy >= 0:
                j.vy = -rs[3] * (1.4 if j.pic else 1.0)        # con un golpe en picado rebota mucho más
                j.resorte, j.pic, j.suelo = True, False, False
                rs[2] = 14
                self.efecto_chispas(rs[0] * T + 16, rs[1] * T + 16, "#ffb347", 6)
            if rs[2] > 0:
                rs[2] -= 1 if j is self.jugadores[0] else 0
        # pinchos
        for rr in range(int(j.y // T), int((j.y + j.h - 0.01) // T) + 1):
            for c in range(int(j.x // T), int((j.x + j.w - 0.01) // T) + 1):
                if self.nivel.tile(c, rr) == "^" and choca(r, (c * T + 5, rr * T + 14, 22, 18)):
                    self.herir(j, -j.dir)
        # enemigos
        for lb in self.libres:
            if not lb[2] and abs(cx - lb[0]) < 24 and abs(cy - lb[1]) < 30:
                lb[2] = True
                self.gotas.add(lb[3])
                self.efecto_chispas(lb[0], lb[1], "#7ad7ff", 12)
                self.efecto("gotita", lb[0], lb[1] - 4, 0, -1.4, 90, "#58c8f5", 12)
        for e in self.enemigos:
            if e.vivo and e.inmortal and choca(r, e.rect()):
                self.herir(j, 1 if j.x < e.x else -1)
            elif e.vivo and e.tipo == "h" and choca(r, e.rect()):
                self.herir(j, 1 if j.x < e.x else -1)          # el erizo pincha: solo vale el puñetazo
                if j.vy > 1:
                    j.vy = -7.0
                    j.pic = False
            elif e.vivo and choca(r, e.rect()):
                encima = j.vy > 1 and (j.y + j.h) - e.y < 20
                if encima or j.pic or j.desliz > 0:
                    self.matar(e)
                    if encima and not j.pic:
                        j.vy = -9.5
                        j.resorte = True
                else:
                    self.herir(j, 1 if j.x < e.x else -1)
        # jaulas: pisarlas también las abre
        for k, ja in enumerate(self.jaulas):
            if not ja[2] and j.vy > 2 and choca(r, (ja[0], ja[1] - 4, 28, 12)):
                self.romper_jaula(k)
                j.vy = -8
        # proyectiles
        for p in self.proyectiles:
            if choca(r, p.rect()) and p.tipo != "bellota_quieta":
                if p.tipo != "onda" or j.y + j.h > p.y - 26:
                    self.herir(j, 1 if j.x > p.x else -1)
                    if p.tipo != "onda":
                        p.vida = 0
        # jefe
        b = self.jefe
        if b and b.vivo and choca(r, b.rect()):
            if j.vy > 2 and (j.y + j.h) - b.rect()[1] < 26 and b.inv == 0:
                if b.herir(2, self):
                    j.vy = -11
                    j.resorte = True
                    j.pic = False
            elif b.alfa >= 1.0:
                self.herir(j, 1 if j.x > b.x + b.w / 2 else -1)
        # final del nivel
        fin = self.nivel.fin
        if fin and self.fin_t == 0 and choca(r, (fin[0] - 16, fin[1], 64, 64)):
            self.fin_t = 1
            self.efecto_chispas(fin[0] + 16, fin[1] + 40, "#ffe36e", 24)

    def jefe_vencido(self):
        self.fin_t = max(self.fin_t, 1)
        self.gotas = {0, 1, 2}
        for i in range(30):
            self.efecto_chispas(self.jefe.x + self.rng.randint(0, self.jefe.w),
                                self.jefe.y + self.rng.randint(0, self.jefe.h),
                                self.rng.choice(["#ffe36e", "#ff9a6b", "#ffffff"]), 3)
        self.proyectiles = []
        for e in self.enemigos:
            e.vivo = False

    # ------------------------------------------------------------ cámara y adornos
    def objetivo_y(self, y):
        """Altura de cámara para que el personaje quede un poco por debajo del centro."""
        return max(0.0, min(self.nivel.h * T - ALTO, y - ALTO * 0.55))

    def centrar_camara(self):
        j = self.jugadores[0]
        self.cam = max(0.0, min(self.nivel.w * T - ANCHO, j.x - ANCHO * 0.4))
        self.camy = self.objetivo_y(j.y)

    def mover_camara(self):
        if self.modo == "jefe":
            self.cam = 0.0
            return
        vivos = self.vivos()
        if self.auto:
            objetivo = max(j.x for j in vivos) - 240
        else:
            medio = sum(j.x for j in vivos) / len(vivos)
            objetivo = medio - ANCHO * 0.42 + vivos[0].dir * 36
        objetivo = max(0.0, min(self.nivel.w * T - ANCHO, objetivo))
        self.cam += (objetivo - self.cam) * (0.2 if self.auto else 0.1)
        if self.nivel.h * T > ALTO:                         # niveles con subidas y bajadas
            medio_y = sum(j.y for j in vivos) / len(vivos)
            vy = max(j.vy for j in vivos)
            ob = self.objetivo_y(medio_y + (50 if vy > 6 else 0))   # al caer, mira un poco más abajo
            self.camy += (ob - self.camy) * 0.12

    def mover_efectos(self):
        for e in self.efectos:
            e[1] += e[3]
            e[2] += e[4]
            if e[0] == "chispa":
                e[4] += 0.12
            e[5] -= 1
        self.efectos = [e for e in self.efectos if e[5] > 0]


def az(n):
    """Número 'al azar' (0 a 1) que siempre sale igual para el mismo entero: el paisaje no parpadea."""
    n = (n * 374761393 + 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


# ============================================================== PERSONAJES: esqueleto y dibujo
# Todos miden lo mismo (hitbox 22 x 34) y tienen la misma velocidad, salto y fuerza.
# Cambia su aspecto y su forma de moverse: cómo saltan, cómo planean y cómo pegan.
class Rig:
    """Dibuja a un personaje mirando a la derecha con coordenadas propias: u = hacia delante,
    v = hacia arriba, con los pies en v = 0. Después lo gira y lo voltea según hacia dónde mire."""

    def __init__(self, c, cx, pies, dir, s, sx=1.0, sy=1.0, rot=0.0, pivote=17.0):
        self.c, self.cx, self.pies, self.dir, self.s = c, cx, pies, dir, s
        self.sx, self.sy, self.pv = sx, sy, pivote
        self.cr, self.sr = math.cos(rot), math.sin(rot)

    def p(self, u, v):
        u *= self.sx
        v *= self.sy
        du, dv = u, v - self.pv
        u2 = du * self.cr + dv * self.sr
        v2 = -du * self.sr + dv * self.cr + self.pv
        return self.cx + self.dir * u2 * self.s, self.pies - v2 * self.s

    def poli(self, puntos, color, borde=NEGRO, w=2, suave=False):
        pts = []
        for u, v in puntos:
            pts += self.p(u, v)
        self.c.create_polygon(*pts, fill=color, outline=borde or "", width=w, smooth=suave, tags="din")

    def elipse(self, u, v, ru, rv, color, borde=NEGRO, w=2, ang=0.0, n=14):
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        for i in range(n):
            a = 6.2832 * i / n
            eu, ev = ru * math.cos(a), rv * math.sin(a)
            pts.append((u + eu * ca - ev * sa, v + eu * sa + ev * ca))
        self.poli(pts, color, borde, w)

    def union(self, bolas, color, borde):
        """Varias elipses (u, v, ru, rv) que se funden en una sola silueta (nubes, cabezas)."""
        for u, v, ru, rv in bolas:
            self.elipse(u, v, ru, rv, color, borde, 2)
        for u, v, ru, rv in bolas:
            self.elipse(u, v, ru - 0.9, rv - 0.9, color, None)

    def caja(self, u, v, mw, mh, ang, color, borde=NEGRO, w=2, ch=1.6):
        """Rectángulo con las esquinas cortadas, de medio ancho mw y medio alto mh."""
        base = [(-mw + ch, -mh), (mw - ch, -mh), (mw, -mh + ch), (mw, mh - ch), (mw - ch, mh), (-mw + ch, mh),
                (-mw, mh - ch), (-mw, -mh + ch)]
        ca, sa = math.cos(ang), math.sin(ang)
        self.poli([(u + a * ca - b * sa, v + a * sa + b * ca) for a, b in base], color, borde, w)

    def linea(self, p0, p1, grosor, color, borde=NEGRO):
        x0, y0 = self.p(*p0)
        x1, y1 = self.p(*p1)
        g = grosor * self.s
        if borde:
            self.c.create_line(x0, y0, x1, y1, fill=borde, width=g + 3, capstyle="round", tags="din")
        self.c.create_line(x0, y0, x1, y1, fill=color, width=g, capstyle="round", tags="din")

    def curva(self, puntos, grosor, color):
        pts = []
        for u, v in puntos:
            pts += self.p(u, v)
        self.c.create_line(*pts, fill=color, width=grosor * self.s, tags="din")

    def cinta(self, centro, ancho0, ancho1, color, borde=NEGRO):
        """Tira que se afina (colas, bufandas): lista de puntos (u, v) del centro."""
        n = len(centro)
        arriba, abajo = [], []
        for i, (u, v) in enumerate(centro):
            w = ancho0 + (ancho1 - ancho0) * i / max(1, n - 1)
            arriba.append((u, v + w))
            abajo.append((u, v - w))
        self.poli(arriba + abajo[::-1], color, borde, 2, True)


def pose_vuelta(prog):
    """Vuelta de 360 grados sobre sí mismo, de lado, con los brazos abiertos a la altura normal.
    El cuerpo se ve de lado, luego de frente, luego de espaldas...: sx = cos(ángulo) (negativo = da la vuelta)."""
    a = prog * 6.2832
    cs, sn = math.cos(a), math.sin(a)
    sx = math.copysign(max(0.5, abs(cs)), cs)
    largo = 10.0 * max(0.55, abs(sn)) / abs(sx)           # los brazos se ven largos de frente y cortos de lado,
                                                          # pero en pantalla nunca más largos que un brazo normal
    return dict(lean=0.0, sx=sx, bob=1.0 + abs(sn) * 0.8, pies=[(2.4, 0.8), (-2.4, 0.8)],
                brazo=(1.57, -1.57), largo=largo)


def pose(j, t, forzar=None, quien=""):
    """Postura del cuerpo según lo que hace el jugador. Ángulos: 0 = hacia abajo, + = hacia delante.
    'pies' son los dos pies (delante, detrás) como (u, v)."""
    d = dict(est="quieto", lean=0.0, rot=0.0, bob=0.0, sx=1.0, sy=1.0, ojos="normal", puno=None, carga=0,
             pies=[(2.8, 0.0), (-2.8, 0.0)], brazo=(-0.2, 0.2), ritmo=0.0, mano=None, patada=0.0, giro=None, veloz=0.0,
             aire=None, rafaga=0.0, hipu=0.0)
    vx = abs(j.vx) if j else 0.0
    est = forzar
    if est is None:
        est = "quieto"
        if j is not None:
            if j.inv > 88 and j.estado == "vivo":
                est = "herido"
            elif j.pic:
                est = "picado"
            elif j.desliz > 0:
                est = "deslizar"
            elif j.golpe > 0:
                est = "golpe"
            elif getattr(j, "buceo", False):
                est = "buceo"
            elif j.planeo:
                est = "planeo"
            elif j.pared and not j.suelo:
                est = "pared"
            elif not j.suelo:
                est = "sube" if j.vy < -0.5 else "cae"
            elif vx > 0.8:
                est = "corre"
            elif getattr(j, "listo", False):
                est = "listo"
            elif "arriba" in j.prev:
                est = "mira_arriba"
            elif "abajo" in j.prev:
                est = "mira_abajo"
    d["est"] = est
    ph = t * (0.28 + vx * 0.045)
    d["ritmo"] = ph
    resp = math.sin(t * 0.08)
    if est == "quieto":
        d.update(bob=resp * 0.8, brazo=(-0.2 + resp * 0.06, 0.2 - resp * 0.06))
    elif est == "mira_arriba":                             # echa el cuerpo atrás y mira al cielo
        d.update(rot=-0.38, piv=0.0, brazo=(-0.7, 0.5), sy=1.03, pies=[(4.0, 0.0), (-2.0, 0.0)])
    elif est == "mira_abajo":                              # se agacha y mira al suelo
        d.update(rot=0.5, piv=0.0, bob=-4.0, sy=0.9, brazo=(0.5, 0.8), pies=[(4.0, 0.0), (-4.5, 0.0)])
    elif est == "buceo":                                   # se tira de cabeza hacia el suelo
        d.update(rot=0.95, brazo=(2.9, 2.6), pies=[(1.2, 1.0), (-1.2, 2.2)])
    elif est == "listo":                                   # Mayús sin dirección: agachado, a punto de salir
        pata = max(0.0, math.sin(t * 0.45))
        d.update(lean=0.5, bob=-3.0 + resp * 0.4, brazo=(-1.5, 1.0), sy=0.96,
                 pies=[(7.0, pata * 2.5), (-7.0 - pata * 2.0, 0.0)])
    elif est == "corre" and (j is None or vx <= ANDAR + 0.4):     # andar
        s1, c1 = math.sin(ph), math.cos(ph)
        d.update(lean=0.1, bob=abs(s1) * 1.0, brazo=(-s1 * 0.6, s1 * 0.6),
                 pies=[(s1 * 5.5, max(0.0, c1) * 3.0), (-s1 * 5.5, max(0.0, -c1) * 3.0)])
    elif est == "corre":                                   # correr: zancadas largas, rodillas altas, brazos a tope
        s1, c1 = math.sin(ph), math.cos(ph)
        tope = j.racha >= RACHA_TOPE
        d.update(lean=0.5 if tope else 0.36, bob=abs(s1) * 2.6, sy=1.0 - abs(c1) * 0.04,
                 brazo=((-1.9, -1.6) if tope else (-s1 * 1.5, s1 * 1.5)),
                 pies=[(s1 * 9.5, max(0.0, c1) * 6.5), (-s1 * 9.5, max(0.0, -c1) * 6.5)], veloz=1.0 if tope else 0.5)
    elif est == "sube":                                    # sube estirado, brazos y piernas hacia abajo
        vy = j.vy if j is not None else -6.0
        if vy < -2.5:
            k = min(1.0, (-vy - 2.5) / 6.0)
            d.update(sy=1.0 + 0.14 * k, sx=1.0 - 0.1 * k, brazo=(-0.18, 0.18), pies=[(0.8, 0.0), (-0.8, 0.8)])
        else:                                              # arriba del todo: se inclina un poco y abre los brazos
            k = 1.0 - max(0.0, -vy) / 2.5
            d.update(rot=0.35 * k, brazo=(0.5 + 0.6 * k, -0.5 - 0.6 * k), pies=[(2.0, 1.5), (-1.5, 2.5)])
    elif est == "cae":                                     # cae con los brazos arriba
        sw = math.sin(t * 0.3) * 0.25
        d.update(sy=1.03, brazo=(2.5 + sw, 2.1 - sw), pies=[(3.0, 1.5), (-3.0, 2.5)])
    elif est == "planeo":                                  # se balancea como colgado, con las piernas sueltas
        sw = math.sin(t * 0.09)
        pd = math.sin(t * 0.22)
        d.update(rot=sw * 0.14, bob=1.5 + math.sin(t * 0.18) * 1.0, brazo=(2.75 + sw * 0.15, 2.75 - sw * 0.15),
                 pies=[(1.5 + pd * 3.0, 1.0 + max(0.0, pd) * 2.5), (-1.5 - pd * 3.0, 1.0 + max(0.0, -pd) * 2.5)],
                 aire=t)
    elif est == "golpe":
        d.update(lean=0.28, brazo=(-1.0, 1.57), pies=[(6.0, 0.0), (-5.0, 0.0)])
    elif est == "deslizar":                                # tumbado del todo, panza al suelo y brazos delante
        d.update(rot=1.5708, piv=7.0, brazo=(3.05, 2.85), pies=[(0.6, 0.0), (-0.6, 0.8)])
    elif est == "pared":
        d.update(brazo=(2.7, 2.5), pies=[(3.0, 1.0), (1.5, 4.0)])
    elif est == "picado":
        d.update(sy=0.94, sx=1.06, brazo=(2.9, 2.5), pies=[(3.0, 5.0), (-3.0, 5.0)])
    elif est == "herido":
        d.update(lean=-0.35, brazo=(-2.1, 2.1), pies=[(5.0, 2.0), (-5.0, 3.0)], ojos="x")
    if est == "golpe" and j is not None and j.golpe_tipo == 4:          # uppercut: el puño sube por encima de la cabeza
        total = DUR_GOLPE[4]
        k = min(1.0, (total - j.golpe) / 4.0) if j.golpe > total / 2 else j.golpe / (total / 2.0)
        d.update(lean=-0.12, sy=1.04, brazo=(2.2, -0.6), pies=[(3.0, 1.5 + 3 * k), (-3.0, 0.0)],
                 puno=(0.0, 4), mano=(7.0, 20.0 + 22.0 * k))
    if est == "golpe" and j is not None and j.golpe_tipo == 5:
        d.update(lean=-0.55, bob=-4.0, brazo=(-1.3, -0.7), pies=[(12.0, 0.8), (-6.0, 0.5)])
    if est == "golpe" and j is not None and j.golpe_tipo == 3:
        prog = (DUR_GOLPE[3] - j.golpe) / float(DUR_GOLPE[3])
        d.update(pose_vuelta(prog))
    if est == "golpe" and j is not None and j.golpe > 0 and j.golpe_tipo in (1, 2) and not j.suelo:
        total = DUR_GOLPE[j.golpe_tipo]                     # en el aire: patada
        k = min(1.0, (total - j.golpe) / 4.0) if j.golpe > total / 2 else j.golpe / (total / 2.0)
        d.update(lean=-0.38 * k, hipu=3.5 * k, brazo=(-0.9, 1.9), pies=[(3.0 + 17.0 * k, 3.0 + 5.0 * k), (-3.5, 5.0)],
                 patada=max(0.2, k) * (1.4 if j.golpe_tipo == 2 else 1.0))
    elif est == "golpe":
        if j is not None and j.golpe > 0 and j.golpe_tipo in (3, 4, 5):
            pass
        elif j is not None and j.golpe > 0:
            zona = j.rect_golpe()
            total = DUR_GOLPE.get(j.golpe_tipo, 20)
            prog = min(1.0, (total - j.golpe) / 4.0) if j.golpe > total / 2 else j.golpe / (total / 2.0)
            fuerte = j.golpe_tipo == 2
            d["puno"] = (3.0 + (12.5 if fuerte else 9.0) * max(0.2, prog), j.golpe_tipo)   # brazo estirado
            d.update(lean=(0.5 if fuerte else 0.38) * prog, pies=[(6.0 + (4.0 if fuerte else 2.0) * prog, 0.0), (-7.0, 0.0)])
            if fuerte and prog > 0.6:
                d["rafaga"] = prog                                           # estrella de impacto en el puño
        else:
            d["puno"] = (11.0, 1)
    if j is not None and j.carga > 14 and est in ("quieto", "corre", "cae", "sube"):
        d["brazo"] = (d["brazo"][0], -1.35)
        d["carga"] = j.carga
    if j is not None and j.suelo and getattr(j, "aterriza", 0) > 0 and est in ("quieto", "corre", "listo"):
        k = j.aterriza / 7.0
        d.update(sy=1.0 - 0.22 * k, sx=1.0 + 0.16 * k, bob=d["bob"] - 3.0 * k,
                 brazo=(1.2 * k + d["brazo"][0] * (1 - k), -1.2 * k + d["brazo"][1] * (1 - k)))
    if j is not None and getattr(j, "plancha", False) and est in ("sube", "cae"):
        est = d["est"] = "buceo"                         # saltó desde el barrido: vuela tumbado
    if est == "buceo":                                   # de cabeza: cuanto más rápido cae, más apunta al suelo
        vy = j.vy if j is not None else 6.0
        rot = 1.35 + 0.25 * max(-1.0, vy / 6.0) if vy < 0 else 1.75 + 0.75 * min(1.0, vy / 10.0)
        d.update(rot=rot, lean=0.0, sx=1.0, sy=1.0, bob=0.0, brazo=(3.0, 2.8), pies=[(0.6, 0.0), (-0.6, 0.8)])
    # ---- cada personaje salta, planea y se mueve a su manera
    elif quien == "salman" and est == "planeo":
        ala = math.sin(t * 0.25) * 0.25
        d["brazo"] = (-2.3 + ala, 2.3 - ala)                  # abre las membranas y las agita
    elif quien == "nubi":
        if est == "sube":
            d.update(sx=0.86, sy=1.2)
        elif est == "planeo":
            d.update(sx=1.18, sy=1.18, brazo=(-1.6, 1.6))     # se hincha
        elif est == "cae":
            d.update(sx=1.06, sy=0.94)
    elif quien == "bolt":
        if est == "sube":
            d.update(sx=1.0, sy=1.0, brazo=(0.3, 0.5), pies=[(1.5, 1.0), (-1.5, 1.0)])
        elif est == "planeo":
            d["brazo"] = (-0.5, 0.7)
    if d["ojos"] == "normal" and (t // 6) % 27 == 0:
        d["ojos"] = "cierra"
    return d


def anclas(po):
    """Puntos del esqueleto: cadera, hombro, cuello, cabeza, pies y manos (delantera, trasera)."""
    lean = po["lean"]
    sl, cl = math.sin(lean), math.cos(lean)
    hip = (po.get("hipu", 0.0), 11.0 + po["bob"])
    hom = (hip[0] + sl * 7.5, hip[1] + cl * 7.5)
    cue = (hip[0] + sl * 9.5, hip[1] + cl * 9.5)
    cab = (hip[0] + sl * 15.5, hip[1] + cl * 15.5)
    largo = po.get("largo", 10)
    manos = [(hom[0] + math.sin(b) * largo, hom[1] - math.cos(b) * largo) for b in po["brazo"]]
    if po.get("mano"):
        manos[0] = (hom[0] + po["mano"][0], hip[1] + po["mano"][1] - 11.0)
    elif po["puno"]:
        manos[0] = (hom[0] + po["puno"][0], hom[1] - 0.5)
    return hip, hom, cue, cab, po["pies"], manos


def rodilla(hip, pie):
    """Rodilla de una pierna de dos huesos (cinemática inversa sencilla)."""
    L = 6.3
    dx, dy = pie[0] - hip[0], pie[1] - hip[1]
    d = max(0.01, math.hypot(dx, dy))
    if d > 2 * L - 0.2:
        k = (2 * L - 0.2) / d
        dx, dy, d = dx * k, dy * k, 2 * L - 0.2
        pie = (hip[0] + dx, hip[1] + dy)
    h = math.sqrt(max(0.0, L * L - (d / 2) ** 2))
    return (hip[0] + dx / 2 - dy / d * h, hip[1] + dy / 2 + dx / d * h), pie


def pierna(r, hip, pie, grosor, color, borde=NEGRO):
    kn, pie = rodilla(hip, pie)
    r.linea(hip, kn, grosor, color, borde)
    r.linea(kn, pie, grosor, color, borde)
    return kn, pie


def ojo_cierra(r, po, u, v, ancho=2.4):
    """Dibuja un ojo cerrado o de herido; devuelve True si ya lo ha dibujado."""
    if po["ojos"] == "cierra":
        r.linea((u - ancho, v), (u + ancho, v), 0.8, NEGRO, None)
        return True
    if po["ojos"] == "x":
        r.linea((u - 1.6, v - 1.6), (u + 1.6, v + 1.6), 0.8, NEGRO, None)
        r.linea((u - 1.6, v + 1.6), (u + 1.6, v - 1.6), 0.8, NEGRO, None)
        return True
    return False


def llama(r, u, v, largo, t, ancho=2.6):
    """Llama que apunta hacia atrás (hacia -u)."""
    f = largo + math.sin(t * 0.9) * 1.8
    r.poli([(u, v + ancho), (u - f, v), (u, v - ancho)], "#ff9a3c", "#b84a10", 1)
    r.poli([(u, v + ancho * 0.5), (u - f * 0.6, v), (u, v - ancho * 0.5)], "#ffe36e", None)


# ---------------------------------------------------------------- Salman, la salamandra
def dib_salman(r, po, t, j, pj):
    V, V2, BAR, NAR = "#6fcf5a", "#4aa83f", "#f6efb8", "#ff9a3c"
    hip, hom, cue, cab, (pf, pb), (mf, mb) = anclas(po)
    est, lean = po["est"], po["lean"]
    mid = ((hip[0] + cue[0]) / 2, (hip[1] + cue[1]) / 2)
    # cola larga que se mueve sola
    cen = []
    for k in range(7 if est != "deslizar" else 0):
        subida = k * 0.9 if est in ("corre", "sube") else (-k * 0.25 if est == "cae" else 0.0)
        enroll = math.sin(k * 0.55) * 5 * k / 6 if est == "sube" else 0.0       # al saltar se enrosca
        cen.append((hip[0] - 3 - 4.0 * k + enroll, hip[1] - 1 + math.sin(t * 0.16 - k * 0.8) * (1 + k * 0.45)
                    + subida + enroll))
    if est == "deslizar":                                      # tumbado: la cola se arrastra por detrás
        cen = [(hip[0] + 3 + math.sin(t * 0.3 - k) * 0.6, hip[1] - 2 - 4.0 * k) for k in range(7)]
    r.cinta(cen, 3.6, 0.8, V)
    r.elipse(cen[-1][0], cen[-1][1], 2.2, 2.2, NAR)
    r.linea(hom, mb, 3.2, V2)
    r.elipse(mb[0], mb[1], 2.3, 2.3, V2)
    pierna(r, hip, pb, 3.6, V2)
    r.elipse(pb[0] + 1.6, pb[1] + 1.2, 3.8, 2.4, V2)
    pierna(r, hip, pf, 3.6, V)
    r.elipse(pf[0] + 1.6, pf[1] + 1.2, 3.8, 2.4, V)
    if est == "planeo":                                       # membranas de lagarto planeador
        r.poli([mb, hom, mf, (hip[0] + 5, hip[1] - 2), (hip[0] - 5, hip[1] - 2)], NAR, "#b25a14", 2)
        for m in (mb, mf):
            r.linea((hom[0], hom[1] - 1), (m[0] * 0.8 + hip[0] * 0.2, m[1] * 0.55 + hip[1] * 0.45), 0.5, "#b25a14", None)
    r.elipse(mid[0], mid[1], 6.4, 6.9, V, ang=-lean)
    r.elipse(mid[0] + 2.2, mid[1] - 0.6, 3.6, 5.0, BAR, None, ang=-lean)
    for i in range(3):                                         # cresta naranja en la espalda
        v = mid[1] + 3 - i * 3.2
        r.poli([(mid[0] - 6.0, v + 1.6), (mid[0] - 9.2, v), (mid[0] - 6.0, v - 1.6)], NAR, NEGRO, 1)
    # cabeza ancha con ojos saltones
    r.union([(cab[0] + 0.5, cab[1] - 0.5, 9.2, 7.0), (cab[0] + 6.2, cab[1] - 1.6, 4.6, 3.8),
             (cab[0] - 0.6, cab[1] + 5.0, 3.9, 3.9), (cab[0] + 5.0, cab[1] + 5.0, 3.9, 3.9)], V, NEGRO)
    r.elipse(cab[0] + 1.6, cab[1] - 2.8, 2.1, 1.3, NAR, None)
    for u in (-0.6, 5.0):
        if not ojo_cierra(r, po, cab[0] + u, cab[1] + 5.0, 2.6):
            r.elipse(cab[0] + u, cab[1] + 5.0, 3.0, 3.0, BLANCO, NEGRO, 1)
            r.elipse(cab[0] + u + 1.0, cab[1] + 5.0, 1.6, 1.8, NEGRO, None)
    r.linea((cab[0] + 3.2, cab[1] - 3.6), (cab[0] + 8.6, cab[1] - 3.0), 0.8, NEGRO, None)
    r.elipse(cab[0] + 9.6, cab[1] - 0.6, 0.8, 0.8, NEGRO, None)
    # brazo delantero y, si pega, puño de fuego
    r.linea(hom, mf, 3.4, V)
    if po["puno"]:
        dist, tipo = po["puno"]
        k = 1.6 if tipo == 2 else (1.3 if tipo == 3 else 1.0)
        if tipo != 4:
            llama(r, mf[0] - 2, mf[1], 7 * k, t, 3.0 * k)
        r.elipse(mf[0], mf[1], 3.8 * k, 3.8 * k, V)
        for a in (-0.5, 0.0, 0.5):
            r.elipse(mf[0] + 3.4 * k, mf[1] + a * 4.0 * k, 1.1, 1.1, BAR, None)
    else:
        r.elipse(mf[0], mf[1], 2.6, 2.6, V)


# ---------------------------------------------------------------- Pimienta, la gata ninja
def dib_pimienta(r, po, t, j, pj):
    P, CL, ROSA, BUF, CINTA = "#5b4a7a", "#efe6f7", "#f4a7c0", "#2fc4a4", "#e4463c"
    hip, hom, cue, cab, (pf, pb), (mf, mb) = anclas(po)
    est, lean = po["est"], po["lean"]
    mid = ((hip[0] + cue[0]) / 2, (hip[1] + cue[1]) / 2)
    vel = abs(j.vx) if j else 0.0
    # bufanda larga y cola de gata
    bufa = [(cue[0] - 2.5 - 3.4 * k, cue[1] - 0.5 + math.sin(t * 0.3 - k * 0.7) * (0.8 + k * 0.5) + vel * 0.15 * k)
            for k in range(9)]
    if est == "deslizar":
        bufa = [(cue[0] - 3 + math.sin(t * 0.3 - k * 0.7) * (0.5 + k * 0.3), cue[1] - 3.4 * k) for k in range(9)]
    r.cinta(bufa, 2.4, 1.2, BUF)
    cola = [(hip[0] - 4 - 1.8 * k, hip[1] + 1 + k * 1.9 + math.sin(t * 0.1 + k * 0.6) * 1.5) for k in range(7)]
    if est == "deslizar":
        cola = [(hip[0] + 3 + math.sin(t * 0.1 + k * 0.6) * 0.8, hip[1] - 2 - 2.4 * k) for k in range(7)]
    r.cinta(cola, 3.2, 2.2, P)
    r.elipse(cola[-1][0], cola[-1][1] + 1.5, 2.6, 2.6, CL)
    r.linea(hom, mb, 3.0, P)
    r.elipse(mb[0], mb[1], 2.3, 2.3, CL)
    pierna(r, hip, pb, 3.4, P)
    r.elipse(pb[0] + 1.6, pb[1] + 1.2, 3.6, 2.3, CL)
    pierna(r, hip, pf, 3.4, P)
    r.elipse(pf[0] + 1.6, pf[1] + 1.2, 3.6, 2.3, CL)
    r.elipse(mid[0], mid[1], 6.0, 6.8, P, ang=-lean)
    r.elipse(mid[0] + 2.0, mid[1] - 0.8, 3.2, 4.6, CL, None, ang=-lean)
    r.linea((hip[0] - 6.2, hip[1] + 2.4), (hip[0] + 6.2, hip[1] + 2.4), 2.4, CINTA)
    # orejas puntiagudas
    r.poli([(cab[0] - 6.4, cab[1] + 4), (cab[0] - 5.4, cab[1] + 12.5), (cab[0] - 0.5, cab[1] + 6.5)], P)
    r.poli([(cab[0] - 5.2, cab[1] + 5.4), (cab[0] - 4.8, cab[1] + 9.6), (cab[0] - 2.2, cab[1] + 6.6)], ROSA, None)
    r.poli([(cab[0] + 2.2, cab[1] + 6.5), (cab[0] + 6.6, cab[1] + 12.5), (cab[0] + 8.2, cab[1] + 4)], P)
    r.poli([(cab[0] + 3.4, cab[1] + 6.8), (cab[0] + 6.4, cab[1] + 10.2), (cab[0] + 7.2, cab[1] + 5.2)], ROSA, None)
    r.elipse(cab[0] + 0.4, cab[1] - 0.3, 8.6, 7.4, P)
    r.elipse(cab[0] + 5.8, cab[1] - 2.4, 3.6, 2.6, CL, None)
    r.poli([(cab[0] + 8.2, cab[1] - 0.8), (cab[0] + 10.0, cab[1] - 1.2), (cab[0] + 9.0, cab[1] - 2.4)], ROSA, NEGRO, 1)
    for u in (2.0, 6.6):
        if not ojo_cierra(r, po, cab[0] + u, cab[1] + 1.2, 2.2):
            r.elipse(cab[0] + u, cab[1] + 1.4, 2.5, 2.0, "#b9f27a", NEGRO, 1)
            r.elipse(cab[0] + u + 0.3, cab[1] + 1.4, 0.7, 1.7, NEGRO, None)
    for dv in (-0.3, -1.6):
        r.linea((cab[0] + 7.5, cab[1] - 2.6 + dv), (cab[0] + 13.0, cab[1] - 2.0 + dv * 2.6), 0.4, "#2b2b3a", None)
    r.linea((cab[0] - 8.2, cab[1] + 3.6), (cab[0] + 8.8, cab[1] + 3.6), 2.2, CINTA)            # cinta ninja
    a = math.sin(t * 0.25) * 1.2
    r.poli([(cab[0] - 8.2, cab[1] + 3.6), (cab[0] - 14.0, cab[1] + 6.0 + a), (cab[0] - 13.0, cab[1] + 3.0 + a)], CINTA, NEGRO, 1)
    if est == "planeo":                                        # paraguas de papel
        cx_, cy_ = cab[0] + 0.5, cab[1] + 13.0
        mid_h = ((mf[0] + mb[0]) / 2, (mf[1] + mb[1]) / 2)
        r.linea((cx_, cy_), mid_h, 0.9, "#7a5230")
        for i in range(5):
            a0, a1 = 3.1416 * i / 5, 3.1416 * (i + 1) / 5
            pts = [(cx_, cy_ - 1)] + [(cx_ + 14 * math.cos(a0 + (a1 - a0) * q / 3), cy_ + 7.5 * math.sin(a0 + (a1 - a0) * q / 3))
                                      for q in range(4)]
            r.poli(pts, CINTA if i % 2 == 0 else "#fff3e0", NEGRO, 1)
    r.linea(hom, mf, 3.2, P)
    if po["puno"]:                                             # zarpazo con tres uñas
        dist, tipo = po["puno"]
        k = 1.5 if tipo == 2 else (1.25 if tipo == 3 else 1.0)
        r.elipse(mf[0], mf[1], 3.4 * k, 3.4 * k, CL)
        for i in (-1, 0, 1):
            r.linea((mf[0] + 3 * k, mf[1] + i * 3.4 * k - 3.2 * k), (mf[0] + 9 * k, mf[1] + i * 3.4 * k + 3.8 * k),
                    0.9, BLANCO)
    else:
        r.elipse(mf[0], mf[1], 2.5, 2.5, CL)


# ---------------------------------------------------------------- Nubi, la nubecilla
def dib_nubi(r, po, t, j, pj):
    BORDE, NUBE, SOMBRA, AZ = "#4f7fc0", "#f6faff", "#cfe3fb", "#8fc3ff"
    hip, hom, cue, cab, (pf, pb), (mf, mb) = anclas(po)
    est = po["est"]
    mid = ((hip[0] + cue[0]) / 2, (hip[1] + cue[1]) / 2)
    if est == "sube":                                           # gotas de lluvia al saltar
        for i in range(3):
            v = -2 - ((t * 0.6 + i * 5) % 12)
            r.poli([(-3 + i * 3.0, v + 3), (-4.2 + i * 3.0, v), (-1.8 + i * 3.0, v)], AZ, BORDE, 1, True)
    r.linea(hom, mb, 3.2, NUBE, BORDE)
    r.elipse(mb[0], mb[1], 2.3, 2.3, NUBE, BORDE)
    for p_, col in ((pb, SOMBA if False else SOMBRA), (pf, NUBE)):
        kn, pie = rodilla(hip, p_)
        r.linea(hip, pie, 3.4, col, BORDE)
        r.elipse(pie[0] + 1.4, pie[1] + 1.2, 3.8, 2.4, AZ, BORDE)
    r.union([(mid[0], mid[1], 7.4, 6.6), (mid[0] - 5.8, mid[1] + 1.6, 4.4, 4.4), (mid[0] + 5.8, mid[1] + 1.6, 4.4, 4.4),
             (hip[0], hip[1] + 1.5, 6.2, 4.4),
             (cab[0], cab[1], 8.6, 7.4), (cab[0] - 6.6, cab[1] - 1.0, 4.8, 4.6), (cab[0] + 6.6, cab[1] - 1.5, 4.8, 4.4),
             (cab[0] - 3.0, cab[1] + 5.6, 5.0, 4.4), (cab[0] + 3.6, cab[1] + 6.0, 4.6, 4.2)], NUBE, BORDE)
    r.elipse(mid[0], mid[1] - 4.5, 6.0, 2.4, SOMBRA, None)
    r.poli([(cab[0] + 0.4, cab[1] + 13.5), (cab[0] - 1.6, cab[1] + 10.8), (cab[0] + 2.4, cab[1] + 10.8)], AZ, BORDE, 1, True)
    for u in (2.5, 7.2):
        if not ojo_cierra(r, po, cab[0] + u, cab[1] + 0.8, 1.8):
            r.elipse(cab[0] + u, cab[1] + 0.8, 1.5, 2.2, NEGRO, None)
            r.elipse(cab[0] + u + 0.4, cab[1] + 1.6, 0.6, 0.6, BLANCO, None)
    for u in (1.0, 8.8):
        r.elipse(cab[0] + u, cab[1] - 2.8, 2.0, 1.2, "#ffb6c8", None)
    r.curva([(cab[0] + 3.6, cab[1] - 2.2), (cab[0] + 5.2, cab[1] - 3.6), (cab[0] + 6.8, cab[1] - 2.2)], 0.8, "#4a5a7a")
    if est == "planeo":                                         # se hincha y saca un arcoíris
        for i, col in enumerate(("#ff6b6b", "#ffd34d", "#6bd6ff")):
            pts = [(cab[0] + (15 - i * 2.4) * math.cos(a), cab[1] + 10 + (9 - i * 1.7) * math.sin(a))
                   for a in [3.1416 * q / 10 for q in range(11)]]
            r.curva(pts, 1.8, col)
    r.linea(hom, mf, 3.4, NUBE, BORDE)
    if po["puno"]:                                              # ráfaga de viento
        dist, tipo = po["puno"]
        k = 1.6 if tipo == 2 else (1.3 if tipo == 3 else 1.0)
        for dv in ((-3.0, 0.0, 3.0) if tipo != 4 else ()):
            r.linea((mf[0] - 4 * k, mf[1] + dv * k), (mf[0] - 15 * k, mf[1] + dv * k * 1.2), 0.7, AZ, None)
        r.union([(mf[0], mf[1], 3.8 * k, 3.4 * k), (mf[0] + 1.8 * k, mf[1] + 2.0 * k, 2.6 * k, 2.4 * k),
                 (mf[0] + 1.8 * k, mf[1] - 2.0 * k, 2.6 * k, 2.4 * k)], NUBE, BORDE)
    else:
        r.elipse(mf[0], mf[1], 2.6, 2.6, NUBE, BORDE)


SOMBA = "#cfe3fb"


# ---------------------------------------------------------------- Bolt, el robot
def dib_bolt(r, po, t, j, pj):
    M, M2, ACC, PANT, LED = "#9fb0bf", "#5b6b7a", "#f2a33a", "#1c2a38", "#5df0ff"
    hip, hom, cue, cab, (pf, pb), (mf, mb) = anclas(po)
    est, lean = po["est"], po["lean"]
    mid = ((hip[0] + cue[0]) / 2, (hip[1] + cue[1]) / 2)
    r.caja(mid[0] - 7.4, mid[1] - 0.5, 2.8, 5.4, -lean, M2)                  # mochila
    r.caja(mid[0] - 7.4, mid[1] + 3.0, 2.8, 1.1, -lean, ACC, None)
    if est in ("planeo", "sube"):
        llama(r, mid[0] - 8.0, mid[1] - 5.6, 5 if est == "sube" else 8, t, 2.4)
        r.elipse(mid[0] - 8.6, mid[1] - 5.6, 0.1, 0.1, M2, None)
    if est == "sube":                                                         # humo de propulsores
        for i in range(3):
            r.elipse(-2.5 + (i % 2) * 5, -2.0 - i * 3.2, 1.8 + i * 0.8, 1.8 + i * 0.8, "#e8eef3", None)
    r.linea(hom, mb, 3.6, M2)
    r.elipse(mb[0], mb[1], 2.6, 2.6, ACC)
    for p_, col in ((pb, M2), (pf, M)):
        kn, pie = pierna(r, hip, p_, 3.8, col)
        r.elipse(kn[0], kn[1], 1.8, 1.8, M2, None)
        r.caja(pie[0] + 1.4, pie[1] + 1.6, 4.4, 2.2, 0, ACC)
    r.caja(mid[0], mid[1], 6.4, 6.8, -lean, M)
    r.caja(mid[0] + 1.0, mid[1] + 1.0, 3.6, 2.8, -lean, PANT, NEGRO, 1)
    led = LED if (t // 20) % 2 == 0 else ACC
    r.elipse(mid[0] + 1.0, mid[1] + 1.0, 1.0, 1.0, led, None)
    for du, dv in ((-5, -5.4), (5, -5.4), (-5, 5.4), (5, 5.4)):
        r.elipse(mid[0] + du, mid[1] + dv, 0.7, 0.7, M2, None)
    r.linea((cab[0] - 1.2, cab[1] + 6.8), (cab[0] - 1.8, cab[1] + 12.0), 0.9, M2)
    r.elipse(cab[0] - 1.8, cab[1] + 12.6, 1.5, 1.5, "#ff5a5a" if (t // 15) % 2 else LED)
    r.caja(cab[0], cab[1], 8.6, 7.2, -lean, M, NEGRO, 2, 2.2)
    r.elipse(cab[0] - 8.6, cab[1], 1.8, 2.6, ACC)
    r.caja(cab[0] + 2.6, cab[1] + 0.8, 6.2, 3.8, 0, PANT, NEGRO, 1, 1.4)
    for u in (1.2, 5.8):
        if not ojo_cierra(r, po, cab[0] + u, cab[1] + 0.8, 1.8):
            r.elipse(cab[0] + u, cab[1] + 0.8, 1.4, 1.7, LED, None)
    r.linea((cab[0] + 2.0, cab[1] - 4.6), (cab[0] + 7.0, cab[1] - 4.6), 0.7, M2, None)
    if po["puno"]:                                                           # puño cohete
        dist, tipo = po["puno"]
        k = 1.5 if tipo == 2 else (1.25 if tipo == 3 else 1.0)
        r.linea(hom, mf, 1.0, M2)
        if tipo != 4:
            llama(r, mf[0] - 4 * k, mf[1], 8 * k, t, 2.8 * k)
        r.caja(mf[0], mf[1], 4.4 * k, 3.8 * k, 0, ACC)
        r.caja(mf[0] + 1.0 * k, mf[1], 2.0 * k, 1.8 * k, 0, M, None)
    else:
        r.linea(hom, mf, 3.8, M)
        r.elipse(mf[0], mf[1], 2.8, 2.8, ACC)


# ---------------------------------------------------------------- Fresa, la fresita valiente
def dib_fresa(r, po, t, j, pj):
    RO, RO2, VE, VE2, PIEL = "#e8546a", "#7a1f2e", "#62b857", "#2d6a2a", "#ffe0c8"
    hip, hom, cue, cab, (pf, pb), (mf, mb) = anclas(po)
    est, lean = po["est"], po["lean"]
    mid = ((hip[0] + cue[0]) / 2, (hip[1] + cue[1]) / 2)
    for i, ang in enumerate((-0.95, -0.3, 0.35, 0.95)):                      # pelo de hojas
        ang += math.sin(t * 0.12 + i) * 0.12
        bx, by = cab[0] - 0.5, cab[1] + 6.0
        L = 10 + (i % 2) * 2
        tip = (bx + math.sin(ang) * L, by + math.cos(ang) * L)
        mx, my = (bx + tip[0]) / 2, (by + tip[1]) / 2
        nx, ny = math.cos(ang) * 3.0, -math.sin(ang) * 3.0
        r.poli([(bx, by), (mx + nx, my + ny), tip, (mx - nx, my - ny)], VE, VE2, 1, True)
    if est in ("sube", "planeo"):                                            # pétalos que bailan alrededor
        for i in range(4):
            a = t * 0.15 + i * 1.57
            r.elipse(10 * math.cos(a), 17 + 8 * math.sin(a) * 0.8, 1.9, 1.1, "#ff9fb8", None, ang=a)
    r.linea(hom, mb, 3.0, PIEL)
    r.elipse(mb[0], mb[1], 2.2, 2.2, PIEL)
    for p_ in (pb, pf):
        kn, pie = pierna(r, hip, p_, 3.0, PIEL)
        r.poli([(pie[0] - 2.4, pie[1] + 2.6), (pie[0] + 3.8, pie[1] + 3.0), (pie[0] + 5.4, pie[1] + 1.0),
                (pie[0] + 3.0, pie[1] - 0.8), (pie[0] - 2.4, pie[1] - 0.4)], VE, VE2, 1, True)
    pts = [(-6.5, 4), (-5, 6.5), (5, 6.5), (6.5, 4), (5.5, -2), (2.5, -6.5), (0, -7), (-2.5, -6.5), (-5.5, -2)]
    ca, sa = math.cos(-lean), math.sin(-lean)
    r.poli([(mid[0] + a * ca - b * sa, mid[1] + a * sa + b * ca) for a, b in pts], RO, RO2, 2, True)
    for du, dv in ((-3, 2), (2, 3), (3, -1.5), (-1, -2.5), (-4, -0.5)):
        r.elipse(mid[0] + du, mid[1] + dv, 0.9, 1.3, "#ffd24d", None)
    r.elipse(mid[0] - 3.2, mid[1] + 3.6, 1.6, 1.0, "#ff93a4", None, ang=0.6)
    r.poli([(cue[0] - 6.4, cue[1] - 1.5), (cue[0] - 4, cue[1] + 1.6), (cue[0] - 2, cue[1] - 1), (cue[0], cue[1] + 1.9),
            (cue[0] + 2, cue[1] - 1), (cue[0] + 4, cue[1] + 1.6), (cue[0] + 6.4, cue[1] - 1.5), (cue[0], cue[1] - 3.2)],
           VE, VE2, 1)
    r.elipse(cab[0] + 0.3, cab[1] - 0.4, 8.0, 7.4, PIEL)
    for u in (2.2, 7.2):
        if not ojo_cierra(r, po, cab[0] + u, cab[1] + 0.8, 2.2):
            r.elipse(cab[0] + u, cab[1] + 0.8, 2.6, 3.1, BLANCO, NEGRO, 1)
            r.elipse(cab[0] + u + 0.8, cab[1] + 0.4, 1.5, 2.1, "#3a2a66", None)
            r.elipse(cab[0] + u + 1.2, cab[1] + 1.3, 0.55, 0.55, BLANCO, None)
            r.linea((cab[0] + u - 2.4, cab[1] + 3.0), (cab[0] + u - 3.4, cab[1] + 4.0), 0.5, NEGRO, None)
    for u in (1.0, 8.6):
        r.elipse(cab[0] + u, cab[1] - 3.0, 1.9, 1.2, "#ff9fb8", None)
    r.curva([(cab[0] + 3.8, cab[1] - 2.8), (cab[0] + 5.2, cab[1] - 4.0), (cab[0] + 6.8, cab[1] - 2.8)], 0.8, "#7a3f2e")
    r.poli([(cab[0] - 1.5, cab[1] + 6.6), (cab[0] + 3.5, cab[1] + 4.2), (cab[0] + 1.8, cab[1] + 7.8)], VE, VE2, 1, True)
    r.poli([(cab[0] + 3.0, cab[1] + 6.2), (cab[0] + 8.6, cab[1] + 3.8), (cab[0] + 6.4, cab[1] + 7.6)], VE, VE2, 1, True)
    if est == "planeo":                                                      # paracaídas de diente de león
        cx_, cy_ = cab[0] + 0.5, cab[1] + 18.0
        r.linea(((mf[0] + mb[0]) / 2, (mf[1] + mb[1]) / 2), (cx_, cy_), 0.7, "#8a9a5a", None)
        for i in range(12):
            a = 6.2832 * i / 12 + math.sin(t * 0.05) * 0.1
            ex, ey = cx_ + 9.5 * math.cos(a), cy_ + 9.5 * math.sin(a)
            r.linea((cx_, cy_), (ex, ey), 0.5, "#d9d9e6", None)
            r.elipse(ex, ey, 1.5, 1.5, BLANCO, "#b9b9cc", 1)
        r.elipse(cx_, cy_, 2.6, 2.6, "#f0e9c8", "#b9b9cc", 1)
    r.linea(hom, mf, 3.1, PIEL)
    if po["puno"]:                                                           # guante de hoja
        dist, tipo = po["puno"]
        k = 1.5 if tipo == 2 else (1.25 if tipo == 3 else 1.0)
        for i, dv in enumerate((-2.4, 2.4) if tipo != 4 else ()):
            r.elipse(mf[0] - 6 * k - i * 4, mf[1] + dv * k, 1.9, 1.1, "#ff9fb8", None, ang=0.4)
        r.elipse(mf[0] + 0.5, mf[1], 5.6 * k, 3.4 * k, VE, VE2, 1, ang=0.35)
        r.linea((mf[0] - 3 * k, mf[1] - 0.8 * k), (mf[0] + 4 * k, mf[1] + 1.2 * k), 0.5, VE2, None)
    else:
        r.elipse(mf[0], mf[1], 2.4, 2.4, PIEL)


SKINS = dict(salamandra=dib_salman, gata=dib_pimienta, nube=dib_nubi, robot=dib_bolt, fresa=dib_fresa)


def dibujar_personaje(c, pj, cx, pies, dir, j, t, escala=1.0, forzar=None):
    po = pose(j, t, forzar, pj["id"])
    r = Rig(c, cx, pies, dir, escala, po["sx"], po["sy"], po["rot"], po.get("piv", 17.0))
    SKINS[pj["forma"]](r, po, t, j, pj)
    if po["veloz"]:                                          # rayas de velocidad al correr
        for k, dv in enumerate((8.0, 16.0, 24.0)):
            if po["veloz"] < 1.0 and k != 1:
                continue
            lg = (10 + 6 * ((t // 3 + k) % 2)) * po["veloz"]
            x0, y0 = r.p(-10 - k * 2, dv)
            x1, y1 = r.p(-10 - k * 2 - lg, dv)
            c.create_line(x0, y0, x1, y1, fill="#ffffff", width=max(1, 2 * escala), tags="din")
    if po["aire"] is not None:                               # corrientes de aire bajo los pies al planear
        for k in range(3):
            v0 = -3 - ((po["aire"] * 0.8 + k * 5) % 15)
            u0 = -5 + k * 5
            x0, y0 = r.p(u0, v0)
            x1, y1 = r.p(u0 + 1.5, v0 + 4)
            c.create_line(x0, y0, x1, y1, fill="#ffffff", width=max(1, 2 * escala), tags="din")
    if po["rafaga"] > 0:                                     # golpe fuerte: estrella de impacto delante del puño
        mu, mv = anclas(po)[5][0]
        x, y = r.p(mu + 6, mv)
        pts = []
        for k in range(16):
            a = k * 0.3927 + 0.2
            rad = (12 if k % 2 == 0 else 5) * escala * po["rafaga"]
            pts += [x + math.cos(a) * rad, y + math.sin(a) * rad]
        c.create_polygon(*pts, fill="#fff3a0", outline="#ff9f1c", width=2, tags="din")
    if po["patada"]:                                         # rayas de velocidad detrás del pie
        pu, pv = po["pies"][0]
        for dv in (-3.5, 3.5):
            x0, y0 = r.p(pu - 4, pv + dv)
            x1, y1 = r.p(pu - 4 - 8 * po["patada"], pv + dv)
            c.create_line(x0, y0, x1, y1, fill="#ffffff", width=max(1, 2 * escala), tags="din")
    if po["mano"] and po["puno"]:                            # rayas debajo del puño que sube
        mu, mv = anclas(po)[5][0]
        for du in (-4.5, 4.5):
            x0, y0 = r.p(mu + du, mv - 2)
            x1, y1 = r.p(mu + du, mv - 8)
            c.create_line(x0, y0, x1, y1, fill="#ffffff", width=max(1, 2 * escala), tags="din")
    if po["carga"]:                                          # el puño cargado brilla
        mano = anclas(po)[5][0]
        x, y = r.p(*mano)
        rad = (7 + min(1.0, (po["carga"] - 14) / 31.0) * 6 + math.sin(t * 0.6) * 1.5) * escala
        col = "#ffe36e" if po["carga"] >= 45 else "#ffffff"
        c.create_oval(x - rad, y - rad, x + rad, y + rad, fill="", outline=col, width=2, tags="din")


# ============================================================== DIBUJO
PAL_GALERIA = dict(suelo="#9b7653", suelo2="#7b5a3c", tapa="#c79a62", tapa2="#e3bd85")


class Plano:
    """Hace de lienzo, pero sube todo lo que se dibuja 'oy' píxeles: así la cámara puede subir y bajar
    sin tocar cada función de dibujo."""

    def __init__(self, canvas):
        self.lienzo, self.oy = canvas, 0.0

    def __getattr__(self, nombre):
        f = getattr(self.lienzo, nombre)
        if not nombre.startswith("create_"):
            return f

        def crea(*a, **k):
            if self.oy:
                a = [v - self.oy if i % 2 else v for i, v in enumerate(a)]
            return f(*a, **k)
        return crea


class Vista:
    """Todo lo que se dibuja. Usa dos capas: 'fijo' (cielo, se pinta una vez) y 'din' (cada paso)."""

    def __init__(self, canvas):
        self.c = Plano(canvas)
        self.cap_fijo = None
        self.cy = 0.0                       # altura de la cámara mientras se dibuja un nivel

    def visible_y(self, y, margen=48):
        return self.cy - margen < y < self.cy + ALTO + margen

    # ------------------------------------------------------------ fondo
    def fondo(self, pal_cielo, clave):
        if self.cap_fijo == clave:
            return
        self.cap_fijo = clave
        c = self.c
        c.delete("fijo")
        n = 24
        for i in range(n):
            col = mezclar(pal_cielo[0], pal_cielo[1], i / (n - 1))
            c.create_rectangle(0, i * ALTO / n, ANCHO, (i + 1) * ALTO / n + 1, fill=col, outline="", tags="fijo")
        c.tag_lower("fijo")

    def limpiar(self):
        self.c.delete("din")

    def texto(self, x, y, s, tam=14, color=BLANCO, ancla="center", sombra=True, negrita=True):
        c = self.c
        f = (FUENTE, tam, "bold" if negrita else "normal")
        if sombra:
            c.create_text(x + 2, y + 2, text=s, fill="#1d1830", font=f, anchor=ancla, tags="din")
        c.create_text(x, y, text=s, fill=color, font=f, anchor=ancla, tags="din")

    # ------------------------------------------------------------ paisaje (estilo cuento ilustrado)
    def cresta(self, cam, fac, y0, amp, col, per, sem, pico=False, pulso=0.0):
        """Silueta de colinas o montañas lejanas; se mueve más despacio que el suelo."""
        pts, off = [], cam * fac
        for x in range(-24, ANCHO + 49, 24):
            wx = x + off
            if pico:
                k = 1.0 - abs(math.sin(wx / per + sem)) ** 1.4 * 0.9 + 0.25 * math.sin(wx / (per * 0.37) + sem * 2)
            else:
                k = 0.5 + 0.3 * math.sin(wx / per + sem) + 0.2 * math.sin(wx / (per * 0.43) + sem * 2.1)
            pts += [x, y0 - amp * k - pulso * 5]
        pts += [ANCHO + 24, ALTO + 160, -24, ALTO + 160]
        self.c.create_polygon(*pts, fill=col, outline="", tags="din")

    def niebla(self, y, alto, col):
        for i, st in enumerate(("gray12", "gray25", "gray50")):
            self.c.create_rectangle(0, y + i * alto / 6, ANCHO, y + alto - i * alto / 6, fill=col, outline="",
                                    stipple=st, tags="din")

    def rayos(self, cap, cam, t):
        for i in range(5):
            x = 180 + i * 190 - cam * 0.04 + math.sin(t * 0.012 + i * 1.7) * 26
            w = 30 + 16 * (i % 3)
            self.c.create_polygon(x, 0, x + w, 0, x - 170 + w, 420, x - 190, 420, fill=cap["brillo"], outline="",
                                  stipple="gray12", tags="din")

    def nube(self, x, y, s, col):
        for dx, dy, r in ((0, 0, 22), (24, -8, 28), (52, 0, 22), (26, 8, 26)):
            self.c.create_oval(x + (dx - r) * s, y + (dy - r * 0.6) * s, x + (dx + r) * s, y + (dy + r * 0.6) * s,
                               fill=col, outline="", tags="din")

    def parallax(self, cap, cam, t, pulso=0.0):
        c = self.c
        sol, cid = cap["brillo"], cap["id"]
        for r, st in ((120, "gray12"), (92, "gray25"), (62, "gray50")):
            c.create_oval(ANCHO - 140 - r, 90 - r, ANCHO - 140 + r, 90 + r, fill=sol, outline="", stipple=st, tags="din")
        c.create_oval(ANCHO - 176, 54, ANCHO - 104, 126, fill=sol, outline="", tags="din")
        self.rayos(cap, cam, t)
        off = (cam * 0.05 + t * 0.12) % 700
        for k in range(-1, 3):
            self.nube(k * 700 - off + 90 + (k % 2) * 160, 84 + (k % 2) * 44, 1.0 + (k % 3) * 0.25,
                      mezclar(cap["cielo"][1], "#ffffff", 0.55))
        cielo = cap["cielo"][1]
        pico = cid in ("cumbres", "taller")
        self.cresta(cam, 0.05, 330, 150, mezclar(cap["lejos"], cielo, 0.45), 210, 0.0, pico)
        self.niebla(300, 120, cielo)
        self.cresta(cam, 0.12, 392, 100, mezclar(cap["lejos"], cielo, 0.2), 150, 2.0, False, pulso)
        self.niebla(340, 110, cielo)
        # dos capas de decorado: la lejana es pálida y pequeña, la cercana grande y oscura
        for per, fac, esc, mez, base, vel in ((330, 0.2, 0.62, 0.15, 436, 0), (280, 0.42, 1.0, 0.75, 456, 1)):
            k0 = int((cam * fac) // per) - 1
            for k in range(k0, k0 + ANCHO // per + 4):
                sw = az(k * 7 + 3 + vel * 91)
                x = k * per + sw * 90 - cam * fac
                col = mezclar(cap["medio"], cap["cerca"], mez)
                if vel == 0:
                    col = mezclar(col, cielo, 0.4)
                self.decor(cid, x, base, (110 + sw * 110) * esc, col, cap, k, sw, vel)
            if vel == 0:
                self.niebla(380, 90, cielo)
        self.niebla(400, 60, cielo)

    def decor(self, cid, x, base, h, col, cap, k, sw, cerca=1):
        c = self.c
        osc, luz = mezcla_oscuro(col), mezclar(col, "#ffffff", 0.25)
        if cid == "bosque":
            gr = 12 + h * 0.07
            tronco = [x - gr * 1.9, base + 12, x - gr * .9, base - 14, x - gr * .55, base - h * .55, x - gr * .45, base - h * .8,
                      x + gr * .45, base - h * .8, x + gr * .55, base - h * .55, x + gr * .9, base - 14, x + gr * 1.9, base + 12]
            c.create_polygon(*tronco, fill=osc, outline="", smooth=True, tags="din")
            c.create_polygon(x - gr * .2, base + 4, x - gr * .2, base - h * .8, x + gr * .45, base - h * .8, x + gr * .55,
                             base - h * .55, x + gr * .9, base - 14, x + gr * 1.5, base + 8, fill=col, outline="", smooth=True,
                             tags="din")
            for i in (-1, 1):
                c.create_line(x + i * gr * .25, base - 6, x + i * gr * .2, base - h * .7, fill=osc, width=2, tags="din")
            for i in range(2 if cerca else 0):
                c.create_oval(x - gr * .7, base - h * (.15 + .18 * i), x + gr * .1, base - h * (.15 + .18 * i) + gr * .5,
                              fill="#6bb25a" if cerca else mezclar("#6bb25a", cap["cielo"][1], .4), outline="", tags="din")
            top, r = base - h, 28 + h * 0.15
            masas = ((-.85, .25, .8), (.85, .3, .75), (0, -.05, 1.0), (-.1, -.8, .7))
            for dx, dy, rr in masas:
                c.create_oval(x + (dx - rr) * r, top + (dy - rr) * r + r * .12, x + (dx + rr) * r, top + (dy + rr) * r + r * .12,
                              fill=osc, outline="", tags="din")
            for dx, dy, rr in masas:
                c.create_oval(x + (dx - rr * .9) * r, top + (dy - rr * .9) * r, x + (dx + rr * .9) * r,
                              top + (dy + rr * .9) * r, fill=col, outline="", tags="din")
            for dx, dy, rr in masas[2:]:
                c.create_oval(x + (dx - rr * .6) * r - r * .1, top + (dy - rr * .6) * r - r * .2, x + (dx + rr * .25) * r,
                              top + (dy + rr * .1) * r, fill=luz, outline="", tags="din")
            for i in range(3 if cerca else 0):
                vx = x - r * 0.9 + i * r * .9
                ln = 22 + (sw * 53 + i * 17) % 34
                c.create_line(vx, top + .55 * r, vx + 2, top + .55 * r + ln, fill=osc, width=2, tags="din")
                c.create_oval(vx - 3, top + .55 * r + ln - 5, vx + 5, top + .55 * r + ln + 4, fill=col, outline="", tags="din")
        elif cid == "desierto":
            if k % 3 == 0:                                   # cactus gigante
                g = 11 + 6 * cerca
                c.create_line(x, base + 6, x, base - h * 0.7, fill=osc, width=g + 3, capstyle="round", tags="din")
                c.create_line(x - 1, base + 6, x - 1, base - h * 0.7, fill=col, width=g, capstyle="round", tags="din")
                for lado in (-1, 1):
                    yb = base - h * (0.3 + 0.1 * lado * (1 if sw > .5 else -1))
                    c.create_line(x, yb, x + lado * 24, yb, fill=col, width=g - 3, capstyle="round", tags="din")
                    c.create_line(x + lado * 24, yb, x + lado * 24, yb - 34, fill=col, width=g - 3, capstyle="round",
                                  tags="din")
                c.create_line(x - 4, base - h * .6, x - 4, base - 4, fill=luz, width=2, tags="din")
            else:                                            # mesa de roca con franjas y rocas caídas
                w, hh = 60 + sw * 50, 80 + sw * 60
                pts = [x - w, base + 10, x - w * .85, base - hh * .45, x - w * .6, base - hh * .62, x - w * .55, base - hh,
                       x + w * .55, base - hh, x + w * .6, base - hh * .62, x + w * .85, base - hh * .45, x + w, base + 10]
                c.create_polygon(*pts, fill=col, outline="", tags="din")
                c.create_polygon(x + w * .1, base + 10, x + w * .15, base - hh, x + w * .55, base - hh, x + w * .6,
                                 base - hh * .62, x + w * .85, base - hh * .45, x + w, base + 10, fill=osc, outline="",
                                 tags="din")
                for i in range(4):
                    yy = base - hh * (0.2 + 0.2 * i)
                    c.create_line(x - w * .8, yy, x + w * .8, yy, fill=osc if i % 2 else luz, width=3, tags="din")
                c.create_rectangle(x - w * .55, base - hh, x + w * .55, base - hh + 8, fill=luz, outline="", tags="din")
                for dx in (-w * 1.05, w * 1.1):
                    c.create_oval(x + dx - 14, base - 8, x + dx + 14, base + 14, fill=osc, outline="", tags="din")
        elif cid == "cumbres":
            c.create_rectangle(x - 6, base - 24, x + 6, base + 10, fill=osc, outline="", tags="din")
            for i, (w, hh) in enumerate(((52, 60), (42, 54), (30, 46), (20, 36))):
                yb = base - 12 - i * 40 - h * .1
                c.create_polygon(x - w, yb, x, yb - hh, x + w, yb, fill=osc, outline="", tags="din")
                c.create_polygon(x - w + 4, yb, x, yb - hh, x + w - 14, yb, fill=col, outline="", tags="din")
                c.create_polygon(x - w * .5, yb - hh * .5, x, yb - hh, x + w * .5, yb - hh * .5, x + w * .25, yb - hh * .4,
                                 x - w * .1, yb - hh * .5, fill="#ffffff", outline="", tags="din")
        else:                                                # taller: pinceles, cuadros y paleta gigantes
            cols = ("#ff7eb6", "#ffd34d", "#4fd1c5", "#8ab4ff")
            cc = cols[k % 4]
            if k % 3 == 1:
                c.create_rectangle(x - 38, base - h - 4, x + 38, base - h + 76, fill="#8a5a2a", outline="", tags="din")
                c.create_rectangle(x - 34, base - h, x + 34, base - h + 72, fill="#e6c36e", outline="", tags="din")
                c.create_rectangle(x - 28, base - h + 6, x + 28, base - h + 66, fill=cc, outline="", tags="din")
                c.create_oval(x - 18, base - h + 14, x + 6, base - h + 40, fill=mezclar(cc, "#ffffff", .4), outline="",
                              tags="din")
                c.create_oval(x + 2, base - h + 34, x + 22, base - h + 58, fill=mezclar(cc, "#000000", .25), outline="",
                              tags="din")
                c.create_rectangle(x - 3, base - h + 76, x + 3, base + 10, fill=osc, outline="", tags="din")
            else:
                c.create_rectangle(x - 7, base - h * 0.8, x + 7, base + 10, fill="#b98c52", outline="", tags="din")
                c.create_rectangle(x + 1, base - h * 0.8, x + 7, base + 10, fill="#8a5a2a", outline="", tags="din")
                c.create_rectangle(x - 8, base - h * 0.8 - 8, x + 8, base - h * 0.8 + 8, fill="#9aa5b1", outline="", tags="din")
                c.create_polygon(x - 10, base - h * 0.8 - 8, x - 5, base - h * 0.8 - 40, x, base - h * 0.8 - 56, x + 5,
                                 base - h * 0.8 - 40, x + 10, base - h * 0.8 - 8, fill=cc, outline="", smooth=True, tags="din")

    # ------------------------------------------------------------ suelo y plataformas
    def labio(self, xa, xb, y0, wx0, col, col2, grosor=11):
        """Borde de hierba / arena / nieve con flecos que cuelgan por encima de la tierra."""
        arriba, abajo, x = [], [], xa
        while True:
            wx = x + wx0
            k = az(int(wx // 8) * 13 + 5)
            arriba.append((x, y0 - 2 + 1.6 * math.sin(wx * 0.11)))
            abajo.append((x, y0 + grosor - 2 + 8 * k))
            if x >= xb:
                break
            x = min(xb, x + 8)
        c = self.c
        c.create_polygon(*[v for p in arriba + [(px, py + 4) for px, py in abajo[::-1]] for v in p],
                         fill=mezclar(col, "#000000", 0.45), outline="", smooth=True, tags="din")
        c.create_polygon(*[v for p in arriba + abajo[::-1] for v in p], fill=col, outline="", smooth=True, tags="din")
        c.create_line(*[v for p in arriba for v in (p[0], p[1] + 2)], fill=col2, width=3, smooth=True, tags="din")

    def piedras(self, nivel, a, b, r, cam, cap, c0, c1, d):
        """Piedras redondeadas con luz arriba a la izquierda y sombra abajo: da volumen al suelo."""
        c = self.c
        y0 = r * T
        top = 13 if d == 0 else 1
        paso = 2 if d >= 3 else 1                  # roca profunda: menos piedras (pesa menos)
        for cc in range(max(a, c0), min(b, c1) + 1):
            if paso == 2 and (cc + r) % 2:
                continue
            k = az(cc * 19 + r * 7)
            x = cc * T - cam + 1 + k * 2
            w = (T - 2 - az(cc + r * 3) * 3) + (T if paso == 2 else 0)
            yy = y0 + top + az(cc * 5 + r) * 2
            col = mezclar(cap["suelo"], cap["suelo2"], 0.25 + 0.5 * az(cc * 3 + r * 11))
            col = mezclar(col, "#000000", min(0.5, 0.07 * d))
            hh = T - top - 2
            pts = [x + 5, yy, x + w - 5, yy, x + w, yy + 5, x + w, yy + hh - 5, x + w - 5, yy + hh, x + 5, yy + hh, x,
                   yy + hh - 5, x, yy + 5]
            c.create_polygon(*pts, fill=col, outline=mezclar(col, "#000000", .35), smooth=True, tags="din")
            if d <= 1:
                c.create_polygon(x + 4, yy + 3, x + w * .55, yy + 2, x + w * .4, yy + 7, x + 3, yy + 9,
                                 fill=mezclar(col, "#ffffff", .22), outline="", smooth=True, tags="din")

    def arbustos(self, estilo, xa, xb, y0, wx0, tapa, cap):
        """Matas, dunas o montones que asoman por encima del borde: silueta viva, no una línea recta."""
        c = self.c
        osc = mezclar(tapa, "#000000", 0.3)
        luz = cap["tapa2"]
        x = xa + 4
        while x < xb - 4:
            wx = x + wx0
            k = az(int(wx // 20) * 7 + 3)
            if k > 0.25:
                rr = 6 + k * 7
                if estilo == "desierto":
                    c.create_oval(x - rr * 1.6, y0 - rr * .7, x + rr * 1.6, y0 + 8, fill=tapa, outline="", tags="din")
                elif estilo == "cumbres":
                    c.create_oval(x - rr * 1.3, y0 - rr * .8, x + rr * 1.3, y0 + 8, fill="#ffffff", outline="", tags="din")
                else:
                    c.create_oval(x - rr * .85, y0 - rr * 1.05, x + rr * .7, y0 + 4, fill=tapa, outline="", tags="din")
                    if k > 0.6:
                        c.create_oval(x - rr * .6, y0 - rr * .95, x, y0 - rr * .35, fill=luz, outline="", tags="din")
            x += 28

    def adorno(self, estilo, x, y0, cc, k):
        """Cositas encima y debajo del borde del suelo (flores, piedras, carámbanos...)."""
        c = self.c
        if estilo == "bosque":
            if k < 0.32:
                for dx, h in ((-4, 9), (0, 13), (4, 8)):
                    c.create_polygon(x + 16 + dx - 2, y0 - 1, x + 16 + dx, y0 - 1 - h, x + 16 + dx + 2, y0 - 1,
                                     fill="#4fa13a", outline="", tags="din")
            elif k < 0.5:
                col = ("#ff7eb6", "#ffd34d", "#ffffff", "#b69cff")[cc % 4]
                fx = x + 8 + (cc * 11) % 16
                c.create_line(fx, y0, fx, y0 - 11, fill="#3f8a45", width=2, tags="din")
                for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
                    c.create_oval(fx + dx - 2.5, y0 - 12 + dy - 2.5, fx + dx + 2.5, y0 - 12 + dy + 2.5, fill=col,
                                  outline="", tags="din")
                c.create_oval(fx - 1.5, y0 - 13.5, fx + 1.5, y0 - 10.5, fill="#ffe36e", outline="", tags="din")
            elif k < 0.58:
                fx = x + 10
                c.create_rectangle(fx - 2, y0 - 6, fx + 2, y0, fill="#f3e9d2", outline="", tags="din")
                c.create_oval(fx - 6, y0 - 12, fx + 6, y0 - 4, fill="#e8546a", outline="", tags="din")
                c.create_oval(fx - 3, y0 - 10, fx - 1, y0 - 8, fill="#ffffff", outline="", tags="din")
            if az(cc * 17 + 4) > 0.8:                        # lianas
                vx, ln = x + 8 + (cc * 5) % 16, 18 + (cc * 7) % 14
                c.create_line(vx, y0 + 10, vx + 1, y0 + 10 + ln, fill="#3f8a45", width=2, tags="din")
                for yy in range(14, ln, 8):
                    c.create_oval(vx - 4, y0 + yy, vx + 3, y0 + yy + 5, fill="#62b857", outline="", tags="din")
        elif estilo == "desierto":
            if k < 0.3:
                for dx, rr in ((0, 5), (8, 3), (-6, 3)):
                    c.create_oval(x + 14 + dx - rr, y0 - rr, x + 14 + dx + rr, y0 + 2, fill="#a2652c", outline="",
                                  tags="din")
            elif k < 0.42:
                fx = x + 16
                c.create_line(fx, y0, fx, y0 - 15, fill="#4f9a4a", width=5, capstyle="round", tags="din")
                c.create_line(fx, y0 - 7, fx + 7, y0 - 7, fill="#4f9a4a", width=3, capstyle="round", tags="din")
                c.create_line(fx + 7, y0 - 7, fx + 7, y0 - 13, fill="#4f9a4a", width=3, capstyle="round", tags="din")
            elif k < 0.55:
                for dx, h in ((-3, 8), (0, 11), (3, 7)):
                    c.create_line(x + 16 + dx, y0, x + 16 + dx * 2.2, y0 - h, fill="#b98a3e", width=2, tags="din")
        elif estilo == "cumbres":
            if k < 0.45:
                c.create_oval(x + 4, y0 - 7, x + 28, y0 + 3, fill="#ffffff", outline="", tags="din")
            if k > 0.55:
                ln = 10 + int(k * 14)
                c.create_polygon(x + 8, y0 + 11, x + 14, y0 + 11, x + 11, y0 + 11 + ln, fill="#d8efff",
                                 outline="#8fb0e0", tags="din")
        elif estilo == "taller":
            col = ("#ff7eb6", "#ffd34d", "#4fd1c5", "#8ab4ff")[cc % 4]
            if k < 0.4:
                c.create_oval(x + 6, y0 - 5, x + 18, y0 + 2, fill=col, outline="", tags="din")
                c.create_oval(x + 17, y0 - 3, x + 22, y0 + 1, fill=col, outline="", tags="din")
            if k > 0.6:
                ln = 8 + int(k * 20)
                c.create_line(x + 12, y0 + 10, x + 12, y0 + 10 + ln, fill=col, width=3, capstyle="round", tags="din")

    def tiles(self, nivel, cap, cam, pulso=0.0):
        c = self.c
        estilo = cap.get("id", "galeria")
        c0, c1 = int(cam // T) - 1, int((cam + ANCHO) // T) + 1
        tapa = mezclar(cap["tapa"], "#ffffff", pulso * 0.5) if pulso > 0 else cap["tapa"]
        for (a, b, r, arriba) in nivel.runs():
            if b < c0 or a > c1 or not self.visible_y(r * T, 40):
                continue
            x0, x1, y0 = a * T - cam, (b + 1) * T - cam, r * T
            if arriba:
                c.create_rectangle(x0, y0, x1, y0 + T, fill=mezclar(cap["suelo2"], "#000000", 0.35), outline="", tags="din")
                self.piedras(nivel, a, b, r, cam, cap, c0, c1, 0)
                izq = nivel.tile(a - 1, r) != "#"
                der = nivel.tile(b + 1, r) != "#"
                self.arbustos(estilo, x0 - (3 if izq else 0), x1 + (3 if der else 0), y0, cam, tapa, cap)
                self.labio(x0 - (3 if izq else 0), x1 + (3 if der else 0), y0, cam, tapa, cap["tapa2"])
                for cc in range(max(a, c0), min(b, c1) + 1):
                    if nivel.tile(cc, r - 1) not in "#=":
                        self.adorno(estilo, cc * T - cam, y0, cc, az(cc * 31 + r))
            else:
                d, rr = 0, r - 1
                while nivel.tile(a, rr) == "#" and d < 6:
                    d += 1
                    rr -= 1
                c.create_rectangle(x0, y0, x1, y0 + T, fill=mezclar(cap["suelo2"], "#000000", min(0.6, 0.35 + 0.08 * d)),
                                   outline="", tags="din")
                self.piedras(nivel, a, b, r, cam, cap, c0, c1, d + 1)
                for cc in range(max(a, c0), min(b, c1) + 1):
                    if nivel.tile(cc, r + 1) not in PISABLES and az(cc * 13 + r * 3) > 0.45:
                        self.adorno_techo(estilo, cc * T - cam, y0 + T, cc, az(cc * 7 + r))
        for r in range(max(0, int(self.cy // T) - 1), min(nivel.h, int((self.cy + ALTO) // T) + 2)):
            cc = max(0, c0)
            while cc <= min(nivel.w - 1, c1):
                t = nivel.celdas[r][cc]
                if t in ("x", "X"):
                    self.bloque_roto(cc * T - cam, r * T, t, cap)
                elif t == "=":
                    ini = cc
                    while cc + 1 <= min(nivel.w - 1, c1 + 6) and nivel.celdas[r][cc + 1] == "=":
                        cc += 1
                    self.isla(ini * T - cam, (cc + 1) * T - cam, r * T, cam, cap, tapa)
                elif t == "^":
                    x, y = cc * T - cam, r * T
                    c.create_polygon(x + 2, y + T, x + 10, y + 12, x + 16, y + T, x + 22, y + 12, x + 30, y + T,
                                     fill="#eceaf2", outline="#6a6580", tags="din")
                cc += 1

    def bloque_roto(self, x, y, t, cap):
        """x: caja de madera agrietada (se rompe de un golpe). X: bloque de hierro (puño cargado o picado)."""
        c = self.c
        if t == "x":
            c.create_rectangle(x + 1, y + 1, x + T - 1, y + T - 1, fill="#c99a5b", outline="#6b4423", width=2, tags="din")
            c.create_rectangle(x + 3, y + 3, x + T - 3, y + 8, fill="#dcb274", outline="", tags="din")
            for yy in (13, 22):
                c.create_line(x + 3, y + yy, x + T - 3, y + yy, fill="#8a5a2a", width=2, tags="din")
            c.create_line(x + 12, y + 3, x + 15, y + 12, x + 11, y + 18, x + 17, y + 29, fill="#3b2412", width=2, tags="din")
        else:
            c.create_rectangle(x + 1, y + 1, x + T - 1, y + T - 1, fill="#8d97aa", outline="#3a4256", width=2, tags="din")
            c.create_rectangle(x + 3, y + 3, x + T - 3, y + 9, fill="#b4bfd0", outline="", tags="din")
            c.create_line(x + 3, y + 3, x + T - 3, y + T - 3, fill="#4a5470", width=3, tags="din")
            c.create_line(x + T - 3, y + 3, x + 3, y + T - 3, fill="#4a5470", width=3, tags="din")
            for dx, dy in ((5, 5), (T - 6, 5), (5, T - 6), (T - 6, T - 6)):
                c.create_oval(x + dx - 2, y + dy - 2, x + dx + 2, y + dy + 2, fill="#e8eef7", outline="", tags="din")

    def adorno_techo(self, estilo, x, y, cc, k):
        """Lo que cuelga del techo de las cuevas."""
        c = self.c
        if estilo == "bosque":
            ln = 10 + int(k * 26)
            c.create_line(x + 8 + k * 14, y - 2, x + 9 + k * 14, y + ln, fill="#3f8a45", width=2, tags="din")
            for yy in range(8, ln, 9):
                c.create_oval(x + 4 + k * 14, y + yy, x + 12 + k * 14, y + yy + 5, fill="#62b857", outline="", tags="din")
        elif estilo == "cumbres":
            ln = 10 + int(k * 18)
            c.create_polygon(x + 8, y - 2, x + 16, y - 2, x + 12, y + ln, fill="#d8efff", outline="#8fb0e0", tags="din")
        elif estilo == "desierto":
            ln = 8 + int(k * 16)
            c.create_polygon(x + 6, y - 2, x + 18, y - 2, x + 12, y + ln, fill="#a2652c", outline="#6e4420", tags="din")
        else:
            col = ("#ff7eb6", "#ffd34d", "#4fd1c5", "#8ab4ff")[cc % 4]
            c.create_line(x + 12, y - 2, x + 12, y + 8 + int(k * 22), fill=col, width=3, capstyle="round", tags="din")

    def isla(self, x0, x1, y, wx0, cap, tapa):
        """Plataforma flotante: tierra redondeada con hierba encima y raíces colgando."""
        c, m = self.c, (x0 + x1) / 2
        w = x1 - x0
        cuerpo = [x0 - 1, y + 3, x1 + 1, y + 3, x1 - 4, y + 15, x1 - min(18, w * .3), y + 23, m, y + 26,
                  x0 + min(18, w * .3), y + 23, x0 + 4, y + 15]
        c.create_polygon(*cuerpo, fill=cap["suelo"], outline=mezclar(cap["suelo2"], "#000000", .3), width=2,
                         smooth=True, tags="din")
        c.create_polygon(x0 + 6, y + 15, x1 - 6, y + 15, x1 - min(18, w * .3), y + 22, m, y + 25, x0 + min(18, w * .3),
                         y + 22, fill=cap["suelo2"], outline="", smooth=True, tags="din")
        self.labio(x0 - 2, x1 + 2, y, wx0, tapa, cap["tapa2"], 9)
        for i in range(int(w // 22)):
            rx = x0 + 10 + i * 22 + az(int(wx0 + x0) + i) * 8
            c.create_line(rx, y + 20, rx + 2, y + 28 + az(i + int(wx0)) * 10, fill=mezclar(cap["suelo2"], "#000000", .3),
                          width=2, tags="din")

    # ------------------------------------------------------------ primer plano y partículas
    def frente(self, m, cap, cam, t):
        c, cid = self.c, cap["id"]
        osc = mezclar(cap["tapa"], "#000000", 0.55)
        base = 14 * T
        if m.modo != "galeria" and m.nivel.h <= FILAS:
            c0 = int(cam // 56) - 1
            for i in range(c0, c0 + ANCHO // 56 + 3):
                col = int(((i * 56) + 20) // T)
                if m.nivel.tile(col, 14) != "#" or m.nivel.tile(col, 13) in ("#", "="):
                    continue
                if az(i * 3 + 1) > 0.55:
                    continue
                x = i * 56 + 20 + az(i) * 14 - cam
                h = 14 + az(i + 9) * 16
                for dx, hh in ((-5, .7), (0, 1.0), (5, .6)):
                    c.create_polygon(x + dx - 3, base + 2, x + dx + (3 if dx > 0 else -3) * 0.6 + math.sin(t * 0.05 + i) * 1.5,
                                     base + 2 - h * hh, x + dx + 3, base + 2, fill=osc, outline="", tags="din")

        # siluetas enormes y desenfocadas en primer plano (dan profundidad)
        for i in range(-1, 3):
            wx = i * 1500 + 700 + az(i + 70) * 500
            x = (wx - cam * 1.6 + 3000) % 4500 - 900
            if not -200 < x < ANCHO + 200:
                continue
            ancho = 34 + az(i + 5) * 26
            osc2 = mezclar(cap["cerca"], "#000000", 0.62)
            if cid in ("bosque", "taller"):
                c.create_polygon(x - ancho, ALTO, x - ancho * .55, 140, x - ancho * .45, -10, x + ancho * .45, -10,
                                 x + ancho * .6, 140, x + ancho, ALTO, fill=osc2, outline="", smooth=True, stipple="gray50",
                                 tags="din")
                c.create_oval(x - ancho * 2.2, -50, x + ancho * 2.2, 70, fill=osc2, outline="", stipple="gray50", tags="din")
            elif cid == "cumbres":
                c.create_polygon(x - ancho * .8, ALTO, x - ancho * .3, 220, x, 80, x + ancho * .3, 220, x + ancho * .8, ALTO,
                                 fill=osc2, outline="", stipple="gray75", tags="din")
            else:
                c.create_polygon(x - ancho, ALTO, x - ancho * .6, 200, x - ancho * .4, 60, x + ancho * .4, 60,
                                 x + ancho * .6, 200, x + ancho, ALTO, fill=osc2, outline="", smooth=True, stipple="gray75",
                                 tags="din")
        # viñeta: bordes más oscuros
        borde = mezclar(cap["cielo"][0], "#000000", 0.7)
        for i, st in enumerate(("gray12", "gray12")):
            g = 70 - i * 22
            c.create_rectangle(0, 0, g, ALTO, fill=borde, outline="", stipple=st, tags="din")
            c.create_rectangle(ANCHO - g, 0, ANCHO, ALTO, fill=borde, outline="", stipple=st, tags="din")
            c.create_rectangle(0, 0, ANCHO, g * .6, fill=borde, outline="", stipple=st, tags="din")
        # hojas / carámbanos / goteos que cuelgan del borde de arriba
        for i in range(-1, 4):
            wx = i * 700 + 120 + az(i + 40) * 300
            x = wx - cam * 1.25
            x = (x + 700 * 2) % (700 * 3) - 700
            if not 150 < x < ANCHO + 120 or 330 < x < 630:
                continue            # sin tapar el marcador
            sw = math.sin(t * 0.03 + i) * 4
            if cid == "bosque":
                for dx, ln in ((-26, 40), (-8, 64), (12, 50), (30, 34)):
                    c.create_line(x + dx, -4, x + dx + sw, ln, fill="#2c5f2e", width=2, tags="din")
                    c.create_oval(x + dx - 12 + sw, ln - 6, x + dx + 12 + sw, ln + 8, fill="#2f6b33", outline="", tags="din")
                    c.create_oval(x + dx - 9 + sw, ln - 5, x + dx + 3 + sw, ln + 1, fill="#4a8f45", outline="", tags="din")
            elif cid == "cumbres":
                for dx, ln in ((-20, 24), (0, 40), (20, 28)):
                    c.create_polygon(x + dx - 7, -2, x + dx + 7, -2, x + dx, ln, fill="#e3f3ff", outline="#9ec3ea", tags="din")
            elif cid == "desierto":
                c.create_oval(x - 70, -30, x + 70, 22, fill="#c4803a", outline="", tags="din")
                c.create_oval(x - 50, -30, x + 50, 12, fill="#d69a52", outline="", tags="din")
            else:
                for dx, ln in ((-22, 50), (0, 80), (22, 36)):
                    colp = ("#ff7eb6", "#ffd34d", "#4fd1c5", "#8ab4ff")[(i * 3 + dx) % 4]
                    c.create_line(x + dx, -4, x + dx, ln, fill=colp, width=6, capstyle="round", tags="din")
                    c.create_oval(x + dx - 5, ln - 4, x + dx + 5, ln + 6, fill=colp, outline="", tags="din")
        # partículas flotando
        for i in range(16):
            u = az(i + 100)
            if cid == "cumbres":
                x = (u * ANCHO * 1.5 - cam * 0.6 - t * 0.6 + math.sin(t * 0.04 + i) * 14) % ANCHO
                y = (az(i + 7) * ALTO + t * (0.8 + u)) % ALTO
                c.create_oval(x - 2, y - 2, x + 2, y + 2, fill="#ffffff", outline="", tags="din")
            elif cid == "desierto":
                x = (u * ANCHO * 1.5 - cam * 0.7 - t * (1.5 + u * 2)) % ANCHO
                y = 160 + az(i + 7) * 280 + math.sin(t * 0.05 + i) * 6
                c.create_line(x, y, x + 8, y + 1, fill="#fff0c8", width=2, tags="din")
            else:
                x = (u * ANCHO * 1.5 - cam * 0.5 + math.sin(t * 0.021 + i * 2) * 30) % ANCHO
                y = 110 + az(i + 7) * 320 + math.sin(t * 0.033 + i) * 14
                col = cap["brillo"] if cid == "bosque" else ("#ff7eb6", "#ffd34d", "#4fd1c5", "#8ab4ff")[i % 4]
                c.create_oval(x - 5, y - 5, x + 5, y + 5, fill=col, outline="", stipple="gray25", tags="din")
                c.create_oval(x - 2, y - 2, x + 2, y + 2, fill=col, outline="", tags="din")

    # ------------------------------------------------------------ cosas
    def gotita(self, x, y, tam, t, color="#58c8f5"):
        c = self.c
        s = tam / 12.0
        bote = math.sin(t * 0.15) * 2 * s
        y = y + bote
        c.create_polygon(x, y - 14 * s, x - 8 * s, y, x - 9 * s, y + 6 * s, x, y + 12 * s, x + 9 * s, y + 6 * s,
                         x + 8 * s, y, fill=color, outline="#2c86b8", smooth=True, tags="din")
        c.create_oval(x - 6 * s, y - 1 * s, x - 1 * s, y + 6 * s, fill=BLANCO, outline="", tags="din")
        c.create_oval(x + 1 * s, y - 1 * s, x + 6 * s, y + 6 * s, fill=BLANCO, outline="", tags="din")
        c.create_oval(x - 4 * s, y + 2 * s, x - 2 * s, y + 5 * s, fill=NEGRO, outline="", tags="din")
        c.create_oval(x + 2 * s, y + 2 * s, x + 4 * s, y + 5 * s, fill=NEGRO, outline="", tags="din")

    def objetos(self, m, cap, cam):
        c = self.c
        t = m.t
        for lz in m.luces:
            if lz[2]:
                continue
            x = lz[0] - cam
            if -20 < x < ANCHO + 20:
                r = 6 + math.sin(t * 0.12 + lz[0] * 0.05) * 1.5
                c.create_oval(x - r - 5, lz[1] - r - 5, x + r + 5, lz[1] + r + 5, fill="#fff3a0", outline="",
                              stipple="gray25", tags="din")
                c.create_oval(x - r, lz[1] - r, x + r, lz[1] + r, fill="#ffd93d", outline="#ff9f1c", tags="din")
        for ct in m.controles:
            x = ct[0] - cam
            c.create_rectangle(x + 14, ct[1] - 34, x + 18, ct[1] + 32, fill="#6b5a4a", outline="", tags="din")
            col = "#5dd67a" if ct[2] else "#b9b4c9"
            ond = math.sin(t * 0.15) * 3 if ct[2] else 0
            c.create_polygon(x + 18, ct[1] - 34, x + 46, ct[1] - 26 + ond, x + 18, ct[1] - 14, fill=col,
                             outline="#3d6b4a", tags="din")
        for rs in m.resortes:
            x, y = rs[0] * T - cam, rs[1] * T
            if not self.visible_y(y):
                continue
            grande = rs[3] > RESORTE_V * 1.2
            h = 6 if rs[2] > 0 else (16 if grande else 14)
            col, col2 = ("#6bd66b", "#2f8a3a") if grande else ("#ff7a59", "#a8402a")
            c.create_rectangle(x + 8, y + 32 - h - 6, x + 24, y + 32, fill="#d8d4e4", outline="#6a6580", tags="din")
            if grande:
                c.create_rectangle(x + 2, y + 28, x + 30, y + 32, fill="#6a6580", outline="", tags="din")
                c.create_rectangle(x - 2, y + 32 - h - 14, x + 34, y + 32 - h - 4, fill=col, outline=col2, width=2, tags="din")
                c.create_rectangle(x + 2, y + 32 - h - 12, x + 30, y + 32 - h - 9, fill="#c9f5c9", outline="", tags="din")
            else:
                c.create_rectangle(x + 3, y + 32 - h - 12, x + 29, y + 32 - h - 5, fill=col, outline=col2, tags="din")
        for lb in m.libres:
            x = lb[0] - cam
            if lb[2] or not -40 < x < ANCHO + 40 or not self.visible_y(lb[1]):
                continue
            c.create_oval(x - 17, lb[1] - 17, x + 17, lb[1] + 17, fill="#bfeaff", outline="", stipple="gray25", tags="din")
            self.gotita(x, lb[1], 9, t + lb[3] * 7)
        for k, ja in enumerate(m.jaulas):
            x = ja[0] - cam
            if ja[2] or not -40 < x < ANCHO + 40 or not self.visible_y(ja[1]):
                continue
            real = ja[4] != "G"
            self.gotita(x + 14, ja[1] + 16, 9, t + k * 7, "#ffd34d" if ja[4] == "K" else ("#ff9ec8" if ja[4] == "Q" else "#58c8f5"))
            if real:                                                       # corona del Rey / tiara de la Reina
                cx_, cy_ = x + 14, ja[1] + 3 + math.sin((t + k * 7) * 0.15) * 2
                c.create_polygon(cx_ - 8, cy_ + 5, cx_ - 9, cy_ - 4, cx_ - 4, cy_, cx_, cy_ - 6, cx_ + 4, cy_, cx_ + 9, cy_ - 4,
                                 cx_ + 8, cy_ + 5, fill="#ffe36e", outline="#a56a14", tags="din")
                c.create_oval(cx_ - 1.5, cy_ - 1, cx_ + 1.5, cy_ + 2, fill="#e8546a" if ja[4] == "K" else "#62d0ff",
                              outline="", tags="din")
            barra = "#c9a13a" if real else "#7b6a58"
            c.create_rectangle(x - 1, ja[1] - 1, x + 29, ja[1] + 29, fill="", outline=barra, width=2, tags="din")
            for i in (7, 14, 21):
                c.create_line(x + i, ja[1], x + i, ja[1] + 28, fill=barra, width=2, tags="din")
        for e in m.enemigos:
            self.enemigo(e, cam, t)

    def enemigo(self, e, cam, t):
        c = self.c
        x, y = e.x - cam, e.y
        if not -120 < x < ANCHO + 120 or not self.visible_y(y, 100):
            return
        if not e.vivo:
            k = e.muerto_t / 20.0
            c.create_oval(x - 6 * k, y - 6 * k, x + e.w + 6 * k, y + e.h + 6 * k, fill="", outline="#ffe36e",
                          width=3, tags="din")
            return
        tp = e.tipo
        if tp == "e":
            pat = math.sin(t * 0.3) * 3
            c.create_oval(x, y, x + e.w, y + e.h, fill="#9b4fd1", outline="#4f2178", width=2, tags="din")
            c.create_oval(x + 3 + pat, y + e.h - 6, x + 11 + pat, y + e.h + 1, fill="#4f2178", outline="", tags="din")
            c.create_oval(x + 15 - pat, y + e.h - 6, x + 23 - pat, y + e.h + 1, fill="#4f2178", outline="", tags="din")
            ojo = 4 if e.vx > 0 else -4
            for dx in (6, 15):
                c.create_oval(x + dx, y + 6, x + dx + 6, y + 13, fill=BLANCO, outline="", tags="din")
                c.create_oval(x + dx + 2 + ojo / 4, y + 8, x + dx + 4 + ojo / 4, y + 12, fill=NEGRO, outline="", tags="din")
            c.create_line(x + 5, y + 4, x + 12, y + 7, fill="#2b0f45", width=2, tags="din")
            c.create_line(x + 21, y + 4, x + 14, y + 7, fill="#2b0f45", width=2, tags="din")
        elif tp == "f":
            ala = math.sin(t * 0.4) * 8
            c.create_oval(x - 10, y - 4 - ala, x + 6, y + 8, fill="#ffd1e8", outline="#c0508a", tags="din")
            c.create_oval(x + e.w - 6, y - 4 - ala, x + e.w + 10, y + 8, fill="#ffd1e8", outline="#c0508a", tags="din")
            c.create_oval(x, y, x + e.w, y + e.h, fill="#ff6fa8", outline="#a02a68", width=2, tags="din")
            for dx in (6, 15):
                c.create_oval(x + dx, y + 5, x + dx + 6, y + 12, fill=BLANCO, outline="", tags="din")
                c.create_oval(x + dx + 2, y + 7, x + dx + 4, y + 11, fill=NEGRO, outline="", tags="din")
        elif tp == "h":                                   # erizo con pinchos
            cx_, cy_ = x + e.w / 2, y + e.h / 2
            for i in range(9):
                a = -3.1416 + i * 0.3927
                px, py = cx_ + math.cos(a) * 16, cy_ + math.sin(a) * 14
                c.create_polygon(cx_ + math.cos(a - 0.25) * 10, cy_ + math.sin(a - 0.25) * 9, px * 1.0, py - 2,
                                 cx_ + math.cos(a + 0.25) * 10, cy_ + math.sin(a + 0.25) * 9, fill="#e8e0c8",
                                 outline="#6b5a3a", tags="din")
            c.create_oval(x + 1, y + 5, x + e.w - 1, y + e.h, fill="#b8743c", outline="#5b3a1c", width=2, tags="din")
            ox = 5 if e.vx > 0 else -5
            for dx in (-5, 3):
                c.create_oval(cx_ + dx + ox * .3 - 3, cy_ - 1, cx_ + dx + ox * .3 + 3, cy_ + 5, fill=BLANCO, outline="", tags="din")
                c.create_oval(cx_ + dx + ox * .5 - 1, cy_ + 1, cx_ + dx + ox * .5 + 1.5, cy_ + 4, fill=NEGRO, outline="", tags="din")
            pat = math.sin(t * 0.3) * 2
            c.create_oval(x + 4 + pat, y + e.h - 3, x + 11 + pat, y + e.h + 2, fill="#5b3a1c", outline="", tags="din")
            c.create_oval(x + 19 - pat, y + e.h - 3, x + 26 - pat, y + e.h + 2, fill="#5b3a1c", outline="", tags="din")
        elif tp == "j":                                   # saltarín: una rana que se estira al saltar
            est = 1.0 if e.suelo else 1.25
            hh = e.h * est
            yy = y + e.h - hh
            c.create_oval(x - 2, yy + hh * .25, x + e.w + 2, yy + hh, fill="#4fc36a", outline="#1f6b34", width=2, tags="din")
            c.create_oval(x + 5, yy + hh * .55, x + e.w - 5, yy + hh * .95, fill="#bff0b0", outline="", tags="din")
            for dx in (4, e.w - 11):
                c.create_oval(x + dx, yy, x + dx + 8, yy + 9, fill=BLANCO, outline="#1f6b34", tags="din")
                c.create_oval(x + dx + 2 + e.dir, yy + 2, x + dx + 6 + e.dir, yy + 7, fill=NEGRO, outline="", tags="din")
            c.create_line(x + 7, yy + hh * .6, x + e.w - 7, yy + hh * .6, fill="#1f6b34", width=2, tags="din")
            if e.suelo:
                for dx in (-5, e.w - 3):
                    c.create_oval(x + dx, y + e.h - 6, x + dx + 8, y + e.h + 1, fill="#2f8a3a", outline="", tags="din")
        elif tp == "t":                                   # torreta de piedra
            c.create_rectangle(x, y + 12, x + e.w, y + e.h, fill="#8d8a9c", outline="#3a3750", width=2, tags="din")
            c.create_rectangle(x + 3, y + 14, x + e.w - 3, y + 18, fill="#b9b6c8", outline="", tags="din")
            c.create_oval(x + 3, y + 2, x + e.w - 3, y + 20, fill="#6e6a85", outline="#3a3750", width=2, tags="din")
            cx_ = x + e.w / 2
            carga = 1 - max(0, e.cd) / 125.0
            c.create_line(cx_, y + 10, cx_ + e.dir * 15, y + 6, fill="#2a2740", width=7, capstyle="round", tags="din")
            c.create_oval(cx_ - 3, y + 7, cx_ + 3, y + 13, fill="#ff7a59" if carga > .85 else "#3a3750", outline="", tags="din")
        else:                                             # sierras
            cx_, cy_ = x + e.w / 2, y + e.h / 2
            if tp == "z":
                c.create_line(e.x0 - cam - 96 + e.w / 2, cy_, e.x0 - cam + 96 + e.w / 2, cy_, fill="#4a4660", width=3, tags="din")
            else:
                c.create_line(cx_, e.y0 - 80 + e.h / 2, cx_, e.y0 + 80 + e.h / 2, fill="#4a4660", width=3, tags="din")
            pts = []
            for i in range(16):
                a = i * 0.3927 + t * 0.25
                r = 16 if i % 2 == 0 else 11
                pts += [cx_ + math.cos(a) * r, cy_ + math.sin(a) * r]
            c.create_polygon(*pts, fill="#d8dce6", outline="#4a4660", width=2, tags="din")
            c.create_oval(cx_ - 6, cy_ - 6, cx_ + 6, cy_ + 6, fill="#8a90a8", outline="#4a4660", tags="din")
            c.create_oval(cx_ - 2, cy_ - 2, cx_ + 2, cy_ + 2, fill="#3a3750", outline="", tags="din")

    def proyectiles(self, m, cam):
        c = self.c
        for p in m.proyectiles:
            x, y = p.x - cam, p.y
            if p.tipo == "onda":
                d = 1 if p.vx > 0 else -1
                c.create_polygon(x - 16, y, x - 8 * d, y - 28, x + 14 * d, y, fill="#ffffff", outline="#ff7a59",
                                 width=2, tags="din")
            elif p.tipo == "bellota":
                c.create_oval(x - p.r, y - p.r, x + p.r, y + p.r, fill="#a46b3a", outline="#5b3a1c", tags="din")
                c.create_rectangle(x - 4, y - p.r - 3, x + 4, y - p.r + 3, fill="#5b3a1c", outline="", tags="din")
            elif p.tipo == "bola":
                c.create_oval(x - p.r, y - p.r, x + p.r, y + p.r, fill="#f0c36a", outline="#a56a14", tags="din")
            elif p.tipo == "nieve":
                c.create_oval(x - p.r, y - p.r, x + p.r, y + p.r, fill="#ffffff", outline="#8fb0e0", width=2, tags="din")
            elif p.tipo == "carambano":
                c.create_polygon(x - 8, y - 20, x + 8, y - 20, x, y + 14, fill="#bfe6ff", outline="#5b9ad8", tags="din")
            else:
                col = ("#ff6fa8", "#ffd34d", "#4fd1c5", "#8ab4ff")[(int(p.x + p.y) // 7) % 4]
                c.create_oval(x - p.r, y - p.r, x + p.r, y + p.r, fill=col, outline="#3a2a66", tags="din")

    def efectos(self, m, cam):
        c = self.c
        for e in m.efectos:
            tipo, x, y, _, _, vida, vmax, col, r = e
            x -= cam
            k = vida / vmax
            if tipo == "chispa":
                c.create_oval(x - r * k, y - r * k, x + r * k, y + r * k, fill=col, outline="", tags="din")
            elif tipo == "polvo":
                rr = r * (2 - k)
                c.create_oval(x - rr, y - rr, x + rr, y + rr, fill=col, outline="", stipple="gray50", tags="din")
            elif tipo == "golpe":
                c.create_arc(x - 16, y - 16, x + 16, y + 16, start=(-50 if e[3] > 0 else 130), extent=100,
                             style="arc", outline=col, width=3, tags="din")
            elif tipo == "gotita":
                self.gotita(x, y, r, m.t)

    # ------------------------------------------------------------ jefes
    def jefe(self, b, t, cam=0):
        c = self.c
        d = b.d
        x, y = b.x - cam, b.y
        parpadeo = b.inv > 0 and (t // 3) % 2 == 0
        borde = "#ffffff" if parpadeo else "#2a1d12"
        col = "#ffffff" if parpadeo else d["color"]
        mirando = b.dir
        if b.tipo == 0:
            ar = 5 if b.estado == "avisa" else 0
            c.create_rectangle(x + 14, y + 40, x + b.w - 14, y + b.h, fill=col, outline=borde, width=3, tags="din")
            c.create_oval(x - 16, y - 28, x + b.w + 16, y + 56, fill=d["color2"], outline="#2f5a24", width=3, tags="din")
            c.create_polygon(x + 14, y + 70, x - 22, y + 40 - ar * 6, x - 14, y + 34 - ar * 6, x + 20, y + 58,
                             fill=col, outline=borde, tags="din")
            c.create_polygon(x + b.w - 14, y + 70, x + b.w + 22, y + 40 - ar * 6, x + b.w + 14, y + 34 - ar * 6,
                             x + b.w - 20, y + 58, fill=col, outline=borde, tags="din")
            self.ojos(x + b.w / 2, y + 66, 26, mirando, enfadado=True)
        elif b.tipo == 1:
            c.create_oval(x, y + 14, x + b.w, y + b.h, fill=col, outline=borde, width=3, tags="din")
            c.create_line(x + b.w / 2, y + 14, x + b.w / 2, y + b.h, fill=d["color2"], width=3, tags="din")
            for k in range(3):
                pat = math.sin(t * 0.3 + k) * 4
                for lado in (x + 12 + k * 6, x + b.w - 12 - k * 6):
                    c.create_line(lado, y + b.h - 4, lado + (k - 1) * 8, y + b.h + 10 + pat, fill="#5a3a0a", width=4, tags="din")
            hx = x + (b.w - 20 if mirando > 0 else 0)
            c.create_oval(hx - 8, y + 6, hx + 30, y + 44, fill=col, outline=borde, width=3, tags="din")
            c.create_polygon(hx + 8, y + 8, hx + 14, y - 12, hx + 20, y + 8, fill=d["color2"], outline=borde, tags="din")
            self.ojos(hx + 11, y + 24, 14, mirando, enfadado=True)
        elif b.tipo == 2:
            c.create_oval(x - 8, y + 16, x + b.w + 8, y + b.h, fill=col, outline="#7aa0d6", width=3, tags="din")
            c.create_oval(x + 10, y - 6, x + b.w - 10, y + 50, fill=col, outline="#7aa0d6", width=3, tags="din")
            c.create_oval(x - 22, y + 40, x + 8, y + 90, fill=col, outline="#7aa0d6", width=3, tags="din")
            c.create_oval(x + b.w - 8, y + 40, x + b.w + 22, y + 90, fill=col, outline="#7aa0d6", width=3, tags="din")
            c.create_oval(x + 20, y + 10, x + b.w - 20, y + 40, fill="#cfe2ff", outline="", tags="din")
            self.ojos(x + b.w / 2, y + 22, 22, mirando, enfadado=True)
            for a in b.avisos:
                if a[1] > 0:
                    c.create_polygon(a[0] - 10, 6, a[0] + 10, 6, a[0], 30, fill="#ff5252" if (t // 4) % 2 else "#ffd34d",
                                     outline="", tags="din")
        else:
            a = b.alfa
            if a > 0.05:
                col2 = d["color"] if a >= 1.0 else mezclar(d["color"], "#ffffff", 1 - a)
                if parpadeo:
                    col2 = "#ffffff"
                cx = x + b.w / 2
                c.create_polygon(cx - 34, y + b.h, cx - 18, y + 24, cx + 18, y + 24, cx + 34, y + b.h, fill=col2,
                                 outline=borde, width=3, tags="din")
                c.create_oval(cx - 20, y, cx + 20, y + 40, fill="#ffe3c4", outline=borde, width=3, tags="din")
                c.create_polygon(cx - 26, y + 8, cx, y - 36, cx + 26, y + 8, fill=d["color"], outline=borde,
                                 width=3, tags="din")
                c.create_oval(cx - 6, y - 40, cx + 6, y - 28, fill=d["color2"], outline="", tags="din")
                self.ojos(cx, y + 20, 18, mirando, enfadado=True)
                c.create_line(cx + mirando * 30, y + 28, cx + mirando * 46, y + 70, fill="#7a5230", width=4, tags="din")
                c.create_oval(cx + mirando * 40 - 7, y + 62, cx + mirando * 40 + 11, y + 82, fill=d["color2"],
                              outline=borde, tags="din")

    def ojos(self, cx, cy, sep, mirando, enfadado=False):
        c = self.c
        for s in (-1, 1):
            ex = cx + s * sep / 2
            c.create_oval(ex - 8, cy - 8, ex + 8, cy + 8, fill=BLANCO, outline="#2a1d12", width=2, tags="din")
            c.create_oval(ex + mirando * 3 - 3, cy - 3, ex + mirando * 3 + 3, cy + 4, fill=NEGRO, outline="", tags="din")
            if enfadado:
                c.create_line(ex - 9 * s * -1 * 0 - 9, cy - 12 + (5 if s == -1 else 0), ex + 9, cy - 12 + (0 if s == -1 else 5),
                              fill="#2a1d12", width=3, tags="din")

    # ------------------------------------------------------------ personajes
    def personaje(self, j, cam, t):
        c = self.c
        pj = j.pj
        if j.inv > 0 and (t // 4) % 2 == 0 and j.estado == "vivo":
            return
        x = j.x - cam
        y = j.y
        if j.estado == "burbuja":
            c.create_oval(x - 14, y - 10, x + j.w + 14, y + j.h + 10, fill="#bfe9ff", outline="#5ab0e8", width=3,
                          stipple="gray50", tags="din")
        self.dibuja_pj(pj, x + j.w / 2, y + j.h, j.dir, j, t)

    def dibuja_pj(self, pj, cx, pies, dir, j=None, t=0, escala=1.0, forzar=None):
        """Dibuja un personaje con los pies en (cx, pies). j=None para los menús."""
        dibujar_personaje(self.c, pj, cx, pies, dir, j, t, escala, forzar)

    # ------------------------------------------------------------ marcadores
    def corazon(self, x, y, lleno, tam=9):
        c = self.c
        col = "#ff4d6d" if lleno else "#5a4a66"
        c.create_oval(x - tam, y - tam, x, y + 1, fill=col, outline=NEGRO, tags="din")
        c.create_oval(x, y - tam, x + tam, y + 1, fill=col, outline=NEGRO, tags="din")
        c.create_polygon(x - tam, y - 2, x + tam, y - 2, x, y + tam + 4, fill=col, outline=NEGRO, tags="din")
        c.create_oval(x - tam + 2, y - tam + 2, x - 2, y - 2, fill=col, outline="", tags="din")
        c.create_oval(x + 2, y - tam + 2, x + tam - 2, y - 2, fill=col, outline="", tags="din")

    def hud(self, m, titulo, datos_nivel=None):
        c = self.c
        for i, j in enumerate(m.jugadores):
            x0 = 18 if i == 0 else ANCHO - 18 - 3 * 26
            for k in range(3):
                self.corazon(x0 + k * 26 + 9, 24, j.hp > k)
            self.texto(x0 + (0 if i == 0 else 78), 50, f"✦ {j.luces}", 12, "#ffe36e", "w" if i == 0 else "e")
        self.texto(ANCHO / 2, 18, titulo, 13, BLANCO)
        if m.modo in ("normal",):
            self.gotita(ANCHO / 2 - 34, 46, 7, 0)
            self.texto(ANCHO / 2 - 20, 46, f"{len(m.gotas)}/{GOTITAS_NIVEL}", 12, "#8be0ff", "w")
        if m.modo == "ritmo":
            total = max(1, m.nivel.w * T - ANCHO)
            k = max(0.0, min(1.0, m.cam / total))
            c.create_rectangle(ANCHO / 2 - 120, 36, ANCHO / 2 + 120, 44, fill="#2a1f45", outline=BLANCO, tags="din")
            c.create_rectangle(ANCHO / 2 - 120, 36, ANCHO / 2 - 120 + 240 * k, 44, fill="#ff7eb6", outline="", tags="din")
        if m.jefe:
            b = m.jefe
            c.create_rectangle(ANCHO / 2 - 160, 34, ANCHO / 2 + 160, 48, fill="#2a1f45", outline=BLANCO, width=2, tags="din")
            ancho = 316 * max(0, b.hp) / b.hpmax
            c.create_rectangle(ANCHO / 2 - 158, 36, ANCHO / 2 - 158 + ancho, 46, fill="#ff5252", outline="", tags="din")

    def mundo(self, m, cap, titulo):
        """Dibuja una pantalla de juego completa."""
        c = self.c
        self.limpiar()
        c.oy = 0
        self.fondo(cap["cielo"], cap["id"])
        cam, camy = m.cam, m.camy
        if m.temblor > 0:
            cam += math.sin(m.t * 3.1) * min(5, m.temblor * 0.6)
            camy += math.cos(m.t * 2.7) * min(4, m.temblor * 0.5)
        self.cy = camy
        pulso = 0.0
        if m.modo == "ritmo":
            beat = (m.t * cap["bpm"] / 3600.0) % 1.0
            pulso = max(0.0, 1.0 - beat * 3.0)
        c.oy = min(camy * 0.08, 50)                      # el fondo sube un poquito con la altura
        self.parallax(cap, cam, m.t, pulso)
        c.oy = 0
        alto_nivel = m.nivel.h * T
        if alto_nivel > ALTO:                            # más profundo = más oscuro, como una cueva
            prof = camy / max(1.0, alto_nivel - ALTO)
            for lim, st in ((0.2, "gray12"), (0.5, "gray25"), (0.8, "gray50")):
                if prof > lim:
                    c.create_rectangle(0, 0, ANCHO, ALTO, fill="#0d0b1e", outline="", stipple=st, tags="din")
        c.oy = camy
        self.tiles(m.nivel, cap, cam, pulso)
        self.objetos(m, cap, cam)
        if m.jefe:
            self.jefe(m.jefe, m.t, cam)
        self.proyectiles(m, cam)
        for j in m.jugadores:
            self.personaje(j, cam, m.t)
        self.efectos(m, cam)
        fin = m.nivel.fin
        if fin:
            self.portal(fin[0] + 16 - cam, fin[1] + 40, m.t)
        c.oy = 0
        self.frente(m, cap, cam, m.t)
        self.hud(m, titulo)
        if m.modo == "ritmo":
            r = 5 + pulso * 7
            c.create_oval(ANCHO / 2 - r, 66 - r, ANCHO / 2 + r, 66 + r, fill="#ff7eb6", outline=BLANCO, tags="din")

    def escena(self, m, cap):
        """Un escenario de demostración (para la guía): como el juego, pero sin marcador ni primer plano."""
        c = self.c
        self.limpiar()
        c.oy = 0
        self.fondo(cap["cielo"], cap["id"])
        cam, camy = m.cam, m.camy
        self.cy = camy
        c.oy = min(camy * 0.08, 50)
        self.parallax(cap, cam, m.t)
        c.oy = camy
        self.tiles(m.nivel, cap, cam)
        self.objetos(m, cap, cam)
        if m.jefe:
            self.jefe(m.jefe, m.t, cam)
        self.proyectiles(m, cam)
        for j in m.jugadores:
            self.personaje(j, cam, m.t)
        self.efectos(m, cam)
        fin = m.nivel.fin
        if fin:
            self.portal(fin[0] + 16 - cam, fin[1] + 40, m.t)
        c.oy = 0

    def portal(self, x, y, t):
        c = self.c
        for i in range(4):
            r = 34 - i * 7 + math.sin(t * 0.1 + i) * 2
            col = ("#ffd34d", "#ff7eb6", "#8ab4ff", "#ffffff")[i]
            c.create_oval(x - r * 0.7, y - r * 1.2, x + r * 0.7, y + r * 1.2, fill=col, outline="", tags="din")


def mezcla_oscuro(color):
    return mezclar(color, "#000000", 0.35)


# ============================================================== EL JUEGO (pantallas y bucle)
def pintura(vista, x0, y0, x1, y1, cap, k, bloqueada=False, t=0):
    """Una pintura en miniatura (para los cuadros de la galería y para entrar en ellos)."""
    c = vista.c
    ancho, alto = x1 - x0, y1 - y0
    n = 6
    for i in range(n):
        col = mezclar(cap["cielo"][0], cap["cielo"][1], i / (n - 1))
        c.create_rectangle(x0, y0 + alto * i / n, x1, y0 + alto * (i + 1) / n + 1, fill=col, outline="", tags="din")
    c.create_oval(x1 - ancho * 0.36, y0 + alto * 0.08, x1 - ancho * 0.12, y0 + alto * 0.08 + ancho * 0.24,
                  fill=cap["brillo"], outline="", tags="din")
    for capa, base, col in ((0.55, 0.0, cap["lejos"]), (0.72, 1.7, cap["medio"])):
        pts = []
        for i in range(0, 17):
            px = x0 + ancho * i / 16
            py = y0 + alto * (capa + 0.07 * math.sin(i * 0.9 + base))
            pts += [px, py]
        pts += [x1, y1, x0, y1]
        c.create_polygon(*pts, fill=col, outline="", tags="din")
    cx, cy = (x0 + x1) / 2, y0 + alto * 0.42
    u = min(ancho, alto) / 100.0
    if k == 3:
        for s in (-1, 1):
            c.create_oval(cx + s * 16 * u - 11 * u, cy - 11 * u, cx + s * 16 * u + 11 * u, cy + 11 * u,
                          fill=BLANCO, outline=NEGRO, width=2, tags="din")
            c.create_oval(cx + s * 16 * u - 4 * u, cy - 3 * u, cx + s * 16 * u + 4 * u, cy + 7 * u, fill="#c62828",
                          outline="", tags="din")
    elif k == 5:                                           # un puño con rayitas de velocidad
        for i in (-1, 0, 1):
            c.create_line(cx - 40 * u, cy + i * 12 * u, cx - 14 * u, cy + i * 12 * u, fill=BLANCO, width=max(2, int(3 * u)),
                          tags="din")
        c.create_oval(cx - 12 * u, cy - 14 * u, cx + 26 * u, cy + 14 * u, fill="#ffd9a8", outline=NEGRO, width=2, tags="din")
        for i in range(3):
            c.create_line(cx + 14 * u, cy - 8 * u + i * 8 * u, cx + 24 * u, cy - 8 * u + i * 8 * u, fill=NEGRO, width=2,
                          tags="din")
    elif k == 6:                                           # caja, resorte y estrella
        c.create_rectangle(cx - 36 * u, cy + 2 * u, cx - 8 * u, cy + 30 * u, fill="#c58b4a", outline=NEGRO, width=2, tags="din")
        c.create_line(cx - 36 * u, cy + 2 * u, cx - 8 * u, cy + 30 * u, fill=NEGRO, width=2, tags="din")
        c.create_rectangle(cx + 4 * u, cy + 20 * u, cx + 24 * u, cy + 30 * u, fill="#d8d4e4", outline=NEGRO, width=2, tags="din")
        c.create_rectangle(cx + 0 * u, cy + 12 * u, cx + 28 * u, cy + 20 * u, fill="#ff7a59", outline=NEGRO, width=2, tags="din")
        pts = []
        for p in range(10):
            ang = -math.pi / 2 + p * math.pi / 5
            rad = 16 * u if p % 2 == 0 else 7 * u
            pts += [cx + 8 * u + math.cos(ang) * rad, cy - 14 * u + math.sin(ang) * rad]
        c.create_polygon(*pts, fill="#ffd34d", outline=NEGRO, width=2, tags="din")
    elif k == 4:
        c.create_oval(cx - 14 * u, cy + 4 * u, cx + 6 * u, cy + 20 * u, fill=NEGRO, outline="", tags="din")
        c.create_line(cx + 5 * u, cy + 12 * u, cx + 5 * u, cy - 26 * u, fill=NEGRO, width=max(2, int(3 * u)), tags="din")
        c.create_polygon(cx + 5 * u, cy - 26 * u, cx + 24 * u, cy - 16 * u, cx + 5 * u, cy - 12 * u, fill=NEGRO,
                         outline="", tags="din")
    else:
        for i in range(k + 1):
            vista.gotita(cx + (i - k / 2.0) * 22 * u, cy + 4 * u, max(5, 9 * u), t + i * 9)
    if bloqueada:
        c.create_rectangle(x0, y0, x1, y1, fill="#14121f", outline="", stipple="gray50", tags="din")


# ============================================================== LA GUÍA (dos cuadros de la galería)
# Escenario de demostración: 30 x 30 baldosas; el suelo empieza en la fila 24 y la cámara mira la parte de abajo.
GUIA_SUELO = 24
GUIA_CAMY = GUIA_SUELO * T - 352.0


def escenario(cosas=(), inicio=(4, 23)):
    """Un escenario plano con paredes a los lados. 'cosas' = lista de (columna, fila, carácter del mapa)."""
    g = [[" "] * 30 for _ in range(30)]
    for r in range(GUIA_SUELO, 30):
        g[r] = ["#"] * 30
    for r in range(15, GUIA_SUELO):
        g[r][0] = g[r][29] = "#"
    for c, r, ch in cosas:
        g[r][c] = ch
    g[inicio[1]][inicio[0]] = "P"
    return Nivel(["".join(f) for f in g])


def rect_(c0, c1, r0, r1, ch="#"):
    return [(c, r, ch) for c in range(c0, c1 + 1) for r in range(r0, r1 + 1)]


# ---- guiones: qué teclas "pulsa" el personaje de demostración en cada momento: guion(t, mundo, estado)
def _vivo(m, c, r):
    return m.nivel.tile(c, r) != " "


def g_andar(t, m, e):
    return {"der"} if t < 75 else ({"izq"} if 85 <= t < 160 else set())


def g_correr(t, m, e):
    return {"der", "correr"}


def g_listo(t, m, e):
    if t < 90:
        return {"correr"}                       # Mayús sin dirección: preparado
    return {"correr", "der"} if t < 125 else set()


def g_saltar(t, m, e):
    return {"salto"} if (10 <= t < 40 or 80 <= t < 84) else set()


def g_planear(t, m, e):
    if t < 20:
        return set()
    acc = {"der"}
    if e["aire"] >= 9:
        acc.add("salto")
    return acc


def g_pared(t, m, e):
    j = m.jugadores[0]
    if t < 10:
        return set()
    e.setdefault("lado", 1)
    e.setdefault("cd", 0)
    e["cd"] = max(0, e["cd"] - 1)
    if j.suelo:
        return {"salto", "der"}
    acc = {"der"} if e["lado"] > 0 else {"izq"}
    if j.pared != 0 and e["cd"] == 0:
        e["lado"] = -e["lado"]
        e["cd"] = 22                       # mantiene el salto mientras sube
        acc = {"salto"} | ({"der"} if e["lado"] > 0 else {"izq"})
    elif e["cd"] > 12:
        acc.add("salto")
    return acc


def g_puno(t, m, e):
    if t < 22:
        return {"der"}
    return {"ataque"} if t in (24, 25) else set()


def g_patada(t, m, e):
    acc = set()
    if 10 <= t < 34:
        acc.add("salto")
    if 10 <= t < 50:
        acc.add("der")
    if t in (26, 27):
        acc.add("ataque")
    return acc


def g_cargado(t, m, e):
    return {"ataque"} if 10 <= t < 66 else set()


def g_vuelta(t, m, e):
    j = m.jugadores[0]
    acc = {"der", "correr"}
    if not e.get("hecho") and 15 * T - (j.x + j.w) < 75 and abs(j.vx) > 4.5:
        e["hecho"] = True
        acc.add("ataque")
    return acc


def g_arriba(t, m, e):
    return {"arriba", "ataque"} if 30 <= t < 32 else set()


def g_barrido(t, m, e):
    return {"abajo", "ataque"} if 30 <= t < 32 else set()


def g_deslizar(t, m, e):
    j = m.jugadores[0]
    acc = {"der", "correr"}
    if not e.get("hecho") and 13 * T - (j.x + j.w) < 34 and abs(j.vx) > 4:
        e["hecho"] = True
        acc.add("abajo")
    return acc


def g_picado(t, m, e):
    if t < 20:
        return set()
    j = m.jugadores[0]
    if j.suelo and not e.get("cayo"):
        return {"der"}
    e["cayo"] = True
    return {"abajo", "ataque"} if (not j.suelo and e["aire"] in (10, 11)) else set()


def g_buceo(t, m, e):
    j = m.jugadores[0]
    if t < 15:
        return set()
    if t < 30:
        return {"der", "salto"}
    if not j.suelo and j.vy > 0:
        return {"der", "abajo"}                 # ya bajando: se tira de cabeza
    return {"abajo"} if j.desliz > 0 else set()


def g_mirar(t, m, e):
    if 20 <= t < 90:
        return {"arriba"}
    if 110 <= t < 180:
        return {"abajo"}
    return set()


def g_atras(t, m, e):
    return {"izq", "ataque"} if t == 25 else set()


def g_rebote(t, m, e):
    j = m.jugadores[0]
    vivos = [b for b in m.enemigos if b.vivo]
    if not vivos or not j.suelo:
        return {"der"} if vivos else set()
    dx = vivos[0].x - j.x
    return {"salto", "der"} if dx < 100 else {"der"}


def g_atravesar(t, m, e):
    if t == 28 or t == 29:
        return {"abajo"}
    return {"abajo", "salto"} if t == 30 else set()


# nombre, teclas(K), descripción (líneas), ciclo (pasos), cosas del escenario, inicio, guion
MOVIMIENTOS = [
    dict(nombre="Andar", teclas=lambda K: f"{K('izq')}  /  {K('der')}", ciclo=170, cosas=[], inicio=(4, 23), guion=g_andar,
         desc=["Muévete a izquierda y derecha. El personaje mira hacia donde vas."]),
    dict(nombre="Correr", teclas=lambda K: f"{K('correr')}  +  {K('izq')} / {K('der')}", ciclo=130, cosas=[], inicio=(2, 23),
         guion=g_correr,
         desc=["Mantén correr y una dirección. Si sigues corriendo un rato llegas a la CARRERA A TOPE:",
               "más rápido, con polvo detrás. Frenas al soltar o al girar en seco (derrape)."]),
    dict(nombre="Preparado para correr", teclas=lambda K: f"{K('correr')}  sin dirección", ciclo=150, cosas=[],
         inicio=(4, 23), guion=g_listo,
         desc=["Mantén correr sin moverte: te agachas y escarbas el suelo, listo para salir disparado."]),
    dict(nombre="Mirar arriba y abajo", teclas=lambda K: f"{K('arriba')}  o  {K('abajo')}  quieto", ciclo=200, cosas=[],
         inicio=(4, 23), guion=g_mirar,
         desc=["Quieto, mantén arriba para mirar al cielo o abajo para agacharte y mirar al suelo."]),
    dict(nombre="Saltar", teclas=lambda K: f"{K('salto')}", ciclo=150, cosas=[], inicio=(14, 23), guion=g_saltar,
         desc=["Mantén saltar para ir alto; suéltalo antes para dar un saltito bajo.",
               "Sube y baja como un salto normal. Aún puedes saltar un momento después de salirte de un borde."]),
    dict(nombre="Planear", teclas=lambda K: f"{K('salto')} para saltar, y {K('salto')} otra vez en el aire (mantener)", ciclo=220,
         cosas=rect_(1, 8, 20, 23), inicio=(3, 19), guion=g_planear,
         desc=["Cuando estés en el aire, vuelve a pulsar saltar y mantenlo: caes despacito y avanzas más.",
               "Si solo mantienes el salto desde el suelo NO planeas. Suelta el botón para dejar de planear."]),
    dict(nombre="Salto de pared", teclas=lambda K: f"{K('salto')}  contra la pared (empujando hacia ella)", ciclo=260,
         cosas=rect_(8, 8, 14, 23) + rect_(12, 12, 14, 23), inicio=(10, 23), guion=g_pared,
         desc=["En el aire, pégate a una pared y pulsa saltar: sales rebotado hacia el otro lado.",
               "Entre dos paredes puedes ir subiendo a saltos."]),
    dict(nombre="Puñetazo", teclas=lambda K: f"{K('ataque')}", ciclo=120, cosas=[(8, 23, "x")], inicio=(4, 23), guion=g_puno,
         desc=["Golpe rápido de corto alcance. Rompe cajas de madera y vence enemigos.",
               "Da un pasito al pegar. Con la dirección eliges hacia dónde pegas."]),
    dict(nombre="Patada en el aire", teclas=lambda K: f"{K('ataque')}  en el aire", ciclo=100, cosas=[], inicio=(4, 23),
         guion=g_patada,
         desc=["En el aire el golpe es una patada. Hace lo mismo que el puñetazo (y cargada, lo mismo que el cargado)."]),
    dict(nombre="Puñetazo cargado", teclas=lambda K: f"mantén {K('ataque')} y suelta", ciclo=140,
         cosas=rect_(7, 7, 22, 23, "X"), inicio=(4, 23), guion=g_cargado,
         desc=["Mantén el botón: el puño brilla en amarillo cuando está listo. Al soltar das un golpe fuerte que",
               "llega un poco más lejos, rompe los bloques de HIERRO y destruye bolas enemigas."]),
    dict(nombre="Vuelta (ataque corriendo)", teclas=lambda K: f"{K('correr')} + dirección y {K('ataque')}  (solo en el suelo)",
         ciclo=130, cosas=rect_(15, 15, 22, 23, "X"), inicio=(2, 23), guion=g_vuelta,
         desc=["Corriendo, pulsa el golpe: vuelta con los brazos abiertos e impulso. Golpea a los DOS lados.",
               "Si saltas durante la vuelta, conservas el impulso. Si pulsas abajo, pasas a barrido."]),
    dict(nombre="Puñetazo hacia arriba", teclas=lambda K: f"{K('arriba')}  +  {K('ataque')}", ciclo=100,
         cosas=[(3, 21, "x"), (4, 21, "x")], inicio=(4, 23), guion=g_arriba,
         desc=["Golpea lo que tengas encima de la cabeza: cajas, bichos voladores..."]),
    dict(nombre="Patada baja", teclas=lambda K: f"{K('abajo')}  +  {K('ataque')}  (quieto, en el suelo)", ciclo=100,
         cosas=[(5, 23, "x")], inicio=(3, 23), guion=g_barrido,
         desc=["Golpe a ras de suelo hacia los dos lados. Sirve para cajas bajas y bichos pequeños."]),
    dict(nombre="Barrido (tirarse al suelo)", teclas=lambda K: f"{K('izq')} / {K('der')} y luego {K('abajo')}", ciclo=130,
         cosas=rect_(13, 16, 20, 22), inicio=(2, 23), guion=g_deslizar,
         desc=["Moviéndote, pulsa abajo: te lanzas con la panza al suelo. Pasas por huecos bajos y rompes cajas.",
               "Andando es corto, corriendo más largo y a tope todavía más."]),
    dict(nombre="Tirarse en el aire", teclas=lambda K: f"{K('abajo')}  en el aire, ya bajando", ciclo=130, cosas=[],
         inicio=(3, 23), guion=g_buceo,
         desc=["Te tiras de cabeza y caes un poco más rápido. Al tocar el suelo sigues deslizándote, más rápido",
               "que un barrido normal."]),
    dict(nombre="Golpe en picado", teclas=lambda K: f"{K('abajo')}  +  {K('ataque')}  en el aire", ciclo=150,
         cosas=rect_(1, 6, 20, 23) + [(8, 23, "X"), (9, 23, "X")], inicio=(4, 19), guion=g_picado,
         desc=["Te lanzas hacia abajo como una roca. Al aterrizar suelta una onda que rompe cajas y hierro",
               "y golpea a los enemigos de alrededor. También abre el suelo de salas secretas."]),
    dict(nombre="Puñetazo hacia atrás", teclas=lambda K: f"dirección contraria + {K('ataque')}", ciclo=100,
         cosas=[(3, 23, "x")], inicio=(4, 23), guion=g_atras,
         desc=["Es el mismo golpe que hacia delante: pulsa la dirección contraria y el golpe, te giras y pegas.",
               "En el aire, igual pero con la patada."]),
    dict(nombre="Pisar enemigos", teclas=lambda K: f"{K('salto')}  encima del enemigo", ciclo=200,
         cosas=[(14, 23, "e")], inicio=(4, 23), guion=g_rebote,
         desc=["Salta sobre un bicho para aplastarlo: rebotas hacia arriba. (El erizo y las sierras NO se pisan.)"]),
    dict(nombre="Atravesar plataformas", teclas=lambda K: f"{K('abajo')}  +  {K('salto')}", ciclo=120,
         cosas=rect_(2, 8, 20, 20, "="), inicio=(4, 19), guion=g_atravesar,
         desc=["Las plataformas finas se atraviesan desde abajo. Para bajar de una: abajo + saltar."]),
]

# ---- objetos y cosas del mapa
# nombre, estado ("ok" = ya está en el juego, "pronto" = aún no), descripción, cómo se usa, cosas del escenario
OBJETOS = [
    dict(nombre="Luces", estado="ok", cosas=[(c, 22, "o") for c in range(10, 17)] + [(c, 21, "o") for c in range(12, 15)],
         desc=["Pasa por encima para cogerlas. Cuantas más cojas, más estrellas al terminar el nivel."], uso="Solo tócalas"),
    dict(nombre="Gotita en jaula (diminuto)", estado="ok", cosas=[(14, 23, "G")],
         desc=["Los diminutos están presos. En cada nivel hay 10: 8 normales, el Rey y la Reina."],
         uso="Rompe la jaula con un puñetazo o pisándola"),
    dict(nombre="Gotita suelta", estado="ok", cosas=[(14, 22, "g")],
         desc=["Algunas gotitas andan sueltas, a veces en rincones difíciles."], uso="Solo tócala"),
    dict(nombre="El Rey y la Reina", estado="ok", cosas=[(12, 23, "K"), (18, 23, "Q")],
         desc=["Son los dos diminutos más especiales y están escondidos en salas secretas.",
               "El Rey, tras una pared de cajas (rómpela). La Reina, bajo el suelo (golpe en picado)."],
         uso="Rompe su jaula con un puñetazo"),
    dict(nombre="Resorte", estado="ok", cosas=[(14, 23, "b")],
         desc=["Te lanza hacia arriba. Si caes encima con un golpe en picado, te lanza mucho más alto."],
         uso="Salta o cae encima"),
    dict(nombre="Trampolín grande", estado="ok", cosas=[(14, 23, "B")],
         desc=["Como el resorte, pero te lanza muchísimo más alto: sirve para llegar a pisos de arriba."], uso="Salta o cae encima"),
    dict(nombre="Caja de madera", estado="ok", cosas=[(12, 22, "x"), (12, 23, "x"), (13, 23, "x")],
         desc=["Tapa pasos y esconde cosas. Si rompes una, se rompen las pegadas."],
         uso="Cualquier golpe, el barrido o el golpe en picado"),
    dict(nombre="Bloque de hierro", estado="ok", cosas=[(12, 22, "X"), (12, 23, "X"), (13, 23, "X")],
         desc=["Más duro que la madera."], uso="Puñetazo cargado, vuelta o golpe en picado"),
    dict(nombre="Plataforma de paso", estado="ok", cosas=rect_(11, 17, 20, 20, "="),
         desc=["Se atraviesa desde abajo: saltas y quedas encima. Para bajar: abajo + saltar."], uso="Salta desde abajo"),
    dict(nombre="Pinchos", estado="ok", cosas=[(12, 23, "^"), (13, 23, "^"), (14, 23, "^")],
         desc=["Hacen daño. (En esta sala de prueba no te hacen nada.)"], uso="Salta por encima"),
    dict(nombre="Punto de control", estado="ok", cosas=[(14, 23, "C")],
         desc=["Al tocarlo, si te caes o pierdes, reapareces aquí con la vida llena."], uso="Pasa por delante"),
    dict(nombre="Portal final", estado="ok", cosas=[(14, 23, "F")],
         desc=["Llega hasta él para terminar el nivel."], uso="Entra en el portal"),
    dict(nombre="Bicho morado", estado="ok", cosas=[(14, 23, "e"), (18, 23, "e")],
         desc=["Camina de un lado a otro y da la vuelta al llegar a un borde o una pared."], uso="Píscalo saltando o dale un golpe"),
    dict(nombre="Bicho volador", estado="ok", cosas=[(14, 21, "f"), (18, 20, "f")],
         desc=["Vuela en vaivén. Cuidado al saltar cerca."], uso="Puñetazo (también hacia arriba)"),
    dict(nombre="Erizo", estado="ok", cosas=[(14, 23, "h"), (19, 23, "h")],
         desc=["Lleva pinchos: si lo pisas o te deslizas contra él, te hace daño."], uso="SOLO se vence a puñetazos"),
    dict(nombre="Rana saltarina", estado="ok", cosas=[(16, 23, "j")],
         desc=["Da saltos hacia ti."], uso="Puñetazo o pisotón"),
    dict(nombre="Torreta", estado="ok", cosas=[(18, 23, "t")],
         desc=["Dispara bolas hacia ti. Las bolas se pueden destruir con el puñetazo cargado."], uso="Esquiva, o llega y golpéala"),
    dict(nombre="Sierras", estado="ok", cosas=[(14, 22, "z"), (21, 20, "Z")],
         desc=["Van y vienen sin parar, de lado o de arriba abajo. No se pueden vencer."], uso="Cruza en el momento justo"),
    dict(nombre="Jefes", estado="ok", cosas=[], jefe=True,
         desc=["Cada capítulo termina con un jefe con sus propios ataques: Roble Gruñón, Escarabajo Dorado,",
               "Yeti Nubarrón y Maestro Pincel. Aquí se turnan (en el juego no pueden hacerte daño)."],
         uso="Pisarlos o golpearlos varias veces"),
    dict(nombre="Murfy, la mosca amiga", estado="pronto", cosas=None, tecla="murfy",
         desc=["Tu ayudante volador: te abrirá caminos y activará cosas del mapa que tú solo no puedes.",
               "Ya tiene su tecla reservada, pero aún no hace nada. Sus niveles llegarán tras mejorar los mapas."],
         uso="Se manejará con su tecla"),
    dict(nombre="Jugar con un amigo online", estado="pronto", cosas=None,
         desc=["El juego ya está preparado por dentro para una persona más por internet,",
               "pero todavía solo se puede jugar dos en el mismo teclado (menú: Jugar con un amigo)."], uso=""),
    dict(nombre="Ideas pendientes", estado="pronto", cosas=None,
         desc=["Mapas mejores y más grandes (los de ahora todavía son malos), enemigos y objetos nuevos,",
               "agarrarse a bordes y lianas, plataformas que se mueven, y más salas secretas."], uso=""),
]

# ---- la sala de movimientos: un pasillo con un cuadro grande por movimiento
SALA_X0 = 8                  # baldosas antes del primer cuadro
SALA_PASO = 11               # baldosas de un cuadro al siguiente
SALA_MEDIO = 150             # medio ancho de un cuadro (píxeles)
SALA_ZOOM = 2.6              # lo cerca que se ve el personaje dentro del cuadro


def sala_x(i):
    return (SALA_X0 + i * SALA_PASO + SALA_PASO / 2.0) * T


def partir(texto, ancho):
    """Parte un texto en líneas de como mucho 'ancho' letras."""
    lineas, act = [], ""
    for p in texto.split(" "):
        if act and len(act) + 1 + len(p) > ancho:
            lineas.append(act)
            act = p
        else:
            act = (act + " " + p) if act else p
    return lineas + [act] if act else lineas


class Juego:
    def __init__(self, usuario):
        self.usuario = usuario
        self.ruta = ruta_partida(usuario)
        self.datos = cargar_datos(self.ruta)
        self.root = tk.Tk()
        self.root.title("Salman")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=ANCHO, height=ALTO, bg=NEGRO, highlightthickness=0)
        self.canvas.pack()
        self.teclado = Teclado(self.root)
        self.vista = Vista(self.canvas)
        self.mandos = []
        self.actualizar_mandos()
        self.ctl_q = self.ctl_sel = 0
        self.guia = None
        self.sala = None
        self.ctl_espera = False
        self.dos = False
        self.t = 0
        self.estado = "titulo"
        self.sel = 0
        self.quien = 0
        self.volver = "titulo"
        self.mundo = None
        self.gal_nivel = nivel_galeria()
        self.cuadro = (0, 0)          # el último cuadro visitado (la galería te deja delante de él)
        self.cuadro_ahora = None
        self.zoom = None
        self.aviso = None
        self.resultado = None
        self.cap_i = self.k = 0
        self.t_res = 0
        self.root.bind("<KeyPress>", self.teclado.pulsar)
        self.root.bind("<KeyRelease>", self.teclado.soltar)
        self.root.bind("<FocusOut>", self.teclado.limpiar)
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.centrar()
        self.proximo = time.monotonic()
        self.bucle()

    # ------------------------------------------------------------ ventana y guardado
    def centrar(self):
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - ANCHO) // 2
        y = max(0, (self.root.winfo_screenheight() - ALTO) // 3)
        self.root.geometry(f"+{x}+{y}")

    def guardar(self):
        guardar_datos(self.ruta, self.datos)

    def cerrar(self):
        self.guardar()
        self.root.destroy()

    def pjs(self):
        lista = [PERSONAJES[PERSONAJE_IDS.index(self.datos["personaje"])]]
        if self.dos:
            lista.append(PERSONAJES[PERSONAJE_IDS.index(self.datos["personaje2"])])
        return lista

    # ------------------------------------------------------------ bucle: 60 pasos por segundo
    def bucle(self):
        self.t += 1
        try:
            if self.zoom and self.zoom["bloquea"]:
                self.paso_zoom()
            else:
                getattr(self, "paso_" + self.estado)()
                if self.zoom:
                    self.paso_zoom()
        finally:
            self.teclado.fin_paso()
        self.proximo += 1.0 / FPS
        espera = int((self.proximo - time.monotonic()) * 1000)
        if espera < -100:                      # si vamos muy tarde, no intentamos recuperar
            self.proximo = time.monotonic()
        self.root.after(max(1, espera), self.bucle)

    def actualizar_mandos(self):
        self.mandos = [MandoTeclado(self.teclado, mapa_teclas(self.datos, q)) for q in (0, 1)]

    def teclas_de(self, q, accion):
        return mapa_teclas(self.datos, q)[accion]

    def pulsa(self, *teclas):
        return self.teclado.toma(*teclas)

    def mover_menu(self, n):
        if self.pulsa("up", "w"):
            self.sel = (self.sel - 1) % n
        if self.pulsa("down", "s"):
            self.sel = (self.sel + 1) % n
        return self.pulsa("return", "x", "o", "space", "z")

    # ------------------------------------------------------------ transiciones (iris)
    def abrir_iris(self, rect, cap_i, despues=None):
        """El cuadro se abre: se ve el nivel por un agujero que crece."""
        self.zoom = dict(modo="abre", t=0, n=34, rect=rect, cap=cap_i, bloquea=False, despues=despues)

    def cerrar_iris(self, rect, cap_i, k, despues):
        """Entras en el cuadro: la pintura crece hasta llenar la pantalla."""
        self.zoom = dict(modo="cierra", t=0, n=34, rect=rect, cap=cap_i, k=k, bloquea=True, despues=despues)

    def paso_zoom(self):
        z = self.zoom
        z["t"] += 1
        k = min(1.0, z["t"] / z["n"])
        k = k * k * (3 - 2 * k)
        x0, y0, x1, y1 = z["rect"]
        cap = CAPITULOS[z["cap"]]
        if z["modo"] == "cierra":
            r = (x0 * (1 - k), y0 * (1 - k), x1 + (ANCHO - x1) * k, y1 + (ALTO - y1) * k)
            pintura(self.vista, *r, cap, z.get("k", 0), t=self.t)
        else:
            hx0, hy0 = x0 * (1 - k), y0 * (1 - k)
            hx1, hy1 = x1 + (ANCHO - x1) * k, y1 + (ALTO - y1) * k
            col = cap["cielo"][1]
            c = self.canvas
            c.create_rectangle(0, 0, ANCHO, hy0, fill=col, outline="", tags="din")
            c.create_rectangle(0, hy1, ANCHO, ALTO, fill=col, outline="", tags="din")
            c.create_rectangle(0, hy0, hx0, hy1, fill=col, outline="", tags="din")
            c.create_rectangle(hx1, hy0, ANCHO, hy1, fill=col, outline="", tags="din")
        if z["t"] >= z["n"]:
            self.zoom = None
            if z["despues"]:
                z["despues"]()

    # ------------------------------------------------------------ título
    def paso_titulo(self):
        items = ["Jugar", "Jugar con un amigo", "Elegir personaje", "Controles", "Salir"]
        if self.mover_menu(len(items)):
            if self.sel == 0:
                self.dos = False
                self.ir_galeria()
            elif self.sel == 1:
                self.dos = True
                self.ir_galeria()
            elif self.sel == 2:
                self.dos = False
                self.abrir_personajes(0, "titulo")
            elif self.sel == 3:
                self.estado, self.ctl_sel, self.ctl_espera = "controles", 0, False
                return
            else:
                self.cerrar()
                return
        if self.estado == "titulo":
            self.dib_titulo(items)

    def dib_titulo(self, items):
        v, cap = self.vista, CAPITULOS[0]
        v.limpiar()
        v.fondo(cap["cielo"], "bosque")
        v.parallax(cap, self.t * 1.2, self.t, 0)
        self.canvas.create_rectangle(0, 470, ANCHO, ALTO, fill=cap["suelo"], outline="", tags="din")
        self.canvas.create_rectangle(0, 470, ANCHO, 482, fill=cap["tapa"], outline="", tags="din")
        pj = self.pjs()[0]
        x = (self.t * 3) % (ANCHO + 120) - 60
        j = Jugador(0, pj, x, 436)
        j.vx, j.suelo = 3, True
        v.dibuja_pj(pj, x, 470, 1, j, self.t, 1.5)
        v.texto(ANCHO / 2 + 3, 153, "SALMAN", 64, "#ff7eb6", sombra=False)
        v.texto(ANCHO / 2, 150, "SALMAN", 64, BLANCO)
        v.texto(ANCHO / 2, 212, "Aventura entre pinturas", 16, "#fff3b0")
        for i, s in enumerate(items):
            col = "#ffe36e" if i == self.sel else BLANCO
            v.texto(ANCHO / 2, 276 + i * 40, ("▶ " if i == self.sel else "") + s, 20, col)
        v.texto(ANCHO / 2, ALTO - 24, f"Hola, {self.usuario}   ·   ↑↓ elegir   ·   O o Enter aceptar", 12,
                "#e8e4f5", negrita=False)

    # ------------------------------------------------------------ controles (cambiar teclas)
    def paso_controles(self):
        n = len(ACCIONES) + 2                       # las acciones + "Restablecer" + "Volver"
        if self.ctl_espera:
            nuevas = [k for k in self.teclado.nuevas]
            if self.pulsa("escape"):
                self.ctl_espera = False
            elif nuevas:
                self.asignar_tecla(self.ctl_q, ACCIONES[self.ctl_sel], nuevas[0])
                self.ctl_espera = False
        else:
            if self.pulsa("left", "right"):
                self.ctl_q = 1 - self.ctl_q
            if self.pulsa("up", "w"):
                self.ctl_sel = (self.ctl_sel - 1) % n
            if self.pulsa("down", "s"):
                self.ctl_sel = (self.ctl_sel + 1) % n
            if self.pulsa("escape"):
                self.estado, self.sel = "titulo", 3
                return
            if self.pulsa("return", "space"):
                if self.ctl_sel < len(ACCIONES):
                    self.ctl_espera = True
                elif self.ctl_sel == len(ACCIONES):
                    self.datos["teclas"]["j%d" % (self.ctl_q + 1)] = {}
                    self.actualizar_mandos()
                    self.guardar()
                else:
                    self.estado, self.sel = "titulo", 3
                    return
        self.dib_controles()

    def asignar_tecla(self, q, accion, tecla):
        """Pone la tecla a la acción; si otra acción de ese jugador la usaba, se intercambian."""
        mapa = mapa_teclas(self.datos, q)
        antes = mapa[accion][0] if mapa[accion] else None
        mias = self.datos["teclas"]["j%d" % (q + 1)]
        for otra, teclas in mapa.items():
            if otra != accion and tecla in teclas:
                if antes:
                    mias[otra] = antes
                else:
                    mias[otra] = "sin_tecla"
        mias[accion] = tecla
        self.actualizar_mandos()
        self.guardar()

    def dib_controles(self):
        v, c = self.vista, self.canvas
        v.limpiar()
        v.fondo(("#3a2a66", "#c86cb8"), "personajes")
        v.texto(ANCHO / 2, 40, "Controles", 28)
        for q in (0, 1):
            v.texto(ANCHO / 2 - 150 + q * 300, 84, "Jugador %d" % (q + 1), 18,
                    "#ffe36e" if q == self.ctl_q else "#d9cfe8")
        mapa = mapa_teclas(self.datos, self.ctl_q)
        for i, a in enumerate(ACCIONES):
            y = 130 + i * 36
            sel = i == self.ctl_sel
            if sel:
                c.create_rectangle(170, y - 15, ANCHO - 170, y + 15, fill="#fff7e6", outline="#ffe36e", width=3, tags="din")
            v.texto(200, y, NOMBRES_ACCION[a], 15, NEGRO if sel else BLANCO, "w", sombra=not sel)
            if sel and self.ctl_espera:
                txt = "pulsa una tecla..."
            else:
                txt = " / ".join(nombre_tecla(k) for k in mapa[a] if k != "sin_tecla") or "-"
            v.texto(ANCHO - 200, y, txt, 15, "#b04dd0" if sel else "#ffe36e", "e", sombra=not sel)
        for k, txt in enumerate(("Restablecer las teclas de este jugador", "Volver")):
            i = len(ACCIONES) + k
            y = 130 + i * 36 + 8
            sel = i == self.ctl_sel
            if sel:
                c.create_rectangle(170, y - 15, ANCHO - 170, y + 15, fill="#fff7e6", outline="#ffe36e", width=3, tags="din")
            v.texto(ANCHO / 2, y, txt, 15, NEGRO if sel else BLANCO, sombra=not sel)
        v.texto(ANCHO / 2, ALTO - 22, "← → cambiar de jugador   ·   ↑ ↓ elegir   ·   Enter cambiar la tecla   ·   Esc volver",
                12, "#f5f0ff", negrita=False)

    # ------------------------------------------------------------ elegir personaje
    def abrir_personajes(self, quien, volver):
        self.estado, self.quien, self.volver = "personajes", quien, volver
        clave = "personaje" if quien == 0 else "personaje2"
        self.sel = PERSONAJE_IDS.index(self.datos[clave])

    def paso_personajes(self):
        n = len(PERSONAJES)
        if self.pulsa("left", "a"):
            self.sel = (self.sel - 1) % n
        if self.pulsa("right", "d"):
            self.sel = (self.sel + 1) % n
        if self.pulsa("escape"):
            self.salir_personajes()
        elif self.pulsa("return", "x", "o", "space", "z"):
            clave = "personaje" if self.quien == 0 else "personaje2"
            self.datos[clave] = PERSONAJES[self.sel]["id"]
            self.guardar()
            if self.dos and self.quien == 0:
                self.abrir_personajes(1, self.volver)
                return
            self.salir_personajes()
        if self.estado == "personajes":
            self.dib_personajes()

    def salir_personajes(self):
        volver = self.volver
        self.sel = 0
        if volver == "titulo":
            self.estado = "titulo"
        else:
            self.ir_galeria(conservar=True)

    def dib_personajes(self):
        v, c = self.vista, self.canvas
        v.limpiar()
        v.fondo(("#3a2a66", "#c86cb8"), "personajes")
        quien = "Jugador 1" if self.quien == 0 else "Jugador 2"
        v.texto(ANCHO / 2, 46, f"{quien}: elige tu personaje", 26)
        for i, pj in enumerate(PERSONAJES):
            x0 = 36 + i * 180
            sel = i == self.sel
            c.create_rectangle(x0, 110 + (-8 if sel else 0), x0 + 168, 480, fill="#fff7e6" if sel else "#d9cfe8",
                               outline="#ffe36e" if sel else "#6a5a90", width=4 if sel else 2, tags="din")
            # vista previa animada: quieto, corre, salta, planea, golpea...
            muestra = ("quieto", "corre", "sube", "planeo", "golpe", "deslizar", "picado")
            est = muestra[(self.t // 54) % len(muestra)] if sel else "quieto"
            v.dibuja_pj(pj, x0 + 84, 240 + (math.sin(self.t * 0.1 + i) * 3 if sel else 0), 1, None,
                        self.t, 2.2, est)
            v.texto(x0 + 84, 268, pj["nombre"], 17, NEGRO, sombra=False)
            v.texto(x0 + 84, 292, pj["desc"], 10, "#4a3a70", sombra=False, negrita=False)
            for k, (nom, val) in enumerate((("Salto", pj["salto"]), ("Planeo", pj["planeo"]),
                                            ("Golpe", pj["golpe"]))):
                y = 330 + k * 42
                v.texto(x0 + 12, y, nom, 10, "#8a6ab0", "w", sombra=False)
                v.texto(x0 + 12, y + 17, val, 11, "#2a1a50", "w", sombra=False, negrita=False)
        v.texto(ANCHO / 2, ALTO - 46, "Todos miden y corren igual: solo cambia cómo saltan, planean y pegan.", 12,
                "#f5f0ff", negrita=False)
        v.texto(ANCHO / 2, ALTO - 22, "← →  elegir   ·   O o Enter aceptar   ·   Esc volver", 12, "#f5f0ff", negrita=False)

    # ------------------------------------------------------------ galería
    def ir_galeria(self, conservar=False):
        """El pasillo con los cuadros. Cada cuadro es la puerta de un nivel."""
        self.estado = "galeria"
        if not conservar or self.mundo is None or self.mundo.modo != "galeria":
            self.mundo = Mundo(self.gal_nivel, self.pjs(), "galeria")
        else:
            self.mundo.jugadores = self.mundo.jugadores[:len(self.pjs())]
            while len(self.mundo.jugadores) < len(self.pjs()):
                self.mundo.jugadores.append(Jugador(len(self.mundo.jugadores), self.pjs()[-1], 0, 0))
        cx = cuadro_x(*self.cuadro)
        for i, j in enumerate(self.mundo.jugadores):
            j.pj = self.pjs()[i]
            j.x, j.y = cx - 20 + i * 24, 12 * T
            j.vx = j.vy = 0
        self.mundo.cam = max(0.0, min(self.mundo.nivel.w * T - ANCHO, cx - ANCHO / 2))
        self.abrir_iris((cx - self.mundo.cam - 44, 150, cx - self.mundo.cam + 44, 280), max(0, self.cuadro[0]))

    def cuadro_cerca(self):
        m = self.mundo
        for k in (0, 1):
            cx = cuadro_x(-1, k)
            for j in m.jugadores:
                if abs(j.x + j.w / 2 - cx) < 46 and j.suelo:
                    return -1, k
        for cap_i in range(len(CAPITULOS)):
            for k in range(CUADROS_POR_CAP):
                cx = cuadro_x(cap_i, k)
                for j in m.jugadores:
                    if abs(j.x + j.w / 2 - cx) < 46 and j.suelo:
                        return cap_i, k
        return None

    def paso_galeria(self):
        m = self.mundo
        m.paso([mando.leer() for mando in self.mandos[:len(m.jugadores)]])
        self.cuadro_ahora = self.cuadro_cerca()
        armario = any(abs(j.x + j.w / 2 - 7 * T) < 40 for j in m.jugadores)
        if self.aviso:
            self.aviso[1] -= 1
            if self.aviso[1] <= 0:
                self.aviso = None
        if self.pulsa("escape"):
            self.guardar()
            self.estado = "titulo"
            self.sel = 0
            return
        if self.pulsa("t") or (armario and self.pulsa("x", "o", *self.teclas_de(0, "ataque"))):
            self.abrir_personajes(0, "galeria")
            return
        if self.cuadro_ahora and (self.pulsa("x", "o", *self.teclas_de(0, "ataque")) or (self.dos and self.pulsa(*self.teclas_de(1, "ataque")))):
            self.entrar_cuadro(*self.cuadro_ahora)
        if self.estado == "galeria":
            self.dib_galeria()

    def entrar_cuadro(self, cap_i, k):
        if cap_i < 0:                                   # cuadros de la guía: siempre abiertos
            self.cuadro = (cap_i, k)
            sx = cuadro_x(cap_i, k) - self.mundo.cam
            self.cerrar_iris((sx - 44, 150, sx + 44, 280), 0, 5 + k,
                             (lambda: self.abrir_sala()) if k == 0 else (lambda: self.abrir_guia(k)))
            return
        if not cuadro_abierto(self.datos, cap_i, k):
            self.aviso = [motivo_cerrado(self.datos, cap_i, k), 110]
            return
        self.cuadro = (cap_i, k)
        sx = cuadro_x(cap_i, k) - self.mundo.cam
        self.cerrar_iris((sx - 44, 150, sx + 44, 280), cap_i, k, lambda: self.iniciar_nivel(cap_i, k))

    def dib_galeria(self):
        v, c, m = self.vista, self.canvas, self.mundo
        v.limpiar()
        v.fondo(("#2a2142", "#4a3a70"), "galeria")
        cam = m.cam
        for cap_i, cap in enumerate(CAPITULOS):
            x0 = (GALERIA_X0 + cap_i * CUADROS_POR_CAP * GALERIA_PASO) * T - cam
            x1 = x0 + CUADROS_POR_CAP * GALERIA_PASO * T
            if x1 < 0 or x0 > ANCHO:
                continue
            c.create_rectangle(x0, 0, x1, 14 * T, fill=mezclar(cap["cielo"][1], "#ffffff", 0.25), outline="", tags="din")
            c.create_rectangle(x0, 14 * T - 18, x1, 14 * T, fill=mezclar(cap["suelo"], "#ffffff", 0.2), outline="", tags="din")
            abierto = cap_abierto(self.datos, cap_i)
            tx = min(max(x0 + 20, 20), x1 - 340)
            v.texto(tx, 54, cap["nombre"] + ("" if abierto else "  (cerrado)"), 20,
                    "#3a2a66" if abierto else "#8a7aa8", "w", sombra=False)
            if not abierto:
                v.texto(tx, 80, motivo_cerrado(self.datos, cap_i, 0), 12, "#6a5a90", "w", sombra=False, negrita=False)
        c.create_rectangle(0, 0, GALERIA_X0 * T - cam, 14 * T, fill="#6b5a8e", outline="", tags="din")
        gx0 = GUIA_X0 * T - cam
        gx1 = GALERIA_X0 * T - cam
        if gx1 > 0 and gx0 < ANCHO:
            c.create_rectangle(gx0, 0, gx1, 14 * T, fill="#a898cf", outline="", tags="din")
            c.create_rectangle(gx0, 14 * T - 18, gx1, 14 * T, fill="#8878b0", outline="", tags="din")
            v.texto(max(gx0 + 20, 20), 54, "Guía: cómo se juega", 20, "#2a1f45", "w", sombra=False)
            v.texto(max(gx0 + 20, 20), 80, "Entra para ver los movimientos y las cosas del mapa", 12, "#4a3a70", "w",
                    sombra=False, negrita=False)
        v.tiles(m.nivel, dict(PAL_GALERIA), cam)
        for k in (0, 1):
            self.dib_cuadro_guia(k, cuadro_x(-1, k) - cam)
        for cap_i in range(len(CAPITULOS)):
            for k in range(CUADROS_POR_CAP):
                self.dib_cuadro(cap_i, k, cuadro_x(cap_i, k) - cam)
        sx = 7 * T - cam
        c.create_rectangle(sx - 30, 14 * T - 118, sx + 30, 14 * T, fill="#7a5230", outline=NEGRO, width=3, tags="din")
        c.create_rectangle(sx - 22, 14 * T - 108, sx + 22, 14 * T - 20, fill="#bfe9ff", outline=NEGRO, width=2, tags="din")
        v.dibuja_pj(self.pjs()[0], sx, 14 * T - 22, 1, None, self.t, 1.0)
        v.texto(sx, 14 * T - 132, "Armario", 12, BLANCO)
        for j in m.jugadores:
            v.personaje(j, cam, m.t)
        v.efectos(m, cam)
        v.texto(ANCHO - 18, 22, f"Gotitas {total_gotitas(self.datos)}/{len(CAPITULOS) * GOTITAS_CAP}", 15, "#8be0ff", "e")
        v.texto(ANCHO - 18, 46, f"Luces {total_luces(self.datos)}", 15, "#ffe36e", "e")
        pista = f"{nombre_tecla(self.teclas_de(0, 'izq')[0])} {nombre_tecla(self.teclas_de(0, 'der')[0])} andar   ·   {nombre_tecla(self.teclas_de(0, 'ataque')[0])} entrar en un cuadro   ·   T cambiar de personaje   ·   Esc título"
        v.texto(ANCHO / 2, ALTO - 14, pista, 11, "#f5f0ff", negrita=False)
        if self.cuadro_ahora:
            cap_i, k = self.cuadro_ahora
            ab = cap_i < 0 or cuadro_abierto(self.datos, cap_i, k)
            v.texto(ANCHO / 2, 100, f"{nombre_tecla(self.teclas_de(0, 'ataque')[0])}: entrar" if ab else "Cerrado: " + motivo_cerrado(self.datos, cap_i, k), 18,
                    "#ffe36e" if ab else "#ff9a9a")
        if self.aviso:
            v.texto(ANCHO / 2, 140, self.aviso[0], 20, "#ff9a9a")

    def nombre_cuadro(self, cap_i, k):
        if cap_i < 0:
            return ("Movimientos", "Objetos del mapa")[k]
        cap = CAPITULOS[cap_i]
        return cap["niveles"][k] if k < 3 else ("Jefe: " + cap["jefe"] if k == 3 else cap["ritmo"])

    def dib_cuadro_guia(self, k, sx):
        if not -60 < sx < ANCHO + 60:
            return
        c, v = self.canvas, self.vista
        cerca = self.cuadro_ahora == (-1, k)
        c.create_rectangle(sx - 52, 142, sx + 52, 288, fill="#e1b85f" if cerca else "#a7753f", outline=NEGRO, width=3,
                           tags="din")
        pintura(v, sx - 44, 150, sx + 44, 280, CAPITULOS[0], 5 + k, False, self.t)
        v.texto(sx, 304, self.nombre_cuadro(-1, k), 10, NEGRO, sombra=False)

    def dib_cuadro(self, cap_i, k, sx):
        if not -60 < sx < ANCHO + 60:
            return
        c, v = self.canvas, self.vista
        cap = CAPITULOS[cap_i]
        abierto = cuadro_abierto(self.datos, cap_i, k)
        d = datos_de(self.datos, id_cuadro(cap_i, k))
        cerca = self.cuadro_ahora == (cap_i, k)
        c.create_rectangle(sx - 52, 142, sx + 52, 288, fill="#e1b85f" if cerca else "#a7753f", outline=NEGRO, width=3,
                           tags="din")
        pintura(v, sx - 44, 150, sx + 44, 280, cap, k, not abierto, self.t)
        if not abierto:
            c.create_rectangle(sx - 10, 205, sx + 10, 225, fill="#ffd34d", outline=NEGRO, width=2, tags="din")
            c.create_arc(sx - 8, 190, sx + 8, 214, start=0, extent=180, style="arc", outline=NEGRO, width=3, tags="din")
        v.texto(sx, 304, self.nombre_cuadro(cap_i, k), 10, NEGRO, sombra=False)
        if d["hecho"]:
            c.create_oval(sx + 34, 134, sx + 62, 162, fill="#5dd67a", outline=NEGRO, width=2, tags="din")
            v.texto(sx + 48, 148, "OK", 9, BLANCO, sombra=False)
        if k < 3:
            n = len(d["gotitas"])
            v.gotita(sx - 22, 330, 6, 0, "#58c8f5" if n else "#6a5a90")
            v.texto(sx - 10, 331, f"{n}/{GOTITAS_NIVEL}", 10, "#2c86b8" if n < GOTITAS_NIVEL else "#2f9a4a", "w",
                    sombra=False)
            for i, (idx, col) in enumerate(((8, "#ffd34d"), (9, "#ff9ec8"))):        # Rey y Reina
                c.create_oval(sx + 24 + i * 10, 326, sx + 31 + i * 10, 333, fill=col if idx in d["gotitas"] else "#6a5a90",
                              outline=NEGRO, tags="din")
        elif k == 3:
            for i in range(3):
                libre = i in d["gotitas"] or d["hecho"]
                v.gotita(sx - 24 + i * 24, 330, 6, 0, "#58c8f5" if libre else "#6a5a90")

    # ------------------------------------------------------------ la guía (movimientos y objetos)
    def abrir_guia(self, tipo):
        self.guia = dict(tipo=tipo, i=0, t=0, m=None, e={}, sube=0)
        self.estado = "guia"
        self.cargar_guia()
        self.abrir_iris((ANCHO / 2 - 4, ALTO / 2 - 3, ANCHO / 2 + 4, ALTO / 2 + 3), 0)

    def paginas_guia(self):
        return MOVIMIENTOS if self.guia["tipo"] == 0 else OBJETOS

    def cargar_guia(self):
        """Prepara el escenario de la página actual (y lo reinicia)."""
        g = self.guia
        pag = self.paginas_guia()[g["i"]]
        g["t"], g["e"], g["m"] = 0, {"aire": 0}, None
        pj = self.pjs()[0]
        if g["tipo"] == 0:
            nivel = escenario(pag["cosas"], pag["inicio"])
        elif pag["cosas"] is not None:
            nivel = escenario(pag["cosas"])
        else:
            return
        m = Mundo(nivel, [pj], "galeria", semilla=5)
        if pag.get("jefe"):
            g["jefe_n"] = g.get("jefe_n", 0)
            m.jefe = Jefe(g["jefe_n"] % len(JEFES), ANCHO * 0.72, GUIA_SUELO * T)
        m.cam, m.camy = 0.0, GUIA_CAMY
        g["m"] = m

    def paso_guia(self):
        g = self.guia
        n = len(self.paginas_guia())
        if self.pulsa("escape"):
            self.guia = None
            self.ir_galeria(conservar=True)
            return
        if self.pulsa("right"):
            g["i"] = (g["i"] + 1) % n
            self.cargar_guia()
        elif self.pulsa("left"):
            g["i"] = (g["i"] - 1) % n
            self.cargar_guia()
        m = g["m"]
        if m is not None:
            pag = self.paginas_guia()[g["i"]]
            j = m.jugadores[0]
            g["e"]["aire"] = 0 if j.suelo else g["e"]["aire"] + 1
            if g["tipo"] == 0:
                ent = frozenset(a for a in pag["guion"](g["t"], m, g["e"]) if a in ACCIONES)
            else:
                ent = self.mandos[0].leer()
            m.paso([ent])
            m.cam, m.camy = 0.0, GUIA_CAMY
            g["t"] += 1
            if g["tipo"] == 0 and g["t"] >= pag["ciclo"]:
                self.cargar_guia()
            elif pag.get("jefe") and (g["t"] % 420 == 0 or not (m.jefe and m.jefe.vivo)):
                g["jefe_n"] = g.get("jefe_n", 0) + 1
                self.cargar_guia()
        else:
            g["t"] += 1
        self.dib_guia()

    def dib_guia(self):
        g, v, c = self.guia, self.vista, self.canvas
        pag = self.paginas_guia()[g["i"]]
        n = len(self.paginas_guia())
        cap = CAPITULOS[g["i"] % 4 if g["tipo"] == 1 else 0]
        if g["m"] is not None:
            v.escena(g["m"], cap)
        else:                                            # página sin escenario (cosas que aún no están)
            v.limpiar()
            v.fondo(("#3a2a66", "#c86cb8"), "personajes")
            v.parallax(CAPITULOS[3], g["t"] * 0.8, g["t"], 0)
            if pag.get("tecla"):
                m = mapa_teclas(self.datos, 0)[pag["tecla"]]
                v.texto(ANCHO / 2, 190, "Tecla reservada: " + nombre_tecla(m[0]), 20, "#ffe36e")
            fx = ANCHO / 2 + math.sin(g["t"] * 0.05) * 60
            fy = 120 + math.sin(g["t"] * 0.09) * 14
            c.create_oval(fx - 14, fy - 8, fx + 14, fy + 10, fill="#7bd36a", outline=NEGRO, width=2, tags="din")
            c.create_oval(fx - 24, fy - 22 - math.sin(g["t"] * 0.9) * 4, fx - 2, fy - 2, fill="#e9fbe5", outline=NEGRO, tags="din")
            c.create_oval(fx + 2, fy - 22 + math.sin(g["t"] * 0.9) * 4, fx + 24, fy - 2, fill="#e9fbe5", outline=NEGRO, tags="din")
            c.create_oval(fx + 6, fy - 6, fx + 12, fy, fill=NEGRO, outline="", tags="din")
        # tarjeta de texto abajo
        c.create_rectangle(30, 372, ANCHO - 30, ALTO - 36, fill="#fff7e6", outline="#ffe36e", width=4, tags="din")
        v.texto(48, 394, pag["nombre"], 22, NEGRO, "w", sombra=False)
        K = self.nombre_de_tecla_j1
        if g["tipo"] == 0:
            v.texto(48, 426, "Teclas:  " + pag["teclas"](K), 15, "#b04dd0", "w", sombra=False)
        else:
            if pag["estado"] == "ok":
                etiqueta, col = "YA ESTÁ EN EL JUEGO", "#2f9e57"
            else:
                etiqueta, col = "PRÓXIMAMENTE", "#e4572e"
            v.texto(ANCHO - 48, 394, etiqueta, 13, col, "e", sombra=False)
            if pag["uso"]:
                v.texto(48, 426, "Cómo:  " + pag["uso"], 15, "#b04dd0", "w", sombra=False)
        for i, linea in enumerate(pag["desc"]):
            v.texto(48, 456 + i * 20, linea, 12, "#2a1f45", "w", sombra=False, negrita=False)
        titulo = "Movimientos" if g["tipo"] == 0 else "Objetos del mapa"
        v.texto(18, 20, f"{titulo}   {g['i'] + 1} / {n}", 15, BLANCO, "w")
        if g["tipo"] == 1 and g["m"] is not None:
            v.texto(ANCHO - 18, 20, "Puedes moverte y probarlo tú", 13, "#ffe36e", "e")
        v.texto(ANCHO / 2, ALTO - 16, "←  →  cambiar de página   ·   Esc  volver a la galería", 12, "#f5f0ff", negrita=False)

    # ------------------------------------------------------------ sala de movimientos (para revisar animaciones)
    def abrir_sala(self):
        n = len(MOVIMIENTOS)
        ancho = SALA_X0 + n * SALA_PASO + 6
        g = [[" "] * ancho for _ in range(FILAS)]
        for r in range(14, FILAS):
            g[r] = ["#"] * ancho
        g[13][3] = "P"
        self.sala = dict(m=Mundo(Nivel(["".join(f) for f in g]), self.pjs()[:1], "galeria"),
                         pj=PERSONAJE_IDS.index(self.datos["personaje"]), lento=False, cajas=False,
                         demos={}, cerca=None)
        self.estado = "sala"
        self.abrir_iris((ANCHO / 2 - 4, ALTO / 2 - 3, ANCHO / 2 + 4, ALTO / 2 + 3), 0)

    def demo(self, i):
        """El mundo pequeño donde el personaje repite el movimiento i (se crea al verlo)."""
        d = self.sala["demos"].get(i)
        if d is None:
            mov = MOVIMIENTOS[i]
            m = Mundo(escenario(mov["cosas"], mov["inicio"]), [PERSONAJES[self.sala["pj"]]], "galeria", semilla=5)
            j = m.jugadores[0]
            d = dict(m=m, t=0, e={"aire": 0}, camx=j.x + j.w / 2)
            self.sala["demos"][i] = d
        return d

    def paso_sala(self):
        s = self.sala
        m = s["m"]
        if self.pulsa("escape"):
            self.sala = None
            self.ir_galeria(conservar=True)
            return
        if self.pulsa("t"):
            s["pj"] = (s["pj"] + 1) % len(PERSONAJES)
            s["demos"] = {}
        if self.pulsa("l"):
            s["lento"] = not s["lento"]
        if self.pulsa("h"):
            s["cajas"] = not s["cajas"]
        m.paso([self.mandos[0].leer()])
        j = m.jugadores[0]
        s["cerca"] = min(range(len(MOVIMIENTOS)), key=lambda i: abs(sala_x(i) - (j.x + j.w / 2)))
        if not s["lento"] or self.t % 4 == 0:
            for i in range(len(MOVIMIENTOS)):
                if abs(sala_x(i) - m.cam - ANCHO / 2) < ANCHO / 2 + 160:
                    self.paso_demo(i)
        self.dib_sala()

    def paso_demo(self, i):
        d, mov = self.demo(i), MOVIMIENTOS[i]
        m = d["m"]
        j = m.jugadores[0]
        d["e"]["aire"] = 0 if j.suelo else d["e"]["aire"] + 1
        ent = frozenset(a for a in mov["guion"](d["t"], m, d["e"]) if a in ACCIONES)
        m.paso([ent])
        d["t"] += 1
        d["camx"] += (j.x + j.w / 2 - d["camx"]) * 0.3
        if d["t"] >= mov["ciclo"]:
            del self.sala["demos"][i]

    def dib_sala(self):
        s, v, c = self.sala, self.vista, self.canvas
        m = s["m"]
        v.limpiar()
        v.c.oy = 0
        v.fondo(("#2a2142", "#4a3a70"), "sala")
        cam = m.cam
        c.create_rectangle(0, 0, ANCHO, 14 * T, fill="#a898cf", outline="", tags="din")
        c.create_rectangle(0, 14 * T - 18, ANCHO, 14 * T, fill="#8878b0", outline="", tags="din")
        v.tiles(m.nivel, dict(PAL_GALERIA), cam)
        for i in range(len(MOVIMIENTOS)):
            sx = sala_x(i) - cam
            if -SALA_MEDIO < sx < ANCHO + SALA_MEDIO:
                self.dib_panel(i, sx)
        if cam < 6 * T:
            v.texto(20 - cam, 200, "Sala de", 22, "#2a1f45", "w", sombra=False)
            v.texto(20 - cam, 230, "movimientos", 22, "#2a1f45", "w", sombra=False)
        for j in m.jugadores:
            v.personaje(j, cam, m.t)
        mov = MOVIMIENTOS[s["cerca"]]
        v.texto(ANCHO / 2, 470, f"{s['cerca'] + 1}. {mov['nombre']}", 15, "#ffe36e")
        for k, linea in enumerate(mov["desc"][:2]):
            v.texto(ANCHO / 2, 494 + k * 17, linea, 11, BLANCO, negrita=False)
        pj = PERSONAJES[s["pj"]]["nombre"]
        extra = ("   ·   CÁMARA LENTA" if s["lento"] else "") + ("   ·   ZONAS DE GOLPE" if s["cajas"] else "")
        v.texto(ANCHO / 2, ALTO - 10, f"A D andar   ·   T personaje ({pj})   ·   L cámara lenta   ·   H zonas de golpe"
                f"   ·   Esc salir{extra}", 10, "#f5f0ff", negrita=False)

    def dib_panel(self, i, sx):
        """Un cuadro grande de la pared: el número y nombre, la animación de cerca y las teclas."""
        s, v, c = self.sala, self.vista, self.canvas
        mov = MOVIMIENTOS[i]
        cerca = s["cerca"] == i
        x0, x1 = sx - SALA_MEDIO, sx + SALA_MEDIO
        c.create_rectangle(x0, 24, x1, 380, fill="#e1b85f" if cerca else "#a7753f", outline=NEGRO, width=3, tags="din")
        c.create_rectangle(x0 + 8, 32, x1 - 8, 64, fill="#fff7e6", outline="", tags="din")
        v.texto(sx, 48, f"{i + 1}. {mov['nombre']}", 12, NEGRO, sombra=False)
        caja = (x0 + 8, 70, x1 - 8, 318)
        self.dib_demo(i, caja)
        c.create_rectangle(x0 + 8, 324, x1 - 8, 372, fill="#fff7e6", outline="", tags="din")
        for k, linea in enumerate(partir(mov["teclas"](self.nombre_de_tecla_j1), 34)[:2]):
            v.texto(sx, 340 + k * 18, linea, 11, "#b04dd0", sombra=False)

    def dib_demo(self, i, caja):
        """La animación vista de cerca: la cámara sigue al personaje y todo se ve SALA_ZOOM veces más grande."""
        v, c = self.vista, self.canvas
        d = self.demo(i)
        m = d["m"]
        j = m.jugadores[0]
        bx0, by0, bx1, by1 = caja
        E = SALA_ZOOM
        for k, col in enumerate(("#bfe6ff", "#d7f0ff", "#ecf8ff")):
            c.create_rectangle(bx0, by0 + k * (by1 - by0) / 3, bx1, by0 + (k + 1) * (by1 - by0) / 3,
                               fill=col, outline="", tags="din")
        base = by1 - 26                                     # dónde están los pies cuando pisa el suelo
        pie_w = j.y + j.h
        lift = GUIA_SUELO * T - pie_w
        pie_s = base - min(max(0.0, lift) * E, 70)
        cx = (bx0 + bx1) / 2
        px = lambda wx: cx + (wx - d["camx"]) * E
        py = lambda wy: pie_s + (wy - pie_w) * E

        def rect(x0, y0, x1, y1, **k):                      # rectángulo recortado a la caja
            x0, x1 = max(bx0, x0), min(bx1, x1)
            y0, y1 = max(by0, y0), min(by1, y1)
            if x0 < x1 and y0 < y1:
                c.create_rectangle(x0, y0, x1, y1, tags="din", **k)

        n = m.nivel
        c0 = int((d["camx"] - (bx1 - bx0) / 2 / E) // T) - 1
        c1 = int((d["camx"] + (bx1 - bx0) / 2 / E) // T) + 1
        r0 = int((pie_w - (pie_s - by0) / E) // T) - 1
        r1 = int((pie_w + (by1 - pie_s) / E) // T) + 1
        for r in range(max(0, r0), min(n.h, r1 + 1)):
            for cc in range(max(0, c0), min(n.w, c1 + 1)):
                t = n.celdas[r][cc]
                if t == " ":
                    continue
                X0, Y0, X1, Y1 = px(cc * T), py(r * T), px(cc * T + T), py(r * T + T)
                if t == "#":
                    rect(X0, Y0, X1, Y1, fill="#9b7653", outline="#7b5a3c")
                    if n.tile(cc, r - 1) == " ":
                        rect(X0, Y0, X1, Y0 + 6 * E, fill="#c79a62", outline="")
                elif t == "x":
                    rect(X0 + 2, Y0 + 2, X1 - 2, Y1 - 2, fill="#c99a5b", outline="#6b4423", width=3)
                elif t == "X":
                    rect(X0 + 2, Y0 + 2, X1 - 2, Y1 - 2, fill="#8d97aa", outline="#3a4256", width=3)
                elif t == "=":
                    rect(X0, Y0, X1, Y0 + 8 * E, fill="#6fbf4a", outline="#3f7a2a")
        if pie_s >= base - 1:                               # rayitas en el suelo para ver que avanza
            paso = 16 * E
            off = (-d["camx"] * E) % paso
            x = bx0 + off
            while x < bx1:
                if by0 < base + 6 < by1:
                    c.create_line(x, base + 4, x - 8, base + 12, fill="#7b5a3c", width=2, tags="din")
                x += paso
        for e in m.enemigos:
            if e.vivo:
                ex0, ey0, ex1, ey1 = px(e.x), py(e.y), px(e.x + e.w), py(e.y + e.h)
                if bx0 < ex0 and ex1 < bx1 and by0 < ey0 and ey1 < by1:
                    c.create_oval(ex0, ey0, ex1, ey1, fill="#9b4fd1", outline="#4f2178", width=3, tags="din")
        if self.sala["cajas"]:
            rect(px(j.x), py(j.y), px(j.x + j.w), py(j.y + j.h), fill="", outline="#2f7bd6", width=2)
            z = j.rect_golpe()
            if z:
                rect(px(z[0]), py(z[1]), px(z[0] + z[2]), py(z[1] + z[3]), fill="", outline="#e4463c", width=3)
        if by0 + 20 < pie_s < by1 + 140:
            v.dibuja_pj(PERSONAJES[self.sala["pj"]], px(j.x + j.w / 2), pie_s, j.dir, j, m.t, E)
        for e in m.efectos:                                 # chispas y polvo, también de cerca
            if e[0] in ("chispa", "polvo"):
                ex, ey = px(e[1]), py(e[2])
                rr = e[8] * E * 0.6 * (e[5] / e[6] if e[0] == "chispa" else 1.0)
                if bx0 < ex - rr and ex + rr < bx1 and by0 < ey - rr and ey + rr < by1:
                    c.create_oval(ex - rr, ey - rr, ex + rr, ey + rr, fill=e[7], outline="",
                                  stipple="gray50" if e[0] == "polvo" else "", tags="din")

    def nombre_de_tecla_j1(self, accion):
        k = [t for t in mapa_teclas(self.datos, 0)[accion] if t != "sin_tecla"]
        return nombre_tecla(k[0]) if k else "(sin tecla)"

    # ------------------------------------------------------------ jugar un nivel
    def iniciar_nivel(self, cap_i, k):
        self.cap_i, self.k = cap_i, k
        cap = CAPITULOS[cap_i]
        if k < 3:
            self.mundo = Mundo(nivel_aventura(cap_i, k), self.pjs(), "normal", semilla=cap["semillas"][k])
        elif k == 3:
            self.mundo = Mundo(nivel_arena(), self.pjs(), "jefe", semilla=cap["semillas"][0], jefe_tipo=cap_i)
        else:
            vel = 128.0 * cap["bpm"] / 3600.0
            self.mundo = Mundo(nivel_ritmo(cap_i), self.pjs(), "ritmo", semilla=cap["semillas"][1], auto=vel)
        self.estado = "nivel"
        self.sel = 0
        self.abrir_iris((ANCHO / 2 - 4, ALTO / 2 - 3, ANCHO / 2 + 4, ALTO / 2 + 3), cap_i)

    def paso_nivel(self):
        m = self.mundo
        if self.pulsa("escape"):
            self.estado, self.sel = "pausa", 0
            return
        m.paso([mando.leer() for mando in self.mandos[:len(m.jugadores)]])
        if m.terminado:
            self.terminar_nivel()
            return
        self.dib_nivel()

    def dib_nivel(self):
        self.vista.mundo(self.mundo, CAPITULOS[self.cap_i], self.nombre_cuadro(self.cap_i, self.k))

    def paso_pausa(self):
        items = ["Continuar", "Reiniciar el nivel", "Salir a la galería"]
        if self.pulsa("escape"):
            self.estado = "nivel"
            return
        if self.mover_menu(len(items)):
            if self.sel == 0:
                self.estado = "nivel"
                return
            elif self.sel == 1:
                self.iniciar_nivel(self.cap_i, self.k)
                return
            else:
                self.ir_galeria()
                return
        self.dib_nivel()
        self.canvas.create_rectangle(0, 0, ANCHO, ALTO, fill=NEGRO, outline="", stipple="gray50", tags="din")
        self.vista.texto(ANCHO / 2, 170, "PAUSA", 40)
        self.vista.texto(ANCHO / 2, 392, f"{nombre_tecla(self.teclas_de(0, 'ataque')[0])} puñetazo (hacia donde apuntas, mantén = cargado)  ·  {nombre_tecla(self.teclas_de(0, 'correr')[0])} correr  ·  corriendo + puñetazo = ataque en carrera", 12, BLANCO, negrita=False)
        self.vista.texto(ANCHO / 2, 414, "Saltar (otra vez en el aire = planear)  ·  moviéndote + abajo = barrido  ·  abajo + golpe en el aire = picado", 12, BLANCO, negrita=False)
        for i, s in enumerate(items):
            self.vista.texto(ANCHO / 2, 240 + i * 40, ("▶ " if i == self.sel else "") + s, 20,
                             "#ffe36e" if i == self.sel else BLANCO)

    def terminar_nivel(self):
        m = self.mundo
        nid = id_cuadro(self.cap_i, self.k)
        luces = sum(j.luces for j in m.jugadores)
        d = self.datos["niveles"].setdefault(nid, nivel_nuevo())
        d["hecho"] = True
        d["luces"] = max(d["luces"], min(luces, m.luces_total))
        d["gotitas"] = sorted(set(d["gotitas"]) | {g for g in m.gotas if g < GOTITAS_NIVEL})
        d["mejor"] = m.t if d["mejor"] is None else min(d["mejor"], m.t)
        d["muertes"] = m.muertes
        self.guardar()
        frac = luces / m.luces_total if m.luces_total else 1.0
        if self.k == 3:
            estrellas = 3 if m.muertes == 0 else (2 if m.muertes <= 2 else 1)
        else:
            estrellas = 1 + (frac >= 0.6) + (frac >= 0.9 and (self.k == 4 or len(m.gotas) == GOTITAS_NIVEL))
        self.resultado = dict(luces=luces, total=m.luces_total, gotas=len(m.gotas), tiempo=m.t,
                              estrellas=estrellas, muertes=m.muertes)
        self.estado, self.t_res = "resultado", 0

    def paso_resultado(self):
        self.t_res += 1
        if self.t_res > 30 and self.pulsa("return", "x", "o", "space", "z"):
            self.cuadro = (self.cap_i, self.k)
            self.ir_galeria()
            return
        if self.t_res > 30 and self.pulsa("r"):
            self.iniciar_nivel(self.cap_i, self.k)
            return
        self.dib_resultado()

    def dib_resultado(self):
        v, c, r = self.vista, self.canvas, self.resultado
        self.dib_nivel()
        c.create_rectangle(0, 0, ANCHO, ALTO, fill=NEGRO, outline="", stipple="gray50", tags="din")
        c.create_rectangle(250, 90, 710, 450, fill="#fff7e6", outline="#ffe36e", width=5, tags="din")
        v.texto(ANCHO / 2, 134, "¡Nivel superado!" if self.k != 3 else "¡Jefe vencido!", 28, "#e4572e")
        v.texto(ANCHO / 2, 170, self.nombre_cuadro(self.cap_i, self.k), 16, NEGRO, sombra=False)
        for i in range(3):
            lleno = i < r["estrellas"] and self.t_res > 10 + i * 8
            x = ANCHO / 2 + (i - 1) * 64
            col = "#ffd34d" if lleno else "#cfc6df"
            pts = []
            for p in range(10):
                ang = -math.pi / 2 + p * math.pi / 5
                rad = 26 if p % 2 == 0 else 12
                pts += [x + math.cos(ang) * rad, 226 + math.sin(ang) * rad]
            c.create_polygon(*pts, fill=col, outline=NEGRO, width=2, tags="din")
        v.texto(ANCHO / 2, 290, f"Luces: {r['luces']} / {r['total']}", 17, "#a56a14", sombra=False)
        if self.k < 3:
            v.texto(ANCHO / 2, 322, f"Gotitas: {r['gotas']} / {GOTITAS_NIVEL}", 17, "#2c86b8", sombra=False)
        elif self.k == 3:
            v.texto(ANCHO / 2, 322, "Gotitas liberadas: 3 / 3", 17, "#2c86b8", sombra=False)
        v.texto(ANCHO / 2, 354, f"Tiempo: {tiempo_texto(r['tiempo'])}   ·   Caídas: {r['muertes']}", 14, NEGRO,
                sombra=False, negrita=False)
        v.texto(ANCHO / 2, 410, "Enter: volver a la galería   ·   R: repetir", 13, "#4a3a70", sombra=False, negrita=False)


# ============================================================== PRINCIPAL
def main():
    juego = Juego(leer_usuario())
    juego.root.mainloop()


if __name__ == "__main__":
    main()