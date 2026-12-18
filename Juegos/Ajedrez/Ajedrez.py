# -*- coding: utf-8 -*-
"""
AJEDREZ  -  partida rápida e historia
=====================================
Pantalla principal (clic, flechas + Enter, o teclas 1, 2 y 3):
    1) Partida rápida -> eliges modo (contra el bot o 2 jugadores), color, dificultad y reloj:
       el tiempo de cada jugador (puede ser distinto) y los segundos que se suman en cada jugada.
    2) Historia -> tu carrera: de novato en el club del barrio a Gran Maestro. 10 partidas en 4 capítulos
       (Novato, Primer torneo oficial, Volviéndose profesional y Gran Maestro). Los primeros rivales
       cometen muchos errores y los últimos son muy duros. Si acabas la historia, ¡se desbloquea el nivel Maestro!
    3) Aspecto -> eliges el estilo de las piezas y del tablero (con su mesa).
    Online -> contra otro ordenador de la red: el que crea la partida elige colores, el tiempo de cada uno
       (puede ser distinto) y el incremento.
Si cierras a mitad de partida, la tienes en "Continuar partida".
Mientras juegas, el ordenador ya va analizando tus jugadas (con otros núcleos, sin frenar el juego).
Al acabar cada partida puedes pulsar "Revisar partida": el ordenador analiza todas las jugadas y te dice
cuáles fueron brillantes (!!), grandes (!) o las mejores, y dónde te equivocaste y por qué, como en las webs.

Se abre con:   python3 ajedrez.py --usuario NOMBRE
Tu progreso se guarda en  partidas/NOMBRE.json  (cada jugada, al acabar y al cerrar).

Controles
    Online               mientras tu rival piensa, puedes preparar una o varias jugadas seguidas (cada vez que
                         él mueve, se juega la primera); clic derecho las quita
    Clic en una pieza    la selecciona y enseña dónde puede ir
    Clic en un destino   mueve la pieza (al llegar al final, el peón se corona)
    U                    deshacer la última jugada (contra el bot, deshace las dos; en la Historia, 3 veces)
    F                    girar el tablero
    Esc                  volver atrás
    Menús                flechas arriba/abajo para moverte, izquierda/derecha para cambiar, Enter

Reglas: todas las del ajedrez (enroque, al paso, coronación, jaque mate, ahogado)
y tablas por triple repetición, 50 movimientos o falta de material.
"""

import concurrent.futures as cf
import json
import math
import multiprocessing as mp
import os
import random
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

try:
    import red                  # red.py (junto a Juegos.py): lo usa el modo online en red local
except ImportError:
    red = None

# ============================================================== CONSTANTES
ANCHO, ALTO = 940, 680
FPS = 60
FUENTE = "Helvetica"

LADO = 70                       # lado de una casilla
TX, TY = 50, 60                 # esquina de arriba a la izquierda del tablero
DURACION_ANIM = 14              # pasos (de 1/60 s) que dura el deslizamiento de una pieza
ESPERA_BOT = 25                 # el bot espera un poco para que se vea bien su jugada

# colores
FONDO = "#262421"
PANEL = "#302e2b"
APAGADO = "#5a5651"
ORO = "#ffd23f"
TEXTO = "#f2efe8"
TEXTO_SUAVE = "#a9a39a"
LUZ, OSCURO = "#f0d9b5", "#b58863"         # los tableritos de los escenarios
JAQUE = "#e8584f"
PUNTO = "#5d7a46"
# ============================================================== DATOS
NIVELES = ["Fácil", "Normal", "Difícil", "Maestro"]
CLAVES_NIVEL = ["facil", "normal", "dificil", "maestro"]
NIVEL_MAESTRO = 3                       # se desbloquea al acabar la historia
# lo que hace el bot en cada nivel: (jugadas por delante, segundos como mucho, despiste en centésimas de peón)
PARAMS_NIVEL = [(1, 1.0, 140), (2, 2.0, 25), (4, 4.0, 0), (6, 10.0, 0)]
DESCRIPCION_NIVEL = ["Se despista mucho: ideal para aprender.", "Juega bien, pero se equivoca a veces.",
                     "Piensa varias jugadas por delante.", "El más fuerte: puede pensar hasta 10 segundos."]
MODOS = ["Contra el bot", "2 jugadores"]
# estilos de las piezas: para blancas (w) y negras (b): relleno, borde, detalles y, si tiene, brillo
ESTILOS_PIEZAS = [
    {"nombre": "Clásico", "w": ("#fbfaf3", "#1c1c1c", "#1c1c1c"), "b": ("#46433f", "#0c0c0c", "#d8d8d8")},
    {"nombre": "Madera", "w": ("#f6e2bd", "#5a3a14", "#5a3a14"), "b": ("#3d1f0e", "#120700", "#e8c48a")},
    {"nombre": "Hielo y fuego", "w": ("#a8dcff", "#173f5c", "#173f5c"), "b": ("#e0482f", "#5a120a", "#ffd36b")},
    {"nombre": "Oro y plata", "w": ("#ffd54a", "#7a5a00", "#7a5a00"), "b": ("#b8bec6", "#3a3f47", "#3a3f47")},
    {"nombre": "Neón", "w": ("#1a1a1a", "#39ff88", "#39ff88", "#1f8a4c"),
     "b": ("#1a1a1a", "#ff4fd8", "#ff4fd8", "#8a2a76")},
    {"nombre": "Caramelo", "w": ("#fff1a8", "#b0602a", "#e0508c"), "b": ("#7b4fd1", "#2e1a5a", "#9be7ff")},
]
# estilos del tablero: casillas claras y oscuras, la mesa de alrededor y el fondo de la pantalla
ESTILOS_TABLERO = [
    {"nombre": "Clásico", "luz": "#f0d9b5", "osc": "#b58863", "marco": "#6b4423", "fondo": "#262421"},
    {"nombre": "Verde torneo", "luz": "#eeeed2", "osc": "#769656", "marco": "#3d4f2c", "fondo": "#22261f"},
    {"nombre": "Azul hielo", "luz": "#dee3e6", "osc": "#8ca2ad", "marco": "#3e5560", "fondo": "#1f2529"},
    {"nombre": "Madera oscura", "luz": "#d9ab72", "osc": "#7a4a28", "marco": "#3a2010", "fondo": "#241a14"},
    {"nombre": "Mármol", "luz": "#f2f2f2", "osc": "#9e9e9e", "marco": "#5c5c5c", "fondo": "#262626"},
    {"nombre": "Caramelo", "luz": "#ffd6e7", "osc": "#e57fa8", "marco": "#8a3a5c", "fondo": "#2a1c24"},
    {"nombre": "Noche", "luz": "#8393bd", "osc": "#3a4677", "marco": "#151a33", "fondo": "#11131f"},
]
TIEMPOS = [None, 60, 180, 300, 600, 900, 1800]     # segundos de cada reloj (None = sin límite)
INCREMENTOS = [0, 1, 2, 3, 5, 10]                   # segundos que se suman al hacer una jugada
MAX_ANTICIPADAS = 10                    # jugadas que se pueden preparar seguidas en el online
DESHACER_HISTORIA = 3                   # deshacer permitidos en cada episodio de la historia
ANALISIS_PROF = 10                      # la revisión piensa hasta 10 jugadas por delante...
ANALISIS_TIEMPO = 0.6                   # ...o 0,6 s por posición (lo que llegue antes)
ANALISIS_LIBRO = 0.1                    # las jugadas de libro casi no hace falta pensarlas
ANALISIS_ESPERA = 6                     # al acabar, lo que falte por analizar se reparte para tardar unos 6 s
FILAS_REV = 10                          # filas de la lista de jugadas en la pantalla de revisión
# cómo se llama cada tipo de jugada, su color, su marca y lo que se dice de ella (como en las webs de ajedrez)
CATEGORIAS = [("Brillante", "#1baca6", "!!", "¡Brillante! Un sacrificio que además es la mejor jugada."),
              ("Gran jugada", "#5c8bb0", "!", "¡Gran jugada! Era la única que mantenía la ventaja."),
              ("Mejor jugada", "#4caf50", "★", "¡La mejor jugada!"),
              ("Excelente", "#8bc34a", "+", "Casi la mejor: muy buena jugada."),
              ("Buena", "#9aa86a", "✓", "Una jugada correcta."),
              ("Libro", "#a88865", "L", "Jugada de libro: teoría de aperturas."),
              ("Imprecisión", "#f7c631", "?!", "Poco precisa: había algo mejor."),
              ("Error", "#e58f2a", "?", "Un error: pierdes ventaja."),
              ("Fallo", "#e06c5a", "✗", "El rival se equivocó y no lo aprovechaste."),
              ("Grave error", "#ca3431", "??", "¡Un grave error!")]
BRILLANTE, GRAN, MEJOR, EXCELENTE, BUENA, CAT_LIBRO, IMPRECISION, ERROR, FALLO, GRAVE = range(10)
MALAS = (IMPRECISION, ERROR, FALLO, GRAVE)
NOMBRE_PIEZA = {"P": "el peón", "N": "el caballo", "B": "el alfil", "R": "la torre", "Q": "la dama", "K": "el rey"}
FASE = {"N": 1, "B": 1, "R": 2, "Q": 4}          # cuánto "medio juego" queda (24 = todas las piezas)
PASADO = [0, 10, 15, 25, 40, 65, 100, 0]         # premio a un peón pasado según lo avanzado que está
# aperturas conocidas: (nombre, jugadas seguidas). Mientras la partida siga una de estas líneas, es "Libro".
LIBRO_LINEAS = [
    ("Apertura italiana", "e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 c2c3 g8f6 d2d4 e5d4 c3d4 c5b4"),
    ("Apertura italiana", "e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 e1g1 g8f6 d2d3 d7d6"),
    ("Gambito Evans", "e2e4 e7e5 g1f3 b8c6 f1c4 f8c5 b2b4 c5b4 c2c3 b4a5 d2d4 e5d4"),
    ("Defensa de los dos caballos", "e2e4 e7e5 g1f3 b8c6 f1c4 g8f6 f3g5 d7d5 e4d5 c6a5"),
    ("Apertura española", "e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5a4 g8f6 e1g1 f8e7 f1e1 b7b5 a4b3 d7d6 c2c3 e8g8"),
    ("Apertura española: variante Berlín", "e2e4 e7e5 g1f3 b8c6 f1b5 g8f6 e1g1 f6e4 d2d4 e4d6 b5c6 d7c6 d4e5 d6f5"),
    ("Apertura española: variante del cambio", "e2e4 e7e5 g1f3 b8c6 f1b5 a7a6 b5c6 d7c6 e1g1 f7f6 d2d4 e5d4"),
    ("Apertura escocesa", "e2e4 e7e5 g1f3 b8c6 d2d4 e5d4 f3d4 g8f6 d4c6 b7c6 e4e5 d8e7 d1e2 f6d5"),
    ("Cuatro caballos", "e2e4 e7e5 g1f3 b8c6 b1c3 g8f6 f1b5 f8b4 e1g1 e8g8 d2d3 d7d6"),
    ("Defensa Petrov", "e2e4 e7e5 g1f3 g8f6 f3e5 d7d6 e5f3 f6e4 d2d4 d6d5 f1d3 f8e7 e1g1 b8c6"),
    ("Defensa Philidor", "e2e4 e7e5 g1f3 d7d6 d2d4 g8f6 b1c3 b8d7 f1c4 f8e7"),
    ("Gambito de rey", "e2e4 e7e5 f2f4 e5f4 g1f3 g7g5 h2h4 g5g4 f3e5 g8f6"),
    ("Apertura vienesa", "e2e4 e7e5 b1c3 g8f6 f2f4 d7d5 f4e5 f6e4 g1f3 f8e7"),
    ("Defensa siciliana: Najdorf", "e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 a7a6 c1e3 e7e5"),
    ("Defensa siciliana: variante clásica", "e2e4 c7c5 g1f3 b8c6 d2d4 c5d4 f3d4 g8f6 b1c3 d7d6 c1g5 e7e6"),
    ("Defensa siciliana: Paulsen", "e2e4 c7c5 g1f3 e7e6 d2d4 c5d4 f3d4 a7a6 f1d3 g8f6"),
    ("Defensa siciliana: Dragón", "e2e4 c7c5 g1f3 d7d6 d2d4 c5d4 f3d4 g8f6 b1c3 g7g6 c1e3 f8g7 f2f3 e8g8"),
    ("Defensa siciliana: Alapin", "e2e4 c7c5 c2c3 g8f6 e4e5 f6d5 d2d4 c5d4 g1f3 b8c6"),
    ("Defensa siciliana cerrada", "e2e4 c7c5 b1c3 b8c6 g2g3 g7g6 f1g2 f8g7 d2d3 d7d6"),
    ("Defensa francesa: Winawer", "e2e4 e7e6 d2d4 d7d5 b1c3 f8b4 e4e5 c7c5 a2a3 b4c3 b2c3 g8e7"),
    ("Defensa francesa: avance", "e2e4 e7e6 d2d4 d7d5 e4e5 c7c5 c2c3 b8c6 g1f3 d8b6"),
    ("Defensa francesa: clásica", "e2e4 e7e6 d2d4 d7d5 b1c3 g8f6 c1g5 f8e7 e4e5 f6d7"),
    ("Defensa francesa: cambio", "e2e4 e7e6 d2d4 d7d5 e4d5 e6d5 g1f3 g8f6 f1d3 f8d6"),
    ("Defensa Caro-Kann", "e2e4 c7c6 d2d4 d7d5 b1c3 d5e4 c3e4 c8f5 e4g3 f5g6 h2h4 h7h6 g1f3 b8d7"),
    ("Defensa Caro-Kann: avance", "e2e4 c7c6 d2d4 d7d5 e4e5 c8f5 g1f3 e7e6 f1e2 c6c5"),
    ("Defensa escandinava", "e2e4 d7d5 e4d5 d8d5 b1c3 d5a5 d2d4 g8f6 g1f3 c7c6"),
    ("Defensa Pirc", "e2e4 d7d6 d2d4 g8f6 b1c3 g7g6 g1f3 f8g7 f1e2 e8g8"),
    ("Defensa Alekhine", "e2e4 g8f6 e4e5 f6d5 d2d4 d7d6 g1f3 c8g4 f1e2 e7e6"),
    ("Gambito de dama rehusado", "d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 c1g5 f8e7 e2e3 e8g8 g1f3 b8d7"),
    ("Gambito de dama aceptado", "d2d4 d7d5 c2c4 d5c4 g1f3 g8f6 e2e3 e7e6 f1c4 c7c5"),
    ("Defensa eslava", "d2d4 d7d5 c2c4 c7c6 g1f3 g8f6 b1c3 d5c4 a2a4 c8f5"),
    ("Defensa semieslava", "d2d4 d7d5 c2c4 e7e6 b1c3 g8f6 g1f3 c7c6 e2e3 b8d7 f1d3 d5c4 d3c4 b7b5"),
    ("Defensa Tarrasch", "d2d4 d7d5 c2c4 e7e6 b1c3 c7c5 c4d5 e6d5 g1f3 b8c6 g2g3 g8f6"),
    ("Sistema Londres", "d2d4 d7d5 c1f4 g8f6 e2e3 c7c5 c2c3 b8c6 b1d2 e7e6"),
    ("Defensa nimzoindia", "d2d4 g8f6 c2c4 e7e6 b1c3 f8b4 e2e3 e8g8 f1d3 d7d5 g1f3 c7c5"),
    ("Defensa india de rey", "d2d4 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6 g1f3 e8g8 f1e2 e7e5"),
    ("Defensa india de dama", "d2d4 g8f6 c2c4 e7e6 g1f3 b7b6 g2g3 c8b7 f1g2 f8e7 e1g1 e8g8"),
    ("Defensa Grünfeld", "d2d4 g8f6 c2c4 g7g6 b1c3 d7d5 c4d5 f6d5 e2e4 d5c3 b2c3 f8g7"),
    ("Apertura catalana", "d2d4 g8f6 c2c4 e7e6 g2g3 d7d5 f1g2 f8e7 g1f3 e8g8 e1g1"),
    ("Defensa holandesa", "d2d4 f7f5 g2g3 g8f6 f1g2 e7e6 g1f3 f8e7 e1g1 e8g8"),
    ("Apertura inglesa", "c2c4 e7e5 b1c3 g8f6 g1f3 b8c6 g2g3 d7d5 c4d5 f6d5"),
    ("Apertura inglesa: simétrica", "c2c4 c7c5 g1f3 g8f6 b1c3 e7e6 g2g3 b7b6"),
    ("Apertura Réti", "g1f3 d7d5 c2c4 e7e6 g2g3 g8f6 f1g2 f8e7 e1g1 e8g8"),
    ("Apertura Réti", "g1f3 d7d5 g2g3 g8f6 f1g2 c7c6 e1g1 c8g4"),
    ("Apertura Réti: india de rey", "g1f3 g8f6 c2c4 g7g6 b1c3 f8g7 e2e4 d7d6 d2d4 e8g8"),
    ("Apertura Van't Kruijs", "e2e3 e7e5 c2c4 d7d6 b1c3 g8f6 a2a3 g7g6"),
    ("Apertura Dunst", "b1c3 d7d5 e2e4 d5d4 c3e2 e7e5 g2g3 g8f6"),
    ("Apertura Larsen", "b2b3 e7e5 c1b2 b8c6 e2e3 d7d5 f1b5 f8d6"),
    ("Apertura Bird", "f2f4 d7d5 g1f3 g8f6 e2e3 g7g6 f1e2 f8g7"),
    ("Apertura polaca", "b2b4 e7e5 c1b2 f8b4 b2e5 g8f6 b1c3"),
    ("Apertura del fianchetto", "g2g3 d7d5 f1g2 e7e5 d2d3 g8f6 g1f3 b8c6"),
]

INICIAL = list("rnbqkbnr" + "p" * 8 + "." * 32 + "P" * 8 + "RNBQKBNR")
VALOR = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 0}
INICIO = {"Q": 1, "R": 2, "B": 2, "N": 2, "P": 8}
LETRA = {"P": "", "N": "C", "B": "A", "R": "T", "Q": "D", "K": "R"}     # letras en español
ROQUE_PERDIDO = {60: "KQ", 4: "kq", 63: "K", 56: "Q", 7: "k", 0: "q"}
INF = 10 ** 9
MATE = 100000

# tablas de posición (de la 8 a la 1, vistas desde las blancas): premian colocar bien las piezas
PEON = [0, 0, 0, 0, 0, 0, 0, 0, 50, 50, 50, 50, 50, 50, 50, 50, 10, 10, 20, 30, 30, 20, 10, 10,
        5, 5, 10, 25, 25, 10, 5, 5, 0, 0, 0, 20, 20, 0, 0, 0, 5, -5, -10, 0, 0, -10, -5, 5,
        5, 10, 10, -20, -20, 10, 10, 5, 0, 0, 0, 0, 0, 0, 0, 0]
CABALLO = [-50, -40, -30, -30, -30, -30, -40, -50, -40, -20, 0, 0, 0, 0, -20, -40,
           -30, 0, 10, 15, 15, 10, 0, -30, -30, 5, 15, 20, 20, 15, 5, -30,
           -30, 0, 15, 20, 20, 15, 0, -30, -30, 5, 10, 15, 15, 10, 5, -30,
           -40, -20, 0, 5, 5, 0, -20, -40, -50, -40, -30, -30, -30, -30, -40, -50]
ALFIL = [-20, -10, -10, -10, -10, -10, -10, -20, -10, 0, 0, 0, 0, 0, 0, -10,
         -10, 0, 5, 10, 10, 5, 0, -10, -10, 5, 5, 10, 10, 5, 5, -10,
         -10, 0, 10, 10, 10, 10, 0, -10, -10, 10, 10, 10, 10, 10, 10, -10,
         -10, 5, 0, 0, 0, 0, 5, -10, -20, -10, -10, -10, -10, -10, -10, -20]
TORRE = [0, 0, 0, 0, 0, 0, 0, 0, 5, 10, 10, 10, 10, 10, 10, 5] + [-5, 0, 0, 0, 0, 0, 0, -5] * 5 \
    + [0, 0, 0, 5, 5, 0, 0, 0]
DAMA = [0] * 64
REY = [-30, -40, -40, -50, -50, -40, -40, -30] * 4 + [-20, -30, -30, -40, -40, -30, -30, -20,
                                                      -10, -20, -20, -20, -20, -20, -20, -10,
                                                      20, 20, 0, 0, 0, 0, 20, 20,
                                                      20, 30, 10, 0, 0, 10, 30, 20]
REY_FINAL = [-50, -30, -30, -30, -30, -30, -30, -50, -30, -10, 0, 0, 0, 0, -10, -30,
             -30, 0, 15, 20, 20, 15, 0, -30, -30, 0, 20, 30, 30, 20, 0, -30,
             -30, 0, 20, 30, 30, 20, 0, -30, -30, 0, 15, 20, 20, 15, 0, -30,
             -30, -10, 0, 0, 0, 0, -10, -30, -50, -30, -30, -30, -30, -30, -30, -50]
TABLAS_POS = {"P": PEON, "N": CABALLO, "B": ALFIL, "R": TORRE, "Q": DAMA, "K": REY}

CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_PARTIDAS = os.path.join(CARPETA, "partidas")

