# -*- coding: utf-8 -*-
"""
BILLAR  -  bola 8 (lisas contra rayadas)
========================================
Tres modos: 1 jugador contra el bot (3 niveles), 2 jugadores en el mismo ordenador y el
MODO HISTORIA: 12 retos con una pequeña trama (desafíos de puntería y duelos contra el bot).

Se abre con:   python3 billar.py --usuario NOMBRE
Tu progreso se guarda en  partidas/NOMBRE.json  (al acabar cada partida y al cerrar).

Controles
    Ratón            apuntar (y colocar la blanca cuando toca)
    Clic mantenido   dar fuerza; al soltar, tiras (clic derecho: cancelar)
    Espacio          lo mismo que el clic mantenido
    Flechas < >      afinar la puntería (con Mayús, más fino todavía)
    G                enseñar / esconder la línea guía
    Esc              volver atrás (al menú, o al mapa de la historia)

Reglas (simplificadas)
    - Sacas con la blanca detrás de la línea. La primera bola que metas te da lisas o rayadas.
    - Si metes una bola tuya, sigues tirando. Si no, pasa el turno.
    - Falta: no tocar bola, tocar primero una que no es tuya o meter la blanca.
      El rival coloca la blanca donde quiera.
    - Cuando has metido todas las tuyas, vas a por la 8. Si la metes antes de tiempo, pierdes.

Modo historia
    - Cada reto tiene un objetivo y un número de tiros. Meter la blanca cuesta un tiro extra.
    - Hasta 3 estrellas según los tiros que gastes. Cada reto se desbloquea al superar el anterior.
    - Algunos retos son duelos completos contra el bot.

Online (red local)
    - Botón «Online (O)» del menú: dos ordenadores del mismo wifi. Necesita red.py (junto a Juegos.py).
    - El que crea la partida elige quién saca, el tiempo por turno y si hay línea guía.
    - Cada uno tira en su turno. El que tira manda el tiro y, al pararse las bolas, cómo ha quedado
      la mesa: el otro lo copia tal cual, así las dos mesas siempre están iguales.
    - Al acabar: revancha (saca el otro) o salir. Salir a mitad de partida = abandonar (y perder).

Skins
    - Tacos, mesas y bolas. Se desbloquean con estrellas de la historia y victorias contra el bot.
    - Las bolas ruedan de verdad (el número y la franja giran) y, al pararse, se enderezan
      para que siempre se vea el número.
"""

import json
import math
import os
import random
import sys
import time
import tkinter as tk

try:
    import red                  # red.py (junto a Juegos.py): lo usa el modo online en red local
except ImportError:
    red = None

# ============================================================== CONSTANTES
ANCHO, ALTO = 960, 680
FPS = 60
FUENTE = "Helvetica"

# la mesa (la tela verde) y las bolas
X0, Y0, X1, Y1 = 80, 140, 880, 540
CX, CY = (X0 + X1) / 2, (Y0 + Y1) / 2
R = 12                          # radio de las bolas
X_SALIDA = X0 + 200             # línea de saque: la blanca sale por detrás
X_PIE = X0 + 560                # donde va la punta del triángulo
# bolsillos: (x, y, radio de captura, radio de la "boca"); están un poco fuera de la tela.
# Dentro de la boca, una bola que va hacia el bolsillo no rebota en la banda: entra.
BOLSILLOS = [(X0 - 6, Y0 - 6, 27, 38), (X1 + 6, Y0 - 6, 27, 38),
             (X0 - 6, Y1 + 6, 27, 38), (X1 + 6, Y1 + 6, 27, 38),
             (CX, Y0 - 8, 26, 33), (CX, Y1 + 8, 26, 33)]

# física (las velocidades son píxeles por paso de 1/60 s)
SUBPASOS = 6                    # cada paso se calcula en trozos pequeños
VMAX = 22.0                     # velocidad con fuerza al 100 %
FRICCION = 0.045                # lo que frena la tela en cada paso
ROZAMIENTO = 0.9985             # y un poco más de freno proporcional
PARO = 0.06                     # por debajo de esto, la bola se para
E_BOLA = 0.95                   # rebote entre bolas
E_BANDA = 0.78                  # rebote contra la banda
A_FRENADO = 0.065               # frenado medio (lo usa el bot para calcular la fuerza)

# colores
FONDO = "#10261a"
MADERA, MADERA_BORDE = "#6b3f1d", "#3f2410"
CAUCHO, PANO = "#0c6a37", "#17894a"
ORO = "#ffd23f"
PANEL = "#1d2a24"
APAGADO = "#46544c"
PANTALLAS = ("menu", "mapa", "intro", "skins", "online_reglas", "online_espera", "fin")  # solo botones
JUGANDO = ("colocando", "apuntando", "rodando")        # estados con la partida en marcha


# ============================================================== DATOS
NIVELES = ["Fácil", "Normal", "Difícil"]
CLAVES_NIVEL = ["facil", "normal", "dificil"]
ERROR_ANGULO = [0.055, 0.022, 0.007]    # cuánto falla el bot al apuntar (radianes)
ERROR_FUERZA = [0.14, 0.07, 0.03]       # y al dar la fuerza (proporción)

COLORES_BOLA = {1: "#f2c230", 2: "#2457c5", 3: "#d63a2f", 4: "#6b2fa0",
                5: "#ee7b1c", 6: "#1f8f4e", 7: "#8a1f2b", 8: "#151515"}
# online: lo que puede elegir el anfitrión
OPC_SACA = ["Yo", "Mi rival", "Al azar"]
TIEMPOS_TURNO = [0, 30, 60]             # segundos por turno (0 = sin límite)
ESPERA_ESTADO = 180                     # pasos que se espera, como mucho, el estado final del rival

LISAS, RAYADAS = "lisas", "rayadas"
NOMBRE_GRUPO = {LISAS: "lisas (1-7)", RAYADAS: "rayadas (9-15)"}

# Modo historia. Cada reto es un desafío ("meter": bolas colocadas a mano y tiros contados) o un
# duelo contra el bot. Las posiciones son fracciones de la mesa: (0, 0) = esquina de arriba a la
# izquierda y (1, 1) = abajo a la derecha. Bolsillos: 0 y 1 = esquinas de arriba (izquierda, derecha),
# 2 y 3 = esquinas de abajo, 4 = medio de arriba, 5 = medio de abajo.
# "par" = tiros para las 3 estrellas; con 1 tiro más, 2 estrellas; hasta "tiros", 1 estrella.
RETOS = [
    {"titulo": "Primer tiro", "tipo": "meter",
     "historia": "Eres el nuevo aprendiz del club «El Taco Dorado». La maestra Tiza te da un taco "
                 "y una bola: «Empieza por lo fácil: mete la bola en un bolsillo».",
     "bolas": [(1, 0.85, 0.30)], "blanca": (0.62, 0.50), "meter": [1], "par": 1, "tiros": 3},
    {"titulo": "Dos por uno", "tipo": "meter",
     "historia": "«Dos bolas y pocos tiros. Piensa cuál te conviene golpear primero», dice Tiza.",
     "bolas": [(1, 0.80, 0.28), (2, 0.80, 0.72)], "blanca": (0.60, 0.50), "meter": [1, 2],
     "par": 3, "tiros": 5},
    {"titulo": "Bolsillo del medio", "tipo": "meter",
     "historia": "«Los bolsillos del medio son más estrechos. Apunta bien y ojo: solo vale el bolsillo marcado».",
     "bolas": [(3, 0.47, 0.28)], "blanca": (0.30, 0.62), "meter": [3], "bolsillos": {3: 4},
     "par": 2, "tiros": 4},
    {"titulo": "Esquina marcada", "tipo": "meter",
     "historia": "«Ahora, una esquina concreta. La bola sale en línea recta desde donde la golpeas: "
                 "imagina el camino».",
     "bolas": [(4, 0.84, 0.66)], "blanca": (0.62, 0.40), "meter": [4], "bolsillos": {4: 3},
     "par": 2, "tiros": 4},
    {"titulo": "Bola tapada", "tipo": "meter",
     "historia": "«A veces el camino directo está tapado. No pasa nada: busca otro bolsillo».",
     "bolas": [(5, 0.70, 0.55), (6, 0.82, 0.72)], "blanca": (0.42, 0.50), "meter": [5],
     "par": 2, "tiros": 4},
    {"titulo": "Torneo del barrio", "tipo": "duelo", "nivel": 0,
     "historia": "Hoy es el torneo del barrio y tu primer rival es el Bot en nivel Fácil. "
                 "¡Demuestra lo que has aprendido!"},
    {"titulo": "Trío", "tipo": "meter",
     "historia": "«Tres bolas y pocos tiros. Planifica en qué orden las metes y dónde se queda la blanca».",
     "bolas": [(1, 0.45, 0.25), (2, 0.60, 0.50), (3, 0.45, 0.78)], "blanca": (0.20, 0.50),
     "meter": [1, 2, 3], "par": 4, "tiros": 6},
    {"titulo": "Cuidado con la 8", "tipo": "meter",
     "historia": "«La bola 8 es peligrosa: si la metes, pierdes el reto. Rodéala con cuidado».",
     "bolas": [(1, 0.50, 0.30), (2, 0.65, 0.62), (3, 0.75, 0.30), (8, 0.58, 0.46)],
     "blanca": (0.20, 0.55), "meter": [1, 2, 3], "prohibidas": [8], "par": 5, "tiros": 8},
    {"titulo": "Tres esquinas", "tipo": "meter",
     "historia": "«Cada bola tiene su esquina. Precisión de relojero, aprendiz».",
     "bolas": [(1, 0.14, 0.24), (2, 0.86, 0.24), (3, 0.86, 0.76)], "blanca": (0.50, 0.50),
     "meter": [1, 2, 3], "bolsillos": {1: 0, 2: 1, 3: 3}, "par": 5, "tiros": 9},
    {"titulo": "Duelo en el club", "tipo": "duelo", "nivel": 1,
     "historia": "Los socios del club te retan a un duelo contra el Bot en nivel Normal. "
                 "Si ganas, serás finalista del torneo."},
    {"titulo": "Limpieza total", "tipo": "meter",
     "historia": "«Mesa llena y tiros contados: limpia la mesa como un auténtico profesional».",
     "bolas": [(1, 0.28, 0.22), (2, 0.40, 0.76), (3, 0.58, 0.30), (4, 0.66, 0.68), (5, 0.84, 0.40)],
     "blanca": (0.15, 0.50), "meter": [1, 2, 3, 4, 5], "par": 6, "tiros": 10},
    {"titulo": "El Gran Maestro", "tipo": "duelo", "nivel": 2,
     "historia": "El Gran Maestro baja de su trono para la partida final contra el Bot en nivel "
                 "Difícil. ¡Sin miedo!"},
]

# Skins. "req" = lo que hace falta para desbloquearla: None (gratis), ("estrellas", n) de la
# historia o ("victorias", n) contra el bot (los duelos de la historia también cuentan).
TACOS = [
    {"id": "clasico", "nombre": "Clásico", "req": None, "cuerpo": "#d9a65a", "borde": "#8a5a24",
     "mango": "#3a2417", "mango_borde": "#2a190f", "anillo": None, "rayas": None, "punta": "#74c0e8"},
    {"id": "ebano", "nombre": "Ébano y oro", "req": ("estrellas", 3), "cuerpo": "#2e2e2e",
     "borde": "#0d0d0d", "mango": "#141414", "mango_borde": "#000000", "anillo": "#ffd23f",
     "rayas": None, "punta": "#ffd23f"},
    {"id": "caramelo", "nombre": "Caramelo", "req": ("estrellas", 8), "cuerpo": "#fafafa",
     "borde": "#b23030", "mango": "#d32f2f", "mango_borde": "#7f1515", "anillo": None,
     "rayas": "#e53935", "punta": "#7fd3ff"},
    {"id": "neon", "nombre": "Neón", "req": ("victorias", 2), "cuerpo": "#1de9b6", "borde": "#00796b",
     "mango": "#d500f9", "mango_borde": "#6a0080", "anillo": "#ffffff", "rayas": None, "punta": "#ffffff"},
    {"id": "fuego", "nombre": "Fuego", "req": ("estrellas", 16), "cuerpo": "#ff9800", "borde": "#bf360c",
     "mango": "#c62828", "mango_borde": "#6d0000", "anillo": "#ffeb3b", "rayas": "#ff5722",
     "punta": "#ffeb3b"},
    {"id": "oro", "nombre": "Leyenda dorada", "req": ("estrellas", 30), "cuerpo": "#ffd54f",
     "borde": "#a07a00", "mango": "#ffb300", "mango_borde": "#7a5900", "anillo": "#ffffff",
     "rayas": None, "punta": "#ffffff"},
]

MESAS = [
    {"id": "clasica", "nombre": "Verde clásica", "req": None, "fondo": FONDO, "madera": MADERA,
     "madera_borde": MADERA_BORDE, "caucho": CAUCHO, "caucho_borde": "#084a26", "pano": PANO,
     "pano_borde": "#0f6b38", "linea": "#2aa361", "diamante": "#e8d9b0",
     "boton": "#14442b", "boton_on": "#1f6d41"},
    {"id": "azul", "nombre": "Azul de torneo", "req": ("estrellas", 2), "fondo": "#0c1a2b",
     "madera": "#3a3f4b", "madera_borde": "#1d2028", "caucho": "#174f8c", "caucho_borde": "#0f3a69",
     "pano": "#2266b0", "pano_borde": "#174f8c", "linea": "#4a8bd0", "diamante": "#dfe6ee",
     "boton": "#143a66", "boton_on": "#1f5590"},
    {"id": "casino", "nombre": "Casino", "req": ("estrellas", 6), "fondo": "#1e0c0c", "madera": "#4a2a17",
     "madera_borde": "#24130a", "caucho": "#7e1c22", "caucho_borde": "#5a1015", "pano": "#a82a31",
     "pano_borde": "#7e1c22", "linea": "#c9545a", "diamante": "#f1d27a",
     "boton": "#5e1a1f", "boton_on": "#82262d"},
    {"id": "noche", "nombre": "Noche", "req": ("victorias", 1), "fondo": "#120c1c", "madera": "#23202b",
     "madera_borde": "#0f0d14", "caucho": "#44226c", "caucho_borde": "#2e1650", "pano": "#5e3196",
     "pano_borde": "#44226c", "linea": "#8457bf", "diamante": "#c9a7ff",
     "boton": "#3a1d5e", "boton_on": "#522a84"},
    {"id": "hielo", "nombre": "Hielo", "req": ("estrellas", 20), "fondo": "#0f2330", "madera": "#dfe9ef",
     "madera_borde": "#9fb3c0", "caucho": "#2b7fa4", "caucho_borde": "#1f6284", "pano": "#3b9bc7",
     "pano_borde": "#2b7fa4", "linea": "#7cc3e3", "diamante": "#2b6e8f",
     "boton": "#1f5f80", "boton_on": "#2b7fa4"},
    {"id": "volcan", "nombre": "Volcán", "req": ("estrellas", 33), "fondo": "#0b0606", "madera": "#1d1414",
     "madera_borde": "#ff5a1f", "caucho": "#3a1610", "caucho_borde": "#24100b", "pano": "#54221a",
     "pano_borde": "#3a1610", "linea": "#ff7a3d", "diamante": "#ff9a3d",
     "boton": "#4a1d15", "boton_on": "#6e2a1d"},
]

