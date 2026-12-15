# -*- coding: utf-8 -*-
"""
SALMAN  -  plataformas de acción con pinturas
=============================================
Corre, salta, planea, pega puñetazos y rescata a las Gotitas azules en cuadros mágicos.

Se abre con:   python3 salman.py --usuario NOMBRE
Tu progreso se guarda en  partidas/NOMBRE.json  (al acabar un nivel y al cerrar la ventana).

CONTROLES (jugador 1)                    (jugador 2, mismo teclado)
  ← →  moverse                            A D  moverse
  ↑ / Z / Espacio  saltar (mantén en el aire para PLANEAR)      W  saltar
  X  puñetazo (mantén y suelta = puñetazo cargado)              F  puñetazo
  C  correr                                                      G  correr
  ↓  en el suelo corriendo = deslizarse; en el aire = golpe en picado   S
  Salto contra una pared = salto de pared.   Esc = pausa.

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

# física del personaje (por paso de 1/60 s)
GRAV = 0.58
CAIDA_MAX = 13.0
ANDAR = 3.3
CORRER = 5.5
ACEL_SUELO = 0.55
ACEL_AIRE = 0.38
SALTO = 11.8
PLANEO_V = 1.5               # velocidad máxima de caída planeando
PARED_V = 2.2                # caída deslizándose por una pared
RESORTE_V = 17.0

ACCIONES = ("izq", "der", "salto", "abajo", "ataque", "correr")
TECLAS_J1 = {"izq": ("left",), "der": ("right",), "salto": ("up", "z", "space"), "abajo": ("down",),
             "ataque": ("x",), "correr": ("c", "shift_l", "shift_r")}
TECLAS_J2 = {"izq": ("a",), "der": ("d",), "salto": ("w",), "abajo": ("s",),
             "ataque": ("f",), "correr": ("g",)}

FUENTE = "DejaVu Sans"
NEGRO, BLANCO = "#14121f", "#ffffff"

# ============================================================== DATOS: personajes
PERSONAJES = [
    dict(id="salman", nombre="Salman", forma="redondo", cuerpo="#f6c453", barriga="#fff0b8",
         bufanda="#e4572e", vel=1.0, salto=1.0, planeo=1.0, fuerza=1.0, desc="El equilibrado"),
    dict(id="pimienta", nombre="Pimienta", forma="gato", cuerpo="#8a77a0", barriga="#e0d6ee",
         bufanda="#2fc4a4", vel=1.12, salto=1.0, planeo=0.9, fuerza=0.9, desc="Veloz como el viento"),
    dict(id="nubi", nombre="Nubi", forma="nube", cuerpo="#cfe8ff", barriga="#ffffff",
         bufanda="#4f97ea", vel=0.95, salto=1.0, planeo=1.6, fuerza=0.9, desc="Planea muy lejos"),
    dict(id="bolt", nombre="Bolt", forma="robot", cuerpo="#9aa5b1", barriga="#dde3ea",
         bufanda="#f2a33a", vel=0.95, salto=0.96, planeo=0.9, fuerza=1.45, desc="Puñetazos de hierro"),
    dict(id="fresa", nombre="Fresa", forma="fresa", cuerpo="#e8546a", barriga="#ffd0d8",
         bufanda="#62b857", vel=1.0, salto=1.12, planeo=1.0, fuerza=1.0, desc="Salta más alto"),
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
    dict(id="desierto", nombre="Desierto de Óleo", pide=6,
         cielo=("#f5bf86", "#fff0c9"), suelo="#c4803a", suelo2="#a2652c", tapa="#e8b95a", tapa2="#f6dc8a",
         lejos="#f4c39a", medio="#e4a06c", cerca="#cf8750", brillo="#fff7d6",
         niveles=["Dunas Doradas", "Oasis Dibujado", "Ruinas de Arena"], semillas=[404, 505, 606],
         jefe="Escarabajo Dorado", ritmo="Samba de las Dunas", bpm=132),
    dict(id="cumbres", nombre="Cumbres de Tinta", pide=14,
         cielo=("#98b4e6", "#eaf2ff"), suelo="#5b6b8f", suelo2="#46547a", tapa="#e4f0ff", tapa2="#ffffff",
         lejos="#c8d7f4", medio="#a3b8e0", cerca="#7f97c9", brillo="#ffffff",
         niveles=["Ventisca Suave", "Puente de Hielo", "Pico del Trueno"], semillas=[707, 808, 909],
         jefe="Yeti Nubarrón", ritmo="Vals de la Nieve", bpm=144),
    dict(id="taller", nombre="Taller del Pincel", pide=24,
         cielo=("#3a2a66", "#c86cb8"), suelo="#3a2c58", suelo2="#2a1f45", tapa="#ff7eb6", tapa2="#ffc4de",
         lejos="#5d4192", medio="#7a58b2", cerca="#9a74cf", brillo="#ffe9a8",
         niveles=["Galería de Colores", "Almacén de Lienzos", "Torre de Pinceles"], semillas=[111, 222, 333],
         jefe="Maestro Pincel", ritmo="Gran Final de Pinceles", bpm=152),
]

# dentro de un capítulo hay 5 cuadros: 0,1,2 = niveles, 3 = jefe, 4 = ritmo
CUADROS_POR_CAP = 5


def id_cuadro(cap_i, k):
    nombre = ("n1", "n2", "n3", "jefe", "ritmo")[k]
    return f"{CAPITULOS[cap_i]['id']}-{nombre}"


# ============================================================== DATOS: trozos de nivel
# Cada trozo mide 16 columnas.  Las últimas 3 filas son el suelo; la fila de encima es "la fila
# por la que se anda".  Los trozos se pegan por abajo, así que pueden tener cualquier altura.
#   #  bloque     =  plataforma (se atraviesa desde abajo)     ^  pinchos      o  luz
#   G  jaula con una Gotita     e  bicho que anda     f  bicho volador     b  resorte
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
}
TROZOS_JAULA = ["plat_g", "resorte", "torre"]
TROZOS_ESPECIALES = {"inicio", "fin", "control"} | set(TROZOS_JAULA)
TROZOS_RITMO = ["llano", "enemigo", "foso", "colina", "muro", "fila_enemigos", "pinchos",
                "fosos_rapidos", "voladores", "pilares"]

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
    return {"version": 1, "personaje": "salman", "personaje2": "pimienta", "niveles": {}}


def todos_los_ids():
    return [id_cuadro(c, k) for c in range(len(CAPITULOS)) for k in range(CUADROS_POR_CAP)]


def limpiar_datos(leido):
    """Mezcla lo leído con los valores por defecto, sin fiarse de lo que haya en el archivo."""
    datos = datos_nuevos()
    if not isinstance(leido, dict):
        return datos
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
            d["gotitas"] = sorted({g for g in e["gotitas"] if type(g) is int and 0 <= g < 3})
        datos["niveles"][nid] = d
    return datos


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
    return total_gotitas(datos) >= CAPITULOS[i]["pide"]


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
    """Un mapa: baldosas fijas (# = ^) y listas de cosas que se colocan al empezar."""

    def __init__(self, filas):
        self.filas = filas
        self.h, self.w = len(filas), len(filas[0])
        self.celdas = []
        self.luces, self.jaulas, self.enemigos = [], [], []
        self.resortes, self.controles = [], []
        self.inicio, self.fin = (2 * T, 12 * T), None
        for r, fila in enumerate(filas):
            nueva = []
            for c, ch in enumerate(fila):
                nueva.append(ch if ch in "#=^" else " ")
                if ch == "o":
                    self.luces.append((c * T + 16, r * T + 16))
                elif ch == "G":
                    self.jaulas.append((c * T + 2, r * T + 2))
                elif ch == "e":
                    self.enemigos.append(("e", c * T + 3, r * T + 6))
                elif ch == "f":
                    self.enemigos.append(("f", c * T + 3, r * T + 5))
                elif ch == "b":
                    self.resortes.append((c, r))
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


def componer(trozos):
    """Pega trozos (listas de filas) uno detrás de otro, alineados por abajo."""
    filas = [""] * FILAS
    for tz in trozos:
        relleno = FILAS - len(tz)
        for r in range(FILAS):
            filas[r] += " " * ANCHO_TROZO if r < relleno else tz[r - relleno]
    return filas


def elegir(rng, nombres, evitar):
    opciones = [n for n in nombres if n != evitar] or nombres
    return rng.choice(opciones)


def nivel_normal(cap_i, k):
    """Un nivel hecho con trozos; la semilla fija hace que sea siempre el mismo."""
    rng = random.Random(CAPITULOS[cap_i]["semillas"][k])
    dif = min(4, cap_i + k)
    cuerpo = 7 + dif
    jaulas_en = {cuerpo // 4, cuerpo // 2, (3 * cuerpo) // 4}
    comunes = [n for n, (d, _) in TROZOS.items() if d <= dif and n not in TROZOS_ESPECIALES]
    de_jaula = [n for n in TROZOS_JAULA if TROZOS[n][0] <= dif]
    secuencia, ultimo = ["inicio"], None
    for i in range(cuerpo):
        n = elegir(rng, de_jaula if i in jaulas_en else comunes, ultimo)
        secuencia.append(n)
        ultimo = n
        if i == cuerpo // 2 + 1:
            secuencia.append("control")
    secuencia.append("fin")
    return Nivel(componer([TROZOS[n][1] for n in secuencia]))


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
GALERIA_X0 = 12
GALERIA_PASO = 8


def cuadro_x(cap_i, k):
    """Posición x (píxeles) del centro del cuadro k del capítulo cap_i."""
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

    def rect(self):
        return (self.x, self.y, self.w, self.h)

    def rect_golpe(self):
        """Zona del puñetazo (solo mientras golpea)."""
        if self.golpe <= 0:
            return None
        alc = (44 if self.golpe_tipo == 1 else 150) * self.pj["fuerza"]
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
        self.w, self.h = (26, 26) if tipo == "e" else (26, 22)
        self.vx = -0.9 if tipo == "e" else 0.0
        self.vivo = True
        self.fase = fase
        self.muerto_t = 0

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
        self.jaulas = [[x, y, False] for x, y in nivel.jaulas]
        self.enemigos = [Enemigo(t, x, y, i * 0.9) for i, (t, x, y) in enumerate(nivel.enemigos)]
        self.resortes = [[c, r, 0] for c, r in nivel.resortes]
        self.controles = [[x, y, False] for x, y in nivel.controles]
        self.proyectiles, self.efectos = [], []
        self.gotas = set()
        self.cp = None
        self.cam = 0.0
        self.temblor = 0
        self.terminado = False
        self.fin_t = 0
        self.muertes = 0
        self.jefe = Jefe(jefe_tipo, ANCHO * 0.72, 14 * T) if jefe_tipo is not None else None
        self.luces_total = len(self.luces)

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
                if self.nivel.tile(c, r) == "#":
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
        pj = j.pj
        if self.modo == "galeria":
            j.hp, j.inv = 3, 0
        for nombre in ("inv", "cd", "bloqueo", "golpe", "caer_t"):
            if getattr(j, nombre) > 0:
                setattr(j, nombre, getattr(j, nombre) - 1)
        if self.fin_t > 0:                     # fin de nivel: se quedan quietos celebrando
            ent, nuevo = frozenset(), frozenset()
        eje = (1 if "der" in ent else 0) - (1 if "izq" in ent else 0)
        if self.auto and self.fin_t == 0:
            eje = 1
        correr = "correr" in ent
        j.coyote = 6 if j.suelo else max(0, j.coyote - 1)
        j.buf = 7 if "salto" in nuevo else max(0, j.buf - 1)

        # deslizamiento
        if j.desliz > 0:
            j.desliz -= 1
            j.vx *= 0.965
            if j.desliz == 0:
                self.levantar(j)
        elif "abajo" in nuevo and j.suelo and abs(j.vx) > 2.4:
            j.desliz = 26
            j.vx = j.dir * 7.2
            j.y += 14
            j.h = 20
            self.efecto("polvo", j.x + j.w / 2, j.y + j.h, -j.dir, -0.5, 18, "#e8dcc0", 6)
        # movimiento lateral
        vmax = (self.auto or (CORRER if correr else ANDAR)) * (1.0 if self.auto else pj["vel"])
        if j.planeo:
            vmax *= 1.12
        if j.desliz == 0:
            if eje != 0:
                j.dir = eje
                acel = ACEL_SUELO if j.suelo else ACEL_AIRE
                if j.bloqueo > 0:
                    acel *= 0.2
                objetivo = eje * vmax
                if j.vx < objetivo:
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
            if j.desliz > 0:
                j.desliz = 0
                self.levantar(j)
            j.vy = -SALTO * pj["salto"]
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
        if "salto" not in ent and j.vy < -4.2 and not j.resorte:
            j.vy = -4.2                         # soltar el salto = salto más corto
        # golpe en picado
        if "abajo" in nuevo and not j.suelo and not j.pic and j.pared == 0:
            j.pic, j.planeo = True, False
            j.vx = 0
        # gravedad y planeo
        j.planeo = False
        if j.pic:
            j.vy = 14.0
        elif not j.suelo and j.vy > 0 and "salto" in ent and j.pared == 0 and j.bloqueo == 0:
            j.planeo = True
            tope = PLANEO_V / pj["planeo"]
            j.vy = max(tope, j.vy - 1.2) if j.vy > tope else min(tope, j.vy + GRAV * 0.3)
        else:
            j.vy = min(CAIDA_MAX, j.vy + GRAV)
            if j.pared != 0 and j.vy > PARED_V:
                j.vy = PARED_V
        # puñetazo (pulsar) y puñetazo cargado (mantener y soltar)
        if "ataque" in nuevo and j.cd == 0 and not j.pic:
            self.golpear(j, 1)
            j.carga = 1
        elif "ataque" in ent and j.carga > 0:
            j.carga = min(70, j.carga + 1)
        if "ataque" not in ent and j.carga > 0:
            if j.carga >= 45 and not j.pic:
                self.golpear(j, 2)
            j.carga = 0
        if j.golpe > 0:
            self.golpe_activo(j)
        # mover y chocar
        suelo_antes = j.suelo
        self.mover_x(j, j.vx)
        self.mover_y(j)
        if j.suelo and not suelo_antes:
            j.resorte = False
            self.efecto("polvo", j.x + j.w / 2, j.y + j.h, 0.8, -0.3, 14, "#e8dcc0", 5)
            if j.pic:
                self.impacto(j)
        if j.suelo:
            j.pic = False
        j.pared = self.tocando_pared(j, eje)
        # adentro del escenario (2 jugadores) y fuera del mapa
        if self.modo in ("normal", "ritmo") and len(self.jugadores) > 1:
            j.x = max(self.cam + 2, min(self.cam + ANCHO - j.w - 2, j.x))
        if j.y > FILAS * T + 90 and self.modo != "galeria":
            self.caer(j)
        elif j.y > FILAS * T + 90:
            j.x, j.y = self.nivel.inicio
            j.vx = j.vy = 0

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
            and not any(self.nivel.tile(c, r) == "#" for c in range(int(j.x // T), int((j.x + j.w - 1) // T) + 1))

    def mover_x(self, j, dx):
        j.x += dx
        if dx == 0:
            return
        for r in range(int(j.y // T), int((j.y + j.h - 0.01) // T) + 1):
            for c in range(int(j.x // T), int((j.x + j.w - 0.01) // T) + 1):
                if self.nivel.tile(c, r) == "#":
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
                if t == "#" or (t == "=" and antes <= fila * T + 0.5 and j.caer_t == 0):
                    j.y = fila * T - j.h
                    j.vy = 0
                    j.suelo = True
                    return
        else:
            fila = int(j.y // T)
            for c in range(c0, c1 + 1):
                if self.nivel.tile(c, fila) == "#":
                    j.y = (fila + 1) * T
                    j.vy = 0
                    return

    def tocando_pared(self, j, eje):
        if j.suelo or eje == 0:
            return 0
        x = int((j.x + j.w + 1) // T) if eje > 0 else int((j.x - 2) // T)
        for dy in (6, j.h / 2, j.h - 6):
            if self.nivel.tile(x, int((j.y + dy) // T)) == "#":
                return eje
        return 0

    # ------------------------------------------------------------ ataques
    def golpear(self, j, tipo):
        j.golpe_tipo = tipo
        j.golpe = 12 if tipo == 1 else 20
        j.cd = 14 if tipo == 1 else 26
        j.golpeados = set()
        self.efecto("golpe", j.x + j.w / 2 + j.dir * 14, j.y + 14, j.dir, 0, 10, "#ffffff", 8)

    def golpe_activo(self, j):
        zona = j.rect_golpe()
        if zona is None:
            return
        dano = (1 if j.golpe_tipo == 1 else 2)
        for e in self.enemigos:
            if e.vivo and id(e) not in j.golpeados and choca(zona, e.rect()):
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
            if p.tipo in ("bola", "nieve", "pintura", "bellota") and choca(zona, p.rect()) and j.golpe_tipo == 2:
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
        for e in self.enemigos:
            if e.vivo and choca(zona, e.rect()):
                self.matar(e)
        for k, ja in enumerate(self.jaulas):
            if not ja[2] and choca(zona, (ja[0], ja[1], 28, 28)):
                self.romper_jaula(k)
        if self.jefe and self.jefe.vivo and choca(zona, self.jefe.rect()):
            self.jefe.herir(2, self)

    def matar(self, e):
        e.vivo = False
        e.muerto_t = 0
        self.efecto_chispas(e.x + e.w / 2, e.y + e.h / 2, "#ffe36e", 9)

    def romper_jaula(self, k):
        ja = self.jaulas[k]
        ja[2] = True
        self.gotas.add(k)
        self.efecto_chispas(ja[0] + 14, ja[1] + 14, "#7ad7ff", 14)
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
        if e.tipo == "e":
            e.x += e.vx
            frente = e.x + (e.w + 1 if e.vx > 0 else -1)
            c = int(frente // T)
            r = int((e.y + e.h - 1) // T)
            if self.nivel.tile(c, r) == "#" or self.nivel.tile(c, r + 1) not in ("#", "="):
                e.vx = -e.vx
                e.x += e.vx * 2
        else:
            e.x = e.x0 + math.sin(self.t * 0.025 + e.fase) * 62
            e.y = e.y0 + math.sin(self.t * 0.05 + e.fase) * 14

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
            elif self.nivel.tile(c, r) == "#" and p.y > 0:
                p.vida = 0
                self.efecto_chispas(p.x, p.y, "#ffffff", 4)
            elif p.y > ALTO + 40 or p.x < -40 or p.x > ANCHO + 40 and self.modo == "jefe":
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
                j.vy = -RESORTE_V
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
        for e in self.enemigos:
            if e.vivo and choca(r, e.rect()):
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

    def mover_efectos(self):
        for e in self.efectos:
            e[1] += e[3]
            e[2] += e[4]
            if e[0] == "chispa":
                e[4] += 0.12
            e[5] -= 1
        self.efectos = [e for e in self.efectos if e[5] > 0]


# ============================================================== DIBUJO
PAL_GALERIA = dict(suelo="#9b7653", suelo2="#7b5a3c", tapa="#c79a62", tapa2="#e3bd85")


class Vista:
    """Todo lo que se dibuja. Usa dos capas: 'fijo' (cielo, se pinta una vez) y 'din' (cada paso)."""

    def __init__(self, canvas):
        self.c = canvas
        self.cap_fijo = None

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

    def parallax(self, cap, cam, t, pulso=0.0):
        c = self.c
        sol = cap["brillo"]
        c.create_oval(ANCHO - 190, 40, ANCHO - 90, 140, fill=sol, outline="", stipple="gray50", tags="din")
        c.create_oval(ANCHO - 174, 56, ANCHO - 106, 124, fill=sol, outline="", tags="din")
        capas = ((0.10, 420, cap["lejos"], 300, 220), (0.25, 320, cap["medio"], 350, 190))
        for fac, per, col, y0, alto in capas:
            off = (cam * fac) % per
            for k in range(-1, ANCHO // per + 3):
                x = k * per - off
                c.create_oval(x - 40, y0 - pulso * 6, x + per + 40, y0 + alto, fill=col, outline="", tags="din")
        per, off = 280, (cam * 0.45) % 280
        for k in range(-1, ANCHO // per + 3):
            x = k * per - off
            idx = int(round((cam * 0.45 + x + off) / per))
            h = 30 + (idx * 37) % 50
            self.decor(cap["id"], x + 60, 420, h, cap, idx)
        # pinceladas de nubes
        off = (cam * 0.06 + t * 0.15) % 600
        for k in range(-1, 3):
            x = k * 600 - off + 120
            c.create_oval(x, 70 + (k % 2) * 40, x + 200, 110 + (k % 2) * 40, fill=cap["brillo"], outline="",
                          stipple="gray25", tags="din")

    def decor(self, cid, x, base, h, cap, idx):
        c = self.c
        col = cap["cerca"]
        if cid == "bosque":
            c.create_rectangle(x - 6, base - h - 40, x + 6, base + 120, fill=mezcla_oscuro(col), outline="", tags="din")
            c.create_oval(x - 40, base - h - 90, x + 40, base - h, fill=col, outline="", tags="din")
        elif cid == "desierto":
            c.create_rectangle(x - 7, base - h - 20, x + 7, base + 120, fill=col, outline="", tags="din")
            c.create_rectangle(x - 22, base - h, x - 14, base - h + 34, fill=col, outline="", tags="din")
            c.create_rectangle(x - 22, base - h + 26, x - 5, base - h + 34, fill=col, outline="", tags="din")
        elif cid == "cumbres":
            c.create_polygon(x - 70, base + 120, x, base - h - 70, x + 70, base + 120, fill=col, outline="", tags="din")
            c.create_polygon(x - 18, base - h - 18, x, base - h - 70, x + 18, base - h - 18, x + 6, base - h - 26,
                             x - 6, base - h - 20, fill="#ffffff", outline="", tags="din")
        else:
            cols = ("#ff7eb6", "#ffd34d", "#4fd1c5", "#8ab4ff")
            c.create_rectangle(x - 12, base - h - 60, x + 12, base + 120, fill=col, outline="", tags="din")
            c.create_polygon(x - 12, base - h - 60, x, base - h - 92, x + 12, base - h - 60,
                             fill=cols[idx % 4], outline="", tags="din")

    # ------------------------------------------------------------ mapa
    def tiles(self, nivel, cap, cam, pulso=0.0):
        c = self.c
        c0, c1 = int(cam // T) - 1, int((cam + ANCHO) // T) + 1
        col_arriba = mezclar(cap["tapa"], "#ffffff", pulso * 0.5) if pulso > 0 else cap["tapa"]
        for (a, b, r, arriba) in nivel.runs():
            if b < c0 or a > c1:
                continue
            x0, x1, y0 = a * T - cam, (b + 1) * T - cam, r * T
            if arriba:
                c.create_rectangle(x0, y0, x1, y0 + T, fill=cap["suelo"], outline="", tags="din")
                c.create_rectangle(x0, y0, x1, y0 + 9, fill=col_arriba, outline="", tags="din")
                c.create_rectangle(x0, y0 + 9, x1, y0 + 12, fill=cap["tapa2"], outline="", tags="din")
                for cc in range(max(a, c0), min(b, c1) + 1):
                    if (cc * 7 + r * 13) % 3 == 0:
                        px = cc * T - cam + 8 + (cc * 11) % 14
                        c.create_oval(px, y0 + 17, px + 7, y0 + 23, fill=cap["suelo2"], outline="", tags="din")
            else:
                c.create_rectangle(x0, y0, x1, y0 + T, fill=cap["suelo2"], outline="", tags="din")
                for cc in range(max(a, c0), min(b, c1) + 1):
                    if (cc * 5 + r * 17) % 4 == 0:
                        px = cc * T - cam + 6 + (cc * 13) % 14
                        c.create_oval(px, y0 + 8, px + 9, y0 + 15, fill=cap["suelo"], outline="", tags="din")
        for r in range(nivel.h):
            for cc in range(max(0, c0), min(nivel.w - 1, c1) + 1):
                t = nivel.celdas[r][cc]
                if t == "=":
                    x, y = cc * T - cam, r * T
                    c.create_rectangle(x, y, x + T, y + 11, fill=cap["tapa"], outline=cap["suelo2"], tags="din")
                    c.create_rectangle(x + 2, y + 2, x + T - 2, y + 5, fill=cap["tapa2"], outline="", tags="din")
                elif t == "^":
                    x, y = cc * T - cam, r * T
                    c.create_polygon(x + 2, y + T, x + 10, y + 12, x + 16, y + T, x + 22, y + 12, x + 30, y + T,
                                     fill="#eceaf2", outline="#6a6580", tags="din")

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
            h = 6 if rs[2] > 0 else 14
            c.create_rectangle(x + 8, y + 32 - h - 6, x + 24, y + 32, fill="#d8d4e4", outline="#6a6580", tags="din")
            c.create_rectangle(x + 3, y + 32 - h - 12, x + 29, y + 32 - h - 5, fill="#ff7a59", outline="#a8402a",
                               tags="din")
        for k, ja in enumerate(m.jaulas):
            x = ja[0] - cam
            if ja[2] or not -40 < x < ANCHO + 40:
                continue
            self.gotita(x + 14, ja[1] + 16, 9, t + k * 7)
            c.create_rectangle(x - 1, ja[1] - 1, x + 29, ja[1] + 29, fill="", outline="#7b6a58", width=2, tags="din")
            for i in (7, 14, 21):
                c.create_line(x + i, ja[1], x + i, ja[1] + 28, fill="#7b6a58", width=2, tags="din")
        for e in m.enemigos:
            self.enemigo(e, cam, t)

    def enemigo(self, e, cam, t):
        c = self.c
        x, y = e.x - cam, e.y
        if not -40 < x < ANCHO + 40:
            return
        if not e.vivo:
            k = e.muerto_t / 20.0
            c.create_oval(x - 6 * k, y - 6 * k, x + e.w + 6 * k, y + e.h + 6 * k, fill="", outline="#ffe36e",
                          width=3, tags="din")
            return
        if e.tipo == "e":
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
        else:
            ala = math.sin(t * 0.4) * 8
            c.create_oval(x - 10, y - 4 - ala, x + 6, y + 8, fill="#ffd1e8", outline="#c0508a", tags="din")
            c.create_oval(x + e.w - 6, y - 4 - ala, x + e.w + 10, y + 8, fill="#ffd1e8", outline="#c0508a", tags="din")
            c.create_oval(x, y, x + e.w, y + e.h, fill="#ff6fa8", outline="#a02a68", width=2, tags="din")
            for dx in (6, 15):
                c.create_oval(x + dx, y + 5, x + dx + 6, y + 12, fill=BLANCO, outline="", tags="din")
                c.create_oval(x + dx + 2, y + 7, x + dx + 4, y + 11, fill=NEGRO, outline="", tags="din")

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

    def dibuja_pj(self, pj, cx, pies, dir, j=None, t=0, escala=1.0):
        """Dibuja un personaje con los pies en (cx, pies). j=None para las pantallas de menú."""
        c = self.c
        s = escala
        vx = j.vx if j else 0
        aire = bool(j) and not j.suelo
        deslizando = bool(j) and j.desliz > 0
        corre = bool(j) and j.suelo and abs(vx) > 0.8
        paso = math.sin(t * 0.45) * 5 * s if corre else 0
        alt = 20 if deslizando else 32
        top = pies - alt * s
        cuerpo, barriga, bufanda = pj["cuerpo"], pj["barriga"], pj["bufanda"]
        # bufanda (cola que ondea)
        ond = math.sin(t * 0.3) * 3 * s
        largo = (12 + min(abs(vx), 6) * 2.4) * s
        by = top + 12 * s
        c.create_polygon(cx - dir * 6 * s, by, cx - dir * (6 * s + largo), by - 6 * s + ond, cx - dir * (6 * s + largo * 1.1),
                         by + 3 * s + ond, cx - dir * 4 * s, by + 8 * s, fill=bufanda, outline="", tags="din")
        # pies
        if not deslizando:
            for k, off in enumerate((-6, 6)):
                dy = paso * (1 if k == 0 else -1) * 0.5 if not aire else (-3 if k == 0 else 1) * s
                c.create_oval(cx + off * s - 5 * s, pies - 6 * s + dy, cx + off * s + 6 * s, pies + 1 * s + dy,
                              fill=NEGRO, outline="", tags="din")
        # orejas, antena, hojas, bultos (según la forma)
        f = pj["forma"]
        if f == "gato":
            for sg in (-1, 1):
                c.create_polygon(cx + sg * 3 * s, top + 4 * s, cx + sg * 12 * s, top - 7 * s, cx + sg * 13 * s, top + 8 * s,
                                 fill=cuerpo, outline=NEGRO, tags="din")
        elif f == "robot":
            c.create_line(cx, top + 2 * s, cx, top - 8 * s, fill=NEGRO, width=2, tags="din")
            c.create_oval(cx - 3 * s, top - 12 * s, cx + 3 * s, top - 6 * s, fill=bufanda, outline=NEGRO, tags="din")
        elif f == "nube":
            for dx in (-8, 0, 8):
                c.create_oval(cx + (dx - 6) * s, top - 4 * s, cx + (dx + 6) * s, top + 8 * s, fill=cuerpo, outline="",
                              tags="din")
        elif f == "fresa":
            for sg in (-1, 0, 1):
                c.create_polygon(cx, top + 2 * s, cx + sg * 10 * s, top - 7 * s, cx + sg * 4 * s + 3 * s, top + 2 * s,
                                 fill="#62b857", outline="#2d6a2a", tags="din")
        # cuerpo
        ancho = 14 * s if not deslizando else 17 * s
        c.create_oval(cx - ancho, top + 3 * s, cx + ancho, pies - 3 * s, fill=cuerpo, outline=NEGRO, width=2, tags="din")
        c.create_oval(cx - ancho * 0.6, top + (alt * 0.45) * s * 0.9, cx + ancho * 0.6, pies - 4 * s, fill=barriga,
                      outline="", tags="din")
        if f == "fresa":
            for dx, dy in ((-6, 14), (4, 12), (7, 20), (-3, 22)):
                c.create_oval(cx + dx * s, top + dy * s, cx + dx * s + 2 * s, top + dy * s + 3 * s, fill="#7a1f2e",
                              outline="", tags="din")
        # ojos
        ey = top + (9 if not deslizando else 6) * s
        for sg in (-1, 1):
            ex = cx + sg * 5 * s + dir * 2 * s
            c.create_oval(ex - 4 * s, ey - 4 * s, ex + 4 * s, ey + 5 * s, fill=BLANCO, outline=NEGRO, tags="din")
            c.create_oval(ex + dir * 1 * s - 1.5 * s, ey - 1 * s, ex + dir * 1 * s + 1.5 * s, ey + 3 * s, fill=NEGRO,
                          outline="", tags="din")
        if not j:
            return
        # sombrilla para planear
        if j.planeo:
            c.create_arc(cx - 22, top - 26, cx + 22, top + 4, start=0, extent=180, fill=bufanda, outline=NEGRO,
                         width=2, style="chord", tags="din")
            c.create_line(cx, top - 10, cx, top + 6, fill=NEGRO, width=2, tags="din")
        # estela del golpe en picado
        if j.pic:
            for k in (-8, 0, 8):
                c.create_line(cx + k, top - 24, cx + k, top - 4, fill="#ffffff", width=3, tags="din")
        # puñetazo
        zona = j.rect_golpe()
        if zona:
            total = 12 if j.golpe_tipo == 1 else 20
            prog = min(1.0, (total - j.golpe) / 5.0) if j.golpe > total / 2 else j.golpe / (total / 2.0)
            alc = zona[2] * max(0.25, prog)
            fx = cx + dir * (10 + alc)
            fy = top + 15 * s
            c.create_line(cx + dir * 8, fy, fx, fy, fill=cuerpo, width=6, tags="din")
            r = 8 if j.golpe_tipo == 1 else 13
            if j.golpe_tipo == 2:
                c.create_oval(fx - r - 7, fy - r - 7, fx + r + 7, fy + r + 7, fill="#fff3a0", outline="",
                              stipple="gray50", tags="din")
            c.create_oval(fx - r, fy - r, fx + r, fy + r, fill=cuerpo, outline=NEGRO, width=2, tags="din")
        if j.carga > 14:
            k = min(1.0, (j.carga - 14) / 31.0)
            col = "#ffe36e" if j.carga >= 45 else "#ffffff"
            r = 18 + k * 8 + math.sin(t * 0.6) * 2
            c.create_oval(cx - r, top + 16 - r, cx + r, top + 16 + r, fill="", outline=col, width=2, tags="din")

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
            self.texto(ANCHO / 2 - 20, 46, f"{len(m.gotas)}/3", 12, "#8be0ff", "w")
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
        self.fondo(cap["cielo"], cap["id"])
        cam = m.cam
        if m.temblor > 0:
            cam += math.sin(m.t * 3.1) * min(5, m.temblor * 0.6)
        pulso = 0.0
        if m.modo == "ritmo":
            beat = (m.t * cap["bpm"] / 3600.0) % 1.0
            pulso = max(0.0, 1.0 - beat * 3.0)
        self.parallax(cap, cam, m.t, pulso)
        self.tiles(m.nivel, cap, cam, pulso)
        self.objetos(m, cap, cam)
        if m.jefe:
            self.jefe(m.jefe, m.t, cam)
        self.proyectiles(m, cam)
        for j in m.jugadores:
            self.personaje(j, cam, m.t)
        self.efectos(m, cam)
        self.hud(m, titulo)
        if m.modo == "ritmo":
            r = 5 + pulso * 7
            c.create_oval(ANCHO / 2 - r, 66 - r, ANCHO / 2 + r, 66 + r, fill="#ff7eb6", outline=BLANCO, tags="din")
        fin = m.nivel.fin
        if fin:
            self.portal(fin[0] + 16 - cam, fin[1] + 40, m.t)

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
        self.mandos = [MandoTeclado(self.teclado, TECLAS_J1), MandoTeclado(self.teclado, TECLAS_J2)]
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

    def pulsa(self, *teclas):
        return self.teclado.toma(*teclas)

    def mover_menu(self, n):
        if self.pulsa("up", "w"):
            self.sel = (self.sel - 1) % n
        if self.pulsa("down", "s"):
            self.sel = (self.sel + 1) % n
        return self.pulsa("return", "x", "space", "z")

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
        items = ["Jugar", "Jugar con un amigo", "Elegir personaje", "Salir"]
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
        v.texto(ANCHO / 2, ALTO - 24, f"Hola, {self.usuario}   ·   ↑↓ elegir   ·   X o Enter aceptar", 12,
                "#e8e4f5", negrita=False)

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
        elif self.pulsa("return", "x", "space", "z"):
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
            j = Jugador(0, pj, 0, 0)
            j.suelo, j.vx = True, 0
            v.dibuja_pj(pj, x0 + 84, 230 + math.sin(self.t * 0.1 + i) * (3 if sel else 0), 1, j, self.t, 2.2)
            v.texto(x0 + 84, 268, pj["nombre"], 17, NEGRO, sombra=False)
            v.texto(x0 + 84, 292, pj["desc"], 10, "#4a3a70", sombra=False, negrita=False)
            for k, (nom, val) in enumerate((("Velocidad", pj["vel"]), ("Salto", pj["salto"]),
                                            ("Planeo", pj["planeo"]), ("Fuerza", pj["fuerza"]))):
                y = 330 + k * 34
                v.texto(x0 + 12, y, nom, 10, "#4a3a70", "w", sombra=False)
                c.create_rectangle(x0 + 12, y + 10, x0 + 156, y + 18, fill="#bdb0d6", outline="", tags="din")
                ancho = 144 * max(0.1, min(1.0, (val - 0.6) / 1.1))
                c.create_rectangle(x0 + 12, y + 10, x0 + 12 + ancho, y + 18, fill=pj["bufanda"], outline="", tags="din")
        v.texto(ANCHO / 2, ALTO - 30, "← →  elegir   ·   X o Enter aceptar   ·   Esc volver", 12, "#f5f0ff", negrita=False)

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
        self.abrir_iris((cx - self.mundo.cam - 44, 150, cx - self.mundo.cam + 44, 280), self.cuadro[0])

    def cuadro_cerca(self):
        m = self.mundo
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
        if self.pulsa("t") or (armario and self.pulsa("x", "f")):
            self.abrir_personajes(0, "galeria")
            return
        if self.cuadro_ahora and (self.pulsa("x") or (self.dos and self.pulsa("f"))):
            self.entrar_cuadro(*self.cuadro_ahora)
        if self.estado == "galeria":
            self.dib_galeria()

    def entrar_cuadro(self, cap_i, k):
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
        v.tiles(m.nivel, dict(PAL_GALERIA), cam)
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
        v.texto(ANCHO - 18, 22, f"Gotitas {total_gotitas(self.datos)}/{len(CAPITULOS) * 12}", 15, "#8be0ff", "e")
        v.texto(ANCHO - 18, 46, f"Luces {total_luces(self.datos)}", 15, "#ffe36e", "e")
        pista = "← → andar   ·   X entrar en un cuadro   ·   T cambiar de personaje   ·   Esc título"
        v.texto(ANCHO / 2, ALTO - 14, pista, 11, "#f5f0ff", negrita=False)
        if self.cuadro_ahora:
            cap_i, k = self.cuadro_ahora
            ab = cuadro_abierto(self.datos, cap_i, k)
            v.texto(ANCHO / 2, 100, "X: entrar" if ab else "Cerrado: " + motivo_cerrado(self.datos, cap_i, k), 18,
                    "#ffe36e" if ab else "#ff9a9a")
        if self.aviso:
            v.texto(ANCHO / 2, 140, self.aviso[0], 20, "#ff9a9a")

    def nombre_cuadro(self, cap_i, k):
        cap = CAPITULOS[cap_i]
        return cap["niveles"][k] if k < 3 else ("Jefe: " + cap["jefe"] if k == 3 else cap["ritmo"])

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
        if k < 4:
            for i in range(3):
                libre = i in d["gotitas"] or (k == 3 and d["hecho"])
                v.gotita(sx - 24 + i * 24, 330, 6, 0, "#58c8f5" if libre else "#6a5a90")

    # ------------------------------------------------------------ jugar un nivel
    def iniciar_nivel(self, cap_i, k):
        self.cap_i, self.k = cap_i, k
        cap = CAPITULOS[cap_i]
        if k < 3:
            self.mundo = Mundo(nivel_normal(cap_i, k), self.pjs(), "normal", semilla=cap["semillas"][k])
        elif k == 3:
            self.mundo = Mundo(nivel_arena(), self.pjs(), "jefe", semilla=cap["semillas"][0], jefe_tipo=cap_i)
        else:
            vel = 128.0 * cap["bpm"] / 3600.0
            self.mundo = Mundo(nivel_ritmo(cap_i), self.pjs(), "ritmo", semilla=cap["semillas"][1], auto=vel)
        self.mundo.cam = 0.0
        self.estado = "nivel"
        self.sel = 0
        self.abrir_iris((ANCHO / 2 - 4, ALTO / 2 - 3, ANCHO / 2 + 4, ALTO / 2 + 3), cap_i)

    def paso_nivel(self):
        m = self.mundo
        if self.pulsa("escape", "p"):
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
        if self.pulsa("escape", "p"):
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
        d["gotitas"] = sorted(set(d["gotitas"]) | {g for g in m.gotas if g < 3})
        d["mejor"] = m.t if d["mejor"] is None else min(d["mejor"], m.t)
        d["muertes"] = m.muertes
        self.guardar()
        frac = luces / m.luces_total if m.luces_total else 1.0
        if self.k == 3:
            estrellas = 3 if m.muertes == 0 else (2 if m.muertes <= 2 else 1)
        else:
            estrellas = 1 + (frac >= 0.6) + (frac >= 0.9 and (self.k == 4 or len(m.gotas) == 3))
        self.resultado = dict(luces=luces, total=m.luces_total, gotas=len(m.gotas), tiempo=m.t,
                              estrellas=estrellas, muertes=m.muertes)
        self.estado, self.t_res = "resultado", 0

    def paso_resultado(self):
        self.t_res += 1
        if self.t_res > 30 and self.pulsa("return", "x", "space", "z"):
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
            v.texto(ANCHO / 2, 322, f"Gotitas: {r['gotas']} / 3", 17, "#2c86b8", sombra=False)
        elif self.k == 3:
            v.texto(ANCHO / 2, 322, "Gotitas liberadas: 3 / 3", 17, "#2c86b8", sombra=False)
        v.texto(ANCHO / 2, 354, f"Tiempo: {tiempo_texto(r['tiempo'])}   ·   Caídas: {r['muertes']}", 14, NEGRO,
                sombra=False, negrita=False)
        v.texto(ANCHO / 2, 410, "X: volver a la galería   ·   R: repetir", 13, "#4a3a70", sombra=False, negrita=False)


# ============================================================== PRINCIPAL
def main():
    juego = Juego(leer_usuario())
    juego.root.mainloop()


if __name__ == "__main__":
    main()