# cómo se dibuja cada pieza: polígonos (p), círculos (c), elipses (o) y rayitas (l) en un cuadro de 100x100
BASE = ("p", [(24, 86), (76, 86), (76, 78), (24, 78)])
FORMAS = {
    "P": [("p", [(41, 46), (59, 46), (65, 66), (74, 82), (26, 82), (35, 66)]), ("c", 50, 32, 13)],
    "R": [BASE, ("p", [(33, 78), (67, 78), (62, 40), (38, 40)]),
          ("p", [(30, 40), (30, 16), (40, 16), (40, 24), (46, 24), (46, 16), (54, 16), (54, 24),
                 (60, 24), (60, 16), (70, 16), (70, 40)]), ("l", 32, 40, 68, 40)],
    "N": [BASE, ("p", [(28, 78), (30, 64), (40, 52), (44, 44), (34, 46), (24, 50), (20, 44), (26, 34),
                       (36, 24), (38, 14), (46, 20), (54, 16), (58, 26), (68, 40), (74, 60), (72, 78)]),
          ("c", 41, 31, 2.5)],
    "B": [BASE, ("p", [(36, 78), (64, 78), (58, 52), (42, 52)]), ("o", 50, 38, 12, 17), ("c", 50, 17, 5),
          ("l", 50, 30, 57, 38)],
    "Q": [BASE, ("p", [(34, 78), (66, 78), (72, 38), (61, 54), (50, 32), (39, 54), (28, 38)]),
          ("c", 28, 32, 5), ("c", 50, 26, 5), ("c", 72, 32, 5)],
    "K": [BASE, ("p", [(34, 78), (66, 78), (72, 54), (60, 44), (40, 44), (28, 54)]),
          ("p", [(46, 10), (54, 10), (54, 18), (62, 18), (62, 26), (54, 26), (54, 44), (46, 44),
                 (46, 26), (38, 26), (38, 18), (46, 18)]),
          ("l", 33, 62, 67, 62)],
}


# La Historia: tu carrera de ajedrez. "quien": t = tú, r = el rival, n = narrador.
# "dif" va de 0 (comete muchos errores) a 1 (el mejor). "color" es con el que juegas tú en esa partida.
# "elo" es la puntuación del rival y "elo_t" la tuya en ese momento (la carrera sube poco a poco).
ESCENAS = [   # los sitios donde pasa la historia (se dibujan con formas)
    {"tipo": "club", "pared_a": "#f2d9a8", "pared_b": "#e8c488", "suelo": "#a8703c"},
    {"tipo": "torneo", "pared_a": "#c9d6e8", "pared_b": "#a9bad4", "suelo": "#2f3f6b"},
    {"tipo": "auditorio", "pared_a": "#2a1633", "pared_b": "#4a2457", "suelo": "#1a0f22"},
    {"tipo": "gala", "pared_a": "#101a3a", "pared_b": "#1f2f66", "suelo": "#7a1f2b"},
]
PIELES = ["#f2c9a0", "#d9a066", "#8d5a3b", "#f5d5b8"]


def aspecto(piel, pelo, estilo, ropa, acento="#ffffff", gafas=False, barba=False, corbata=False, serio=False):
    return dict(piel=piel, pelo=pelo, estilo=estilo, ropa=ropa, acento=acento, gafas=gafas, barba=barba,
                corbata=corbata, serio=serio)


HISTORIA = [
    {"nombre": "Novato", "escena": 0, "episodios": [
        {"rival": "Lucas", "titulo": "Mi primera partida", "dif": 0.0, "color": "w", "elo": 500, "elo_t": 700,
         "desc": "Lleva dos semanas jugando. Se le olvidan las piezas.",
         "aspecto": aspecto(PIELES[0], "#2b1a0a", "corto", "#e0603a"),
         "antes": [("n", "Tu primer día en el Club de Ajedrez del barrio. Todo es nuevo: las piezas, el reloj y los nervios."),
                   ("r", "¡Hola! Soy Lucas. Llevo solo dos semanas jugando. ¿Echamos una partida?"),
                   ("t", "Vale, pero todavía me cuesta recordar cómo se mueve el caballo.")],
         "despues": [("r", "¡Me has ganado! Aunque me he despistado un montón..."),
                     ("t", "Ha sido muy divertido. ¡Quiero otra!"),
                     ("r", "Pues juega con Marta, la mejor del club. ¡Ya verás!")]},
        {"rival": "Marta", "titulo": "La mejor del club", "dif": 0.10, "color": "b", "elo": 800, "elo_t": 800,
         "desc": "La campeona del club. Todavía se le escapan piezas.",
         "aspecto": aspecto(PIELES[1], "#7a3b1a", "largo", "#7b4fd1", gafas=True),
         "antes": [("r", "Así que tú eres el nuevo. Soy Marta, la campeona del club."),
                   ("t", "Dicen que no pierdes nunca."),
                   ("r", "Casi nunca. Hoy llevo yo las blancas. ¡Empieza el reloj!")],
         "despues": [("r", "Vaya... Has aprendido muy rápido."),
                     ("t", "Mi secreto es mirar bien antes de mover."),
                     ("r", "Pues enséñaselo al profe Andrés. Quiere verte jugar.")]},
        {"rival": "Andrés", "titulo": "El profe Andrés", "dif": 0.20, "color": "w", "elo": 950, "elo_t": 900,
         "desc": "El entrenador del club. Juega tranquilo y con paciencia.",
         "aspecto": aspecto("#f5d5b8", "#cfcfcf", "canas", "#4a6b3a", gafas=True, barba=True),
         "antes": [("r", "Soy Andrés, el entrenador del club. Me han hablado muy bien de ti."),
                   ("t", "Solo llevo unas semanas, profe."),
                   ("r", "Una partida y te digo si estás listo para un torneo.")],
         "despues": [("r", "Has jugado con cabeza. Te apunto al torneo escolar."),
                     ("t", "¿De verdad? ¡Mi primer torneo oficial!"),
                     ("n", "Fin del primer capítulo: ya no eres un novato.")]},
    ]},
    {"nombre": "Primer torneo oficial", "escena": 1, "episodios": [
        {"rival": "Pablo", "titulo": "Ronda 1: los nervios", "dif": 0.32, "color": "b", "elo": 1000, "elo_t": 1100,
         "desc": "Juega rápido y se pone nervioso si va perdiendo.",
         "aspecto": aspecto(PIELES[2], "#1a1a1a", "rizado", "#2a8f6a"),
         "antes": [("n", "El polideportivo está lleno de mesas, tableros y relojes. Empieza la Ronda 1."),
                   ("r", "Hola, soy Pablo. Estoy más nervioso que tú, seguro."),
                   ("t", "Dudo que sea posible. ¡Suerte!")],
         "despues": [("r", "Buena partida. Has empezado fuerte el torneo."),
                     ("t", "Gracias. ¡Suerte en las siguientes rondas!"),
                     ("r", "En la Ronda 2 te toca Sofía. Dicen que nunca se rinde.")]},
        {"rival": "Sofía", "titulo": "Ronda 2: la remontada", "dif": 0.42, "color": "w", "elo": 1250, "elo_t": 1200,
         "desc": "Nunca se rinde: aprovecha cualquier despiste.",
         "aspecto": aspecto(PIELES[0], "#d6a436", "largo", "#e0508c"),
         "antes": [("r", "Soy Sofía. Nunca me rindo, aunque vaya perdiendo."),
                   ("t", "Entonces tendré que ganar de verdad."),
                   ("r", "Eso espero. ¡Que empiece la partida!")],
         "despues": [("r", "Me has ganado, pero casi remonto. ¡Enhorabuena!"),
                     ("t", "Ha estado muy igualado."),
                     ("r", "Solo queda la final contra Iván, el campeón del año pasado.")]},
        {"rival": "Iván", "titulo": "La final del torneo", "dif": 0.52, "color": "b", "elo": 1400, "elo_t": 1300,
         "desc": "El campeón del año pasado. Serio y muy ordenado.",
         "aspecto": aspecto(PIELES[3], "#0d0d0d", "corto", "#c0392b", serio=True),
         "antes": [("n", "Final del torneo. El público guarda silencio."),
                   ("r", "Soy Iván, campeón del año pasado. No pienso entregar el trofeo."),
                   ("t", "Yo tampoco pienso perder.")],
         "despues": [("r", "Eres el nuevo campeón. Te lo has ganado."),
                     ("t", "¡No me lo puedo creer! ¡He ganado mi primer torneo!"),
                     ("n", "Con el trofeo en la mano, te invitan al campeonato nacional. Ya eres un jugador de verdad.")]},
    ]},
    {"nombre": "Volviéndose profesional", "escena": 2, "episodios": [
        {"rival": "Camila", "titulo": "Primer rival profesional", "dif": 0.62, "color": "w", "elo": 1700, "elo_t": 1600,
         "desc": "Lleva diez años de profesional. No regala nada.",
         "aspecto": aspecto(PIELES[1], "#12121c", "largo", "#2a2f4a", corbata=True, acento="#9be7ff"),
         "antes": [("n", "Ya no juegas en un polideportivo: ahora es un hotel con moqueta y cámaras."),
                   ("r", "Soy Camila. Llevo diez años jugando profesionalmente."),
                   ("t", "Entonces tengo mucho que aprender de ti.")],
         "despues": [("r", "Has jugado como un profesional. Enhorabuena."),
                     ("t", "He aprendido muchísimo de esta partida."),
                     ("r", "Ahora te toca Mateo, el maestro internacional. Es muy creativo.")]},
        {"rival": "Mateo", "titulo": "El maestro creativo", "dif": 0.72, "color": "b", "elo": 1950, "elo_t": 1800,
         "desc": "Maestro internacional. Le encantan las trampas.",
         "aspecto": aspecto(PIELES[2], "#101010", "calvo", "#1f6a8a", gafas=True, barba=True, corbata=True),
         "antes": [("r", "Soy Mateo, maestro internacional. Me encantan los sacrificios."),
                   ("t", "Tendré cuidado con tus trampas."),
                   ("r", "¡Ja! Las trampas son lo mejor del ajedrez.")],
         "despues": [("r", "No he conseguido engañarte... Increíble."),
                     ("t", "Casi me atrapas dos veces."),
                     ("r", "Ve a la semifinal. Elena Vargas es mucho más dura que yo.")]},
        {"rival": "Elena", "titulo": "La semifinal nacional", "dif": 0.82, "color": "w", "elo": 2150, "elo_t": 2000,
         "desc": "Tres veces campeona del país. Casi no falla.",
         "aspecto": aspecto(PIELES[3], "#cfcfcf", "canas", "#5a2a6e", gafas=True, corbata=True, acento="#ffe27a"),
         "antes": [("n", "Semifinal del campeonato nacional. Hay cámaras de televisión en la sala."),
                   ("r", "Soy Elena Vargas, tres veces campeona del país. Hoy no te lo pondré fácil."),
                   ("t", "Ni yo a ti.")],
         "despues": [("r", "Qué partida más buena. Estás listo para el siguiente nivel."),
                     ("t", "¿Para el siguiente nivel?"),
                     ("r", "Para el título de Gran Maestro. El Gran Maestro Valdés te espera.")]},
    ]},
    {"nombre": "Gran Maestro", "escena": 3, "episodios": [
        {"rival": "Valdés", "titulo": "La partida de tu vida", "dif": 1.0, "color": "b", "elo": 2550, "elo_t": 2300,
         "desc": "Gran Maestro: veinte años sin perder una final.",
         "aspecto": aspecto("#f5d5b8", "#9a9a9a", "corto", "#15151c", barba=True, corbata=True, acento="#c9a227",
                            serio=True),
         "antes": [("n", "La sala de gala está en silencio. Solo se oye el tic-tac del reloj."),
                   ("r", "Soy el Gran Maestro Valdés. Llevo veinte años sin perder una final."),
                   ("t", "Hoy es un buen día para que cambie."),
                   ("r", "Veremos si sabes aguantar la presión. ¡Empecemos!")],
         "despues": [("r", "Jaque mate... Veinte años, y ahora me ganas tú. Enhorabuena, Gran Maestro."),
                     ("t", "Gracias, maestro. He aprendido mucho de usted."),
                     ("n", "¡Lo has conseguido! De novato en el club del barrio a Gran Maestro. "
                           "Ya puedes elegir el nivel Maestro en la Partida rápida.")]},
    ]},
]
# cómo vas vestido en cada capítulo: camiseta, camisa, chaqueta y traje
ROPA_TU = [("#3b7bd1", False), ("#e8eef7", False), ("#5a6070", True), ("#15151c", True)]
EPISODIOS = []                   # la misma lista, plana: el episodio número "gi"
for _ci, _cap in enumerate(HISTORIA):
    for _ei, _ep in enumerate(_cap["episodios"]):
        _ep.update(gi=len(EPISODIOS), cap=_ci, num=_ei + 1)
        EPISODIOS.append(_ep)


def aspecto_tu(cap):
    ropa, corbata = ROPA_TU[cap]
    return aspecto(PIELES[0], "#5a3a1a", "corto", ropa, acento="#ffd23f" if cap == 3 else "#ffffff", corbata=corbata)


# ============================================================== UTILIDADES
DIRS = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]   # las 4 primeras: torre
SALTOS = [(-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)]


def generar_tablas():
    """Para cada casilla: adónde salta el caballo, adónde llega el rey y los 8 rayos."""
    caballo, rey, rayos = [], [], []
    for sq in range(64):
        f, c = divmod(sq, 8)
        caballo.append([(f + a) * 8 + c + b for a, b in SALTOS if 0 <= f + a < 8 and 0 <= c + b < 8])
        rey.append([(f + a) * 8 + c + b for a, b in DIRS if 0 <= f + a < 8 and 0 <= c + b < 8])
        lista = []
        for a, b in DIRS:
            rayo, ff, cc = [], f + a, c + b
            while 0 <= ff < 8 and 0 <= cc < 8:
                rayo.append(ff * 8 + cc)
                ff, cc = ff + a, cc + b
            lista.append(rayo)
        rayos.append(lista)
    return caballo, rey, rayos


SALTA_CABALLO, VA_REY, RAYOS = generar_tablas()