BOLAS = [
    {"id": "clasicas", "nombre": "Clásicas", "req": None, "colores": COLORES_BOLA,
     "blanca": "#f6f6ef", "circulo": "#fdfdf8", "texto": "#111111", "punto": None},
    {"id": "pastel", "nombre": "Pastel", "req": ("estrellas", 4),
     "colores": {1: "#ffe08a", 2: "#8fb9ff", 3: "#ff9e9e", 4: "#c3a0ff", 5: "#ffc58f", 6: "#93e3b3",
                 7: "#e894ad", 8: "#3a3a4a"},
     "blanca": "#fffaf3", "circulo": "#ffffff", "texto": "#3a3a4a", "punto": "#ff9ec7"},
    {"id": "neon", "nombre": "Neón", "req": ("victorias", 3),
     "colores": {1: "#ffff00", 2: "#00b0ff", 3: "#ff1744", 4: "#d500f9", 5: "#ff9100", 6: "#00e676",
                 7: "#f50057", 8: "#111111"},
     "blanca": "#f0fff8", "circulo": "#141414", "texto": "#ffffff", "punto": "#00e5ff"},
    {"id": "joyas", "nombre": "Joyas", "req": ("estrellas", 12),
     "colores": {1: "#ffb300", 2: "#1a3a9e", 3: "#b71c1c", 4: "#5e1a9c", 5: "#e65100", 6: "#1b6e2a",
                 7: "#5d2e1f", 8: "#000000"},
     "blanca": "#fbfbf7", "circulo": "#fffdf2", "texto": "#111111", "punto": "#ffd23f"},
    {"id": "tropical", "nombre": "Tropical", "req": ("estrellas", 24),
     "colores": {1: "#ffd600", 2: "#00bfa5", 3: "#ff6d00", 4: "#aa00ff", 5: "#ff4081", 6: "#64dd17",
                 7: "#2962ff", 8: "#1a1a1a"},
     "blanca": "#fffde7", "circulo": "#ffffff", "texto": "#111111", "punto": "#ff4081"},
    {"id": "retro", "nombre": "Retro", "req": ("victorias", 5),
     "colores": {1: "#e9c46a", 2: "#264653", 3: "#e76f51", 4: "#6d597a", 5: "#f4a261", 6: "#2a9d8f",
                 7: "#9d0208", 8: "#1d1d1d"},
     "blanca": "#fff6e0", "circulo": "#fff6e0", "texto": "#2b2b2b", "punto": "#e76f51"},
]

SKINS = {"taco": TACOS, "mesa": MESAS, "bolas": BOLAS}
NOMBRE_CATEGORIA = {"taco": "Tacos", "mesa": "Mesas", "bolas": "Bolas"}
CATEGORIAS = ["taco", "mesa", "bolas"]

# animación de las bolas
Q_ID = (1.0, 0.0, 0.0, 0.0)     # giro "recto": el número mirando hacia ti
ANCHO_FRANJA = 0.62             # media anchura de la franja de las rayadas
TAM_CIRCULO = 0.888             # tamaño del círculo del número (más cerca de 1 = más pequeño)

CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_PARTIDAS = os.path.join(CARPETA, "partidas")


class Bola:
    """Una bola de la mesa. El número 0 es la blanca."""

    def __init__(self, num, x, y):
        self.num = num
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.activa = True          # False = ya está dentro de un bolsillo

    def quieta(self):
        return self.vx == 0.0 and self.vy == 0.0


# ============================================================== UTILIDADES
def limitar(v, a, b):
    return max(a, min(b, v))


def color_bola(num, paleta=COLORES_BOLA):
    return paleta[num if num <= 8 else num - 8]


def grupo_de(num):
    """'lisas', 'rayadas' o None (la blanca y la 8 no tienen grupo)."""
    if num == 0 or num == 8:
        return None
    return LISAS if num < 8 else RAYADAS


def opuesto(grupo):
    return RAYADAS if grupo == LISAS else LISAS


def diferencia_angulo(a, b):
    """Lo que hay que girar desde a hasta b por el camino corto."""
    return (b - a + math.pi) % (2 * math.pi) - math.pi


def dist_segmento(px, py, ax, ay, bx, by):
    """Distancia del punto P al segmento AB."""
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = limitar(((px - ax) * dx + (py - ay) * dy) / l2, 0.0, 1.0)
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def color_fuerza(t):
    """Verde -> amarillo -> rojo según la fuerza (t de 0 a 1)."""
    a, b, c = (46, 204, 113), (241, 196, 15), (231, 76, 60)
    if t < 0.5:
        de, a_, k = a, b, t * 2
    else:
        de, a_, k = b, c, (t - 0.5) * 2
    rgb = [int(de[i] + (a_[i] - de[i]) * k) for i in range(3)]
    return "#%02x%02x%02x" % tuple(rgb)


def posiciones_triangulo():
    """Los 15 huecos del triángulo, fila a fila (la punta es el hueco 0)."""
    dx, dy = math.sqrt(3) * R + 0.5, 2 * R + 0.5
    huecos = []
    for fila in range(5):
        for k in range(fila + 1):
            huecos.append((X_PIE + fila * dx, CY + (k - fila / 2) * dy))
    return huecos


def orden_triangulo():
    """Qué bola va en cada hueco: la 8 en medio y una lisa y una rayada en las esquinas de atrás."""
    lisas, rayadas = list(range(1, 8)), list(range(9, 16))
    random.shuffle(lisas)
    random.shuffle(rayadas)
    esquinas = [lisas.pop(), rayadas.pop()]
    random.shuffle(esquinas)
    resto = lisas + rayadas
    random.shuffle(resto)
    orden = [None] * 15
    orden[4] = 8
    orden[10], orden[14] = esquinas
    return [n if n is not None else resto.pop() for n in orden]


def puntos_banda(pasos=8):
    """Contorno de la franja de las bolas rayadas, para una bola de radio 1."""
    lim = math.asin(0.62)
    arco_der = [(math.cos(-lim + 2 * lim * i / pasos), math.sin(-lim + 2 * lim * i / pasos))
                for i in range(pasos + 1)]
    arco_izq = [(math.cos(math.pi - lim + 2 * lim * i / pasos), math.sin(math.pi - lim + 2 * lim * i / pasos))
                for i in range(pasos + 1)]
    return arco_der + arco_izq


BANDA = puntos_banda()


# ---------------------------------------------------------------- giros en 3D (cuaterniones)
def q_mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw)


def q_norm(q):
    n = math.sqrt(sum(v * v for v in q)) or 1.0
    return tuple(v / n for v in q)


def q_rot(q, v):
    """Gira el vector v (x, y, z) con el giro q."""
    w, x, y, z = q
    vx, vy, vz = v
    cx, cy, cz = y * vz - z * vy, z * vx - x * vz, x * vy - y * vx          # u × v
    ex, ey, ez = y * cz - z * cy, z * cx - x * cz, x * cy - y * cx          # u × (u × v)
    return (vx + 2 * (w * cx + ex), vy + 2 * (w * cy + ey), vz + 2 * (w * cz + ez))


def q_rodar(q, dx, dy):
    """La bola avanza (dx, dy) píxeles rodando sobre la mesa: gira alrededor del eje tumbado."""
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return q
    ang = d / R
    s = math.sin(ang / 2) / d
    giro = (math.cos(ang / 2), -dy * s, dx * s, 0.0)
    return q_norm(q_mul(giro, q))


def q_enderezar(q):
    """Un paso de vuelta a la postura recta. Devuelve Q_ID exacto cuando llega."""
    if q[0] < 0:
        q = tuple(-v for v in q)
    medio = math.acos(limitar(q[0], -1.0, 1.0))         # la mitad del ángulo que falta
    paso = max(0.045, medio * 0.2)
    if medio <= paso:
        return Q_ID
    a, b = math.sin(medio - paso) / math.sin(medio), math.sin(paso) / math.sin(medio)
    return q_norm((a * q[0] + b, a * q[1], a * q[2], a * q[3]))


def casquete(a, w, n=14):
    """La parte visible de un "casquete" de la bola (los puntos con a·p > w), vista desde arriba.
    Devuelve los puntos del contorno para una bola de radio 1, o None si no se ve."""
    ax, ay, az = a
    m = math.hypot(ax, ay)
    r = math.sqrt(max(0.0, 1 - w * w))
    h = (0.0, 0.0, 1.0) if abs(az) < 0.9 else (1.0, 0.0, 0.0)
    ux, uy, uz = ay * h[2] - az * h[1], az * h[0] - ax * h[2], ax * h[1] - ay * h[0]
    nu = math.sqrt(ux * ux + uy * uy + uz * uz)
    ux, uy, uz = ux / nu, uy / nu, uz / nu
    vx, vy, vz = ay * uz - az * uy, az * ux - ax * uz, ax * uy - ay * ux

    def borde(t):
        c, s = math.cos(t), math.sin(t)
        return (w * ax + r * (ux * c + vx * s), w * ay + r * (uy * c + vy * s))

    if m <= w:                                  # no toca el contorno: se ve entero o nada
        if az <= 0:
            return None
        return [borde(2 * math.pi * i / n) for i in range(n)]
    amp = r * math.hypot(uz, vz)
    centro = math.atan2(vz, uz)
    medio = math.acos(limitar(-w * az / amp, -1.0, 1.0)) if amp > 1e-9 else 0.0
    puntos = [borde(centro - medio + 2 * medio * i / n) for i in range(n + 1)]
    fa = math.atan2(ay, ax)
    de = diferencia_angulo(fa, math.atan2(puntos[-1][1], puntos[-1][0]))
    for i in range(1, n):                       # y se cierra por el contorno de la bola
        f = fa + de - 2 * de * i / n
        puntos.append((math.cos(f), math.sin(f)))
    return puntos


def buscar_skin(cat, ident):
    for sk in SKINS[cat]:
        if sk["id"] == ident:
            return sk
    return SKINS[cat][0]


def texto_requisito(req):
    tipo, n = req
    return f"Consigue {n} ★ en la historia" if tipo == "estrellas" else \
        f"Gana {n} {'partida' if n == 1 else 'partidas'} al bot"


def reglas_validas(r):
    """Las reglas online que llegan por red, comprobadas (o None si no valen)."""
    r = dic(r)
    orden = r.get("orden")
    if r.get("saca") not in (0, 1) or r.get("tiempo") not in TIEMPOS_TURNO or type(r.get("guia")) is not bool:
        return None
    if not isinstance(orden, list) or sorted(orden) != list(range(1, 16)):
        return None
    return {"saca": r["saca"], "tiempo": r["tiempo"], "guia": r["guia"], "orden": orden}


def estrellas_texto(n):
    return "★" * n + "☆" * (3 - n)


def texto_objetivo(r):
    """Lo que hay que hacer en un reto, en una frase corta."""
    if r["tipo"] == "duelo":
        return f"Gana una partida de bola 8 al bot ({NIVELES[r['nivel']]})"
    ns = r["meter"]
    cuales = f"la bola {ns[0]}" if len(ns) == 1 else "las bolas " + ", ".join(map(str, ns[:-1])) + f" y {ns[-1]}"
    texto = "Mete " + cuales
    destinos = r.get("bolsillos")
    if destinos:
        texto += " en el bolsillo marcado" if len(destinos) == 1 else ", cada una en su bolsillo"
    if r.get("prohibidas"):
        texto += " (sin meter la " + " ni la ".join(map(str, r["prohibidas"])) + ")"
    return texto


# ---------------------------------------------------------------- guardado por usuario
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


def ruta_partida(usuario):
    limpio = "".join(c if (c.isalnum() or c in "_-") else "_" for c in usuario)[:40]
    return os.path.join(CARPETA_PARTIDAS, (limpio or "invitado") + ".json")


def datos_nuevos():
    return {"nivel": 1,
            "vs_bot": {k: {"ganadas": 0, "perdidas": 0} for k in CLAVES_NIVEL},
            "dos_jugadores": {"partidas": 0, "gana_j1": 0, "gana_j2": 0},
            "historia": {"estrellas": [0] * len(RETOS)},       # estrellas de cada reto (0 a 3)
            "skins": {cat: SKINS[cat][0]["id"] for cat in CATEGORIAS},
            "online": {"partidas": 0, "ganadas": 0, "perdidas": 0},
            "ip": ""}                                           # la última dirección escrita en «Unirme»


def entero(v):
    return v if type(v) is int and v >= 0 else 0


def dic(v):
    return v if isinstance(v, dict) else {}


def limpiar_datos(leido):
    """Mezcla lo leído con los valores por defecto, sin fiarse de lo que haya en el archivo."""
    datos = datos_nuevos()
    leido = dic(leido)
    if type(leido.get("nivel")) is int and 0 <= leido["nivel"] < len(NIVELES):
        datos["nivel"] = leido["nivel"]
    for k in CLAVES_NIVEL:
        e = dic(dic(leido.get("vs_bot")).get(k))
        datos["vs_bot"][k] = {"ganadas": entero(e.get("ganadas")), "perdidas": entero(e.get("perdidas"))}
    dj = dic(leido.get("dos_jugadores"))
    datos["dos_jugadores"] = {c: entero(dj.get(c)) for c in ("partidas", "gana_j1", "gana_j2")}
    lista = dic(leido.get("historia")).get("estrellas")
    lista = lista if isinstance(lista, list) else []
    datos["historia"]["estrellas"] = [
        lista[i] if i < len(lista) and type(lista[i]) is int and 0 <= lista[i] <= 3 else 0
        for i in range(len(RETOS))]
    on = dic(leido.get("online"))
    datos["online"] = {c: entero(on.get(c)) for c in ("partidas", "ganadas", "perdidas")}
    if isinstance(leido.get("ip"), str) and len(leido["ip"]) <= 60:
        datos["ip"] = leido["ip"]
    elegidas = dic(leido.get("skins"))
    for cat in CATEGORIAS:
        if any(sk["id"] == elegidas.get(cat) for sk in SKINS[cat]):
            datos["skins"][cat] = elegidas[cat]
    return datos


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            leido = json.load(f)
        return leido if isinstance(leido, dict) else {}
    except (OSError, ValueError):
        return {}                       # la primera vez no hay archivo


def cargar_datos(ruta):
    return limpiar_datos(leer_json(ruta).get("billar"))


def guardar_datos(ruta, datos):
    """Guarda sin romper nada: escribe en .tmp y luego lo cambia de golpe (os.replace).
    Respeta lo que otros juegos hayan guardado en el mismo archivo."""
    try:
        todo = leer_json(ruta)
        todo["billar"] = datos
        os.makedirs(CARPETA_PARTIDAS, exist_ok=True)
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(todo, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)
        return True
    except OSError as e:
        print(f"No he podido guardar la partida: {e}")
        return False