def nombre_casilla(i):
    return "abcdefgh"[i % 8] + str(8 - i // 8)


def indice_casilla(n):
    if len(n) == 2 and n[0] in "abcdefgh" and n[1] in "12345678":
        return (8 - int(n[1])) * 8 + "abcdefgh".index(n[0])
    return None


def cadena_mov(m):
    return nombre_casilla(m[0]) + nombre_casilla(m[1]) + m[2]


def leer_mov(s):
    """'e2e4' o 'e7e8q' -> (desde, hasta, corona) o None si no vale."""
    if not isinstance(s, str) or len(s) not in (4, 5):
        return None
    d, h, promo = indice_casilla(s[:2]), indice_casilla(s[2:4]), s[4:]
    if d is None or h is None or promo not in ("", "q", "r", "b", "n"):
        return None
    return (d, h, promo)


def color_de(pieza):
    return "w" if pieza.isupper() else "b"


def mezclar(c1, c2, t):
    """Color entre c1 y c2 (t de 0 a 1). Los colores son '#rrggbb'."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def params_dif(dif):
    """De la dificultad de un episodio (0 a 1) a lo que hace el bot: (jugadas por delante, segundos, despiste).
    Con dificultad 0 se equivoca muchísimo; con 1 apenas se equivoca y piensa a fondo."""
    prof = 1 if dif < 0.3 else 2 if dif < 0.6 else 3 if dif < 0.85 else 4 if dif < 0.95 else 5
    ruido = int(300 * (1 - dif) ** 2)
    return prof, 1.0 + 5.0 * dif, (ruido if ruido >= 5 else 0)


def puntos_victoria(cp):
    """De la ventaja en centésimas de peón al % de ganar (de 0 a 100)."""
    cp = max(-1000, min(1000, cp))
    return 50 + 50 * (2 / (1 + math.exp(-0.00368208 * cp)) - 1)


def precision_jugada(dw):
    """Cuánto de precisa fue una jugada (de 0 a 100) según lo que bajó la probabilidad de ganar."""
    return max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * dw) - 3.1669))


def clasificar(dw, es_mejor):
    """El tipo de jugada (de CATEGORIAS) según lo que bajó la probabilidad de ganar respecto a la mejor."""
    if es_mejor:
        return MEJOR
    return EXCELENTE if dw < 2 else BUENA if dw < 5 else IMPRECISION if dw < 10 else ERROR if dw < 20 else GRAVE


def cp_de_puntos(p):
    """Lo contrario de puntos_victoria: del % de ganar a centésimas de peón."""
    x = (min(99.9, max(0.1, p)) - 50) / 50
    return math.log((1 + x) / (1 - x)) / 0.00368208


def texto_mate(v):
    """Si v es un mate: 'mate en N' (N jugadas de quien da mate); si no, None."""
    if abs(v) <= MATE - 200:
        return None
    n = (MATE - abs(v) + 1) // 2
    return "jaque mate" if n == 0 else f"mate en {n}"


def construir_libro(lineas):
    """Del texto de las aperturas a un diccionario: jugadas seguidas -> nombre de la apertura."""
    libro = {}
    for nombre, texto in lineas:
        jugadas = texto.split()
        for n in range(1, len(jugadas) + 1):
            libro.setdefault(" ".join(jugadas[:n]), nombre)         # la primera línea que llega ahí da el nombre
    return libro


LIBRO = construir_libro(LIBRO_LINEAS)


def preparar_tableros():
    """Calcula para cada tablero los colores de la última jugada y de la pieza elegida."""
    for e in ESTILOS_TABLERO:
        e["ult"] = (mezclar(e["luz"], "#f7ec5c", 0.6), mezclar(e["osc"], "#d9c23a", 0.6))
        e["sel"] = (mezclar(e["luz"], "#f7f26b", 0.85), mezclar(e["osc"], "#bfcc2e", 0.8))


preparar_tableros()


def nombre_tiempo(seg):
    return "Sin límite" if seg is None else f"{seg // 60} min"


def texto_reloj(seg):
    """4:59, y con menos de 20 segundos, con décimas: 0:09.4"""
    if seg >= 20:
        m, s = divmod(int(math.ceil(seg)), 60)
        return f"{m}:{s:02d}"
    return f"0:{seg:04.1f}"


def destinos_anticipados(t, sq, enroque):
    """Casillas a las que podría ir la pieza de sq en una jugada anticipada: solo por cómo se mueve,
    sin mirar qué piezas estorban (cuando le toque, se comprueba si de verdad vale)."""
    p = t[sq]
    tipo, blanca = p.upper(), p.isupper()
    f, c = divmod(sq, 8)
    res = set()
    if tipo == "P":
        paso = -1 if blanca else 1
        if 0 <= f + paso < 8:
            res.add((f + paso) * 8 + c)
            res.update((f + paso) * 8 + c + dc for dc in (-1, 1) if 0 <= c + dc < 8)
        if f == (6 if blanca else 1):
            res.add((f + 2 * paso) * 8 + c)
    elif tipo == "N":
        res.update(SALTA_CABALLO[sq])
    elif tipo == "K":
        res.update(VA_REY[sq])
        base = 60 if blanca else 4
        if sq == base:
            if ("K" if blanca else "k") in enroque:
                res.add(base + 2)
            if ("Q" if blanca else "q") in enroque:
                res.add(base - 2)
    else:
        rayos = range(4) if tipo == "R" else range(4, 8) if tipo == "B" else range(8)
        for i in rayos:
            res.update(RAYOS[sq][i])
    return sorted(res)


def tablero_con(t, enroque, jugadas):
    """El tablero (y los enroques) tal como se verían después de las jugadas preparadas, sin mirar si valen."""
    t = list(t)
    for d, h in jugadas:
        pieza = t[d]
        if pieza == ".":
            continue
        t[h], t[d] = pieza, "."
        if pieza in "Kk" and abs(h - d) == 2:                   # enroque: también va la torre
            torre, hasta = (h + 1, h - 1) if h > d else (h - 2, h + 1)
            t[hasta], t[torre] = t[torre], "."
        if pieza in "Pp" and h // 8 in (0, 7):                  # al coronar, dama
            t[h] = "Q" if pieza == "P" else "q"
        perdido = ROQUE_PERDIDO.get(d, "") + ROQUE_PERDIDO.get(h, "")
        enroque = "".join(ch for ch in enroque if ch not in perdido)
    return t, enroque


def menor_atacante(t, sq, blancas):
    """La casilla de la pieza más barata de ese color que ataca sq (o None)."""
    f, c = sq >> 3, sq & 7
    pf = f + 1 if blancas else f - 1
    if 0 <= pf < 8:
        peon = "P" if blancas else "p"
        for dc in (-1, 1):
            if 0 <= c + dc < 8 and t[pf * 8 + c + dc] == peon:
                return pf * 8 + c + dc
    caballo = "N" if blancas else "n"
    for d in SALTA_CABALLO[sq]:
        if t[d] == caballo:
            return d
    mejor, valor = None, INF
    for i, rayo in enumerate(RAYOS[sq]):
        for d in rayo:
            p = t[d]
            if p == ".":
                continue
            if p.isupper() == blancas and p.upper() in (("R", "Q") if i < 4 else ("B", "Q")) and VALOR[p.upper()] < valor:
                mejor, valor = d, VALOR[p.upper()]
            break
    if mejor is not None:
        return mejor
    rey = "K" if blancas else "k"
    return next((d for d in VA_REY[sq] if t[d] == rey), None)


def ganancia_cambio(t, sq, blancas):
    """Lo que gana ese color empezando a comer en sq y siguiendo el cambio entero (0 si no le conviene)."""
    t = list(t)
    ganancias, lado = [], blancas
    objetivo = VALOR[t[sq].upper()] if t[sq] != "." else 0
    while True:
        a = menor_atacante(t, sq, lado)
        if a is None:
            break
        ganancias.append(objetivo)
        objetivo = 20000 if t[a] in "Kk" else VALOR[t[a].upper()]
        t[sq], t[a] = t[a], "."
        lado = not lado
    v = 0
    for g in reversed(ganancias):
        v = max(0, g - v)
    return v


def piezas_colgadas(t, color, capturada=0):
    """Las piezas (no peones) de 'color' que el rival puede ganar comiéndolas: {casilla: material neto}.
    'capturada' es lo que se acaba de comer: si te devuelven lo mismo, es un cambio, no un regalo."""
    res = {}
    for sq, p in enumerate(t):
        if p == "." or color_de(p) != color or p in "PpKk":
            continue
        neto = ganancia_cambio(t, sq, color == "b") - capturada
        if neto >= 200:
            res[sq] = neto
    return res


def mayor(colgadas):
    """(material, casilla) de la pieza colgada que más vale, o (0, None)."""
    return max(((v, sq) for sq, v in colgadas.items()), default=(0, None))


def evaluar_fino(t):
    """Evaluación más completa que la del bot (para la revisión): material y casillas, el rey distinto en el
    medio juego y en el final, pareja de alfiles, peones pasados, doblados y aislados, y torres en columnas abiertas."""
    total, fase = 0, 0
    peones = {True: [[] for _ in range(8)], False: [[] for _ in range(8)]}
    alfiles, torres, reyes = {True: 0, False: 0}, [], {}
    for i, p in enumerate(t):
        if p == ".":
            continue
        tipo, blanca = p.upper(), p.isupper()
        f, c = i >> 3, i & 7
        fase += FASE.get(tipo, 0)
        if tipo == "K":
            reyes[blanca] = i if blanca else (7 - f) * 8 + c
            continue
        if tipo == "P":
            peones[blanca][c].append(f)
        elif tipo == "B":
            alfiles[blanca] += 1
        elif tipo == "R":
            torres.append((c, blanca))
        v = VALOR[tipo] + TABLAS_POS[tipo][i if blanca else (7 - f) * 8 + c]
        total += v if blanca else -v
    medio = min(fase, 24) / 24
    for blanca, idx in reyes.items():
        v = REY[idx] * medio + REY_FINAL[idx] * (1 - medio)
        total += v if blanca else -v
    for blanca in (True, False):
        signo = 1 if blanca else -1
        if alfiles[blanca] >= 2:
            total += 30 * signo
        mios, suyos = peones[blanca], peones[not blanca]
        for c in range(8):
            if not mios[c]:
                continue
            if len(mios[c]) > 1:
                total -= 12 * (len(mios[c]) - 1) * signo
            vecinas = [cc for cc in (c - 1, c + 1) if 0 <= cc < 8]
            if not any(mios[cc] for cc in vecinas):
                total -= 12 * len(mios[c]) * signo
            for f in mios[c]:                                   # ¿algún peón rival le corta el paso?
                delante = [ff for cc in [c] + vecinas for ff in suyos[cc]]
                libre = all(ff >= f for ff in delante) if blanca else all(ff <= f for ff in delante)
                if libre:
                    avance = 6 - f if blanca else f - 1
                    total += PASADO[max(0, min(7, avance))] * (1.5 - 0.5 * medio) * signo
    for c, blanca in torres:
        if not peones[blanca][c]:
            total += (15 if not peones[not blanca][c] else 7) * (1 if blanca else -1)
    return int(total)


def puede_ganar(t, color):
    """False si a ese bando solo le queda el rey (o el rey y un caballo o un alfil): así no se puede dar mate."""
    piezas = [p.upper() for p in t if p != "." and color_de(p) == color and p not in "Kk"]
    return not (not piezas or (len(piezas) == 1 and piezas[0] in "NB"))


def maestro_abierto(datos):
    return datos["historia"]["superados"] >= len(EPISODIOS)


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
    return {"nivel": 1, "color": "w", "modo": "bot", "piezas": 0, "tablero": 0,
            "reloj_tu": 0, "reloj_rival": 0, "reloj_inc": 0,
            "vs_bot": {k: {"ganadas": 0, "perdidas": 0, "tablas": 0} for k in CLAVES_NIVEL},
            "dos_jugadores": {"partidas": 0, "gana_blancas": 0, "gana_negras": 0, "tablas": 0},
            "online": {"ganadas": 0, "perdidas": 0, "tablas": 0}, "ip": "",
            "historia": {"superados": 0, "completada": 0, "derrotas": 0},
            "en_curso": None}


def entero(v):
    return v if type(v) is int and v >= 0 else 0


def dic(v):
    return v if isinstance(v, dict) else {}


def limpiar_en_curso(v):
    """La partida a medias, solo si lo guardado tiene sentido."""
    v = dic(v)
    modo, nivel, color, jugadas = v.get("modo"), v.get("nivel"), v.get("color"), v.get("jugadas")
    if modo not in ("bot", "dos", "historia") or color not in ("w", "b"):
        return None
    if type(nivel) is not int or not 0 <= nivel < len(NIVELES):
        return None
    if not isinstance(jugadas, list) or not jugadas or len(jugadas) > 800:
        return None
    if any(leer_mov(s) is None for s in jugadas):
        return None
    episodio = v.get("episodio")
    if modo == "historia" and not (type(episodio) is int and 0 <= episodio < len(EPISODIOS)):
        return None
    deshacer = v.get("deshacer")
    if type(deshacer) is not int or not 0 <= deshacer <= DESHACER_HISTORIA:
        deshacer = DESHACER_HISTORIA
    reloj = v.get("reloj")
    bien = isinstance(reloj, list) and len(reloj) == 2 and \
        all(r is None or (type(r) in (int, float) and 0 <= r <= 36000) for r in reloj)
    if not bien or modo == "historia":
        reloj = [None, None]
    inc = v.get("inc")
    if type(inc) is not int or not 0 <= inc <= 60:
        inc = 0
    return {"modo": modo, "nivel": nivel, "color": color, "jugadas": list(jugadas),
            "episodio": episodio if modo == "historia" else 0, "deshacer": deshacer,
            "reloj": list(reloj), "inc": inc}


def limpiar_datos(leido):
    """Mezcla lo leído con los valores por defecto, sin fiarse de lo que haya en el archivo.
    Lo guardado por la versión anterior (sin historia) se sigue leyendo bien."""
    datos = datos_nuevos()
    leido = dic(leido)
    if type(leido.get("nivel")) is int and 0 <= leido["nivel"] < len(NIVELES):
        datos["nivel"] = leido["nivel"]
    if leido.get("color") in ("w", "b"):
        datos["color"] = leido["color"]
    if leido.get("modo") in ("bot", "dos"):
        datos["modo"] = leido["modo"]
    for k, n in (("piezas", len(ESTILOS_PIEZAS)), ("tablero", len(ESTILOS_TABLERO)), ("reloj_tu", len(TIEMPOS)),
                 ("reloj_rival", len(TIEMPOS)), ("reloj_inc", len(INCREMENTOS))):
        if type(leido.get(k)) is int and 0 <= leido[k] < n:
            datos[k] = leido[k]
    for k in CLAVES_NIVEL:
        e = dic(dic(leido.get("vs_bot")).get(k))
        datos["vs_bot"][k] = {c: entero(e.get(c)) for c in ("ganadas", "perdidas", "tablas")}
    dj = dic(leido.get("dos_jugadores"))
    datos["dos_jugadores"] = {c: entero(dj.get(c)) for c in ("partidas", "gana_blancas", "gana_negras", "tablas")}
    if isinstance(leido.get("ip"), str) and len(leido["ip"]) <= 60:
        datos["ip"] = leido["ip"]
    datos["online"] = {c: entero(dic(leido.get("online")).get(c)) for c in ("ganadas", "perdidas", "tablas")}
    h = dic(leido.get("historia"))
    datos["historia"] = {c: entero(h.get(c)) for c in ("superados", "completada", "derrotas")}
    datos["historia"]["superados"] = min(datos["historia"]["superados"], len(EPISODIOS))
    if datos["nivel"] == NIVEL_MAESTRO and not maestro_abierto(datos):      # el Maestro hay que ganárselo
        datos["nivel"] = 1
    datos["en_curso"] = limpiar_en_curso(leido.get("en_curso"))
    return datos


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            leido = json.load(f)
        return leido if isinstance(leido, dict) else {}
    except (OSError, ValueError):
        return {}                       # la primera vez no hay archivo


def cargar_datos(ruta):
    return limpiar_datos(leer_json(ruta).get("ajedrez"))


def guardar_datos(ruta, datos):
    """Guarda sin romper nada: escribe en .tmp y luego lo cambia de golpe (os.replace).
    Respeta lo que otros juegos hayan guardado en el mismo archivo."""
    try:
        todo = leer_json(ruta)
        todo["ajedrez"] = datos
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
class Posicion:
    """Una posición: el tablero (64 casillas, de a8 a h1) y todo lo que hace falta para seguir jugando."""
    __slots__ = ("tablero", "turno", "enroque", "paso", "medio", "jugada")

    def __init__(self):
        self.tablero = list(INICIAL)
        self.turno = "w"                # w = blancas, b = negras
        self.enroque = "KQkq"           # enroques que todavía se pueden hacer
        self.paso = -1                  # casilla donde se puede capturar "al paso" (o -1)
        self.medio = 0                  # jugadas seguidas sin captura ni peón (regla de los 50)
        self.jugada = 1

    def copia(self):
        n = Posicion.__new__(Posicion)
        n.tablero, n.turno, n.enroque = self.tablero[:], self.turno, self.enroque
        n.paso, n.medio, n.jugada = self.paso, self.medio, self.jugada
        return n


def clave(pos):
    """Identifica una posición para contar repeticiones."""
    return "".join(pos.tablero) + pos.turno + pos.enroque + str(pos.paso)


def atacada(t, sq, blancas):
    """True si alguna pieza blanca (o negra) ataca la casilla sq."""
    f, c = sq >> 3, sq & 7
    pf = f + 1 if blancas else f - 1                    # fila de donde atacaría un peón
    if 0 <= pf < 8:
        peon = "P" if blancas else "p"
        if c > 0 and t[pf * 8 + c - 1] == peon:
            return True
        if c < 7 and t[pf * 8 + c + 1] == peon:
            return True
    caballo, rey = ("N", "K") if blancas else ("n", "k")
    for d in SALTA_CABALLO[sq]:
        if t[d] == caballo:
            return True
    for d in VA_REY[sq]:
        if t[d] == rey:
            return True
    torre, alfil, dama = ("R", "B", "Q") if blancas else ("r", "b", "q")
    for i, rayo in enumerate(RAYOS[sq]):
        for d in rayo:
            p = t[d]
            if p != ".":
                if p == dama or p == (torre if i < 4 else alfil):
                    return True
                break
    return False


def rey_atacado(t, blancas):
    """True si el rey de ese color está en jaque."""
    return atacada(t, t.index("K" if blancas else "k"), not blancas)


def en_jaque(pos):
    return rey_atacado(pos.tablero, pos.turno == "w")


def anadir_peon(movs, d, h, corona):
    if corona:
        for p in "qrbn":
            movs.append((d, h, p))
    else:
        movs.append((d, h, ""))


def movs_peon(pos, sq, blancas, movs):
    t = pos.tablero
    f, c = sq >> 3, sq & 7
    paso = -1 if blancas else 1
    f2 = f + paso
    corona = f2 == (0 if blancas else 7)
    h = f2 * 8 + c
    if t[h] == ".":
        anadir_peon(movs, sq, h, corona)
        if f == (6 if blancas else 1) and t[h + paso * 8] == ".":
            movs.append((sq, h + paso * 8, ""))
    for dc in (-1, 1):
        if 0 <= c + dc < 8:
            h = f2 * 8 + c + dc
            q = t[h]
            if (q != "." and q.isupper() != blancas) or h == pos.paso:
                anadir_peon(movs, sq, h, corona)


def movs_enroque(pos, sq, blancas, movs):
    t = pos.tablero
    base = 60 if blancas else 4
    if sq != base:
        return
    rey, torre, rival = ("K", "R", False) if blancas else ("k", "r", True)
    if atacada(t, base, rival):
        return
    if rey in pos.enroque and t[base + 1] == "." and t[base + 2] == "." and t[base + 3] == torre \
            and not atacada(t, base + 1, rival) and not atacada(t, base + 2, rival):
        movs.append((base, base + 2, ""))
    dama_lado = "Q" if blancas else "q"
    if dama_lado in pos.enroque and t[base - 1] == "." and t[base - 2] == "." and t[base - 3] == "." \
            and t[base - 4] == torre and not atacada(t, base - 1, rival) and not atacada(t, base - 2, rival):
        movs.append((base, base - 2, ""))


def pseudo(pos):
    """Todos los movimientos que mueven bien las piezas (sin mirar si dejan al rey en jaque)."""
    t, blancas = pos.tablero, pos.turno == "w"
    movs = []
    for sq in range(64):
        p = t[sq]
        if p == "." or p.isupper() != blancas:
            continue
        tipo = p.upper()
        if tipo == "P":
            movs_peon(pos, sq, blancas, movs)
        elif tipo == "N" or tipo == "K":
            destinos = SALTA_CABALLO[sq] if tipo == "N" else VA_REY[sq]
            for d in destinos:
                q = t[d]
                if q == "." or q.isupper() != blancas:
                    movs.append((sq, d, ""))
            if tipo == "K" and pos.enroque:
                movs_enroque(pos, sq, blancas, movs)
        else:
            for i in (range(4) if tipo == "R" else range(4, 8) if tipo == "B" else range(8)):
                for d in RAYOS[sq][i]:
                    q = t[d]
                    if q == ".":
                        movs.append((sq, d, ""))
                        continue
                    if q.isupper() != blancas:
                        movs.append((sq, d, ""))
                    break
    return movs


def aplicar(pos, m):
    """Devuelve la posición que sale al hacer el movimiento m (no toca la original)."""
    d, h, corona = m
    n = pos.copia()
    t = n.tablero
    pieza = t[d]
    es_peon = pieza in "Pp"
    captura = t[h] != "."
    if es_peon and h == pos.paso and d % 8 != h % 8 and not captura:       # captura al paso
        t[h + (8 if pieza == "P" else -8)] = "."
        captura = True
    t[h], t[d] = pieza, "."
    if corona:
        t[h] = corona.upper() if pieza.isupper() else corona
    if pieza in "Kk" and abs(h - d) == 2:                                   # enroque: mueve la torre
        if h > d:
            t[h - 1], t[h + 1] = t[h + 1], "."
        else:
            t[h + 1], t[h - 2] = t[h - 2], "."
    perdido = ROQUE_PERDIDO.get(d, "") + ROQUE_PERDIDO.get(h, "")
    if perdido:
        n.enroque = "".join(ch for ch in n.enroque if ch not in perdido)
    n.paso = -1
    if es_peon and abs(h - d) == 16:                                        # solo si alguien puede capturarlo
        enemigo = "p" if pieza == "P" else "P"
        if (h % 8 > 0 and t[h - 1] == enemigo) or (h % 8 < 7 and t[h + 1] == enemigo):
            n.paso = (d + h) // 2
    n.medio = 0 if (es_peon or captura) else pos.medio + 1
    if pos.turno == "b":
        n.jugada += 1
    n.turno = "b" if pos.turno == "w" else "w"
    return n


def legales(pos):
    """Movimientos permitidos de verdad: los que no dejan a tu rey en jaque."""
    blancas = pos.turno == "w"
    return [m for m in pseudo(pos) if not rey_atacado(aplicar(pos, m).tablero, blancas)]


def material_insuficiente(t):
    resto = [(i, p) for i, p in enumerate(t) if p not in ".Kk"]
    if not resto:
        return True
    if len(resto) == 1 and resto[0][1] in "NnBb":
        return True
    if all(p in "Bb" for _, p in resto):                    # solo alfiles, todos del mismo color
        return len({(i // 8 + i % 8) % 2 for i, _ in resto}) == 1
    return False


def calcular_resultado(pos, movs_legales, claves):
    """None si sigue la partida, ('mate', ganador) o ('tablas', motivo)."""
    if not movs_legales:
        if en_jaque(pos):
            return ("mate", "b" if pos.turno == "w" else "w")
        return ("tablas", "rey ahogado")
    if material_insuficiente(pos.tablero):
        return ("tablas", "falta de material")
    if pos.medio >= 100:
        return ("tablas", "la regla de los 50 movimientos")
    if claves.count(claves[-1]) >= 3:
        return ("tablas", "triple repetición")
    return None


def texto_jugada(antes, m, jaque, mate):
    """La jugada escrita en notación española: Cg1-f3, e2-e4, O-O, Dd1xh5+ ..."""
    d, h, corona = m
    p = antes.tablero[d]
    if p in "Kk" and abs(h - d) == 2:
        base = "O-O" if h > d else "O-O-O"
    else:
        captura = antes.tablero[h] != "." or (p in "Pp" and h == antes.paso and d % 8 != h % 8)
        base = LETRA[p.upper()] + nombre_casilla(d) + ("x" if captura else "-") + nombre_casilla(h)
        if corona:
            base += "=" + LETRA[corona.upper()]
    return base + ("#" if mate else "+" if jaque else "")


def perdidas(t, blancas):
    """Tipos de pieza que le faltan a un bando (las que le han comido), de mayor a menor."""
    res = []
    for tipo in "QRBNP":
        falta = INICIO[tipo] - t.count(tipo if blancas else tipo.lower())
        res += [tipo] * max(0, falta)
    return res


# ---------------------------------------------------------------- el bot
def evaluar(t):
    """Puntos a favor de las blancas: material + colocación de las piezas."""
    final = "Q" not in t and "q" not in t
    total = 0
    for i, p in enumerate(t):
        if p == ".":
            continue
        tipo = p.upper()
        tabla = REY_FINAL if (tipo == "K" and final) else TABLAS_POS[tipo]
        if p.isupper():
            total += VALOR[tipo] + tabla[i]
        else:
            total -= VALOR[tipo] + tabla[(7 - (i >> 3)) * 8 + (i & 7)]
    return total


def evaluar_rel(pos):
    v = evaluar(pos.tablero)
    return v if pos.turno == "w" else -v


class Tiempo(Exception):
    """Se acabó el tiempo (o hay que parar) mientras el bot pensaba."""


class Bot:
    """Mira unas jugadas por delante (alfa-beta) y elige la que deja mejor posición."""

    def __init__(self, params):
        self.prof_max, self.tiempo, self.ruido = params       # jugadas por delante, segundos y despiste
        self.nodos = 0
        self.limite = 0.0
        self.parar = None

    def elegir(self, pos, claves, parar):
        """Devuelve el movimiento elegido. 'parar' es un Event para cortar el pensamiento."""
        self.parar = parar
        movs = [m for m in legales(pos) if m[2] in ("", "q")]       # coronar solo a dama
        if not movs:
            return None
        if len(movs) == 1:
            return movs[0]
        self.limite = time.monotonic() + self.tiempo
        self.nodos = 0
        mejor = movs[0]
        movs = self.ordenar(pos, movs)
        for prof in range(1, self.prof_max + 1):
            try:
                v, m = self.raiz(pos, movs, prof, claves)
            except Tiempo:
                break
            mejor = m
            movs.remove(m)
            movs.insert(0, m)
            if abs(v) > MATE - 100:
                break
        return mejor

    def raiz(self, pos, movs, prof, claves):
        ruido = self.ruido
        mejor_v, mejor_m, alfa = -INF, movs[0], -INF
        for m in movs:
            n = aplicar(pos, m)
            if ruido:
                v = -self.buscar(n, prof - 1, -INF, INF, 1) + random.uniform(-ruido, ruido)
            else:
                v = -self.buscar(n, prof - 1, -INF, -alfa, 1)
            if clave(n) in claves:
                v -= 20                                         # mejor no repetir posiciones
            if v > mejor_v:
                mejor_v, mejor_m = v, m
            if not ruido and v > alfa:
                alfa = v
        return mejor_v, mejor_m

    def vigilar(self):
        self.nodos += 1
        if self.nodos & 127 == 0 and (time.monotonic() > self.limite or self.parar.is_set()):
            raise Tiempo()

    def buscar(self, pos, prof, alfa, beta, ply):
        self.vigilar()
        if prof <= 0:
            return self.quietud(pos, alfa, beta, 0)
        blancas = pos.turno == "w"
        hubo, mejor = False, -INF
        for m in self.ordenar(pos, pseudo(pos)):
            n = aplicar(pos, m)
            if rey_atacado(n.tablero, blancas):
                continue
            hubo = True
            v = -self.buscar(n, prof - 1, -beta, -alfa, ply + 1)
            if v > mejor:
                mejor = v
            if mejor > alfa:
                alfa = mejor
            if alfa >= beta:
                break
        if not hubo:
            return -(MATE - ply) if rey_atacado(pos.tablero, blancas) else 0
        return mejor

    def quietud(self, pos, alfa, beta, q):
        """Sigue mirando solo las capturas, para no parar justo en medio de un cambio de piezas."""
        self.vigilar()
        est = evaluar_rel(pos)
        if est >= beta or q >= 3:
            return est
        if est > alfa:
            alfa = est
        t, blancas = pos.tablero, pos.turno == "w"
        caps = [m for m in pseudo(pos) if t[m[1]] != "." or m[2] or (m[1] == pos.paso and t[m[0]] in "Pp")]
        for m in self.ordenar(pos, caps):
            n = aplicar(pos, m)
            if rey_atacado(n.tablero, blancas):
                continue
            v = -self.quietud(n, -beta, -alfa, q + 1)
            if v >= beta:
                return v
            if v > alfa:
                alfa = v
        return alfa

    def ordenar(self, pos, movs):
        """Primero las capturas buenas y las coronaciones: así se descartan antes las malas."""
        t = pos.tablero

        def puntos(m):
            v = VALOR[t[m[1]].upper()] * 10 - VALOR[t[m[0]].upper()] if t[m[1]] != "." else 0
            return -(v + (800 if m[2] else 0))
        return sorted(movs, key=puntos)


class Analizador:
    """El motor de la revisión: más fuerte (y más lento) que el bot. Recuerda posiciones ya vistas, ordena
    mejor las jugadas, alarga la búsqueda en los jaques y usa una evaluación más fina."""

    def __init__(self, prof_max=ANALISIS_PROF, tiempo=ANALISIS_TIEMPO):
        self.prof_max, self.tiempo = prof_max, tiempo
        self.tt = {}                    # posición -> (profundidad, valor, tipo, mejor jugada)
        self.killers = {}               # jugadas tranquilas que cortaron la búsqueda, por altura
        self.historia = {}              # lo bien que han ido antes las jugadas (desde, hasta)
        self.parar, self.limite, self.nodos, self.prof_iter = None, 0.0, 0, 1

    def vigilar(self):
        self.nodos += 1
        if self.nodos & 255 == 0 and (time.monotonic() > self.limite or self.parar.is_set()):
            raise Tiempo()

    def ordenar(self, pos, movs, tt_m, ply):
        t, killers = pos.tablero, self.killers.get(ply, ())

        def puntos(m):
            if m == tt_m:
                return 10 ** 7
            if t[m[1]] != ".":
                return 10 ** 6 + 10 * VALOR[t[m[1]].upper()] - VALOR[t[m[0]].upper()]
            if m[2]:
                return 9 * 10 ** 5 if m[2] == "q" else 0
            if m in killers:
                return 8 * 10 ** 5
            return self.historia.get((m[0], m[1]), 0)
        return sorted(movs, key=puntos, reverse=True)

    def guardar_tt(self, k, prof, v, tipo, m, ply):
        if len(self.tt) > 300000:
            self.tt.clear()
        if v > MATE - 1000:
            v += ply
        elif v < -(MATE - 1000):
            v -= ply
        self.tt[k] = (prof, v, tipo, m)

    def buscar(self, pos, prof, alfa, beta, ply):
        self.vigilar()
        blancas = pos.turno == "w"
        jaque = rey_atacado(pos.tablero, blancas)
        if jaque and ply < 2 * self.prof_iter:
            prof += 1                                           # en jaque se mira una jugada más
        if prof <= 0:
            return self.quietud(pos, alfa, beta, ply, 0)
        k = clave(pos)
        e = self.tt.get(k)
        tt_m = None
        if e:
            ep, ev, tipo, tt_m = e
            if ep >= prof:
                ev = ev - ply if ev > MATE - 1000 else ev + ply if ev < -(MATE - 1000) else ev
                if tipo == 0 or (tipo == 1 and ev >= beta) or (tipo == 2 and ev <= alfa):
                    return ev
        alfa0, mejor, mejor_m, hubo = alfa, -INF, None, False
        for m in self.ordenar(pos, pseudo(pos), tt_m, ply):
            n = aplicar(pos, m)
            if rey_atacado(n.tablero, blancas):
                continue
            if not hubo:
                v = -self.buscar(n, prof - 1, -beta, -alfa, ply + 1)
            else:                                               # las demás, primero con ventana estrecha
                v = -self.buscar(n, prof - 1, -alfa - 1, -alfa, ply + 1)
                if alfa < v < beta:
                    v = -self.buscar(n, prof - 1, -beta, -alfa, ply + 1)
            hubo = True
            if v > mejor:
                mejor, mejor_m = v, m
            if v > alfa:
                alfa = v
            if alfa >= beta:
                if pos.tablero[m[1]] == "." and not m[2]:
                    ks = self.killers.setdefault(ply, [])
                    if m not in ks:
                        ks.insert(0, m)
                        del ks[2:]
                    self.historia[(m[0], m[1])] = self.historia.get((m[0], m[1]), 0) + prof * prof
                break
        if not hubo:
            return -(MATE - ply) if jaque else 0
        self.guardar_tt(k, prof, mejor, 1 if mejor >= beta else 2 if mejor <= alfa0 else 0, mejor_m, ply)
        return mejor

    def quietud(self, pos, alfa, beta, ply, q):
        """Solo capturas (y coronar a dama), para no parar en medio de un cambio de piezas."""
        self.vigilar()
        est = evaluar_fino(pos.tablero)
        if pos.turno == "b":
            est = -est
        if est >= beta or q >= 8:
            return est
        if est > alfa:
            alfa = est
        t, blancas = pos.tablero, pos.turno == "w"
        caps = [m for m in pseudo(pos) if t[m[1]] != "." or m[2] == "q"]
        caps.sort(key=lambda m: 10 * VALOR[t[m[1]].upper()] - VALOR[t[m[0]].upper()] if t[m[1]] != "." else 9000,
                  reverse=True)
        for m in caps:
            if t[m[1]] != "." and est + VALOR[t[m[1]].upper()] + 200 < alfa:
                continue                                        # ni comiéndola se llega: no se mira
            n = aplicar(pos, m)
            if rey_atacado(n.tablero, blancas):
                continue
            v = -self.quietud(n, -beta, -alfa, ply + 1, q + 1)
            if v >= beta:
                return v
            if v > alfa:
                alfa = v
        return alfa

    def raiz(self, pos, lista, prof, jugada):
        """La jugada hecha se mira la primera y con ventana completa: así su valor es exacto."""
        alfa, mejor_v, mejor_m, vj = -INF, -INF, None, None
        for i, m in enumerate(lista):
            n = aplicar(pos, m)
            if i == 0:
                v = -self.buscar(n, prof - 1, -INF, INF, 1)
            else:
                v = -self.buscar(n, prof - 1, -alfa - 1, -alfa, 1)
                if v > alfa:
                    v = -self.buscar(n, prof - 1, -INF, -alfa, 1)
            if m == jugada:
                vj = v
            if v > mejor_v:
                mejor_v, mejor_m = v, m
            alfa = max(alfa, v)
        return mejor_v, mejor_m, vj

    def analizar(self, pos, jugada, parar):
        """Mejor jugada y su valor, valor de la jugada hecha y si la mejor era la única buena."""
        self.parar, self.nodos = parar, 0
        movs = legales(pos)
        if not movs:
            return {"mejor": None, "v": -MATE if en_jaque(pos) else 0, "vj": None, "unica": False, "n": 0}
        e = self.tt.get(clave(pos))
        orden = self.ordenar(pos, movs, e[3] if e else None, 0)
        if jugada in orden:
            orden.remove(jugada)
            orden.insert(0, jugada)
        res, hecha, inicio = None, 0, time.monotonic()
        for prof in range(1, self.prof_max + 1):
            self.prof_iter = prof
            self.limite = INF if prof == 1 else inicio + self.tiempo    # la primera vuelta siempre se acaba
            try:
                r = self.raiz(pos, orden, prof, jugada)
            except Tiempo:
                break
            res, hecha = r, prof
            if r[1] != jugada:                                  # la mejor, justo después de la jugada hecha
                orden.remove(r[1])
                orden.insert(1 if jugada else 0, r[1])
            if abs(r[0]) > MATE - 100 and prof >= 3:
                break
        mejor_v, mejor_m, vj = res
        unica = False
        if jugada == mejor_m and len(movs) > 1:
            unica = self.es_unica(pos, movs, mejor_m, mejor_v, max(1, hecha - 1))
        return {"mejor": mejor_m, "v": mejor_v, "vj": vj, "unica": unica, "n": len(movs)}

    def es_unica(self, pos, movs, mejor_m, mejor_v, prof):
        """True si ninguna otra jugada se queda a menos de 10 puntos de % de ganar de la mejor."""
        umbral = int(cp_de_puntos(puntos_victoria(mejor_v) - 10))
        self.limite = time.monotonic() + min(0.4, self.tiempo / 2)    # como mucho, la mitad del tiempo
        try:
            for m in movs:
                if m == mejor_m:
                    continue
                v = -self.buscar(aplicar(pos, m), prof - 1, -umbral - 1, -umbral, 1)
                if v > umbral:
                    return False
        except Tiempo:
            return False
        return True


def explicar(cat, pos, m, n, r, extra):
    """El comentario de una jugada: qué tiene de bueno o qué falla y qué era mejor."""
    if cat == CAT_LIBRO:
        return extra["apertura"] or CATEGORIAS[cat][3]
    if cat == BRILLANTE:
        return f"¡Brillante! Sacrificas {NOMBRE_PIEZA[n.tablero[extra['sac']].upper()]} y es la mejor jugada."
    if cat in (GRAN, MEJOR):
        frase = CATEGORIAS[cat][3]
        if texto_mate(r["vj"]) and r["vj"] > 0:
            quedan = (MATE - r["vj"] + 1) // 2 - 1                # jugadas tuyas que faltan para el mate
            return "¡Jaque mate!" if quedan == 0 else f"{frase} Tienes mate en {quedan}."
        return frase
    if cat not in MALAS:
        return CATEGORIAS[cat][3]
    partes = []
    mate_suyo, mate_tuyo = texto_mate(r["vj"]), texto_mate(r["v"])
    if mate_suyo and r["vj"] < 0:
        partes.append(f"Permites {mate_suyo}.")
    elif extra["regalo"][0] >= 200:
        sq = extra["regalo"][1]
        partes.append(f"Dejas {NOMBRE_PIEZA[n.tablero[sq].upper()]} de {nombre_casilla(sq)} sin defensa.")
    elif mate_tuyo and r["v"] > 0:
        partes.append(f"¡Había {mate_tuyo}!")
    elif cat == FALLO:
        partes.append("El rival se equivocó y no lo aprovechas.")
    if r["mejor"] and r["mejor"] != m:
        partes.append(f"Mejor era {texto_jugada(pos, r['mejor'], False, False)}.")
    return " ".join(partes) or CATEGORIAS[cat][3]


def clasificar_jugada(i, pos, m, n, r, anterior, movs, apertura):
    """Elige la categoría de la jugada i (de Brillante a Grave error) y prepara su comentario."""
    v_mejor = r["v"] if r["vj"] is None else max(r["v"], r["vj"])
    vj = r["vj"]
    antes, despues = puntos_victoria(v_mejor), puntos_victoria(vj)
    es_mejor = m == r["mejor"] or vj >= v_mejor
    dw = 0.0 if es_mejor else max(0.0, antes - despues)
    color = pos.turno
    capturada = VALOR[pos.tablero[m[1]].upper()] if pos.tablero[m[1]] != "." else 0
    colgadas = piezas_colgadas(n.tablero, color, capturada)
    ya_estaban = piezas_colgadas(pos.tablero, color)           # las que ya estaban atacadas antes no cuentan
    regalo = mayor(colgadas)
    sacrificio = mayor({sq: v for sq, v in colgadas.items() if sq == m[1] or sq not in ya_estaban})
    extra = {"apertura": apertura, "regalo": regalo, "sac": sacrificio[1]}
    if apertura:
        cat, dw = CAT_LIBRO, 0.0
    else:
        cat = clasificar(dw, es_mejor)
        recaptura = i > 0 and m[1] == movs[i - 1][1] and capturada
        if cat in (MEJOR, EXCELENTE) and sacrificio[0] >= 200 and despues >= 45 and antes < 97:
            cat = BRILLANTE                                     # regala material... ¡y es lo mejor!
        elif cat == MEJOR and r["unica"] and antes < 97 and not recaptura and not texto_mate(v_mejor) == "mate en 1":
            cat = GRAN
        elif cat in (ERROR, GRAVE) and anterior in (ERROR, GRAVE) and antes >= 60 and despues >= 30:
            cat = FALLO
    return {"cat": cat, "dw": dw, "precision": precision_jugada(dw), "mejor": r["mejor"], "color": color,
            "apertura": apertura, "texto": explicar(cat, pos, m, n, r, extra)}


def montar_analisis(posiciones, movs, datos):
    """Con lo que ha pensado el analizador de cada posición, clasifica las jugadas y saca la barra de evaluación."""
    jugadas, seguidas, en_libro = [], [], True
    for i, m in enumerate(movs):
        seguidas.append(cadena_mov(m))
        apertura = LIBRO.get(" ".join(seguidas)) if en_libro else None
        en_libro = apertura is not None                         # al salirse del libro ya no se vuelve a entrar
        anterior = jugadas[-1]["cat"] if jugadas else None
        jugadas.append(clasificar_jugada(i, posiciones[i], m, posiciones[i + 1], datos[i], anterior, movs, apertura))
    evals = []
    for r, pos in zip(datos, posiciones):                       # siempre desde las blancas
        v = r["v"] if r["vj"] is None else max(r["v"], r["vj"])
        evals.append(v if pos.turno == "w" else -v)
    return {"jugadas": jugadas, "evals": evals}


def analizar_partida(posiciones, movs, parar, progreso):
    """Analiza una partida entera aquí mismo (se usa solo si no se pueden usar otros procesos).
    Devuelve {'jugadas': [...], 'evals': [...]} o None si se cancela. progreso = [hechas, total] va creciendo."""
    an = Analizador()
    datos = []
    progreso[0], progreso[1] = 0, len(posiciones)
    for i, pos in enumerate(posiciones):
        r = an.analizar(pos, movs[i] if i < len(movs) else None, parar)
        if parar.is_set():
            return None
        datos.append(r)
        progreso[0] += 1
    return montar_analisis(posiciones, movs, datos)


# ---------------------------------------------------------------- análisis en otros procesos (otros núcleos)
def datos_posicion(pos):
    """La posición en forma sencilla para mandarla a otro proceso."""
    return "".join(pos.tablero), pos.turno, pos.enroque, pos.paso, pos.medio, pos.jugada


def posicion_de(datos):
    pos = Posicion.__new__(Posicion)
    tablero, pos.turno, pos.enroque, pos.paso, pos.medio, pos.jugada = datos
    pos.tablero = list(tablero)
    return pos


_analizador = None              # en cada proceso ayudante, un analizador que recuerda lo que ya ha visto


def analizar_en_proceso(datos, jugada, tiempo):
    """Lo que hace cada proceso ayudante: analizar una posición (y la jugada que se hizo en ella)."""
    global _analizador
    if _analizador is None:
        _analizador = Analizador()
    _analizador.tiempo = tiempo
    return _analizador.analizar(posicion_de(datos), jugada, threading.Event())


class Analista:
    """Reparte el análisis entre otros procesos, que usan otros núcleos del ordenador: así se analiza
    mientras se juega sin frenar el juego, y al acabar se analizan varias posiciones a la vez."""

    def __init__(self):
        self.n = max(1, min(4, os.cpu_count() or 2))            # ayudantes al acabar la partida: todos los núcleos
        self.n_juego = max(1, self.n - 1)                       # mientras se juega, uno se deja libre para el juego
        self.hechos = {}            # (posición, jugada) -> lo que se ha mandado a analizar (un "future")
        self.cola = []              # lo que falta por mandar: (clave, datos, jugada, tiempo máximo)
        self.en_cola = set()
        self.vuelo = []             # lo que se está analizando ahora mismo
        try:
            self.pool = cf.ProcessPoolExecutor(max_workers=self.n, mp_context=mp.get_context("spawn"))
        except Exception:
            self.pool = None        # no se puede: se analizará como antes, en este mismo programa

    def pedir(self, pos, jugada, libro=False):
        """Apunta una posición para analizar. Devuelve su clave (para luego recoger el resultado)."""
        k = (clave(pos), jugada)
        if k not in self.hechos and k not in self.en_cola:
            self.cola.append((k, datos_posicion(pos), jugada, ANALISIS_LIBRO if libro else ANALISIS_TIEMPO))
            self.en_cola.add(k)
        return k

    def pendientes(self):
        return len(self.cola) + len(self.vuelo)

    def avanzar(self, tiempo=None):
        """Manda trabajo a los ayudantes que estén libres (sin pasarse: uno por ayudante).
        Con 'tiempo' es que la partida ya ha acabado: entonces se usan todos los núcleos."""
        if self.pool is None:
            return
        self.vuelo = [f for f in self.vuelo if not f.done()]
        maximo_vuelo = self.n if tiempo else self.n_juego
        while self.cola and len(self.vuelo) < maximo_vuelo:
            k, datos, jugada, maximo = self.cola.pop(0)
            self.en_cola.discard(k)
            try:
                f = self.pool.submit(analizar_en_proceso, datos, jugada, min(maximo, tiempo or maximo))
            except Exception:
                self.pool = None
                return
            self.hechos[k] = f
            self.vuelo.append(f)

    def resultado(self, k):
        """El análisis ya hecho de esa clave, None si aún no está, o "error" si ha fallado."""
        f = self.hechos.get(k)
        if f is None or not f.done():
            return None
        try:
            return f.result()
        except Exception:
            return "error"

    def olvidar_cola(self):
        """Al empezar otra partida, lo que no se ha mandado aún ya no hace falta (lo ya hecho se guarda)."""
        self.cola, self.en_cola = [], set()
        if len(self.hechos) > 3000:
            self.hechos = {k: f for k, f in self.hechos.items() if not f.done()}

    def cerrar(self):
        if self.pool is not None:
            self.pool.shutdown(wait=False, cancel_futures=True)
            self.pool = None


# ============================================================== DIBUJO DE PIEZAS
def dibujar_pieza(c, pieza, cx, cy, tam, tags=(), estilo=None):
    """Dibuja una pieza (mayúscula = blanca) centrada en (cx, cy) dentro de un cuadro de lado 'tam'."""
    colores = (estilo or ESTILOS_PIEZAS[0])["w" if pieza.isupper() else "b"]
    relleno, borde, detalle = colores[:3]
    brillo = colores[3] if len(colores) > 3 else None
    k = tam / 100.0
    g = 2 if tam < 130 else 4                       # grosor de las líneas

    def px(x, y):
        return cx + (x - 50) * k, cy + (y - 50) * k

    if brillo:                                      # un halo de luz por detrás (estilo neón)
        for item in FORMAS[pieza.upper()]:
            if item[0] == "p":
                c.create_polygon([v for p in item[1] for v in px(*p)], fill="", outline=brillo, width=g + 5,
                                 tags=tags)
    for item in FORMAS[pieza.upper()]:
        tipo = item[0]
        if tipo == "p":
            pts = [v for p in item[1] for v in px(*p)]
            c.create_polygon(pts, fill=relleno, outline=borde, width=g, tags=tags)
        elif tipo == "c":
            x0, y0 = px(item[1] - item[3], item[2] - item[3])
            x1, y1 = px(item[1] + item[3], item[2] + item[3])
            relleno_c = detalle if item[3] < 3 else relleno
            c.create_oval(x0, y0, x1, y1, fill=relleno_c, outline=borde, width=g if item[3] >= 3 else 1, tags=tags)
        elif tipo == "o":
            x0, y0 = px(item[1] - item[3], item[2] - item[4])
            x1, y1 = px(item[1] + item[3], item[2] + item[4])
            c.create_oval(x0, y0, x1, y1, fill=relleno, outline=borde, width=g, tags=tags)
        else:
            x0, y0 = px(item[1], item[2])
            x1, y1 = px(item[3], item[4])
            c.create_line(x0, y0, x1, y1, fill=detalle, width=g, tags=tags)


# ============================================================== DIBUJO DE PERSONAS Y TABLEROS PEQUEÑOS
def dibujar_persona(c, cx, base, tam, a):
    """Cabeza y hombros de una persona con su aspecto 'a' (colores, peinado, gafas...). base = y de abajo."""
    k = tam / 100.0
    g = 2 if tam < 130 else 3
    borde, estilo = "#1b1b1b", a["estilo"]

    def P(x, y):
        return cx + (x - 50) * k, base - (100 - y) * k

    def poli(puntos, relleno):
        c.create_polygon([v for q in puntos for v in P(*q)], fill=relleno, outline=borde, width=g)

    def ovalo(x0, y0, x1, y1, relleno, ancho=g, borde_=borde):
        c.create_oval(*P(x0, y0), *P(x1, y1), fill=relleno, outline=borde_, width=ancho)

    if estilo == "largo":                                   # el pelo largo va detrás
        poli([(27, 30), (24, 74), (40, 80), (60, 80), (76, 74), (73, 30)], a["pelo"])
    if estilo == "rizado":
        for x, y in ((34, 24), (44, 17), (56, 17), (66, 24), (29, 36), (71, 36)):
            ovalo(x - 9, y - 9, x + 9, y + 9, a["pelo"])
    poli([(8, 100), (12, 76), (30, 66), (70, 66), (88, 76), (92, 100)], a["ropa"])         # hombros
    ovalo(43, 52, 57, 70, a["piel"])                                                       # cuello
    if a["corbata"]:
        poli([(40, 66), (50, 80), (60, 66)], "#ffffff")
        poli([(47, 72), (53, 72), (55, 100), (45, 100)], a["acento"])
    ovalo(30, 14, 70, 62, a["piel"])                                                       # cabeza
    if estilo in ("corto", "largo", "canas"):
        c.create_arc(*P(29, 12), *P(71, 60), start=15, extent=150, fill=a["pelo"], outline="", style="chord")
    if a["barba"]:
        c.create_arc(*P(31, 32), *P(69, 70), start=200, extent=140, fill=a["pelo"], outline="", style="chord")
    for x in (42, 58):                                                                      # ojos y cejas
        ovalo(x - 2.5, 39, x + 2.5, 44, "#111111", 1)
        c.create_line(*P(x - 5, 34), *P(x + 5, 34 + (1.5 if a["serio"] else 0) * (1 if x < 50 else -1)),
                      fill="#222222", width=g)
    if a["gafas"]:
        for x in (42, 58):
            c.create_oval(*P(x - 7, 34), *P(x + 7, 47), outline="#222222", width=g)
        c.create_line(*P(49, 40), *P(51, 40), fill="#222222", width=g)
    if a["serio"]:
        c.create_line(*P(43, 53), *P(57, 53), fill="#222222", width=g)
    else:
        c.create_arc(*P(42, 46), *P(58, 58), start=200, extent=140, style="arc", outline="#222222", width=g)
    if estilo == "gorro":
        ovalo(24, 10, 76, 30, a["acento"])


def mini_tablero(c, x, y, lado, n, t):
    """Un tablero pequeño de n x n casillas (para decorar los escenarios)."""
    s = lado / n
    for f in range(n):
        for col in range(n):
            c.create_rectangle(x + col * s, y + f * s, x + (col + 1) * s, y + (f + 1) * s,
                               fill=t(LUZ if (f + col) % 2 == 0 else OSCURO), outline="")
    c.create_rectangle(x - 2, y - 2, x + lado + 2, y + lado + 2, outline=t("#3a2410"), width=3)


def dibujar_marca(c, x, y, cat, r=8):
    """El círculo de color con la marca de una jugada (estrella, !, ?!, ?, ??)."""
    _, color, marca, _ = CATEGORIAS[cat]
    c.create_oval(x - r, y - r, x + r, y + r, fill=color, outline="#1b1b1b")
    if cat == MEJOR:                                        # la estrella se dibuja a mano
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rr = r * (0.7 if i % 2 == 0 else 0.3)
            pts += [x + math.cos(ang) * rr, y + math.sin(ang) * rr]
        c.create_polygon(pts, fill="#ffffff", outline="")
    elif cat == CAT_LIBRO:                                  # un libro abierto
        for lado in (-1, 1):
            c.create_polygon(x + lado * 0.1 * r, y - 0.35 * r, x + lado * 0.8 * r, y - 0.55 * r,
                             x + lado * 0.8 * r, y + 0.45 * r, x + lado * 0.1 * r, y + 0.65 * r,
                             fill="#ffffff", outline="")
    else:
        c.create_text(x, y, text=marca, fill="#1b1b1b", font=(FUENTE, 8 if len(marca) > 1 else 10, "bold"))


# ============================================================== EL JUEGO (ventana, menús y dibujo)
class Juego:
    def __init__(self, usuario):
        self.usuario = usuario
        self.ruta = ruta_partida(usuario)
        self.datos = cargar_datos(self.ruta)
        self.nivel = self.datos["nivel"]            # nivel de la partida que se juega ahora
        self.color_humano = self.datos["color"]
        self.modo = self.datos["modo"]              # bot, dos o historia (u online, si hay rival conectado)
        self.con = None                             # la conexión con el otro jugador (solo en el modo online)
        self.online = False
        self.aviso = ""                             # un mensaje para el menú (por ejemplo, "tu rival se ha ido")
        self.entrada_red = []                       # mensajes del rival que aún no se han podido aplicar
        self.reloj_base, self.inc_base = None, 0    # el reloj con el que empieza cada partida online
        self.quiero_revancha = self.quiere_revancha = False
        self.rival_fuera = False                    # el rival se ha ido (ya no hay revancha)
        self.cita_salir = 0.0                       # para pedir confirmación antes de abandonar
        self.params_bot = PARAMS_NIVEL[self.nivel]

        self.root = tk.Tk()
        self.root.title("Ajedrez")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=ANCHO, height=ALTO, bg=FONDO, highlightthickness=0)
        self.canvas.pack()
        self.fuentes = {}           # fuentes ya creadas (para medir dónde caen las flechas ◀ ▶)

        self.estado = "menu"        # menu, rapida, historia, dialogo, jugando, promocion, fin
        self.items = []             # botones de la pantalla: {caja, accion, selector, activo}
        self.foco = 0               # el botón marcado (con el ratón o con las flechas)
        self.sucio = True           # hay que volver a dibujar
        self.frames = 0
        self.gi = 0                 # episodio de la historia que se juega
        self.cap = 0                # capítulo que se ve en la pantalla de la historia
        self.dialogo = None
        self.botones_fin = []
        self.texto_fin = ""
        self.deshacer_restantes = DESHACER_HISTORIA

        self.bot = None
        self.pensando = False
        self.evento = None          # para parar al bot si se cambia de partida
        self.res_bot = None
        self.espera_bot = 0
        self.espera_obj = ESPERA_BOT    # cuánto espera el bot antes de mover (menos si va justo de tiempo)
        self.tic = time.monotonic()     # para medir el tiempo de los relojes
        self.analista = Analista()  # analiza las jugadas en otros procesos mientras se juega
        self.claves_an = []         # lo que hay que recoger del analista para la revisión
        self.tiempo_fin = ANALISIS_TIEMPO
        self.ev_analisis = None     # para parar el análisis de la partida
        self.analizando = False
        self.analisis = None        # el resultado del análisis (o None si aún no está)
        self.res_analisis = None
        self.progreso = [0, 0]
        self.pos_an, self.movs_an, self.textos_an = [], [], []
        self.rev_i = 0              # jugada que se ve en la revisión
        self.zonas = []             # las casillas de la lista de jugadas donde se puede hacer clic
        self.nueva_partida()
        self.ir_a("menu")

        self.canvas.bind("<Motion>", self.al_mover)
        self.canvas.bind("<ButtonPress-1>", self.al_pulsar)
        self.canvas.bind("<ButtonPress-3>", self.quitar_anticipada)
        self.root.bind("<KeyPress>", self.al_tecla)
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.centrar()
        self.proximo = time.monotonic()
        self.bucle()

    def centrar(self):
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - ANCHO) // 2
        y = max(0, (self.root.winfo_screenheight() - ALTO) // 3)
        self.root.geometry(f"+{x}+{y}")

    def guardar(self):
        guardar_datos(self.ruta, self.datos)

    def pieza(self, c, p, x, y, tam):
        dibujar_pieza(c, p, x, y, tam, estilo=ESTILOS_PIEZAS[self.datos["piezas"]])

    def estilo_tablero(self):
        return ESTILOS_TABLERO[self.datos["tablero"]]

    # ---------------------------------------------------------- bucle: 60 pasos por segundo
    def bucle(self):
        self.actualizar()
        self.dibujar()
        self.proximo += 1.0 / FPS
        espera = int((self.proximo - time.monotonic()) * 1000)
        if espera < -100:                       # si vamos muy tarde, no intentamos recuperar
            self.proximo = time.monotonic()
        self.root.after(max(1, espera), self.bucle)

    # ---------------------------------------------------------- lógica de la partida
    def vs_bot(self):
        return self.modo in ("bot", "historia")

    def nombre_bot(self):
        return EPISODIOS[self.gi]["rival"] if self.modo == "historia" else f"Bot ({NIVELES[self.nivel]})"

    def nueva_partida(self):
        """Deja todo listo para una partida desde cero (con el modo, nivel y color que haya)."""
        self.cancelar_bot()
        self.cancelar_analisis()
        self.pos = Posicion()
        self.historial = []                     # posiciones anteriores (para deshacer)
        self.movs = []                          # movimientos hechos
        self.jugadas = []                       # lo mismo, escrito para leer
        self.claves = [clave(self.pos)]
        self.legales = legales(self.pos)
        self.seleccion = None
        self.destinos = []
        self.ultima = None
        self.anim = None
        self.fin_pend = None
        self.promocion = None
        self.premovs = []                       # jugadas preparadas (online), en orden: [(desde, hasta), ...]
        self.analista.olvidar_cola()
        self.dialogo = None
        self.deshacer_restantes = DESHACER_HISTORIA
        self.reloj = {"w": None, "b": None}     # segundos que le quedan a cada uno (None = sin reloj)
        self.inc = 0
        self.texto_relojes = None
        self.orientacion = self.color_humano if (self.vs_bot() or self.online) else "w"
        self.bot = Bot(self.params_bot) if self.vs_bot() else None
        self.estado = "jugando"
        self.foco = None
        self.items = []                         # los botones del menú de antes ya no valen
        self.actualizar_mensaje()
        self.sucio = True

    def empezar_rapida(self):
        d = self.datos
        self.modo, self.nivel, self.color_humano = d["modo"], d["nivel"], d["color"]
        self.params_bot = PARAMS_NIVEL[self.nivel]
        self.nueva_partida()
        self.poner_reloj()
        self.guardar_en_curso()
        self.tras_jugada()                      # si el bot juega con blancas, empieza él

    # ---------------------------------------------------------- online (red local)
    def abrir_online(self):
        """El botón «Online» del menú: crear partida o unirse, y luego las reglas (las pone el anfitrión)."""
        if red is None:
            return
        self.aviso = ""
        con, ip = red.dialogo(self.root, "ajedrez", self.usuario, self.datos["ip"])
        if ip != self.datos["ip"] and len(ip) <= 60:
            self.datos["ip"] = ip
            self.guardar()
        self.sucio = True
        if con is None:
            return
        self.con, self.online, self.modo = con, True, "online"
        self.entrada_red, self.rival_fuera = [], False
        self.quiero_revancha = self.quiere_revancha = False
        self.nueva_partida()
        self.ir_a("online_reglas" if con.rol == "anfitrion" else "online_espera")

    def empezar_online(self):
        """(Anfitrión) Empieza la partida con las reglas elegidas y se las cuenta al otro."""
        d = self.datos
        self.color_humano = d["color"]
        self.nueva_partida()
        tu, rival = TIEMPOS[d["reloj_tu"]], TIEMPOS[d["reloj_rival"]]
        tu, rival = (None if tu is None else float(tu)), (None if rival is None else float(rival))
        r = [tu, rival] if self.color_humano == "w" else [rival, tu]        # [blancas, negras]
        inc = INCREMENTOS[d["reloj_inc"]] if (tu or rival) else 0
        self.con.enviar("inicio", r=r, inc=inc, c=self.color_humano)
        self.poner_reloj_online(r, inc)
        self.actualizar_mensaje()

    def dejar_online(self, aviso=""):
        """Vuelve al menú de siempre y cierra la conexión."""
        self.cancelar_bot()
        self.cancelar_analisis()
        if self.con is not None:
            self.con.cerrar()
        self.con, self.online = None, False
        self.entrada_red = []
        self.quiero_revancha = self.quiere_revancha = False
        d = self.datos
        self.modo, self.nivel, self.color_humano = d["modo"], d["nivel"], d["color"]
        self.params_bot = PARAMS_NIVEL[self.nivel]
        self.nueva_partida()
        self.ir_a("menu")
        self.aviso = aviso
        self.guardar()

    def poner_reloj_online(self, r, inc):
        self.reloj_base, self.inc_base = list(r), inc
        self.reloj = {"w": r[0], "b": r[1]}
        self.inc = inc
        self.texto_relojes = None
        self.sucio = True

    def rival_color(self):
        return "b" if self.color_humano == "w" else "w"

    def procesar_red(self):
        """Lee lo que ha mandado el rival y lo aplica cuando se puede (sin bloquear nada)."""
        self.entrada_red.extend(self.con.recibir())
        while self.entrada_red:
            msg = self.entrada_red[0]
            if not self.aplicar_mensaje(msg):
                break                           # ahora no se puede (por ejemplo, está la animación): luego
            if self.entrada_red and self.entrada_red[0] is msg:
                self.entrada_red.pop(0)

    def aplicar_mensaje(self, msg):
        """Devuelve False si el mensaje tiene que esperar."""
        t = msg.get("t")
        jugando = self.estado in ("jugando", "promocion")
        if t == "inicio":
            r, inc, c = msg.get("r"), msg.get("inc"), msg.get("c")
            ok = isinstance(r, list) and len(r) == 2 and all(
                x is None or (type(x) in (int, float) and 0 < x <= 36000) for x in r)
            if ok and type(inc) is int and 0 <= inc <= 60 and c in ("w", "b") \
                    and self.con.rol == "invitado" and self.estado == "online_espera":
                self.color_humano = "b" if c == "w" else "w"        # el anfitrión elige su color
                self.nueva_partida()
                self.poner_reloj_online(r, inc)
                self.actualizar_mensaje()
        elif t == "mov":
            if not jugando:
                return True                     # la partida ya ha acabado: se ignora
            if self.anim is not None or self.fin_pend is not None or self.pensando:
                return False
            m = leer_mov(msg.get("m"))
            if self.pos.turno == self.color_humano or m is None or m not in self.legales:
                return True                     # no es su turno o la jugada no vale: se ignora
            lado = self.pos.turno
            self.promocion = None
            self.estado = "jugando"
            self.jugar(m, remoto=True)
            r = msg.get("r")
            if self.reloj[lado] is not None and type(r) in (int, float) and 0 <= r <= 36000:
                self.reloj[lado] = float(r)     # el reloj bueno es el del que ha movido
        elif t == "abandono":
            if jugando:
                self.promocion = None
                self.estado = "jugando"
                self.terminar(("abandono", self.color_humano))
        elif t == "tiempo":
            if jugando and self.reloj[self.rival_color()] is not None:
                self.promocion = None
                self.sin_tiempo(self.rival_color())
        elif t == "revancha":
            self.quiere_revancha = True
            self.mirar_revancha()
        elif t == "_desconectado":
            self.rival_fuera = True
            if self.estado in ("online_reglas", "online_espera"):
                self.dejar_online("Tu rival se ha ido. Puedes crear otra partida con «Online».")
                return True
            if jugando:
                self.promocion = None
                self.estado = "jugando"
                self.terminar(("desconexion", self.color_humano))
            elif self.estado == "fin":
                self.texto_fin += "\nTu rival se ha ido."
                self.botones_fin = [b for b in self.botones_fin if b[1] != self.pedir_revancha]
            self.sucio = True
        return True

    def pedir_revancha(self):
        if self.quiero_revancha or self.rival_fuera:
            return
        self.quiero_revancha = True
        self.texto_fin += "\nEsperando a tu rival..."
        self.con.enviar("revancha")
        self.mirar_revancha()
        self.sucio = True

    def mirar_revancha(self):
        if self.quiero_revancha and self.quiere_revancha:
            self.quiero_revancha = self.quiere_revancha = False
            self.color_humano = self.rival_color()          # se cambian los colores...
            self.nueva_partida()
            w, b = self.reloj_base or [None, None]
            self.poner_reloj_online([b, w], self.inc_base)  # ...y cada uno se lleva su tiempo
            self.actualizar_mensaje()
        elif self.quiero_revancha:
            self.mensaje = "Esperando a que tu rival acepte la revancha..."

    def salir_online(self, seguro=False):
        """Volver al menú. Si se está jugando, se abandona (y se pide confirmación una vez)."""
        jugando = self.estado in ("jugando", "promocion") and self.con.viva
        if jugando and self.movs and not seguro:
            ahora = time.monotonic()
            if ahora - self.cita_salir > 4.0:
                self.cita_salir = ahora
                self.mensaje = "Si sales, abandonas y pierdes. Pulsa otra vez para salir."
                self.sucio = True
                return
        if jugando and self.movs:
            self.con.enviar("abandono")
            self.datos["online"]["perdidas"] += 1
        self.dejar_online()

    def poner_reloj(self):
        """El tiempo de cada uno según lo elegido en la partida rápida."""
        d = self.datos
        tu, rival = TIEMPOS[d["reloj_tu"]], TIEMPOS[d["reloj_rival"]]
        if self.vs_bot():
            w, b = (tu, rival) if self.color_humano == "w" else (rival, tu)
        else:
            w, b = tu, rival                    # con 2 jugadores: el primero es el de las blancas
        self.reloj = {"w": None if w is None else float(w), "b": None if b is None else float(b)}
        self.inc = INCREMENTOS[d["reloj_inc"]] if (w or b) else 0

    def empezar_episodio(self, gi):
        """Primero el diálogo de antes; al acabar, la partida."""
        self.gi = gi
        self.abrir_dialogo(EPISODIOS[gi], EPISODIOS[gi]["antes"], lambda: self.iniciar_historia(gi))

    def iniciar_historia(self, gi):
        ep = EPISODIOS[gi]
        self.gi, self.modo, self.color_humano = gi, "historia", ep["color"]
        self.params_bot = params_dif(ep["dif"])
        self.nueva_partida()
        self.guardar_en_curso()
        self.tras_jugada()

    def repetir(self):
        """Otra partida igual que la que se acaba de jugar."""
        if self.modo == "historia":
            self.iniciar_historia(self.gi)
        else:
            self.empezar_rapida()

    def continuar(self):
        g = self.datos["en_curso"]
        if not g:
            return
        self.modo, self.nivel, self.color_humano = g["modo"], g["nivel"], g["color"]
        if self.modo == "historia":
            self.gi = g["episodio"]
            self.color_humano = EPISODIOS[self.gi]["color"]
            self.params_bot = params_dif(EPISODIOS[self.gi]["dif"])
        else:
            self.params_bot = PARAMS_NIVEL[self.nivel]
        self.nueva_partida()
        self.deshacer_restantes = g["deshacer"]
        self.reloj = {"w": g["reloj"][0], "b": g["reloj"][1]}
        self.inc = g["inc"]
        for s in g["jugadas"]:
            m = leer_mov(s)
            if m not in self.legales:           # algo no cuadra: se empieza de cero
                self.nueva_partida()
                break
            self.hacer(m, False)
        self.fin_pend = None
        self.tras_jugada()

    def turno_bot(self):
        return self.vs_bot() and self.pos.turno != self.color_humano

    def humano_juega(self):
        return (self.estado == "jugando" and self.anim is None and not self.pensando
                and self.fin_pend is None and not self.turno_bot()
                and (not self.online or self.pos.turno == self.color_humano))

    def hacer(self, m, animar=True):
        """Hace el movimiento m: actualiza la posición, el historial y mira si se acaba la partida."""
        antes = self.pos
        pieza = antes.tablero[m[0]]
        self.historial.append(antes)
        self.pos = aplicar(antes, m)
        self.claves.append(clave(self.pos))
        self.legales = legales(self.pos)
        self.fin_pend = calcular_resultado(self.pos, self.legales, self.claves)
        mate = self.fin_pend is not None and self.fin_pend[0] == "mate"
        self.movs.append(m)
        self.jugadas.append(texto_jugada(antes, m, en_jaque(self.pos), mate))
        libro = " ".join(cadena_mov(x) for x in self.movs) in LIBRO
        self.analista.pedir(antes, m, libro)                    # se analiza ya, en otro proceso
        self.ultima = (m[0], m[1])
        self.seleccion, self.destinos = None, []
        self.anim = {"pieza": self.pos.tablero[m[1]], "desde": m[0], "hasta": m[1], "t": 0} if animar else None
        self.actualizar_mensaje()
        self.sucio = True

    def jugar(self, m, remoto=False):
        lado = self.pos.turno
        sel = self.seleccion if remoto and not self.premovs else None
        self.hacer(m)
        if sel is not None and self.pos.tablero[sel] != "." and color_de(self.pos.tablero[sel]) == self.pos.turno:
            self.seleccion = sel
            self.destinos = [x for x in self.legales if x[0] == sel]
        if self.reloj[lado] is not None:
            self.reloj[lado] += self.inc            # el incremento: segundos de regalo por jugar
        if self.online and not remoto:              # mi jugada: se la mando al rival (con mi reloj)
            r = self.reloj[lado]
            self.con.enviar("mov", m=cadena_mov(m), r=None if r is None else round(r, 2))
        self.guardar_en_curso()

    def tras_jugada(self):
        """Se llama cuando la jugada ya se ha visto: o se acaba la partida, o le toca al bot."""
        if self.estado != "jugando":
            return
        if self.fin_pend:
            self.terminar(self.fin_pend)
        elif self.turno_bot():
            self.lanzar_bot()
        elif self.premovs and self.humano_juega():
            self.jugar_anticipada()

    def puede_anticipar(self):
        """Online, mientras le toca al rival, se puede preparar la jugada siguiente."""
        return (self.online and self.estado == "jugando" and self.fin_pend is None
                and self.pos.turno != self.color_humano)

    def jugar_anticipada(self):
        """Juega la primera jugada preparada si ahora vale (si corona, a dama). Si no vale, se anulan todas."""
        d, h = self.premovs.pop(0)
        buenas = [m for m in self.legales if m[0] == d and m[1] == h]
        if buenas:
            self.jugar(next((m for m in buenas if m[2] in ("", "q")), buenas[0]))
        else:
            self.premovs = []
            self.mensaje = "Tu jugada preparada ya no vale. Tu turno"
            self.sucio = True

    def tablero_previsto(self):
        """El tablero con las jugadas preparadas ya hechas (así se ve y así se preparan las siguientes)."""
        return tablero_con(self.pos.tablero, self.pos.enroque, self.premovs)

    def clic_anticipada(self, sq):
        """Clic en el tablero mientras piensa el rival: elegir pieza y destino de una jugada preparada."""
        t, enroque = self.tablero_previsto()
        if sq is not None and self.seleccion is not None and sq in {m[1] for m in self.destinos}:
            if len(self.premovs) < MAX_ANTICIPADAS:
                self.premovs.append((self.seleccion, sq))       # se añade al final de la cola
            self.seleccion, self.destinos = None, []
        elif sq is not None and sq != self.seleccion and t[sq] != "." and color_de(t[sq]) == self.color_humano:
            self.seleccion = sq
            self.destinos = [(sq, h, "") for h in destinos_anticipados(t, sq, enroque)]
        else:
            self.quitar_anticipada()                            # clic fuera: se quitan todas
        self.sucio = True

    def quitar_anticipada(self, e=None):
        """Clic derecho: quita todas las jugadas preparadas (y la pieza elegida para preparar)."""
        if self.premovs or (self.seleccion is not None and self.puede_anticipar()):
            self.premovs, self.seleccion, self.destinos = [], None, []
            self.sucio = True

    def actualizar(self):
        self.frames += 1
        if self.online:
            self.procesar_red()
            if self.estado == "online_espera" and self.frames % 20 == 0:
                self.sucio = True               # para los puntitos de «esperando»
        ahora = time.monotonic()
        self.correr_reloj(min(1.0, ahora - self.tic))
        self.tic = ahora
        self.analista.avanzar(self.tiempo_fin if self.claves_an else None)   # al acabar, si falta mucho, se piensa menos
        if self.analizando and self.claves_an:
            self.recoger_analisis()
        elif self.analizando:
            r = self.res_analisis
            if r is not None and r[0] is self.ev_analisis:
                self.analizando, self.analisis, self.res_analisis = False, r[1], None
                self.sucio = True
            elif self.estado == "revision" and self.frames % 6 == 0:
                self.sucio = True                   # para que avance la barra de progreso
        if self.anim is not None:
            self.anim["t"] += 1
            self.sucio = True
            if self.anim["t"] >= DURACION_ANIM:
                self.anim = None
                self.tras_jugada()
        elif self.pensando:
            self.espera_bot += 1
            if self.frames % 15 == 0:
                self.sucio = True
            r = self.res_bot
            if r is not None and r[0] is self.evento and self.espera_bot >= self.espera_obj:
                self.pensando, self.res_bot = False, None
                m = r[1] if r[1] in self.legales else random.choice(self.legales)
                self.jugar(m)

    def correr_reloj(self, dt):
        """Le quita tiempo al reloj del que tiene que mover."""
        if self.estado not in ("jugando", "promocion") or self.anim is not None or self.fin_pend is not None:
            return
        lado = self.pos.turno
        if self.reloj[lado] is None:
            return
        self.reloj[lado] = max(0.0, self.reloj[lado] - dt)
        if self.reloj[lado] <= 0:
            if self.online:
                if lado != self.color_humano:   # el del rival lo da por acabado él mismo (o nos lo dirá)
                    return
                self.con.enviar("tiempo")
            self.sin_tiempo(lado)
            return
        textos = tuple(None if r is None else texto_reloj(r) for r in self.reloj.values())
        if textos != self.texto_relojes:        # solo se redibuja cuando cambia lo que se ve
            self.texto_relojes = textos
            self.sucio = True

    def sin_tiempo(self, lado):
        """Se acabó el tiempo de 'lado': pierde, salvo que al otro no le queden piezas para dar mate."""
        self.cancelar_bot()
        self.promocion = None
        self.estado = "jugando"
        ganador = "b" if lado == "w" else "w"
        if puede_ganar(self.pos.tablero, ganador):
            self.terminar(("tiempo", ganador))
        else:
            self.terminar(("tablas", "tiempo (y no quedan piezas para dar mate)"))

    def actualizar_mensaje(self):
        p = self.pos
        if self.online:
            base = "Tu turno" if p.turno == self.color_humano else f"Mueve {self.con.rival}"
        elif self.vs_bot():
            rival = EPISODIOS[self.gi]["rival"] if self.modo == "historia" else "el bot"
            base = "Tu turno" if p.turno == self.color_humano else f"Piensa {rival}"
        else:
            base = "Mueven las blancas" if p.turno == "w" else "Mueven las negras"
        if en_jaque(p):
            base += "  ·  ¡Jaque!"
        self.mensaje = base

    # ---------------------------------------------------------- el bot piensa en otro hilo
    def lanzar_bot(self):
        self.pensando = True
        self.espera_bot = 0
        resto, base = self.reloj[self.pos.turno], self.params_bot[1]
        if resto is None:
            self.bot.tiempo, self.espera_obj = base, ESPERA_BOT
        else:                                   # con reloj, el bot reparte su tiempo
            self.bot.tiempo = max(0.05, min(base, resto / 30 + self.inc * 0.6))
            self.espera_obj = ESPERA_BOT if resto > 30 else 3
        self.res_bot = None
        evento = self.evento = threading.Event()
        pos, claves, bot = self.pos, list(self.claves), self.bot

        def tarea():
            try:
                m = bot.elegir(pos, claves, evento)
            except Exception:                   # si algo falla, el juego elige una jugada cualquiera
                m = None
            self.res_bot = (evento, m)
        threading.Thread(target=tarea, daemon=True).start()

    def cancelar_bot(self):
        if self.evento is not None:
            self.evento.set()
        self.pensando = False
        self.res_bot = None

    # ---------------------------------------------------------- fin de partida y guardado
    def terminar(self, res):
        tipo, dato = res
        self.estado = "fin"
        self.fin_pend = None
        self.premovs, self.seleccion, self.destinos = [], None, []
        self.datos["en_curso"] = None
        if self.movs:
            self.lanzar_analisis()                  # mientras lees el resultado, el ordenador ya analiza
        if self.modo == "historia":
            self.fin_historia(tipo, dato)
        elif self.online:
            self.fin_online(tipo, dato)
        else:
            self.fin_rapida(tipo, dato)
        self.guardar()
        self.foco = 0
        self.sucio = True

    def fin_rapida(self, tipo, dato):
        d = self.datos
        if tipo in ("mate", "tiempo"):
            if self.vs_bot():
                gano = dato == self.color_humano
                self.texto_fin = self.texto_victoria(tipo, gano)
                d["vs_bot"][CLAVES_NIVEL[self.nivel]]["ganadas" if gano else "perdidas"] += 1
            else:
                ganan, pierden = ("blancas", "negras") if dato == "w" else ("negras", "blancas")
                self.texto_fin = f"¡Jaque mate! Ganan las {ganan}." if tipo == "mate" else \
                    f"Se acabó el tiempo de las {pierden}. Ganan las {ganan}."
                d["dos_jugadores"]["partidas"] += 1
                d["dos_jugadores"]["gana_blancas" if dato == "w" else "gana_negras"] += 1
        else:
            self.texto_fin = f"Tablas por {dato}."
            if self.vs_bot():
                d["vs_bot"][CLAVES_NIVEL[self.nivel]]["tablas"] += 1
            else:
                d["dos_jugadores"]["partidas"] += 1
                d["dos_jugadores"]["tablas"] += 1
        self.botones_fin = self.con_revision([("Otra partida", self.repetir), ("Menú", self.volver_menu)])

    def fin_online(self, tipo, dato):
        d, rival = self.datos["online"], self.con.rival
        if tipo == "tablas":
            self.texto_fin = f"Tablas por {dato}."
            d["tablas"] += 1
        else:
            gano = dato == self.color_humano
            d["ganadas" if gano else "perdidas"] += 1
            if tipo == "mate":
                self.texto_fin = "¡Jaque mate! ¡Has ganado!" if gano else f"Jaque mate. Gana {rival}."
            elif tipo == "tiempo":
                self.texto_fin = "¡A tu rival se le acabó el tiempo! ¡Has ganado!" if gano else \
                    "Se te acabó el tiempo. Has perdido."
            elif tipo == "abandono":
                self.texto_fin = f"{rival} ha abandonado. ¡Has ganado!"
            else:
                self.texto_fin = "Se ha perdido la conexión con tu rival. Ganas la partida."
        botones = [("Salir al menú", lambda: self.salir_online(True))]
        if self.con.viva and not self.rival_fuera:
            botones.insert(0, ("Revancha", self.pedir_revancha))
        self.botones_fin = self.con_revision(botones)

    def texto_victoria(self, tipo, gano):
        if tipo == "mate":
            return "¡Jaque mate! ¡Has ganado!" if gano else "Jaque mate. Gana el bot."
        return "¡Al bot se le acabó el tiempo! ¡Has ganado!" if gano else "Se te acabó el tiempo. Gana el bot."

    def fin_historia(self, tipo, dato):
        h, ep = self.datos["historia"], EPISODIOS[self.gi]
        if tipo == "mate" and dato == self.color_humano:
            h["superados"] = max(h["superados"], self.gi + 1)
            if self.gi == len(EPISODIOS) - 1:
                h["completada"] += 1
            self.guardar()
            self.abrir_dialogo(ep, ep["despues"], self.resultado_historia)
            return
        if tipo == "mate":
            h["derrotas"] += 1
            self.texto_fin = f"{ep['rival']} te ha ganado. ¡Inténtalo otra vez!"
        else:
            self.texto_fin = f"Tablas por {dato}. ¡Para pasar de episodio hay que ganar!"
        self.botones_fin = self.con_revision([("Reintentar", self.repetir), ("Historia", lambda: self.ir_a("historia"))])

    def resultado_historia(self):
        botones = [("Historia", lambda: self.ir_a("historia"))]
        if self.gi < len(EPISODIOS) - 1:
            botones.insert(0, ("Siguiente episodio", lambda: self.empezar_episodio(self.gi + 1)))
            texto = f"¡Episodio superado!  {EPISODIOS[self.gi + 1]['titulo']} te espera."
        else:
            texto = "¡GRAN MAESTRO! Has completado tu carrera. Ya tienes el nivel Maestro."
        self.estado, self.texto_fin, self.botones_fin = "fin", texto, self.con_revision(botones)
        self.foco = 0
        self.sucio = True

    def guardar_en_curso(self):
        if self.online:
            return                                  # una partida online no se puede retomar
        if self.movs and self.estado in ("jugando", "promocion"):
            self.datos["en_curso"] = {"modo": self.modo, "nivel": self.nivel, "color": self.color_humano,
                                      "jugadas": [cadena_mov(m) for m in self.movs],
                                      "episodio": self.gi if self.modo == "historia" else 0,
                                      "deshacer": self.deshacer_restantes,
                                      "reloj": [None if r is None else round(r, 1) for r in
                                                (self.reloj["w"], self.reloj["b"])],
                                      "inc": self.inc}
        else:
            self.datos["en_curso"] = None
        self.guardar()

    def cerrar_partida(self):
        """Antes de salir al menú o cerrar: se para al bot y se guarda lo que haya."""
        self.cancelar_bot()
        if self.estado in ("jugando", "promocion"):
            if self.fin_pend:
                self.estado = "jugando"
                self.terminar(self.fin_pend)
            else:
                self.guardar_en_curso()
        else:
            self.guardar()

    def volver_menu(self):
        if self.online:
            return self.salir_online()
        self.cerrar_partida()
        self.ir_a("menu")

    def cerrar(self):
        if self.online:                             # cerrar la ventana en plena partida = abandonar
            if self.estado in ("jugando", "promocion") and self.movs and self.con.viva:
                self.con.enviar("abandono")
                self.datos["online"]["perdidas"] += 1
            self.cancelar_bot()
            self.cancelar_analisis()
            self.con.cerrar()
            self.guardar()
            self.analista.cerrar()
            self.root.destroy()
            return
        self.cerrar_partida()
        self.analista.cerrar()
        self.root.destroy()

    def ir_a(self, estado):
        """Cambia de pantalla (menu, rapida o historia) y limpia lo que había."""
        self.cancelar_analisis()
        self.estado = estado
        if estado != "menu":
            self.aviso = ""
        self.dialogo = None
        self.items = []
        self.foco = 0
        if estado == "historia":
            ep = EPISODIOS[min(self.datos["historia"]["superados"], len(EPISODIOS) - 1)]
            self.cap = ep["cap"]
            self.foco = ep["num"]                   # el primer episodio sin superar
        elif estado == "rapida":
            self.foco = 6                       # ¡A JUGAR!
        self.sucio = True

    # ---------------------------------------------------------- acciones del jugador
    def deshacer(self):
        if self.online or self.estado != "jugando" or self.anim is not None or not self.historial:
            return
        if self.modo == "historia" and self.deshacer_restantes <= 0:
            return
        self.cancelar_bot()
        if self.modo == "historia":
            self.deshacer_restantes -= 1
        while self.historial:
            self.pos = self.historial.pop()
            self.claves.pop()
            self.jugadas.pop()
            self.movs.pop()
            if not self.vs_bot() or self.pos.turno == self.color_humano:
                break
        self.legales = legales(self.pos)
        self.fin_pend = None
        self.ultima = self.movs[-1][:2] if self.movs else None
        self.seleccion, self.destinos = None, []
        self.guardar_en_curso()
        self.actualizar_mensaje()
        self.sucio = True
        self.tras_jugada()

    def girar(self):
        self.orientacion = "b" if self.orientacion == "w" else "w"
        self.sucio = True

    def clic_casilla(self, sq):
        elegidos = [m for m in self.destinos if m[1] == sq]
        if elegidos:
            if elegidos[0][2]:                  # coronación: hay que elegir pieza
                self.promocion = (elegidos[0][0], sq)
                self.estado = "promocion"
            else:
                self.jugar(elegidos[0])
        else:
            p = self.pos.tablero[sq]
            if p != "." and color_de(p) == self.pos.turno:
                self.seleccion = sq
                self.destinos = [m for m in self.legales if m[0] == sq]
            else:
                self.seleccion, self.destinos = None, []
        self.sucio = True

    def elegir_corona(self, letra):
        d, h = self.promocion
        self.promocion = None
        self.estado = "jugando"
        self.jugar((d, h, letra))

    def cancelar_corona(self):
        self.promocion = None
        self.estado = "jugando"
        self.seleccion, self.destinos = None, []
        self.sucio = True

    # ---------------------------------------------------------- ratón y teclado
    def casilla_en(self, x, y):
        c, f = (x - TX) // LADO, (y - TY) // LADO
        if not (0 <= c < 8 and 0 <= f < 8):
            return None
        if self.orientacion == "b":
            f, c = 7 - f, 7 - c
        return int(f * 8 + c)

    def pos_pantalla(self, sq):
        f, c = divmod(sq, 8)
        if self.orientacion == "b":
            f, c = 7 - f, 7 - c
        return TX + c * LADO, TY + f * LADO

    def item_en(self, x, y):
        res = None
        for i, it in enumerate(self.items):
            x0, y0, x1, y1 = it["caja"]
            if x0 <= x <= x1 and y0 <= y <= y1:
                res = i
        return res

    def al_mover(self, e):
        i = self.item_en(e.x, e.y)
        if i is not None and self.items[i]["activo"]:
            nuevo = i
        elif self.estado in ("jugando", "promocion", "revision"):
            nuevo = None
        else:
            return
        if nuevo != self.foco:
            self.foco = nuevo
            self.sucio = True

    def al_pulsar(self, e):
        if self.estado == "dialogo":
            self.avanzar_dialogo()
            return
        i = self.item_en(e.x, e.y)
        if i is not None and self.items[i]["activo"]:
            it = self.items[i]
            self.foco = i
            it["accion"](self.sentido(it, e.x) if it["selector"] else 1)
        elif self.estado == "promocion":
            self.cancelar_corona()
        elif self.estado == "revision":
            self.clic_revision(e.x, e.y)
        elif self.puede_anticipar():
            self.clic_anticipada(self.casilla_en(e.x, e.y))
        elif self.humano_juega():
            sq = self.casilla_en(e.x, e.y)
            if sq is None:
                self.seleccion, self.destinos = None, []
                self.sucio = True
            else:
                self.clic_casilla(sq)

    def al_tecla(self, e):
        k = e.keysym.lower()
        est = self.estado
        if k == "escape":
            self.atras()
        elif est == "dialogo":
            if k in ("return", "kp_enter", "space"):
                self.avanzar_dialogo()
        elif est == "revision":
            if k in ("left", "up"):
                self.mover_rev(-1)
            elif k in ("right", "down"):
                self.mover_rev(1)
            elif k in ("home", "end"):
                self.mover_rev(-10 ** 6 if k == "home" else 10 ** 6)
        elif est in ("menu", "rapida", "historia", "fin", "aspecto", "online_reglas", "online_espera"):
            if est == "menu" and k == "o" and red is not None:
                self.abrir_online()
            elif est == "menu" and k == "1":
                self.ir_a("rapida")
            elif est == "menu" and k == "3":
                self.ir_a("aspecto")
            elif est == "menu" and k == "2":
                self.ir_a("historia")
            elif est == "menu" and k == "c" and self.datos["en_curso"]:
                self.continuar()
            elif k in ("up", "down", "left", "right", "return", "kp_enter"):
                self.navegar(k)
        elif est == "jugando":
            if k == "u":
                self.deshacer()
            elif k == "f":
                self.girar()

    def atras(self):
        est = self.estado
        if est == "menu":
            self.cerrar()
        elif est in ("rapida", "historia", "aspecto"):
            self.ir_a("menu")
        elif est == "dialogo":
            self.fin_dialogo()
        elif est == "promocion":
            self.cancelar_corona()
        elif est == "revision":
            self.estado, self.foco, self.sucio = "fin", 0, True
        else:
            self.volver_menu()

    def navegar(self, k):
        n = len(self.items)
        if not n:
            return
        actual = self.items[self.foco] if self.foco is not None and self.foco < n else None
        if k in ("left", "right") and actual and actual["selector"] and actual["activo"]:
            actual["accion"](-1 if k == "left" else 1)
        elif k in ("return", "kp_enter"):
            if actual and actual["activo"]:
                actual["accion"](1)
        else:
            paso = -1 if k in ("up", "left") else 1
            i = self.foco or 0
            for _ in range(n):
                i = (i + paso) % n
                if self.items[i]["activo"]:
                    self.foco = i
                    break
            self.sucio = True

    def ajustar_foco(self):
        """En los menús, el botón marcado siempre tiene que ser uno que se pueda pulsar."""
        if self.estado in ("menu", "rapida", "historia", "fin", "aspecto", "online_reglas", "online_espera"):
            n = len(self.items)
            if self.foco is None or self.foco >= n or not self.items[self.foco]["activo"]:
                self.foco = next((i for i, it in enumerate(self.items) if it["activo"]), 0)

    # ---------------------------------------------------------- opciones de los menús
    def cambiar_modo(self, d):
        self.datos["modo"] = "dos" if self.datos["modo"] == "bot" else "bot"
        self.guardar()
        self.sucio = True

    def cambiar_color(self, d):
        self.datos["color"] = "b" if self.datos["color"] == "w" else "w"
        self.guardar()
        self.sucio = True

    def cambiar_nivel(self, d):
        n = self.datos["nivel"]
        for _ in range(len(NIVELES)):
            n = (n + d) % len(NIVELES)
            if n != NIVEL_MAESTRO or maestro_abierto(self.datos):
                break
        self.datos["nivel"] = n
        self.guardar()
        self.sucio = True

    def cambiar_dato(self, clave, n, d):
        """Pasa a la opción siguiente (o anterior) de un selector y lo guarda."""
        self.datos[clave] = (self.datos[clave] + d) % n
        self.guardar()
        self.sucio = True

    def cambiar_cap(self, d):
        h = self.datos["historia"]["superados"]
        for _ in range(len(HISTORIA)):
            self.cap = (self.cap + d) % len(HISTORIA)
            if HISTORIA[self.cap]["episodios"][0]["gi"] <= h:
                break
        self.sucio = True

    # ---------------------------------------------------------- botones
    def item(self, x0, y0, x1, y1, texto, accion, tam=15, selector=False, activo=True):
        """Un botón. accion(d): d vale -1 (a la izquierda), +1 (a la derecha) o +1 si se pulsa."""
        c = self.canvas
        marcado = self.foco == len(self.items) and activo
        c.create_rectangle(x0, y0, x1, y1, fill="#4a6b3a" if marcado else ("#3a5430" if activo else "#33332f"),
                           outline=ORO if marcado else ("#8fae7c" if activo else APAGADO), width=3)
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=texto, fill="white" if activo else "#8a8a84",
                      font=(FUENTE, tam, "bold"))
        self.items.append({"caja": (x0, y0, x1, y1), "accion": accion, "selector": selector, "activo": activo,
                           "flechas": self.flechas(x0, x1, texto, tam) if selector else None})

    def fuente(self, tam):
        if tam not in self.fuentes:
            self.fuentes[tam] = tkfont.Font(root=self.root, family=FUENTE, size=tam, weight="bold")
        return self.fuentes[tam]

    def flechas(self, x0, x1, texto, tam):
        """Dónde quedan dibujadas las flechas ◀ y ▶ de un selector (su x en la pantalla), o None."""
        if "◀" not in texto or "▶" not in texto:
            return None
        f = self.fuente(tam)
        ini = (x0 + x1) / 2 - f.measure(texto) / 2             # el texto va centrado en el botón
        return tuple(ini + f.measure(texto[:texto.index(s)]) + f.measure(s) / 2 for s in ("◀", "▶"))

    def sentido(self, it, x):
        """En un selector: -1 si el clic está más cerca de ◀ y +1 si está más cerca de ▶."""
        fl = it.get("flechas")
        mitad = (fl[0] + fl[1]) / 2 if fl else (it["caja"][0] + it["caja"][2]) / 2
        return -1 if x < mitad else 1

    def titulo(self, x, y, texto, color, tam):
        c = self.canvas
        c.create_text(x + 4, y + 4, text=texto, fill="#000000", font=(FUENTE, tam, "bold"))
        c.create_text(x, y, text=texto, fill=color, font=(FUENTE, tam, "bold"))

    # ---------------------------------------------------------- dibujo
    def dibujar(self):
        if not self.sucio:
            return
        self.sucio = False
        c = self.canvas
        c.delete("all")
        self.items = []
        est = self.estado
        if est == "menu":
            self.dibujar_menu()
        elif est == "rapida":
            self.dibujar_rapida()
        elif est == "historia":
            self.dibujar_historia()
        elif est == "aspecto":
            self.dibujar_aspecto()
        elif est == "dialogo":
            self.dibujar_dialogo()
        elif est == "online_reglas":
            self.dibujar_online_reglas()
        elif est == "online_espera":
            self.dibujar_online_espera()
        elif est == "revision":
            c.create_rectangle(0, 0, ANCHO, ALTO, fill=self.estilo_tablero()["fondo"], outline="")
            self.dibujar_revision()
        else:
            c.create_rectangle(0, 0, ANCHO, ALTO, fill=self.estilo_tablero()["fondo"], outline="")
            self.dibujar_tablero()
            self.dibujar_panel()
            if est == "promocion":
                self.dibujar_corona()
            elif est == "fin":
                self.dibujar_fin()
        self.ajustar_foco()

    def dibujar_escena(self, idx, oscurecer=False):
        """El sitio donde pasa la escena: club, sala de torneo, auditorio o sala de gala (más oscuro en los menús)."""
        c = self.canvas
        e = ESCENAS[idx]

        def t(color):
            return mezclar(color, "#000000", 0.5) if oscurecer else color
        suelo, franjas = 470, 20
        for i in range(franjas):
            c.create_rectangle(0, suelo * i / franjas, ANCHO, suelo * (i + 1) / franjas + 1,
                               fill=t(mezclar(e["pared_a"], e["pared_b"], i / (franjas - 1))), outline="")
        getattr(self, "escena_" + e["tipo"])(t, suelo)
        c.create_rectangle(0, suelo, ANCHO, ALTO, fill=t(e["suelo"]), outline="")
        for y in (suelo + 36, suelo + 90, suelo + 150):
            c.create_line(0, y, ANCHO, y, fill=t(mezclar(e["suelo"], "#000000", 0.3)))

    def mesa(self, t, x, ancho, suelo, lado_tablero, n=4):
        c = self.canvas
        y = suelo - 62
        c.create_rectangle(x + 8, y, x + 18, suelo, fill=t("#5a3a1a"), outline="")
        c.create_rectangle(x + ancho - 18, y, x + ancho - 8, suelo, fill=t("#5a3a1a"), outline="")
        c.create_rectangle(x, y - 10, x + ancho, y + 4, fill=t("#8a5a2a"), outline="")
        mini_tablero(c, x + (ancho - lado_tablero) / 2, y - 12 - lado_tablero, lado_tablero, n, t)

    def escena_club(self, t, suelo):
        c = self.canvas
        c.create_rectangle(90, 70, 290, 230, fill=t("#8ec9f2"), outline=t("#6b3f1d"), width=8)
        c.create_oval(190, 100, 250, 160, fill=t("#fff2a8"), outline="")
        c.create_line(190, 70, 190, 230, fill=t("#6b3f1d"), width=6)
        c.create_line(90, 150, 290, 150, fill=t("#6b3f1d"), width=6)
        c.create_rectangle(600, 150, 860, 164, fill=t("#7a4a24"), outline="")
        for x in (620, 700, 780):
            mini_tablero(c, x, 98, 50, 4, t)
        c.create_rectangle(600, 262, 860, 276, fill=t("#7a4a24"), outline="")
        for i, col in enumerate(("#c0392b", "#2f6fe4", "#2e9e5b", "#e8a83a", "#7b4fd1", "#c0392b", "#2f6fe4", "#2e9e5b")):
            c.create_rectangle(612 + i * 30, 212, 636 + i * 30, 262, fill=t(col), outline=t("#3a2410"))
        self.mesa(t, 392, 156, suelo, 56)

    def escena_torneo(self, t, suelo):
        c = self.canvas
        c.create_line(0, 22, ANCHO, 22, fill=t("#555555"), width=2)
        for i, col in enumerate(("#c0392b", "#2f6fe4", "#e8a83a", "#2e9e5b")):
            for x in range(30 + i * 60, ANCHO, 240):
                c.create_polygon(x, 22, x + 40, 22, x + 20, 52, fill=t(col), outline="")
        c.create_rectangle(330, 70, 610, 134, fill=t("#c0392b"), outline=t("#7a1f1a"), width=4)
        c.create_text(470, 102, text="TORNEO OFICIAL", fill=t("#ffffff"), font=(FUENTE, 20, "bold"))
        for x in (150, 790):
            c.create_line(x, 0, x, 60, fill=t("#444444"), width=2)
            c.create_polygon(x - 34, 84, x + 34, 84, x + 18, 58, x - 18, 58, fill=t("#e8e2a8"), outline="")
        for i in range(5):
            self.mesa(t, 40 + i * 190, 120, suelo, 46)

    def escena_auditorio(self, t, suelo):
        c = self.canvas
        c.create_polygon(470, 0, 250, suelo, 690, suelo, fill=t(mezclar(ESCENAS[2]["pared_b"], "#ffffff", 0.12)),
                         outline="")
        for x0, x1 in ((0, 130), (810, ANCHO)):
            c.create_rectangle(x0, 0, x1, suelo, fill=t("#8a1c2e"), outline="")
            for x in range(x0 + 14, x1, 26):
                c.create_line(x, 0, x, suelo, fill=t("#6a1422"), width=3)
        c.create_rectangle(300, 40, 640, 356, fill=t("#0c0c10"), outline=t("#666666"), width=6)
        mini_tablero(c, 350, 62, 240, 8, t)
        c.create_rectangle(0, 436, ANCHO, suelo, fill=t("#5a3a1a"), outline="")

    def escena_gala(self, t, suelo):
        c = self.canvas
        for x in range(45, ANCHO, 90):
            c.create_line(x, 0, x, suelo, fill=t("#c9a227"), width=3)
        for x in (30, 854):
            c.create_rectangle(x, 70, x + 56, suelo, fill=t("#d8d2c0"), outline=t("#8a8470"), width=3)
            c.create_rectangle(x - 8, 70, x + 64, 90, fill=t("#c9a227"), outline="")
        c.create_line(470, 0, 470, 72, fill=t("#c9a227"), width=3)
        c.create_polygon(390, 72, 550, 72, 505, 116, 435, 116, fill=t("#c9a227"), outline="")
        for x in (404, 437, 470, 503, 536):
            c.create_oval(x - 7, 58, x + 7, 74, fill=t("#fff2a8"), outline="")
        c.create_oval(380, 424, 560, 462, fill=t("#5a3a1a"), outline=t("#3a2410"), width=3)
        mini_tablero(c, 430, 364, 60, 4, t)

    # ---------------------------------------------------------- menús
    def dibujar_menu(self):
        c = self.canvas
        d = self.datos
        self.dibujar_escena(3, True)
        self.pieza(c, "N", 170, 190, 120)
        self.pieza(c, "n", 770, 190, 120)
        self.titulo(470, 150, "AJEDREZ", ORO, 56)
        c.create_text(470, 205, text="El juego de los reyes", fill="#e6e9f5", font=(FUENTE, 14))
        y = 250
        if d["en_curso"]:
            self.item(250, y, 690, y + 50, "CONTINUAR PARTIDA   (C)", lambda dd: self.continuar(), 16)
            y += 60
        self.item(250, y, 690, y + 54, "1   PARTIDA RÁPIDA", lambda dd: self.ir_a("rapida"), 18)
        self.item(250, y + 64, 690, y + 118, "2   HISTORIA", lambda dd: self.ir_a("historia"), 18)
        self.item(250, y + 128, 690, y + 174, "3   ASPECTO", lambda dd: self.ir_a("aspecto"), 16)
        self.item(250, y + 184, 690, y + 224, "Salir", lambda dd: self.cerrar(), 14)
        if red is not None:                                     # arriba a la derecha: jugar online
            self.item(770, 18, 925, 58, "Online  (O)", lambda dd: self.abrir_online(), 13)
        if self.aviso:
            c.create_text(470, 555, text=self.aviso, fill="#ffd9a0", font=(FUENTE, 12, "bold"))
        ganadas = sum(e["ganadas"] for e in d["vs_bot"].values())
        perdidas = sum(e["perdidas"] for e in d["vs_bot"].values())
        tablas = sum(e["tablas"] for e in d["vs_bot"].values())
        dj = d["dos_jugadores"]
        c.create_text(470, 585, fill="white", font=(FUENTE, 12, "bold"),
                      text=f"Hola, {self.usuario}  ·  Historia: {d['historia']['superados']} de {len(EPISODIOS)} episodios")
        c.create_text(470, 608, fill="#e6e9f5", font=(FUENTE, 11),
                      text=f"Rápida contra el bot: {ganadas} ganadas, {perdidas} perdidas, {tablas} tablas  ·  "
                           f"2 jugadores: {dj['partidas']} partidas")
        c.create_text(470, 640, fill="#d0d4e8", font=(FUENTE, 11),
                      text="Menús: flechas y Enter  ·  En la partida: clic en la pieza y en su destino  ·  U deshacer  ·  F girar")

    def dibujar_online_reglas(self):
        """(Anfitrión) Las reglas de la partida online: las decide él y el otro las recibe al empezar."""
        c, d = self.canvas, self.datos
        self.dibujar_escena(1, True)
        self.pieza(c, "K", 130, 330, 140)
        self.pieza(c, "k", 810, 330, 140)
        self.titulo(470, 52, "PARTIDA ONLINE", ORO, 34)
        c.create_rectangle(250, 86, 690, 116, fill=PANEL, outline=APAGADO, width=2)     # para que se lea bien
        c.create_text(470, 100, text=f"Tu rival: {self.con.rival}  ·  Tú decides las reglas", fill="#e6e9f5",
                      font=(FUENTE, 13, "bold"))
        x0, x1 = 250, 690
        color = "Blancas" if d["color"] == "w" else "Negras"
        self.item(x0, 140, x1, 180, f"Juegas con:  ◀  {color}  ▶", self.cambiar_color, 14, selector=True)
        n = len(TIEMPOS)
        self.item(x0, 190, x1, 230, f"Tu tiempo:  ◀  {nombre_tiempo(TIEMPOS[d['reloj_tu']])}  ▶",
                  lambda dd: self.cambiar_dato("reloj_tu", n, dd), 14, selector=True)
        self.item(x0, 240, x1, 280, f"Tiempo del rival:  ◀  {nombre_tiempo(TIEMPOS[d['reloj_rival']])}  ▶",
                  lambda dd: self.cambiar_dato("reloj_rival", n, dd), 14, selector=True)
        con_reloj = bool(d["reloj_tu"] or d["reloj_rival"])
        self.item(x0, 290, x1, 330, f"Incremento:  ◀  +{INCREMENTOS[d['reloj_inc']]} s por jugada  ▶" if con_reloj
                  else "Incremento: solo con reloj", lambda dd: self.cambiar_dato("reloj_inc", len(INCREMENTOS), dd),
                  14, selector=True, activo=con_reloj)
        self.item(x0, 350, x1, 404, "¡EMPEZAR!", lambda dd: self.empezar_online(), 18)
        self.item(x0, 414, x1, 454, "Cancelar", lambda dd: self.dejar_online(), 14)
        c.create_text(470, 485, text="Tu rival ve cómo quedan las reglas cuando le des a Empezar.",
                      fill="#c3c8de", font=(FUENTE, 11))
        c.create_text(470, 508, text="En la revancha se cambian los colores, pero cada uno conserva su tiempo.",
                      fill="#c3c8de", font=(FUENTE, 11))

    def dibujar_online_espera(self):
        """(Invitado) Esperando a que el anfitrión elija las reglas."""
        c = self.canvas
        self.dibujar_escena(1, True)
        self.pieza(c, "K", 130, 330, 140)
        self.pieza(c, "k", 810, 330, 140)
        self.titulo(470, 52, "PARTIDA ONLINE", ORO, 34)
        c.create_text(470, 190, text=f"Conectado con {self.con.rival}", fill="white", font=(FUENTE, 18, "bold"))
        puntos = "." * (1 + (self.frames // 20) % 3)
        c.create_text(470, 240, text="Está eligiendo las reglas de la partida" + puntos, fill="#e6e9f5",
                      font=(FUENTE, 14))
        self.item(250, 300, 690, 340, "Cancelar", lambda dd: self.dejar_online(), 14)

    def dibujar_rapida(self):
        c = self.canvas
        d = self.datos
        bot = d["modo"] == "bot"
        self.dibujar_escena(1, True)
        self.pieza(c, "K", 130, 330, 140)
        self.pieza(c, "q", 810, 330, 140)
        self.titulo(470, 52, "PARTIDA RÁPIDA", ORO, 34)
        x0, x1 = 250, 690
        color = "Blancas" if d["color"] == "w" else "Negras"
        self.item(x0, 92, x1, 132, f"Modo:  ◀  {MODOS[0 if bot else 1]}  ▶", self.cambiar_modo, 14, selector=True)
        self.item(x0, 140, x1, 180, f"Juegas con:  ◀  {color}  ▶" if bot else "Juegas con: blancas y negras",
                  self.cambiar_color, 14, selector=True, activo=bot)
        self.item(x0, 188, x1, 228, f"Dificultad:  ◀  {NIVELES[d['nivel']]}  ▶" if bot else "Dificultad: solo contra el bot",
                  self.cambiar_nivel, 14, selector=True, activo=bot)
        if bot:
            c.create_text(470, 245, text=DESCRIPCION_NIVEL[d["nivel"]], fill="#e6e9f5", font=(FUENTE, 11, "italic"))
        else:
            c.create_text(470, 245, text="Uno contra otro en el mismo ordenador", fill="#e6e9f5",
                          font=(FUENTE, 11, "italic"))
        # relojes: el tiempo de cada uno y el incremento
        n = len(TIEMPOS)
        txt_tu, txt_rival = ("Tu tiempo", "Tiempo del bot") if bot else ("Reloj de blancas", "Reloj de negras")
        self.item(x0, 262, x1, 302, f"{txt_tu}:  ◀  {nombre_tiempo(TIEMPOS[d['reloj_tu']])}  ▶",
                  lambda dd: self.cambiar_dato("reloj_tu", n, dd), 14, selector=True)
        self.item(x0, 310, x1, 350, f"{txt_rival}:  ◀  {nombre_tiempo(TIEMPOS[d['reloj_rival']])}  ▶",
                  lambda dd: self.cambiar_dato("reloj_rival", n, dd), 14, selector=True)
        con_reloj = d["reloj_tu"] or d["reloj_rival"]
        self.item(x0, 358, x1, 398, f"Incremento:  ◀  +{INCREMENTOS[d['reloj_inc']]} s por jugada  ▶" if con_reloj
                  else "Incremento: solo con reloj", lambda dd: self.cambiar_dato("reloj_inc", len(INCREMENTOS), dd),
                  14, selector=True, activo=bool(con_reloj))
        self.item(x0, 416, x1, 470, "¡A JUGAR!", lambda dd: self.empezar_rapida(), 18)
        self.item(x0, 480, x1, 520, "Volver", lambda dd: self.ir_a("menu"), 14)
        if bot and not maestro_abierto(d):
            c.create_text(470, 548, text="Acaba la Historia para desbloquear el nivel Maestro",
                          fill="#c3c8de", font=(FUENTE, 11))

    def dibujar_aspecto(self):
        """Elegir el estilo de las piezas y del tablero, con una vista de cómo queda."""
        c = self.canvas
        d = self.datos
        self.dibujar_escena(0, True)
        self.titulo(470, 56, "ASPECTO", ORO, 36)
        x0, x1 = 50, 440
        self.item(x0, 150, x1, 196, f"Piezas:  ◀  {ESTILOS_PIEZAS[d['piezas']]['nombre']}  ▶",
                  lambda dd: self.cambiar_dato("piezas", len(ESTILOS_PIEZAS), dd), 14, selector=True)
        self.item(x0, 208, x1, 254, f"Tablero:  ◀  {self.estilo_tablero()['nombre']}  ▶",
                  lambda dd: self.cambiar_dato("tablero", len(ESTILOS_TABLERO), dd), 14, selector=True)
        self.item(x0, 280, x1, 324, "Volver", lambda dd: self.ir_a("menu"), 14)
        c.create_rectangle(x0, 350, x1, 410, fill=PANEL, outline=APAGADO, width=2)
        c.create_text((x0 + x1) / 2, 380, text="Cambia con ◀ ▶ o con las flechas del teclado.\nSe guarda solo.",
                      fill=TEXTO, justify="center", font=(FUENTE, 11))
        # vista previa: una posición de ejemplo, con la última jugada marcada
        pos = Posicion()
        for jug in ("e2e4", "e7e5", "g1f3"):
            pos = aplicar(pos, leer_mov(jug))
        e, lado, bx, by = self.estilo_tablero(), 40, 540, 150
        c.create_rectangle(bx - 34, by - 34, bx + 8 * lado + 34, by + 8 * lado + 34, fill=e["fondo"], outline=ORO,
                           width=3)
        self.dibujar_mesa(bx, by, 8 * lado, 16, e)
        for sq in range(64):
            f, col = divmod(sq, 8)
            claro = (f + col) % 2 == 0
            color = e["ult"][0 if claro else 1] if sq in (62, 45) else (e["luz"] if claro else e["osc"])
            c.create_rectangle(bx + col * lado, by + f * lado, bx + (col + 1) * lado, by + (f + 1) * lado,
                               fill=color, outline="")
            if pos.tablero[sq] != ".":
                self.pieza(c, pos.tablero[sq], bx + col * lado + lado / 2, by + f * lado + lado / 2, lado * 0.92)

    def dibujar_historia(self):
        c = self.canvas
        d = self.datos
        h = d["historia"]["superados"]
        cap = HISTORIA[self.cap]
        eps = cap["episodios"]
        vista = eps[self.foco - 1] if self.foco is not None and 1 <= self.foco <= len(eps) \
            else next((e for e in eps if e["gi"] >= h), eps[-1])
        self.dibujar_escena(cap["escena"], True)
        self.titulo(470, 56, "HISTORIA", ORO, 36)
        x0, x1 = 240, 700
        self.item(x0, 100, x1, 146, f"Capítulo {self.cap + 1}:  ◀  {cap['nombre']}  ▶", self.cambiar_cap, 14, selector=True)
        for k, ep in enumerate(eps):
            marca = "(superado)" if ep["gi"] < h else ("(¡nuevo!)" if ep["gi"] == h else "(bloqueado)")
            self.item(x0, 158 + k * 58, x1, 208 + k * 58, f"{ep['num']}. {ep['titulo']}   {marca}",
                      lambda dd, gi=ep["gi"]: self.empezar_episodio(gi), 13, activo=ep["gi"] <= h)
        y = 158 + len(eps) * 58
        self.item(x0, y, x1, y + 46, "Volver", lambda dd: self.ir_a("menu"), 14)
        puntos = max(1, min(5, round(vista["dif"] * 5 + 0.3)))
        c.create_rectangle(x0, y + 58, x1, y + 90, fill=PANEL, outline=APAGADO, width=2)
        c.create_text(470, y + 74, text=f"Rival: {vista['rival']}  (Elo {vista['elo']})   ·   Dificultad: "
                                        + "●" * puntos + "○" * (5 - puntos), fill="#e6e9f5", font=(FUENTE, 11, "bold"))
        dibujar_persona(c, 120, 450, 150, aspecto_tu(self.cap))
        dibujar_persona(c, 820, 450, 150, vista["aspecto"])
        c.create_text(120, 474, text=self.usuario[:14], fill="white", font=(FUENTE, 16, "bold"))
        c.create_text(120, 500, text=f"Elo {vista['elo_t']}  ·  " + ("blancas" if vista["color"] == "w" else "negras"),
                      fill="#e6e9f5", font=(FUENTE, 11))
        c.create_text(820, 474, text=vista["rival"], fill="white", font=(FUENTE, 16, "bold"))
        c.create_text(820, 520, text=vista["desc"], width=200, justify="center", fill="#e6e9f5",
                      font=(FUENTE, 11, "italic"))

    # ---------------------------------------------------------- diálogos de la historia
    def abrir_dialogo(self, ep, lineas, al_final):
        self.dialogo = {"ep": ep, "lineas": lineas, "i": 0, "fin": al_final}
        self.estado = "dialogo"
        self.items = []
        self.sucio = True

    def avanzar_dialogo(self):
        d = self.dialogo
        d["i"] += 1
        if d["i"] >= len(d["lineas"]):
            self.fin_dialogo()
        else:
            self.sucio = True

    def fin_dialogo(self):
        fin = self.dialogo["fin"]
        self.dialogo = None
        fin()

    def dibujar_dialogo(self):
        c = self.canvas
        d = self.dialogo
        ep = d["ep"]
        quien, texto = d["lineas"][d["i"]]
        self.dibujar_escena(HISTORIA[ep["cap"]]["escena"])
        for x, a, soy in ((230, aspecto_tu(ep["cap"]), "t"), (710, ep["aspecto"], "r")):
            c.create_oval(x - 110, 484, x + 110, 516, fill="#000000", stipple="gray50", outline="")
            dibujar_persona(c, x, 500, 280 if quien in (soy, "n") else 250, a)
        c.create_rectangle(30, 548, 910, 660, fill=PANEL, outline=ORO, width=3)
        if quien == "n":
            c.create_text(470, 604, text=texto, width=840, justify="center", fill="#e6e9f5", font=(FUENTE, 15, "italic"))
        else:
            nombre = self.usuario[:14] if quien == "t" else ep["rival"]
            x = 230 if quien == "t" else 710
            c.create_rectangle(x - 90, 170, x + 90, 202, fill=PANEL, outline=ORO, width=3)
            c.create_text(x, 186, text=nombre.upper(), fill="white", font=(FUENTE, 12, "bold"))
            c.create_text(50, 572, text=nombre, anchor="w", fill=ORO, font=(FUENTE, 14, "bold"))
            c.create_text(50, 606, text=texto, anchor="w", width=840, fill="white", font=(FUENTE, 15))
        c.create_text(895, 646, text="Enter o clic: seguir  ·  Esc: saltar", anchor="e", fill=TEXTO_SUAVE,
                      font=(FUENTE, 9))

    # ---------------------------------------------------------- la partida
    def dibujar_tablero(self, pos=None, ultima=None, flecha=None):
        """Dibuja el tablero. En la revisión se le da la posición a enseñar, la última jugada y una flecha."""
        c = self.canvas
        revision = pos is not None
        p = pos if revision else self.pos
        ultima = ultima if revision else self.ultima
        anim = None if revision else self.anim
        t = p.tablero
        e = self.estilo_tablero()
        self.dibujar_mesa(TX, TY, 8 * LADO, 24, e)
        rey_jaque = t.index("K" if p.turno == "w" else "k") if en_jaque(p) else None
        preparadas = set() if revision else {sq for jug in self.premovs for sq in jug}
        if preparadas:
            t = self.tablero_previsto()[0]                    # las piezas se ven donde quedarán
            if rey_jaque is not None and t[rey_jaque] not in "Kk":
                rey_jaque = None
        destinos = set() if revision else {m[1] for m in self.destinos}
        for sq in range(64):
            x, y = self.pos_pantalla(sq)
            f, col = divmod(sq, 8)
            claro = (f + col) % 2 == 0
            color = e["luz"] if claro else e["osc"]
            if ultima and sq in ultima:
                color = e["ult"][0 if claro else 1]
            if sq in preparadas:
                color = mezclar(e["luz"] if claro else e["osc"], "#d8453a", 0.5)
            if not revision and sq == self.seleccion:
                color = e["sel"][0 if claro else 1]
            c.create_rectangle(x, y, x + LADO, y + LADO, fill=color, outline="")
            if sq == rey_jaque:
                c.create_oval(x + 3, y + 3, x + LADO - 3, y + LADO - 3, fill=JAQUE, outline="")
            if sq in destinos and t[sq] != ".":
                c.create_oval(x + 3, y + 3, x + LADO - 3, y + LADO - 3, outline=PUNTO, width=5)
        blancas_abajo = self.orientacion == "w"
        for i in range(8):                                    # letras y números del borde
            c.create_text(TX + i * LADO + LADO / 2, TY + 8 * LADO + 12,
                          text="abcdefgh"[i if blancas_abajo else 7 - i], fill=mezclar(e["marco"], "#ffffff", 0.7),
                          font=(FUENTE, 11, "bold"))
            c.create_text(TX - 13, TY + i * LADO + LADO / 2, text=str(8 - i if blancas_abajo else i + 1),
                          fill=mezclar(e["marco"], "#ffffff", 0.7), font=(FUENTE, 11, "bold"))
        oculta = anim["hasta"] if anim else None
        for sq in range(64):
            if t[sq] != "." and sq != oculta:
                x, y = self.pos_pantalla(sq)
                self.pieza(c, t[sq], x + LADO / 2, y + LADO / 2, LADO * 0.92)
        for sq in destinos:
            if t[sq] == ".":
                x, y = self.pos_pantalla(sq)
                c.create_oval(x + 25, y + 25, x + LADO - 25, y + LADO - 25, fill=PUNTO, outline="")
        if anim:
            a = anim
            k = min(1.0, a["t"] / DURACION_ANIM)
            k = k * k * (3 - 2 * k)
            x0, y0 = self.pos_pantalla(a["desde"])
            x1, y1 = self.pos_pantalla(a["hasta"])
            self.pieza(c, a["pieza"], x0 + (x1 - x0) * k + LADO / 2, y0 + (y1 - y0) * k + LADO / 2, LADO * 0.92)
        if flecha:                                            # la jugada que era mejor
            x0, y0 = self.pos_pantalla(flecha[0])
            x1, y1 = self.pos_pantalla(flecha[1])
            c.create_line(x0 + LADO / 2, y0 + LADO / 2, x1 + LADO / 2, y1 + LADO / 2, fill="#2e9e5b", width=9,
                          arrow=tk.LAST, arrowshape=(18, 22, 9), capstyle="round")

    def dibujar_mesa(self, x, y, lado, borde, e):
        """El marco de madera (o del material del estilo) alrededor del tablero, con vetas."""
        c = self.canvas
        m = e["marco"]
        c.create_rectangle(x - borde, y - borde, x + lado + borde, y + lado + borde, fill=m,
                           outline=mezclar(m, "#000000", 0.45), width=3)
        veta = mezclar(m, "#ffffff", 0.12)
        for k in (0.3, 0.65):                               # vetas a lo largo de cada lado del marco
            d = borde * k
            c.create_line(x - borde + 4, y - d, x + lado + borde - 4, y - d, fill=veta)
            c.create_line(x - borde + 4, y + lado + d, x + lado + borde - 4, y + lado + d, fill=veta)
            c.create_line(x - d, y - borde + 4, x - d, y + lado + borde - 4, fill=veta)
            c.create_line(x + lado + d, y - borde + 4, x + lado + d, y + lado + borde - 4, fill=veta)
        c.create_rectangle(x - 3, y - 3, x + lado + 3, y + lado + 3, outline=mezclar(m, "#000000", 0.35), width=3)

    def dibujar_panel(self):
        c = self.canvas
        x0, x1 = 650, 910
        arriba = "b" if self.orientacion == "w" else "w"
        abajo = "w" if arriba == "b" else "b"
        self.caja_jugador(arriba, 60, 135)
        self.caja_jugador(abajo, 450, 525)
        fin = self.estado == "fin"
        # estado (al acabar la partida, aquí sale el resultado y el tablero se queda libre)
        y1 = 225 if fin else 205
        c.create_rectangle(x0, 145, x1, y1, fill=PANEL, outline=ORO if fin else APAGADO, width=3 if fin else 2)
        texto = self.mensaje
        if self.pensando:
            texto += "." * (1 + (self.frames // 15) % 3)
        if fin:
            texto = self.texto_fin
        c.create_text((x0 + x1) / 2, (145 + y1) / 2, text=texto, fill=ORO if (fin or "Jaque" in texto) else TEXTO,
                      width=236, justify="center", font=(FUENTE, 13 if len(texto) < 36 else 11, "bold"))
        # lista de jugadas
        c.create_rectangle(x0, 235 if fin else 215, x1, 315 if fin else 440, fill=PANEL, outline=APAGADO, width=2)
        titulo = "Jugadas"
        if self.modo == "historia":
            ep = EPISODIOS[self.gi]
            titulo = f"Capítulo {ep['cap'] + 1} · {ep['titulo']}"
        base_y = 250 if fin else 230
        c.create_text(x0 + 12, base_y, text=titulo, anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10, "bold"))
        pares = [(i // 2 + 1, self.jugadas[i], self.jugadas[i + 1] if i + 1 < len(self.jugadas) else "")
                 for i in range(0, len(self.jugadas), 2)][-(2 if fin else 9):]
        for k, (n, b, nn) in enumerate(pares):
            y = base_y + 24 + k * 20
            c.create_text(x0 + 12, y, text=f"{n}.", anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 11))
            c.create_text(x0 + 50, y, text=b, anchor="w", fill=TEXTO, font=(FUENTE, 11, "bold"))
            c.create_text(x0 + 150, y, text=nn, anchor="w", fill=TEXTO, font=(FUENTE, 11, "bold"))
        # botones y ayuda
        juego = self.estado == "jugando"
        txt = f"Deshacer ({self.deshacer_restantes})" if self.modo == "historia" else "Deshacer"
        hay = juego and not self.online and (self.modo != "historia" or self.deshacer_restantes > 0)
        self.item(x0, 540, x0 + 104, 580, txt, lambda dd: self.deshacer(), 10, activo=hay)
        self.item(x0 + 111, 540, x0 + 181, 580, "Girar", lambda dd: self.girar(), 10, activo=juego)
        self.item(x0 + 188, 540, x1, 580, "Salir" if self.online else "Menú",
                  lambda dd: self.volver_menu(), 10, activo=juego)
        ayuda = "F: girar  ·  Esc: abandonar y salir" if self.online else "U: deshacer  ·  F: girar  ·  Esc: menú"
        c.create_text((x0 + x1) / 2, 600, text=ayuda, fill=TEXTO_SUAVE, font=(FUENTE, 10))
        n = len(self.premovs)
        if n or self.puede_anticipar():
            txt = (f"{n} preparada{'s' if n > 1 else ''}  ·  clic derecho: quitar" if n
                   else "Mientras piensa, prepara tus jugadas")
            c.create_text((x0 + x1) / 2, 620, text=txt, fill="#e59a90" if n else TEXTO_SUAVE,
                          font=(FUENTE, 10, "bold" if n else "normal"))

    def caja_jugador(self, color, y0, y1):
        c = self.canvas
        x0, x1 = 650, 910
        activo = self.pos.turno == color and self.estado not in ("fin", "dialogo")
        c.create_rectangle(x0, y0, x1, y1, fill=PANEL, outline=ORO if activo else APAGADO,
                           width=4 if activo else 2)
        c.create_oval(x0 + 12, y0 + 10, x0 + 32, y0 + 30, fill="#fbfaf3" if color == "w" else "#2b2926",
                      outline="#cccccc")
        if self.online:
            nombre = self.usuario[:14] if color == self.color_humano else self.con.rival[:14]
        elif self.vs_bot():
            nombre = self.usuario[:14] if color == self.color_humano else self.nombre_bot()
        else:
            nombre = "Blancas" if color == "w" else "Negras"
        r = self.reloj[color]
        c.create_text(x0 + 44, y0 + 20, text=nombre, anchor="w", fill=TEXTO,
                      font=(FUENTE, 14 if r is None else 12, "bold"))
        if r is not None:
            corre = self.pos.turno == color and self.estado in ("jugando", "promocion")
            fondo = ("#e8584f" if r < 20 else "#f2efe8") if corre else "#1c1b19"
            letra = "#111111" if corre else (JAQUE if r <= 0 else TEXTO)
            c.create_rectangle(x1 - 92, y0 + 6, x1 - 8, y0 + 36, fill=fondo, outline=ORO if corre else APAGADO, width=2)
            c.create_text(x1 - 50, y0 + 21, text=texto_reloj(r), fill=letra, font=(FUENTE, 15, "bold"))
        if self.modo == "historia":                                 # la puntuación Elo de cada uno
            ep = EPISODIOS[self.gi]
            c.create_text(x1 - 12, y0 + 20, text=f"Elo {ep['elo_t'] if color == self.color_humano else ep['elo']}",
                          anchor="e", fill=TEXTO_SUAVE, font=(FUENTE, 11))
        comidas = perdidas(self.pos.tablero, color == "b")          # lo que este jugador se ha comido
        for i, tipo in enumerate(comidas[:15]):
            pieza = tipo.lower() if color == "w" else tipo
            self.pieza(c, pieza, x0 + 18 + i * 16, y0 + 54, 28)

    def dibujar_corona(self):
        c = self.canvas
        blancas = self.pos.turno == "w"
        c.create_rectangle(TX, TY, TX + 8 * LADO, TY + 8 * LADO, fill="black", stipple="gray50", outline="")
        x0, y0 = TX + 2 * LADO - 10, TY + 3 * LADO + 12
        c.create_rectangle(x0, y0, x0 + 4 * LADO + 20, y0 + LADO + 40, fill=PANEL, outline=ORO, width=4)
        c.create_text(x0 + 2 * LADO + 10, y0 + 18, text="¿En qué pieza quieres coronar?", fill=TEXTO,
                      font=(FUENTE, 13, "bold"))
        for i, letra in enumerate("qrbn"):
            bx, by = x0 + 10 + i * LADO, y0 + 34
            self.item(bx, by, bx + LADO - 2, by + LADO - 2, "", lambda dd, l=letra: self.elegir_corona(l))
            self.pieza(c, letra.upper() if blancas else letra, bx + LADO / 2 - 1, by + LADO / 2 - 1, LADO * 0.9)

    def dibujar_fin(self):
        """Los botones del final de la partida, en el panel de la derecha para no tapar el tablero."""
        for k, (texto, accion) in enumerate(self.botones_fin):
            self.item(650, 325 + k * 43, 910, 363 + k * 43, texto, lambda dd, f=accion: f(), 13)

    # ---------------------------------------------------------- revisión de la partida
    def nombre_de(self, color):
        if self.online:
            return self.usuario[:14] if color == self.color_humano else self.con.rival[:14]
        if self.vs_bot():
            return self.usuario[:14] if color == self.color_humano else self.nombre_bot()
        return "Blancas" if color == "w" else "Negras"

    def con_revision(self, botones):
        """Añade el botón de revisar la partida a los del final (si se ha jugado alguna jugada)."""
        botones = list(botones)
        if self.movs:
            botones.insert(1 if len(botones) > 1 else 0, ("Revisar partida", self.abrir_revision))
        return botones

    def lanzar_analisis(self):
        """Al acabar la partida: recoger lo que el analista ya tiene y pedirle lo que falte."""
        self.cancelar_analisis()
        self.pos_an, self.movs_an, self.textos_an = self.historial + [self.pos], list(self.movs), list(self.jugadas)
        self.analisis, self.analizando, self.res_analisis = None, True, None
        self.progreso = [0, len(self.pos_an)]
        if self.analista.pool is None:
            self.analizar_aqui()
            return
        jugadas = self.movs_an + [None]                          # la posición final, sin jugada
        self.claves_an = [self.analista.pedir(p, m) for p, m in zip(self.pos_an, jugadas)]
        falta = self.analista.pendientes()                      # se decide una vez: cuánto pensar en lo que falta
        self.tiempo_fin = max(0.15, min(ANALISIS_TIEMPO, ANALISIS_ESPERA * self.analista.n / max(1, falta)))
        self.recoger_analisis()

    def recoger_analisis(self):
        """Mira qué posiciones ya están analizadas; cuando estén todas, monta la revisión."""
        datos = [self.analista.resultado(k) for k in self.claves_an]
        if "error" in datos:                                    # un ayudante ha fallado: se hace aquí
            self.analista.cerrar()
            self.claves_an = []
            self.analizar_aqui()
            return
        hechas = sum(1 for d in datos if d is not None)
        if hechas != self.progreso[0]:
            self.progreso[0] = hechas
            self.sucio = self.sucio or self.estado == "revision"
        if hechas == len(datos):
            try:
                self.analisis = montar_analisis(self.pos_an, self.movs_an, datos)
            except Exception:
                self.analisis = {"error": True}
            self.analizando, self.claves_an, self.sucio = False, [], True

    def analizar_aqui(self):
        """Como antes: todo el análisis en un hilo de este programa (si no se pueden usar otros procesos)."""
        evento = self.ev_analisis = threading.Event()
        pos_an, movs_an, progreso = self.pos_an, self.movs_an, self.progreso

        def tarea():
            try:
                res = analizar_partida(pos_an, movs_an, evento, progreso)
            except Exception:
                res = {"error": True}
            if res is not None:
                self.res_analisis = (evento, res)
        threading.Thread(target=tarea, daemon=True).start()

    def cancelar_analisis(self):
        if self.ev_analisis is not None:
            self.ev_analisis.set()
        self.analizando = False
        self.analisis = None
        self.res_analisis = None
        self.claves_an = []

    def abrir_revision(self):
        self.estado, self.rev_i, self.foco, self.sucio = "revision", 0, None, True

    def mover_rev(self, d):
        if self.analisis and not self.analisis.get("error"):
            self.rev_i = max(0, min(len(self.movs_an), self.rev_i + d))
            self.sucio = True

    def clic_revision(self, x, y):
        for x0, y0, x1, y1, k in self.zonas:
            if x0 <= x <= x1 and y0 <= y <= y1:
                self.rev_i, self.sucio = k, True
                return

    def dibujar_revision(self):
        c = self.canvas
        res, movs = self.analisis, self.movs_an
        listo = bool(res) and not res.get("error")
        k = self.rev_i if listo else len(movs)
        flecha = None
        if listo and k:
            j = res["jugadas"][k - 1]
            if j["cat"] in MALAS and j["mejor"] and j["mejor"] != movs[k - 1]:      # solo si fue imprecisión o peor
                flecha = j["mejor"][:2]
        self.dibujar_tablero(self.pos_an[k], movs[k - 1][:2] if k else None, flecha)
        self.zonas = []
        if listo:
            self.barra_eval(res["evals"][k])
        self.panel_revision(k, listo)

    def barra_eval(self, cp):
        """La barra de la izquierda: cuánto va ganando cada bando (blanco arriba o abajo según el tablero)."""
        c = self.canvas
        x0, x1, y0, y1 = 10, 24, TY, TY + 8 * LADO
        blancas = (y1 - y0) * puntos_victoria(cp) / 100
        c.create_rectangle(x0, y0, x1, y1, fill="#222222", outline=APAGADO)
        if self.orientacion == "w":
            c.create_rectangle(x0, y1 - blancas, x1, y1, fill="#f2efe8", outline="")
        else:
            c.create_rectangle(x0, y0, x1, y0 + blancas, fill="#f2efe8", outline="")

    def panel_revision(self, k, listo):
        c = self.canvas
        res, movs = self.analisis, self.movs_an
        x0, x1 = 650, 910
        c.create_rectangle(x0, 60, x1, 110, fill=PANEL, outline=APAGADO, width=2)
        c.create_rectangle(x0, 118, x1, 284, fill=PANEL, outline=APAGADO, width=2)
        if not listo:
            error = bool(res) and res.get("error")
            c.create_text((x0 + x1) / 2, 85, text="Revisión de la partida", fill=TEXTO, font=(FUENTE, 14, "bold"))
            if error:
                c.create_text((x0 + x1) / 2, 200, text="No he podido analizar esta partida.", fill=TEXTO, width=230,
                              font=(FUENTE, 12, "bold"))
            else:
                hecho, total = self.progreso
                c.create_text((x0 + x1) / 2, 160, text="Analizando la partida...", fill=TEXTO, font=(FUENTE, 13, "bold"))
                c.create_rectangle(x0 + 20, 180, x1 - 20, 198, fill="#0c0d14", outline=APAGADO)
                c.create_rectangle(x0 + 22, 182, x0 + 22 + (x1 - x0 - 44) * hecho / max(1, total), 196,
                                   fill=ORO, outline="")
                c.create_text((x0 + x1) / 2, 216, text=f"{hecho} de {total} posiciones", fill=TEXTO_SUAVE,
                              font=(FUENTE, 10))
        else:
            jugadas = res["jugadas"]
            for i, col in enumerate(("w", "b")):                                    # precisión de cada jugador
                propias = [j for j in jugadas if j["color"] == col]
                acc = f"{sum(j['precision'] for j in propias) / len(propias):.0f}%" if propias else "-"
                y = 78 + i * 24
                c.create_oval(x0 + 12, y - 8, x0 + 28, y + 8, fill="#fbfaf3" if col == "w" else "#2b2926",
                              outline="#cccccc")
                c.create_text(x0 + 36, y, text=self.nombre_de(col), anchor="w", fill=TEXTO, font=(FUENTE, 12, "bold"))
                c.create_text(x1 - 12, y, text=f"Precisión {acc}", anchor="e", fill=ORO, font=(FUENTE, 11, "bold"))
            for i, col in enumerate(("#fbfaf3", "#2b2926")):                        # cuántas de cada tipo
                c.create_oval(x1 - 78 + i * 40, 122, x1 - 62 + i * 40, 138, fill=col, outline="#cccccc")
            for cat, (nombre, color, _, _) in enumerate(CATEGORIAS):
                y = 148 + cat * 14
                dibujar_marca(c, x0 + 18, y, cat, 7)
                c.create_text(x0 + 34, y, text=nombre, anchor="w", fill=TEXTO, font=(FUENTE, 10))
                for i, col in enumerate(("w", "b")):
                    n = sum(1 for j in jugadas if j["cat"] == cat and j["color"] == col)
                    c.create_text(x1 - 70 + i * 40, y, text=str(n), fill=TEXTO if n else APAGADO, font=(FUENTE, 11, "bold"))
        # lista de jugadas
        c.create_rectangle(x0, 292, x1, 512, fill=PANEL, outline=APAGADO, width=2)
        c.create_text(x0 + 12, 305, text="Jugadas  (usa ← → del teclado)", anchor="w", fill=TEXTO_SUAVE,
                      font=(FUENTE, 10, "bold"))
        if listo:
            pares = (len(movs) + 1) // 2
            elegido = (k - 1) // 2 if k else 0
            primera = max(0, min(elegido - FILAS_REV // 2, pares - FILAS_REV))
            for r in range(primera, min(pares, primera + FILAS_REV)):
                y = 325 + (r - primera) * 19
                c.create_text(x0 + 10, y, text=f"{r + 1}.", anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10))
                for lado, (xc, ancho) in enumerate(((x0 + 34, 108), (x0 + 146, 106))):
                    ply = 2 * r + 1 + lado                                          # jugada número 'ply'
                    if ply > len(movs):
                        break
                    if ply == k:
                        c.create_rectangle(xc, y - 9, xc + ancho, y + 9, fill="#4a6b3a", outline=ORO)
                    dibujar_marca(c, xc + 10, y, res["jugadas"][ply - 1]["cat"], 7)
                    c.create_text(xc + 22, y, text=self.textos_an[ply - 1], anchor="w", fill=TEXTO,
                                  font=(FUENTE, 10, "bold"))
                    self.zonas.append((xc, y - 9, xc + ancho, y + 9, ply))
        # el comentario de la jugada que se está viendo
        c.create_rectangle(x0, 518, x1, 590, fill=PANEL, outline=ORO if listo else APAGADO, width=2)
        if listo:
            self.comentario_jugada(k, x0, x1)
        self.item(x0, 596, x0 + 72, 632, "◀", lambda dd: self.mover_rev(-1), 14, activo=listo)
        self.item(x0 + 78, 596, x0 + 150, 632, "▶", lambda dd: self.mover_rev(1), 14, activo=listo)
        self.item(x0 + 158, 596, x1, 632, "Volver", lambda dd: self.atras(), 13)

    def comentario_jugada(self, k, x0, x1):
        c = self.canvas
        res = self.analisis
        if k == 0:
            c.create_text((x0 + x1) / 2, 554, text="Posición de salida. Pulsa ▶ para ver la primera jugada.",
                          fill=TEXTO, width=230, justify="center", font=(FUENTE, 10, "bold"))
            return
        j = res["jugadas"][k - 1]
        nombre, color, _, _ = CATEGORIAS[j["cat"]]
        crudo = res["evals"][k]
        mate = texto_mate(crudo)
        if mate:
            ev = mate if mate == "jaque mate" else f"{mate} ({'blancas' if crudo > 0 else 'negras'})"
        else:
            ev = f"{max(-10, min(10, crudo / 100)):+.1f}".replace(".", ",")
        c.create_text(x0 + 10, 531, text=f"{(k + 1) // 2}. {self.textos_an[k - 1]}  ·  {nombre}", anchor="w",
                      fill=color, font=(FUENTE, 11, "bold"))
        texto = j["texto"] + ("" if j["cat"] == CAT_LIBRO else f"  (eval {ev})")
        c.create_text(x0 + 10, 543, text=texto, anchor="nw", width=x1 - x0 - 20, fill=TEXTO, font=(FUENTE, 10))

# ============================================================== PRINCIPAL
def main():
    juego = Juego(leer_usuario())
    juego.root.mainloop()


if __name__ == "__main__":
    main()