# ============================================================== LÓGICA (sin dibujar nada)
class Mesa:
    """Las bolas, la física y las reglas del billar."""

    def __init__(self, nombres, orden=None):
        self.nombres = nombres
        self.nueva(orden)

    def nueva(self, orden=None):
        """orden: qué bola va en cada hueco del triángulo (online lo decide el anfitrión)."""
        self.bolas = [None] * 16                 # la posición = el número de la bola
        self.bolas[0] = Bola(0, X0 + 130, CY)
        for (x, y), num in zip(posiciones_triangulo(), orden or orden_triangulo()):
            self.bolas[num] = Bola(num, x, y)
        self.grupos = [None, None]               # lisas o rayadas de cada jugador
        self.turno = 0
        self.rotura = True                       # True hasta que se hace el saque
        self.legales_tiro = set()
        self.fase_ocho = False
        self.reiniciar_eventos()

    def reiniciar_eventos(self):
        self.primero = None                      # primera bola que toca la blanca
        self.entradas = []                       # bolas que han entrado en este tiro
        self.donde = {}                          # por qué bolsillo ha entrado cada una
        self.choques = []                        # (x, y, fuerza) de cada choque, para las chispas

    # ---------------------------------------------------------- consultas
    def legales(self, j):
        """Números de las bolas que el jugador j puede tocar primero."""
        en_mesa = {b.num for b in self.bolas[1:] if b.activa}
        g = self.grupos[j]
        if g is None:
            return (en_mesa - {8}) or {8}
        return {n for n in en_mesa if grupo_de(n) == g} or {8}

    def en_reposo(self):
        return all(b.quieta() for b in self.bolas if b.activa)

    def xmax_blanca(self):
        return X_SALIDA if self.rotura else X1 - R

    def posicion_valida(self, x, y, xmax):
        if not (X0 + R <= x <= xmax and Y0 + R <= y <= Y1 - R):
            return False
        for b in self.bolas[1:]:
            if b.activa and (b.x - x) ** 2 + (b.y - y) ** 2 < (2 * R + 1) ** 2:
                return False
        return True

    def sondear(self, x, y, angulo):
        """Hasta dónde llega la blanca en línea recta: (distancia, bola que golpea o None)."""
        dx, dy = math.cos(angulo), math.sin(angulo)
        mejor, golpe = 1e9, None
        if dx > 1e-9:
            mejor = min(mejor, (X1 - R - x) / dx)
        elif dx < -1e-9:
            mejor = min(mejor, (X0 + R - x) / dx)
        if dy > 1e-9:
            mejor = min(mejor, (Y1 - R - y) / dy)
        elif dy < -1e-9:
            mejor = min(mejor, (Y0 + R - y) / dy)
        for b in self.bolas[1:]:
            if not b.activa:
                continue
            fx, fy = x - b.x, y - b.y
            bq = fx * dx + fy * dy
            disc = bq * bq - (fx * fx + fy * fy - 4 * R * R)
            if disc < 0:
                continue
            t = -bq - math.sqrt(disc)
            if 0 <= t < mejor:
                mejor, golpe = t, b
        return max(0.0, mejor), golpe

    # ---------------------------------------------------------- acciones
    def colocar_blanca(self, x, y):
        b = self.bolas[0]
        b.x, b.y, b.vx, b.vy, b.activa = float(x), float(y), 0.0, 0.0, True

    def devolver_blanca(self):
        """Si la blanca se había metido, la deja en la salida."""
        if not self.bolas[0].activa:
            self.colocar_blanca(X0 + 130, CY)

    def disparar(self, angulo, potencia):
        b = self.bolas[0]
        v = limitar(potencia, 0.0, 1.0) * VMAX
        b.vx, b.vy = math.cos(angulo) * v, math.sin(angulo) * v
        self.reiniciar_eventos()
        self.legales_tiro = self.legales(self.turno)
        self.fase_ocho = self.grupos[self.turno] is not None and self.legales_tiro == {8}

    def parar_todo(self):
        for b in self.bolas:
            b.vx = b.vy = 0.0

    def foto(self):
        """Cómo está la mesa ahora (para mandarlo por red)."""
        return {"bolas": [[b.x, b.y, b.activa] for b in self.bolas], "grupos": list(self.grupos),
                "turno": self.turno, "rotura": self.rotura}

    def poner_foto(self, f):
        """Deja la mesa exactamente como en la foto (la que ha mandado el rival)."""
        bolas, grupos = f["bolas"], f["grupos"]
        if len(bolas) != 16 or len(grupos) != 2 or f["turno"] not in (0, 1):
            raise ValueError("foto rara")
        for b, (x, y, activa) in zip(self.bolas, bolas):
            b.x, b.y, b.activa = float(x), float(y), bool(activa)
            b.vx = b.vy = 0.0
        self.grupos = [g if g in (LISAS, RAYADAS) else None for g in grupos]
        self.turno, self.rotura = f["turno"], bool(f["rotura"])

    def preparar_reto(self, reto):
        """Deja en la mesa solo las bolas del reto, cada una en su sitio."""
        for b in self.bolas[1:]:
            b.activa = False
        for num, fx, fy in reto["bolas"]:
            b = self.bolas[num]
            b.x, b.y = X0 + fx * (X1 - X0), Y0 + fy * (Y1 - Y0)
            b.vx = b.vy = 0.0
            b.activa = True
        fx, fy = reto["blanca"]
        self.colocar_blanca(X0 + fx * (X1 - X0), Y0 + fy * (Y1 - Y0))
        self.rotura = False

    # ---------------------------------------------------------- física
    def paso(self):
        """Avanza 1/60 de segundo."""
        for _ in range(SUBPASOS):
            self.mover(1.0 / SUBPASOS)
            self.comprobar_bolsillos()
            self.chocar_bolas(1.0 / SUBPASOS)
            self.rebotar_bandas()
        self.frenar()

    def mover(self, dt):
        for b in self.bolas:
            if b.activa:
                b.x += b.vx * dt
                b.y += b.vy * dt

    def comprobar_bolsillos(self):
        for b in self.bolas:
            if not b.activa or b.quieta():
                continue
            for i, (px, py, pr, _) in enumerate(BOLSILLOS):
                if (b.x - px) ** 2 + (b.y - py) ** 2 < pr * pr:
                    b.activa = False
                    b.vx = b.vy = 0.0
                    self.entradas.append(b.num)
                    self.donde[b.num] = i
                    break

    def chocar_bolas(self, dt):
        activas = [b for b in self.bolas if b.activa]
        for i, a in enumerate(activas):
            for c in activas[i + 1:]:
                if a.quieta() and c.quieta():
                    continue
                dx, dy = c.x - a.x, c.y - a.y
                d2 = dx * dx + dy * dy
                if d2 < 4 * R * R and d2 > 0:
                    self.chocar(a, c, dx, dy, d2, dt)

    def chocar(self, a, c, dx, dy, d2, dt):
        """Choque de dos bolas. Primero se vuelve al instante exacto del contacto (así la
        dirección sale bien aunque vayan rápido), se intercambian velocidades y se avanza lo que sobraba."""
        rvx, rvy = a.vx - c.vx, a.vy - c.vy
        q = rvx * rvx + rvy * rvy
        tau = 0.0
        if q > 1e-12:
            b2 = dx * rvx + dy * rvy
            tau = limitar((-b2 + math.sqrt(max(0.0, b2 * b2 - q * (d2 - 4 * R * R)))) / q, 0.0, dt)
        a.x -= a.vx * tau
        a.y -= a.vy * tau
        c.x -= c.vx * tau
        c.y -= c.vy * tau
        dx, dy = c.x - a.x, c.y - a.y
        d = math.hypot(dx, dy) or 1.0
        nx, ny = dx / d, dy / d
        rv = (a.vx - c.vx) * nx + (a.vy - c.vy) * ny
        if rv > 0:                                          # se acercaban: intercambian velocidad
            j = rv * (1 + E_BOLA) / 2
            a.vx -= j * nx
            a.vy -= j * ny
            c.vx += j * nx
            c.vy += j * ny
            if self.primero is None and (a.num == 0 or c.num == 0):
                self.primero = c.num if a.num == 0 else a.num
            if rv > 0.8 and len(self.choques) < 40:
                self.choques.append(((a.x + c.x) / 2, (a.y + c.y) / 2, rv))
        a.x += a.vx * tau
        a.y += a.vy * tau
        c.x += c.vx * tau
        c.y += c.vy * tau
        dx, dy = c.x - a.x, c.y - a.y                       # por si siguen un poco pegadas
        d = math.hypot(dx, dy)
        if 0 < d < 2 * R:
            s = (2 * R - d) / (2 * d)
            a.x -= dx * s
            a.y -= dy * s
            c.x += dx * s
            c.y += dy * s

    def hacia_bolsillo(self, b):
        """True si la bola está en la boca de un bolsillo y va hacia él."""
        for px, py, _, boca in BOLSILLOS:
            dx, dy = px - b.x, py - b.y
            if dx * dx + dy * dy < boca * boca and dx * b.vx + dy * b.vy > 0:
                return True
        return False

    def rebotar_bandas(self):
        for b in self.bolas:
            if not b.activa or self.hacia_bolsillo(b):
                continue
            if b.x < X0 + R:
                b.x, b.vx = X0 + R, abs(b.vx) * E_BANDA
            elif b.x > X1 - R:
                b.x, b.vx = X1 - R, -abs(b.vx) * E_BANDA
            if b.y < Y0 + R:
                b.y, b.vy = Y0 + R, abs(b.vy) * E_BANDA
            elif b.y > Y1 - R:
                b.y, b.vy = Y1 - R, -abs(b.vy) * E_BANDA

    def frenar(self):
        for b in self.bolas:
            if not b.activa or b.quieta():
                continue
            v = math.hypot(b.vx, b.vy)
            nuevo = v * ROZAMIENTO - FRICCION
            if nuevo < PARO:
                b.vx = b.vy = 0.0
            else:
                k = nuevo / v
                b.vx *= k
                b.vy *= k

    # ---------------------------------------------------------- reglas
    def razones_falta(self, dentro):
        razones = []
        if self.primero is None:
            razones.append("no tocó ninguna bola")
        elif self.primero == 8 and self.primero not in self.legales_tiro:
            razones.append("tocó la 8 antes de tiempo")
        elif self.primero not in self.legales_tiro:
            razones.append("tocó primero una bola que no era suya")
        if dentro:
            razones.append("metió la blanca")
        return razones

    def reponer_ocho(self):
        """Si la 8 se mete en el saque, vuelve a la mesa (junto a la mancha del triángulo)."""
        x = X_PIE
        while x < X1 - R and not self.posicion_valida(x, CY, X1 - R):
            x += 4
        if x >= X1 - R:
            x = X_PIE
            while x > X0 + R and not self.posicion_valida(x, CY, X1 - R):
                x -= 4
        ocho = self.bolas[8]
        ocho.x, ocho.y, ocho.vx, ocho.vy, ocho.activa = float(x), float(CY), 0.0, 0.0, True
        self.entradas = [n for n in self.entradas if n != 8]

    def terminar(self, ganador, texto):
        return {"fin": (ganador, texto), "mensaje": texto, "mano": False}

    def resolver(self):
        """Se llama cuando todo se ha parado: aplica las reglas y dice qué pasa ahora.
        Devuelve {"fin": None o (ganador, texto), "mensaje": texto, "mano": bola en mano}."""
        j, otro, n = self.turno, 1 - self.turno, self.nombres
        if 8 in self.entradas and self.rotura:
            self.reponer_ocho()
        dentro = 0 in self.entradas
        metidas = [x for x in self.entradas if x not in (0, 8)]
        razones = self.razones_falta(dentro)
        falta = bool(razones)

        if 8 in self.entradas:                                  # se acaba la partida
            if self.fase_ocho and not falta:
                return self.terminar(j, f"¡{n[j]} mete la 8 y gana la partida!")
            motivo = f"hizo falta ({razones[0]})" if self.fase_ocho else "metió la 8 antes de tiempo"
            return self.terminar(otro, f"{n[j]} {motivo}. ¡Gana {n[otro]}!")

        extra = ""
        if falta:
            cambia = True
            msg = f"Falta de {n[j]}: {razones[0]}. {n[otro]} coloca la blanca donde quiera."
        else:
            if self.grupos[j] is None and not self.rotura and metidas:
                g = grupo_de(metidas[0])
                self.grupos[j], self.grupos[otro] = g, opuesto(g)
                extra = f" {n[j]} juega con las {NOMBRE_GRUPO[g]}."
            if self.grupos[j] is None:
                acierto = bool(metidas)                          # saque con la mesa abierta
            else:
                acierto = any(grupo_de(x) == self.grupos[j] for x in metidas)
            cambia = not acierto
            msg = f"¡Bien! {n[j]} sigue tirando.{extra}" if acierto else f"Sin suerte. Turno de {n[otro]}."
        self.rotura = False
        if cambia:
            self.turno = otro
        return {"fin": None, "mensaje": msg, "mano": falta}


class Desafio:
    """Las reglas de un reto: meter unas bolas con un número limitado de tiros."""

    def __init__(self, mesa, reto):
        self.mesa = mesa
        self.reto = reto
        self.tiros = 0                          # tiros gastados (meter la blanca cuenta uno más)
        self.pendientes = list(reto["meter"])   # bolas que faltan por meter

    def estrellas(self):
        par = self.reto["par"]
        return 3 if self.tiros <= par else 2 if self.tiros <= par + 1 else 1

    def terminar(self, gana, texto):
        return {"fin": (0 if gana else 1, texto), "mensaje": texto, "mano": False}

    def resolver(self):
        """Se llama cuando todo se ha parado. Devuelve lo mismo que Mesa.resolver()."""
        m, r = self.mesa, self.reto
        self.tiros += 1
        dentro = 0 in m.entradas
        antes = len(self.pendientes)
        for n in m.entradas:
            if n in r.get("prohibidas", ()):
                return self.terminar(False, f"Has metido la {n} y no debías.")
            if n in self.pendientes:
                destino = r.get("bolsillos", {}).get(n)
                if destino is not None and m.donde.get(n) != destino:
                    return self.terminar(False, f"La {n} tenía que entrar en el bolsillo marcado.")
                self.pendientes.remove(n)
        if dentro:
            self.tiros += 1
        if not self.pendientes:
            return self.terminar(True, f"¡Reto superado en {self.tiros} {'tiro' if self.tiros == 1 else 'tiros'}!")
        quedan = r["tiros"] - self.tiros
        if quedan <= 0:
            return self.terminar(False, "Te has quedado sin tiros.")
        msg = "¡Bien!" if len(self.pendientes) < antes else "Fallaste."
        if dentro:
            msg += " Has metido la blanca: cuenta como un tiro extra."
        msg += f" Te {'queda' if quedan == 1 else 'quedan'} {quedan} {'tiro' if quedan == 1 else 'tiros'}."
        return {"fin": None, "mensaje": msg, "mano": dentro}


class Bot:
    """El jugador de la máquina: busca la mejor bola y bolsillo, y apunta con un poco de fallo."""

    def __init__(self, mesa, nivel):
        self.mesa = mesa
        self.nivel = nivel

    def libre(self, ax, ay, bx, by, ignorar):
        """True si no hay ninguna bola (salvo las ignoradas) en el camino de A a B."""
        for b in self.mesa.bolas:
            if b.activa and b.num not in ignorar:
                if dist_segmento(b.x, b.y, ax, ay, bx, by) < 2 * R - 1:
                    return False
        return True

    def entra_en_boca(self, ox, oy, px, py, boca):
        """True si el camino de la bola al bolsillo llega a la boca antes de chocar con la banda."""
        dx, dy = px - ox, py - oy
        t = 1.0
        for d, o, lo, hi in ((dx, ox, X0 + R, X1 - R), (dy, oy, Y0 + R, Y1 - R)):
            if d > 0:
                t = min(t, (hi - o) / d)
            elif d < 0:
                t = min(t, (lo - o) / d)
        return t >= 1.0 or math.hypot(ox + dx * t - px, oy + dy * t - py) < boca - 1

    def mejor_tiro(self, bx, by, destinos=None):
        """Tiros a bolsillo posibles desde (bx, by): lista de (puntos, ángulo, fuerza), el mejor primero.
        Si se pasa destinos ({bola: bolsillo}), solo cuentan los tiros al bolsillo pedido."""
        tiros = []
        for n in sorted(self.mesa.legales(self.mesa.turno)):
            o = self.mesa.bolas[n]
            for idx, (px, py, _, boca) in enumerate(BOLSILLOS):
                if destinos and destinos.get(n, idx) != idx:
                    continue
                d2 = math.hypot(px - o.x, py - o.y)
                ux, uy = (px - o.x) / d2, (py - o.y) / d2
                gx, gy = o.x - ux * 2 * R, o.y - uy * 2 * R          # dónde tiene que estar la blanca al golpear
                if not (X0 + R <= gx <= X1 - R and Y0 + R <= gy <= Y1 - R):
                    continue
                ax, ay = gx - bx, gy - by
                d1 = math.hypot(ax, ay)
                if d1 < 1:
                    continue
                corte = (ax * ux + ay * uy) / d1                    # 1 = tiro recto, 0 = muy de lado
                if corte < 0.25:
                    continue
                if not self.libre(bx, by, gx, gy, {0, n}) or not self.libre(o.x, o.y, px, py, {0, n}):
                    continue
                if not self.entra_en_boca(o.x, o.y, px, py, boca):
                    continue
                vo = max(5.0, math.sqrt(2 * A_FRENADO * d2) * 1.3)   # velocidad que necesita la bola
                vc = math.sqrt((vo / max(corte, 0.4)) ** 2 + 2 * A_FRENADO * d1)
                fuerza = limitar(vc / VMAX, 0.18, 0.95)
                tiros.append((corte - (d1 + d2) / 1800.0, math.atan2(ay, ax), fuerza))
        tiros.sort(reverse=True)
        return tiros

    def tiro_de_apoyo(self, bx, by):
        """Si no hay tiro a bolsillo: tocar la bola legal más cercana (mejor si el camino está libre)."""
        mejor = None
        for n in self.mesa.legales(self.mesa.turno):
            o = self.mesa.bolas[n]
            d = math.hypot(o.x - bx, o.y - by)
            p = d + (0 if self.libre(bx, by, o.x, o.y, {0, n}) else 2000)
            if mejor is None or p < mejor[0]:
                mejor = (p, math.atan2(o.y - by, o.x - bx))
        return mejor[1], 0.4

    def planear(self):
        """Devuelve (ángulo, fuerza) para el tiro del bot."""
        b = self.mesa.bolas[0]
        error = 1.0
        if self.mesa.rotura:
            ang, fuerza = math.atan2(CY - b.y, X_PIE - b.x), random.uniform(0.85, 1.0)
            error = 0.5
        else:
            tiros = self.mejor_tiro(b.x, b.y)
            if not tiros:
                ang, fuerza = self.tiro_de_apoyo(b.x, b.y)
            elif self.nivel == 0 and random.random() < 0.25:
                _, ang, fuerza = random.choice(tiros)
            else:
                _, ang, fuerza = tiros[0]
        ang += random.gauss(0, ERROR_ANGULO[self.nivel] * error)
        fuerza *= 1 + random.gauss(0, ERROR_FUERZA[self.nivel])
        return ang, limitar(fuerza, 0.15, 1.0)

    def elegir_posicion(self):
        """Con bola en mano: prueba sitios al azar y se queda con el que da mejor tiro."""
        mejor = None
        for _ in range(45):
            x = random.uniform(X0 + R + 4, X1 - R - 4)
            y = random.uniform(Y0 + R + 4, Y1 - R - 4)
            if not self.mesa.posicion_valida(x, y, X1 - R):
                continue
            tiros = self.mejor_tiro(x, y)
            puntos = (tiros[0][0] if tiros else -9) + random.random() * 0.01
            if mejor is None or puntos > mejor[0]:
                mejor = (puntos, x, y)
        return (mejor[1], mejor[2]) if mejor else (X0 + 130, CY)


# ============================================================== EL JUEGO (ventana y dibujo)
class Juego:
    def __init__(self, usuario):
        self.usuario = usuario
        self.ruta = ruta_partida(usuario)
        self.datos = cargar_datos(self.ruta)
        self.nivel = self.datos["nivel"]

        self.root = tk.Tk()
        self.root.title("Billar")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=ANCHO, height=ALTO, bg=FONDO, highlightthickness=0)
        self.canvas.pack()
        self.aplicar_skins()
        self.pestana = "taco"       # pestaña abierta en la pantalla de skins

        self.estado = "menu"        # menu, mapa, intro, skins, online_reglas, online_espera, colocando,
        #                             apuntando, rodando, fin
        self.modo = "bot"           # bot, dos, historia u online
        self.mesa = None
        self.bot = None
        self.reto = None            # el reto de la historia que se está jugando
        self.nreto = None           # y su número (0 es el primero)
        self.desafio = None         # las reglas del reto (None en duelos y partidas normales)
        self.fin_ops = []           # botones de la pantalla final: (texto, acción)
        self.accion_bot = None      # lo que está haciendo el bot ahora
        self.botones = []           # (x0, y0, x1, y1, acción)
        self.hover = None
        self.angulo = 0.0
        self.potencia = 0.0
        self.cargando = False
        self.raton = (CX, CY)
        self.pos_valida = True
        self.guia = True
        self.mensaje = ""
        self.texto_fin = ""
        self.hud_sucio = True
        self.espera = 0
        self.frames = 0
        self.id_soltar = None
        self.vistas = {}            # el dibujo de cada bola: piezas, giro y posición dibujada
        self.efectos = []           # chispas de los choques: [x, y, fuerza, edad]
        self.textos = {"msg": None, "ayuda": None, "reloj": None}
        # online
        self.con = None             # la conexión con el rival (None = no se juega online)
        self.yo = 0                 # mi número en la mesa (0 = anfitrión, 1 = invitado)
        self.reglas = None          # las reglas de la partida online
        self.reglas_sel = {"saca": 0, "tiempo": 0, "guia": True}       # lo que va eligiendo el anfitrión
        self.entrada_red = []       # mensajes que han llegado y aún no se han aplicado
        self.pendiente = None       # el estado final del tiro del rival (si ha llegado antes de pararse aquí)
        self.pend_t = 0
        self.tirador = None         # quién ha hecho el tiro que está rodando
        self.reloj = 0              # pasos que le quedan al turno (si hay tiempo)
        self.mira_t = 0
        self.ultima_mira = None
        self.quiero_revancha = self.quiere_revancha = False
        self.rival_fuera = False    # el rival se ha ido (ya no hay revancha)
        self.cita_salir = 0.0       # para pedir confirmación antes de abandonar
        self.texto_fin_base = ""
        self.aviso = ""             # un aviso para el menú (por ejemplo, "tu rival se ha ido")

        self.canvas.bind("<Motion>", self.al_mover)
        self.canvas.bind("<ButtonPress-1>", self.al_pulsar)
        self.canvas.bind("<ButtonRelease-1>", self.al_soltar)
        self.canvas.bind("<ButtonPress-3>", self.cancelar_carga)
        self.root.bind("<KeyPress>", self.al_tecla)
        self.root.bind("<KeyRelease>", self.al_soltar_tecla)
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.centrar()
        self.mostrar_menu()
        self.proximo = time.monotonic()
        self.bucle()

    def centrar(self):
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - ANCHO) // 2
        y = max(0, (self.root.winfo_screenheight() - ALTO) // 3)
        self.root.geometry(f"+{x}+{y}")

    def cerrar(self):
        if self.con is not None:                    # cerrar la ventana en plena partida = abandonar
            if self.estado in JUGANDO and self.con.viva:
                self.con.enviar("abandono")
                self.apuntar_online(False)
            self.con.cerrar()
            self.con = None
        guardar_datos(self.ruta, self.datos)
        self.root.destroy()

    # ---------------------------------------------------------- bucle: 60 pasos por segundo
    def bucle(self):
        if self.con is not None:
            self.procesar_red()
        if self.estado in JUGANDO:
            self.actualizar()
            self.dibujar()
        self.proximo += 1.0 / FPS
        espera = int((self.proximo - time.monotonic()) * 1000)
        if espera < -100:                       # si vamos muy tarde, no intentamos recuperar
            self.proximo = time.monotonic()
        self.root.after(max(1, espera), self.bucle)

    # ---------------------------------------------------------- lógica de la partida
    def es_bot(self, j):
        return self.bot is not None and j == 1

    def es_remoto(self, j):
        return self.modo == "online" and j != self.yo

    def local(self, j):
        """True si el jugador j juega en este ordenador (no es el bot ni el rival online)."""
        return not self.es_bot(j) and not self.es_remoto(j)

    def humano_juega(self):
        return self.estado in ("colocando", "apuntando") and self.local(self.mesa.turno)

    def actualizar(self):
        if self.estado == "rodando":
            self.actualizar_rodando()
        elif self.es_bot(self.mesa.turno):
            self.actualizar_bot()
        elif self.cargando:
            self.potencia = min(1.0, self.potencia + 1.0 / 90)
        if self.modo == "online" and self.estado in ("colocando", "apuntando"):
            self.actualizar_online()

    def actualizar_rodando(self):
        self.mesa.paso()
        self.frames += 1
        if self.pendiente is not None:             # el rival ya ha mandado cómo acaba: no se espera mucho más
            self.pend_t += 1
            if self.pend_t > ESPERA_ESTADO:
                return self.aplicar_estado()
        if self.mesa.en_reposo() or self.frames > 60 * 30:
            self.espera += 1
            rectas = self.bolas_rectas() or self.espera > 90       # se espera a que se enderecen
            if (self.espera >= 25 and rectas) or self.frames > 60 * 30:
                self.mesa.parar_todo()
                if self.modo == "online" and self.tirador != self.yo:
                    if self.pendiente is not None:  # tiro del rival: manda su estado final
                        self.aplicar_estado()
                    return
                self.fin_tiro()
        else:
            self.espera = 0

    def bolas_rectas(self):
        return all(v["q"] == Q_ID for v in self.vistas.values() if v["visible"])

    def disparar(self, angulo, potencia):
        if self.modo == "online" and self.mesa.turno == self.yo:
            b = self.mesa.bolas[0]                  # se manda el tiro (y dónde está la blanca)
            self.con.enviar("tiro", a=angulo, p=potencia, x=b.x, y=b.y)
        self.tirador = self.mesa.turno
        self.mesa.disparar(angulo, potencia)
        self.estado = "rodando"
        self.cargando = False
        self.potencia = 0.0
        self.accion_bot = None
        self.espera = self.frames = 0
        self.hud_sucio = True

    def fin_tiro(self):
        res = self.desafio.resolver() if self.desafio else self.mesa.resolver()
        if self.modo == "online":                   # el que tira manda cómo ha quedado todo
            self.mandar_estado(res)
        self.seguir(res)

    def seguir(self, res):
        """Tras un tiro (o un tiempo agotado): el mensaje y el turno siguiente, o el final."""
        self.mensaje = res["mensaje"]
        self.hud_sucio = True
        if res["fin"]:
            self.terminar(*res["fin"])
        else:
            self.empezar_turno(res["mano"])

    def empezar_turno(self, mano):
        self.cargando = False
        self.potencia = 0.0
        self.accion_bot = None
        self.hud_sucio = True
        if mano:
            self.mesa.devolver_blanca()
            self.estado = "colocando"
            self.colocar_en_raton()
        else:
            self.estado = "apuntando"
            self.apuntar_a_raton()
        if self.modo == "online":
            self.reloj = self.reglas["tiempo"] * FPS
            self.ultima_mira, self.mira_t = None, 0

    def terminar(self, ganador, texto):
        self.estado = "fin"
        self.cargando = False
        self.pendiente = None
        gano = ganador == (self.yo if self.modo == "online" else 0)
        antes = self.libres()
        d = self.datos
        if self.modo == "historia":
            texto = self.premiar_reto(gano, texto)
        elif self.modo == "bot":
            e = d["vs_bot"][CLAVES_NIVEL[self.nivel]]
            e["ganadas" if gano else "perdidas"] += 1
        elif self.modo == "dos":
            d["dos_jugadores"]["partidas"] += 1
            d["dos_jugadores"]["gana_j1" if gano else "gana_j2"] += 1
        else:
            self.apuntar_online(gano)
            texto += "\n¡Has ganado!" if gano else "\nHas perdido."
        self.texto_fin_base = texto + self.aviso_skins(antes)
        self.texto_fin = self.texto_fin_base
        self.fin_ops = self.opciones_fin(gano)
        guardar_datos(self.ruta, d)
        self.hover = None
        self.dibujar_fin()

    def premiar_reto(self, gano, texto):
        """Apunta las estrellas del reto (si se ha superado) y completa el texto final."""
        if not gano:
            return texto + "\nInténtalo otra vez."
        estrellas = self.desafio.estrellas() if self.desafio else 3
        lista = self.datos["historia"]["estrellas"]
        lista[self.nreto] = max(lista[self.nreto], estrellas)
        texto += "\n" + estrellas_texto(estrellas)
        if self.nreto + 1 == len(RETOS):
            texto += "\n¡Eres el nuevo Gran Maestro del Taco Dorado!"
        return texto

    def aviso_skins(self, antes):
        """Texto para las skins que se acaban de desbloquear (o nada)."""
        nuevas = [buscar_skin(cat, i)["nombre"] for cat, i in sorted(self.libres() - antes)]
        if not nuevas:
            return ""
        mas = f" (y {len(nuevas) - 1} más)" if len(nuevas) > 1 else ""
        return f"\n¡Nueva skin: {nuevas[0]}{mas}!"

    def opciones_fin(self, gano):
        """Los botones de la pantalla final, según el modo."""
        if self.modo == "online":
            ops = []
            if self.con is not None and self.con.viva and not self.rival_fuera:
                ops.append(("Revancha ✔" if self.quiero_revancha else "Revancha", self.pedir_revancha))
            return ops + [("Salir al menú", self.dejar_online)]
        if self.modo != "historia":
            return [("Otra partida", lambda: self.empezar(self.modo)), ("Menú", self.mostrar_menu)]
        ops = []
        if gano and self.nreto + 1 < len(RETOS):
            ops.append(("Siguiente reto", lambda: self.mostrar_intro(self.nreto + 1)))
        ops.append(("Repetir", lambda: self.empezar("historia", self.nreto)))
        ops.append(("Mapa", self.mostrar_mapa))
        return ops

    # ---------------------------------------------------------- el bot
    def actualizar_bot(self):
        a = self.accion_bot
        if a is None:
            a = self.accion_bot = {"fase": "pensar", "t": 0}
        a["t"] += 1
        if a["fase"] == "pensar":
            if a["t"] >= 45:
                if self.estado == "colocando":
                    self.bot_colocar()
                ang, fuerza = self.bot.planear()
                a.update(fase="girar", t=0, ang=ang, fuerza=fuerza, ang0=self.angulo)
        elif a["fase"] == "girar":
            k = min(1.0, a["t"] / 40)
            self.angulo = a["ang0"] + diferencia_angulo(a["ang0"], a["ang"]) * k * k * (3 - 2 * k)
            if a["t"] >= 40:
                a.update(fase="cargar", t=0)
        elif a["fase"] == "cargar":
            self.potencia = a["fuerza"] * min(1.0, a["t"] / 40)
            if a["t"] >= 40:
                self.disparar(a["ang"], a["fuerza"])

    def bot_colocar(self):
        if self.mesa.rotura:
            x, y = X0 + random.uniform(100, 190), CY + random.uniform(-70, 70)
        else:
            x, y = self.bot.elegir_posicion()
        self.mesa.colocar_blanca(x, y)
        self.estado = "apuntando"
        self.mensaje = f"Turno de {self.mesa.nombres[self.mesa.turno]}"

    # ---------------------------------------------------------- ratón y teclado
    def al_mover(self, e):
        self.raton = (e.x, e.y)
        if self.estado in PANTALLAS:
            self.actualizar_hover(e.x, e.y)
        elif self.humano_juega():
            if self.estado == "apuntando":
                self.apuntar_a_raton()
            else:
                self.colocar_en_raton()

    def apuntar_a_raton(self):
        b = self.mesa.bolas[0]
        dx, dy = self.raton[0] - b.x, self.raton[1] - b.y
        if math.hypot(dx, dy) > 4 and self.local(self.mesa.turno):
            self.angulo = math.atan2(dy, dx)

    def colocar_en_raton(self):
        if not self.local(self.mesa.turno):
            return
        xmax = self.mesa.xmax_blanca()
        x = limitar(self.raton[0], X0 + R, xmax)
        y = limitar(self.raton[1], Y0 + R, Y1 - R)
        self.mesa.bolas[0].x, self.mesa.bolas[0].y = x, y
        self.pos_valida = self.mesa.posicion_valida(x, y, xmax)

    def al_pulsar(self, e):
        if self.estado in PANTALLAS:
            self.pulsar_boton(e.x, e.y)
        elif self.humano_juega():
            if self.estado == "colocando":
                if self.pos_valida:
                    self.estado = "apuntando"
                    self.mensaje = f"Turno de {self.mesa.nombres[self.mesa.turno]}"
                    self.hud_sucio = True
                    self.apuntar_a_raton()
            else:
                self.empezar_carga()

    def al_soltar(self, e):
        self.soltar_carga()

    def empezar_carga(self):
        self.cargando = True
        self.potencia = 0.0

    def soltar_carga(self):
        if not self.cargando:
            return
        self.cargando = False
        if self.potencia >= 0.05:
            self.disparar(self.angulo, self.potencia)
        else:
            self.potencia = 0.0

    def cancelar_carga(self, e=None):
        self.cargando = False
        self.potencia = 0.0

    def al_tecla(self, e):
        k = e.keysym
        if k == "Escape":
            self.volver_atras()
        elif self.estado == "menu":
            if k == "1":
                self.empezar("bot")
            elif k == "2":
                self.empezar("dos")
            elif k == "3":
                self.mostrar_mapa()
            elif k == "4":
                self.mostrar_skins()
            elif k in ("o", "O"):
                self.abrir_online()
        elif self.estado == "online_reglas":
            if k == "Return":
                self.empezar_anfitrion()
        elif self.estado == "skins":
            self.tecla_skins(k)
        elif self.estado == "intro":
            if k == "Return":
                self.empezar("historia", self.nreto)
        elif self.estado == "fin":
            if k == "Return" and self.fin_ops:
                self.fin_ops[0][1]()
        elif self.estado == "apuntando" and self.humano_juega():
            self.tecla_apuntando(e)
        if k in ("g", "G") and self.mesa is not None and self.guia_permitida():
            self.guia = not self.guia

    def volver_atras(self):
        """Esc: un paso atrás (en la historia, al mapa; en lo demás, al menú)."""
        if self.cargando:
            self.cancelar_carga()
        elif self.con is not None:
            self.salir_online()
        elif self.estado == "menu":
            self.cerrar()
        elif self.estado in ("mapa", "skins"):
            self.mostrar_menu()
        elif self.estado == "intro" or self.modo == "historia":
            self.mostrar_mapa()
        else:
            self.mostrar_menu()

    def tecla_apuntando(self, e):
        k = e.keysym
        if k == "space":
            if self.id_soltar is not None:            # es el "repetir tecla" de Linux, no un soltar de verdad
                self.root.after_cancel(self.id_soltar)
                self.id_soltar = None
            elif not self.cargando:
                self.empezar_carga()
        elif k in ("Left", "Right"):
            paso = 0.002 if e.state & 1 else 0.012    # con Mayús, más fino
            self.angulo += -paso if k == "Left" else paso

    def al_soltar_tecla(self, e):
        if e.keysym == "space" and self.cargando and self.id_soltar is None:
            self.id_soltar = self.root.after(40, self.soltar_espacio)

    def soltar_espacio(self):
        self.id_soltar = None
        self.soltar_carga()

    # ---------------------------------------------------------- menú y botones
    def boton(self, x0, y0, x1, y1, texto, accion, tamano=17, tags=(), activo=False):
        i = len(self.botones)
        c = self.canvas
        encima = self.hover == i
        c.create_rectangle(x0, y0, x1, y1, fill=self.m["boton_on"] if (encima or activo) else self.m["boton"],
                           outline=ORO if (encima or activo) else "#79a58a", width=3, tags=tags)
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=texto, fill="white",
                      font=(FUENTE, tamano, "bold"), tags=tags)
        self.botones.append((x0, y0, x1, y1, accion))

    def pulsar_boton(self, x, y):
        for x0, y0, x1, y1, accion in self.botones:
            if x0 <= x <= x1 and y0 <= y <= y1:
                accion()
                return

    def actualizar_hover(self, x, y):
        nuevo = None
        for i, (x0, y0, x1, y1, _) in enumerate(self.botones):
            if x0 <= x <= x1 and y0 <= y <= y1:
                nuevo = i
        if nuevo != self.hover:
            self.hover = nuevo
            {"menu": self.dibujar_menu, "mapa": self.dibujar_mapa, "intro": self.dibujar_intro,
             "skins": self.dibujar_skins, "online_reglas": self.dibujar_online_reglas,
             "online_espera": self.dibujar_online_espera, "fin": self.dibujar_fin}[self.estado]()

    def mostrar_menu(self):
        self.estado = "menu"
        self.mesa = self.bot = self.desafio = self.reto = None
        self.cargando = False
        self.hover = None
        self.dibujar_menu()

    def mostrar_mapa(self):
        self.estado = "mapa"
        self.mesa = self.bot = self.desafio = self.reto = None
        self.cargando = False
        self.hover = None
        self.dibujar_mapa()

    def mostrar_intro(self, i):
        self.estado = "intro"
        self.nreto = i
        self.hover = None
        self.dibujar_intro()

    def total_estrellas(self):
        return sum(self.datos["historia"]["estrellas"])

    def desbloqueado(self, i):
        return i == 0 or self.datos["historia"]["estrellas"][i - 1] > 0

    def cambiar_nivel(self):
        self.nivel = (self.nivel + 1) % len(NIVELES)
        self.datos["nivel"] = self.nivel
        guardar_datos(self.ruta, self.datos)
        self.dibujar_menu()

    def fondo_pano(self):
        """El fondo de las pantallas de menú: marco de madera y tela verde."""
        c = self.canvas
        c.delete("all")
        self.botones = []
        m = self.m
        c.create_rectangle(0, 0, ANCHO, ALTO, fill=m["fondo"], outline="")
        c.create_rectangle(30, 20, ANCHO - 30, ALTO - 20, fill=m["madera"], outline=m["madera_borde"], width=4)
        c.create_rectangle(52, 42, ANCHO - 52, ALTO - 42, fill=m["pano"], outline=m["caucho"], width=4)

    def dibujar_menu(self):
        c = self.canvas
        self.fondo_pano()
        self.dibujar_bola(170, 128, 8, 34, "deco")
        self.dibujar_bola(790, 128, 0, 34, "deco")
        if red is not None:                                     # arriba a la derecha: jugar online
            self.boton(770, 52, 900, 88, "Online  (O)", self.abrir_online, 13)
        c.create_text(484, 124, text="BILLAR", fill=self.m["caucho_borde"], font=(FUENTE, 60, "bold"))
        c.create_text(480, 120, text="BILLAR", fill="white", font=(FUENTE, 60, "bold"))
        c.create_text(480, 172, text="Bola 8  ·  lisas contra rayadas", fill="#d7f0df", font=(FUENTE, 14))
        self.boton(250, 194, 710, 244, "1 JUGADOR   ·   contra el bot", lambda: self.empezar("bot"))
        self.boton(250, 252, 710, 302, "2 JUGADORES   ·   uno contra otro", lambda: self.empezar("dos"))
        self.boton(250, 310, 710, 360, f"MODO HISTORIA   ·   {self.total_estrellas()} de {3 * len(RETOS)} ★",
                   self.mostrar_mapa)
        self.boton(250, 368, 710, 418, "SKINS   ·   tacos, mesas y bolas", self.mostrar_skins)
        self.boton(250, 428, 560, 470, f"Nivel del bot:  ◀  {NIVELES[self.nivel]}  ▶", self.cambiar_nivel, 13)
        self.boton(572, 428, 710, 470, "Salir", self.cerrar, 13)
        e = self.datos["vs_bot"][CLAVES_NIVEL[self.nivel]]
        dj = self.datos["dos_jugadores"]
        c.create_text(480, 498, fill="white", font=(FUENTE, 12, "bold"),
                      text=f"Hola, {self.usuario}  ·  Contra el bot ({NIVELES[self.nivel]}): "
                           f"{e['ganadas']} ganadas, {e['perdidas']} perdidas")
        c.create_text(480, 519, fill="#d7f0df", font=(FUENTE, 11),
                      text=f"2 jugadores: {dj['partidas']} partidas  (J1 {dj['gana_j1']}  ·  J2 {dj['gana_j2']})"
                           + self.texto_stats_online())
        if self.aviso:
            c.create_text(480, 541, text=self.aviso, fill="#ffd9a0", font=(FUENTE, 11, "bold"))
        ayuda = ["Ratón: apuntar  ·  mantén el clic (o Espacio) para dar fuerza y suelta para tirar",
                 "Flechas ◀ ▶: afinar la puntería  ·  G: línea guía  ·  Esc: volver al menú",
                 "Teclas 1, 2, 3 y 4 para ir rápido" + ("  ·  O: online" if red is not None else "")]
        for i, t in enumerate(ayuda):
            c.create_text(480, 562 + i * 22, text=t, fill="#c3e3cd", font=(FUENTE, 11))

    # ---------------------------------------------------------- modo historia: mapa e introducción
    def dibujar_mapa(self):
        c = self.canvas
        self.fondo_pano()
        c.create_text(480, 92, text="MODO HISTORIA", fill="white", font=(FUENTE, 36, "bold"))
        c.create_text(480, 138, fill="#d7f0df", font=(FUENTE, 13),
                      text=f"El Taco Dorado  ·  {self.total_estrellas()} de {3 * len(RETOS)} estrellas")
        for i in range(len(RETOS)):
            x0, y0 = 70 + (i % 6) * 140, 175 + (i // 6) * 150
            self.nodo(i, x0, y0, x0 + 120, y0 + 130)
        self.boton(380, 500, 580, 548, "Volver", self.mostrar_menu, 14)
        c.create_text(480, 585, text="Supera cada reto para desbloquear el siguiente  ·  Esc: volver",
                      fill="#c3e3cd", font=(FUENTE, 11))

    def nodo(self, i, x0, y0, x1, y1):
        """Un reto en el mapa: número, nombre y estrellas (rojo = duelo, gris = bloqueado)."""
        c = self.canvas
        r = RETOS[i]
        libre = self.desbloqueado(i)
        estrellas = self.datos["historia"]["estrellas"][i]
        encima = libre and self.hover == len(self.botones)
        if not libre:
            fondo = "#26362d"
        elif r["tipo"] == "duelo":
            fondo = "#7a3a2a" if encima else "#5a2a1f"
        else:
            fondo = self.m["boton_on"] if encima else self.m["boton"]
        borde = ORO if encima else "#79a58a" if libre else "#4a5a50"
        c.create_rectangle(x0, y0, x1, y1, fill=fondo, outline=borde, width=3)
        gris, xm = "#6f7f75", (x0 + x1) / 2
        c.create_text(xm, y0 + 26, text=str(i + 1), fill="white" if libre else gris, font=(FUENTE, 24, "bold"))
        c.create_text(xm, y0 + 70, text=r["titulo"], width=108, justify="center",
                      fill="white" if libre else gris, font=(FUENTE, 10, "bold"))
        c.create_text(xm, y0 + 108, text=estrellas_texto(estrellas) if libre else "bloqueado",
                      fill=ORO if estrellas else gris, font=(FUENTE, 15 if libre else 10))
        self.botones.append((x0, y0, x1, y1, (lambda: self.mostrar_intro(i)) if libre else (lambda: None)))

    def dibujar_intro(self):
        c = self.canvas
        r = RETOS[self.nreto]
        duelo = r["tipo"] == "duelo"
        self.fondo_pano()
        c.create_rectangle(130, 110, 830, 560, fill="#12251b", outline=ORO, width=4)
        c.create_text(480, 150, text=f"RETO {self.nreto + 1}" + ("   ·   DUELO" if duelo else ""),
                      fill=ORO, font=(FUENTE, 14, "bold"))
        c.create_text(480, 195, text=r["titulo"], fill="white", font=(FUENTE, 30, "bold"))
        c.create_text(480, 280, text=r["historia"], fill="#d7f0df", width=600, justify="center",
                      font=(FUENTE, 14))
        c.create_text(480, 370, text="Objetivo: " + texto_objetivo(r), fill="white", width=620,
                      justify="center", font=(FUENTE, 14, "bold"))
        detalle = "Gana la partida para superar el reto (★★★)" if duelo else \
            f"Tienes {r['tiros']} tiros  ·  ★★★ si lo logras en {r['par']} o menos"
        c.create_text(480, 418, text=detalle, fill="#9fb8a8", font=(FUENTE, 12))
        self.boton(250, 458, 470, 514, "¡A jugar!", lambda: self.empezar("historia", self.nreto), 15)
        self.boton(490, 458, 710, 514, "Volver", self.mostrar_mapa, 15)
        c.create_text(480, 540, text="Enter: jugar  ·  Esc: volver", fill="#9fb8a8", font=(FUENTE, 10))

    # ---------------------------------------------------------- skins
    def aplicar_skins(self):
        self.skin = {cat: buscar_skin(cat, self.datos["skins"][cat]) for cat in CATEGORIAS}
        self.m = self.skin["mesa"]
        self.canvas.configure(bg=self.m["fondo"])

    def victorias(self):
        """Victorias contra el bot, contando los duelos superados de la historia."""
        d = self.datos
        duelos = sum(1 for i, r in enumerate(RETOS) if r["tipo"] == "duelo" and d["historia"]["estrellas"][i])
        return sum(e["ganadas"] for e in d["vs_bot"].values()) + duelos

    def skin_libre(self, sk):
        if sk["req"] is None:
            return True
        tipo, n = sk["req"]
        return (self.total_estrellas() if tipo == "estrellas" else self.victorias()) >= n

    def libres(self):
        return {(cat, sk["id"]) for cat in CATEGORIAS for sk in SKINS[cat] if self.skin_libre(sk)}

    def mostrar_skins(self):
        self.estado = "skins"
        self.hover = None
        self.dibujar_skins()

    def cambiar_pestana(self, cat):
        self.pestana = cat
        self.hover = None
        self.dibujar_skins()

    def tecla_skins(self, k):
        i = CATEGORIAS.index(self.pestana)
        if k in ("Left", "Right"):
            self.cambiar_pestana(CATEGORIAS[(i + (1 if k == "Right" else -1)) % len(CATEGORIAS)])
        elif k in ("1", "2", "3"):
            self.cambiar_pestana(CATEGORIAS[int(k) - 1])

    def equipar(self, cat, ident):
        self.datos["skins"][cat] = ident
        self.aplicar_skins()
        guardar_datos(self.ruta, self.datos)
        self.dibujar_skins()

    def dibujar_skins(self):
        c = self.canvas
        self.fondo_pano()
        c.create_text(480, 80, text="SKINS", fill="white", font=(FUENTE, 34, "bold"))
        c.create_text(480, 116, fill="#d7f0df", font=(FUENTE, 12),
                      text=f"Tienes {self.total_estrellas()} ★ en la historia y {self.victorias()} "
                           f"{'victoria' if self.victorias() == 1 else 'victorias'} contra el bot")
        for i, cat in enumerate(CATEGORIAS):
            x0 = 225 + i * 175
            self.boton(x0, 134, x0 + 160, 170, NOMBRE_CATEGORIA[cat], lambda cat=cat: self.cambiar_pestana(cat),
                       14, activo=cat == self.pestana)
        for i, sk in enumerate(SKINS[self.pestana]):
            x0, y0 = 85 + (i % 3) * 270, 184 + (i // 3) * 182
            self.tarjeta_skin(sk, x0, y0, x0 + 250, y0 + 170)
        self.boton(380, 556, 580, 596, "Volver", self.mostrar_menu, 14)
        c.create_text(480, 616, text="Clic en una skin para ponértela  ·  ← →: cambiar de pestaña  ·  Esc: volver",
                      fill="#c3e3cd", font=(FUENTE, 11))

    def tarjeta_skin(self, sk, x0, y0, x1, y1):
        """Una skin: vista previa, nombre y si está puesta, libre o bloqueada."""
        c, cat = self.canvas, self.pestana
        libre = self.skin_libre(sk)
        puesta = self.datos["skins"][cat] == sk["id"]
        encima = libre and self.hover == len(self.botones)
        c.create_rectangle(x0, y0, x1, y1, fill=self.m["boton_on"] if encima else self.m["boton"],
                           outline=ORO if (puesta or encima) else "#79a58a", width=4 if puesta else 3)
        vx0, vy0, vx1, vy1 = x0 + 10, y0 + 10, x1 - 10, y0 + 112
        c.create_rectangle(vx0, vy0, vx1, vy1, fill=PANEL, outline="")
        self.vista_previa(cat, sk, vx0, vy0, vx1, vy1)
        if not libre:
            c.create_rectangle(vx0, vy0, vx1, vy1, fill="black", stipple="gray50", outline="")
            self.candado((vx0 + vx1) / 2, (vy0 + vy1) / 2)
        c.create_text((x0 + x1) / 2, y0 + 130, text=sk["nombre"], fill="white" if libre else "#9aa79f",
                      font=(FUENTE, 13, "bold"))
        if puesta:
            estado, color = "✔ Puesta", ORO
        elif libre:
            estado, color = "Clic para ponértela", "#d7f0df"
        else:
            estado, color = texto_requisito(sk["req"]), "#e3cf9a"
        c.create_text((x0 + x1) / 2, y0 + 153, text=estado, fill=color,
                      font=(FUENTE, 10, "bold" if puesta else "normal"))
        accion = (lambda: self.equipar(cat, sk["id"])) if libre else (lambda: None)
        self.botones.append((x0, y0, x1, y1, accion))

    def vista_previa(self, cat, sk, x0, y0, x1, y1):
        if cat == "taco":
            bx, by = x1 - 22, (y0 + y1) / 2 + 12
            self.pintar_taco(bx, by, 0.12, 16, bx - 26 - x0, sk, ())
            self.dibujar_bola(bx, by, 0, 10, ())
        elif cat == "mesa":
            self.mini_mesa(x0 + 14, y0 + 8, x1 - 14, y1 - 8, sk)
        else:
            for fila, nums in enumerate(((0, 1, 2, 3, 4, 8), (9, 10, 11, 12, 13, 14))):
                for i, n in enumerate(nums):
                    self.dibujar_bola(x0 + 30 + i * 34, y0 + 28 + fila * 46, n, 14, (), sk)

    def mini_mesa(self, x0, y0, x1, y1, sk):
        c = self.canvas
        c.create_rectangle(x0, y0, x1, y1, fill=sk["madera"], outline=sk["madera_borde"], width=2)
        c.create_rectangle(x0 + 8, y0 + 8, x1 - 8, y1 - 8, fill=sk["caucho"], outline=sk["caucho_borde"])
        px0, py0, px1, py1 = x0 + 13, y0 + 13, x1 - 13, y1 - 13
        c.create_rectangle(px0, py0, px1, py1, fill=sk["pano"], outline=sk["pano_borde"])
        xs = px0 + (px1 - px0) * 0.25
        c.create_line(xs, py0, xs, py1, fill=sk["linea"])
        xm, ym = (px0 + px1) / 2, (py0 + py1) / 2
        for bx, by in ((px0, py0), (px1, py0), (px0, py1), (px1, py1), (xm, py0 - 1), (xm, py1 + 1)):
            c.create_oval(bx - 6, by - 6, bx + 6, by + 6, fill="#070707", outline="")
        self.dibujar_bola(xs, ym, 0, 6, ())
        for n, dx, dy in ((1, 0, 0), (9, 11, -6), (8, 11, 6)):
            self.dibujar_bola(px0 + (px1 - px0) * 0.68 + dx, ym + dy, n, 6, ())

    def candado(self, x, y):
        c = self.canvas
        c.create_arc(x - 10, y - 24, x + 10, y - 4, start=0, extent=180, style="arc", outline="#e6e6e6", width=4)
        for lado in (-10, 10):
            c.create_line(x + lado, y - 14, x + lado, y - 5, fill="#e6e6e6", width=4)
        c.create_rectangle(x - 15, y - 6, x + 15, y + 16, fill="#e0b43a", outline="#8a6d10", width=2)
        c.create_oval(x - 3, y + 1, x + 3, y + 7, fill="#3a2c05", outline="")
        c.create_rectangle(x - 1.5, y + 5, x + 1.5, y + 12, fill="#3a2c05", outline="")

    # ---------------------------------------------------------- empezar una partida
    def empezar(self, modo, idx=None):
        """modo: "bot", "dos" o "historia" (con idx = número del reto)."""
        self.modo = modo
        self.nreto = idx
        self.reto = RETOS[idx] if idx is not None else None
        duelo = self.reto is not None and self.reto["tipo"] == "duelo"
        nivel = self.reto["nivel"] if duelo else self.nivel
        if modo == "dos":
            nombres = ["Jugador 1", "Jugador 2"]
        elif modo == "bot" or duelo:
            nombres = [self.usuario[:14], f"Bot ({NIVELES[nivel]})"]
        else:
            nombres = [self.usuario[:14], ""]
        self.mesa = Mesa(nombres)
        self.bot = Bot(self.mesa, nivel) if (modo == "bot" or duelo) else None
        self.desafio = None
        if modo == "historia" and not duelo:
            self.mesa.preparar_reto(self.reto)
            self.desafio = Desafio(self.mesa, self.reto)
        self.montar_partida()
        if self.desafio:
            self.mensaje = texto_objetivo(self.reto)
            self.empezar_turno(False)
        else:
            self.mensaje = f"Saca {nombres[0]}: coloca la blanca detrás de la línea y haz clic"
            self.empezar_turno(True)

    def montar_partida(self):
        """Borra la pantalla y dibuja la mesa y las bolas de la partida nueva."""
        self.canvas.delete("all")
        self.botones = []
        self.hover = None
        self.angulo = 0.0
        self.potencia = 0.0
        self.textos = {"msg": None, "ayuda": None, "reloj": None}
        self.efectos = []
        self.dibujar_mesa()
        self.crear_bolas()

    # ---------------------------------------------------------- online (red local)
    def abrir_online(self):
        """El botón «Online» del menú: crear partida o unirse, y luego las reglas (las pone el anfitrión)."""
        if red is None or self.estado != "menu":
            return
        self.aviso = ""
        con, ip = red.dialogo(self.root, "billar", self.usuario, self.datos["ip"])
        if isinstance(ip, str) and ip != self.datos["ip"] and len(ip) <= 60:
            self.datos["ip"] = ip
            guardar_datos(self.ruta, self.datos)
        if con is None:
            return self.dibujar_menu()
        self.con, self.modo = con, "online"
        self.yo = 0 if con.rol == "anfitrion" else 1
        self.entrada_red, self.pendiente = [], None
        self.rival_fuera = self.quiero_revancha = self.quiere_revancha = False
        self.hover = None
        if con.rol == "anfitrion":
            self.estado = "online_reglas"
            self.dibujar_online_reglas()
        else:
            self.estado = "online_espera"
            self.dibujar_online_espera()

    def cambiar_regla(self, clave):
        r = self.reglas_sel
        if clave == "saca":
            r["saca"] = (r["saca"] + 1) % len(OPC_SACA)
        elif clave == "tiempo":
            r["tiempo"] = (r["tiempo"] + 1) % len(TIEMPOS_TURNO)
        else:
            r["guia"] = not r["guia"]
        self.dibujar_online_reglas()

    def dibujar_online_reglas(self):
        """(Anfitrión) Las reglas de la partida online: las decide él y el otro las recibe al empezar."""
        c, r = self.canvas, self.reglas_sel
        self.fondo_pano()
        c.create_text(480, 92, text="PARTIDA ONLINE", fill="white", font=(FUENTE, 36, "bold"))
        c.create_text(480, 140, text=f"Contra {self.con.rival}  ·  Tú eliges las reglas", fill="#d7f0df",
                      font=(FUENTE, 14))
        t = TIEMPOS_TURNO[r["tiempo"]]
        self.boton(250, 180, 710, 232, f"Saca:   ◀  {OPC_SACA[r['saca']]}  ▶", lambda: self.cambiar_regla("saca"), 15)
        self.boton(250, 244, 710, 296, f"Tiempo por turno:   ◀  {f'{t} s' if t else 'Sin límite'}  ▶",
                   lambda: self.cambiar_regla("tiempo"), 15)
        self.boton(250, 308, 710, 360, f"Línea guía:   ◀  {'Sí' if r['guia'] else 'No'}  ▶",
                   lambda: self.cambiar_regla("guia"), 15)
        c.create_text(480, 388, text="Bola 8: lisas contra rayadas. Si se acaba el tiempo, el rival coloca la blanca.",
                      fill="#c3e3cd", font=(FUENTE, 11))
        self.boton(250, 420, 470, 476, "Empezar", self.empezar_anfitrion, 16)
        self.boton(490, 420, 710, 476, "Cancelar", self.dejar_online, 16)
        c.create_text(480, 510, text="Enter: empezar  ·  Esc: cancelar", fill="#9fb8a8", font=(FUENTE, 11))

    def dibujar_online_espera(self):
        """(Invitado) Mientras el anfitrión elige las reglas."""
        c = self.canvas
        self.fondo_pano()
        c.create_text(480, 110, text="PARTIDA ONLINE", fill="white", font=(FUENTE, 36, "bold"))
        c.create_text(480, 200, text=f"Contra {self.con.rival}", fill="#d7f0df", font=(FUENTE, 16, "bold"))
        c.create_text(480, 270, text=f"{self.con.rival} está eligiendo las reglas...", fill=ORO,
                      font=(FUENTE, 18, "bold"))
        c.create_text(480, 310, text="La partida empezará sola en cuanto le dé a «Empezar».", fill="#c3e3cd",
                      font=(FUENTE, 12))
        self.boton(380, 380, 580, 432, "Salir", self.dejar_online, 15)
        c.create_text(480, 470, text="Esc: salir", fill="#9fb8a8", font=(FUENTE, 11))

    def empezar_anfitrion(self):
        """(Anfitrión) Empieza con las reglas elegidas y se las cuenta al otro."""
        if self.con is None or self.con.rol != "anfitrion":
            return
        s = self.reglas_sel
        saca = random.randint(0, 1) if s["saca"] == 2 else s["saca"]     # 0 = el anfitrión
        reglas = {"saca": saca, "tiempo": TIEMPOS_TURNO[s["tiempo"]], "guia": s["guia"],
                  "orden": orden_triangulo()}
        self.con.enviar("empezar", **reglas)
        self.empezar_online(reglas)

    def empezar_online(self, reglas):
        """Una partida online nueva (en los dos ordenadores, con las mismas reglas y el mismo triángulo)."""
        self.reglas = reglas
        anfitrion, invitado = (self.usuario, self.con.rival) if self.yo == 0 else (self.con.rival, self.usuario)
        nombres = [anfitrion[:14], invitado[:14]]
        if nombres[0] == nombres[1]:
            nombres[1] += " (2)"
        self.modo = "online"
        self.mesa = Mesa(nombres, reglas["orden"])
        self.mesa.turno = reglas["saca"]
        self.bot = self.desafio = self.reto = self.nreto = None
        self.pendiente, self.tirador = None, None
        self.quiero_revancha = self.quiere_revancha = False
        self.cita_salir = 0.0
        self.guia = reglas["guia"]
        self.montar_partida()
        quien = "Sacas tú" if reglas["saca"] == self.yo else f"Saca {nombres[reglas['saca']]}"
        self.mensaje = f"{quien}: la blanca se coloca detrás de la línea"
        self.empezar_turno(True)

    def guia_permitida(self):
        return self.modo != "online" or self.reglas is None or self.reglas["guia"]

    def actualizar_online(self):
        """En pleno turno: el reloj, y (en mi turno) contarle al rival dónde apunto."""
        if self.reglas["tiempo"]:
            self.reloj = max(0, self.reloj - 1)
            if self.reloj == 0 and self.mesa.turno == self.yo:
                return self.tiempo_agotado()
        if self.mesa.turno != self.yo:
            return
        self.mira_t += 1
        if self.mira_t >= 4:                        # unas 15 veces por segundo, y solo si cambia
            self.mira_t = 0
            b = self.mesa.bolas[0]
            m = (round(self.angulo, 3), round(self.potencia, 2), round(b.x, 1), round(b.y, 1),
                 self.estado == "colocando")
            if m != self.ultima_mira:
                self.ultima_mira = m
                self.con.enviar("mira", a=m[0], p=m[1], x=m[2], y=m[3], c=m[4])

    def tiempo_agotado(self):
        """Se me ha acabado el tiempo: pierdo el turno y el rival coloca la blanca."""
        self.cancelar_carga()
        n, otro = self.mesa.nombres, 1 - self.yo
        self.mesa.turno = otro
        res = {"fin": None, "mano": True,
               "mensaje": f"Se acabó el tiempo de {n[self.yo]}. {n[otro]} coloca la blanca donde quiera."}
        self.mandar_estado(res)
        self.seguir(res)

    def mandar_estado(self, res):
        self.con.enviar("estado", mensaje=res["mensaje"], mano=res["mano"], fin=res["fin"], **self.mesa.foto())

    def aplicar_estado(self):
        """Copia el estado final que ha mandado el rival y sigue (turno siguiente o final)."""
        msg, self.pendiente = self.pendiente, None
        self.mesa.parar_todo()
        try:
            self.mesa.poner_foto(msg)
            fin = msg["fin"]
            res = {"fin": None if fin is None else (int(fin[0]), str(fin[1])),
                   "mensaje": str(msg["mensaje"]), "mano": bool(msg["mano"])}
        except (KeyError, TypeError, ValueError, IndexError):
            return self.dejar_online("Ha llegado algo raro del otro ordenador. Se ha cortado la partida.")
        self.estado = "apuntando"                   # (ya no rueda: las bolas se ponen en su sitio sin girar)
        self.seguir(res)

    def procesar_red(self):
        """Lee lo que ha mandado el rival y lo aplica cuando se puede (sin bloquear nada)."""
        con = self.con
        self.entrada_red.extend(con.recibir())
        while self.entrada_red and self.con is con:
            msg = self.entrada_red[0]
            try:
                listo = self.aplicar_mensaje(msg)
            except (KeyError, TypeError, ValueError, IndexError):
                listo = True                        # un mensaje raro: se ignora
            if not listo:
                break                               # ahora no se puede (está rodando un tiro): luego
            if self.entrada_red and self.entrada_red[0] is msg:
                self.entrada_red.pop(0)

    def aplicar_mensaje(self, msg):
        """Devuelve False si el mensaje tiene que esperar."""
        t = msg.get("t")
        if t == "_desconectado":
            return self.rival_se_fue()
        if t == "empezar":
            reglas = reglas_validas(msg)
            if self.yo == 1 and reglas and self.estado in ("online_espera", "fin"):
                self.empezar_online(reglas)
            return True
        if t == "revancha":
            self.quiere_revancha = True
            self.mirar_revancha()
            return True
        if t == "abandono":
            if self.estado in JUGANDO:
                self.terminar(self.yo, f"{self.con.rival} ha abandonado la partida.")
            return True
        if self.estado not in JUGANDO:
            return True
        remoto = self.mesa.turno != self.yo
        if t == "mira":
            if remoto and self.estado != "rodando" and self.pendiente is None:
                self.ver_mira(msg)
            return True
        if t == "tiro":
            if self.estado == "rodando" or self.pendiente is not None:
                return False
            if remoto:
                b = self.mesa.bolas[0]
                b.x, b.y, b.activa = float(msg["x"]), float(msg["y"]), True
                self.angulo = float(msg["a"])
                self.disparar(self.angulo, float(msg["p"]))
            return True
        if t == "estado":
            if self.estado == "rodando":
                if self.tirador != self.yo:         # se aplica cuando aquí se pare (o al rato)
                    self.pendiente, self.pend_t = msg, 0
                return True
            if remoto:                              # por ejemplo, se le acabó el tiempo
                self.pendiente = msg
                self.aplicar_estado()
        return True

    def ver_mira(self, msg):
        """Lo que hace el rival en su turno: dónde pone la blanca, hacia dónde apunta y con qué fuerza."""
        b = self.mesa.bolas[0]
        b.x, b.y = float(msg["x"]), float(msg["y"])
        self.angulo, self.potencia = float(msg["a"]), float(msg["p"])
        if self.estado == "colocando" and not msg["c"]:
            self.estado = "apuntando"
            self.mensaje = f"Turno de {self.mesa.nombres[self.mesa.turno]}"
            self.hud_sucio = True

    def rival_se_fue(self):
        rival = self.con.rival
        self.rival_fuera = True
        if self.estado in ("online_reglas", "online_espera"):
            self.dejar_online(f"{rival} se ha ido. Puedes crear otra partida con «Online».")
        elif self.estado in JUGANDO:
            self.terminar(self.yo, f"Se ha perdido la conexión con {rival}.")
        elif self.estado == "fin":
            self.refrescar_fin()
        return True

    def pedir_revancha(self):
        if self.quiero_revancha or self.rival_fuera or not self.con.viva:
            return
        self.quiero_revancha = True
        self.con.enviar("revancha")
        self.mirar_revancha()

    def mirar_revancha(self):
        """Si los dos la quieren, el anfitrión empieza otra partida (sacando el que no sacó)."""
        if self.quiero_revancha and self.quiere_revancha and self.yo == 0 and self.reglas:
            reglas = dict(self.reglas, saca=1 - self.reglas["saca"], orden=orden_triangulo())
            self.con.enviar("empezar", **reglas)
            return self.empezar_online(reglas)
        if self.estado == "fin":
            self.refrescar_fin()

    def refrescar_fin(self):
        """La pantalla final online: quién quiere revancha y si el rival sigue ahí."""
        rival = self.con.rival if self.con else "Tu rival"
        if self.rival_fuera or not (self.con and self.con.viva):
            extra = f"\n{rival} se ha ido."
        elif self.quiero_revancha and self.quiere_revancha:
            extra = "\nPreparando la revancha..."
        elif self.quiero_revancha:
            extra = f"\nEsperando a {rival}..."
        elif self.quiere_revancha:
            extra = f"\n¡{rival} quiere la revancha!"
        else:
            extra = ""
        self.texto_fin = self.texto_fin_base + extra
        self.fin_ops = self.opciones_fin(False)
        self.hover = None
        self.dibujar_fin()

    def salir_online(self):
        """Esc o salir: en plena partida es abandonar (y se pide pulsar otra vez para confirmar)."""
        if self.estado in JUGANDO and self.con.viva:
            ahora = time.monotonic()
            if ahora - self.cita_salir > 4.0:
                self.cita_salir = ahora
                self.mensaje = "Si sales, abandonas y pierdes. Pulsa Esc otra vez para salir."
                return
            self.con.enviar("abandono")
            self.apuntar_online(False)
            return self.dejar_online("Has abandonado la partida online.")
        self.dejar_online()

    def dejar_online(self, aviso=""):
        """Cierra la conexión y vuelve al menú de siempre."""
        if self.con is not None:
            self.con.cerrar()
        self.con, self.reglas = None, None
        self.entrada_red, self.pendiente = [], None
        self.quiero_revancha = self.quiere_revancha = False
        self.modo, self.guia = "bot", True
        guardar_datos(self.ruta, self.datos)
        self.mostrar_menu()
        if aviso:
            self.aviso = aviso
            self.dibujar_menu()

    def apuntar_online(self, gano):
        o = self.datos["online"]
        o["partidas"] += 1
        o["ganadas" if gano else "perdidas"] += 1
        guardar_datos(self.ruta, self.datos)

    def texto_stats_online(self):
        o = self.datos["online"]
        return f"  ·  Online: {o['ganadas']} ganadas, {o['perdidas']} perdidas" if o["partidas"] else ""

    # ---------------------------------------------------------- dibujo de la mesa (una sola vez)
    def dibujar_mesa(self):
        c, m = self.canvas, self.m
        c.create_rectangle(0, 0, ANCHO, ALTO, fill=m["fondo"], outline="")
        c.create_rectangle(X0 - 52, Y0 - 52, X1 + 52, Y1 + 52, fill=m["madera"], outline=m["madera_borde"], width=3)
        c.create_rectangle(X0 - 18, Y0 - 18, X1 + 18, Y1 + 18, fill=m["caucho"], outline=m["caucho_borde"], width=2)
        c.create_rectangle(X0, Y0, X1, Y1, fill=m["pano"], outline=m["pano_borde"], width=2)
        c.create_line(X_SALIDA, Y0, X_SALIDA, Y1, fill=m["linea"])                # línea de saque
        c.create_oval(X_PIE - 3, CY - 3, X_PIE + 3, CY + 3, fill=m["pano_borde"], outline="")
        for px, py, pr, _ in BOLSILLOS:
            c.create_oval(px - pr + 2, py - pr + 2, px + pr - 2, py + pr - 2, fill="#070707", outline="#2a1a0c")
        if self.reto and self.reto.get("bolsillos"):
            self.dibujar_destinos()
        for k in range(1, 8):                                                    # diamantes de las bandas
            if k != 4:
                x = X0 + (X1 - X0) * k / 8
                self.diamante(x, Y0 - 35)
                self.diamante(x, Y1 + 35)
        for k in range(1, 4):
            y = Y0 + (Y1 - Y0) * k / 4
            self.diamante(X0 - 35, y)
            self.diamante(X1 + 35, y)
        c.create_text(ANCHO / 2, 610, text="", fill="white", font=(FUENTE, 13, "bold"), tags="msg")
        c.create_text(ANCHO / 2, 631, text="", fill="#9fb8a8", font=(FUENTE, 10), tags="ayuda")
        c.create_text(288, 658, text="FUERZA", fill="#c3e3cd", font=(FUENTE, 10, "bold"), anchor="e")
        c.create_text(684, 658, text="", fill=ORO, font=(FUENTE, 12, "bold"), anchor="w", tags="reloj")
        self.hud_sucio = True

    def dibujar_destinos(self):
        """Marca en dorado los bolsillos del reto, con la bola que tiene que entrar por cada uno."""
        c = self.canvas
        for n, idx in self.reto["bolsillos"].items():
            px, py, pr, _ = BOLSILLOS[idx]
            c.create_oval(px - pr - 3, py - pr - 3, px + pr + 3, py + pr + 3, outline=ORO, width=3)
            d = math.hypot(CX - px, CY - py)
            self.dibujar_bola(px + (CX - px) / d * 48, py + (CY - py) / d * 48, n, 9, "marca")

    def diamante(self, x, y):
        self.canvas.create_polygon(x, y - 4, x + 4, y, x, y + 4, x - 4, y, fill=self.m["diamante"], outline="")

    def dibujar_bola(self, x, y, num, radio, tags, skin=None):
        """Una bola quieta y recta (para menús, marcador y vistas previas)."""
        c = self.canvas
        sk = skin or self.skin["bolas"]
        base = sk["blanca"] if (num == 0 or num > 8) else color_bola(num, sk["colores"])
        c.create_oval(x - radio, y - radio, x + radio, y + radio, fill=base, outline="#0b0b0b", tags=tags)
        if num > 8:
            puntos = []
            for px, py in BANDA:
                puntos += [x + px * radio, y + py * radio]
            c.create_polygon(puntos, fill=color_bola(num, sk["colores"]), outline="", tags=tags)
        if num > 0:
            r2 = radio * 0.46
            c.create_oval(x - r2, y - r2, x + r2, y + r2, fill=sk["circulo"], outline="", tags=tags)
            if radio >= 8:
                c.create_text(x, y, text=str(num), fill=sk["texto"], tags=tags,
                              font=(FUENTE, max(7, int(radio * 0.62)), "bold"))
        elif sk["punto"] and radio >= 8:
            r3 = radio * 0.24
            c.create_oval(x - r3, y - r3, x + r3, y + r3, fill=sk["punto"], outline="", tags=tags)
        h = radio * 0.2                                     # el brillo
        c.create_oval(x - radio * 0.66, y - radio * 0.66, x - radio * 0.66 + h * 1.2, y - radio * 0.66 + h,
                      fill="#ffffff", outline="", tags=tags)

    def crear_bolas(self):
        self.vistas = {b.num: self.crear_vista(b.num) for b in self.mesa.bolas}
        self.mover_bolas()

    def crear_vista(self, n):
        """Las piezas de una bola que rueda: color, franja (2 casquetes blancos), círculo, número,
        brillo y borde. Se crean una vez y luego solo se cambian sus coordenadas."""
        c, sk = self.canvas, self.skin["bolas"]
        tags = ("bola", f"b{n}")
        vacio = (0, 0, 0, 0, 0, 0)
        color = sk["blanca"] if n == 0 else color_bola(n, sk["colores"])
        ids = {"base": c.create_oval(0, 0, 0, 0, fill=color, outline="", tags=tags)}
        if n > 8:
            for k in ("cap1", "cap2"):
                ids[k] = c.create_polygon(vacio, fill=sk["blanca"], outline="", tags=tags)
        if n > 0:
            ids["circ"] = c.create_polygon(vacio, fill=sk["circulo"], outline="", tags=tags)
            ids["num"] = c.create_text(0, 0, text=str(n), fill=sk["texto"], font=(FUENTE, 7, "bold"), tags=tags)
        elif sk["punto"]:
            ids["punto"] = c.create_polygon(vacio, fill=sk["punto"], outline="", tags=tags)
        ids["brillo"] = c.create_oval(0, 0, 0, 0, fill="#ffffff", outline="", tags=tags)
        ids["borde"] = c.create_oval(0, 0, 0, 0, outline="#0b0b0b", tags=tags)
        return {"ids": ids, "q": Q_ID, "x": None, "y": None, "visible": None, "partes": {}, "tam": 7}

    # ---------------------------------------------------------- dibujo en cada paso
    def dibujar(self):
        c = self.canvas
        self.mover_bolas()
        self.dibujar_chispas()
        c.delete("efimero")
        if self.estado == "apuntando":
            self.dibujar_guia()
            self.dibujar_taco()
        elif self.estado == "colocando":
            self.dibujar_colocacion()
        if self.desafio and self.estado != "fin":
            self.dibujar_marcas()
        self.dibujar_potencia()
        if self.hud_sucio:
            self.dibujar_hud()
            self.hud_sucio = False
        self.poner_texto("msg", self.mensaje)
        self.poner_texto("ayuda", self.texto_ayuda())
        self.poner_texto("reloj", self.texto_reloj())
        c.tag_lower("efimero", "bola")
        for tag in ("msg", "ayuda", "reloj"):      # los textos de abajo, siempre por encima del taco
            c.tag_raise(tag)
        if self.estado == "fin":                    # la pantalla final siempre por encima
            c.tag_raise("fin")

    def poner_texto(self, tag, texto):
        if self.textos[tag] != texto:
            self.textos[tag] = texto
            self.canvas.itemconfigure(tag, text=texto)

    def texto_reloj(self):
        if self.modo != "online" or not self.reglas["tiempo"] or self.estado not in ("colocando", "apuntando"):
            return ""
        return f"⏱ {math.ceil(self.reloj / FPS)} s"

    def texto_ayuda_online(self):
        rival = self.mesa.nombres[1 - self.yo]
        if self.estado == "rodando":
            return "Las bolas ruedan..."
        if self.mesa.turno != self.yo:
            accion = "colocando la blanca" if self.estado == "colocando" else "apuntando"
            return f"Mueve {rival}: está {accion}...  ·  Esc: abandonar"
        if self.estado == "colocando":
            return "TU TURNO  ·  Mueve el ratón y haz clic para colocar la blanca  ·  Esc: abandonar"
        guia = "  ·  G: guía" if self.guia_permitida() else ""
        return f"TU TURNO  ·  Ratón: apuntar  ·  clic mantenido o Espacio: fuerza  ·  ← →: afinar{guia}  ·  Esc: abandonar"

    def texto_ayuda(self):
        if self.modo == "online":
            return self.texto_ayuda_online()
        bot = self.es_bot(self.mesa.turno)
        if self.estado == "colocando":
            return "El bot está colocando la blanca..." if bot else "Mueve el ratón y haz clic para colocar la blanca"
        if self.estado == "apuntando":
            if bot:
                return "El bot está apuntando..."
            atras = "mapa" if self.modo == "historia" else "menú"
            return ("Ratón: apuntar  ·  clic mantenido o Espacio: fuerza (suelta para tirar)  ·  ← →: afinar  ·  "
                    f"G: guía  ·  Esc: {atras}")
        return "Las bolas ruedan..." if self.estado == "rodando" else ""

    def mover_bolas(self):
        """Mueve cada bola, la hace rodar según lo que ha avanzado y, si está parada, la endereza."""
        rodando = self.estado == "rodando"
        for b in self.mesa.bolas:
            v = self.vistas[b.num]
            if b.activa != v["visible"]:
                self.canvas.itemconfigure(f"b{b.num}", state="normal" if b.activa else "hidden")
                v["visible"] = b.activa
                if b.activa:                                    # vuelve a la mesa: recta
                    v["q"], v["x"], v["partes"] = Q_ID, None, {}
            if not b.activa:
                continue
            cambio = v["x"] is None
            if not cambio and (b.x != v["x"] or b.y != v["y"]):
                if rodando:
                    v["q"] = q_rodar(v["q"], b.x - v["x"], b.y - v["y"])
                cambio = True
            if b.quieta() and v["q"] != Q_ID:
                v["q"] = q_enderezar(v["q"])
                cambio = True
            if cambio:
                v["x"], v["y"] = b.x, b.y
                self.pintar_vista(v)

    def pintar_vista(self, v):
        c, ids, x, y, q = self.canvas, v["ids"], v["x"], v["y"], v["q"]
        c.coords(ids["base"], x - R, y - R, x + R, y + R)
        c.coords(ids["borde"], x - R, y - R, x + R, y + R)
        h = R * 0.2                                           # el brillo no gira: es la luz
        c.coords(ids["brillo"], x - R * 0.66, y - R * 0.66, x - R * 0.66 + h * 1.2, y - R * 0.66 + h)
        if "cap1" in ids:
            a = q_rot(q, (0.0, 1.0, 0.0))                     # eje de la franja
            self.poner_casquete(v, "cap1", a, ANCHO_FRANJA)
            self.poner_casquete(v, "cap2", (-a[0], -a[1], -a[2]), ANCHO_FRANJA)
        p = q_rot(q, (0.0, 0.0, 1.0))                         # hacia dónde mira el número
        if "circ" in ids:
            self.poner_casquete(v, "circ", p, TAM_CIRCULO)
            self.poner_numero(v, p)
        if "punto" in ids:
            self.poner_casquete(v, "punto", p, 0.97)

    def poner_casquete(self, v, clave, a, w):
        pts = casquete(a, w)
        if pts:
            x, y = v["x"], v["y"]
            self.canvas.coords(v["ids"][clave], *[k for px, py in pts for k in (x + px * R, y + py * R)])
        self.mostrar_parte(v, clave, bool(pts))

    def poner_numero(self, v, p):
        """El número va con su círculo; se achica al irse hacia el borde y se esconde por detrás."""
        se_ve = p[2] > 0.45
        if se_ve:
            self.canvas.coords(v["ids"]["num"], v["x"] + p[0] * R, v["y"] + p[1] * R)
            tam = max(5, round(7 * (0.55 + 0.45 * p[2])))
            if tam != v["tam"]:
                v["tam"] = tam
                self.canvas.itemconfigure(v["ids"]["num"], font=(FUENTE, tam, "bold"))
        self.mostrar_parte(v, "num", se_ve)

    def mostrar_parte(self, v, clave, si):
        if v["partes"].get(clave) != si:
            v["partes"][clave] = si
            self.canvas.itemconfigure(v["ids"][clave], state="normal" if si else "hidden")

    def dibujar_chispas(self):
        """Un pequeño destello donde chocan dos bolas."""
        c = self.canvas
        c.delete("chispa")
        for x, y, f in self.mesa.choques:
            self.efectos.append([x, y, min(1.0, f / 12), 0])
        self.mesa.choques.clear()
        vivos = []
        for e in self.efectos:
            e[3] += 1
            t = e[3] / 12
            if t >= 1:
                continue
            vivos.append(e)
            x, y, f = e[0], e[1], e[2]
            r = 3 + (8 + 12 * f) * t
            color = ("#ffffff", "#fff6cf", "#ffe58a", "#e8cf7a")[min(3, int(t * 4))]
            c.create_oval(x - r, y - r, x + r, y + r, outline=color, width=2, tags="chispa")
            for k in range(4):
                a = k * math.pi / 2 + 0.6
                c.create_line(x + math.cos(a) * r * 1.1, y + math.sin(a) * r * 1.1,
                              x + math.cos(a) * (r * 1.1 + 4), y + math.sin(a) * (r * 1.1 + 4),
                              fill=color, width=2, tags="chispa")
        self.efectos = vivos[-30:]

    def dibujar_guia(self):
        if not self.guia or not self.guia_permitida() or not self.local(self.mesa.turno):
            return
        c = self.canvas
        b = self.mesa.bolas[0]
        t, golpe = self.mesa.sondear(b.x, b.y, self.angulo)
        ca, sa = math.cos(self.angulo), math.sin(self.angulo)
        fx, fy = b.x + ca * t, b.y + sa * t
        c.create_line(b.x, b.y, fx, fy, fill="#ffffff", dash=(6, 5), tags="efimero")
        if golpe is None:
            return
        c.create_oval(fx - R, fy - R, fx + R, fy + R, outline="#ffffff", tags="efimero")
        d = math.hypot(golpe.x - fx, golpe.y - fy) or 1.0
        nx, ny = (golpe.x - fx) / d, (golpe.y - fy) / d
        c.create_line(golpe.x, golpe.y, golpe.x + nx * 70, golpe.y + ny * 70,
                      fill="#ffe27a", width=2, tags="efimero")            # hacia dónde saldrá la bola
        pe = ca * nx + sa * ny
        tx, ty = ca - pe * nx, sa - pe * ny                                # y hacia dónde se desvía la blanca
        m = math.hypot(tx, ty)
        if m > 0.08:
            c.create_line(fx, fy, fx + tx / m * 50 * m, fy + ty / m * 50 * m,
                          fill="#9be7ff", width=2, tags="efimero")

    def dibujar_taco(self):
        b = self.mesa.bolas[0]
        d0 = R + 5 + self.potencia * 80                                    # se echa atrás al cargar
        self.pintar_taco(b.x, b.y, self.angulo, d0, 320, self.skin["taco"], "efimero")

    def pintar_taco(self, x, y, ang, d0, largo, sk, tags):
        """Un taco que apunta en la dirección ang hacia (x, y), con su punta a d0 píxeles."""
        c = self.canvas
        ca, sa = math.cos(ang), math.sin(ang)

        def tramo(da, db, color, borde=""):
            pts = []
            for d, lado in ((da, 1), (db, 1), (db, -1), (da, -1)):
                w = (2.2 + 3.3 * (d - d0) / largo) * lado                   # más gordo hacia el mango
                pts += [x - ca * d - sa * w, y - sa * d + ca * w]
            c.create_polygon(pts, fill=color, outline=borde, tags=tags)

        fin = d0 + largo * 0.62
        tramo(d0, d0 + largo, sk["cuerpo"], sk["borde"])
        if sk["rayas"]:
            d = d0 + 14
            while d < fin - 10:
                tramo(d, min(d + 9, fin), sk["rayas"])
                d += 20
        tramo(fin, d0 + largo, sk["mango"], sk["mango_borde"])
        if sk["anillo"]:
            tramo(fin - 4, fin + 2, sk["anillo"])
            tramo(d0 + largo - 16, d0 + largo - 11, sk["anillo"])
        tramo(d0, d0 + 8, sk["punta"])

    def dibujar_marcas(self):
        """Un aro dorado alrededor de las bolas que faltan por meter."""
        for n in self.desafio.pendientes:
            b = self.mesa.bolas[n]
            if b.activa:
                self.canvas.create_oval(b.x - R - 4, b.y - R - 4, b.x + R + 4, b.y + R + 4,
                                        outline=ORO, width=2, tags="efimero")

    def dibujar_colocacion(self):
        b = self.mesa.bolas[0]
        color = "#ffffff" if (self.pos_valida or not self.local(self.mesa.turno)) else "#ff4d4d"
        self.canvas.create_oval(b.x - R - 4, b.y - R - 4, b.x + R + 4, b.y + R + 4,
                                outline=color, width=3, tags="efimero")

    def dibujar_potencia(self):
        c = self.canvas
        x0, x1, y0, y1 = 300, 660, 650, 666
        c.create_rectangle(x0, y0, x1, y1, fill="#0c1a12", outline="#79a58a", width=2, tags="efimero")
        if self.potencia > 0.005:
            c.create_rectangle(x0 + 2, y0 + 2, x0 + 2 + (x1 - x0 - 4) * self.potencia, y1 - 2,
                               fill=color_fuerza(self.potencia), outline="", tags="efimero")

    def dibujar_hud_reto(self):
        c = self.canvas
        c.delete("hud")
        r, d = self.reto, self.desafio
        c.create_rectangle(28, 10, 460, 80, fill=PANEL, outline=ORO, width=3, tags="hud")
        c.create_text(42, 32, text=f"Reto {self.nreto + 1}: {r['titulo']}", anchor="w", fill="white",
                      font=(FUENTE, 15, "bold"), tags="hud")
        c.create_text(42, 58, text=f"Tiros: {d.tiros} de {r['tiros']}   ·   ★★★ en {r['par']} o menos",
                      anchor="w", fill="#b8c7bd", font=(FUENTE, 11), tags="hud")
        c.create_rectangle(500, 10, 932, 80, fill=PANEL, outline=APAGADO, width=2, tags="hud")
        c.create_text(514, 28, text=texto_objetivo(r), anchor="w", fill="white",
                      font=(FUENTE, 11, "bold"), tags="hud")
        c.create_text(514, 57, text="Te faltan:", anchor="w", fill="#b8c7bd", font=(FUENTE, 11), tags="hud")
        for i, n in enumerate(d.pendientes):
            self.dibujar_bola(598 + i * 24, 57, n, 9, "hud")

    def dibujar_hud(self):
        if self.desafio:
            return self.dibujar_hud_reto()
        c = self.canvas
        c.delete("hud")
        m = self.mesa
        for j in (0, 1):
            x0 = 28 if j == 0 else 500
            x1, y0, y1 = x0 + 432, 10, 80
            activo = m.turno == j and self.estado != "fin"
            c.create_rectangle(x0, y0, x1, y1, fill=PANEL, outline=ORO if activo else APAGADO,
                               width=4 if activo else 2, tags="hud")
            tu = "  (tú)" if self.modo == "online" and j == self.yo else ""
            c.create_text(x0 + 14, y0 + 22, text=m.nombres[j] + tu, anchor="w", fill="white",
                          font=(FUENTE, 15, "bold"), tags="hud")
            g = m.grupos[j]
            if g is None:
                texto = "Mesa abierta"
            else:
                rango = range(1, 8) if g == LISAS else range(9, 16)
                texto = "¡Ahora la bola 8!" if all(not m.bolas[n].activa for n in rango) \
                    else NOMBRE_GRUPO[g].capitalize()
            c.create_text(x0 + 14, y0 + 49, text=texto, anchor="w", fill="#b8c7bd",
                          font=(FUENTE, 11), tags="hud")
            if g is not None:
                for i, n in enumerate(rango):
                    sx, sy = x1 - 157 + i * 22, y0 + 35
                    if m.bolas[n].activa:
                        c.create_oval(sx - 8, sy - 8, sx + 8, sy + 8, outline="#5d6c64", tags="hud")
                    else:
                        self.dibujar_bola(sx, sy, n, 9, "hud")

    # ---------------------------------------------------------- pantalla de fin de partida
    def dibujar_fin(self):
        c = self.canvas
        c.delete("fin")
        self.botones = []
        c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50", outline="", tags="fin")
        c.create_rectangle(220, 200, 740, 470, fill="#12251b", outline=ORO, width=4, tags="fin")
        c.create_text(480, 280, text=self.texto_fin, fill="white", width=460, justify="center",
                      font=(FUENTE, 18, "bold"), tags="fin")
        n = len(self.fin_ops)
        ancho = (460 - 16 * (n - 1)) / n
        for i, (texto, accion) in enumerate(self.fin_ops):
            x0 = 250 + i * (ancho + 16)
            self.boton(x0, 380, x0 + ancho, 436, texto, accion, 15 if n < 3 else 13, "fin")
        atras = "mapa" if self.modo == "historia" else "salir al menú" if self.modo == "online" else "menú"
        c.create_text(480, 452, text=f"Enter: {self.fin_ops[0][0].lower()}  ·  Esc: {atras}",
                      fill="#9fb8a8", font=(FUENTE, 10), tags="fin")


# ============================================================== PRINCIPAL
def main():
    juego = Juego(leer_usuario())
    juego.root.mainloop()


if __name__ == "__main__":
    main()