#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MAZMORRAS  -  "El Rey Ceniza"
=============================================================================
Aventura de mazmorras vista desde arriba, hecha solo con Tkinter (todo se
dibuja con formas en el Canvas: no hay imágenes ni pygame).

HISTORIA (todo inventado para este juego)
  * Tiro      -> el héroe (tú).
  * Luma      -> la sabia guardiana de la Llama Viva. Está prisionera.
  * Vortak    -> "el Rey Ceniza", el villano final.
  * Pico      -> el mercader de la aldea.
  * Raigón    -> el Árbol Hueco, jefe de la primera mazmorra.

CÓMO SE EJECUTA
    python3 Mazmorras.py                      (juegas como "invitado")
    python3 Mazmorras.py --usuario NOMBRE     (el lanzador pasa tu nombre)

CONTROLES
    WASD o flechas ... moverse            J o ESPACIO ... espada / hablar
    K ................ usar el objeto     Q / E .......... cambiar de objeto
    M o ESC .......... pausa              ESC ............ volver atrás

ORGANIZACIÓN DEL CÓDIGO (de arriba a abajo)
    1. Constantes y colores
    2. Datos: mapas de las salas y de las mazmorras
    3. Pequeñas utilidades
    4. La clase Juego (guardado, lógica, dibujo)
    5. El arranque del programa
=============================================================================
"""

import json
import math
import os
import random
import re
import sys
import time
import tkinter as tk

# ============================================================================
# 1. CONSTANTES
# ============================================================================
T = 32                      # tamaño de una casilla en píxeles
COLS, FILAS = 15, 11        # una sala mide 15 x 11 casillas
HUD_H = 44                  # altura de la barra superior (corazones, etc.)
ANCHO = COLS * T            # 480 px (tamaño lógico del juego)
ALTO = FILAS * T + HUD_H    # 396 px
ZOOM = 1.25                 # ampliación de la ventana (1.0 = pequeña, 1.5 = grande)
VENT_W, VENT_H = int(ANCHO * ZOOM), int(ALTO * ZOOM)
PASO = 1 / 60               # la lógica del juego avanza 60 veces por segundo
VEL_HEROE = 2.1             # píxeles que avanza el héroe por paso
FUENTE = "Helvetica"

# Las puertas siempre están en el centro de cada borde de la sala:
POS_PUERTA = {'N': (7, 0), 'S': (7, 10), 'W': (0, 5), 'E': (14, 5)}
TILE_A_PUERTA = {v: k for k, v in POS_PUERTA.items()}
VEC = {'N': (0, -1), 'S': (0, 1), 'W': (-1, 0), 'E': (1, 0)}
OPUESTA = {'N': 'S', 'S': 'N', 'W': 'E', 'E': 'W'}

# Teclas de movimiento -> dirección
TECLAS_MOV = {'w': 'N', 'up': 'N', 's': 'S', 'down': 'S',
              'a': 'W', 'left': 'W', 'd': 'E', 'right': 'E'}

# Colores de cada tema (aldea, bosque, fuego, hielo)
TEMAS = {
    'aldea':  dict(suelo='#6f9449', suelo2='#678c42', pared='#8a6a45', pared2='#6d5234',
                   borde='#3b2a18', acento='#e8d28a', portal='#9be36b'),
    'bosque': dict(suelo='#2f5436', suelo2='#2a4c31', pared='#1d3d25', pared2='#16311d',
                   borde='#0b1d10', acento='#7fd35a', portal='#58d66b'),
    'fuego':  dict(suelo='#5a2a22', suelo2='#512320', pared='#3a1612', pared2='#2d100d',
                   borde='#150605', acento='#ff9a3c', portal='#ff7a2c'),
    'hielo':  dict(suelo='#8fb6c8', suelo2='#86adc0', pared='#4d7a94', pared2='#3d667e',
                   borde='#1c3342', acento='#e6f7ff', portal='#7fe7ff'),
}

TEMAS['casa'] = dict(suelo='#8a6a48', suelo2='#806242', pared='#5a3e28', pared2='#4a3220',
                     borde='#22160c', acento='#a88058', portal='#f0c060')
TEMAS['arena'] = dict(suelo='#c8a870', suelo2='#bea064', pared='#6a5a48', pared2='#5a4a38',
                      borde='#2a2018', acento='#a8885a', portal='#f0c060')
TEMAS['pruebas'] = dict(suelo='#4a4560', suelo2='#433e58', pared='#2a2638', pared2='#221f2e',
                        borde='#0e0c14', acento='#c8a0ff', portal='#e0c0ff')
TEMAS['castillo'] = dict(suelo='#3a3036', suelo2='#342a30', pared='#1e1a22', pared2='#16121a',
                         borde='#060408', acento='#ff6a2a', portal='#ff4a2a')
TEMAS['campamento'] = dict(suelo='#6a6a52', suelo2='#62624a', pared='#4a3a2a', pared2='#3a2c1e',
                           borde='#1a120a', acento='#b8b08a', portal='#ff4a2a')
TEMAS['subsuelo'] = dict(suelo='#2a3a34', suelo2='#26342f', pared='#1a2620', pared2='#14201a',
                         borde='#06100a', acento='#7fffd4', portal='#b88aff')
TEMAS['nevado'] = dict(suelo='#e4eef4', suelo2='#d8e6ee', pared='#8a6a50', pared2='#6d5238',
                       borde='#2e1c0e', acento='#9ab8cc', portal='#7fe7ff')
TEMAS['poblado'] = dict(suelo='#a89270', suelo2='#9e8866', pared='#7a4f30', pared2='#5f3b22',
                        borde='#2e1c0e', acento='#f0c060', portal='#f0c060')

# Cómo se dibujan el suelo y las paredes de cada tema
ESTILO_SUELO = {'aldea': 'hierba', 'bosque': 'hierba', 'fuego': 'roca', 'hielo': 'hielo',
                'casa': 'madera', 'arena': 'arena', 'pruebas': 'losas', 'castillo': 'losas',
                'campamento': 'tierra', 'subsuelo': 'losas', 'nevado': 'nieve',
                'poblado': 'adoquin'}
ESTILO_PARED = {'aldea': 'empalizada', 'bosque': 'seto', 'fuego': 'roca', 'hielo': 'hielo',
                'casa': 'tablas', 'arena': 'ladrillo', 'pruebas': 'ladrillo',
                'castillo': 'ladrillo', 'campamento': 'empalizada', 'subsuelo': 'roca',
                'nevado': 'empalizada', 'poblado': 'ladrillo'}
FLORES = ('#fff4c0', '#ff9ac0', '#ffd54a', '#c8a0ff')

# ============================================================================
# 2. DATOS DEL JUEGO: SALAS Y MAZMORRAS
# ----------------------------------------------------------------------------
# Cada sala es un dibujo de 11 filas x 15 columnas. Leyenda:
#   #  pared                    .  suelo
#   v  vasija (se rompe)        B  bloque que se empuja
#   S  interruptor de suelo     T  antorcha (se enciende con una FLECHA)
#   b  babosa (persigue)        p  planta (dispara semillas)
#   e  escarabajo horizontal    E  escarabajo vertical
#   m  murciélago (vuela)       J  jefe
#   M  mercader                 L  piedra de Luma
#   1 2 3  portales a las mazmorras (solo en la aldea)
#   a  Mina (misión)            g  Gaspar (misión)          x  tablón de logros
#   o  Ovillo (skins de héroe)  y  Yunque (skins de armas)  f  farolillo (decoración)
#   r  Rocco   h  Salvia   n  Nilo   z  Brisa  (misiones de fuego y hielo)
#   u  fragua (decoración)  w  muñeco de nieve (decoración)
#   C  cofre de la espada   K  Kord (pruebas de oleadas)
#   Q  cama   D  mesa   F  chimenea   H  pilar      (decoración)
#   =  baldosa (puzle: písalas todas sin repetir)   :  baldosa doble (aguanta 2 pisadas)
#   O  orbe de color (golpéalo: cambia qué barreras están levantadas)
#   R  barrera roja         A  barrera azul
#   G  estatua del enigma   W  tablilla con un texto
#   4  gran portal del Santuario de las Pruebas      5  puerta del Castillo de Vortak
#   X  muro de ceniza (solo lo deshace el ORBE DE LUZ)
#   q  caballero de ceniza (su escudo para los golpes de frente)
#   j  Bruno   i  Mapi (misiones del castillo)     N  tienda de campaña   Y  hoguera
#   6  trampilla al subsuelo     l  limo divisor (se parte en dos)     d  sombra (aparece y embiste)
#   ~  lava (no se puede pisar; flechas y fuego pasan por encima)
#   +  poste de piedra para el GANCHO      I  bloque de hielo (se derrite con la VARA)
#   c  chispa (rebota en diagonal)         k  gólem (lento pero resistente)
#   t  torreta (dispara en 4 direcciones)
# Las puertas NO se dibujan aquí: se definen en "conexiones" (más abajo).
# ============================================================================

# ---- Aldea (zona segura con tienda) ----------------------------------------
SALAS_ALDEA = {
    (0, 0): {'nombre': 'Plaza de Ámbar', 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#..1.......2..#",
        "#.............#",
        "#..........6..#",
        "#.............#",
        "#..3.......L..#",
        "#.............#",
        "#.............#",
        "###############"]},
    (0, 1): {'nombre': 'Casa de Tiro', 'tema': 'casa', 'mapa': [
        "###############",
        "#.............#",
        "#.Q.......D...#",
        "#.............#",
        "#.............#",
        "#......C......#",
        "#.............#",
        "#.F...........#",
        "#.............#",
        "#.............#",
        "###############"]},
    (0, -1): {'nombre': 'Explanada de las Pruebas', 'mapa': [
        "###############",
        "#.............#",
        "#..H.......H..#",
        "#.............#",
        "#......4......#",
        "#.............#",
        "#..H.......H..#",
        "#.............#",
        "#..f.......f..#",
        "#.............#",
        "###############"]},
    (1, -1): {'nombre': 'Campamento de la Resistencia', 'tema': 'campamento', 'mapa': [
        "###############",
        "#.............#",
        "#..N.......5..#",
        "#.............#",
        "#...j.........#",
        "#.............#",
        "#.......Y.....#",
        "#...i.........#",
        "#..N..........#",
        "#.............#",
        "###############"]},
    (2, 0): {'nombre': 'Campo de entrenamiento', 'tema': 'arena', 'mapa': [
        "###############",
        "#.............#",
        "#..H.......H..#",
        "#.............#",
        "#......K......#",
        "#.............#",
        "#.............#",
        "#..f.......f..#",
        "#.............#",
        "#.............#",
        "###############"]},
    (3, 0): {'nombre': 'Arena', 'tema': 'arena', 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#...H.....H...#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#...H.....H...#",
        "#.............#",
        "#.............#",
        "###############"]},
    (1, 0): {'nombre': 'Tienda de Pico', 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#.............#",
        "#......M......#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "###############"]},
}

# ---- Poblado de los Farolillos (al oeste de la plaza) -----------------------
SALAS_ALDEA[(-1, 0)] = {'nombre': 'Calle de los Farolillos', 'tema': 'poblado', 'mapa': [
    "###############",
    "#.............#",
    "#...f..x...f..#",
    "#.............#",
    "#..a.......g..#",
    "#.............#",
    "#.............#",
    "#...f.......f.#",
    "#.............#",
    "#.............#",
    "###############"]}
SALAS_ALDEA[(-2, 0)] = {'nombre': 'Taller de Ovillo y Yunque', 'tema': 'poblado', 'mapa': [
    "###############",
    "#.f.........f.#",
    "#.............#",
    "#...o.....y...#",
    "#.............#",
    "#.............#",
    "#.............#",
    "#.............#",
    "#.............#",
    "#.............#",
    "###############"]}

SALAS_ALDEA[(-1, 1)] = {'nombre': 'Barrio de la Fragua', 'tema': 'poblado', 'mapa': [
    "###############",
    "#.............#",
    "#..u.......u..#",
    "#.............#",
    "#...r.....h...#",
    "#.............#",
    "#.............#",
    "#..f.......f..#",
    "#.............#",
    "#.............#",
    "###############"]}
SALAS_ALDEA[(-2, 1)] = {'nombre': 'Rincón Nevado', 'tema': 'nevado', 'mapa': [
    "###############",
    "#.............#",
    "#..w.......w..#",
    "#.............#",
    "#...n.....z...#",
    "#.............#",
    "#.............#",
    "#..f.......f..#",
    "#.............#",
    "#.............#",
    "###############"]}

# ---- Mazmorra 1: Bosque de Raíces ------------------------------------------
#  Plano (x hacia la derecha, y hacia abajo):
#                   [Jefe (1,0)]
#     [Santuario(0,1)] [Antorchas(1,1)] [Arco(2,1)]
#                   [Raíces (1,2)]  [Bloque (2,2)]
#     [Escondite(0,3)] [Entrada (1,3)]
SALAS_BOSQUE = {
    (1, 3): {'nombre': 'Entrada del bosque', 'mapa': [
        "###############",
        "#.............#",
        "#.v.........v.#",
        "#.............#",
        "#......b......#",
        "#.............#",
        "#.............#",
        "#.v....b....v.#",
        "#.............#",
        "#.............#",
        "###############"]},
    (0, 3): {'nombre': 'Escondite secreto', 'mapa': [
        "###############",
        "#.............#",
        "#.v.v.....v.v.#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.v.v.....v.v.#",
        "#.............#",
        "###############"],
        'botin': [('corazon_cont', 7, 5, 'siempre')]},
    (1, 2): {'nombre': 'Sala de las raíces', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#..v.......v..#",
        "#.............#",
        "#....b...b....#",
        "#......e......#",
        "#....b........#",
        "#.............#",
        "#..v.......v..#",
        "#.............#",
        "###############"],
        'botin': [('llave', 7, 5, 'limpiar')]},
    (2, 2): {'nombre': 'Sala del bloque', 'mapa': [
        "###############",
        "#.............#",
        "#.v.........v.#",
        "#.............#",
        "#.............#",
        "#...B.....S...#",
        "#.............#",
        "#.............#",
        "#.v....p....v.#",
        "#.............#",
        "###############"],
        'aviso': 'Empuja el bloque hasta el interruptor'},
    (2, 1): {'nombre': 'Cámara del arco', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#..p.......p..#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#..v...e...v..#",
        "#.............#",
        "#.............#",
        "###############"],
        'botin': [('arco', 7, 5, 'limpiar')]},
    (1, 1): {'nombre': 'Sala de las antorchas', 'mapa': [
        "###T#######T###",
        "#.............#",
        "#.............#",
        "#.v.........v.#",
        "#.............#",
        "#......m......#",
        "#.............#",
        "#.v.........v.#",
        "#.....m.......#",
        "#.............#",
        "##########T####"],
        'aviso': 'Tres antorchas... el fuego quiere una flecha'},
    (0, 1): {'nombre': 'Santuario', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#....b...b....#",
        "#.............#",
        "#......E......#",
        "#.............#",
        "#....e........#",
        "#..v.......v..#",
        "#.............#",
        "###############"],
        'botin': [('llave_jefe', 7, 5, 'limpiar')]},
    (1, 0): {'nombre': 'Corazón del bosque', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#......J......#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "###############"],
        'botin': [('corazon_cont', 5, 5, 'limpiar'), ('cristal', 9, 5, 'limpiar')]},
}

# Conexiones entre salas: (sala A, sala B, tipo de puerta [, dueño del puzle])
#   abierta : siempre abierta           llave  : necesita llave pequeña
#   jefe    : necesita la llave del jefe  puzle : se abre al resolver el puzle de la sala "dueña"
#   grieta  : pared agrietada, se rompe con una bomba
CONEXIONES_BOSQUE = [
    ((1, 3), (1, 2), 'abierta'),
    ((1, 2), (2, 2), 'llave'),
    ((2, 2), (2, 1), 'puzle', (2, 2)),
    ((2, 1), (1, 1), 'abierta'),
    ((1, 1), (0, 1), 'puzle', (1, 1)),
    ((1, 1), (1, 0), 'jefe'),
    ((1, 3), (0, 3), 'grieta'),
]

# ---- Mazmorra 2: Cavernas de Fuego -----------------------------------------
#  Plano:            [Jefe (1,0)]
#     [Gancho (0,1)]   [Caldera (1,1)]
#     [Brasas (0,2)]   [Río de lava (1,2)]   [Salamandras (2,2)]
#                      [Entrada (1,3)]
SALAS_FUEGO = {
    (1, 3): {'nombre': 'Boca del volcán', 'mapa': [
        "###############",
        "#.............#",
        "#.v.~~...~~.v.#",
        "#...~~...~~...#",
        "#......c......#",
        "#.............#",
        "#..b.......b..#",
        "#.............#",
        "#.v.........v.#",
        "#.............#",
        "###############"]},
    (1, 2): {'nombre': 'Río de lava', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.~~~.....~~~.#",
        "#.~~~..k..~~~.#",
        "#.............#",
        "#....p...p....#",
        "#.............#",
        "#.~~~.....~~~.#",
        "#.~~~..b..~~~.#",
        "#.............#",
        "###############"],
        'botin': [('llave', 7, 4, 'limpiar')]},
    (2, 2): {'nombre': 'Fosa de las salamandras', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.v..~~~~~..v.#",
        "#....~~~~~....#",
        "#..p.......p..#",
        "#......t......#",
        "#.............#",
        "#....~~~~~....#",
        "#.v..~~~~~..v.#",
        "#.............#",
        "###############"],
        'botin': [('llave', 7, 7, 'limpiar')]},
    (0, 2): {'nombre': 'Sala de las brasas', 'mapa': [
        "###T#######T###",
        "#.............#",
        "#.............#",
        "#..~~.....~~..#",
        "#..~~..c..~~..#",
        "#.............#",
        "#..~~.....~~..#",
        "#..~~.....~~..#",
        "T.............#",
        "#.v.........v.#",
        "###############"],
        'aviso': 'Tres antorchas apagadas... ¿una flecha?'},
    (0, 1): {'nombre': 'Cámara del gancho', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#..k.......k..#",
        "#.............#",
        "#....~~~~~....#",
        "#....~~~~~....#",
        "#....~~~~~....#",
        "#.............#",
        "#..c.......c..#",
        "#.............#",
        "###############"],
        'botin': [('gancho', 7, 8, 'limpiar')]},
    (1, 1): {'nombre': 'Gran caldera', 'mapa': [
        "###############",
        "#.............#",
        "#........~~~~~#",
        "#.m......~~~~~#",
        "#........~~..~#",
        "#........~~.+~#",
        "#......+.~~..~#",
        "#........~~~~~#",
        "#.m......~~~~~#",
        "#.............#",
        "###############"],
        'botin': [('llave_jefe', 11, 4, 'siempre')],
        'aviso': 'La llave está en la isla... los postes de piedra ayudan'},
    (1, 0): {'nombre': 'Corazón del volcán', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.~~.......~~.#",
        "#.~~...J...~~.#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.~~.......~~.#",
        "#.~~.......~~.#",
        "#.............#",
        "###############"],
        'botin': [('corazon_cont', 5, 5, 'limpiar'), ('cristal', 9, 5, 'limpiar')]},
}
CONEXIONES_FUEGO = [
    ((1, 3), (1, 2), 'abierta'),
    ((1, 2), (1, 1), 'llave'),
    ((1, 2), (2, 2), 'abierta'),
    ((1, 2), (0, 2), 'abierta'),
    ((0, 2), (0, 1), 'puzle', (0, 2)),
    ((0, 1), (1, 1), 'llave'),
    ((1, 1), (1, 0), 'jefe'),
]

# ---- Mazmorra 3: Palacio de Hielo ------------------------------------------
#  Plano:            [Jefa (1,0)]
#     [Santuario(0,1)] [Salón (1,1)]    [Vara (2,1)]
#                      [Pasillo (1,2)]  [Bloques (2,2)]
#     [Gruta (0,3)]    [Entrada (1,3)]
SALAS_HIELO = {
    (1, 3): {'nombre': 'Vestíbulo helado', 'mapa': [
        "###############",
        "#.............#",
        "#.v..I...I..v.#",
        "#....I...I....#",
        "#.............#",
        "#...k.....c...#",
        "#.............#",
        "#....I...I....#",
        "#.v..I...I..v.#",
        "#.............#",
        "###############"]},
    (0, 3): {'nombre': 'Gruta escondida', 'mapa': [
        "###############",
        "#.............#",
        "#.v.v.....v.v.#",
        "#....IIIII....#",
        "#....I...I....#",
        "#....I...I....#",
        "#....I...I....#",
        "#....IIIII....#",
        "#.v.v.....v.v.#",
        "#.............#",
        "###############"],
        'botin': [('corazon_cont', 7, 5, 'siempre')]},
    (1, 2): {'nombre': 'Pasillo congelado', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#..k.......k..#",
        "#.............#",
        "#.II.......II.#",
        "#.............#",
        "#.II.......II.#",
        "#.....p.p.....#",
        "#.............#",
        "#.............#",
        "###############"],
        'botin': [('llave', 7, 5, 'limpiar')]},
    (2, 2): {'nombre': 'Sala de los bloques', 'mapa': [
        "###############",
        "#.............#",
        "#..S.......S..#",
        "#.............#",
        "#.............#",
        "#...B.....B...#",
        "#.............#",
        "#.v.........v.#",
        "#......c......#",
        "#.............#",
        "###############"],
        'aviso': 'Dos interruptores, dos bloques'},
    (2, 1): {'nombre': 'Cámara de la vara', 'trampa': True, 'mapa': [
        "###############",
        "#.I...........#",
        "#.I...........#",
        "#.I..k....k...#",
        "#.I...........#",
        "#.I...........#",
        "#.I...........#",
        "#.I...t.......#",
        "#.I...........#",
        "#.I...........#",
        "###############"],
        'botin': [('vara', 8, 5, 'limpiar')]},
    (1, 1): {'nombre': 'Salón de las antorchas', 'mapa': [
        "####T#####T####",
        "#.............#",
        "#.............#",
        "#..II.....II..#",
        "#..II..m..II..#",
        "#.............#",
        "#..II.....II..#",
        "#..II.....II..#",
        "#.............#",
        "#.............#",
        "###T#######T###"],
        'aviso': 'Cuatro antorchas heladas'},
    (0, 1): {'nombre': 'Santuario de escarcha', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#..k.......k..#",
        "#.............#",
        "#.....III.....#",
        "#.....I.I.....#",
        "#.....III.....#",
        "#.............#",
        "#..c.......c..#",
        "#.............#",
        "###############"],
        'botin': [('llave_jefe', 7, 5, 'siempre')]},
    (1, 0): {'nombre': 'Trono de escarcha', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#......J......#",
        "#.............#",
        "#..I.......I..#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "###############"],
        'botin': [('corazon_cont', 5, 7, 'limpiar'), ('cristal', 9, 7, 'limpiar')]},
}
CONEXIONES_HIELO = [
    ((1, 3), (1, 2), 'abierta'),
    ((1, 3), (0, 3), 'grieta'),
    ((1, 2), (1, 1), 'llave'),
    ((1, 2), (2, 2), 'abierta'),
    ((2, 2), (2, 1), 'puzle', (2, 2)),
    ((2, 1), (1, 1), 'abierta'),
    ((1, 1), (0, 1), 'puzle', (1, 1)),
    ((1, 1), (1, 0), 'jefe'),
]

# ---- Mazmorra 4: Santuario de las Pruebas ---------------------------------
#  Plano:            [Custodio (1,0)]
#     [Enigma (0,1)]   [Colores (1,1)]     [Cadenas (2,1)]
#     [Baldosas (0,2)] [Encrucijada (1,2)] [Bloques (2,2)]
#                      [Entrada (1,3)]
SALAS_PRUEBAS = {
    (1, 3): {'nombre': 'Umbral del Santuario', 'mapa': [
        "###############",
        "#.............#",
        "#.v.........v.#",
        "#.............#",
        "#......W......#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.v.........v.#",
        "#.............#",
        "###############"],
        'tablilla': [("Tablilla", "«Cinco pruebas guardan al Custodio: el paso, la fuerza, el "
                                  "color, el ingenio y el valor.»"),
                     ("Tablilla", "«Solo quien supere todas podrá mirarle a los ojos.»")]},
    (1, 2): {'nombre': 'Encrucijada', 'mapa': [
        "###############",
        "#.............#",
        "#..m.......m..#",
        "#.............#",
        "#...II...II...#",
        "#.............#",
        "#...II...II...#",
        "#......k......#",
        "#.............#",
        "#.............#",
        "###############"]},
    (0, 2): {'nombre': 'Prueba del paso', 'mapa': [
        "###############",
        "##===:::==#####",
        "##=##=#=#=#####",
        "#==##=#===#####",
        "#=###===#######",
        "#=#===#==##==.#",
        "#===#==#==#===#",
        "##=====##===#=#",
        "####=######===#",
        "###==##########",
        "###############"],
        'aviso': 'Pisa todas sin repetir. Las moradas aguantan 2 pisadas',
        'botin': [('llave', 3, 9, 'resolver')]},
    (2, 2): {'nombre': 'Prueba de la fuerza', 'mapa': [
        "###############",
        "#.............#",
        "#.#...#B.#.S..#",
        "#...#.#..###..#",
        "##.##.....#..S#",
        "#......#.#....#",
        "#.#.##........#",
        "#..S#...#.#...#",
        "#.......#BB.#.#",
        "#..##.#......##",
        "###############"],
        'aviso': 'Lleva cada caja a un botón. Si una se atasca, sal y vuelve a entrar',
        'botin': [('llave', 2, 5, 'resolver')]},
    (1, 1): {'nombre': 'Prueba del color', 'mapa': [
        "###############",
        "#..A.......R..#",
        "#O.A.......R.O#",
        "#..A.......R..#",
        "#..A.......R..#",
        "#..A...O...R..#",
        "#..A.......R..#",
        "#..A.......R..#",
        "#..A..c....R..#",
        "#..A.......R..#",
        "###############"],
        'aviso': 'Golpea un orbe: las barreras rojas y azules se turnan'},
    (2, 1): {'nombre': 'Prueba de las cadenas', 'mapa': [
        "#######T#######",
        "#..~~~~~~~~~.m#",
        "#..~~~+~~~~~t.#",
        "#..~~+..~~~~..#",
        "#..~~~..~~I~.+#",
        "#..~~~~~~~~~..#",
        "#..~~~~~~~~~..#",
        "#..~~~~~~~~~..#",
        "#+.~~..+~~~~..T",
        "#m.~~~+~~~~~..#",
        "#####T#########"],
        'aviso': 'Islas de lava: no todos los postes tienen suelo delante...',
        'botin': [('corazon_cont', 12, 8, 'resolver')]},
    (0, 1): {'nombre': 'Prueba del ingenio', 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#...G..G..G...#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#......W......#",
        "#.............#",
        "#.............#",
        "###############"],
        'aviso': 'Tres estatuas: estrella, sol y luna. Lee la tablilla',
        'botin': [('llave_jefe', 7, 5, 'resolver')]},
    (1, 0): {'nombre': 'Sala del Custodio', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#......J......#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "###############"],
        'botin': [('corazon_cont', 5, 5, 'limpiar'), ('cristal', 9, 5, 'limpiar')]},
}
CONEXIONES_PRUEBAS = [
    ((1, 3), (1, 2), 'abierta'),
    ((1, 2), (0, 2), 'abierta'),
    ((1, 2), (2, 2), 'abierta'),
    ((1, 2), (1, 1), 'llave'),
    ((1, 1), (0, 1), 'llave'),
    ((1, 1), (2, 1), 'abierta'),
    ((1, 1), (1, 0), 'jefe'),
]
SIMBOLOS = ['estrella', 'sol', 'luna']      # estatuas del enigma, de izquierda a derecha
# Los tres acertijos posibles: se elige uno al azar al entrar por primera vez o al reiniciar
ENIGMAS = {
    'luna': {'texto': [("Tablilla", "«No quemo aunque brillo, solo salgo de noche, y cada mes "
                                    "cambio de cara.»")],
             'ok': "«Correcto. Soy la luna: brillo con luz prestada.»"},
    'sol': {'texto': [("Tablilla", "«Sin mí no hay día. En invierno todos me buscan y en verano "
                                   "huyen de mí.»")],
            'ok': "«Correcto. Soy el sol: sin mí no hay día.»"},
    'estrella': {'texto': [("Tablilla", "«Somos miles, pero de día nadie nos ve. Los marineros "
                                        "nos siguen para no perderse.»")],
                 'ok': "«Correcto. Somos las estrellas que guían a los viajeros.»"},
}

# ---- Mazmorra 5: Castillo de Vortak ---------------------------------------
#  Plano:                      [Trono (2,0)]
#     [Torre Oeste (1,1)]      [Antecámara (2,1)]   [Torre Este (3,1)]
#     [Calabozos (1,2)]        [Gran salón (2,2)]   [Armería (3,2)]
#     [Cripta (1,3)]           [Puerta (2,3)]
SALAS_CASTILLO = {
    (2, 3): {'nombre': 'Puerta del castillo', 'mapa': [
        "###############",
        "#.............#",
        "#.H.........H.#",
        "#.............#",
        "#...~~...~~...#",
        "#...~~...~~...#",
        "#.............#",
        "#..q.......q..#",
        "#.H.........H.#",
        "#.............#",
        "###############"],
        'aviso': 'Los caballeros paran los golpes de frente: rodéalos'},
    (1, 3): {'nombre': 'Cripta olvidada', 'mapa': [
        "###############",
        "#.............#",
        "#.v.v.....v.v.#",
        "#.............#",
        "#.....XXX.....#",
        "#.....X.X.....#",
        "#.....XXX.....#",
        "#.............#",
        "#.v.v.....v.v.#",
        "#.............#",
        "###############"],
        'botin': [('corazon_cont', 7, 5, 'siempre')]},
    (2, 2): {'nombre': 'Gran salón', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.H..q...q..H.#",
        "#.............#",
        "#....k...k....#",
        "#.............#",
        "#.............#",
        "#......m......#",
        "#.H.........H.#",
        "#.............#",
        "###############"],
        'botin': [('llave', 7, 5, 'limpiar')]},
    (3, 2): {'nombre': 'Armería', 'mapa': [
        "###############",
        "#.......R..A..#",
        "#.......R..A..#",
        "#.......R..A..#",
        "#.......R..AAA#",
        "#...O...R.....#",
        "#.......R.O...#",
        "#.......RRRRRR#",
        "#..q.......q..#",
        "#.............#",
        "###############"],
        'aviso': 'Algo brilla tras las barreras de la armería',
        'botin': [('luz', 12, 2, 'siempre')]},
    (1, 2): {'nombre': 'Calabozos', 'mapa': [
        "###############",
        "#.............#",
        "#.###.###.###.#",
        "#.#v#.#.#.#v#.#",
        "#.#X#.#X#.#X#.#",
        "#.............#",
        "#.............#",
        "#..q.......q..#",
        "#.............#",
        "#.............#",
        "###############"],
        'aviso': 'Celdas selladas con ceniza... ninguna espada las abre',
        'botin': [('llave', 7, 3, 'siempre')]},
    (2, 1): {'nombre': 'Antecámara del trono', 'mapa': [
        "####T#####T####",
        "#.............#",
        "#..~~.....~~..#",
        "#..~~.....~~..#",
        "#.............#",
        "#.....q.q.....#",
        "#.............#",
        "#..~~.....~~..#",
        "#..~~.....~~..#",
        "#.............#",
        "###T#######T###"],
        'aviso': 'Cuatro antorchas apagadas guardan la Torre del Este'},
    (1, 1): {'nombre': 'Torre del Oeste', 'mapa': [
        "###############",
        "#~~~~~~+~~~~..#",
        "#~+..X~..+~~..#",
        "#~~..~~..~~~.+#",
        "#~~~~~~~~~~~..#",
        "#~~~~~~~~~~~..#",
        "#~~~~~~~~~~~..#",
        "#~~~~~~..~~~..#",
        "#~~~~~+..~~~..#",
        "#~~~~~~~~~~~m.#",
        "###############"],
        'aviso': 'La llave del trono descansa en la isla más lejana',
        'botin': [('llave_jefe', 3, 3, 'siempre')]},
    (3, 1): {'nombre': 'Torre del Este', 'mapa': [
        "###############",
        "##...##..#....#",
        "##.....S.....##",
        "###......#..#.#",
        "#.......###.B.#",
        "#...###.###.#.#",
        "##......###.B.#",
        "#####.#.##..#.#",
        "##.S.....#..#.#",
        "##........#...#",
        "###############"],
        'aviso': 'Dos cajas, dos botones. Si una se atasca, sal y vuelve a entrar',
        'botin': [('corazon_cont', 2, 4, 'resolver')]},
    (2, 0): {'nombre': 'Salón del Trono', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#.H...........#",
        "#......J......#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.H.........H.#",
        "#.............#",
        "###############"]},
}
CONEXIONES_CASTILLO = [
    ((2, 3), (2, 2), 'abierta'),
    ((2, 3), (1, 3), 'grieta'),
    ((2, 2), (1, 2), 'abierta'),
    ((2, 2), (3, 2), 'abierta'),
    ((2, 2), (2, 1), 'llave'),
    ((2, 1), (1, 1), 'llave'),
    ((2, 1), (3, 1), 'puzle', (2, 1)),
    ((2, 1), (2, 0), 'jefe'),
]

# ---- Mazmorra 6: Raíces del Valle (el subsuelo) -----------------------------
#  Plano:            [Cámara del fondo (1,0)]
#     [Raíces (0,1)]   [Gran grieta (1,1)]   [Cristales (2,1)]
#                      [Bajada (1,2)]
#                      [Entrada (1,3)]   <- aquí espera Luma
SALAS_SUBSUELO = {
    (1, 3): {'nombre': 'Entrada al subsuelo', 'mapa': [
        "###############",
        "#.............#",
        "#.v.........v.#",
        "#.............#",
        "#....L........#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.v.........v.#",
        "#.............#",
        "###############"]},
    (1, 2): {'nombre': 'Bajada de las raíces', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#..l.......l..#",
        "#.............#",
        "#....~~~~~....#",
        "#....~~~~~....#",
        "#....~~~~~....#",
        "#..d.......d..#",
        "#.............#",
        "#.............#",
        "###############"],
        'aviso': 'Luma: «¡Seguid bajando! El jefe está al fondo»',
        'botin': [('llave', 7, 8, 'limpiar')]},
    (1, 1): {'nombre': 'Gran grieta', 'mapa': [
        "###############",
        "#...+.........#",
        "#.............#",
        "#~~~~~~~~~~~~~#",
        "#~~~~~~~~~~~~~#",
        "#.............#",
        "#.........+...#",
        "#..d.......d..#",
        "#.............#",
        "#.............#",
        "###############"],
        'aviso': 'Luma: «El jefe es terrible... ¡necesitaréis su llave!»'},
    (0, 1): {'nombre': 'Raíces enredadas', 'mapa': [
        "###############",
        "#.............#",
        "#.XXXXX.......#",
        "#.X===X.......#",
        "#.X:==X..d....#",
        "#.X===X.......#",
        "#.XXXXX.......#",
        "#.............#",
        "#.....d.......#",
        "#.............#",
        "###############"],
        'aviso': 'Luma: «La llave del jefe está entre las raíces»',
        'botin': [('llave_jefe', 7, 7, 'resolver')]},
    (2, 1): {'nombre': 'Cueva de cristales', 'mapa': [
        "###############",
        "#.............#",
        "#..l.......v..#",
        "#.............#",
        "#...O.........#",
        "#.............#",
        "#.....RRRRR...#",
        "#.....R.A.R.d.#",
        "#.....ROA.R...#",
        "#.....R.A.R...#",
        "###############"],
        'aviso': 'Luma: «Ánimo, héroe, ya casi llegáis al jefe»',
        'botin': [('corazon_cont', 9, 8, 'siempre')]},
    (1, 0): {'nombre': 'Cámara del fondo', 'trampa': True, 'mapa': [
        "###############",
        "#.............#",
        "#..H.......H..#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#..H.......H..#",
        "#.............#",
        "###############"]},
}
CONEXIONES_SUBSUELO = [
    ((1, 3), (1, 2), 'abierta'),
    ((1, 2), (1, 1), 'llave'),
    ((1, 1), (0, 1), 'abierta'),
    ((1, 1), (2, 1), 'abierta'),
    ((1, 1), (1, 0), 'jefe'),
]

SALAS_COLISEO = {
    (0, 0): {'nombre': 'Coliseo', 'tema': 'arena', 'mapa': [
        "###############",
        "#.............#",
        "#.............#",
        "#...H.....H...#",
        "#.............#",
        "#.............#",
        "#.............#",
        "#...H.....H...#",
        "#.............#",
        "#.............#",
        "###############"]},
}

MAZMORRAS = {
    0: {'nombre': 'Valle de Ámbar', 'tema': 'aldea', 'salas': SALAS_ALDEA,
        'conexiones': [((0, 0), (1, 0), 'abierta'), ((-1, 0), (0, 0), 'abierta'),
                       ((0, 0), (0, 1), 'abierta'), ((0, -1), (0, 0), 'abierta'),
                       ((1, 0), (2, 0), 'abierta'), ((0, -1), (1, -1), 'abierta'),
                       ((-2, 0), (-1, 0), 'abierta'), ((-1, 0), (-1, 1), 'abierta'),
                       ((-2, 1), (-1, 1), 'abierta')], 'inicio': (0, 0)},
    1: {'nombre': 'Bosque de Raíces', 'tema': 'bosque', 'salas': SALAS_BOSQUE,
        'conexiones': CONEXIONES_BOSQUE, 'inicio': (1, 3), 'salidas': {(1, 3): 'S'},
        'objeto': 'arco',
        'final': [
            ("Luma (voz)", "¡Lo lograste, Tiro! El Bosque de Raíces vuelve a respirar."),
            ("Luma (voz)", "Vortak sigue en su torre de ceniza... Las Cavernas de Fuego y el "
                           "Palacio de Hielo te esperan (llegarán en la próxima versión)."),
        ]},
    2: {'nombre': 'Cavernas de Fuego', 'tema': 'fuego', 'salas': SALAS_FUEGO,
        'conexiones': CONEXIONES_FUEGO, 'inicio': (1, 3), 'salidas': {(1, 3): 'S'},
        'objeto': 'gancho',
        'final': [
            ("Luma (voz)", "¡Brasaurio ha caído y el volcán se calma! Ya solo queda un sello."),
            ("Luma (voz)", "El Palacio de Hielo os espera. Dicen que allí la escarcha no se "
                           "derrite con nada... salvo con fuego."),
        ]},
    3: {'nombre': 'Palacio de Hielo', 'tema': 'hielo', 'salas': SALAS_HIELO,
        'conexiones': CONEXIONES_HIELO, 'inicio': (1, 3), 'salidas': {(1, 3): 'S'},
        'objeto': 'vara',
        'final': [
            ("Luma (voz)", "¡Los tres sellos se han roto! Siento cómo tiembla mi prisión..."),
            ("Luma (voz)", "Al norte de la plaza, el Gran Portal de las Pruebas se ha "
                           "despertado. Quien quiera llegar hasta Vortak debe superarlas."),
        ]},
    4: {'nombre': 'Santuario de las Pruebas', 'tema': 'pruebas', 'salas': SALAS_PRUEBAS,
        'conexiones': CONEXIONES_PRUEBAS, 'inicio': (1, 3), 'salidas': {(1, 3): 'S'},
        'final': [
            ("Luma (voz)", "¡El Custodio se inclina ante vosotros! Habéis superado todas las "
                           "pruebas."),
            ("Narrador", "A lo lejos, entre la ceniza, el Castillo de Vortak abre sus puertas."),
            ("Luma (voz)", "Al este de la Explanada, la Resistencia ha acampado frente al "
                           "castillo. Id con ellos... os estoy esperando."),
        ]},
    5: {'nombre': 'Castillo de Vortak', 'tema': 'castillo', 'salas': SALAS_CASTILLO,
        'conexiones': CONEXIONES_CASTILLO, 'inicio': (2, 3), 'salidas': {(2, 3): 'S'},
        'objeto': 'luz'},
    6: {'nombre': 'Raíces del Valle', 'tema': 'subsuelo', 'salas': SALAS_SUBSUELO,
        'conexiones': CONEXIONES_SUBSUELO, 'inicio': (1, 3), 'salidas': {(1, 3): 'S'}},
    7: {'nombre': 'Coliseo', 'tema': 'arena', 'salas': SALAS_COLISEO, 'conexiones': [],
        'inicio': (0, 0)},
}
def buscar_portal(n):
    """Sala y casilla del portal n en la aldea (para volver a él al salir de la mazmorra)."""
    for sala, d in SALAS_ALDEA.items():
        for r, fila in enumerate(d['mapa']):
            c = fila.find(str(n))
            if c >= 0:
                return sala, c, r
    return (0, 0), 7, 4

CARGAS_VARA = 3        # bolas de fuego que guarda la Vara de Brasas
RECARGA_VARA = 120     # pasos para recargar una bola (60 pasos = 1 segundo -> 2 segundos)

# Pruebas de oleadas de Kord: (clave, nombre, monedas, logro, oleadas de enemigos)
NIVELES_ARENA = [
    ('facil', 'Fácil', 25, 'arena_f',
     [['b', 'b', 'b'], ['e', 'b', 'E', 'b'], ['b', 'b', 'm', 'm']]),
    ('normal', 'Normal', 50, 'arena_n',
     [['b', 'b', 'e', 'E'], ['p', 'p', 'b', 'm'], ['k', 'c', 'c', 'b'], ['m', 'm', 'm', 'p', 'k']]),
    ('dificil', 'Difícil', 100, 'arena_d',
     [['k', 'k', 'c', 'c'], ['t', 'p', 'p', 'm', 'm'], ['k', 'k', 't', 'c', 'c'],
      ['m', 'm', 'm', 'm', 'k', 'p'], ['k', 'k', 'k', 't', 't']]),
]

# Colores del líquido que no se puede pisar (lava en general, agua venenosa en el subsuelo)
LIQUIDO = {'subsuelo': ('#2a8a5a', '#1a5a3a', '#9affc8', '#7fffd4', '#d0ffe8')}
LIQUIDO_NORMAL = ('#d8461c', '#a8300e', '#ffc04a', '#ffb347', '#ffe27a')

NOMBRES_OBJETO = {'bombas': 'Bombas', 'arco': 'Arco', 'gancho': 'Gancho',
                  'vara': 'Vara de Brasas', 'luz': 'Orbe de Luz'}
RADIO_LUZ = 74         # alcance de la onda del Orbe de Luz (píxeles)

# ---- Colores de los enemigos en cada tema ----
PAL = {
    'bosque': dict(babosa=('#5fcf5a', '#2a6b28'), petalo='#c93a6b', murc='#50306b', escar='#3a2a6b',
                   bala='#e3d24a', chispa=('#ffe27a', '#ff9a2a'), golem=('#6a6a5a', '#2a2a20'),
                   torre=('#6a6a72', '#2a2a30')),
    'fuego':  dict(babosa=('#ff6a2a', '#7a1c08'), petalo='#ffb020', murc='#8a2a14', escar='#5a1a10',
                   bala='#ff7a2c', chispa=('#ffe27a', '#ff6a1a'), golem=('#3a2a26', '#120806'),
                   torre=('#3a3036', '#120c10')),
    'hielo':  dict(babosa=('#8fd3f0', '#2a6a8a'), petalo='#ffffff', murc='#4a6a9a', escar='#2a4a7a',
                   bala='#bff3ff', chispa=('#ffffff', '#7fe7ff'), golem=('#a8d8f0', '#3a6a88'),
                   torre=('#7aa8c8', '#2a4a68')),
    'pruebas': dict(babosa=('#b88aff', '#4a2a8a'), petalo='#e0c0ff', murc='#5a4a8a', escar='#4a3a7a',
                    bala='#e0c0ff', chispa=('#ffffff', '#c8a0ff'), golem=('#8a84a0', '#3a3650'),
                    torre=('#6a6480', '#2a2638')),
    'subsuelo': dict(babosa=('#7fffd4', '#1a6a50'), petalo='#b88aff', murc='#2a4a40', escar='#1a3a30',
                     bala='#b88aff', chispa=('#ffffff', '#7fffd4'), golem=('#3a5a50', '#0a2018'),
                     torre=('#2a4a40', '#0a2018')),
    'castillo': dict(babosa=('#ff4a2a', '#5a1008'), petalo='#ff6a2a', murc='#3a1a2a', escar='#2a1a1a',
                     bala='#ff4a2a', chispa=('#ffe27a', '#ff4a2a'), golem=('#4a3a40', '#1a0e14'),
                     torre=('#3a2a30', '#120a0e')),
}

# ---- Personajes del poblado ----
NPC_LETRAS = {'a': 'mina', 'g': 'gaspar', 'o': 'ovillo', 'y': 'yunque', 'x': 'tablon',
              'r': 'rocco', 'h': 'salvia', 'n': 'nilo', 'z': 'brisa', 'K': 'kord',
              'j': 'bruno', 'i': 'mapi'}
DECORADOS = {'f': 'farol', 'u': 'fragua', 'w': 'muneco', 'Q': 'cama', 'D': 'mesa',
             'F': 'chimenea', 'H': 'pilar', 'N': 'carpa', 'Y': 'hoguera'}   # adornos
TAM_DECORADO = {'f': (14, 22), 'u': (28, 26), 'w': (22, 26), 'Q': (26, 30), 'D': (28, 20),
                'F': (30, 26), 'H': (22, 26), 'N': (30, 26), 'Y': (22, 18)}
NO_HABLAN = set(DECORADOS.values()) | {'orbe', 'diana'}
NOMBRES_NPC = {'mina': 'Mina', 'gaspar': 'Gaspar', 'ovillo': 'Ovillo', 'yunque': 'Yunque',
               'tablon': 'Tablón de logros', 'mercader': 'Pico', 'piedra': 'Piedra de Luma',
               'rocco': 'Rocco', 'salvia': 'Salvia', 'nilo': 'Nilo', 'brisa': 'Brisa',
               'kord': 'Kord', 'bruno': 'Bruno', 'mapi': 'Mapi', 'luma': 'Luma'}
NOMBRES_TIENDA = {'ovillo': 'Sastrería de Ovillo', 'yunque': 'Herrería de Yunque'}

# ---- LOGROS: id -> (modo, nombre, descripción, ¿secreto?) ----
# Se guardan en el PERFIL del usuario (valen para todas las partidas y modos).
LOGROS = {
    'valiente':   ('historia', "Primer paso", "Entra en la primera mazmorra.", False),
    'arquero':    ('historia', "Ojo de halcón", "Consigue el Arco del Bosque.", False),
    'demoledor':  ('historia', "Demoledor", "Derriba una pared agrietada con una bomba.", False),
    'secreto':    ('historia', "Rincón secreto", "Encuentra el corazón escondido del bosque.", True),
    'rico':       ('historia', "Bolsillos llenos", "Ten 100 monedas a la vez.", False),
    'bosque':     ('historia', "Libertador del bosque", "Derrota a Raigón, el Árbol Hueco.", False),
    'coop':       ('historia', "Mejor en compañía", "Supera una mazmorra jugando 2 a la vez.", False),
    'mosaico':    ('historia', "Artista del mosaico", "Completa la misión de Mina.", False),
    'cazaplagas': ('historia', "Cazaplagas", "Completa la misión de Gaspar.", False),
    'comprador':  ('historia', "Con estilo", "Compra tu primera skin en el poblado.", False),
    'gancho':     ('historia', "Garra de cadena", "Consigue el Gancho de las Cavernas.", False),
    'fuego':      ('historia', "Domador del volcán", "Derrota a Brasaurio.", False),
    'vara':       ('historia', "Portador de brasas", "Consigue la Vara de Brasas.", False),
    'hielo':      ('historia', "Deshielo", "Derrota a Gélida, la Dama de Escarcha.", False),
    'tres':       ('historia', "Héroe del valle", "Supera las tres mazmorras.", False),
    'intacto':    ('historia', "Intocable", "Derrota a un jefe sin recibir ni un golpe.", False),
    'm_rocco':    ('historia', "Minero de honor", "Completa la misión de Rocco.", False),
    'm_salvia':   ('historia', "Aprendiz de alquimia", "Completa la misión de Salvia.", False),
    'm_nilo':     ('historia', "Amigo del pescador", "Completa la misión de Nilo.", False),
    'm_brisa':    ('historia', "Buscatesoros", "Completa la misión de Brisa.", False),
    'inicio':     ('historia', "El comienzo", "Coge la espada del cofre de tu casa.", False),
    'enigma':     ('historia', "Mente brillante", "Resuelve el enigma de las estatuas a la primera.", False),
    'pruebas':    ('historia', "Digno del Santuario", "Supera el Santuario de las Pruebas.", False),
    'arena_f':    ('historia', "Aprendiz de Kord", "Supera la prueba fácil de Kord.", False),
    'arena_n':    ('historia', "Alumno aventajado", "Supera la prueba normal de Kord.", False),
    'arena_d':    ('historia', "Maestro de armas", "Supera la prueba difícil de Kord.", False),
    'castillo':   ('historia', "Ante las puertas", "Entra en el Castillo de Vortak.", False),
    'luz':        ('historia', "Portador de la luz", "Consigue el Orbe de Luz.", False),
    'vortak':     ('historia', "Fin del Rey Ceniza", "Derrota a Vortak y rescata a Luma.", False),
    'm_bruno':    ('historia', "Escudero de honor", "Completa la misión de Bruno.", False),
    'm_mapi':     ('historia', "Cartógrafo", "Completa la misión de Mapi.", False),
    'amigos':     ('historia', "Amigo de todos", "Completa todas las misiones del valle.", False),
    'subsuelo':   ('historia', "Bajo tierra", "Baja al subsuelo por la trampilla de la plaza.", False),
    'engano':     ('historia', "Has caído en su plan", "Descubre la verdad sobre Luma.", True),
    'verdad':     ('historia', "Lo que de verdad importa", "Vence a la Llama Hueca con la ayuda del pueblo.", True),
    'col_1':      ('coliseo', "Gladiador novato", "Supera 5 rondas en el Coliseo.", False),
    'col_2':      ('coliseo', "Imparable", "Supera 10 rondas en el Coliseo.", False),
    'col_3':      ('coliseo', "Leyenda del Coliseo", "Supera 20 rondas en el Coliseo.", False),
    'br_1':       ('bossrush', "Cazajefes", "Derrota 3 jefes seguidos en Boss Rush.", False),
    'br_2':       ('bossrush', "Rush completo", "Completa el Boss Rush.", False),
    'br_3':       ('bossrush', "Pelea perfecta", "Vence a un jefe del Boss Rush sin recibir ni un golpe.", False),
    # el último: se da solo al tener todos los demás (en cualquier modo)
    'todos':      ('final', "¡Wow, qué viciado!", "Consigue todos los demás logros. ¡Muchas gracias por jugar!", False),
}
SECCIONES_LOGROS = [('historia', 'HISTORIA'), ('coliseo', 'COLISEO'), ('bossrush', 'BOSS RUSH'),
                    ('final', 'EL FINAL')]

# ---- SKINS ----
# 'como' dice cómo se consigue:  ('gratis',)  ('tienda', precio, npc)  ('logro', id_logro)
CATEGORIAS = [('heroe', 'Héroe'), ('espada', 'Espada'), ('flecha', 'Flechas'),
              ('accesorio', 'Accesorio')]
# Las skins fáciles solo cambian colores. Las DIFÍCILES cambian la forma entera:
#   forma (héroe): normal, guerrera, anciano, robot, babosa, caballero, arbolito, espectro, gato
#   cols = 4 colores (principal, borde, secundario, borde secundario)
FORMAS = {'normal': "Aventurero", 'guerrera': "Guerrera", 'anciano': "Anciano sabio",
          'robot': "Robot", 'babosa': "Enemigo: babosa", 'caballero': "Caballero",
          'arbolito': "Árbol", 'espectro': "Espectro", 'gato': "Gato",
          'recta': "Espada", 'ancha': "Mandoble", 'zigzag': "Rayo", 'curva': "Cimitarra",
          'cristal': "Cristal", 'rama': "Rama viva", 'llave': "Llave gigante", 'pez': "Pez",
          'laser': "Láser", 'llama': "Hoja de fuego", 'pluma': "Pluma de fuego",
          'estrella': "Estrella", 'ninguno': "-", 'bufanda': "Bufanda", 'gafas': "Gafas",
          'flor': "Flor", 'cuernos': "Cuernos", 'capa': "Capa", 'alas': "Alas",
          'corona': "Corona", 'aureola': "Aureola"}
SKINS = {
    'heroe': {
        'azul':     dict(nombre="Azul Brisa", forma='normal', cols=('#3b82c4', '#1c3f66', '#3aa655', '#1b5c2c'), como=('gratis',)),
        'rojo':     dict(nombre="Rojo Brasa", forma='normal', cols=('#d4553a', '#6e2314', '#e8a92e', '#7a5410'), como=('gratis',)),
        'violeta':  dict(nombre="Violeta Real", forma='normal', cols=('#7a4fc0', '#3b2468', '#f2d65a', '#7a6410'), como=('tienda', 120, 'ovillo')),
        'noche':    dict(nombre="Capa de Noche", forma='normal', cols=('#2b2f4a', '#12142a', '#7fe7ff', '#2a6b80'), como=('tienda', 200, 'ovillo')),
        'petalo':   dict(nombre="Pétalo", forma='normal', cols=('#d46aa0', '#6e2a4a', '#fff2c0', '#8a7a40'), como=('logro', 'mosaico')),
        'cazador':  dict(nombre="Cazador", forma='normal', cols=('#8a6a3a', '#4a3418', '#c43a3a', '#6a1c1c'), como=('logro', 'cazaplagas')),
        'exploradora': dict(nombre="Exploradora", forma='guerrera', cols=('#4a8a5a', '#1e4a2a', '#c8562a', '#6a2a10'), acento='#e8c13a', como=('logro', 'secreto')),
        'abuelo':   dict(nombre="Abuelo Ámbar", forma='anciano', cols=('#8a5ab0', '#3e2458', '#e0a83a', '#7a5410'), como=('logro', 'rico')),
        'gato':     dict(nombre="Gato Farolero", forma='gato', cols=('#3a6ab0', '#1a3460', '#f0a040', '#8a5010'), como=('logro', 'coop')),
        'raiz':     dict(nombre="Brote de Raigón", forma='arbolito', cols=('#7a5230', '#3a1c10', '#3f9a45', '#174a1c'), como=('logro', 'bosque')),
        'volcanico': dict(nombre="Caballero Volcánico", forma='caballero', cols=('#3a2a2a', '#120a0a', '#ff6a2a', '#8a2a10'), como=('logro', 'fuego')),
        'escarcha': dict(nombre="Espíritu de Escarcha", forma='espectro', cols=('#c8f0ff', '#5aa8c8', '#7fe7ff', '#ffffff'), como=('logro', 'hielo')),
        'valquiria': dict(nombre="Valquiria", forma='guerrera', cols=('#d8dde8', '#5a6478', '#ffe08a', '#a07a20'), acento='#7fe7ff', alas=True, como=('logro', 'tres')),
        'robot':    dict(nombre="Autómata RX-7", forma='robot', cols=('#9aa4b4', '#3a4250', '#4af0ff', '#1a6a80'), como=('logro', 'intacto')),
        'gladiador': dict(nombre="Gladiador", forma='caballero', cols=('#b07a3a', '#5a3a14', '#c43a3a', '#6a1010'), como=('logro', 'col_1')),
        'fantasma': dict(nombre="Fantasma Errante", forma='espectro', cols=('#b8a0e8', '#5a3a8a', '#ff6ad0', '#ffffff'), como=('logro', 'col_2')),
        'titan':    dict(nombre="Titán Dorado", forma='robot', cols=('#e0b83a', '#6a4a10', '#ff4a4a', '#6a1010'), como=('logro', 'col_3')),
        'babosa':   dict(nombre="Babosa Rey", forma='babosa', cols=('#5fcf5a', '#2a6b28', '#ffd54a', '#8a6a10'), corona=True, como=('logro', 'br_1')),
        'gato_nieve': dict(nombre="Gato de las Nieves", forma='gato', cols=('#8fc8e8', '#2a6a8a', '#f4f8ff', '#8aa8c0'), como=('logro', 'm_nilo')),
        'instructora': dict(nombre="Instructora", forma='guerrera', cols=('#c43a3a', '#5a1010', '#2a2a30', '#0a0a10'), acento='#e8c13a', como=('logro', 'arena_d')),
        'guardian': dict(nombre="Guardián de Piedra", forma='caballero', cols=('#8a84a0', '#3a3650', '#c8a0ff', '#5a3a8a'), como=('logro', 'pruebas')),
        'luma':     dict(nombre="Luma, la sabia", forma='guerrera', cols=('#f4f0ff', '#8a7ab0', '#ffe08a', '#a07a20'), acento='#7fe7ff', como=('logro', 'vortak')),
        'alba':     dict(nombre="Caballero del Alba", forma='caballero', cols=('#f0f0f8', '#7a7a90', '#ffd54a', '#8a6a10'), como=('logro', 'm_bruno')),
        'hueca':    dict(nombre="Llama Hueca", forma='guerrera', cols=('#2a1a3a', '#0a0610', '#b88aff', '#4a2a6a'), acento='#7fffd4', como=('logro', 'engano')),
        'pueblo':   dict(nombre="Héroe del Pueblo", forma='normal', cols=('#e8a92e', '#7a5410', '#3aa655', '#1b5c2c'), como=('logro', 'verdad')),
        'rey':      dict(nombre="Rey Ceniza", forma='caballero', cols=('#1a1620', '#05040a', '#ff8a2a', '#8a2a1a'), corona=True, como=('logro', 'br_3')),
    },
    'espada': {
        'acero':   dict(nombre="Acero", forma='recta', hoja='#e8eef5', borde='#6b7a8a', guarda='#c98a2a', destello='#ffffff', como=('gratis',)),
        'dorada':  dict(nombre="Dorada", forma='recta', hoja='#ffe08a', borde='#9a7a20', guarda='#a04030', destello='#fff2b0', como=('tienda', 100, 'yunque')),
        'cristal': dict(nombre="Cristal", forma='recta', hoja='#bff3ff', borde='#4a9ab8', guarda='#6a6a8a', destello='#ffffff', como=('tienda', 160, 'yunque')),
        'sombra':  dict(nombre="Sombra", forma='recta', hoja='#5a4a7a', borde='#20182f', guarda='#9a9aff', destello='#c8b8ff', como=('logro', 'demoledor')),
        'rama':    dict(nombre="Rama de Raigón", forma='rama', hoja='#7a5230', borde='#3a1c10', guarda='#3f9a45', destello='#b8ff9a', como=('logro', 'bosque')),
        'llave':   dict(nombre="Llave Maestra", forma='llave', hoja='#f1c93b', borde='#6b5200', guarda='#f1c93b', destello='#fff2b0', como=('logro', 'secreto')),
        'pez':     dict(nombre="Pez Espada", forma='pez', hoja='#5ab0e8', borde='#1a4a70', guarda='#ffb0c0', destello='#d0f0ff', como=('logro', 'coop')),
        'magma':   dict(nombre="Cimitarra de Magma", forma='curva', hoja='#ff6a2a', borde='#5a1408', guarda='#2a1a1a', destello='#ffd54a', como=('logro', 'fuego')),
        'glacial': dict(nombre="Colmillo Glacial", forma='cristal', hoja='#bff3ff', borde='#3a8ab0', guarda='#e8f8ff', destello='#ffffff', como=('logro', 'hielo')),
        'llama':   dict(nombre="Hoja de la Llama Viva", forma='llama', hoja='#ffe08a', borde='#c84a10', guarda='#7fe7ff', destello='#fff2b0', como=('logro', 'tres')),
        'laser':   dict(nombre="Espada Láser", forma='laser', hoja='#ff4ad0', borde='#ffffff', guarda='#5a5a66', destello='#ffd0f4', como=('logro', 'intacto')),
        'obsidiana': dict(nombre="Hoja de Obsidiana", forma='curva', hoja='#3a2a4a', borde='#120a1a', guarda='#ff8a2a', destello='#c8a0ff', como=('logro', 'm_rocco')),
        'entreno': dict(nombre="Espada de madera", forma='recta', hoja='#c89a5a', borde='#6a4a2a', guarda='#8a5a2a', destello='#ffe8b0', como=('logro', 'arena_n')),
        'juicio':  dict(nombre="Hoja del Juicio", forma='cristal', hoja='#d8b8ff', borde='#5a3a8a', guarda='#ffe08a', destello='#ffffff', como=('logro', 'pruebas')),
        'aurora':  dict(nombre="Hoja de la Aurora", forma='laser', hoja='#ffe94a', borde='#ffffff', guarda='#c8a0ff', destello='#fff8d0', como=('logro', 'vortak')),
        'compartida': dict(nombre="Llama Compartida", forma='llama', hoja='#fff2b0', borde='#d9b24a', guarda='#3aa655', destello='#ffffff', como=('logro', 'verdad')),
        'trueno':  dict(nombre="Rayo", forma='zigzag', hoja='#ffe94a', borde='#8a7a10', guarda='#555555', destello='#fffbd0', como=('logro', 'col_1')),
        'colosal': dict(nombre="Mandoble Colosal", forma='ancha', hoja='#d0d0d8', borde='#4a4a55', guarda='#8a2a2a', destello='#ffffff', como=('logro', 'br_2')),
    },
    'flecha': {
        'madera': dict(nombre="Madera", forma='normal', asta='#e8e0c0', punta='#cfcfcf', como=('gratis',)),
        'plata':  dict(nombre="Plata", forma='normal', asta='#e8eef5', punta='#ffffff', como=('tienda', 60, 'yunque')),
        'brasa':  dict(nombre="Brasa", forma='normal', asta='#ffb347', punta='#ff5a2a', como=('logro', 'arquero')),
        'fenix':  dict(nombre="Pluma de Fénix", forma='pluma', asta='#ff8a2a', punta='#ffe94a', como=('logro', 'fuego')),
        'hielo':  dict(nombre="Esquirla de Hielo", forma='cristal', asta='#bff3ff', punta='#7fe7ff', como=('logro', 'col_2')),
        'luz':    dict(nombre="Flecha de luz", forma='pluma', asta='#ffffff', punta='#fff2b0', como=('logro', 'luz')),
        'oro':    dict(nombre="Estrella Fugaz", forma='estrella', asta='#ffe08a', punta='#ffd54a', como=('logro', 'br_1')),
    },
    'accesorio': {
        'ninguno': dict(nombre="Ninguno", forma='ninguno', como=('gratis',)),
        'bufanda': dict(nombre="Bufanda roja", forma='bufanda', col='#d8404a', como=('tienda', 80, 'ovillo')),
        'gafas':   dict(nombre="Gafas de sol", forma='gafas', col='#111111', como=('tienda', 150, 'ovillo')),
        'flor':    dict(nombre="Flor de Mina", forma='flor', col='#ff8ac0', como=('logro', 'mosaico')),
        'cuernos': dict(nombre="Cuernos de magma", forma='cuernos', col='#2a1a1a', como=('logro', 'fuego')),
        'capa':    dict(nombre="Capa de escarcha", forma='capa', col='#7fc8f0', como=('logro', 'hielo')),
        'alas':    dict(nombre="Alas de luz", forma='alas', col='#fff2b0', como=('logro', 'tres')),
        'corona':  dict(nombre="Corona del campeón", forma='corona', col='#f1c93b', como=('logro', 'br_2')),
        'laurel':  dict(nombre="Corona de laurel", forma='corona', col='#6ac85a', como=('logro', 'enigma')),
        'capa_heroe': dict(nombre="Capa de héroe", forma='capa', col='#c43a3a', como=('logro', 'amigos')),
        'aureola': dict(nombre="Aureola", forma='aureola', col='#ffe94a', como=('logro', 'intacto')),
        'leyenda': dict(nombre="Aureola de leyenda", forma='aureola', col='#d07aff', como=('logro', 'todos')),
    },
}
AVISO_SKIN = "Solo es una skin: no da más daño, vida ni velocidad."
SKIN_INICIAL = [dict(heroe='azul', espada='acero', flecha='madera', accesorio='ninguno'),  # J1
                dict(heroe='rojo', espada='acero', flecha='madera', accesorio='ninguno')]  # J2

# ---- MISIONES del poblado (se guardan en la partida) ----
# evento: qué cuenta para la misión ('vasija' = romper vasijas, 'enemigo' = derrotar enemigos)
MISIONES = {
    'mosaico': {
        'npc': 'mina', 'nombre': "El mosaico de Mina", 'evento': 'vasija', 'meta': 10,
        'logro': 'mosaico', 'monedas': 25,
        'oferta': [("Mina", "¡Hola! Hago mosaicos con trozos de cerámica, pero me he quedado sin material."),
                   ("Mina", "¿Podrías romper 10 vasijas por ahí? Con esos trozos me apaño. ¡Te pagaré!")],
        'pendiente': "Llevas {n} de {meta} vasijas rotas. ¡Sigue así!",
        'lista': [("Mina", "¡Cuántos trozos! Mi mosaico va a quedar precioso."),
                  ("Mina", "Toma 25 monedas por las molestias.")],
        'hecha': "Mi mosaico ya brilla en la plaza. ¡Gracias!"},
    'plagas': {
        'npc': 'gaspar', 'nombre': "Plaga en los caminos", 'evento': 'enemigo', 'meta': 12,
        'logro': 'cazaplagas', 'monedas': 40,
        'oferta': [("Gaspar", "Soy el farolero del poblado. Desde que Vortak cubrió el valle de ceniza, "
                              "los bichos andan sueltos."),
                   ("Gaspar", "Derrota a 12 de esas criaturas y los caminos volverán a ser seguros.")],
        'pendiente': "Llevas {n} de {meta} criaturas. Ánimo.",
        'lista': [("Gaspar", "¡Los caminos están más tranquilos! Eres valiente de verdad."),
                  ("Gaspar", "Aquí tienes 40 monedas y mi agradecimiento.")],
        'hecha': "Los farolillos vuelven a encenderse gracias a ti."},
    # ---- misiones de las Cavernas de Fuego ----
    'carbon': {
        'npc': 'rocco', 'nombre': "Carbón del volcán", 'evento': 'vasija', 'mazmorra': 2,
        'meta': 8, 'logro': 'm_rocco', 'monedas': 30,
        'oferta': [("Rocco", "¡Ey, forastero! Soy Rocco, herrero y minero. Mi fragua se apaga..."),
                   ("Rocco", "En las Cavernas de Fuego las vasijas guardan carbón de lava. Rompe 8 "
                             "y te haré una espada que no has visto nunca.")],
        'pendiente': "Llevas {n} de {meta} vasijas de las Cavernas de Fuego.",
        'lista': [("Rocco", "¡Este carbón arde como el sol! Mira lo que he forjado..."),
                  ("Rocco", "La Hoja de Obsidiana es tuya. Y toma 30 monedas para el camino.")],
        'hecha': "Mi fragua no se había visto tan viva en años. ¡Gracias!"},
    'escamas': {
        'npc': 'salvia', 'nombre': "Escamas de salamandra", 'evento': 'jefe', 'mazmorra': 2,
        'meta': 1, 'logro': 'm_salvia', 'monedas': 100,
        'oferta': [("Salvia", "Soy Salvia, alquimista. Para mi poción de valor necesito una escama "
                              "de Brasaurio, la salamandra del volcán."),
                   ("Salvia", "Derrótala y tráeme una. Te pagaré 100 monedas, ¡palabra de alquimista!")],
        'pendiente': "Brasaurio vive al fondo de las Cavernas de Fuego. Cuidado con su coraza.",
        'lista': [("Salvia", "¡Una escama auténtica! Todavía está caliente..."),
                  ("Salvia", "Aquí tienes tus 100 monedas. Has sido muy valiente.")],
        'hecha': "Mi poción de valor burbujea de maravilla."},
    # ---- misiones del Palacio de Hielo ----
    'esquirlas': {
        'npc': 'nilo', 'nombre': "Esquirlas heladas", 'evento': 'enemigo', 'mazmorra': 3,
        'meta': 10, 'logro': 'm_nilo', 'monedas': 30,
        'oferta': [("Nilo", "Brrr... Soy Nilo, pescador. Desde que el Palacio de Hielo despertó, "
                            "el lago está siempre congelado."),
                   ("Nilo", "Derrota a 10 criaturas del Palacio y el hielo se aflojará. Te daré mi "
                            "viejo abrigo de gato... ¡abriga muchísimo!")],
        'pendiente': "Llevas {n} de {meta} criaturas del Palacio de Hielo.",
        'lista': [("Nilo", "¡El lago se ha deshelado un poco! Ya pican los peces."),
                  ("Nilo", "Toma mi abrigo de Gato de las Nieves y 30 monedas.")],
        'hecha': "Hoy he pescado tres truchas. ¡Gracias!"},
    'colgante': {
        'npc': 'brisa', 'nombre': "El colgante de Brisa", 'evento': 'gruta', 'mazmorra': 3,
        'meta': 1, 'logro': 'm_brisa', 'monedas': 80,
        'oferta': [("Brisa", "Me llamo Brisa. Fui a jugar al Palacio de Hielo y perdí mi colgante "
                             "en forma de corazón..."),
                   ("Brisa", "Cayó en una gruta escondida detrás de una pared agrietada. ¿Me lo "
                             "encuentras? Te daré mis ahorros: ¡80 monedas!")],
        'pendiente': "Mi colgante está en una gruta escondida del Palacio de Hielo... detrás de "
                     "una pared con grietas.",
        'lista': [("Brisa", "¡Mi colgante! ¡Lo has encontrado!"),
                  ("Brisa", "Toma mis 80 monedas. Y quédate su poder: ya lo has notado, ¿verdad?")],
        'hecha': "¡Ya no me separo de mi colgante nunca más!"},
    # ---- misiones del Castillo de Vortak ----
    'escudos': {
        'npc': 'bruno', 'nombre': "Escudos de ceniza", 'evento': 'caballero', 'mazmorra': 5,
        'meta': 6, 'logro': 'm_bruno', 'monedas': 50,
        'oferta': [("Bruno", "Fui capitán de la guardia del valle... hasta que los Caballeros de "
                             "Ceniza nos echaron del castillo."),
                   ("Bruno", "Derrota a 6 de ellos. Ojo: paran los golpes de frente. Rodéalos, "
                             "o usa bombas y fuego.")],
        'pendiente': "Llevas {n} de {meta} Caballeros de Ceniza.",
        'lista': [("Bruno", "¡Ja! Seis caballeros. Ni yo en mis mejores tiempos."),
                  ("Bruno", "Ponte mi vieja armadura del Alba. Y toma 50 monedas.")],
        'hecha': "Algún día volveré a patrullar esos pasillos... gracias a ti."},
    'mapa': {
        'npc': 'mapi', 'nombre': "El mapa del castillo", 'evento': 'mapa', 'mazmorra': 5,
        'meta': 1, 'logro': 'm_mapi', 'monedas': 120,
        'oferta': [("Mapi", "Soy Mapi, cartógrafa de la Resistencia. Nadie ha dibujado nunca el "
                            "castillo entero."),
                   ("Mapi", "Visita TODAS sus salas, hasta las secretas, y te pagaré 120 monedas.")],
        'pendiente': "Aún te faltan salas del castillo por visitar. ¡Hay una secreta!",
        'lista': [("Mapi", "¡Con esto el mapa está completo! Mira qué bonito ha quedado."),
                  ("Mapi", "Toma tus 120 monedas, explorador.")],
        'hecha': "Tu mapa ya está colgado en la tienda de la Resistencia."},
}

# Modos de juego: (clave, nombre, ¿ya disponible?)
MODOS = [('historia', 'Historia', True), ('coliseo', 'Coliseo', True),
         ('bossrush', 'Boss Rush', True)]

# ---- COLISEO: retos que se van turnando (cada 5 rondas, un campeón) ----
RETOS = {
    'duelo':    ("Duelo", "Derrota a todos los rivales"),
    'aguanta':  ("¡Aguanta!", "Sobrevive hasta que acabe el tiempo"),
    'punteria': ("Puntería", "Derriba todas las dianas a tiempo"),
    'vasijas':  ("Vasijas", "Rompe todas las vasijas a tiempo"),
    'campeon':  ("Campeón", "¡Vence al campeón del Coliseo!"),
}
# ---- BOSS RUSH: (mazmorra, sala del jefe) en orden ----
RUSH = [(1, (1, 0)), (2, (1, 0)), (3, (1, 0)), (4, (1, 0)), (5, (2, 0)), (6, (1, 0))]

# Controles. Con 1 jugador se usa todo el teclado; con 2 jugadores cada uno tiene el suyo.
#   mov = tecla -> dirección, atk = espada, obj = usar objeto, prev/sig = cambiar objeto
CONTROLES = {
    1: [dict(mov={'w': 'N', 'up': 'N', 's': 'S', 'down': 'S', 'a': 'W', 'left': 'W',
                  'd': 'E', 'right': 'E'},
             atk=('j', 'space'), obj=('k',), prev=('q',), sig=('e',))],
    2: [dict(mov={'w': 'N', 's': 'S', 'a': 'W', 'd': 'E'},
             atk=('f', 'space'), obj=('g',), prev=('q',), sig=('e',)),
        dict(mov={'up': 'N', 'down': 'S', 'left': 'W', 'right': 'E'},
             atk=('p',), obj=('o',), prev=(), sig=('minus', 'slash'))],
}


# ============================================================================
# 3. UTILIDADES
# ============================================================================
class Obj:
    """Contenedor genérico: guarda como atributos todo lo que le pasemos.
    Lo usamos para enemigos, vasijas, bloques, flechas... (Obj(x=1, y=2) -> o.x, o.y)"""
    def __init__(self, **datos):
        self.__dict__.update(datos)


class Jug:
    """Un jugador (héroe) con sus PROPIOS datos: vida, monedas, objetos, posición..."""
    def __init__(self, idx):
        self.idx = idx                       # 0 = jugador 1, 1 = jugador 2
        self.w = self.h = 18                 # tamaño de su "caja" de colisión
        self.x = self.y = 0.0
        self.corazones = 3                   # corazones máximos
        self.vida = 6                        # vida en MEDIOS corazones
        self.monedas = self.flechas = self.bombas = 0
        self.objetos = []                    # 'bombas', 'arco'...
        self.sel = 0                         # objeto seleccionado
        self.vivo = True
        self.cara = 'S'
        self.inv = 0                         # invulnerabilidad tras un golpe
        self.espada_t = 0
        self.kbx = self.kby = 0.0
        self.kbt = 0
        self.anim = 0
        self.moviendo = False
        self.empuje_t = 0
        self.cd_flecha = 0
        self.golpeados = set()
        self.gancho = None                   # el gancho mientras está en el aire
        self.cd_vara = 0                     # pequeña espera entre bolas de fuego
        self.cargas_vara = 3                 # bolas de fuego disponibles (máximo 3)
        self.ultima_baldosa = None           # casilla pisada (puzle de baldosas)
        self.t_recarga = 0                   # cuenta para recargar una bola
        self.cd_luz = 0                      # espera del Orbe de Luz


def clave(sala):
    """Convierte la sala (2, 3) en el texto '2,3' (sirve para guardar en JSON)."""
    return "%d,%d" % (sala[0], sala[1])


def clave_puerta(a, b):
    """Nombre único de la puerta entre dos salas (igual desde ambos lados)."""
    return "|".join(sorted([clave(a), clave(b)]))


def dir_de(a, b):
    """Dirección (N/S/E/W) que hay que seguir para ir de la sala a a la sala b."""
    return {(0, -1): 'N', (0, 1): 'S', (-1, 0): 'W', (1, 0): 'E'}[(b[0] - a[0], b[1] - a[1])]


def preparar_mazmorra(dg):
    """Calcula, para cada sala, qué puertas tiene y de qué tipo."""
    salas = dg.get('salas')
    if not salas:
        return
    dg['puertas'] = {s: {} for s in salas}
    for conexion in dg.get('conexiones', []):
        a, b, tipo = conexion[0], conexion[1], conexion[2]
        dueno = clave(conexion[3]) if len(conexion) > 3 else clave(a)
        ck = clave_puerta(a, b)
        d = dir_de(a, b)
        dg['puertas'][a][d] = {'tipo': tipo, 'otro': b, 'clave': ck, 'dueno': dueno}
        dg['puertas'][b][OPUESTA[d]] = {'tipo': tipo, 'otro': a, 'clave': ck, 'dueno': dueno}
    for sala, d in dg.get('salidas', {}).items():
        dg['puertas'][sala][d] = {'tipo': 'salida', 'otro': None, 'clave': '', 'dueno': ''}


for _dg in MAZMORRAS.values():
    preparar_mazmorra(_dg)


def estado_vacio():
    """Estado inicial de una mazmorra (lo que se guarda en el JSON)."""
    return {'descubiertas': set(), 'puertas': set(), 'limpias': set(),
            'resueltas': set(), 'recogidos': set(), 'rotas': set(), 'derretidos': set(),
            'muertos': set(), 'color': 0, 'fallos_enigma': 0, 'enigma': '',
            'vacia': False,          # subsuelo: ya viste que al fondo no había nadie
            'llaves': 0, 'llave_jefe': False}


def solapan(ax, ay, aw, ah, bx, by, bw, bh):
    """¿Se tocan dos rectángulos? (dados por centro, ancho y alto)"""
    return abs(ax - bx) * 2 < aw + bw and abs(ay - by) * 2 < ah + bh


def mezclar(c1, c2, t):
    """Mezcla dos colores '#rrggbb' (t=0 da c1, t=1 da c2)."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def aclarar(c, t):
    return mezclar(c, '#ffffff', t)


def oscurecer(c, t):
    return mezclar(c, '#000000', t)


def parse_usuario(argv):
    """Lee --usuario NOMBRE (o --usuario=NOMBRE) de la línea de comandos."""
    nombre = None
    for i, a in enumerate(argv):
        if a == '--usuario' and i + 1 < len(argv):
            nombre = argv[i + 1]
        elif a.startswith('--usuario='):
            nombre = a.split('=', 1)[1]
    nombre = (nombre or '').strip()
    return nombre if nombre else 'invitado'


def nombre_seguro(nombre):
    """Quita caracteres raros para usar el nombre en un archivo."""
    return re.sub(r'[^A-Za-z0-9_\-]', '_', nombre) or 'invitado'


# ============================================================================
# 4. LA CLASE PRINCIPAL DEL JUEGO
# ============================================================================
class Juego:
    def __init__(self, raiz, usuario):
        self.raiz = raiz
        self.usuario = usuario
        raiz.title("Mazmorras - El Rey Ceniza")
        raiz.resizable(False, False)
        self.cv = tk.Canvas(raiz, width=VENT_W, height=VENT_H, bg='black', highlightthickness=0)
        self.cv.pack()

        # ---- teclado ----
        self.teclas = set()        # teclas que están pulsadas ahora mismo
        self.pend = {}             # liberaciones pendientes (ver al_soltar)
        self.pulsaciones = []      # teclas recién pulsadas (una vez por pulsación)
        raiz.bind('<KeyPress>', self.al_pulsar)
        raiz.bind('<KeyRelease>', self.al_soltar)
        raiz.bind('<FocusOut>', lambda ev: self.teclas.clear())
        raiz.protocol('WM_DELETE_WINDOW', self.cerrar)

        # ---- archivos de guardado: partidas/mazmorras_NOMBRE.json (ver calcular_ruta) ----
        self.carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'partidas')
        self.modo = 'historia'
        self.nj = 1                          # número de jugadores (1 o 2)
        self.ctl = CONTROLES[1]
        self.calcular_ruta()
        self.cargar_perfil()                 # logros y skins del usuario
        self.cola_logros = []                # avisos de logros pendientes de mostrar
        self.comprobar_todos()               # por si ya los tenías todos de antes
        self.vol_estado = 'modo'             # a dónde volver al salir de Logros/Skins
        self.msg_ui = ('', 0)
        self.logros_tab = self.logros_scroll = 0
        self.sk_cat = self.sk_idx = self.sk_slot = 0
        self.tskin_npc, self.tskin_j, self.tskin_idx = 'ovillo', None, 0

        # ---- estado general ----
        self.cerrado = False
        self.estado = 'modo'       # modo, jug, menu, confirmar, prox, juego, pausa, dialogo, tienda, muerte
        self.modo_idx = 0
        self.jug_idx = 0
        self.menu_idx = 0
        self.tienda_j = None
        self.pausa_idx = 0
        self.tienda_idx = 0
        self.frame = 0
        self.dialogo = []
        self.dlg_i = 0
        self.tras_dialogo = None
        self.aviso = ('', 0)
        self.reiniciar_datos()
        self.reloj = time.time()
        self.acum = 0.0
        self.bucle()

    # ------------------------------------------------------------------
    # DATOS DE LA PARTIDA
    # ------------------------------------------------------------------
    def reiniciar_datos(self):
        """Pone todo el progreso a cero (partida nueva)."""
        self.jugs = [Jug(i) for i in range(self.nj)]
        self.superadas = []                # mazmorras superadas (compartido)
        self.misiones = {}                 # estado de las misiones del poblado
        self.corazones_cogidos = set()     # contenedores de corazón ya cogidos (no se repiten)
        self.tiene_espada = False          # la espada está en el cofre de casa
        self.esc = None                    # escena en curso (final, traición, pueblo)
        self.escena_pendiente = ''         # escena que debe empezar en cuanto se pueda
        self.historia = {}                 # giros del guion: {'traicion': True...}
        self.oscuro = False                # sala a oscuras (última fase de la Llama Hueca)
        self.arena = None                  # prueba de oleadas de Kord en curso
        self.orbe_cd = 0
        self.reto = None                   # reto del Coliseo en curso
        self.coli = None                   # partida del Coliseo
        self.rush = None                   # partida del Boss Rush
        self.estados = {str(k): estado_vacio() for k in MAZMORRAS}
        self.mid = 0
        self.dg = MAZMORRAS[0]
        self.est = self.estados['0']
        self.choque_bloque = None
        self.vacia_mundo()
        self.colocar_jugadores(7 * T + 16, 8 * T + 16)

    def vacia_mundo(self):
        self.enemigos, self.vasijas, self.bloques = [], [], []
        self.npcs, self.portales, self.drops = [], [], []
        self.flechas_vol, self.semillas = [], []
        self.bolas, self.caidas = [], []     # bolas de fuego (vara) y carámbanos que caen
        self.ondas = []                      # ondas del Orbe de Luz
        self.oscuro = False
        self.sin_dano = False                # para el logro «Intocable»
        self.bombas_act, self.explosiones, self.particulas = [], [], []
        self.antorchas, self.interruptores = {}, []
        self.baldosas = {}                   # puzle de baldosas: casilla -> pisadas que faltan
        self.baldosas_ini = {}
        self.trampa_activa = False
        self.grid = [list("#" * COLS) for _ in range(FILAS)]
        self.puertas = {}
        self.sala = (0, 0)
        self.sk = '0,0'
        self.sdef = {}

    def calcular_ruta(self):
        """Cada modo y cada número de jugadores tiene su propio archivo de guardado.
        Historia 1 jugador: mazmorras_NOMBRE.json   (el que espera tu lanzador)
        Historia 2 jugadores: mazmorras_NOMBRE_2j.json"""
        sufijo = ''
        if self.modo != 'historia':
            sufijo += '_' + self.modo
        if self.nj == 2:
            sufijo += '_2j'
        self.ruta = os.path.join(self.carpeta, 'mazmorras_%s%s.json'
                                 % (nombre_seguro(self.usuario), sufijo))
        self.hay_partida = os.path.exists(self.ruta)

    # ------------------------------------------------------------------
    # PERFIL DEL USUARIO: logros y skins (común a todos los modos y partidas)
    # ------------------------------------------------------------------
    def cargar_perfil(self):
        self.ruta_perfil = os.path.join(self.carpeta, 'mazmorras_%s_perfil.json'
                                        % nombre_seguro(self.usuario))
        self.perfil = {'logros': [], 'comprados': {c: [] for c, _ in CATEGORIAS},
                       'equipado': [dict(e) for e in SKIN_INICIAL], 'records': {},
                       'banco': {}}
        try:
            with open(self.ruta_perfil, encoding='utf-8') as f:
                d = json.load(f)
            self.perfil['logros'] = [l for l in d.get('logros', []) if l in LOGROS]
            rec = d.get('records', {})
            if isinstance(rec, dict):
                self.perfil['records'] = {k: int(v) for k, v in rec.items()
                                          if isinstance(v, (int, float))}
            banco = d.get('banco', {})        # monedas de los modos para la Historia
            if isinstance(banco, dict):
                for k in ('1j', '2j'):
                    v = banco.get(k)
                    if isinstance(v, list):
                        self.perfil['banco'][k] = [max(0, int(n)) for n in v[:2]
                                                   if isinstance(n, (int, float))]
            for c, _ in CATEGORIAS:
                self.perfil['comprados'][c] = [x for x in d.get('comprados', {}).get(c, [])
                                               if x in SKINS[c]]
            for i, eq in enumerate(d.get('equipado', [])[:2]):
                for c, _ in CATEGORIAS:
                    if eq.get(c) in SKINS[c]:
                        self.perfil['equipado'][i][c] = eq[c]
        except (OSError, ValueError, AttributeError, TypeError):
            pass

    def guardar_perfil(self):
        try:
            os.makedirs(self.carpeta, exist_ok=True)
            tmp = self.ruta_perfil + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(self.perfil, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.ruta_perfil)
        except OSError as err:
            print("No se pudo guardar el perfil:", err)

    def ingresar_monedas(self):
        """Coliseo / Boss Rush: las monedas cogidas pasan al banco del perfil.
        Devuelve cuántas se han ingresado en total."""
        clave_b = '%dj' % self.nj
        banco = self.perfil['banco'].setdefault(clave_b, [])
        total = 0
        for i, j in enumerate(self.jugs):
            while len(banco) <= i:
                banco.append(0)
            banco[i] += j.monedas
            total += j.monedas
            j.monedas = 0
        return total

    def cobrar_banco(self):
        """Historia: suma a cada héroe las monedas que ganó en los otros modos."""
        banco = self.perfil['banco'].get('%dj' % self.nj, [])
        total = 0
        for i, j in enumerate(self.jugs):
            if i < len(banco) and banco[i] > 0:
                cabe = min(banco[i], 999 - j.monedas)   # lo que no cabe sigue en el banco
                j.monedas += cabe
                banco[i] -= cabe
                total += cabe
        if total:
            self.guardar()
            self.guardar_perfil()
            self.avisar("+%d monedas del Coliseo y el Boss Rush" % total, 150)

    def tiene_skin(self, cat, sid):
        como = SKINS[cat][sid]['como']
        if como[0] == 'gratis':
            return True
        if como[0] == 'tienda':
            return sid in self.perfil['comprados'][cat]
        return como[1] in self.perfil['logros']

    def skin_de(self, j, cat):
        """Skin equipada por el jugador j (un Jug o su número 0/1)."""
        i = j if isinstance(j, int) else j.idx
        sid = self.perfil['equipado'][i][cat]
        if sid not in SKINS[cat] or not self.tiene_skin(cat, sid):
            sid = SKIN_INICIAL[i][cat]
        return sid

    def premios_logro(self, lid):
        """Lista de skins que da un logro."""
        res = []
        for c, nom_c in CATEGORIAS:
            for sid, sk in SKINS[c].items():
                if sk['como'] == ('logro', lid):
                    res.append(sk['nombre'])
        return res

    def logro(self, lid):
        """Desbloquea un logro (si no lo tenías) y lo anuncia."""
        if lid not in LOGROS or lid in self.perfil['logros']:
            return
        if LOGROS[lid][0] == 'historia' and self.modo != 'historia':
            return
        self.perfil['logros'].append(lid)
        self.guardar_perfil()
        premios = self.premios_logro(lid)
        texto = ("Skin desbloqueada: " + ", ".join(premios)) if premios else LOGROS[lid][2]
        self.cola_logros.append([LOGROS[lid][1], texto, 260])
        self.comprobar_todos()

    def comprobar_todos(self):
        """Si ya tienes todos los logros, te da el último: «¡Wow, qué viciado!»."""
        if 'todos' in self.perfil['logros']:
            return
        if all(l in self.perfil['logros'] for l in LOGROS if l != 'todos'):
            self.logro('todos')
            self.cola_logros.append(["¡Muchas gracias por jugar!", "Lo has conseguido TODO. ¡Eres una leyenda!", 300])

    def descripcion_skin(self, cat, sid):
        c = SKINS[cat][sid]['como']
        if c[0] == 'gratis':
            return "Skin básica: siempre disponible."
        if c[0] == 'tienda':
            return "Se compra en el Poblado, en la %s, por %d monedas." % (NOMBRES_TIENDA[c[2]], c[1])
        modo, nombre, desc, secreto = LOGROS[c[1]]
        if secreto and c[1] not in self.perfil['logros']:
            return "Se consigue con un logro secreto."
        extra = ""
        return "Logro «%s»: %s%s" % (nombre, desc, extra)

    def evento(self, tipo):
        """Algo ha pasado (romper una vasija, derrotar un enemigo...): avanza las misiones."""
        for mid_, m in MISIONES.items():
            st = self.misiones.get(mid_)
            if st and st['estado'] == 'activa' and m['evento'] == tipo and \
                    m.get('mazmorra') in (None, self.mid):
                st['prog'] += 1
                if st['prog'] >= m['meta']:
                    st['estado'] = 'lista'
                    self.avisar("¡Misión «%s» lista! Habla con %s" % (m['nombre'],
                                                                     NOMBRES_NPC[m['npc']]), 240)

    def marca_mision(self, npc):
        """'!' si el NPC tiene una misión nueva, '?' si ya puedes entregarla."""
        for mid_, m in MISIONES.items():
            if m['npc'] == npc:
                st = self.misiones.get(mid_)
                if st is None:
                    return '!'
                if st['estado'] == 'lista':
                    return '?'
        return None

    def hablar_mision(self, npc, j):
        nombre = NOMBRES_NPC[npc]
        mid_ = next((k for k, m in MISIONES.items() if m['npc'] == npc), None)
        if mid_ is None:
            self.hablar([(nombre, "¡Buenos días!")])
            return
        m = MISIONES[mid_]
        st = self.misiones.get(mid_)
        if st is None:
            st = self.misiones[mid_] = {'estado': 'activa', 'prog': 0}
            if self.mision_ya_cumplida(m):                 # ¡ya lo habías hecho antes!
                st['estado'], st['prog'] = 'lista', m['meta']
                self.guardar()
                self.hablar(m['oferta'] + [(nombre, "¿Cómo? ¿Que ya lo has hecho? ¡Déjame ver!")]
                            + m['lista'], despues=lambda: self.entregar(mid_, j))
                return
            self.guardar()
            self.hablar(m['oferta'], despues=lambda: self.avisar(
                "Misión aceptada: «%s»" % m['nombre'], 180))
        elif st['estado'] == 'activa':
            self.hablar([(nombre, m['pendiente'].format(n=st['prog'], meta=m['meta']))])
        elif st['estado'] == 'lista':
            self.hablar(m['lista'], despues=lambda: self.entregar(mid_, j))
        else:
            self.hablar([(nombre, m['hecha'])])

    def entregar(self, mid_, j):
        """Da la recompensa de una misión: monedas y un logro (que puede traer skins)."""
        m = MISIONES[mid_]
        st = self.misiones[mid_]
        if st['estado'] == 'hecha':
            return
        st['estado'] = 'hecha'
        j.monedas = min(999, j.monedas + m['monedas'])
        self.guardar()
        self.logro(m['logro'])
        if all(self.misiones.get(k, {}).get('estado') == 'hecha' for k in MISIONES):
            self.logro('amigos')

    def mision_ya_cumplida(self, m):
        """Misiones de 'una vez' que pudiste completar antes de que te las pidieran."""
        if m['evento'] == 'jefe':
            return m['mazmorra'] in self.superadas
        if m['evento'] == 'gruta':
            return '0,3:corazon_cont' in self.estados['3']['recogidos']
        if m['evento'] == 'mapa':
            return all(clave(sa) in self.estados['5']['descubiertas'] for sa in SALAS_CASTILLO)
        return False

    def datos_jugador(self, j):
        return {'corazones': j.corazones, 'vida': j.vida, 'monedas': j.monedas,
                'flechas': j.flechas, 'bombas': j.bombas, 'objetos': j.objetos,
                'objeto_sel': j.sel, 'x': round(j.x, 1), 'y': round(j.y, 1)}

    def guardar(self):
        """Escribe el progreso en la carpeta partidas/ (los modos Coliseo y Boss Rush no
        guardan partida: solo récords y logros en el perfil)."""
        if self.modo != 'historia':
            return
        try:
            os.makedirs(self.carpeta, exist_ok=True)
            est_json = {}
            for k, e in self.estados.items():
                est_json[k] = {c: (sorted(v) if isinstance(v, set) else v) for c, v in e.items()}
            jug = [self.datos_jugador(j) for j in self.jugs]
            datos = {
                'version': 2, 'usuario': self.usuario, 'modo': self.modo,
                'num_jugadores': self.nj,
                'jugadores': jug,          # datos propios de cada jugador
                'superadas': self.superadas,
                'ubicacion': {'mazmorra': self.mid, 'sala': clave(self.sala),
                              'x': jug[0]['x'], 'y': jug[0]['y']},
                'tiene_espada': self.tiene_espada,
                'historia': self.historia,
                'estados': est_json,
                'misiones': self.misiones,
                'corazones_cogidos': sorted(self.corazones_cogidos),
            }
            for k in ('corazones', 'vida', 'monedas', 'flechas', 'bombas', 'objetos',
                      'objeto_sel'):          # copia del jugador 1 (formato antiguo)
                datos[k] = jug[0][k]
            if self.mid == 0 and self.sala == (3, 0):      # en plena prueba: guarda junto a Kord
                datos['ubicacion'] = {'mazmorra': 0, 'sala': '2,0', 'x': 7 * T + 16, 'y': 7 * T + 16}
                for p in jug:
                    p['x'], p['y'] = 7 * T + 16, 7 * T + 16
            tmp = self.ruta + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(datos, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.ruta)       # reemplazo "atómico": no se corrompe
            self.hay_partida = True
        except OSError as err:
            print("No se pudo guardar la partida:", err)

    def cargar(self):
        """Lee el JSON y devuelve True si pudo continuar la partida."""
        try:
            with open(self.ruta, encoding='utf-8') as f:
                d = json.load(f)
        except (OSError, ValueError):
            return False
        try:
            self.reiniciar_datos()
            u = d.get('ubicacion', {})
            lista = d.get('jugadores')
            if not isinstance(lista, list) or not lista:      # partida del formato antiguo
                p = {k: d[k] for k in ('corazones', 'vida', 'monedas', 'flechas', 'bombas',
                                       'objetos', 'objeto_sel') if k in d}
                p['x'], p['y'] = u.get('x'), u.get('y')
                lista = [p]
            for i, j in enumerate(self.jugs):
                p = lista[i] if i < len(lista) else {}
                j.corazones = int(p.get('corazones', 3))
                j.vida = int(p.get('vida', j.corazones * 2))
                if j.vida <= 0:
                    j.vida = max(2, j.corazones)
                j.monedas = int(p.get('monedas', 0))
                j.flechas = int(p.get('flechas', 0))
                j.bombas = int(p.get('bombas', 0))
                j.objetos = [o for o in p.get('objetos', []) if o in NOMBRES_OBJETO]
                j.sel = int(p.get('objeto_sel', 0))
            self.superadas = list(d.get('superadas', []))
            self.tiene_espada = bool(d.get('tiene_espada', True))   # partidas antiguas: ya la tienen
            h = d.get('historia', {})
            self.historia = {k: bool(v) for k, v in h.items()} if isinstance(h, dict) else {}
            for k, v in d.get('misiones', {}).items():
                if k in MISIONES and isinstance(v, dict):
                    self.misiones[k] = {'estado': str(v.get('estado', 'activa')),
                                        'prog': int(v.get('prog', 0))}
            for k, e in d.get('estados', {}).items():
                if k in self.estados:
                    base = estado_vacio()
                    for campo, valor in e.items():
                        if campo in base:
                            base[campo] = set(valor) if isinstance(base[campo], set) else valor
                    self.estados[k] = base
            self.corazones_cogidos = set(str(k) for k in d.get('corazones_cogidos', []))
            for k, e in self.estados.items():          # partidas antiguas: los ya cogidos
                for rec in e['recogidos']:
                    if rec.endswith(':corazon_cont'):
                        self.corazones_cogidos.add('%s:%s' % (k, rec))
            self.corregir_corazones()
            for n in MAZMORRAS:
                self.limitar_llaves(n)
            mid = int(u.get('mazmorra', 0))
            if mid not in MAZMORRAS or 'salas' not in MAZMORRAS[mid]:
                mid = 0
            gx, gy = [int(v) for v in str(u.get('sala', '0,0')).split(',')]
            dg = MAZMORRAS[mid]
            if (gx, gy) not in dg['salas']:
                gx, gy = dg['inicio']
            self.entrar_en(mid, (gx, gy), 7 * T + 16, 8 * T + 16)
            for i, j in enumerate(self.jugs):                 # posición guardada de cada uno
                p = lista[i] if i < len(lista) else {}
                try:
                    x, y = float(p['x']), float(p['y'])
                except (KeyError, ValueError, TypeError):
                    continue
                if not self.colisiona(x, y, 18, 18, True, None):
                    j.x, j.y = x, y
            return True
        except (ValueError, KeyError, TypeError):
            return False

    def cerrar(self):
        if self.modo != 'historia' and (self.coli or self.rush):
            self.ingresar_monedas()             # no se pierden las monedas del modo
            self.guardar_perfil()
        if self.estado in ('juego', 'pausa', 'dialogo', 'tienda'):
            self.guardar()
        self.cerrado = True
        self.raiz.destroy()

    # ------------------------------------------------------------------
    # TECLADO
    # ------------------------------------------------------------------
    def al_pulsar(self, ev):
        k = ev.keysym.lower()
        if k in self.pend:                       # era solo la repetición automática
            self.raiz.after_cancel(self.pend.pop(k))
        if k not in self.teclas:
            self.teclas.add(k)
            self.pulsaciones.append(k)

    def al_soltar(self, ev):
        # En Linux, mantener una tecla pulsada genera "soltar + pulsar" muy seguidos.
        # Por eso esperamos 30 ms antes de dar la tecla por soltada de verdad.
        k = ev.keysym.lower()
        if k in self.pend:
            self.raiz.after_cancel(self.pend[k])
        self.pend[k] = self.raiz.after(30, lambda: self.soltar_real(k))

    def soltar_real(self, k):
        self.teclas.discard(k)
        self.pend.pop(k, None)

    def dir_pulsada(self, j):
        """Dirección que está pidiendo el jugador j con sus teclas."""
        mov = self.ctl[j.idx]['mov']
        dx = dy = 0
        for k in self.teclas:
            d = mov.get(k)
            if d:
                dx += VEC[d][0]
                dy += VEC[d][1]
        return max(-1, min(1, dx)), max(-1, min(1, dy))

    # ------------------------------------------------------------------
    # BUCLE PRINCIPAL
    # ------------------------------------------------------------------
    def bucle(self):
        if self.cerrado:
            return
        ahora = time.time()
        self.acum += min(ahora - self.reloj, 0.1)
        self.reloj = ahora
        pasos = 0
        while self.acum >= PASO and pasos < 5:      # lógica a ritmo fijo (60 Hz)
            self.paso_logica()
            if self.cerrado:
                return
            self.acum -= PASO
            pasos += 1
        if pasos == 5:
            self.acum = 0
        if pasos:
            self.dibujar()
        self.raiz.after(8, self.bucle)

    def paso_logica(self):
        pul, self.pulsaciones = self.pulsaciones, []
        self.frame += 1
        if self.frame % 120 == 0:                  # cada 2 s: ¿ya los tienes todos?
            self.comprobar_todos()
        if self.cola_logros:                       # el aviso de logro se va gastando
            self.cola_logros[0][2] -= 1
            if self.cola_logros[0][2] <= 0:
                self.cola_logros.pop(0)
        e = self.estado
        if e == 'logros':
            self.logica_logros(pul)
        elif e == 'skins':
            self.logica_skins(pul)
        elif e == 'tskins':
            self.logica_tskins(pul)
        elif e == 'modo':
            self.logica_modo(pul)
        elif e == 'jug':
            self.logica_jug(pul)
        elif e == 'prox':
            if pul:
                self.estado = 'modo'
        elif e == 'menu':
            self.logica_menu(pul)
        elif e == 'confirmar':
            self.logica_confirmar(pul)
        elif e == 'juego':
            self.logica_juego(pul)
        elif e == 'pausa':
            self.logica_pausa(pul)
        elif e == 'dialogo':
            self.logica_dialogo(pul)
        elif e == 'tienda':
            self.logica_tienda(pul)
        elif e == 'arena_menu':
            self.logica_arena_menu(pul)
        elif e == 'resultado':
            if self.t_resultado > 0:
                self.t_resultado -= 1
            elif self.acepto(pul) or 'escape' in pul:
                self.estado = 'menu'
                self.menu_idx = 0
        elif e == 'escena':
            self.logica_escena(pul)
        elif e == 'muerte':
            self.logica_muerte(pul)

    # ------------------------------------------------------------------
    # MENÚS (inicio, confirmar, pausa, muerte)
    # ------------------------------------------------------------------
    def opciones_menu(self):
        if self.modo != 'historia':
            return ['Empezar', 'Volver']
        ops = ['Continuar'] if self.hay_partida else []
        return ops + ['Nueva partida', 'Volver']

    def logica_modo(self, pul):
        """Primera pantalla: Historia, Coliseo, Boss Rush, Logros, Skins o Salir."""
        n = len(MODOS)
        self.modo_idx = self.mover_cursor(pul, self.modo_idx, n + 3)
        if self.acepto(pul):
            if self.modo_idx == n:
                self.vol_estado = 'modo'
                self.estado = 'logros'
                self.logros_tab = self.logros_scroll = 0
            elif self.modo_idx == n + 1:
                self.abrir_skins('modo')
            elif self.modo_idx == n + 2:
                self.cerrar()
            else:
                clave_modo, _, disponible = MODOS[self.modo_idx]
                self.modo = clave_modo
                self.estado = 'jug' if disponible else 'prox'
                self.jug_idx = 0

    def abrir_skins(self, volver):
        self.vol_estado = volver
        self.estado = 'skins'
        self.sk_cat = 0
        self.sk_slot = 0
        self.msg_ui = ('', 0)
        self.sk_idx = list(SKINS['heroe']).index(self.skin_de(0, 'heroe'))

    # ---- pantallas de logros, skins y tiendas de skins ----
    def filas_logros(self):
        filas = []
        for cod, titulo in SECCIONES_LOGROS:
            ids = [i for i, v in LOGROS.items() if v[0] == cod]
            hechos = sum(1 for i in ids if i in self.perfil['logros'])
            extra = ""
            filas.append(('cab', "%s   %d/%d%s" % (titulo, hechos, len(ids), extra)))
            filas += [('log', i) for i in ids]
        return filas

    def logica_logros(self, pul):
        n = len(self.filas_logros()) if self.logros_tab == 0 else len(MISIONES)
        for k in pul:
            if k in ('up', 'w'):
                self.logros_scroll -= 1
            elif k in ('down', 's'):
                self.logros_scroll += 1
            elif k in ('left', 'a', 'right', 'd') and self.vol_estado == 'juego':
                self.logros_tab = 1 - self.logros_tab
                self.logros_scroll = 0
            elif k in ('escape', 'return', 'kp_enter'):
                self.estado = self.vol_estado
                return
        self.logros_scroll = max(0, min(self.logros_scroll, n - 10))

    def logica_skins(self, pul):
        cats = [c for c, _ in CATEGORIAS]
        txt, t = self.msg_ui
        if t > 0:
            self.msg_ui = (txt, t - 1)
        for k in pul:
            cat = cats[self.sk_cat]
            lista = list(SKINS[cat])
            if k in ('up', 'w'):
                self.sk_idx = (self.sk_idx - 1) % len(lista)
            elif k in ('down', 's'):
                self.sk_idx = (self.sk_idx + 1) % len(lista)
            elif k in ('left', 'a', 'right', 'd'):
                self.sk_cat = (self.sk_cat + (-1 if k in ('left', 'a') else 1)) % len(cats)
                nueva = cats[self.sk_cat]
                self.sk_idx = list(SKINS[nueva]).index(self.skin_de(self.sk_slot, nueva))
            elif k == 'tab':
                self.sk_slot = 1 - self.sk_slot
                self.sk_idx = list(SKINS[cat]).index(self.skin_de(self.sk_slot, cat))
            elif k == 'escape':
                self.estado = self.vol_estado
                return
            elif k in ('return', 'j', 'space', 'kp_enter'):
                sid = lista[self.sk_idx]
                if self.tiene_skin(cat, sid):
                    self.perfil['equipado'][self.sk_slot][cat] = sid
                    self.guardar_perfil()
                    self.msg_ui = ("Equipada para J%d: %s" % (self.sk_slot + 1,
                                                              SKINS[cat][sid]['nombre']), 90)
                else:
                    self.msg_ui = ("Bloqueada. " + self.descripcion_skin(cat, sid), 160)

    def articulos_skins(self, npc):
        arts = []
        for cat, _ in CATEGORIAS:
            for sid, sk in SKINS[cat].items():
                c = sk['como']
                if c[0] == 'tienda' and c[2] == npc:
                    arts.append((cat, sid, c[1]))
        return arts

    def logica_tskins(self, pul):
        j = self.tskin_j
        arts = self.articulos_skins(self.tskin_npc)
        txt, t = self.msg_ui
        if t > 0:
            self.msg_ui = (txt, t - 1)
        self.tskin_idx = self.mover_cursor(pul, self.tskin_idx, len(arts) + 1)
        if 'escape' in pul:
            self.estado = 'juego'
            return
        if not self.acepto(pul):
            return
        if self.tskin_idx == len(arts):
            self.estado = 'juego'
            return
        cat, sid, precio = arts[self.tskin_idx]
        nombre = SKINS[cat][sid]['nombre']
        if self.tiene_skin(cat, sid):
            self.perfil['equipado'][j.idx][cat] = sid
            self.guardar_perfil()
            self.msg_ui = ("Te pones: %s" % nombre, 90)
        elif j.monedas < precio:
            self.msg_ui = ("No te alcanza: cuesta %d monedas" % precio, 110)
        else:
            j.monedas -= precio
            self.perfil['comprados'][cat].append(sid)
            self.perfil['equipado'][j.idx][cat] = sid      # te la pones al comprarla
            self.guardar_perfil()
            self.guardar()
            self.msg_ui = ("¡Comprada y equipada: %s!" % nombre, 120)
            self.logro('comprador')

    def logica_jug(self, pul):
        """Segunda pantalla: 1 jugador, 2 jugadores o volver."""
        self.jug_idx = self.mover_cursor(pul, self.jug_idx, 3)
        if 'escape' in pul:
            self.estado = 'modo'
        elif self.acepto(pul):
            if self.jug_idx == 2:
                self.estado = 'modo'
            else:
                self.nj = self.jug_idx + 1
                self.ctl = CONTROLES[self.nj]
                self.calcular_ruta()
                self.menu_idx = 0
                self.estado = 'menu'

    def colocar_jugadores(self, x, y, eje='x'):
        """Pone a los jugadores juntos cerca del punto (x, y)."""
        n = len(self.jugs)
        for i, j in enumerate(self.jugs):
            off = 0 if n == 1 else (-11 if i == 0 else 11)
            j.x, j.y = (x + off, y) if eje == 'x' else (x, y + off)
            j.kbt = 0
            j.espada_t = 0

    def vivos(self):
        return [j for j in self.jugs if j.vivo]

    def objetivo(self, x, y):
        """El jugador vivo más cercano al punto (x, y): a quién persiguen los enemigos."""
        vs = self.vivos() or self.jugs
        return min(vs, key=lambda j: (j.x - x) ** 2 + (j.y - y) ** 2)

    def reanimar(self):
        """Los jugadores caídos se levantan (con la mitad de la vida) al cambiar de sala."""
        for j in self.jugs:
            if not j.vivo:
                j.vivo = True
                j.vida = max(2, j.corazones)
                j.inv = 90

    @staticmethod
    def mover_cursor(pul, idx, n):
        for k in pul:
            if k in ('up', 'w'):
                idx = (idx - 1) % n
            elif k in ('down', 's'):
                idx = (idx + 1) % n
        return idx

    @staticmethod
    def acepto(pul):
        return any(k in ('return', 'j', 'space', 'kp_enter') for k in pul)

    def logica_menu(self, pul):
        ops = self.opciones_menu()
        self.menu_idx = self.mover_cursor(pul, self.menu_idx, len(ops))
        if 'escape' in pul:
            self.estado = 'jug'
            return
        if self.acepto(pul):
            op = ops[self.menu_idx]
            if op == 'Empezar':
                self.empezar_modo()
            elif op == 'Continuar':
                if self.cargar():
                    self.estado = 'juego'
                    self.cobrar_banco()
                else:
                    self.hay_partida = False
                    self.menu_idx = 0
            elif op == 'Nueva partida':
                if self.hay_partida:
                    self.estado = 'confirmar'
                    self.conf_idx = 1
                else:
                    self.nueva_partida()
            else:
                self.estado = 'jug'

    def logica_confirmar(self, pul):
        self.conf_idx = self.mover_cursor(pul, self.conf_idx, 2)
        if 'escape' in pul:
            self.estado = 'menu'
        elif self.acepto(pul):
            if self.conf_idx == 0:
                self.nueva_partida()
            else:
                self.estado = 'menu'

    def nueva_partida(self):
        self.reiniciar_datos()
        self.entrar_en(0, (0, 1), 7 * T + 16, 8 * T + 16)       # empiezas en tu casa
        self.estado = 'juego'
        for j in self.jugs:
            j.bombas = 3
            j.objetos = ['bombas']
            j.cara = 'N'
        self.guardar()
        self.cobrar_banco()
        if self.nj == 1:
            yo = [("Tiro", "Hoy empieza mi aventura. El cofre del abuelo guarda su vieja espada "
                           "y 3 bombas para las paredes agrietadas."),
                  ("Tiro", "Luma me habla desde la piedra de la plaza... ¡Abro el cofre (J) y "
                           "salgo a buscarla!")]
        else:
            yo = [("Tiro", "Nara, ¡hoy empieza nuestra aventura! El cofre del abuelo guarda "
                           "su espada... y la tuya."),
                  ("Nara", "Pues abrámoslo (J1: F / J2: P) y vamos a la plaza: Luma nos llama "
                           "desde la piedra.")]
        self.hablar([
            ("Narrador", "Hace mucho, Vortak, el Rey Ceniza, cubrió el Valle de Ámbar de humo y "
                         "cenizas."),
            ("Narrador", "Su mayor trofeo es Luma, la sabia guardiana de la Llama Viva, "
                         "prisionera en su torre."),
        ] + yo)

    def opciones_pausa(self):
        """Dentro de una mazmorra hay dos opciones más: reiniciarla o salir de ella."""
        if self.modo != 'historia':
            return ["Continuar", "Abandonar"]
        ops = ["Continuar", "Skins"]
        if self.arena:
            ops += ["Abandonar la prueba"]
        if self.mid != 0:
            ops += ["Reiniciar mazmorra", "Salir de la mazmorra"]
        return ops + ["Menú"]

    def logica_pausa(self, pul):
        ops = self.opciones_pausa()
        self.pausa_idx = self.mover_cursor(pul, self.pausa_idx, len(ops))
        if 'm' in pul or 'escape' in pul:
            self.estado = 'juego'
        elif self.acepto(pul):
            op = ops[self.pausa_idx]
            if op == "Continuar":
                self.estado = 'juego'
            elif op == "Skins":
                self.abrir_skins('pausa')
            elif op == "Reiniciar mazmorra":
                self.reiniciar_mazmorra()
                self.estado = 'juego'
            elif op == "Abandonar":
                self.estado = 'juego'
                self.fin_modo(False)
            elif op == "Abandonar la prueba":
                self.estado = 'juego'
                self.terminar_arena(False)
            elif op == "Salir de la mazmorra" and self.mid == 6 and self.est['vacia'] \
                    and not self.historia.get('traicion'):
                self.estado = 'juego'         # al salir... Luma os espera en la entrada
                self.entrar_en(6, self.dg['inicio'], 7 * T + 16, 8 * T + 16)
            elif op == "Salir de la mazmorra":
                self.estado = 'juego'
                self.salir_a_aldea()          # vuelves al portal de la plaza
                self.avisar("Has salido de %s" % MAZMORRAS[self.ultima_mazmorra]['nombre'], 150)
            else:
                self.guardar()
                self.hay_partida = True
                self.modo_idx = 0
                self.estado = 'modo'

    def reiniciar_mazmorra(self):
        """'Reiniciar': vuelves a la entrada de la mazmorra actual y esta se
        restablece (llaves, puzles, enemigos y vasijas). Conservas corazones, monedas y objetos."""
        for j in self.jugs:
            j.vida = j.corazones * 2
            j.vivo = True
        if self.mid == 0:
            self.entrar_en(0, (0, 0), 7 * T + 16, 8 * T + 16)
        else:
            self.estados[str(self.mid)] = estado_vacio()
            self.entrar_en(self.mid, self.dg['inicio'], 7 * T + 16, 8 * T + 16)
        self.guardar()

    def logica_muerte(self, pul):
        self.t_muerte += 1
        if self.modo != 'historia' and self.t_muerte > 50 and self.acepto(pul):
            self.fin_modo(False)
            return
        if self.t_muerte > 50 and self.acepto(pul):
            for j in self.jugs:
                j.vida = j.corazones * 2
                j.vivo = True
            if self.arena:
                self.estado = 'juego'
                self.terminar_arena(False)
                return
            if self.mid == 0:
                self.entrar_en(0, (0, 0), 7 * T + 16, 8 * T + 16)
            else:
                self.entrar_en(self.mid, self.dg['inicio'], 7 * T + 16, 8 * T + 16)
            for j in self.jugs:
                j.inv = 90
            self.estado = 'juego'
            self.guardar()

    # ------------------------------------------------------------------
    # DIÁLOGOS Y AVISOS
    # ------------------------------------------------------------------
    def hablar(self, lineas, despues=None):
        self.dialogo = lineas
        self.dlg_i = 0
        self.tras_dialogo = despues
        self.estado = 'dialogo'

    def logica_dialogo(self, pul):
        if 'escape' in pul:
            self.dlg_i = len(self.dialogo)
        elif self.acepto(pul):
            self.dlg_i += 1
        if self.dlg_i >= len(self.dialogo):
            self.estado = 'juego'
            f, self.tras_dialogo = self.tras_dialogo, None
            if f:
                f()

    def avisar(self, texto, frames=150):
        self.aviso = (texto, frames)

    # ------------------------------------------------------------------
    # ENTRAR EN MAZMORRAS / SALAS
    # ------------------------------------------------------------------
    def entrar_en(self, mid, sala, x, y):
        self.mid = mid
        self.dg = MAZMORRAS[mid]
        self.est = self.estados[str(mid)]
        self.colocar_jugadores(x, y)
        self.reanimar()
        self.cargar_sala(sala)

    def entrar_mazmorra(self, n):
        dg = MAZMORRAS[n]
        if 'salas' not in dg:
            self.avisar("Este portal aún está sellado (llegará en la próxima versión)", 200)
            for j in self.jugs:
                j.y += 6
            return
        if not self.portal_abierto(n):
            self.avisar("Sellado: supera antes %s" % MAZMORRAS[n - 1]['nombre'], 200)
            for j in self.jugs:
                j.y += 6
            return
        self.estados[str(n)]['rotas'] = set()      # al entrar de nuevo, las vasijas reaparecen
        self.entrar_en(n, dg['inicio'], 7 * T + 16, 8 * T + 16)
        for j in self.jugs:
            j.cara = 'N'
        self.avisar(dg['nombre'], 150)
        self.logro('valiente')
        self.guardar()

    def portal_abierto(self, n):
        """Las mazmorras se abren en orden: la 2 tras superar la 1, la 3 tras la 2."""
        return 'salas' in MAZMORRAS[n] and (n <= 1 or (n - 1) in self.superadas)

    def salir_a_aldea(self):
        n = self.mid
        self.ultima_mazmorra = n
        self.est['rotas'] = set()                  # al salir de la mazmorra, las vasijas se reponen
        sala, c, r = buscar_portal(n)
        self.entrar_en(0, sala, c * T + 16, (r + 1) * T + 16)
        for j in self.jugs:
            j.cara = 'S'
        self.guardar()

    def cargar_sala(self, sala):
        """Construye la sala: lee el mapa y crea vasijas, bloques, enemigos, etc."""
        self.vacia_mundo()
        self.sala = sala
        self.sk = clave(sala)
        self.sdef = self.dg['salas'][sala]
        self.puertas = self.dg['puertas'][sala]
        self.grid = [list(f) for f in self.sdef['mapa']]
        resuelta = self.sk in self.est['resueltas']
        limpia = self.sk in self.est['limpias']
        self.est['descubiertas'].add(self.sk)
        if self.mid == 4 and self.est.get('enigma') not in ENIGMAS:
            self.est['enigma'] = random.choice(SIMBOLOS)      # acertijo de esta visita
        n_bloques = 0
        for r in range(FILAS):
            for c in range(COLS):
                ch = self.grid[r][c]
                if ch in '=:':
                    veces = 1 if ch == '=' else 2            # pisadas que necesita
                    self.baldosas_ini[(c, r)] = veces
                    self.baldosas[(c, r)] = 0 if resuelta else veces
                    continue
                if ch in '#.~+RA':
                    continue
                x, y = c * T + T / 2, r * T + T / 2
                if ch in 'IX':                   # hielo o ceniza (¿ya deshecho?)
                    if '%s:%d,%d' % (self.sk, c, r) in self.est['derretidos']:
                        self.grid[r][c] = '.'
                    continue
                if ch == 'T':
                    self.antorchas[(c, r)] = resuelta
                    continue
                if ch == 'S':
                    self.interruptores.append((c, r))
                    continue
                self.grid[r][c] = '.'
                if ch == 'v':
                    # las vasijas que ya rompiste en esta mazmorra no vuelven a aparecer
                    if '%s:%d,%d' % (self.sk, c, r) not in self.est['rotas']:
                        self.vasijas.append(Obj(tipo='vasija', x=x, y=y, w=26, h=26, cc=c, rr=r))
                elif ch == 'B':
                    n_bloques += 1
                    if not resuelta:
                        self.bloques.append(Obj(tipo='bloque', x=x, y=y, w=30, h=30, mov=None))
                elif ch in 'bpeEmJcktqld':
                    # cada enemigo que derrotas no vuelve a aparecer en esta mazmorra
                    ide = '%s:%d,%d' % (self.sk, c, r)
                    if not limpia and ide not in self.est['muertos']:
                        e = self.crear_enemigo(ch, x, y)
                        e.ide = ide
                        self.enemigos.append(e)
                elif ch == 'M':
                    self.npcs.append(Obj(tipo='mercader', x=x, y=y + 4, w=34, h=38))
                elif ch == 'L':
                    traicion = self.historia.get('traicion')
                    if self.mid == 6:                # Luma os espera en el subsuelo...
                        if not traicion:
                            self.npcs.append(Obj(tipo='luma_sub', x=x, y=y, w=24, h=30))
                    elif 5 in self.superadas and not traicion:   # rescatada: en persona
                        self.npcs.append(Obj(tipo='luma', x=x, y=y, w=24, h=30))
                    else:
                        self.npcs.append(Obj(tipo='piedra', x=x, y=y, w=28, h=30))
                elif ch in NPC_LETRAS:
                    self.npcs.append(Obj(tipo=NPC_LETRAS[ch], x=x, y=y, w=26, h=32))
                elif ch in DECORADOS:
                    tam = TAM_DECORADO[ch]
                    self.npcs.append(Obj(tipo=DECORADOS[ch], x=x, y=y, w=tam[0], h=tam[1]))
                elif ch == 'C':
                    self.npcs.append(Obj(tipo='cofre', x=x, y=y, w=28, h=22))
                elif ch == 'G':
                    n_est = sum(1 for o in self.npcs if o.tipo == 'estatua')
                    self.npcs.append(Obj(tipo='estatua', x=x, y=y, w=24, h=30,
                                         simbolo=SIMBOLOS[n_est % len(SIMBOLOS)]))
                elif ch == 'W':
                    self.npcs.append(Obj(tipo='tablilla', x=x, y=y, w=24, h=22))
                elif ch == 'O':
                    self.npcs.append(Obj(tipo='orbe', x=x, y=y, w=20, h=22))
                elif ch in '123456':
                    self.portales.append(Obj(n=int(ch), x=x, y=y))
        if resuelta and n_bloques:                 # el bloque ya está sobre el interruptor
            for (c, r) in self.interruptores[:n_bloques]:
                self.bloques.append(Obj(tipo='bloque', x=c * T + 16, y=r * T + 16,
                                        w=30, h=30, mov=None))
        for j in getattr(self, 'jugs', []):
            j.gancho = None
            j.ultima_baldosa = None
        self.sin_dano = any(e.tipo == 'jefe' for e in self.enemigos)
        if self.mid == 5:
            self.logro('castillo')
            if all(clave(sa) in self.est['descubiertas'] for sa in self.dg['salas']):
                self.evento('mapa')                       # misión de Mapi
            if self.sk == '2,0' and limpia and 5 not in self.superadas:
                self.escena_pendiente = 'final'           # se cerró el juego en plena escena
        if self.mid == 6:
            self.sala_subsuelo(limpia)
        # ¿puertas cerradas por una pelea?
        self.trampa_activa = bool(self.sdef.get('trampa')) and not limpia and bool(self.enemigos)
        self.sacar_botin()
        if 'aviso' in self.sdef and self.sk not in self.est['recogidos']:
            self.est['recogidos'].add(self.sk)
            self.avisar(self.sdef['aviso'], 220)
        else:
            self.avisar(self.sdef['nombre'], 110)
        self.dibujar_fondo()

    def sala_subsuelo(self, limpia):
        """Lo que pasa en el subsuelo según el momento de la historia."""
        self.logro('subsuelo')
        traicion = self.historia.get('traicion')
        if self.sk == '1,0':                                  # la cámara del fondo
            if traicion and 6 not in self.superadas:
                if limpia:
                    self.escena_pendiente = 'pueblo'          # se cerró el juego en plena escena
                elif not any(e.tipo == 'jefe' for e in self.enemigos):
                    self.enemigos.append(self.crear_enemigo('J', 7 * T + 16, 3 * T + 16))
                    self.sin_dano = True
            elif not traicion and not self.est['vacia']:
                self.est['vacia'] = True
                self.hablar([("Tiro", "Qué raro... aquí no hay nadie."),
                             ("Tiro", "Luma decía que al fondo había un jefe terrible... "
                                      "A ver, voy a volver con ella.")])
        elif self.sk == clave(self.dg['inicio']) and self.est['vacia'] and not traicion:
            self.escena_pendiente = 'traicion'                # vuelves con Luma...

    def limitar_llaves(self, n):
        """Las llaves pequeñas son de su mazmorra: nunca puedes tener más que las puertas
        cerradas con llave que aún quedan por abrir en ella (ni más que llaves tiene)."""
        dg = MAZMORRAS.get(n, {})
        if 'salas' not in dg:
            return
        est = self.estados[str(n)]
        total = sum(1 for d in dg['salas'].values() for b in d.get('botin', []) if b[0] == 'llave')
        puertas = {clave_puerta(c[0], c[1]) for c in dg['conexiones'] if c[2] == 'llave'}
        abiertas = len(puertas & est['puertas'])
        maximo = max(0, min(total, len(puertas)) - abiertas)
        est['llaves'] = max(0, min(est['llaves'], maximo))

    def corregir_corazones(self):
        """Arregla partidas en las que se cogió el mismo contenedor de corazón varias veces.
        Cada jugador tendrá como máximo 3 + los contenedores DISTINTOS que ha conseguido."""
        for n in self.superadas:                       # el corazón de un jefe ya vencido cuenta
            dg = MAZMORRAS.get(n, {})
            for sala, d in dg.get('salas', {}).items():
                if any('J' in fila for fila in d['mapa']):
                    self.corazones_cogidos.add('%d:%s:corazon_cont' % (n, clave(sala)))
        maximo = 3 + len(self.corazones_cogidos)
        for j in self.jugs:
            if j.corazones > maximo:
                print("Corazones corregidos (J%d): %d -> %d" % (j.idx + 1, j.corazones, maximo))
                j.corazones = maximo
            j.vida = min(j.vida, j.corazones * 2)

    def clave_corazon(self):
        return '%d:%s:corazon_cont' % (self.mid, self.sk)

    def sacar_botin(self):
        """Hace aparecer los objetos especiales de la sala (llaves, arco...)."""
        if self.modo != 'historia':
            return
        limpia = self.sk in self.est['limpias']
        for tipo, c, r, cuando in self.sdef.get('botin', []):
            if self.sk + ':' + tipo in self.est['recogidos']:
                continue
            if tipo == 'corazon_cont' and self.clave_corazon() in self.corazones_cogidos:
                continue                    # ya lo cogiste (aunque reinicies la mazmorra)
            if tipo in ('arco', 'gancho', 'vara', 'luz') and all(tipo in j.objetos for j in self.jugs):
                continue                    # ya tienes ese objeto: no vuelve a aparecer
            if cuando == 'siempre' or (cuando == 'limpiar' and limpia) or \
                    (cuando == 'resolver' and self.sk in self.est['resueltas']):
                if not any(d.tipo == tipo for d in self.drops):
                    self.drops.append(Obj(tipo=tipo, x=c * T + 16, y=r * T + 16,
                                          vida=None, id=self.sk + ':' + tipo))

    # ------------------------------------------------------------------
    # COLISIONES
    # ------------------------------------------------------------------
    def estado_puerta(self, d):
        """Estado de la puerta d de la sala: 'abierta' o el tipo de cierre."""
        if d not in self.puertas:
            return None
        info = self.puertas[d]
        if not self.tiene_espada and self.mid == 0 and self.sala == (0, 1):
            return 'sin_espada'                   # no sales de casa sin la espada
        if self.trampa_activa:
            return 'cerrada'
        t = info['tipo']
        if t in ('abierta', 'salida'):
            return 'abierta'
        if t in ('llave', 'jefe', 'grieta'):
            return 'abierta' if info['clave'] in self.est['puertas'] else t
        if t == 'puzle':
            return 'abierta' if info['dueno'] in self.est['resueltas'] else 'puzle'
        return 'cerrada'

    def bloquea(self, c, r, heroe):
        """¿La casilla (c, r) es un obstáculo? Solo el héroe puede cruzar puertas abiertas."""
        if c < 0 or c >= COLS or r < 0 or r >= FILAS:
            if not heroe:
                return True
            d = None
            if c == 7 and r < 0:
                d = 'N'
            elif c == 7 and r >= FILAS:
                d = 'S'
            elif r == 5 and c < 0:
                d = 'W'
            elif r == 5 and c >= COLS:
                d = 'E'
            return not (d and self.estado_puerta(d) == 'abierta')
        d = TILE_A_PUERTA.get((c, r))
        if d and d in self.puertas:
            return (not heroe) or self.estado_puerta(d) != 'abierta'
        return self.barrera_alzada(c, r) or self.grid[r][c] in '#T~+IX'

    def barrera_alzada(self, c, r):
        """Las barreras rojas están alzadas con el color 0 y las azules con el color 1."""
        ch = self.grid[r][c]
        return (ch == 'R' and self.est['color'] == 0) or (ch == 'A' and self.est['color'] == 1)

    def golpear_orbe(self, x, y, w, h):
        """Si algo golpea un orbe, cambia el color: bajan unas barreras y suben las otras."""
        for n in self.npcs:
            if n.tipo == 'orbe' and solapan(x, y, w, h, n.x, n.y, n.w, n.h):
                if self.orbe_cd > 0:
                    return True
                nuevo = 1 - self.est['color']
                sube = 'R' if nuevo == 0 else 'A'
                for j in self.vivos():                 # no puede subir encima de nadie
                    for r in range(int((j.y - 9) // T), int((j.y + 8) // T) + 1):
                        for c in range(int((j.x - 9) // T), int((j.x + 8) // T) + 1):
                            if 0 <= r < FILAS and 0 <= c < COLS and self.grid[r][c] == sube:
                                self.avisar("Apártate: la barrera no puede subir", 90)
                                self.orbe_cd = 20
                                return True
                self.est['color'] = nuevo
                self.orbe_cd = 20
                for _ in range(8):
                    self.particulas.append([n.x, n.y, random.uniform(-2, 2), random.uniform(-2.5, 0),
                                            18, '#ff5a5a' if nuevo == 0 else '#5aa8ff'])
                return True
        return False

    def bloquea_proj(self, c, r):
        """¿La casilla para un proyectil (flecha, bola, gancho)? La lava NO lo para."""
        if c < 0 or c >= COLS or r < 0 or r >= FILAS:
            return True
        if TILE_A_PUERTA.get((c, r)) in self.puertas:
            return True
        return self.barrera_alzada(c, r) or self.grid[r][c] in '#T+IX'

    def derretir(self, c, r):
        """Una bola de fuego derrite un bloque de hielo (se recuerda en la mazmorra)."""
        self.grid[r][c] = '.'
        self.est['derretidos'].add('%s:%d,%d' % (self.sk, c, r))
        for _ in range(8):
            self.particulas.append([c * T + 16, r * T + 16, random.uniform(-1.5, 1.5),
                                    random.uniform(-2.5, 0), 24, '#bff3ff'])
        self.dibujar_fondo()

    def solidos(self):
        return self.vasijas + self.bloques + self.npcs

    def colisiona(self, x, y, w, h, heroe, ignorar, con_solidos=True):
        c0 = int(math.floor((x - w / 2) / T))
        c1 = int(math.floor((x + w / 2 - 0.01) / T))
        r0 = int(math.floor((y - h / 2) / T))
        r1 = int(math.floor((y + h / 2 - 0.01) / T))
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                if self.bloquea(c, r, heroe):
                    return True
        if con_solidos:
            for s in self.solidos():
                if s is not ignorar and solapan(x, y, w, h, s.x, s.y, s.w, s.h):
                    if heroe and s.tipo == 'bloque':
                        self.choque_bloque = s
                    return True
        return False

    def mover_ent(self, e, dx, dy, heroe=False, con_solidos=True):
        """Mueve una entidad de píxel en píxel, eje por eje. Devuelve True si no chocó."""
        libre = True
        for eje, d in ((0, dx), (1, dy)):
            if d == 0:
                continue
            resto, signo = abs(d), (1 if d > 0 else -1)
            while resto > 0:
                paso = min(1.0, resto)
                resto -= paso
                nx = e.x + (signo * paso if eje == 0 else 0)
                ny = e.y + (signo * paso if eje == 1 else 0)
                if self.colisiona(nx, ny, e.w, e.h, heroe, e, con_solidos):
                    libre = False
                    break
                e.x, e.y = nx, ny
        return libre

    # ------------------------------------------------------------------
    # LÓGICA DEL JUEGO (un paso de 1/60 s)
    # ------------------------------------------------------------------
    def logica_juego(self, pul):
        for k in pul:
            if k in ('m', 'escape'):
                self.estado = 'pausa'
                self.pausa_idx = 0
                self.guardar()
                return
            for j in self.vivos():
                c = self.ctl[j.idx]
                if k in c['atk']:
                    self.atacar(j)
                elif k in c['obj']:
                    self.usar_objeto(j)
                elif k in c['prev']:
                    self.cambiar_objeto(j, -1)
                elif k in c['sig']:
                    self.cambiar_objeto(j, 1)
            if self.estado != 'juego':
                return

        for j in self.jugs:
            if j.inv > 0:
                j.inv -= 1
            if j.cd_flecha > 0:
                j.cd_flecha -= 1
            if j.cd_vara > 0:
                j.cd_vara -= 1
            if j.cd_luz > 0:
                j.cd_luz -= 1
            if j.cargas_vara < CARGAS_VARA:       # recarga: 1 bola cada 2 segundos
                j.t_recarga += 1
                if j.t_recarga >= RECARGA_VARA:
                    j.t_recarga = 0
                    j.cargas_vara += 1
            else:
                j.t_recarga = 0
        txt, n = self.aviso
        if n > 0:
            self.aviso = (txt, n - 1)

        for j in self.vivos():
            if j.gancho:                       # mientras el gancho vuela no te mueves
                j.moviendo = False
                self.actualizar_gancho(j)
            else:
                self.mover_jugador(j)
            self.actualizar_espada(j)
        self.actualizar_bloques()
        self.actualizar_enemigos()
        self.actualizar_proyectiles()
        self.actualizar_bombas()
        self.actualizar_drops()
        if self.frame % 20 == 0 and any(j.monedas >= 100 for j in self.jugs):
            self.logro('rico')
        if self.escena_pendiente:
            tipo, self.escena_pendiente = self.escena_pendiente, ''
            if tipo == 'traicion':
                self.empezar_traicion()
            elif tipo == 'pueblo':
                self.empezar_pueblo()
            else:
                self.empezar_escena(7 * T + 16, 3 * T + 16)
            return
        self.pisar_baldosas()
        self.actualizar_puzles()
        if self.orbe_cd > 0:
            self.orbe_cd -= 1
        if self.arena:
            self.actualizar_arena()
        if self.coli:
            self.actualizar_coliseo()
        if self.rush:
            self.actualizar_rush()
        self.comprobar_puertas_y_portales()
        for p in self.particulas[:]:
            p[0] += p[2]
            p[1] += p[3]
            p[3] += 0.15
            p[4] -= 1
            if p[4] <= 0:
                self.particulas.remove(p)
        if self.estado == 'juego':
            self.comprobar_cruce()

    # ---- héroe ----
    def mover_jugador(self, j):
        self.choque_bloque = None
        dx, dy = self.dir_pulsada(j)
        j.moviendo = bool(dx or dy) and j.espada_t == 0
        if j.moviendo:
            if dx and not dy:
                j.cara = 'E' if dx > 0 else 'W'
            elif dy and not dx:
                j.cara = 'S' if dy > 0 else 'N'
            elif not ((j.cara in 'EW' and dx) or (j.cara in 'NS' and dy)):
                j.cara = 'E' if dx > 0 else 'W'
            v = VEL_HEROE * (0.7071 if (dx and dy) else 1)
            self.mover_ent(j, dx * v, dy * v, True)
            j.anim += 1
            # Pequeño "empujoncito" para alinearse con puertas y huecos estrechos
            if (dx == 0) != (dy == 0):
                self.ayuda_esquina(j, dx, dy, v)
        # retroceso por golpe
        if j.kbt > 0:
            self.mover_ent(j, j.kbx, j.kby, True)
            j.kbt -= 1
        # empujar bloques: hay que pegarse a ellos unos instantes
        b = self.choque_bloque
        if b is not None and j.moviendo and (dx == 0) != (dy == 0) and b.mov is None:
            if (dx and abs(j.y - b.y) < 12) or (dy and abs(j.x - b.x) < 12):
                j.empuje_t += 1
                if j.empuje_t >= 22:
                    self.empujar(b, (int(math.copysign(1, dx)) if dx else 0,
                                     int(math.copysign(1, dy)) if dy else 0))
                    j.empuje_t = 0
            else:
                j.empuje_t = 0
        else:
            j.empuje_t = 0

    def ayuda_esquina(self, h, dx, dy, v):
        """Si vas recto y rozas una esquina, te desliza un poco para que quepas."""
        if self.colisiona(h.x + dx, h.y + dy, h.w, h.h, True, h):
            for k in range(1, 9):
                for s in (-1, 1):
                    nx = h.x + (s * k if dy else 0)
                    ny = h.y + (s * k if dx else 0)
                    if not self.colisiona(nx + dx, ny + dy, h.w, h.h, True, h) and \
                            not self.colisiona(nx, ny, h.w, h.h, True, h):
                        if dy:
                            h.x += s * min(1.0, v)
                        else:
                            h.y += s * min(1.0, v)
                        return

    def empujar(self, b, d):
        tx, ty = b.x + d[0] * T, b.y + d[1] * T
        c, r = int(tx // T), int(ty // T)
        if self.bloquea(c, r, False):
            return
        for s in self.solidos():
            if s is not b and solapan(tx, ty, 28, 28, s.x, s.y, s.w, s.h):
                return
        b.mov = (tx, ty)

    def actualizar_bloques(self):
        for b in self.bloques:
            if b.mov:
                tx, ty = b.mov
                b.x += max(-2, min(2, tx - b.x))
                b.y += max(-2, min(2, ty - b.y))
                if abs(tx - b.x) < 0.5 and abs(ty - b.y) < 0.5:
                    b.x, b.y, b.mov = tx, ty, None

    def usar_objeto(self, j):
        if not j.objetos or j.espada_t > 0 or j.gancho:
            return
        obj = j.objetos[j.sel % len(j.objetos)]
        fx, fy = VEC[j.cara]
        if obj == 'bombas':
            if j.bombas <= 0:
                self.avisar("No te quedan bombas")
            elif len(self.bombas_act) < 3 * len(self.jugs):
                j.bombas -= 1
                bx, by = j.x + fx * 20, j.y + fy * 20
                if self.colisiona(bx, by, 10, 10, False, None):
                    bx, by = j.x, j.y
                self.bombas_act.append(Obj(x=bx, y=by, t=75))
        elif obj == 'arco':
            if j.cd_flecha > 0:
                return
            if j.flechas <= 0:
                self.avisar("No te quedan flechas")
            else:
                j.flechas -= 1
                j.cd_flecha = 22
                self.flechas_vol.append(Obj(x=j.x + fx * 12, y=j.y + fy * 12,
                                            vx=fx * 6.0, vy=fy * 6.0, d=j.cara,
                                            skin=self.skin_de(j, 'flecha')))
        elif obj == 'gancho':
            j.gancho = Obj(x=j.x, y=j.y, d=j.cara, est='ida', dist=0, presa=None, lx=0, ly=0)
        elif obj == 'luz':
            self.usar_luz(j)
        elif obj == 'vara':
            if j.cd_vara > 0:
                return
            if j.cargas_vara <= 0:
                if self.aviso[1] < 30:
                    self.avisar("La vara se está recargando...", 60)
                return
            j.cargas_vara -= 1
            j.cd_vara = 12
            self.bolas.append(Obj(x=j.x + fx * 12, y=j.y + fy * 12, vx=fx * 4.5, vy=fy * 4.5))

    def usar_luz(self, j):
        """Orbe de Luz: una onda que deshace los muros de ceniza, aturde a los enemigos,
        rompe el escudo de Vortak y hace desaparecer sus copias."""
        if j.cd_luz > 0:
            return
        j.cd_luz = 80
        self.ondas.append(Obj(x=j.x, y=j.y, r=8))
        for r in range(FILAS):
            for c in range(COLS):
                if self.grid[r][c] == 'X' and \
                        math.hypot(c * T + 16 - j.x, r * T + 16 - j.y) <= RADIO_LUZ + 8:
                    self.disipar(c, r)
        for e in self.enemigos[:]:
            if e.oculto or math.hypot(e.x - j.x, e.y - j.y) > RADIO_LUZ + e.w / 2:
                continue
            if e.tipo == 'copia':
                self.matar_enemigo(e)
            elif e.tipo == 'jefe':
                if e.jefe == 'vortak' and e.fase == 1 and e.escudo:
                    e.escudo = False
                    e.t_escudo = 360
                    self.avisar("¡La luz disipa el escudo de Vortak!", 140)
                elif e.jefe == 'hueca' and e.fase == 1 and e.aturd <= 0:
                    e.aturd = 170
                    self.avisar("¡La luz verdadera la hace caer! ¡Ahora!", 140)
            else:
                e.aturd = 120
                self.herir_enemigo(e, 1, 0, 0, 'luz')

    def disipar(self, c, r):
        """La luz deshace un muro de ceniza (se recuerda en la mazmorra)."""
        self.grid[r][c] = '.'
        self.est['derretidos'].add('%s:%d,%d' % (self.sk, c, r))
        for _ in range(8):
            self.particulas.append([c * T + 16, r * T + 16, random.uniform(-1.5, 1.5),
                                    random.uniform(-2.5, 0), 26, '#8a7a7a'])
        self.dibujar_fondo()

    def actualizar_gancho(self, j):
        """El gancho: sale recto, se engancha a los postes '+' y te arrastra hasta allí.
        Si choca con un enemigo lo hiere (y aturde a Brasaurio); si toca un objeto, lo trae."""
        g = j.gancho
        fx, fy = VEC[g.d]
        if g.est == 'ida':
            for _ in range(2):
                g.x += fx * 4
                g.y += fy * 4
                g.dist += 4
                c, r = int(g.x // T), int(g.y // T)
                if not (0 <= c < COLS and 0 <= r < FILAS):
                    g.est = 'vuelta'
                    break
                if self.grid[r][c] == '+':                     # ¡enganchado a un poste!
                    if self.bloquea(c - fx, r - fy, True):      # delante del poste no hay suelo
                        g.est = 'vuelta'
                        if self.aviso[1] < 30:
                            self.avisar("No hay suelo junto a ese poste", 70)
                        break
                    g.lx, g.ly = (c - fx) * T + 16, (r - fy) * T + 16
                    g.x, g.y = c * T + 16 - fx * 13, r * T + 16 - fy * 13
                    g.est = 'tira'
                    break
                if self.bloquea_proj(c, r):
                    g.est = 'vuelta'
                    break
                presa = None
                for e in self.enemigos:
                    if not e.oculto and solapan(g.x, g.y, 8, 8, e.x, e.y, e.w, e.h):
                        presa = e
                        break
                if presa:
                    self.herir_enemigo(presa, 1, fx, fy, 'gancho')
                    g.est = 'vuelta'
                    break
                if self.golpear_cristales(g.x, g.y, 8, 8, 1) or self.golpear_orbe(g.x, g.y, 8, 8) or \
                        self.golpear_diana(g.x, g.y, 8, 8):
                    g.est = 'vuelta'
                    break
                choque = next((v for v in self.vasijas + self.bloques
                               if solapan(g.x, g.y, 8, 8, v.x, v.y, v.w, v.h)), None)
                if choque:
                    if choque in self.vasijas:
                        self.romper_vasija(choque)
                    g.est = 'vuelta'
                    break
                for d in self.drops:
                    if math.hypot(d.x - g.x, d.y - g.y) < 12:
                        g.presa = d
                        g.est = 'vuelta'
                        break
                if g.est != 'ida':
                    break
                if g.dist >= 7 * T:
                    g.est = 'vuelta'
                    break
        elif g.est == 'vuelta':
            dx, dy = j.x - g.x, j.y - g.y
            dist = math.hypot(dx, dy)
            if dist < 10:
                if g.presa in self.drops:
                    g.presa.x, g.presa.y = j.x, j.y
                j.gancho = None
                return
            paso = min(8.0, dist)
            g.x += dx / dist * paso
            g.y += dy / dist * paso
            if g.presa in self.drops:
                g.presa.x, g.presa.y = g.x, g.y
        else:                                                    # 'tira': vuelas hacia el poste
            dx, dy = g.lx - j.x, g.ly - j.y
            dist = math.hypot(dx, dy)
            if dist <= 6:
                j.x, j.y = g.lx, g.ly
                j.gancho = None
                return
            j.x += dx / dist * 6
            j.y += dy / dist * 6

    def cambiar_objeto(self, j, paso):
        if len(j.objetos) > 1:
            j.sel = (j.sel + paso) % len(j.objetos)
            self.avisar(NOMBRES_OBJETO[j.objetos[j.sel]], 60)

    # ---- espada ----
    def atacar(self, j):
        if j.espada_t > 0 or j.gancho:
            return
        fx, fy = VEC[j.cara]
        # ¿hay alguien con quien hablar delante?
        zx, zy = j.x + fx * 22, j.y + fy * 22
        for n in self.npcs:
            if n.tipo not in NO_HABLAN and solapan(zx, zy, 22, 22, n.x, n.y, n.w, n.h):
                self.hablar_con(n, j)
                return
        if not self.tiene_espada:
            texto = "Aún no tienes espada: abre el cofre de casa"
            if self.aviso[0] != texto or self.aviso[1] < 30:
                self.avisar(texto, 90)
            return
        j.espada_t = 10
        j.golpeados = set()

    def caja_espada(self, j):
        fx, fy = VEC[j.cara]
        cx, cy = j.x + fx * 22, j.y + fy * 22
        return (cx, cy, 30, 26) if fx else (cx, cy, 26, 30)

    def actualizar_espada(self, j):
        if j.espada_t <= 0:
            return
        j.espada_t -= 1
        if not (2 <= j.espada_t <= 8):
            return
        cx, cy, w, h = self.caja_espada(j)
        fx, fy = VEC[j.cara]
        for e in self.enemigos[:]:
            if id(e) not in j.golpeados and solapan(cx, cy, w, h, e.x, e.y, e.w, e.h):
                j.golpeados.add(id(e))
                self.herir_enemigo(e, 1, fx, fy)
        for v in self.vasijas[:]:
            if solapan(cx, cy, w, h, v.x, v.y, v.w, v.h):
                self.romper_vasija(v)
        self.golpear_cristales(cx, cy, w, h, 1, j)
        self.golpear_orbe(cx, cy, w, h)
        self.golpear_diana(cx, cy, w, h)
        for s in self.semillas[:]:
            if solapan(cx, cy, w, h, s.x, s.y, 8, 8):
                self.semillas.remove(s)

    def danar_heroe(self, j, dano, ox, oy):
        if j.inv > 0 or not j.vivo or self.estado != 'juego':
            return
        if j.gancho and j.gancho.est == 'tira':      # volando con el gancho no te hacen daño
            return
        self.sin_dano = False
        if self.rush:
            self.rush.danado = True                 # en toda la partida
            self.rush.danado_jefe = True            # en la pelea contra este jefe
        j.vida -= dano
        j.inv = 75
        ang = math.atan2(j.y - oy, j.x - ox)
        j.kbx, j.kby, j.kbt = math.cos(ang) * 3.2, math.sin(ang) * 3.2, 8
        j.espada_t = 0
        if j.vida <= 0:
            j.vida = 0
            j.vivo = False
            if not self.vivos():
                self.estado = 'muerte'
                self.t_muerte = 0
            else:
                self.avisar("¡J%d ha caído! Cambiad de sala para levantarle" % (j.idx + 1), 200)

    # ---- vasijas y botín ----
    def romper_vasija(self, v):
        if v in self.vasijas:
            self.vasijas.remove(v)
            self.est['rotas'].add('%s:%d,%d' % (self.sk, v.cc, v.rr))
            self.evento('vasija')
            for _ in range(7):
                self.particulas.append([v.x, v.y, random.uniform(-1.8, 1.8),
                                        random.uniform(-2.5, -0.5), 22, '#b5683c'])
            self.soltar(v.x, v.y)

    def soltar(self, x, y):
        r = random.random()
        tipo = None
        if r < 0.32:
            tipo = 'moneda5' if random.random() < 0.12 else 'moneda'
        elif r < 0.52:
            tipo = 'corazon'
        elif r < 0.60 and any('bombas' in j.objetos for j in self.jugs):
            tipo = 'bomba'
        elif r < 0.68 and any('arco' in j.objetos for j in self.jugs):
            tipo = 'flecha'
        if tipo:
            self.drops.append(Obj(tipo=tipo, x=x, y=y, vida=520, id=None))

    def actualizar_drops(self):
        for d in self.drops[:]:
            if d.vida is not None:
                d.vida -= 1
                if d.vida <= 0:
                    self.drops.remove(d)
                    continue
            for j in self.vivos():
                if math.hypot(j.x - d.x, j.y - d.y) < 15:
                    if self.recoger(d, j):
                        if d in self.drops:
                            self.drops.remove(d)
                        if d.id:
                            self.est['recogidos'].add(d.id)
                            self.guardar()
                    break

    def recoger(self, d, j):
        """El jugador j recoge el objeto d. Devuelve False si no se puede coger."""
        t = d.tipo
        if t == 'moneda':
            j.monedas = min(999, j.monedas + 1)
        elif t == 'moneda5':
            j.monedas = min(999, j.monedas + 5)
        elif t == 'corazon':
            j.vida = min(j.corazones * 2, j.vida + 2)
        elif t == 'bomba':
            if 'bombas' not in j.objetos:
                return False
            j.bombas = min(20, j.bombas + 2)
        elif t == 'flecha':
            if 'arco' not in j.objetos:
                return False
            j.flechas = min(30, j.flechas + 3)
        elif t == 'llave':
            self.est['llaves'] += 1
            self.limitar_llaves(self.mid)
            self.avisar("¡Llave pequeña! Abre una puerta cerrada", 200)
        elif t == 'llave_jefe':
            self.est['llave_jefe'] = True
            self.avisar("¡Llave del jefe! Ya puedes abrir su puerta", 220)
        elif t == 'corazon_cont':            # lo reciben todos los jugadores
            if self.clave_corazon() in self.corazones_cogidos:
                return True
            self.corazones_cogidos.add(self.clave_corazon())
            for o in self.jugs:
                o.corazones += 1
                o.vida = o.corazones * 2
            self.avisar("¡Contenedor de corazón! +1 corazón máximo", 220)
            if self.mid == 1 and self.sk == '0,3':
                self.logro('secreto')
            if self.mid == 3 and self.sk == '0,3':
                self.evento('gruta')
        elif t == 'arco':                    # el objeto de la mazmorra es para todos
            for o in self.jugs:
                if 'arco' not in o.objetos:
                    o.objetos.append('arco')
                o.flechas = min(30, o.flechas + 10)
                o.sel = o.objetos.index('arco')
            self.logro('arquero')
            tecla = "K" if self.nj == 1 else "G (J1) u O (J2)"
            self.hablar([("Tiro", "¡El Arco del Bosque! Con %s disparo flechas. Cambiar de objeto: "
                                  "Q/E." % tecla),
                         ("Tiro", "Las antorchas lejanas por fin están a mi alcance...")])
        elif t in ('gancho', 'vara', 'luz'):  # objeto de la mazmorra: para todos
            for o in self.jugs:
                if t not in o.objetos:
                    o.objetos.append(t)
                o.sel = o.objetos.index(t)
            self.logro(t)
            tecla = "K" if self.nj == 1 else "G (J1) u O (J2)"
            if t == 'gancho':
                texto = [("Tiro", "¡El Gancho de Cadena! Con %s lo lanzo: se engancha a los postes "
                                  "de piedra y me lleva volando sobre la lava." % tecla),
                         ("Tiro", "También aturde a los enemigos y me trae los objetos lejanos.")]
            elif t == 'luz':
                texto = [("Tiro", "¡El Orbe de Luz! Con %s suelta una onda de luz que deshace "
                                  "los muros de ceniza." % tecla),
                         ("Tiro", "También aturde a los enemigos... y quizá sirva contra el "
                                  "mismísimo Vortak.")]
            else:
                texto = [("Tiro", "¡La Vara de Brasas! Con %s lanzo bolas de fuego que derriten "
                                  "el hielo y encienden antorchas." % tecla),
                         ("Tiro", "Guarda 3 bolas de fuego y recarga una cada 2 segundos.")]
            self.hablar(texto)
        elif t == 'cristal':
            self.superar_mazmorra()
        return True

    def superar_mazmorra(self):
        if self.mid not in self.superadas:
            self.superadas.append(self.mid)
        for j in self.jugs:
            j.vida = j.corazones * 2
            j.vivo = True
        self.logro({1: 'bosque', 2: 'fuego', 3: 'hielo', 4: 'pruebas'}.get(self.mid, ''))
        if {1, 2, 3} <= set(self.superadas):
            self.logro('tres')
        if self.nj == 2:
            self.logro('coop')
        self.guardar()
        self.hablar(list(self.dg.get('final', [])) or [("Luma (voz)", "¡Bien hecho!")],
                    despues=self.salir_a_aldea)

    # ---- enemigos ----
    def crear_enemigo(self, ch, x, y):
        base = dict(x=x, y=y, flash=0, kbx=0.0, kby=0.0, kbt=0, t=random.randint(0, 60),
                    vx=0.0, vy=0.0, cd=random.randint(30, 90), carga=0, modo='vagar', dano=1,
                    inv_j=0, oculto=False, aturd=0)
        if ch == 'b':
            return Obj(tipo='babosa', w=22, h=22, hp=2, **base)
        if ch == 'p':
            return Obj(tipo='planta', w=24, h=24, hp=3, **base)
        if ch in 'eE':
            b = dict(base)
            b.update(vx=1.3 if ch == 'e' else 0.0, vy=1.3 if ch == 'E' else 0.0)
            return Obj(tipo='escarabajo', w=22, h=22, hp=2, **b)
        if ch == 'm':
            return Obj(tipo='murcielago', w=16, h=14, hp=1, **base)
        if ch == 'c':                                     # chispa: rebota en diagonal
            b = dict(base)
            b.update(vx=random.choice((-1.5, 1.5)), vy=random.choice((-1.5, 1.5)))
            return Obj(tipo='chispa', w=14, h=14, hp=1, **b)
        if ch == 'k':                                     # gólem: lento y duro
            return Obj(tipo='golem', w=26, h=26, hp=5, **base)
        if ch == 't':                                     # torreta: no se mueve
            return Obj(tipo='torreta', w=24, h=24, hp=4, **base)
        if ch == 'l':                                     # limo: al morir se parte en dos
            return Obj(tipo='limo', w=26, h=24, hp=3, **base)
        if ch == 'd':                                     # sombra: aparece y embiste
            return Obj(tipo='sombra', w=18, h=20, hp=2, **base)
        if ch == 'q':                                     # caballero con escudo
            return Obj(tipo='caballero', w=22, h=24, hp=4, cara='S', giro=0, **base)
        # ---- jefes (uno por mazmorra) ----
        b = dict(base)
        b.update(dano=2, estado='mover', t=0, fase=1)
        if self.mid == 2:
            b.update(aturd=0, pozo=0)
            return Obj(tipo='jefe', jefe='brasaurio', nombre="BRASAURIO, LA SALAMANDRA VOLCÁNICA",
                       w=48, h=40, hp=24, hpmax=24, **b)
        if self.mid == 6:
            b.update(estado='flotar', cristales=[], t2=0, vdx=0.0, vdy=0.0)
            return Obj(tipo='jefe', jefe='hueca', nombre="LUMA, LA LLAMA HUECA",
                       w=34, h=46, hp=40, hpmax=40, **b)
        if self.mid == 5:
            b.update(estado='flotar', escudo=True, t_escudo=0, t_copias=0, t2=0, vdx=0.0, vdy=0.0)
            return Obj(tipo='jefe', jefe='vortak', nombre="VORTAK, EL REY CENIZA",
                       w=30, h=44, hp=36, hpmax=36, **b)
        if self.mid == 4:
            b.update(aturd=0, alto=False)
            return Obj(tipo='jefe', jefe='custodio', nombre="EL CUSTODIO DE LAS PRUEBAS",
                       w=44, h=44, hp=30, hpmax=30, **b)
        if self.mid == 3:
            b.update(estado='flotar', regenero=False,
                     cristales=[{'a': i * 2.094, 'hp': 2, 'flash': 0} for i in range(3)])
            return Obj(tipo='jefe', jefe='gelida', nombre="GÉLIDA, LA DAMA DE ESCARCHA",
                       w=30, h=42, hp=24, hpmax=24, **b)
        b.update(vx=1.0)
        return Obj(tipo='jefe', jefe='raigon', nombre="RAIGÓN, EL ÁRBOL HUECO",
                   w=52, h=52, hp=24, hpmax=24, **b)

    def herir_enemigo(self, e, dano, fx, fy, fuente='espada'):
        """Daño a un enemigo. 'fuente' dice con qué: espada, flecha, bomba, gancho o fuego."""
        if e.oculto:
            return
        if e.tipo == 'caballero' and e.aturd <= 0 and fuente in ('espada', 'flecha', 'gancho'):
            v = VEC[e.cara]                           # el escudo para los golpes de frente
            if (round(fx), round(fy)) == (-v[0], -v[1]):
                if fuente == 'gancho':
                    e.aturd = 90                      # el gancho le desequilibra
                    e.flash = 6
                else:
                    self.chispas_metal(e.x, e.y)
                return
        if e.tipo == 'jefe':
            if e.inv_j > 0:
                return
            if e.jefe == 'vortak':
                if (e.fase == 1 and e.escudo) or (e.fase == 3 and e.estado != 'aturdido'):
                    self.chispas_metal(e.x, e.y)      # escudo de ceniza / furia
                    return
            if e.jefe == 'hueca':
                if (e.fase == 1 and e.aturd <= 0) or (e.fase == 2 and e.cristales) or \
                        (e.fase == 3 and e.estado != 'aturdido'):
                    self.chispas_metal(e.x, e.y)      # su velo de llamas la protege
                    return
            if e.jefe == 'brasaurio' and e.aturd <= 0:
                # Su coraza de magma solo cede si lo aturdes con el gancho o una bomba
                if fuente in ('gancho', 'bomba'):
                    e.aturd = 170
                    e.estado, e.t = 'mover', 0
                    e.flash = 8
                    self.avisar("¡Brasaurio está aturdido! ¡Ahora!", 120)
                else:
                    self.chispas_metal(e.x, e.y)
                return
            if e.jefe == 'custodio':
                if e.fase == 2 and fuente not in ('flecha', 'fuego'):
                    self.chispas_metal(e.x, e.y)          # vuela alto: solo flechas o fuego
                    return
                if e.fase == 3 and e.aturd <= 0:
                    if fuente in ('gancho', 'bomba'):
                        e.aturd = 160
                        e.flash = 8
                        self.avisar("¡El Custodio se tambalea! ¡Ahora!", 120)
                    else:
                        self.chispas_metal(e.x, e.y)
                    return
            if e.jefe == 'gelida' and e.cristales:
                self.chispas_metal(e.x, e.y)              # el escudo de cristales la protege
                return
            e.inv_j = 16
        if e.tipo == 'golem' and fuente == 'fuego' and self.dg['tema'] == 'hielo':
            dano += 2
        e.hp -= dano
        e.flash = 8
        if e.tipo not in ('jefe', 'torreta'):
            k = 2.0 if e.tipo == 'golem' else 4.0
            e.kbx, e.kby, e.kbt = fx * k, fy * k, 7
        if e.hp <= 0:
            self.matar_enemigo(e)

    def chispas_metal(self, x, y):
        """Chispas grises: el golpe no hace daño."""
        for _ in range(5):
            self.particulas.append([x, y, random.uniform(-2, 2), random.uniform(-2.5, 0), 14,
                                    '#d0d0d8'])

    def pos_cristal(self, e, cr):
        return e.x + math.cos(cr['a']) * 38, e.y + math.sin(cr['a']) * 30

    def golpear_cristales(self, x, y, w, h, dano, j=None):
        """Golpea los cristales que protegen a Gélida. Devuelve True si dio a alguno."""
        dio = False
        for e in self.enemigos:
            if e.tipo != 'jefe' or e.jefe not in ('gelida', 'hueca') or e.oculto:
                continue
            for cr in e.cristales[:]:
                px, py = self.pos_cristal(e, cr)
                if not solapan(x, y, w, h, px, py, 16, 16):
                    continue
                if j is not None:
                    k = ('cristal', id(cr))
                    if k in j.golpeados:
                        continue
                    j.golpeados.add(k)
                cr['hp'] -= dano
                cr['flash'] = 6
                dio = True
                if cr['hp'] <= 0:
                    e.cristales.remove(cr)
                    for _ in range(8):
                        self.particulas.append([px, py, random.uniform(-2, 2),
                                                random.uniform(-2.5, 0.5), 22, '#bff3ff'])
                    if not e.cristales:
                        self.avisar("¡El escudo de Gélida se ha roto!", 130)
        return dio

    def matar_enemigo(self, e):
        if e not in self.enemigos:
            return
        self.enemigos.remove(e)
        if getattr(e, 'ide', None):
            self.est['muertos'].add(e.ide)
        self.evento('enemigo')
        if e.tipo == 'caballero':
            self.evento('caballero')
        if e.tipo == 'limo':                    # el limo se parte en dos limitos
            for dx in (-10, 10):
                h = self.crear_enemigo('b', e.x + dx, e.y)
                h.tipo, h.w, h.h, h.hp = 'limito', 14, 14, 1
                self.enemigos.append(h)
        if e.tipo == 'copia':
            for _ in range(8):
                self.particulas.append([e.x, e.y, random.uniform(-2, 2), random.uniform(-2.5, 0.5),
                                        22, '#6a6a72'])
            return
        for _ in range(10 if e.tipo == 'jefe' else 6):
            self.particulas.append([e.x, e.y, random.uniform(-2.5, 2.5),
                                    random.uniform(-3, 0.5), 26, '#f4f0c0'])
        if e.tipo == 'jefe':
            self.evento('jefe')
            self.enemigos = []                # sus esbirros desaparecen con él
            self.semillas, self.caidas = [], []
            if self.sin_dano:
                self.logro('intacto')
            if self.modo == 'bossrush':           # en el Boss Rush no hay escenas
                self.oscuro = False
                self.jefe_vencido()
            elif e.jefe == 'vortak':
                self.empezar_escena(e.x, e.y)
            elif e.jefe == 'hueca':
                self.oscuro = False
                self.empezar_pueblo()
        else:
            self.soltar(e.x, e.y)
        if not self.enemigos and self.sk not in self.est['limpias']:
            self.est['limpias'].add(self.sk)
            if self.trampa_activa:
                self.trampa_activa = False
                self.avisar("¡Las puertas se abren!", 150)
            self.sacar_botin()
            if e.tipo == 'jefe':
                if any(d.tipo == 'corazon_cont' for d in self.drops):
                    self.avisar("¡Coge el corazón y después toca el cristal para salir!", 420)
                else:
                    self.avisar("Toca el cristal para salir de la mazmorra", 300)

    def actualizar_enemigos(self):
        for e in self.enemigos[:]:
            ob = self.objetivo(e.x, e.y)          # a quién persigue/apunta este enemigo
            hx, hy = ob.x, ob.y
            if e.flash > 0:
                e.flash -= 1
            if e.inv_j > 0:
                e.inv_j -= 1
            if e.kbt > 0 and e.tipo != 'jefe':
                self.mover_ent(e, e.kbx, e.kby)
                e.kbt -= 1
                continue
            if e.tipo != 'jefe' and e.aturd > 0:      # aturdido: quieto e inofensivo
                e.aturd -= 1
                continue
            t = e.tipo
            if t in ('babosa', 'limo', 'limito'):
                e.t += 1
                ciclo = e.t % 70
                if ciclo == 0:
                    if math.hypot(hx - e.x, hy - e.y) < 150:
                        ang = math.atan2(hy - e.y, hx - e.x)
                    else:
                        ang = random.uniform(0, 6.283)
                    vel = {'babosa': 1.05, 'limo': 0.8, 'limito': 1.7}[t]
                    e.vx, e.vy = math.cos(ang) * vel, math.sin(ang) * vel
                if ciclo < 36:
                    self.mover_ent(e, e.vx, e.vy)
            elif t == 'escarabajo':
                if not self.mover_ent(e, e.vx, e.vy):
                    e.vx, e.vy = -e.vx, -e.vy
            elif t == 'planta':
                e.cd -= 1
                if e.cd <= 0 and e.carga == 0 and math.hypot(hx - e.x, hy - e.y) < 240:
                    e.carga = 24
                    e.cd = 130
                if e.carga > 0:
                    e.carga -= 1
                    if e.carga == 0:
                        self.disparar_semilla(e.x, e.y, math.atan2(hy - e.y, hx - e.x), 2.0)
            elif t == 'murcielago':
                self.ia_murcielago(e)
            elif t == 'chispa':
                if not self.mover_ent(e, e.vx, 0):
                    e.vx = -e.vx
                if not self.mover_ent(e, 0, e.vy):
                    e.vy = -e.vy
            elif t == 'golem':
                e.t += 1
                ang = math.atan2(hy - e.y, hx - e.x)
                self.mover_ent(e, math.cos(ang) * 0.55, math.sin(ang) * 0.55)
            elif t == 'caballero':
                e.giro -= 1
                if e.giro <= 0:                       # se gira despacio hacia ti
                    dx, dy = hx - e.x, hy - e.y
                    e.cara = ('E' if dx > 0 else 'W') if abs(dx) > abs(dy) else ('S' if dy > 0 else 'N')
                    e.giro = 40
                ang = math.atan2(hy - e.y, hx - e.x)
                self.mover_ent(e, math.cos(ang) * 0.75, math.sin(ang) * 0.75)
            elif t == 'copia':
                self.mover_ilusion(e)
            elif t == 'sombra':
                self.ia_sombra(e, hx, hy)
            elif t == 'torreta':
                e.cd -= 1
                if e.cd == 30:
                    e.carga = 30
                if e.carga > 0:
                    e.carga -= 1
                if e.cd <= 0:
                    e.cd = 120
                    e.t += 1
                    base_a = 0 if e.t % 2 else math.pi / 4      # alterna + y x
                    for i in range(4):
                        self.disparar_semilla(e.x, e.y, base_a + i * math.pi / 2, 1.8)
            elif t == 'jefe':
                self.ia_jefe(e)
                if e.jefe in ('gelida', 'hueca'):              # sus cristales también hacen daño
                    for cr in e.cristales:
                        if cr['flash'] > 0:
                            cr['flash'] -= 1
                        px, py = self.pos_cristal(e, cr)
                        for j in self.vivos():
                            if solapan(j.x, j.y, 14, 14, px, py, 12, 12):
                                self.danar_heroe(j, 1, px, py)
            if e.oculto or e not in self.enemigos or getattr(e, 'alto', False) or \
                    (e.tipo == 'sombra' and e.modo == 'vagar'):
                continue
            for j in self.vivos():
                if solapan(j.x, j.y, 16, 16, e.x, e.y, e.w - 4, e.h - 4):
                    self.danar_heroe(j, e.dano, e.x, e.y)

    def ia_murcielago(self, e):
        ob = self.objetivo(e.x, e.y)
        e.t += 1
        if e.modo == 'vagar':
            if e.t % 40 == 1:
                ang = random.uniform(0, 6.283)
                e.vx, e.vy = math.cos(ang) * 1.2, math.sin(ang) * 1.2
            if e.t > 130:
                e.modo, e.t = 'picar', 0
                ang = math.atan2(ob.y - e.y, ob.x - e.x)
                e.vx, e.vy = math.cos(ang) * 2.6, math.sin(ang) * 2.6
        elif e.t > 45:
            e.modo, e.t = 'vagar', 0
        e.x += e.vx
        e.y += e.vy
        # el murciélago vuela: solo lo frenan los bordes de la sala
        if e.x < T + 8 or e.x > (COLS - 1) * T - 8:
            e.x = max(T + 8, min((COLS - 1) * T - 8, e.x))
            e.vx = -e.vx
        if e.y < T + 8 or e.y > (FILAS - 1) * T - 8:
            e.y = max(T + 8, min((FILAS - 1) * T - 8, e.y))
            e.vy = -e.vy

    def disparar_semilla(self, x, y, ang, vel):
        """Disparo enemigo. Su aspecto depende del tema (semilla, bola de fuego, esquirla)."""
        self.semillas.append(Obj(x=x, y=y, vx=math.cos(ang) * vel, vy=math.sin(ang) * vel,
                                 tema=self.dg['tema']))

    def ia_jefe(self, e):
        getattr(self, 'ia_' + e.jefe)(e)

    def ia_raigon(self, e):
        """Raigón, el Árbol Hueco. Tiene 3 fases según su vida."""
        ob = self.objetivo(e.x, e.y)
        fase = 1 if e.hp > 16 else (2 if e.hp > 8 else 3)
        if fase != e.fase:
            e.fase, e.estado, e.t = fase, 'mover', 0
            self.avisar("¡Raigón se enfurece!", 120)
        e.t += 1
        izq, der = 2.5 * T, (COLS - 2.5) * T
        if e.estado == 'mover':
            # Fases 1 y 3: se pasea disparando. Fase 2: lo hace poco antes de cargar.
            e.x += e.vx * (1.0 if fase < 3 else 1.6)
            if e.x < izq or e.x > der:
                e.vx = -e.vx
                e.x = max(izq, min(der, e.x))
            e.y += (3.3 * T - e.y) * 0.05
            cadencia = 105 if fase == 1 else (130 if fase == 2 else 80)
            if e.t % cadencia == cadencia - 1:
                a = math.atan2(ob.y - e.y, ob.x - e.x)
                if fase == 3:                                   # anillo de 8 semillas
                    off = random.uniform(0, 1)
                    for i in range(8):
                        self.disparar_semilla(e.x, e.y + 14, off + i * math.pi / 4, 1.7)
                else:                                           # abanico de 3
                    for da in (-0.4, 0, 0.4):
                        self.disparar_semilla(e.x, e.y + 14, a + da, 1.9)
            if fase >= 2 and e.t > (190 if fase == 2 else 150):
                e.estado, e.t = 'prep', 0
        elif e.estado == 'prep':                                # tiembla antes de embestir
            if e.t >= 40:
                a = math.atan2(ob.y - e.y, ob.x - e.x)
                e.vdx, e.vdy = math.cos(a) * 3.6, math.sin(a) * 3.6
                e.estado, e.t = 'carga', 0
        elif e.estado == 'carga':
            nx, ny = e.x + e.vdx, e.y + e.vdy
            cx = max(T + 28, min((COLS - 1) * T - 28, nx))
            cy = max(T + 28, min((FILAS - 1) * T - 28, ny))
            choco = (cx != nx) or (cy != ny)
            e.x, e.y = cx, cy
            if choco or e.t > 70:
                e.estado, e.t = 'aturdido', 0
                if sum(1 for o in self.enemigos if o.tipo == 'babosa') < 3:
                    self.enemigos.append(self.crear_enemigo('b', e.x, e.y + 36))
        elif e.estado == 'aturdido':
            if e.t >= (70 if fase == 2 else 45):
                e.estado, e.t = 'mover', 0

    # Centros de los 4 pozos de lava de la sala de Brasaurio
    POZOS = [(3 * T, 3 * T), (12 * T, 3 * T), (3 * T, 8 * T), (12 * T, 8 * T)]

    def ia_brasaurio(self, e):
        """Brasaurio, la Salamandra Volcánica.
        Fase 1: camina hacia ti y escupe fuego.  Fase 2: se sumerge en la lava y sale por
        otro pozo lanzando un anillo de fuego.  Fase 3: más rápido y llama a sus chispas.
        Su coraza solo cede si la aturdes con el GANCHO (o una bomba)."""
        ob = self.objetivo(e.x, e.y)
        fase = 1 if e.hp > 16 else (2 if e.hp > 8 else 3)
        if fase != e.fase:
            e.fase = fase
            e.aturd = 0
            e.estado, e.t = 'sumergir', 0
            self.avisar("¡Brasaurio ruge y se lanza a la lava!", 130)
        e.t += 1
        if e.aturd > 0:                             # aturdido: quieto y vulnerable
            e.aturd -= 1
            return
        if e.estado == 'mover':
            vel = (0.7, 1.0, 1.35)[fase - 1]
            a = math.atan2(ob.y - e.y, ob.x - e.x)
            e.x = max(T + 26, min((COLS - 1) * T - 26, e.x + math.cos(a) * vel))
            e.y = max(T + 22, min((FILAS - 1) * T - 22, e.y + math.sin(a) * vel))
            cad = (110, 95, 75)[fase - 1]
            if e.t % cad == cad - 1:
                n = 3 if fase < 3 else 5
                for i in range(n):
                    self.disparar_semilla(e.x, e.y, a + (i - (n - 1) / 2) * 0.35, 2.2)
            if fase >= 2 and e.t > 270:
                e.estado, e.t = 'sumergir', 0
        elif e.estado == 'sumergir':                # va hacia el pozo más cercano
            px, py = min(self.POZOS, key=lambda p: (p[0] - e.x) ** 2 + (p[1] - e.y) ** 2)
            d = math.hypot(px - e.x, py - e.y)
            if d < 4 or e.t > 150:
                e.x, e.y = px, py
                e.oculto = True
                e.estado, e.t = 'bajo', 0
                e.pozo = self.POZOS.index((px, py))
            else:
                e.x += (px - e.x) / d * 2.6
                e.y += (py - e.y) / d * 2.6
        elif e.estado == 'bajo':                    # bajo la lava: invisible e invulnerable
            if e.t >= 80:
                otros = [i for i in range(4) if i != e.pozo]
                e.pozo = random.choice(otros)
                e.x, e.y = self.POZOS[e.pozo]
                e.oculto = False
                e.estado, e.t = 'emerger', 0
                n = 8 if fase < 3 else 12
                for i in range(n):
                    self.disparar_semilla(e.x, e.y, i * 2 * math.pi / n, 1.9)
                if fase == 3 and sum(1 for o in self.enemigos if o.tipo == 'chispa') < 3:
                    for _ in range(2):
                        self.enemigos.append(self.crear_enemigo('c', 7 * T + 16, 5 * T + 16))
        elif e.estado == 'emerger':
            if e.t >= 40:
                e.estado, e.t = 'mover', 0

    def ia_vortak(self, e):
        """VORTAK, EL REY CENIZA.
        Fase 1: le cubre un escudo de ceniza: rómpelo con el ORBE DE LUZ y golpéale.
        Fase 2: se divide en copias. La de verdad tiene sombra (la luz borra las copias).
        Fase 3: furia: embiste contra las paredes (después queda aturdido) y llueven brasas."""
        ob = self.objetivo(e.x, e.y)
        fase = 1 if e.hp > 24 else (2 if e.hp > 12 else 3)
        if fase != e.fase:
            e.fase, e.t, e.estado = fase, 0, 'mover'
            if fase == 2:
                e.escudo = False
                self.crear_copias(e)
                self.avisar("¡Vortak se divide! Solo uno tiene sombra...", 200)
            else:
                self.enemigos = [o for o in self.enemigos if o.tipo != 'copia']
                self.avisar("¡Vortak arde de furia! Esquiva sus embestidas", 200)
        e.t += 1
        if fase == 1:
            if not e.escudo:
                e.t_escudo -= 1
                if e.t_escudo <= 0:
                    e.escudo = True
                    self.avisar("La ceniza vuelve a cubrir a Vortak", 100)
            e.x += (240 + math.sin(e.t * 0.013) * 140 - e.x) * 0.03
            e.y += (3 * T + math.sin(e.t * 0.04) * 12 - e.y) * 0.05
            if e.t % 95 == 94:
                a = math.atan2(ob.y - e.y, ob.x - e.x)
                for da in (-0.3, 0, 0.3):
                    self.disparar_semilla(e.x, e.y, a + da, 2.0)
            if e.t % 260 == 130 and sum(1 for o in self.enemigos if o.tipo == 'caballero') < 2:
                self.enemigos.append(self.crear_enemigo('q', random.choice((3, 11)) * T + 16,
                                                        8 * T + 16))
        elif fase == 2:
            self.mover_ilusion(e)
            if not any(o.tipo == 'copia' for o in self.enemigos):
                e.t_copias += 1
                if e.t_copias > 200:
                    self.crear_copias(e)
        else:
            e.t2 += 1
            if e.t2 % 130 == 0:                               # lluvia de brasas
                for j in self.vivos():
                    self.caidas.append(Obj(x=j.x, y=j.y, t=55, fuego=True))
            if e.estado == 'mover':
                a = math.atan2(ob.y - e.y, ob.x - e.x)
                e.x += math.cos(a) * 0.8
                e.y += math.sin(a) * 0.8
                if e.t > 110:
                    e.estado, e.t = 'prep', 0
            elif e.estado == 'prep':                          # tiembla y se prepara
                if e.t >= 35:
                    a = math.atan2(ob.y - e.y, ob.x - e.x)
                    e.vdx, e.vdy = math.cos(a) * 4.2, math.sin(a) * 4.2
                    e.estado, e.t = 'carga', 0
            elif e.estado == 'carga':
                nx, ny = e.x + e.vdx, e.y + e.vdy
                cx = max(T + 20, min((COLS - 1) * T - 20, nx))
                cy = max(T + 26, min((FILAS - 1) * T - 26, ny))
                e.x, e.y = cx, cy
                if cx != nx or cy != ny or e.t > 80:
                    e.estado, e.t = 'aturdido', 0
                    for _ in range(10):
                        self.particulas.append([e.x, e.y, random.uniform(-3, 3),
                                                random.uniform(-3, 0), 22, '#8a7a7a'])
            elif e.estado == 'aturdido':
                if e.t >= 85:
                    e.estado, e.t = 'mover', 0
        e.x = max(T + 20, min((COLS - 1) * T - 20, e.x))
        e.y = max(T + 26, min((FILAS - 1) * T - 26, e.y))

    def ia_sombra(self, e, hx, hy):
        """Sombra: vaga casi invisible, aparece junto a ti, avisa y embiste."""
        e.t += 1
        if e.modo == 'vagar':
            a = math.atan2(hy - e.y, hx - e.x)
            self.mover_ent(e, math.cos(a) * 0.4, math.sin(a) * 0.4)
            if e.t >= 150:
                for _ in range(10):                            # busca un hueco cerca de ti
                    a = random.uniform(0, 6.283)
                    nx, ny = hx + math.cos(a) * 70, hy + math.sin(a) * 70
                    if not self.colisiona(nx, ny, e.w, e.h, False, e):
                        e.x, e.y = nx, ny
                        break
                e.modo, e.t = 'aviso', 0
        elif e.modo == 'aviso':
            if e.t >= 32:
                a = math.atan2(hy - e.y, hx - e.x)
                e.vx, e.vy = math.cos(a) * 3.6, math.sin(a) * 3.6
                e.modo, e.t = 'embestida', 0
        else:
            if not self.mover_ent(e, e.vx, e.vy) or e.t > 26:
                e.modo, e.t = 'vagar', random.randint(0, 50)

    def ia_hueca(self, e):
        """LUMA, LA LLAMA HUECA (su forma real).
        Fase 1: un velo de llamas negras la cubre: el ORBE DE LUZ la hace caer y entonces se
                le puede golpear.
        Fase 2: cuatro llamas huecas giran a su alrededor: rómpelas para poder dañarla.
        Fase 3: apaga la luz de la sala, se teletransporta y embiste (tras chocar, queda
                aturdida)."""
        ob = self.objetivo(e.x, e.y)
        fase = 1 if e.hp > 27 else (2 if e.hp > 14 else 3)
        if fase != e.fase:
            e.fase, e.t, e.estado, e.aturd = fase, 0, 'flotar', 0
            if fase == 2:
                e.cristales = [{'a': i * 1.5708, 'hp': 2, 'flash': 0} for i in range(4)]
                self.avisar("¡Llamas huecas la protegen! Rómpelas", 180)
            else:
                e.cristales = []
                self.oscuro = True
                self.avisar("¡Todo se oscurece! Atenta a su embestida", 200)
        e.t += 1
        for cr in e.cristales:
            cr['a'] += 0.04
        if e.aturd > 0:                                        # caída al suelo, vulnerable
            e.aturd -= 1
            e.y += (5.5 * T - e.y) * 0.08
            return
        if fase < 3:
            e.x += (240 + math.sin(e.t * 0.014) * 140 - e.x) * 0.03
            e.y += (3 * T + math.sin(e.t * 0.05) * 10 - e.y) * 0.06
            cad = 85 if fase == 1 else 95
            if e.t % cad == cad - 1:
                if fase == 1:
                    a = math.atan2(ob.y - e.y, ob.x - e.x)
                    for i in range(5):
                        self.disparar_semilla(e.x, e.y, a + (i - 2) * 0.28, 2.0)
                else:
                    off = random.uniform(0, 1)
                    for i in range(10):
                        self.disparar_semilla(e.x, e.y, off + i * 0.628, 1.7)
            if e.t % 210 == 105:                               # pilares de fuego negro
                for j in self.vivos():
                    self.caidas.append(Obj(x=j.x, y=j.y, t=55, fuego=True))
            return
        if e.estado == 'flotar':                               # fase 3, a oscuras
            if e.t > 90:
                e.x = random.uniform(2.5 * T, 12.5 * T)
                e.y = random.uniform(2 * T, 4 * T)
                e.estado, e.t = 'prep', 0
        elif e.estado == 'prep':
            if e.t >= 40:
                a = math.atan2(ob.y - e.y, ob.x - e.x)
                e.vdx, e.vdy = math.cos(a) * 4.4, math.sin(a) * 4.4
                e.estado, e.t = 'carga', 0
        elif e.estado == 'carga':
            nx, ny = e.x + e.vdx, e.y + e.vdy
            cx = max(T + 20, min((COLS - 1) * T - 20, nx))
            cy = max(T + 26, min((FILAS - 1) * T - 26, ny))
            e.x, e.y = cx, cy
            if cx != nx or cy != ny or e.t > 80:
                e.estado, e.t = 'aturdido', 0
        elif e.estado == 'aturdido':
            if e.t >= 80:
                e.estado, e.t = 'flotar', 0

    def crear_copias(self, e):
        """Tres ilusiones de Vortak. Se mueven y disparan igual que él, pero no tienen sombra."""
        e.t_copias = 0
        for _ in range(3):
            c = self.crear_enemigo('b', e.x, e.y)
            c.tipo, c.w, c.h, c.hp, c.dano = 'copia', 30, 44, 1, 1
            c.cd = random.randint(20, 80)
            self.enemigos.append(c)
        e.cd = 0

    def mover_ilusion(self, e):
        """Movimiento de Vortak en la fase 2 (y de sus copias): va de un sitio a otro."""
        e.cd -= 1
        if e.cd <= 0 or not hasattr(e, 'dest'):
            e.dest = (random.uniform(2.5 * T, 12.5 * T), random.uniform(2 * T, 6 * T))
            e.cd = random.randint(90, 150)
        dx, dy = e.dest[0] - e.x, e.dest[1] - e.y
        d = math.hypot(dx, dy)
        if d > 2:
            e.x += dx / d * 1.6
            e.y += dy / d * 1.6
        e.t += 1
        if e.t % 110 == (55 if e.tipo == 'copia' else 0):
            ob = self.objetivo(e.x, e.y)
            self.disparar_semilla(e.x, e.y, math.atan2(ob.y - e.y, ob.x - e.x), 2.0)

    # ------------------------------------------------------------------
    # ESCENA FINAL: Vortak se deshace en ceniza y Luma queda libre
    # ------------------------------------------------------------------
    JAULA = (12 * T + 16, 2 * T + 8)          # dónde está la jaula de Luma (salón del trono)

    def empezar_escena(self, x, y):
        self.esc = Obj(tipo='final', t=0, modo='ceniza', vx=x, vy=y, lx=self.JAULA[0],
                       ly=self.JAULA[1], scroll=0)
        self.estado = 'escena'
        for j in self.jugs:
            j.espada_t, j.gancho, j.moviendo = 0, None, False
            j.vivo, j.vida = True, j.corazones * 2
        self.semillas, self.caidas, self.bolas = [], [], []

    def lineas_escena(self):
        if self.nj == 2:
            return [("Luma", "¡Tiro! ¡Nara! Sabía que vendríais. Sentía vuestro valor cada vez "
                             "que hablábamos por la piedra."),
                    ("Nara", "Se acabó, Luma. Vortak se ha convertido en ceniza."),
                    ("Luma", "La Llama Viva vuelve a arder. Mirad... el humo se aparta del valle."),
                    ("Luma", "Volvamos a casa. El Valle de Ámbar os debe todo, héroes.")]
        return [("Luma", "¡Tiro! Sabía que vendrías. Sentía tu valor cada vez que hablábamos "
                         "por la piedra."),
                ("Tiro", "Se acabó, Luma. Vortak se ha convertido en ceniza."),
                ("Luma", "La Llama Viva vuelve a arder. Mira... el humo se aparta del valle."),
                ("Luma", "Volvamos a casa. El Valle de Ámbar te debe todo, héroe.")]

    def logica_escena(self, pul):
        es = self.esc
        if es.tipo == 'traicion':
            return self.logica_traicion(pul)
        if es.tipo == 'pueblo':
            return self.logica_pueblo(pul)
        es.t += 1
        if 'escape' in pul:                           # saltar la escena
            if es.modo == 'creditos':
                self.terminar_escena()
            else:
                es.modo, es.t, es.scroll = 'creditos', 0, 0
            return
        if es.modo == 'ceniza':                       # Vortak se deshace
            if es.t % 2 == 0:
                self.particulas.append([es.vx + random.uniform(-14, 14), es.vy + random.uniform(-30, 30),
                                        random.uniform(-0.6, 0.6), random.uniform(-2.2, -0.6), 40,
                                        random.choice(('#6a6a72', '#8a7a7a', '#ff8a2a'))])
            if es.t > 150:
                es.modo, es.t = 'jaula', 0
        elif es.modo == 'jaula':                      # la jaula se rompe
            if es.t == 20:
                for _ in range(16):
                    self.particulas.append([self.JAULA[0], self.JAULA[1], random.uniform(-3, 3),
                                            random.uniform(-3, 0.5), 30, '#8a8a92'])
            if es.t > 70:
                es.modo, es.t = 'camina', 0
        elif es.modo == 'camina':                     # Luma corre hacia el héroe
            j = self.jugs[0]
            dx, dy = j.x - es.lx, (j.y - 30) - es.ly
            d = math.hypot(dx, dy)
            if d > 3 and es.t < 400:
                es.lx += dx / d * 1.4
                es.ly += dy / d * 1.4
            else:
                for jj in self.jugs:
                    jj.cara = 'N'
                es.modo = 'dialogo'
                self.dialogo, self.dlg_i = self.lineas_escena(), 0
        elif es.modo == 'dialogo':
            if self.acepto(pul):
                self.dlg_i += 1
                if self.dlg_i >= len(self.dialogo):
                    es.modo, es.t = 'luz', 0
        elif es.modo == 'luz':                        # la luz llena la sala
            if es.t > 100:
                es.modo, es.t, es.scroll = 'creditos', 0, 0
        elif es.modo == 'creditos':
            es.scroll += 0.6
            if (self.acepto(pul) and es.t > 120) or es.scroll > len(self.creditos()) * 26 + 420:
                self.terminar_escena()
        for p in self.particulas[:]:
            p[0] += p[2]
            p[1] += p[3]
            p[4] -= 1
            if p[4] <= 0:
                self.particulas.remove(p)

    def creditos(self):
        heroes = "Tiro y Nara" if self.nj == 2 else "Tiro"
        if self.esc and self.esc.tipo == 'pueblo':
            return ["EPÍLOGO", "", "Cuando todo parecía perdido,", "el pueblo entero acudió.", "",
                    "La Llama Viva no era de nadie:", "era de todos.", "", "",
                    "Héroe: " + heroes, "", "Con la ayuda de:",
                    "Pico, Mina, Gaspar, Ovillo, Yunque", "Rocco, Salvia, Nilo, Brisa",
                    "Kord, Bruno y Mapi", "", "Jugador: " + self.usuario, "", "",
                    "Lo que de verdad importa", "es la gente que te apoya.", "", "",
                    "FIN", "(esta vez, de verdad)"]
        return ["MAZMORRAS", "El Rey Ceniza", "", "", "Héroe: " + heroes, "",
                "La sabia: Luma", "", "El villano: Vortak, el Rey Ceniza", "",
                "Guardianes vencidos:", "Raigón, el Árbol Hueco", "Brasaurio, la Salamandra Volcánica",
                "Gélida, la Dama de Escarcha", "El Custodio de las Pruebas", "",
                "Gente del valle:", "Pico, Mina, Gaspar, Ovillo, Yunque",
                "Rocco, Salvia, Nilo, Brisa, Kord", "Bruno y Mapi", "",
                "Jugador: " + self.usuario, "", "", "¡GRACIAS POR JUGAR!", "", "", "FIN"]

    def terminar_escena(self):
        if self.esc and self.esc.tipo == 'pueblo':
            return self.terminar_pueblo()
        self.esc = None
        if 5 not in self.superadas:
            self.superadas.append(5)
        self.logro('vortak')
        for j in self.jugs:
            j.vida = j.corazones * 2
            j.vivo = True
        self.estado = 'juego'
        self.entrar_en(0, (0, 0), 11 * T + 16, 8 * T + 26)
        for j in self.jugs:
            j.cara = 'N'
        self.guardar()
        self.avisar("¡Has salvado el Valle de Ámbar!", 260)

    # ------------------------------------------------------------------
    # ESCENA: LA TRAICIÓN DE LUMA
    # ------------------------------------------------------------------
    def empezar_traicion(self):
        luma = next((n for n in self.npcs if n.tipo == 'luma_sub'), None)
        lx, ly = (luma.x, luma.y) if luma else (7 * T + 16, 3 * T + 16)
        self.npcs = [n for n in self.npcs if n.tipo != 'luma_sub']
        self.esc = Obj(tipo='traicion', t=0, modo='risa', lx=lx, ly=ly, scroll=0)
        self.estado = 'escena'
        for j in self.jugs:
            j.espada_t, j.gancho, j.moviendo, j.cara = 0, None, False, 'N'
        self.enemigos, self.semillas, self.caidas = [], [], []

    def logica_traicion(self, pul):
        es = self.esc
        es.t += 1
        if es.modo == 'risa':                     # se ríe a más no poder
            if es.t > 150 or 'escape' in pul:
                es.modo = 'dialogo'
                self.dialogo, self.dlg_i = self.lineas_traicion(), 0
        elif es.modo == 'dialogo':
            if 'escape' in pul:
                self.dlg_i = len(self.dialogo)
            elif self.acepto(pul):
                self.dlg_i += 1
            if self.dlg_i >= len(self.dialogo):
                es.modo, es.t = 'oscura', 0
        elif es.modo == 'oscura':                 # se ve su forma real un instante
            if es.t > 50:
                es.modo, es.t = 'huye', 0
        elif es.modo == 'huye':                   # corre hacia el fondo de la mazmorra
            dx, dy = 7 * T + 16 - es.lx, -20 - es.ly
            d = math.hypot(dx, dy)
            es.lx += dx / d * 3.2
            es.ly += dy / d * 3.2
            if es.ly < -10 or es.t > 200:
                self.terminar_traicion()

    def lineas_traicion(self):
        yo = "Tiro" if self.nj == 1 else "Nara"
        return [("Luma", "¡JA, JA, JA! ¡Ay, qué inocente eres, héroe!"),
                ("Luma", "Ahí abajo no hay ningún jefe. Solo quería alejarte de la Llama Viva."),
                ("Luma", "Vortak nunca fue el villano: ¡era el guardián de la llama! Me encerró "
                         "para que yo no pudiera robarla."),
                ("Luma", "Y tú, tan amable, lo derrotaste y me liberaste. ¡Muchas gracias!"),
                ("Luma", "Ahora la Llama Viva será solo mía. Ven a buscarme a la cámara del "
                         "fondo... ¡si te atreves!"),
                (yo, "¿Qué...? ¡Luma, espera!")]

    def terminar_traicion(self):
        self.esc = None
        self.historia['traicion'] = True
        self.estado = 'juego'
        self.logro('engano')
        self.guardar()
        self.avisar("Luma ha huido al fondo de las raíces...", 240)

    # ------------------------------------------------------------------
    # ESCENA: EL PODER DEL POBLADO
    # ------------------------------------------------------------------
    ALDEANOS = ['mercader', 'mina', 'gaspar', 'ovillo', 'yunque', 'rocco', 'salvia', 'nilo',
                'brisa', 'kord', 'bruno', 'mapi']

    def empezar_pueblo(self):
        cx, cy = 7 * T + 16, 3 * T + 8                 # donde está Luma
        aldeanos = []
        for i, tipo in enumerate(self.ALDEANOS):        # en semicírculo alrededor del héroe
            a = math.pi * (0.08 + 0.84 * i / (len(self.ALDEANOS) - 1))
            aldeanos.append(Obj(tipo=tipo, x=7 * T + 16 + (i - 6) * 6, y=11 * T + 10,
                                tx=cx - math.cos(a) * 170, ty=cy + 40 + math.sin(a) * 130,
                                w=26, h=32, espera=i * 10))
        self.esc = Obj(tipo='pueblo', t=0, modo='golpe', bx=cx, by=cy, aldeanos=aldeanos,
                       scroll=0, tamano=1.0)
        self.estado = 'escena'
        self.oscuro = False
        self.enemigos, self.semillas, self.caidas, self.bolas = [], [], [], []
        for i, j in enumerate(self.jugs):
            j.x = 7 * T + 16 + (0 if self.nj == 1 else (-20 if i == 0 else 20))
            j.y = 7 * T + 16
            j.espada_t, j.gancho, j.moviendo, j.cara, j.vivo = 0, None, False, 'N', True

    def logica_pueblo(self, pul):
        es = self.esc
        es.t += 1
        if 'escape' in pul and es.modo != 'creditos':
            es.modo, es.t, es.scroll = 'creditos', 0, 0
            return
        if es.modo == 'golpe':                     # se levanta y lanza su último ataque
            if es.t == 70:
                for j in self.jugs:
                    j.vida = 1                       # a punto de caer
                for _ in range(24):
                    self.particulas.append([es.bx, es.by, random.uniform(-4, 4),
                                            random.uniform(-4, 3), 30, '#b88aff'])
            if es.t > 110:
                es.modo = 'dialogo1'
                self.dialogo, self.dlg_i = self.lineas_pueblo(1), 0
        elif es.modo.startswith('dialogo'):
            if self.acepto(pul):
                self.dlg_i += 1
            if self.dlg_i >= len(self.dialogo):
                sig = {'dialogo1': 'llegan', 'dialogo2': 'rayos', 'dialogo3': 'disuelve',
                       'dialogo4': 'creditos'}[es.modo]
                es.modo, es.t, es.scroll = sig, 0, 0
        elif es.modo == 'llegan':                  # el pueblo entra por la puerta
            listos = 0
            for a in es.aldeanos:
                if es.t < a.espera:
                    continue
                dx, dy = a.tx - a.x, a.ty - a.y
                d = math.hypot(dx, dy)
                if d > 2:
                    a.x += dx / d * min(2.2, d)
                    a.y += dy / d * min(2.2, d)
                else:
                    listos += 1
            if listos == len(es.aldeanos) or es.t > 600:
                for a in es.aldeanos:
                    a.x, a.y = a.tx, a.ty
                es.modo = 'dialogo2'
                self.dialogo, self.dlg_i = self.lineas_pueblo(2), 0
        elif es.modo == 'rayos':                   # ¡el poder del poblado!
            if es.t % 4 == 0:
                a = random.choice(es.aldeanos)
                self.particulas.append([a.x, a.y - 10, (es.bx - a.x) / 30, (es.by - a.y) / 30,
                                        30, '#fff2b0'])
            if es.t > 160:
                es.modo = 'dialogo3'
                self.dialogo, self.dlg_i = self.lineas_pueblo(3), 0
        elif es.modo == 'disuelve':                # la Llama Hueca se apaga
            es.tamano = max(0.0, 1 - es.t / 100)
            if es.t % 2 == 0:
                self.particulas.append([es.bx + random.uniform(-16, 16), es.by + random.uniform(-20, 20),
                                        random.uniform(-0.6, 0.6), random.uniform(-2, -0.5), 40,
                                        random.choice(('#b88aff', '#2a1a3a', '#7fffd4'))])
            if es.t > 110:
                for j in self.jugs:
                    j.vida = j.corazones * 2         # Salvia os cura
                es.modo = 'dialogo4'
                self.dialogo, self.dlg_i = self.lineas_pueblo(4), 0
        elif es.modo == 'creditos':
            es.scroll += 0.6
            if (self.acepto(pul) and es.t > 120) or es.scroll > len(self.creditos()) * 26 + 420:
                self.terminar_pueblo()
        if es.modo != 'creditos':
            for p in self.particulas[:]:
                p[0] += p[2]
                p[1] += p[3]
                p[4] -= 1
                if p[4] <= 0:
                    self.particulas.remove(p)

    def lineas_pueblo(self, n):
        yo = "Tiro" if self.nj == 1 else "Tiro y Nara"
        if n == 1:
            return [("Luma", "¡Ja, ja! ¿De verdad creías que podías vencerme?"),
                    ("Luma", "Mírate... sin fuerzas. La Llama Viva será mía para siempre."),
                    ("Tiro", "No... puedo... levantarme...")]
        if n == 2:
            return [("Mina", "¡Aguanta! ¡No estás solo!"),
                    ("Kord", "¡Nadie toca a nuestro héroe!"),
                    ("Pico", "Tú nos ayudaste a todos. ¡Ahora nos toca a nosotros!"),
                    ("Bruno", "¡Todos juntos! ¡Por el poder del poblado!")]
        if n == 3:
            return [("Luma", "¿Qué es esta luz? ¡No puede ser... es la luz de todos ellos!"),
                    ("Luma", "¡Noooooo...!")]
        return [("Salvia", "Bebe esto. Te pondrás bien enseguida."),
                (yo.split()[0], "Gracias... a todos. Sin vosotros no lo habría conseguido."),
                ("Brisa", "¡Es que lo que de verdad importa es la gente que te quiere!"),
                ("Narrador", "Y así, el Valle de Ámbar aprendió que la llama más fuerte es la "
                             "que se comparte.")]

    def terminar_pueblo(self):
        self.esc = None
        if 6 not in self.superadas:
            self.superadas.append(6)
        self.logro('verdad')
        for j in self.jugs:
            j.vida = j.corazones * 2
            j.vivo = True
        self.estado = 'juego'
        self.entrar_en(0, (0, 0), 7 * T + 16, 8 * T + 16)
        for j in self.jugs:
            j.cara = 'S'
        self.guardar()
        self.avisar("¡El pueblo entero ha salvado el Valle de Ámbar!", 300)

    def ia_custodio(self, e):
        """El Custodio de las Pruebas: pone a prueba todo lo aprendido.
        Fase 1 (espada): camina y da pisotones que lanzan ondas de piedra.
        Fase 2 (puntería): se eleva; solo le dañan las flechas o el fuego.
        Fase 3 (valor): se acoraza; aturdelo con el gancho o una bomba y golpea."""
        ob = self.objetivo(e.x, e.y)
        fase = 1 if e.hp > 20 else (2 if e.hp > 10 else 3)
        if fase != e.fase:
            e.fase = fase
            e.estado, e.t = 'mover', 0
            e.alto = fase == 2
            self.avisar({2: "¡Prueba de puntería! Se eleva: usa flechas o fuego",
                         3: "¡Prueba del valor! Se acoraza: aturdelo con el gancho"}[fase], 200)
        e.t += 1
        if e.aturd > 0:
            e.aturd -= 1
            return
        if fase == 2:                                          # vuela de lado a lado
            e.x += (240 + math.sin(e.t * 0.015) * 150 - e.x) * 0.04
            e.y += (2.6 * T - e.y) * 0.05
            if e.t % 85 == 84:
                a = math.atan2(ob.y - e.y, ob.x - e.x)
                for da in (-0.3, 0, 0.3):
                    self.disparar_semilla(e.x, e.y, a + da, 2.0)
            if e.t % 240 == 120 and any(j.flechas < 5 for j in self.jugs):
                self.drops.append(Obj(tipo='flecha', x=random.choice((3, 11)) * T + 16,
                                      y=8 * T + 16, vida=600, id=None))
            return
        if e.estado == 'mover':
            vel = 0.9 if fase == 1 else 1.3
            a = math.atan2(ob.y - e.y, ob.x - e.x)
            e.x = max(T + 24, min((COLS - 1) * T - 24, e.x + math.cos(a) * vel))
            e.y = max(T + 24, min((FILAS - 1) * T - 24, e.y + math.sin(a) * vel))
            if e.t > (150 if fase == 1 else 110):
                e.estado, e.t = 'prep', 0
        elif e.estado == 'prep':                               # levanta los puños...
            if e.t >= 30:
                n = 10 if fase == 1 else 14
                for i in range(n):
                    self.disparar_semilla(e.x, e.y + 10, i * 2 * math.pi / n, 1.8)
                for _ in range(10):
                    self.particulas.append([e.x, e.y + 18, random.uniform(-3, 3),
                                            random.uniform(-2, 0), 20, '#8a84a0'])
                if fase == 3 and sum(1 for o in self.enemigos if o.tipo == 'chispa') < 2:
                    self.enemigos.append(self.crear_enemigo('c', 7 * T + 16, 7 * T + 16))
                e.estado, e.t = 'mover', 0

    def ia_gelida(self, e):
        """Gélida, la Dama de Escarcha.
        Fase 1: la protegen 3 cristales que giran (rómpelos: la VARA les hace mucho daño).
        Fase 2: se desvanece y aparece en otro sitio lanzando anillos de hielo.
        Fase 3: vuelven los cristales y caen carámbanos del techo."""
        ob = self.objetivo(e.x, e.y)
        fase = 1 if e.hp > 16 else (2 if e.hp > 8 else 3)
        if fase != e.fase:
            e.fase = fase
            if fase == 3 and not e.regenero:
                e.regenero = True
                e.cristales = [{'a': i * 2.094, 'hp': 2, 'flash': 0} for i in range(3)]
                self.enemigos.append(self.crear_enemigo('k', 7 * T + 16, 7 * T + 16))
                self.avisar("¡Gélida invoca nuevos cristales!", 140)
            else:
                self.avisar("¡Gélida se enfurece!", 120)
        e.t += 1
        for cr in e.cristales:
            cr['a'] += 0.03 if fase < 3 else 0.05
        if e.estado == 'flotar':
            e.x += (240 + math.sin(e.t * 0.012) * 140 - e.x) * 0.02
            e.y = 3.3 * T + math.sin(e.t * 0.05) * 8
            cad = (95, 85, 75)[fase - 1]
            if e.t % cad == cad - 1:
                if fase == 1:
                    a = math.atan2(ob.y - e.y, ob.x - e.x)
                    for da in (-0.3, 0, 0.3):
                        self.disparar_semilla(e.x, e.y, a + da, 2.1)
                else:
                    n = 8 if fase == 2 else 10
                    off = random.uniform(0, 1)
                    for i in range(n):
                        self.disparar_semilla(e.x, e.y, off + i * 2 * math.pi / n, 1.7)
            if fase == 3 and e.t % 160 == 80:                   # carámbanos sobre los héroes
                for j in self.vivos():
                    self.caidas.append(Obj(x=j.x, y=j.y, t=55))
            if fase >= 2 and e.t > 230:
                e.estado, e.t = 'desvanecer', 0
        elif e.estado == 'desvanecer':
            if e.t >= 30:
                e.oculto = True
                e.x = random.uniform(3 * T, 12 * T)
                e.y = random.uniform(2.5 * T, 4.5 * T)
                e.estado, e.t = 'aparecer', 0
        elif e.estado == 'aparecer':
            if e.t >= 30:
                e.oculto = False
                e.estado, e.t = 'flotar', 1
                for i in range(8):
                    self.disparar_semilla(e.x, e.y, i * math.pi / 4, 1.6)

    def actualizar_proyectiles(self):
        # semillas enemigas
        for s in self.semillas[:]:
            s.x += s.vx
            s.y += s.vy
            c, r = int(s.x // T), int(s.y // T)
            if s.x < 0 or s.y < 0 or s.x > ANCHO or s.y > FILAS * T or self.bloquea_proj(c, r):
                self.semillas.remove(s)
            else:
                for j in self.vivos():
                    if solapan(j.x, j.y, 14, 14, s.x, s.y, 8, 8):
                        self.semillas.remove(s)
                        self.danar_heroe(j, 1, s.x - s.vx, s.y - s.vy)
                        break
        # flechas del héroe
        for f in self.flechas_vol[:]:
            for _ in range(2):                  # 2 subpasos para no atravesar paredes
                f.x += f.vx / 2
                f.y += f.vy / 2
                c, r = int(f.x // T), int(f.y // T)
                if f.x < 0 or f.y < 0 or f.x > ANCHO or f.y > FILAS * T:
                    break
                if self.bloquea_proj(c, r):
                    if 0 <= r < FILAS and 0 <= c < COLS and self.grid[r][c] == 'T':
                        self.encender(c, r)
                    f.x = -999
                    break
                hit = self.golpear_cristales(f.x, f.y, 6, 6, 1) or self.golpear_orbe(f.x, f.y, 6, 6) \
                    or self.golpear_diana(f.x, f.y, 6, 6)
                for e in self.enemigos[:]:
                    if hit:
                        break
                    if not e.oculto and solapan(f.x, f.y, 6, 6, e.x, e.y, e.w, e.h):
                        self.herir_enemigo(e, 2, VEC[f.d][0], VEC[f.d][1], 'flecha')
                        hit = True
                        break
                if not hit:
                    for v in self.vasijas[:]:
                        if solapan(f.x, f.y, 6, 6, v.x, v.y, v.w, v.h):
                            self.romper_vasija(v)
                            hit = True
                            break
                if hit:
                    f.x = -999
                    break
            if f.x < 0 or f.y < 0 or f.x > ANCHO or f.y > FILAS * T:
                self.flechas_vol.remove(f)
        # bolas de fuego de la Vara de Brasas
        for b in self.bolas[:]:
            fin = False
            for _ in range(2):
                b.x += b.vx / 2
                b.y += b.vy / 2
                c, r = int(b.x // T), int(b.y // T)
                if self.bloquea_proj(c, r):
                    if 0 <= r < FILAS and 0 <= c < COLS:
                        if self.grid[r][c] == 'T':
                            self.encender(c, r)
                        elif self.grid[r][c] == 'I':
                            self.derretir(c, r)
                    fin = True
                    break
                if self.golpear_cristales(b.x, b.y, 10, 10, 2) or self.golpear_orbe(b.x, b.y, 10, 10) or \
                        self.golpear_diana(b.x, b.y, 10, 10):
                    fin = True
                    break
                for e in self.enemigos[:]:
                    if not e.oculto and solapan(b.x, b.y, 10, 10, e.x, e.y, e.w, e.h):
                        self.herir_enemigo(e, 2, b.vx / 4.5, b.vy / 4.5, 'fuego')
                        fin = True
                        break
                if not fin:
                    for v in self.vasijas[:]:
                        if solapan(b.x, b.y, 10, 10, v.x, v.y, v.w, v.h):
                            self.romper_vasija(v)
                            fin = True
                            break
                if fin:
                    break
            if b.y % 3 < 1:
                self.particulas.append([b.x, b.y, random.uniform(-0.5, 0.5), -0.3, 10, '#ffb347'])
            if fin and b in self.bolas:
                self.bolas.remove(b)
        for o in self.ondas[:]:                    # ondas del Orbe de Luz
            o.r += 6
            if o.r > RADIO_LUZ:
                self.ondas.remove(o)
        # carámbanos que caen del techo (jefa del hielo)
        for k in self.caidas[:]:
            k.t -= 1
            if k.t <= 0:
                self.caidas.remove(k)
                for _ in range(6):
                    self.particulas.append([k.x, k.y, random.uniform(-2, 2), random.uniform(-2, 0),
                                            18, '#ff8a2a' if getattr(k, 'fuego', False) else '#e6f7ff'])
                for j in self.vivos():
                    if math.hypot(j.x - k.x, j.y - k.y) < 18:
                        self.danar_heroe(j, 1, k.x, k.y - 5)

    def encender(self, c, r):
        if not self.antorchas.get((c, r)):
            self.antorchas[(c, r)] = True
            for _ in range(6):
                self.particulas.append([c * T + 16, r * T + 16, random.uniform(-1, 1),
                                        random.uniform(-2, -0.5), 20, '#ffb347'])

    def actualizar_bombas(self):
        for b in self.bombas_act[:]:
            b.t -= 1
            if b.t <= 0:
                self.bombas_act.remove(b)
                self.explotar(b.x, b.y)
        for ex in self.explosiones[:]:
            ex[2] += 1
            if ex[2] > 22:
                self.explosiones.remove(ex)

    def explotar(self, x, y):
        R = 46
        self.explosiones.append([x, y, 0])
        for e in self.enemigos[:]:
            if math.hypot(e.x - x, e.y - y) < R + e.w / 2:
                a = math.atan2(e.y - y, e.x - x)
                self.herir_enemigo(e, 3, math.cos(a), math.sin(a), 'bomba')
        self.golpear_cristales(x, y, R * 2, R * 2, 2)
        for v in self.vasijas[:]:
            if math.hypot(v.x - x, v.y - y) < R + 10:
                self.romper_vasija(v)
        for j in self.vivos():
            if math.hypot(j.x - x, j.y - y) < R:
                self.danar_heroe(j, 2, x, y)
        for d, info in self.puertas.items():
            if info['tipo'] == 'grieta' and info['clave'] not in self.est['puertas']:
                c, r = POS_PUERTA[d]
                if math.hypot(c * T + 16 - x, r * T + 16 - y) < R + 14:
                    self.est['puertas'].add(info['clave'])
                    self.avisar("¡La pared agrietada se derrumba!", 160)
                    self.logro('demoledor')
                    self.guardar()

    # ---- puzles, puertas y portales ----
    def actualizar_puzles(self):
        if self.sk in self.est['resueltas']:
            return
        resuelto = False
        if self.interruptores:
            presionados = 0
            for (c, r) in self.interruptores:
                if any(abs(b.x - (c * T + 16)) < 8 and abs(b.y - (r * T + 16)) < 8
                       for b in self.bloques if b.mov is None):
                    presionados += 1
            resuelto = presionados == len(self.interruptores)
        elif self.antorchas:
            resuelto = all(self.antorchas.values())
        elif self.baldosas:
            resuelto = not any(self.baldosas.values())
        if resuelto:
            self.est['resueltas'].add(self.sk)
            premio = any(b[3] == 'resolver' for b in self.sdef.get('botin', []))
            self.avisar("¡Prueba superada! Algo ha aparecido" if premio else
                        "¡Se oye un mecanismo! Una puerta se abre", 170)
            self.sacar_botin()
            self.guardar()

    def pisar_baldosas(self):
        """Puzle de baldosas: cada una se enciende al pisarla; si pisas una encendida,
        se apagan todas y hay que empezar de nuevo."""
        if not self.baldosas or self.sk in self.est['resueltas']:
            return
        for j in self.vivos():
            casilla = (int(j.x // T), int(j.y // T))
            if casilla == j.ultima_baldosa:
                continue
            j.ultima_baldosa = casilla
            if casilla not in self.baldosas:
                continue
            if self.baldosas[casilla] == 0:            # ya estaba encendida: ¡a empezar!
                self.baldosas.update(self.baldosas_ini)
                self.avisar("¡Ya la habías pisado! Las baldosas se apagan", 120)
            else:
                self.baldosas[casilla] -= 1

    def comprobar_puertas_y_portales(self):
        for j in self.vivos():
            dx, dy = self.dir_pulsada(j)
            for d, info in self.puertas.items():
                est = self.estado_puerta(d)
                if est not in ('llave', 'jefe', 'puzle', 'grieta', 'sin_espada'):
                    continue
                c, r = POS_PUERTA[d]
                cx, cy = c * T + 16, r * T + 16
                if d in 'NS':
                    cerca = abs(j.x - cx) < 20 and abs(j.y - cy) < 34
                else:
                    cerca = abs(j.x - cx) < 34 and abs(j.y - cy) < 20
                empuja = (j.cara == d) and (dx, dy) == VEC[d]
                if cerca and empuja:
                    if est == 'llave' and self.est['llaves'] > 0:
                        self.est['llaves'] -= 1
                        self.est['puertas'].add(info['clave'])
                        self.avisar("Usas la llave pequeña")
                        self.guardar()
                    elif est == 'jefe' and self.est['llave_jefe']:
                        self.est['puertas'].add(info['clave'])
                        self.avisar("Usas la llave del jefe")
                        self.guardar()
                    elif self.aviso[1] < 30:
                        self.avisar({'llave': "Cerrada con llave", 'jefe': "Puerta del jefe: "
                                     "necesitas su llave", 'puzle': "Algo la mantiene sellada",
                                     'grieta': "Esta pared parece frágil...",
                                     'sin_espada': "No puedes salir sin la espada: abre el "
                                                   "cofre (J)"}[est], 120)
            for p in self.portales:
                if math.hypot(j.x - p.x, j.y - p.y) < 14:
                    self.entrar_mazmorra(p.n)
                    return

    def comprobar_cruce(self):
        """Si algún jugador cruza una puerta, todos pasan a la sala siguiente."""
        d = None
        for j in self.vivos():
            if j.x < 0:
                d = 'W'
            elif j.x > ANCHO:
                d = 'E'
            elif j.y < 0:
                d = 'N'
            elif j.y > FILAS * T:
                d = 'S'
            if d:
                break
        if not d or d not in self.puertas:
            return
        if self.modo != 'historia':                     # en los modos no se sale de la sala
            for j in self.jugs:
                j.x = max(T + 10, min(ANCHO - T - 10, j.x))
                j.y = max(T + 10, min(FILAS * T - T - 10, j.y))
            return
        if not self.tiene_espada and self.mid == 0 and self.sala == (0, 1):
            for j in self.jugs:
                j.y = max(j.y, T + 14)
            texto = "No puedes salir sin la espada: abre el cofre (J)"
            if self.aviso[0] != texto or self.aviso[1] < 60:
                self.avisar(texto, 150)
            return
        info = self.puertas[d]
        if info['tipo'] == 'salida':
            self.salir_a_aldea()
            return
        habia_caidos = any(not j.vivo for j in self.jugs)
        if d == 'N':
            x, y, eje = 7 * T + 16, 9 * T + 16, 'x'
        elif d == 'S':
            x, y, eje = 7 * T + 16, 1 * T + 16, 'x'
        elif d == 'W':
            x, y, eje = 13 * T + 16, 5 * T + 16, 'y'
        else:
            x, y, eje = 1 * T + 16, 5 * T + 16, 'y'
        self.colocar_jugadores(x, y, eje)
        self.reanimar()
        for j in self.jugs:
            j.cara = d
        self.cargar_sala(info['otro'])
        if habia_caidos:
            self.avisar("¡Tu compañero se levanta!", 120)
        self.guardar()

    # ---- hablar con personajes ----
    def hablar_con(self, n, j):
        t = n.tipo
        if t == 'mercader':
            self.estado = 'tienda'
            self.tienda_j = j                  # compra el jugador que habló con Pico
            self.tienda_idx = 0
        elif t in ('ovillo', 'yunque'):        # tiendas de skins
            self.estado = 'tskins'
            self.tskin_npc, self.tskin_j, self.tskin_idx = t, j, 0
            self.msg_ui = ('', 0)
        elif t == 'cofre':
            if self.tiene_espada:                 # partidas antiguas: el logro también
                self.hablar([("Tiro", "El cofre del abuelo está vacío.")],
                            despues=lambda: self.logro('inicio'))
            else:
                self.tiene_espada = True
                self.guardar()
                teclas = "J o Espacio" if self.nj == 1 else "F (J1) y P (J2)"
                self.hablar([("Tiro", "¡La espada del abuelo! Todavía brilla."),
                             ("Tiro", "Con %s puedo atacar. ¡Ahora sí: a la plaza!" % teclas)],
                            despues=lambda: self.logro('inicio'))
        elif t == 'tablilla':
            if self.mid == 4 and self.sk == '0,1':                 # el acertijo que toque
                self.hablar(ENIGMAS[self.est['enigma']]['texto'] +
                            [("Tablilla", "«Toca a quien hablo. Si te equivocas, la sala se "
                                          "defenderá.»")])
            else:
                self.hablar(self.sdef.get('tablilla', [("Tablilla", "Las letras están borradas.")]))
        elif t == 'estatua':
            self.tocar_estatua(n)
        elif t == 'kord':
            self.estado = 'arena_menu'
            self.arena_idx = 0
        elif t == 'tablon':
            self.vol_estado = 'juego'
            self.estado = 'logros'
            self.logros_tab = self.logros_scroll = 0
        elif t == 'piedra':
            hechas = set(self.superadas)
            if self.historia.get('traicion'):
                lineas = [("Piedra de Luma", "La piedra está fría y en silencio. Luma ya no habla "
                                             "a través de ella.")]
            elif 1 not in hechas:
                lineas = [("Luma (voz)", "Estoy encerrada en la torre de Vortak, pero la piedra me "
                                         "deja hablaros."),
                          ("Luma (voz)", "En el Bosque de Raíces hay una llave pequeña, un arco y "
                                         "un jefe: Raigón, el Árbol Hueco."),
                          ("Luma (voz)", "Al oeste está el Poblado de los Farolillos: allí os "
                                         "pedirán ayuda y venden ropa y armas nuevas.")]
            elif 2 not in hechas:
                lineas = [("Luma (voz)", "El portal rojo ya está abierto: las Cavernas de Fuego."),
                          ("Luma (voz)", "La lava no se puede pisar... pero dicen que allí abajo "
                                         "hay un gancho capaz de cruzarla.")]
            elif 3 not in hechas:
                lineas = [("Luma (voz)", "¡Solo queda el Palacio de Hielo! El portal azul os "
                                         "espera."),
                          ("Luma (voz)", "Sus muros de hielo no ceden ante la espada. Buscad el "
                                         "fuego que los derrite.")]
            elif 4 not in hechas:
                lineas = [("Luma (voz)", "Los tres sellos están rotos. Ahora id al norte de la "
                                         "plaza: el Gran Portal os llevará al Santuario de las "
                                         "Pruebas."),
                          ("Luma (voz)", "Allí no basta con la espada: hará falta ingenio.")]
            else:
                lineas = [("Luma (voz)", "El Castillo de Vortak os espera. La Resistencia ha "
                                         "acampado al este de la Explanada de las Pruebas."),
                          ("Luma (voz)", "Dicen que dentro hay muros de ceniza que solo la luz "
                                         "deshace... Venid a por mí.")]
            self.hablar(lineas)
        elif t == 'luma':
            self.hablar([("Luma", "Gracias de nuevo, héroe. Pero siento algo terrible bajo la tierra."),
                         ("Luma", "He abierto la trampilla de la plaza. Bajad al subsuelo: allí se "
                                  "esconde un jefe aún peor que Vortak. Os espero abajo.")])
        elif t == 'luma_sub':
            if self.est['vacia']:
                self.hablar([("Luma", "¿Ya habéis vuelto? Mmm...")])
            else:
                self.hablar([("Luma", "¡Ya estáis aquí! Al fondo de estas raíces vive un jefe "
                                      "terrible."),
                             ("Luma", "Bajad hasta la última cámara y acabad con él. Yo os espero "
                                      "aquí... tranquila.")])
        else:
            self.hablar_mision(t, j)

    def tocar_estatua(self, n):
        """Enigma: tocar la estatua correcta abre el camino; la equivocada despierta guardianes."""
        if self.sk in self.est['resueltas']:
            self.hablar([("Estatua", "La estatua de la %s brilla en silencio." % n.simbolo)])
            return
        if any(e.tipo != 'jefe' for e in self.enemigos):
            self.avisar("¡Derrota antes a los guardianes!", 100)
            return
        if n.simbolo == self.est['enigma']:
            self.est['resueltas'].add(self.sk)
            if self.est['fallos_enigma'] == 0:
                self.logro('enigma')
            self.sacar_botin()
            self.guardar()
            self.hablar([("Estatua", ENIGMAS[n.simbolo]['ok'])],
                        despues=lambda: self.avisar("¡Ha aparecido la llave del Custodio!", 160))
        else:
            self.est['fallos_enigma'] += 1
            for (c, r) in ((3, 6), (11, 6)):
                self.enemigos.append(self.crear_enemigo('k', c * T + 16, r * T + 16))
            self.avisar("«Te equivocas.» ¡La sala se defiende!", 140)

    # ------------------------------------------------------------------
    # PRUEBAS DE OLEADAS DE KORD
    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # MODOS COLISEO Y BOSS RUSH
    # ------------------------------------------------------------------
    def empezar_modo(self):
        """Empieza una partida de Coliseo o Boss Rush con todos los objetos."""
        self.reiniciar_datos()
        self.tiene_espada = True
        self.historia = {'traicion': True}            # para que aparezca la Llama Hueca
        vida = 8 if self.modo == 'coliseo' else 10
        for j in self.jugs:
            j.corazones, j.vida = vida, vida * 2
            j.objetos = ['bombas', 'arco', 'gancho', 'vara', 'luz']
            j.bombas, j.flechas, j.sel = 10, 30, 0
        self.estado = 'juego'
        if self.modo == 'coliseo':
            self.coli = Obj(ronda=0, espera=90, ultimo='')
            self.entrar_en(7, (0, 0), 7 * T + 16, 6 * T + 16)
            self.avisar("¡Bienvenido al Coliseo!", 90)
        else:
            self.rush = Obj(idx=0, espera=0, danado=False, danado_jefe=False, frames=0)
            self.cargar_jefe()

    def fin_modo(self, completado):
        """Termina la partida del modo: guarda el récord y muestra el resultado."""
        rec = self.perfil['records']
        ganadas = self.ingresar_monedas()
        if self.coli:
            ronda = self.coli.ronda
            nuevo = ronda > rec.get('coliseo', 0)
            if nuevo:
                rec['coliseo'] = ronda
            self.resultado = ("COLISEO", ["Rondas superadas: %d" % ronda,
                                          "Récord: %d" % rec.get('coliseo', 0)], nuevo)
        elif self.rush:
            vencidos = self.rush.idx
            lineas = ["Jefes vencidos: %d de %d" % (vencidos, len(RUSH))]
            nuevo = False
            if completado:
                seg = self.rush.frames // 60
                lineas.append("Tiempo: %d:%02d" % (seg // 60, seg % 60))
                if self.rush.frames < rec.get('bossrush', 10 ** 9):
                    rec['bossrush'] = self.rush.frames
                    nuevo = True
                if not self.rush.danado:
                    lineas.append("¡Sin recibir ni un golpe!")
            if 'bossrush' in rec:
                seg = rec['bossrush'] // 60
                lineas.append("Mejor tiempo: %d:%02d" % (seg // 60, seg % 60))
            self.resultado = ("¡BOSS RUSH COMPLETADO!" if completado else "BOSS RUSH", lineas, nuevo)
        self.resultado[1].append("Monedas: +%d (se guardan para la Historia)" % ganadas)
        self.guardar_perfil()
        self.coli = self.rush = self.reto = None
        self.oscuro = False
        self.estado = 'resultado'
        self.t_resultado = 40

    # ---- Coliseo ----
    def actualizar_coliseo(self):
        c = self.coli
        if self.reto is None:                          # descanso entre rondas
            c.espera -= 1
            if c.espera <= 0:
                self.empezar_reto()
            return
        r = self.reto
        r.t += 1
        if r.tipo == 'aguanta' and r.t % max(40, 80 - c.ronda * 2) == 0:
            for j in self.vivos():                     # brasas que caen sobre ti
                self.caidas.append(Obj(x=j.x, y=j.y, t=55, fuego=True))
        hecho = False
        if r.tipo in ('duelo', 'campeon'):
            hecho = not self.enemigos
        elif r.tipo == 'aguanta':
            hecho = r.t >= r.limite
        elif r.tipo == 'punteria':
            hecho = not any(n.tipo == 'diana' for n in self.npcs)
        elif r.tipo == 'vasijas':
            hecho = not self.vasijas
        if hecho:
            self.ronda_superada()
        elif r.limite and r.t >= r.limite:             # se acabó el tiempo
            self.avisar("¡Tiempo! Pierdes un corazón", 140)
            for j in self.vivos():
                j.inv = 0
                self.danar_heroe(j, 2, j.x, j.y - 10)
            self.limpiar_reto()
            if self.estado == 'juego':
                c.espera = 120

    def libres_coliseo(self, n, lejos=90):
        """n casillas libres del Coliseo, lejos de los héroes."""
        libres = [(cc, rr) for rr in range(1, FILAS - 1) for cc in range(1, COLS - 1)
                  if self.grid[rr][cc] == '.' and not any(
                      solapan(cc * T + 16, rr * T + 16, 30, 30, o.x, o.y, o.w, o.h) for o in self.solidos())
                  and all(math.hypot(cc * T + 16 - j.x, rr * T + 16 - j.y) > lejos for j in self.jugs)]
        random.shuffle(libres)
        return libres[:n]

    def empezar_reto(self):
        c = self.coli
        n = c.ronda + 1                               # número de esta ronda
        if n % 5 == 0:
            tipo = 'campeon'
        else:
            ops = [t for t in ('duelo', 'aguanta', 'punteria', 'vasijas') if t != c.ultimo]
            tipo = random.choice(ops)
        c.ultimo = tipo
        self.reto = r = Obj(tipo=tipo, t=0, limite=0)
        self.reanimar()
        if tipo == 'duelo':
            base = ['b', 'e', 'p', 'm'] if n < 4 else (['k', 'q', 'c', 'p', 'l'] if n < 10 else
                                                     ['q', 'k', 'd', 't', 'l', 'c'])
            cant = min(6, 2 + n // 3)
            for i, (cc, rr) in enumerate(self.libres_coliseo(cant)):
                e = self.crear_enemigo(random.choice(base), cc * T + 16, rr * T + 16)
                if i == 0:                             # uno de élite: más duro
                    e.hp = e.hp * 2 + n // 3
                    e.elite = True
                self.enemigos.append(e)
        elif tipo == 'aguanta':
            r.limite = 60 * (12 + min(n, 16) // 2)
            for (cc, rr) in ((2, 2), (12, 2), (2, 8), (12, 8)):
                e = self.crear_enemigo('t', cc * T + 16, rr * T + 16)
                e.hp = 9999                            # torretas indestructibles
                e.cd = random.randint(30, 120)
                self.enemigos.append(e)
        elif tipo == 'punteria':
            cant = min(9, 4 + n // 3)
            r.limite = 60 * (14 + cant)
            for (cc, rr) in self.libres_coliseo(cant, 60):
                self.npcs.append(Obj(tipo='diana', x=cc * T + 16, y=rr * T + 16, w=18, h=18))
            for (cc, rr) in self.libres_coliseo(n // 4, 120):
                self.enemigos.append(self.crear_enemigo('m', cc * T + 16, rr * T + 16))
        elif tipo == 'vasijas':
            cant = min(14, 6 + n // 2)
            r.limite = 60 * (8 + cant)
            for (cc, rr) in self.libres_coliseo(cant, 40):
                self.vasijas.append(Obj(tipo='vasija', x=cc * T + 16, y=rr * T + 16, w=26, h=26,
                                        cc=cc, rr=rr))
            for (cc, rr) in self.libres_coliseo(1 + n // 5, 120):
                self.enemigos.append(self.crear_enemigo('m', cc * T + 16, rr * T + 16))
        else:                                          # campeón: un caballero gigante
            e = self.crear_enemigo('q', 7 * T + 16, 2 * T + 16)
            e.w, e.h, e.hp, e.dano, e.campeon = 32, 34, 10 + n, 2, True
            self.enemigos.append(e)
            for (cc, rr) in self.libres_coliseo(min(4, n // 5), 120):
                self.enemigos.append(self.crear_enemigo('q', cc * T + 16, rr * T + 16))
        nombre, desc = RETOS[tipo]
        self.avisar("Ronda %d · %s: %s" % (n, nombre, desc), 170)

    def limpiar_reto(self):
        self.reto = None
        self.enemigos, self.semillas, self.caidas = [], [], []
        self.vasijas = []
        self.npcs = [n for n in self.npcs if n.tipo != 'diana']

    def ronda_superada(self):
        c = self.coli
        c.ronda += 1
        self.limpiar_reto()
        for j in self.jugs:                            # premio de ronda
            j.flechas = min(30, j.flechas + 6)
            j.bombas = min(20, j.bombas + 1)
            if c.ronda % 3 == 0:
                j.vida = min(j.corazones * 2, j.vida + 2)
        for meta, lid in ((5, 'col_1'), (10, 'col_2'), (20, 'col_3')):
            if c.ronda >= meta:
                self.logro(lid)
        c.espera = 120
        self.avisar("¡Ronda %d superada!" % c.ronda, 110)

    def golpear_diana(self, x, y, w, h):
        """Las dianas del reto de puntería caen con cualquier golpe."""
        for n in self.npcs:
            if n.tipo == 'diana' and solapan(x, y, w, h, n.x, n.y, n.w, n.h):
                self.npcs.remove(n)
                for _ in range(8):
                    self.particulas.append([n.x, n.y, random.uniform(-2, 2), random.uniform(-2.5, 0),
                                            20, random.choice(('#e5313f', '#ffffff'))])
                return True
        return False

    # ---- Boss Rush ----
    def cargar_jefe(self):
        self.rush.danado_jefe = False
        mid, sala = RUSH[self.rush.idx]
        self.estados[str(mid)] = estado_vacio()
        self.entrar_en(mid, sala, 7 * T + 16, 8 * T + 16)
        for j in self.jugs:
            j.cara = 'N'
        self.avisar("Jefe %d de %d" % (self.rush.idx + 1, len(RUSH)), 120)

    def actualizar_rush(self):
        r = self.rush
        r.frames += 1
        if r.espera > 0:                               # descanso entre jefes
            r.espera -= 1
            if r.espera == 0:
                self.cargar_jefe()

    def jefe_vencido(self):
        r = self.rush
        r.idx += 1
        if not r.danado_jefe:                  # pelea perfecta: ni un golpe contra este jefe
            self.logro('br_3')
        if r.idx >= 3:
            self.logro('br_1')
        if r.idx >= len(RUSH):
            self.logro('br_2')
            self.fin_modo(True)
            return
        for j in self.jugs:                            # un pequeño respiro
            j.vivo = True
            j.vida = min(j.corazones * 2, max(j.vida, 2) + 4)
            j.flechas = min(30, j.flechas + 10)
            j.bombas = min(20, j.bombas + 3)
        r.espera = 150
        siguiente = MAZMORRAS[RUSH[r.idx][0]]['nombre']
        self.avisar("¡Jefe vencido! Siguiente: el de %s" % siguiente, 150)

    def logica_arena_menu(self, pul):
        n = len(NIVELES_ARENA) + 1
        self.arena_idx = self.mover_cursor(pul, self.arena_idx, n)
        if 'escape' in pul:
            self.estado = 'juego'
            return
        if not self.acepto(pul):
            return
        if self.arena_idx == len(NIVELES_ARENA):
            self.estado = 'juego'
            return
        clave_n, nombre, monedas, _, oleadas = NIVELES_ARENA[self.arena_idx]
        self.estado = 'juego'
        self.hablar([("Kord", "¡Prueba %s: %d oleadas! Aguanta hasta el final y te daré %d "
                              "monedas." % (nombre.lower(), len(oleadas), monedas)),
                     ("Kord", "¡A la arena!")], despues=lambda: self.empezar_arena(self.arena_idx))

    def empezar_arena(self, idx):
        self.arena = Obj(nivel=idx, oleada=0, espera=60)
        self.entrar_en(0, (3, 0), 7 * T + 16, 5 * T + 16)
        for j in self.jugs:
            j.vida = j.corazones * 2
        self.avisar("¡Prepárate!", 60)

    def actualizar_arena(self):
        a = self.arena
        oleadas = NIVELES_ARENA[a.nivel][4]
        if self.enemigos:
            return
        if a.espera > 0:
            a.espera -= 1
            return
        if a.oleada >= len(oleadas):
            self.terminar_arena(True)
            return
        self.reanimar()
        libres = [(c, r) for r in range(1, FILAS - 1) for c in range(1, COLS - 1)
                  if self.grid[r][c] == '.' and
                  all(math.hypot(c * T + 16 - j.x, r * T + 16 - j.y) > 110 for j in self.jugs)]
        random.shuffle(libres)
        for letra, (c, r) in zip(oleadas[a.oleada], libres):
            self.enemigos.append(self.crear_enemigo(letra, c * T + 16, r * T + 16))
        a.oleada += 1
        a.espera = 90
        self.avisar("Oleada %d de %d" % (a.oleada, len(oleadas)), 100)

    def terminar_arena(self, ganada):
        clave_n, nombre, monedas, logro_id, _ = NIVELES_ARENA[self.arena.nivel]
        self.arena = None
        self.enemigos, self.semillas = [], []
        for j in self.jugs:
            j.vivo = True
            j.vida = j.corazones * 2
        self.entrar_en(0, (2, 0), 7 * T + 16, 6 * T + 16)
        for j in self.jugs:
            j.cara = 'N'
        if ganada:
            primera = logro_id not in self.perfil['logros']
            for j in self.jugs:
                j.monedas = min(999, j.monedas + monedas)
            cada = " cada uno" if self.nj == 2 else ""
            self.hablar([("Kord", "¡Prueba %s superada! Aquí tienes %d monedas%s." %
                          (nombre.lower(), monedas, cada))] +
                        ([("Kord", "¡Y es la primera vez! Eso merece un logro.")] if primera else []),
                        despues=lambda: self.logro(logro_id))
        else:
            self.hablar([("Kord", "¡Ánimo! Hasta los maestros caen alguna vez. Vuelve cuando "
                                  "quieras.")])
        self.guardar()

    def articulos_tienda(self):
        return [("Bombas x3", 10, 'bombas'), ("Flechas x10", 10, 'flechas'),
                ("Corazón (cura 1 ♥)", 5, 'corazon'), ("Salir", 0, 'salir')]

    def logica_tienda(self, pul):
        j = self.tienda_j
        arts = self.articulos_tienda()
        txt, n = self.aviso
        if n > 0:
            self.aviso = (txt, n - 1)
        self.tienda_idx = self.mover_cursor(pul, self.tienda_idx, len(arts))
        if 'escape' in pul:
            self.estado = 'juego'
            return
        if self.acepto(pul):
            nombre, precio, tipo = arts[self.tienda_idx]
            if tipo == 'salir':
                self.estado = 'juego'
            elif j.monedas < precio:
                self.avisar("Pico: «Vuelve con más monedas»", 100)
            elif tipo == 'bombas':
                if j.bombas >= 20:
                    self.avisar("Ya no te caben más bombas", 100)
                else:
                    j.monedas -= precio
                    j.bombas = min(20, j.bombas + 3)
                    if 'bombas' not in j.objetos:
                        j.objetos.append('bombas')
            elif tipo == 'flechas':
                if 'arco' not in j.objetos:
                    self.avisar("Pico: «Sin arco, ¿para qué?»", 100)
                elif j.flechas >= 30:
                    self.avisar("Ya no te caben más flechas", 100)
                else:
                    j.monedas -= precio
                    j.flechas = min(30, j.flechas + 10)
            elif tipo == 'corazon':
                if j.vida >= j.corazones * 2:
                    self.avisar("Ya tienes la vida completa", 100)
                else:
                    j.monedas -= precio
                    j.vida = min(j.corazones * 2, j.vida + 2)
            self.guardar()

    # ========================================================================
    # DIBUJO
    # ========================================================================
    # Pequeños ayudantes: dibujan en coordenadas de SALA (se les suma HUD_H).
    def R(self, x0, y0, x1, y1, fill='', out='', w=1, off=HUD_H, tag='din', **kw):
        return self.cv.create_rectangle(x0, y0 + off, x1, y1 + off, fill=fill, outline=out,
                                        width=max(1, round(w * ZOOM)) if out else 0, tags=tag, **kw)

    def O(self, x0, y0, x1, y1, fill='', out='', w=1, off=HUD_H, tag='din', **kw):
        return self.cv.create_oval(x0, y0 + off, x1, y1 + off, fill=fill, outline=out,
                                   width=max(1, round(w * ZOOM)) if out else 0, tags=tag, **kw)

    def P(self, pts, fill='', out='', w=1, off=HUD_H, tag='din', **kw):
        q = [v + (off if i % 2 else 0) for i, v in enumerate(pts)]
        return self.cv.create_polygon(q, fill=fill, outline=out,
                                      width=max(1, round(w * ZOOM)) if out else 0, tags=tag, **kw)

    def L(self, pts, fill='white', w=1, off=HUD_H, tag='din', **kw):
        q = [v + (off if i % 2 else 0) for i, v in enumerate(pts)]
        return self.cv.create_line(q, fill=fill, width=max(1, round(w * ZOOM)), tags=tag, **kw)

    def TX(self, x, y, texto, fill='white', size=10, bold=True, anchor='center',
           off=HUD_H, width=None, tag='din'):
        kw = {'width': int(width * ZOOM)} if width else {}
        return self.cv.create_text(x, y + off, text=texto, fill=fill, anchor=anchor,
                                   font=(FUENTE, max(6, round(size * ZOOM)), 'bold' if bold else 'normal'),
                                   tags=tag, **kw)

    # ---- fondo de la sala (se dibuja una sola vez por sala) ----
    def tema_sala(self):
        return TEMAS[self.sdef.get('tema', self.dg['tema'])]

    def dibujar_fondo(self):
        """Suelo, paredes y líquidos: se dibujan una sola vez al entrar en la sala."""
        self.cv.delete('fondo')
        self.lavas = []
        tm = self.tema_sala()
        nom = self.sdef.get('tema', self.dg['tema'])
        rng = random.Random(self.sk + str(self.mid))
        liq = LIQUIDO.get(self.dg['tema'], LIQUIDO_NORMAL)
        for r in range(FILAS):
            for c in range(COLS):
                ch = self.grid[r][c]
                if ch in '#T':
                    self.pared_tile(c, r, tm, ESTILO_PARED.get(nom, 'ladrillo'), rng)
                elif ch == '~':
                    self.lavas.append((c, r))
                    self.liquido_tile(c, r, liq, rng)
                else:
                    self.suelo_tile(c, r, tm, nom, ESTILO_SUELO.get(nom, 'losas'), rng, liq)
                    self.objeto_fijo(c, r, ch)
        self.cv.scale('fondo', 0, 0, ZOOM, ZOOM)
        self.cv.tag_lower('fondo')

    def es_pared(self, c, r):
        return not (0 <= c < COLS and 0 <= r < FILAS) or self.grid[r][c] in '#T'

    def es_liquido(self, c, r):
        return 0 <= c < COLS and 0 <= r < FILAS and self.grid[r][c] == '~'

    # ---- paredes ----
    def pared_tile(self, c, r, tm, estilo, rng):
        f = 'fondo'
        x0, y0 = c * T, r * T
        x1, y1 = x0 + T, y0 + T
        p, p2, b = tm['pared'], tm['pared2'], tm['borde']
        if estilo == 'ladrillo':                       # ladrillos con junta
            self.R(x0, y0, x1, y1, mezclar(b, p2, 0.45), tag=f)
            for k in range(4):
                yy = y0 + k * 8
                xx = x0 - (8 if (r * 4 + k) % 2 else 0)
                while xx < x1:
                    a, z = max(xx, x0), min(xx + 16, x1)
                    col = mezclar(p2, p, rng.random() * 0.8)
                    self.R(a + (1 if xx >= x0 else 0), yy + 1, z - (1 if xx + 16 <= x1 else 0),
                           yy + 7, col, tag=f)
                    xx += 16
        elif estilo == 'roca':                         # piedras irregulares
            self.R(x0, y0, x1, y1, oscurecer(p2, 0.25), tag=f)
            for dx, dy in ((0, 0), (16, 0), (0, 16), (16, 16)):
                ax, ay = x0 + dx, y0 + dy
                d = [rng.randint(1, 3) for _ in range(6)]
                self.P([ax + 4, ay + d[0], ax + 12, ay + d[1], ax + 16 - d[2], ay + 8,
                        ax + 12, ay + 16 - d[3], ax + 4, ay + 16 - d[4], ax + d[5], ay + 8],
                       mezclar(p2, p, rng.random()), tag=f)
        elif estilo == 'seto':                         # setos de hojas
            self.R(x0, y0, x1, y1, b, tag=f)
            for _ in range(5):
                cx, cy = x0 + rng.randint(8, 24), y0 + rng.randint(8, 24)
                rr = rng.randint(7, 9)
                self.O(cx - rr, cy - rr, cx + rr, cy + rr, mezclar(p2, p, rng.random()), tag=f)
            for _ in range(3):
                cx, cy = x0 + rng.randint(4, 27), y0 + rng.randint(4, 27)
                self.O(cx, cy, cx + 3, cy + 3, aclarar(p, 0.2), tag=f)
        elif estilo == 'empalizada':                   # troncos en fila
            for i in range(4):
                lx = x0 + i * 8
                col = mezclar(p2, p, 0.3 + rng.random() * 0.7)
                self.R(lx, y0, lx + 8, y1, col, b, 1, tag=f)
                self.L([lx + 3, y0 + 3 + rng.randint(0, 6), lx + 3, y1 - 3 - rng.randint(0, 6)],
                       oscurecer(col, 0.2), 1, tag=f)
        elif estilo == 'tablas':                       # tablones de madera
            for k in range(4):
                col = mezclar(p2, p, rng.random())
                self.R(x0, y0 + k * 8, x1, y0 + k * 8 + 8, col, b, 1, tag=f)
                if rng.random() < 0.25:
                    nx = x0 + rng.randint(4, 27)
                    self.O(nx, y0 + k * 8 + 3, nx + 2, y0 + k * 8 + 5, b, tag=f)
        else:                                          # bloques de hielo
            for yy in (y0, y0 + 16):
                col = mezclar(p2, p, 0.4 + rng.random() * 0.6)
                self.R(x0, yy, x1, yy + 16, col, b, 1, tag=f)
                self.P([x0 + 2, yy + 2, x0 + 12, yy + 2, x0 + 2, yy + 9], aclarar(col, 0.3), tag=f)
        if not self.es_pared(c, r + 1):                # cara de la pared que mira al suelo
            self.R(x0, y1 - 6, x1, y1, oscurecer(p2, 0.35), tag=f)
            self.L([x0, y1 - 6, x1, y1 - 6], aclarar(p, 0.15), 1, tag=f)

    # ---- suelos ----
    def suelo_tile(self, c, r, tm, nom, estilo, rng, liq):
        f = 'fondo'
        x0, y0 = c * T, r * T
        x1, y1 = x0 + T, y0 + T
        if estilo in ('hierba', 'arena', 'nieve', 'tierra'):   # suelo natural: sin cuadros
            col = tm['suelo']
        else:
            col = mezclar(tm['suelo'], tm['suelo2'], rng.random())
        if estilo in ('losas', 'hielo', 'adoquin') and (c + r) % 2:
            col = oscurecer(col, 0.03)
        if any(self.es_liquido(c + dx, r + dy) for dx, dy in VEC.values()):
            col = mezclar(col, liq[0], 0.18)            # el suelo junto a la lava brilla
        if estilo == 'hierba':
            self.R(x0, y0, x1, y1, col, tag=f)
            if rng.random() < 0.18:                    # mancha de hierba más oscura
                px, py = x0 + rng.randint(0, 12), y0 + rng.randint(0, 14)
                self.O(px, py, px + rng.randint(14, 20), py + rng.randint(9, 14),
                       mezclar(col, tm['suelo2'], 0.9), tag=f)
            for _ in range(rng.choice((0, 1, 1, 2))):  # matas de hierba
                px, py = x0 + rng.randint(5, 26), y0 + rng.randint(8, 28)
                tono = oscurecer(col, 0.22) if rng.random() < 0.6 else aclarar(col, 0.14)
                self.L([px - 3, py - 4, px - 1, py, px, py - 6, px + 1, py, px + 3, py - 4],
                       tono, 1, tag=f)
            x = rng.random()
            if nom == 'aldea' and x < 0.07:            # florecillas
                px, py = x0 + rng.randint(6, 24), y0 + rng.randint(6, 24)
                self.O(px, py, px + 5, py + 5, rng.choice(FLORES), tag=f)
                self.O(px + 2, py + 2, px + 3, py + 3, '#e8a020', tag=f)
            elif nom == 'bosque' and x < 0.04:         # setas
                px, py = x0 + rng.randint(6, 24), y0 + rng.randint(8, 24)
                self.R(px + 2, py + 3, px + 4, py + 7, '#e8dcc0', tag=f)
                self.O(px, py, px + 6, py + 5, '#c8403a', tag=f)
            elif nom == 'bosque' and x < 0.10:         # hojas caídas
                px, py = x0 + rng.randint(4, 24), y0 + rng.randint(4, 24)
                self.O(px, py, px + 6, py + 3, rng.choice(('#8a9a3a', '#7a5a2a')), tag=f)
            elif x > 0.94:                             # piedrecita
                px, py = x0 + rng.randint(4, 24), y0 + rng.randint(6, 26)
                self.O(px, py, px + 5, py + 4, mezclar(col, '#a0a0a0', 0.5), tag=f)
        elif estilo == 'losas':
            self.R(x0, y0, x1, y1, col, oscurecer(col, 0.28), 1, tag=f)
            self.L([x0 + 1, y1 - 2, x0 + 1, y0 + 1, x1 - 2, y0 + 1], aclarar(col, 0.08), 1, tag=f)
            x = rng.random()
            if x < 0.14:                               # grieta
                px, py = x0 + rng.randint(6, 20), y0 + rng.randint(6, 20)
                self.L([px, py, px + 4, py + 3, px + 3, py + 8, px + 8, py + 11],
                       oscurecer(col, 0.35), 1, tag=f)
            elif nom == 'subsuelo' and x < 0.30:       # musgo
                px, py = x0 + rng.randint(2, 18), y0 + rng.randint(2, 18)
                self.O(px, py, px + 12, py + 8, mezclar(col, '#3f8a5a', 0.45), tag=f)
            elif nom == 'castillo' and x < 0.20:       # brasa entre las losas
                px, py = x0 + rng.randint(4, 26), y0 + rng.randint(4, 26)
                self.O(px, py, px + 3, py + 3, mezclar(col, '#ff6a2a', 0.6), tag=f)
            elif nom == 'pruebas' and x < 0.20:        # runa grabada
                px, py = x0 + 16, y0 + 16
                self.P([px, py - 5, px + 5, py, px, py + 5, px - 5, py], '',
                       mezclar(col, tm['acento'], 0.35), 1, tag=f)
        elif estilo == 'roca':
            self.R(x0, y0, x1, y1, col, tag=f)
            for _ in range(rng.choice((1, 2))):
                px, py = x0 + rng.randint(2, 18), y0 + rng.randint(2, 18)
                w, h = rng.randint(8, 13), rng.randint(6, 10)
                self.P([px + 2, py, px + w, py + 1, px + w + 1, py + h - 2, px + w - 3, py + h,
                        px, py + h - 1], aclarar(col, 0.06) if rng.random() < 0.5
                       else oscurecer(col, 0.12), tag=f)
            if rng.random() < 0.10:                    # grieta encendida
                px, py = x0 + rng.randint(4, 16), y0 + rng.randint(4, 16)
                self.L([px, py, px + 5, py + 4, px + 7, py + 10, px + 12, py + 12],
                       mezclar(col, tm['acento'], 0.5), 1, tag=f)
        elif estilo == 'hielo':
            self.R(x0, y0, x1, y1, col, aclarar(col, 0.25), 1, tag=f)
            if rng.random() < 0.35:                    # reflejo
                px = x0 + rng.randint(4, 16)
                self.L([px, y1 - 6, px + 10, y0 + 6], aclarar(col, 0.45), 1, tag=f)
            if rng.random() < 0.06:                    # destello
                px, py = x0 + rng.randint(6, 26), y0 + rng.randint(6, 26)
                self.L([px - 3, py, px + 3, py], '#ffffff', 1, tag=f)
                self.L([px, py - 3, px, py + 3], '#ffffff', 1, tag=f)
        elif estilo == 'madera':
            for yy in (y0, y0 + 16):
                tono = mezclar(col, oscurecer(col, 0.1), rng.random())
                self.R(x0, yy, x1, yy + 16, tono, oscurecer(col, 0.3), 1, tag=f)
                self.L([x0 + 2, yy + 6 + rng.randint(0, 4), x1 - 2, yy + 6 + rng.randint(0, 4)],
                       oscurecer(tono, 0.08), 1, tag=f)
            sx = x0 + rng.randint(6, 26)               # junta entre tablas
            yy = y0 if rng.random() < 0.5 else y0 + 16
            self.L([sx, yy, sx, yy + 16], oscurecer(col, 0.3), 1, tag=f)
        elif estilo == 'adoquin':
            self.R(x0, y0, x1, y1, oscurecer(col, 0.3), tag=f)
            for a, z, yy in ((0, 16, 0), (16, 32, 0), (0, 8, 16), (8, 24, 16), (24, 32, 16)):
                tono = mezclar(tm['suelo'], tm['suelo2'], rng.random())
                self.R(x0 + a + (1 if a else 0), y0 + yy + 1, x0 + z - (1 if z < 32 else 0),
                       y0 + yy + 15, tono, tag=f)
        else:                                          # arena, nieve o tierra
            self.R(x0, y0, x1, y1, col, tag=f)
            if rng.random() < 0.18:                    # mancha suave
                px, py = x0 + rng.randint(0, 12), y0 + rng.randint(0, 14)
                self.O(px, py, px + rng.randint(14, 20), py + rng.randint(9, 14),
                       tm['suelo2'], tag=f)
            for _ in range(2):
                px, py = x0 + rng.randint(3, 27), y0 + rng.randint(3, 27)
                self.O(px, py, px + 2, py + 2, oscurecer(col, 0.15) if rng.random() < 0.6
                       else aclarar(col, 0.12), tag=f)
            x = rng.random()
            if estilo == 'nieve' and x < 0.3:          # montoncito de nieve
                px, py = x0 + rng.randint(2, 18), y0 + rng.randint(4, 22)
                self.O(px, py, px + 12, py + 6, aclarar(col, 0.5), tag=f)
            elif estilo == 'arena' and x < 0.12:       # ondas en la arena
                px, py = x0 + rng.randint(3, 14), y0 + rng.randint(8, 24)
                self.L([px, py, px + 6, py - 2, px + 12, py], oscurecer(col, 0.1), 1,
                       tag=f, smooth=True)
            elif estilo == 'tierra' and x < 0.25:      # matas
                px, py = x0 + rng.randint(5, 26), y0 + rng.randint(8, 28)
                self.L([px - 3, py - 4, px - 1, py, px, py - 6, px + 1, py, px + 3, py - 4],
                       '#6a8a4a', 1, tag=f)
            elif x > 0.94:                             # piedrecita
                px, py = x0 + rng.randint(4, 24), y0 + rng.randint(6, 26)
                self.O(px, py, px + 5, py + 4, mezclar(col, '#808080', 0.5), tag=f)
        if self.es_pared(c, r - 1):                    # sombra de la pared de arriba
            self.R(x0, y0, x1, y0 + 7, oscurecer(col, 0.22), tag=f)
            self.R(x0, y0, x1, y0 + 3, oscurecer(col, 0.38), tag=f)
        if self.es_pared(c - 1, r):                    # sombra de la pared de la izquierda
            self.R(x0, y0, x0 + 4, y1, oscurecer(col, 0.22), tag=f)

    # ---- lava o agua venenosa ----
    def liquido_tile(self, c, r, liq, rng):
        f = 'fondo'
        x0, y0 = c * T, r * T
        x1, y1 = x0 + T, y0 + T
        self.R(x0, y0, x1, y1, liq[0], tag=f)
        for _ in range(2):
            px, py = x0 + rng.randint(3, 22), y0 + rng.randint(3, 22)
            self.O(px, py, px + rng.randint(6, 10), py + rng.randint(4, 7), liq[1], tag=f)
        px, py = x0 + rng.randint(4, 26), y0 + rng.randint(4, 26)
        self.O(px, py, px + 3, py + 3, liq[2], tag=f)
        orilla = oscurecer(liq[1], 0.35)               # borde donde toca el suelo
        if not self.es_liquido(c, r - 1):
            self.R(x0, y0, x1, y0 + 4, orilla, tag=f)
            self.L([x0, y0 + 5, x1, y0 + 5], liq[2], 1, tag=f)
        if not self.es_liquido(c, r + 1):
            self.R(x0, y1 - 3, x1, y1, orilla, tag=f)
        if not self.es_liquido(c - 1, r):
            self.R(x0, y0, x0 + 3, y1, orilla, tag=f)
        if not self.es_liquido(c + 1, r):
            self.R(x1 - 3, y0, x1, y1, orilla, tag=f)

    # ---- postes, muros de ceniza y bloques de hielo ----
    def objeto_fijo(self, c, r, ch):
        x0, y0 = c * T, r * T
        if ch == '+':                                  # poste para el gancho
            cx, cy = x0 + 16, y0 + 16
            self.O(cx - 12, cy + 4, cx + 12, cy + 13, '#111', tag='fondo', stipple='gray50')
            self.R(cx - 9, cy - 4, cx + 9, cy + 9, '#6a6a74', '#2a2a30', 2, tag='fondo')
            self.O(cx - 10, cy - 12, cx + 10, cy + 2, '#8a8a94', '#2a2a30', 2, tag='fondo')
            self.O(cx - 5, cy - 8, cx + 5, cy - 2, '', '#d9b24a', 2, tag='fondo')
        elif ch == 'X':                                # muro de ceniza
            self.R(x0 + 1, y0 + 1, x0 + T - 1, y0 + T - 1, '#4a4248', '#1a1418', 2, tag='fondo')
            for k in range(3):
                px, py = x0 + 5 + k * 8, y0 + 6 + (k % 2) * 10
                self.O(px, py, px + 7, py + 6, '#6a6068', tag='fondo')
            self.L([x0 + 6, y0 + 26, x0 + 14, y0 + 18, x0 + 20, y0 + 24], '#ff6a2a', 1,
                   tag='fondo')
        elif ch == 'I':                                # bloque de hielo
            self.R(x0 + 1, y0 + 1, x0 + T - 1, y0 + T - 1, '#bfe6f5', '#3f7fa8', 2, tag='fondo')
            self.P([x0 + 4, y0 + 4, x0 + 18, y0 + 4, x0 + 4, y0 + 18], '#f2fbff', tag='fondo')
            self.L([x0 + 22, y0 + 8, x0 + 16, y0 + 18, x0 + 24, y0 + 26], '#7fb8d8', 1,
                   tag='fondo')

    # ---- escena de juego ----
    def dibujar(self):
        cv = self.cv
        e = self.estado
        desde_menu = e in ('logros', 'skins') and self.vol_estado == 'modo'
        if e in ('modo', 'jug', 'prox', 'menu', 'confirmar') or desde_menu:
            cv.delete('all')
            if e == 'logros':
                self.dibujar_logros()
            elif e == 'skins':
                self.dibujar_skins()
            else:
                self.dibujar_menu()
            self.dibujar_banner_logro(0)
            cv.scale('din', 0, 0, ZOOM, ZOOM)
            return
        if e == 'escena' and self.esc.modo == 'creditos':
            cv.delete('all')
            self.dibujar_creditos()
            cv.scale('din', 0, 0, ZOOM, ZOOM)
            return
        cv.delete('din')
        self.dibujar_mundo()
        self.dibujar_hud()
        if e == 'pausa':
            self.dibujar_pausa()
        elif e == 'dialogo':
            self.dibujar_dialogo()
        elif e == 'tienda':
            self.dibujar_tienda()
        elif e == 'arena_menu':
            self.dibujar_arena_menu()
        elif e == 'resultado':
            self.dibujar_resultado()
        elif e == 'escena':
            self.dibujar_escena()
        elif e == 'tskins':
            self.dibujar_tskins()
        elif e == 'logros':
            self.dibujar_logros()
        elif e == 'skins':
            self.dibujar_skins()
        elif e == 'muerte':
            self.dibujar_muerte()
        self.dibujar_banner_logro(HUD_H)
        cv.scale('din', 0, 0, ZOOM, ZOOM)

    def dibujar_banner_logro(self, off):
        if not self.cola_logros:
            return
        titulo, texto, t = self.cola_logros[0]
        if self.estado != 'juego':           # con un menú abierto, el aviso va abajo
            off, y = 0, ALTO - 50
        else:
            y = 4 - max(0, 20 - (260 - t)) * 2 if t > 240 else 4
        self.R(60, y, ANCHO - 60, y + 38, '#1a1426', '#ffd54a', 2, off=off)
        self.P([76, y + 10, 79, y + 17, 86, y + 17, 80, y + 21, 83, y + 28, 76, y + 24, 69, y + 28,
                72, y + 21, 66, y + 17, 73, y + 17], '#ffd54a', off=off)
        self.TX(250, y + 12, "LOGRO: " + titulo, '#ffd54a', 10, off=off)
        self.TX(250, y + 28, texto, '#ffffff', 7, bold=False, off=off, width=ANCHO - 160)

    def panel(self, titulo):
        self.R(0, 0, ANCHO, ALTO, '#0f0b18', '', 0, off=0)
        self.R(8, 8, ANCHO - 8, ALTO - 8, '#171124', '#e0c878', 3, off=0)
        self.TX(240, 26, titulo, '#ffd54a', 14, off=0)

    def dibujar_logros(self):
        self.panel("LOGROS   %d/%d" % (len(self.perfil['logros']), len(LOGROS)))
        y0 = 62
        if self.vol_estado == 'juego':                     # pestañas: Logros | Misiones
            for i, nom in enumerate(("Logros", "Misiones")):
                sel = i == self.logros_tab
                self.TX(190 + i * 100, 48, nom, '#ffd54a' if sel else '#8a8a98', 10, off=0)
                if sel:
                    self.R(160 + i * 100, 56, 220 + i * 100, 58, '#ffd54a', off=0)
            y0 = 70
        if self.logros_tab == 0:
            filas = self.filas_logros()
            for k, (tipo, dato) in enumerate(filas[self.logros_scroll:self.logros_scroll + 10]):
                y = y0 + k * 29 + 12
                if tipo == 'cab':
                    self.TX(24, y, dato, '#e0c878', 9, anchor='w', off=0)
                    self.L([24, y + 9, ANCHO - 24, y + 9], '#4a3e2a', 1, off=0)
                    continue
                modo, nombre, desc, secreto = LOGROS[dato]
                ok = dato in self.perfil['logros']
                if secreto and not ok:
                    nombre, desc = "???", "Logro secreto."
                self.O(22, y - 9, 40, y + 9, '#e0b83a' if ok else '#2e2838',
                       '#6b5a2a' if ok else '#4a4458', 2, off=0)
                self.TX(31, y, "✔" if ok else "?", '#2b1100' if ok else '#6a6478', 9, off=0)
                self.TX(48, y - 6, nombre, '#ffffff' if ok else '#9a9aa8', 9, anchor='w', off=0)
                self.TX(48, y + 7, desc, '#c8c8d8' if ok else '#6f6f80', 7, bold=False,
                        anchor='w', off=0)
                premios = self.premios_logro(dato)
                if premios:
                    extra = (" +%d" % (len(premios) - 1)) if len(premios) > 1 else ""
                    self.TX(ANCHO - 22, y - 6, "Premio: " + premios[0] + extra,
                            '#e0b83a' if ok else '#7a6a40',
                            7, anchor='e', off=0)
            total = len(filas)
        else:
            for k, (mid_, m) in enumerate(MISIONES.items()):
                y = y0 + k * 40 + 16
                st = self.misiones.get(mid_)
                quien = NOMBRES_NPC[m['npc']]
                if st is None:
                    estado, col = "Sin aceptar: habla con %s en el poblado" % quien, '#8a8a98'
                elif st['estado'] == 'activa':
                    estado, col = "En curso: %d / %d" % (st['prog'], m['meta']), '#ffffff'
                elif st['estado'] == 'lista':
                    estado, col = "¡Lista! Entrégasela a %s" % quien, '#ffd54a'
                else:
                    estado, col = "Completada ✔", '#7fd35a'
                self.TX(30, y - 8, m['nombre'], '#ffffff', 10, anchor='w', off=0)
                self.TX(30, y + 8, estado, col, 8, bold=False, anchor='w', off=0)
                if st and st['estado'] == 'activa':
                    w = 140 * min(1, st['prog'] / m['meta'])
                    self.R(300, y + 3, 440, y + 13, '#2a2436', '#555', 1, off=0)
                    self.R(301, y + 4, 301 + w, y + 12, '#7fd35a', off=0)
            total = len(MISIONES)
        if total > 10:
            self.TX(ANCHO - 20, ALTO - 22, "↑↓", '#8a8a98', 8, anchor='e', off=0)
        pie = "↑↓ moverse   " + ("←→ pestaña   " if self.vol_estado == 'juego' else "") + "Esc: volver"
        self.TX(240, ALTO - 22, pie, '#8a8a98', 7, bold=False, off=0)

    def ampliar_desde(self, marca, cx, cy, k):
        """Amplía todo lo dibujado después del objeto 'marca' (para las vistas previas)."""
        for item in self.cv.find_all():
            if item > marca:
                self.cv.addtag_withtag('prev', item)
        self.cv.scale('prev', cx, cy, k, k)
        self.cv.dtag('prev', 'prev')

    def preview_skin(self, cat, sid, x, y, slot=0, k=2.0):
        """Vista previa grande de una skin (en la pantalla de Skins y en las tiendas)."""
        sk = SKINS[cat][sid]
        marca = self.cv.create_line(0, 0, 0, 0, tags='din')
        if cat in ('heroe', 'accesorio'):
            heroe = sid if cat == 'heroe' else self.skin_de(slot, 'heroe')
            acc = sid if cat == 'accesorio' else self.skin_de(slot, 'accesorio')
            cara = ('S', 'E', 'S', 'W')[(self.frame // 70) % 4]
            self.figura_heroe(x, y, cara, True, 0, self.frame, heroe, acc)
            self.ampliar_desde(marca, x, y, k)
        elif cat == 'espada':
            tx, ty = self.dibujar_hoja(x - 30, y, 1, 0, 30, sk, off=0)
            self.R(x - 34, y - 2, x - 22, y + 2, '#6b3f1d', off=0)
            self.cv.create_arc(tx - 9, ty - 9, tx + 9, ty + 9, start=-50, extent=100,
                               style='arc', outline=sk['destello'], width=2, tags='din')
            self.ampliar_desde(marca, x, y, k * 0.75)
        else:
            self.dibujar_flecha(x, y, 1, 0, sk, off=0, k=1.6)
            self.ampliar_desde(marca, x, y, k * 0.75)

    def dibujar_skins(self):
        self.panel("SKINS")
        cats = [c for c, _ in CATEGORIAS]
        cat = cats[self.sk_cat]
        for i, (c, nom) in enumerate(CATEGORIAS):                 # pestañas de categoría
            sel = i == self.sk_cat
            self.TX(78 + i * 108, 50, nom, '#ffd54a' if sel else '#8a8a98', 10, off=0)
            if sel:
                self.R(48 + i * 108, 58, 108 + i * 108, 60, '#ffd54a', off=0)
        for i in range(2):                                          # J1 / J2
            sel = i == self.sk_slot
            self.R(380 + i * 40, 16, 414 + i * 40, 36, '#2a2040' if sel else '#171124',
                   '#ffd54a' if sel else '#4a4458', 2, off=0)
            self.TX(397 + i * 40, 26, "J%d" % (i + 1), '#fff' if sel else '#8a8a98', 9, off=0)
        lista = list(SKINS[cat])
        ini = max(0, min(self.sk_idx - 3, len(lista) - 8))
        equip = self.skin_de(self.sk_slot, cat)
        for k, sid in enumerate(lista[ini:ini + 8]):
            i = ini + k
            y = 82 + k * 30
            tiene = self.tiene_skin(cat, sid)
            if i == self.sk_idx:
                self.R(22, y - 12, 256, y + 12, '#2a2040', '#ffd54a', 1, off=0)
            self.TX(34, y, SKINS[cat][sid]['nombre'], '#ffffff' if tiene else '#6f6f80', 10,
                    anchor='w', off=0)
            if sid == equip:
                self.TX(250, y, "EQUIPADA", '#7fd35a', 7, anchor='e', off=0)
            elif not tiene:
                self.TX(250, y, "bloqueada", '#7a6a80', 7, bold=False, anchor='e', off=0)
        sid = lista[self.sk_idx]
        self.R(272, 72, 456, 200, '#0f0b18', '#4a4458', 2, off=0)
        if cat in ('heroe', 'accesorio'):
            self.R(312, 172, 416, 180, '#2a2436', off=0)
            self.preview_skin(cat, sid, 364, 150, self.sk_slot, 2.0)
        else:
            self.preview_skin(cat, sid, 364, 136, self.sk_slot, 2.0)
        if not self.tiene_skin(cat, sid):
            self.TX(364, 191, "BLOQUEADA", '#ff8a8a', 8, off=0)
        self.TX(364, 214, SKINS[cat][sid]['nombre'], '#ffd54a', 11, off=0)
        self.TX(364, 230, "Tipo: " + FORMAS.get(SKINS[cat][sid].get('forma', ''), '-'),
                '#9a9aa8', 7, off=0)
        self.TX(278, 242, self.descripcion_skin(cat, sid), '#c8c8d8', 8, bold=False,
                anchor='nw', off=0, width=176)
        txt, t = self.msg_ui
        if t > 0:                       # el mensaje ocupa el sitio del aviso mientras se ve
            self.TX(364, 306, txt, '#fff3c0', 8, off=0, width=180)
        else:
            self.TX(364, 306, AVISO_SKIN, '#9fdc8a', 7, bold=False, off=0, width=180)
        resumen = []
        for i in range(2):
            resumen.append("J%d: %s" % (i + 1, " · ".join(SKINS[c][self.skin_de(i, c)]['nombre']
                                                         for c in cats)))
        self.TX(240, 342, resumen[0], '#8a8a98', 7, bold=False, off=0)
        self.TX(240, 354, resumen[1], '#8a8a98', 7, bold=False, off=0)
        self.TX(240, ALTO - 22, "↑↓ elegir   ←→ categoría   Tab: J1/J2   Enter: equipar   Esc: volver",
                '#8a8a98', 7, bold=False, off=0)

    def dibujar_tskins(self):
        j = self.tskin_j
        arts = self.articulos_skins(self.tskin_npc)
        self.R(0, HUD_H, ANCHO, ALTO, '#000', '', 0, off=0, stipple='gray50')
        alto = 120 + 30 * (len(arts) + 1)
        self.caja(30, 60, 450, 60 + alto)
        titulo = NOMBRES_TIENDA[self.tskin_npc].upper()
        if self.nj == 2:
            titulo += "  (J%d)" % (j.idx + 1)
        self.TX(240, 80, titulo, '#ffd54a', 12, off=0)
        self.O(56, 92, 68, 104, '#f4c430', '#6b5200', 2, off=0)
        self.TX(74, 98, str(j.monedas), '#fff', 9, anchor='w', off=0)
        for i in range(len(arts) + 1):
            y = 126 + i * 30
            sel = i == self.tskin_idx
            if sel:
                self.P([46, y - 7, 60, y, 46, y + 7], '#ffd54a', off=0)
            if i == len(arts):
                self.TX(70, y, "Salir", '#fff' if sel else '#9a9aa8', 11, anchor='w', off=0)
                continue
            cat, sid, precio = arts[i]
            nom_c = dict(CATEGORIAS)[cat]
            self.TX(70, y, "%s  (%s)" % (SKINS[cat][sid]['nombre'], nom_c),
                    '#fff' if sel else '#9a9aa8', 10, anchor='w', off=0)
            if self.tiene_skin(cat, sid):
                self.TX(296, y, "✔ tuya", '#7fd35a', 9, anchor='e', off=0)
            else:
                self.TX(296, y, "%d ◉" % precio, '#f4c430' if j.monedas >= precio else '#a05050',
                        10, anchor='e', off=0)
        if self.tskin_idx < len(arts):
            cat, sid, _ = arts[self.tskin_idx]
            self.R(318, 112, 438, 196, '#0f0b18', '#4a4458', 2, off=0)
            self.preview_skin(cat, sid, 378, 162 if cat in ('heroe', 'accesorio') else 154,
                              j.idx, 1.6)
            self.TX(378, 214, AVISO_SKIN, '#9fdc8a', 7, bold=False, off=0, width=124)
        txt, t = self.msg_ui
        if t > 0:
            self.TX(240, 60 + alto - 34, txt, '#fff3c0', 9, off=0)
        self.TX(240, 60 + alto - 14, "J / Enter: comprar o ponértela    Esc: salir", '#8a8a98', 7,
                bold=False, off=0)

    def dibujar_mundo(self):
        if not self.cv.find_withtag('fondo'):
            self.dibujar_fondo()
        tm = self.tema_sala()
        self.dibujar_puertas(tm)
        if self.mid == 5 and self.sala == (2, 0):
            self.dibujar_trono()
        for o in self.ondas:                                         # ondas del Orbe de Luz
            self.O(o.x - o.r, o.y - o.r, o.x + o.r, o.y + o.r, '#fff2b0', '', stipple='gray12')
            self.O(o.x - o.r, o.y - o.r, o.x + o.r, o.y + o.r, '', '#fff2b0', 3)
        for (c, r), falta in self.baldosas.items():                  # baldosas del puzle
            x0, y0 = c * T, r * T
            doble = self.baldosas_ini.get((c, r)) == 2
            if falta == 0:
                self.R(x0 + 2, y0 + 2, x0 + T - 2, y0 + T - 2, '#ffd54a', '#8a6a10', 2)
                self.R(x0 + 8, y0 + 8, x0 + T - 8, y0 + T - 8, '#fff2b0')
            elif doble and falta == 1:                               # doble pisada una vez
                self.R(x0 + 2, y0 + 2, x0 + T - 2, y0 + T - 2, '#d8823a', '#6a3a10', 2)
                self.O(x0 + 13, y0 + 13, x0 + 19, y0 + 19, '#fff2b0')
            else:
                self.R(x0 + 2, y0 + 2, x0 + T - 2, y0 + T - 2,
                       '#6a4a80' if doble else '#5a5470', '#2a2638', 2)
                if doble:                                            # dos puntos = dos pisadas
                    self.O(x0 + 8, y0 + 13, x0 + 14, y0 + 19, '#c8a0ff')
                    self.O(x0 + 18, y0 + 13, x0 + 24, y0 + 19, '#c8a0ff')
                else:
                    self.R(x0 + 10, y0 + 10, x0 + T - 10, y0 + T - 10, '', '#7a7490', 1)
        for r in range(FILAS):                                       # barreras de color
            for c in range(COLS):
                ch = self.grid[r][c]
                if ch not in 'RA':
                    continue
                x0, y0 = c * T, r * T
                col, osc = ('#d84a4a', '#6a1010') if ch == 'R' else ('#4a8ad8', '#10306a')
                if self.barrera_alzada(c, r):
                    self.R(x0 + 2, y0, x0 + T - 2, y0 + T - 4, col, osc, 2)
                    self.R(x0 + 6, y0 + 4, x0 + T - 6, y0 + 10, '#ffffff', stipple='gray50')
                    self.R(x0 + 2, y0 + T - 8, x0 + T - 2, y0 + T - 4, osc)
                else:
                    self.R(x0 + 4, y0 + 4, x0 + T - 4, y0 + T - 4, '', col, 2)
        for i, (c, r) in enumerate(getattr(self, 'lavas', [])):     # burbujas de lava
            ph = (self.frame + i * 37) % 90
            if ph < 24:
                bx, by = c * T + 8 + (i * 7) % 16, r * T + 8 + (i * 11) % 16
                k = ph / 4
                liq = LIQUIDO.get(self.dg['tema'], LIQUIDO_NORMAL)
                self.O(bx - k, by - k, bx + k, by + k, liq[3] if ph < 18 else liq[4])
        for k in self.caidas:                                        # sombra de los carámbanos
            rad = 6 + (55 - k.t) * 0.22
            self.O(k.x - rad, k.y - rad * 0.5 + 6, k.x + rad, k.y + rad * 0.5 + 6, '#1c3342',
                   stipple='gray50')
            if k.t < 14:
                yy = k.y - k.t * 4
                if getattr(k, 'fuego', False):
                    self.O(k.x - 6, yy - 10, k.x + 6, yy + 2, '#ff8a2a', '#ffd54a', 1)
                else:
                    self.P([k.x - 5, yy - 16, k.x + 5, yy - 16, k.x, yy + 4], '#e6f7ff', '#6aa8c8', 1)
        # interruptores
        for (c, r) in self.interruptores:
            presionado = self.sk in self.est['resueltas']
            self.R(c * T + 5, r * T + 5, c * T + 27, r * T + 27, '#555', '#222', 2)
            self.R(c * T + 8, r * T + 8, c * T + 24, r * T + 24,
                   '#e8c13a' if presionado else '#b04040', '#222')
        # antorchas
        for (c, r), on in self.antorchas.items():
            x, y = c * T + 16, r * T + 16
            self.R(x - 8, y + 2, x + 8, y + 12, '#6b6b6b', '#222')
            self.R(x - 5, y - 2, x + 5, y + 3, '#8a8a8a', '#222')
            if on:
                k = (self.frame // 4) % 3
                self.P([x - 7, y - 1, x - 4, y - 10 - k, x, y - 3, x + 3, y - 14 + k,
                        x + 7, y - 1], '#ff9a2a', '#ffd35a')
                self.P([x - 3, y - 1, x, y - 8, x + 3, y - 1], '#ffe98a')
            else:
                self.O(x - 3, y - 6, x + 3, y, '#444')
        # portales
        for p in self.portales:
            self.dibujar_portal(p)
        # objetos sueltos
        for d in self.drops:
            if d.vida is not None and d.vida < 100 and (self.frame // 4) % 2:
                continue
            self.dibujar_drop(d)
        # vasijas, bloques, NPC
        for v in self.vasijas:
            x, y = v.x, v.y
            self.O(x - 11, y + 8, x + 11, y + 13, '#222', stipple='gray50')
            self.O(x - 11, y - 8, x + 11, y + 11, '#b5683c', '#6d3a1c', 2)
            self.O(x - 8, y - 5, x - 3, y + 4, '#d99a6a')            # brillo
            self.R(x - 7, y - 12, x + 7, y - 7, '#c9814f', '#6d3a1c', 2)
            self.L([x - 8, y - 1, x + 8, y - 1], '#8a4a26', 2)
            self.L([x - 6, y + 4, x - 2, y + 2, x + 2, y + 4, x + 6, y + 2], '#8a4a26', 1)
        for b in self.bloques:
            x, y = b.x, b.y
            self.R(x - 15, y - 15, x + 15, y + 15, '#8d8d94', '#2d2d33', 2)
            self.L([x - 13, y + 13, x - 13, y - 13, x + 13, y - 13], '#c4c4cc', 2)   # luz
            self.L([x - 13, y + 13, x + 13, y + 13, x + 13, y - 13], '#5e5e66', 2)   # sombra
            self.R(x - 9, y - 9, x + 9, y + 9, '#a9a9b2', '#6c6c75')
            self.L([x - 6, y - 3, x + 2, y - 3], '#7a7a83', 2)
            self.L([x - 2, y + 3, x + 6, y + 3], '#7a7a83', 2)
        for n in self.npcs:
            self.dibujar_npc(n)
        # bombas
        for b in self.bombas_act:
            x, y = b.x, b.y
            self.O(x - 8, y - 6, x + 8, y + 10, '#1c1c1c', '#000', 2)
            self.L([x + 3, y - 6, x + 7, y - 12], '#caa56a', 2)
            if (b.t // 6) % 2:
                self.O(x - 3, y - 2, x + 3, y + 3, '#888')
            self.O(x + 5, y - 15, x + 10, y - 10, '#ffcc33' if (self.frame // 3) % 2 else '#ff6a00')
        # enemigos
        for e in self.enemigos:
            if getattr(e, 'elite', False):             # enemigo de élite del Coliseo
                self.O(e.x - 18, e.y - 18, e.x + 18, e.y + 18, '#ffd54a', '', stipple='gray25')
            if getattr(e, 'campeon', False):           # el campeón se dibuja más grande
                marca = self.cv.create_line(0, 0, 0, 0, tags='din')
                self.dibujar_enemigo(e)
                self.ampliar_desde(marca, e.x, e.y + HUD_H, 1.6)
            else:
                self.dibujar_enemigo(e)
        if self.reto and self.reto.limite:            # reloj del reto
            quedan = max(0, (self.reto.limite - self.reto.t) // 60 + 1)
            col = '#ff8a8a' if quedan <= 5 else '#fff3c0'
            self.R(200, 4, 280, 22, '#14101c', '#d9c27a', 1)
            self.TX(240, 13, "⏱ %d" % quedan, col, 10)
        for s in self.semillas:
            tema = getattr(s, 'tema', 'bosque')
            if tema == 'fuego':
                self.O(s.x - 6, s.y - 6, s.x + 6, s.y + 6, '#ff7a2c', '', stipple='gray50')
                self.O(s.x - 4, s.y - 4, s.x + 4, s.y + 4, '#ffb347', '#c8401a')
                self.O(s.x - 2, s.y - 2, s.x + 2, s.y + 2, '#fff2b0')
            elif tema == 'hielo':
                self.P([s.x, s.y - 6, s.x + 4, s.y, s.x, s.y + 6, s.x - 4, s.y], '#e6f7ff', '#3a8ab0', 1)
            elif tema == 'castillo':                                 # orbes de ceniza
                self.O(s.x - 7, s.y - 7, s.x + 7, s.y + 7, '#2a1a22', '', stipple='gray50')
                self.O(s.x - 5, s.y - 5, s.x + 5, s.y + 5, '#1a1218', '#ff4a2a', 1)
                self.O(s.x - 2, s.y - 2, s.x + 2, s.y + 2, '#ff8a2a')
            else:
                self.O(s.x - 4, s.y - 4, s.x + 4, s.y + 4, '#e3d24a', '#5b4a10')
        for b in self.bolas:                                         # bolas de la Vara de Brasas
            k = 1 + (self.frame // 3) % 2
            self.O(b.x - 9, b.y - 9, b.x + 9, b.y + 9, '#ff7a2c', '', stipple='gray50')
            self.O(b.x - 6 - k, b.y - 6 - k, b.x + 6 + k, b.y + 6 + k, '#ff9a2a', '#c8401a')
            self.O(b.x - 3, b.y - 3, b.x + 3, b.y + 3, '#fff2b0')
        for j in self.jugs:                                          # cadenas de los ganchos
            g = j.gancho
            if not g:
                continue
            self.L([j.x, j.y - 2, g.x, g.y], '#5a5a64', 2)
            dist = math.hypot(g.x - j.x, g.y - j.y)
            n = int(dist // 7)
            for i in range(1, n):
                px = j.x + (g.x - j.x) * i / n
                py = j.y - 2 + (g.y - j.y + 2) * i / n
                self.O(px - 2, py - 2, px + 2, py + 2, '#a8a8b2', '#3a3a44')
            fx, fy = VEC[g.d]
            self.P([g.x + fx * 7, g.y + fy * 7, g.x - fy * 6, g.y + fx * 6, g.x + fy * 6,
                    g.y - fx * 6], '#c8c8d0', '#3a3a44', 1)
            self.L([g.x - fy * 6, g.y + fx * 6, g.x - fy * 7 + fx * 4, g.y + fx * 7 + fy * 4],
                   '#c8c8d0', 2)
            self.L([g.x + fy * 6, g.y - fx * 6, g.x + fy * 7 + fx * 4, g.y - fx * 7 + fy * 4],
                   '#c8c8d0', 2)
        for f in self.flechas_vol:
            fx, fy = VEC[f.d]
            self.dibujar_flecha(f.x, f.y, fx, fy, SKINS['flecha'].get(f.skin, SKINS['flecha']['madera']))
        # héroe
        for j in self.jugs:
            self.dibujar_jugador(j)
        # explosiones
        for x, y, t in self.explosiones:
            r = 12 + t * 2.1
            self.O(x - r, y - r, x + r, y + r, '#ff8a1c' if t < 12 else '#ffd27a',
                   '#fff2b0', 3, stipple='gray50' if t > 14 else '')
            self.O(x - r / 2, y - r / 2, x + r / 2, y + r / 2, '#fff2b0')
        # partículas
        for p in self.particulas:
            self.R(p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2, p[5])
        if self.oscuro:
            self.dibujar_oscuridad()
        # barra del jefe y aviso
        for e in self.enemigos:
            if e.tipo == 'jefe':
                w = 220 * e.hp / e.hpmax
                self.R(130, 8, 350, 18, '#2a0f0f', '#000', 2)
                self.R(131, 9, 131 + w, 17, '#d23b3b')
                self.TX(240, 13, e.nombre, '#fff', 7)
        txt, n = self.aviso
        if n > 0 and self.estado == 'juego':
            self.R(40, FILAS * T - 38, ANCHO - 40, FILAS * T - 12, '#101010', '#d9c27a', 2)
            self.TX(ANCHO / 2, FILAS * T - 25, txt, '#fff3c0', 9, width=ANCHO - 90)

    def jaula_entera(self):
        if 5 in self.superadas:
            return False
        es = self.esc
        return es is None or es.modo == 'ceniza' or (es.modo == 'jaula' and es.t < 20)

    def dibujar_trono(self):
        """Salón del Trono: alfombra, trono de Vortak y la jaula de Luma."""
        self.R(6.5 * T, 1 * T + 30, 8.5 * T, 10 * T, '#5a1414', '#2a0606', 1)
        self.L([6.5 * T + 4, 1 * T + 30, 6.5 * T + 4, 10 * T], '#d9b24a', 1)
        self.L([8.5 * T - 4, 1 * T + 30, 8.5 * T - 4, 10 * T], '#d9b24a', 1)
        tx, ty = 7 * T + 16, 1 * T + 12
        self.P([tx - 16, ty + 18, tx - 14, ty - 14, tx - 6, ty - 22, tx, ty - 16, tx + 6, ty - 22,
                tx + 14, ty - 14, tx + 16, ty + 18], '#2a1a22', '#ff6a2a', 2)
        self.R(tx - 12, ty + 4, tx + 12, ty + 18, '#5a1414', '#2a0606', 1)
        jx, jy = self.JAULA
        self.R(jx - 20, jy + 18, jx + 20, jy + 24, '#3a3a44', '#111', 1)
        if self.jaula_entera():
            self.figura_heroe(jx, jy + 10, 'S', False, HUD_H, 0, 'luma')
            self.R(jx - 18, jy - 26, jx + 18, jy + 18, '', '#8a8a92', 2)
            for dx in range(-12, 13, 6):
                self.L([jx + dx, jy - 26, jx + dx, jy + 18], '#8a8a92', 2)
            self.P([jx - 20, jy - 26, jx, jy - 36, jx + 20, jy - 26], '#5a5a64', '#111', 1)
        elif 5 not in self.superadas:                            # jaula rota
            for dx in (-12, -2, 9):
                self.L([jx + dx, jy + 18, jx + dx - 6, jy + 4], '#8a8a92', 2)

    def dibujar_puertas(self, tm):
        for d, info in self.puertas.items():
            c, r = POS_PUERTA[d]
            x0, y0 = c * T, r * T
            est = self.estado_puerta(d)
            if est in ('abierta', 'sin_espada'):
                luz = info['tipo'] == 'salida'
                self.R(x0, y0, x0 + T, y0 + T, '#fff2b8' if luz else tm['borde'])
                self.R(x0 + 2, y0 + 2, x0 + T - 2, y0 + T - 2, '#e9cf7a' if luz else '#141414')
                if d in 'NS':
                    self.R(x0, y0, x0 + 3, y0 + T, '#5a3a1a')
                    self.R(x0 + T - 3, y0, x0 + T, y0 + T, '#5a3a1a')
                else:
                    self.R(x0, y0, x0 + T, y0 + 3, '#5a3a1a')
                    self.R(x0, y0 + T - 3, x0 + T, y0 + T, '#5a3a1a')
                continue
            if est == 'llave':
                self.R(x0, y0, x0 + T, y0 + T, '#7a4a22', '#2b1808', 2)
                self.R(x0 + 4, y0 + 4, x0 + T - 4, y0 + T - 4, '#945c2c', '#4a2c12')
                self.O(x0 + 11, y0 + 9, x0 + 21, y0 + 19, '#f1c93b', '#6b5200', 2)
                self.R(x0 + 14, y0 + 17, x0 + 18, y0 + 25, '#f1c93b')
            elif est == 'jefe':
                self.R(x0, y0, x0 + T, y0 + T, '#5b1414', '#1a0404', 2)
                self.P([x0 + 16, y0 + 3, x0 + 29, y0 + 16, x0 + 16, y0 + 29, x0 + 3, y0 + 16],
                       '#8d2323', '#f1c93b', 2)
                self.O(x0 + 12, y0 + 12, x0 + 20, y0 + 20, '#f1c93b', '#6b5200')
            elif est == 'cerrada':
                self.R(x0, y0, x0 + T, y0 + T, '#2a2a2e', '#000', 1)
                for i in range(4):
                    self.R(x0 + 3 + i * 8, y0 + 1, x0 + 7 + i * 8, y0 + T - 1, '#8a8a92', '#444')
            elif est == 'puzle':
                self.R(x0, y0, x0 + T, y0 + T, '#4a4a58', '#1e1e28', 2)
                col = '#6fd0ff' if (self.frame // 20) % 2 else '#3f8fb8'
                self.O(x0 + 8, y0 + 8, x0 + 24, y0 + 24, '', col, 2)
                self.L([x0 + 16, y0 + 5, x0 + 16, y0 + 27], col, 2)
            elif est == 'grieta':                     # la pared ya está en el fondo: solo grietas
                borde = aclarar(tm['pared'], 0.35)     # borde claro para que se vea bien
                grieta = [x0 + 6, y0 + 2, x0 + 14, y0 + 12, x0 + 9, y0 + 18, x0 + 20, y0 + 30]
                rama = [x0 + 14, y0 + 12, x0 + 24, y0 + 10]
                self.L(grieta, borde, 4)
                self.L(rama, borde, 4)
                self.L(grieta, '#0a0a0a', 2)
                self.L(rama, '#0a0a0a', 2)

    def dibujar_portal(self, p):
        n = p.n
        dg = MAZMORRAS[n]
        tm = TEMAS[dg['tema']]
        x, y = p.x, p.y
        disp = self.portal_abierto(n)
        col = tm['portal'] if disp else '#777'
        if n == 6:                                   # trampilla al subsuelo
            self.R(x - 16, y - 14, x + 16, y + 16, '#5a3a1a', '#22160c', 2)
            if disp:
                self.R(x - 12, y - 10, x + 12, y + 12, '#06100a')
                for k in range(3):                   # escalones que bajan
                    self.R(x - 10 + k * 2, y - 8 + k * 7, x + 10 - k * 2, y - 4 + k * 7, '#3a2a1a')
                g = (self.frame // 10) % 3
                self.O(x - 6 - g, y + 2 - g, x + 6 + g, y + 10 + g, '#7fffd4', '', stipple='gray25')
                self.R(x - 16, y - 24, x + 16, y - 14, '#7a5230', '#22160c', 2)   # tapa abierta
            else:
                for k in range(4):
                    self.L([x - 14, y - 8 + k * 7, x + 14, y - 8 + k * 7], '#3a2410', 1)
                self.O(x - 4, y - 2, x + 4, y + 6, '', '#999', 2)
            self.TX(x, y + 26, "Trampilla", '#d0ffe8' if disp else '#9a9aa8', 7)
            return
        if n == 5:                                   # la puerta del castillo
            self.O(x - 40, y + 14, x + 40, y + 30, '#111', stipple='gray50')
            for dx in (-30, 30):                     # torres
                self.R(x + dx - 9, y - 34, x + dx + 9, y + 22, '#2a2430', '#060408', 2)
                for k in range(3):
                    self.R(x + dx - 9 + k * 7, y - 40, x + dx - 5 + k * 7, y - 34, '#2a2430')
            self.R(x - 22, y - 22, x + 22, y + 22, '#3a3040', '#060408', 2)
            self.P([x - 13, y + 22, x - 13, y - 4, x, y - 15, x + 13, y - 4, x + 13, y + 22],
                   '#120a0e' if disp else '#2a2a30', col, 2)
            if disp:
                k = (self.frame // 5) % 3
                self.O(x - 6 - k, y + 2 - k, x + 6 + k, y + 14 + k, '#ff4a2a', '', stipple='gray50')
            else:
                self.O(x - 5, y - 4, x + 5, y + 6, '', '#bbb', 2)
                self.R(x - 7, y + 2, x + 7, y + 13, '#bbb', '#555', 1)
            self.TX(x, y + 40, ("✔ " if n in self.superadas else "") + dg['nombre'], '#ffd0c0', 8)
            return
        if n == 4:                                   # el Gran Portal
            self.O(x - 44, y - 30, x + 44, y + 34, '#111', stipple='gray50')
            for i in range(14):
                a = i * 2 * math.pi / 14 + self.frame * 0.01
                self.O(x + math.cos(a) * 34 - 6, y + math.sin(a) * 34 - 6,
                       x + math.cos(a) * 34 + 6, y + math.sin(a) * 34 + 6, '#b8b0c8', '#3a3650')
            self.O(x - 27, y - 27, x + 27, y + 27, '#0e0c14', col, 3)
            if disp:
                for k in range(3):
                    rr = 6 + ((self.frame // 3 + k * 7) % 21)
                    self.O(x - rr, y - rr, x + rr, y + rr, '', col, 1)
                self.O(x - 6, y - 6, x + 6, y + 6, '#ffffff')
            else:
                self.O(x - 7, y - 14, x + 7, y + 1, '', '#bbb', 3)
                self.R(x - 10, y - 5, x + 10, y + 10, '#bbb', '#555', 1)
            self.TX(x, y + 46, ("✔ " if n in self.superadas else "") + dg['nombre'], '#f0e0ff', 8)
            return
        for i in range(8):
            a = i * math.pi / 4 + self.frame * 0.02
            self.O(x + math.cos(a) * 17 - 4, y + math.sin(a) * 17 - 4,
                   x + math.cos(a) * 17 + 4, y + math.sin(a) * 17 + 4, '#8d8d94', '#333')
        self.O(x - 13, y - 13, x + 13, y + 13, '#101018', col, 2)
        if disp:
            k = 5 + (self.frame // 6) % 3
            self.O(x - k, y - k, x + k, y + k, col)
        elif 'salas' in dg:                         # candado: falta la mazmorra anterior
            self.O(x - 5, y - 9, x + 5, y + 1, '', '#bbb', 2)
            self.R(x - 7, y - 3, x + 7, y + 7, '#bbb', '#555', 1)
        else:
            self.L([x - 6, y - 6, x + 6, y + 6], '#999', 2)
            self.L([x + 6, y - 6, x - 6, y + 6], '#999', 2)
        self.TX(x, y + 28, ("✔ " if n in self.superadas else "") + dg['nombre'], '#fff6d0', 7)

    def dibujar_drop(self, d):
        x, y, t = d.x, d.y, d.tipo
        b = math.sin(self.frame * 0.12 + x) * 1.5
        if t in ('moneda', 'moneda5'):
            c = '#f4c430' if t == 'moneda' else '#4aa8ff'
            self.O(x - 5, y - 5 + b, x + 5, y + 5 + b, c, '#6b5200', 2)
        elif t == 'corazon':
            self.corazon(x - 7, y - 6 + b, 2, off=HUD_H, tam=14)
        elif t == 'bomba':
            self.O(x - 6, y - 4 + b, x + 6, y + 8 + b, '#222', '#000', 2)
            self.L([x + 2, y - 4 + b, x + 5, y - 9 + b], '#caa56a', 2)
        elif t == 'flecha':
            self.L([x - 8, y + 6 + b, x + 7, y - 6 + b], '#e8e0c0', 2)
            self.P([x + 9, y - 8 + b, x + 2, y - 5 + b, x + 6, y - 1 + b], '#ccc')
        elif t == 'llave':
            self.dibujar_llave(x, y + b, '#f1c93b')
        elif t == 'llave_jefe':
            self.dibujar_llave(x, y + b, '#d94141', grande=True)
        elif t == 'corazon_cont':
            self.O(x - 17, y - 17 + b, x + 17, y + 17 + b, '#ffe9a0', '', stipple='gray25')
            self.corazon(x - 12, y - 11 + b, 2, off=HUD_H, tam=24)
            self.TX(x, y - 26, "+1 corazón", '#ffd0d0', 7)
        elif t in ('arco', 'gancho', 'vara', 'luz'):
            self.O(x - 21, y - 21 + b, x + 21, y + 21 + b, '#ffe9a0', '', stipple='gray25')
            self.dibujar_icono(t, x, y + b, 1.5)
        elif t == 'cristal':
            k = math.sin(self.frame * 0.1) * 3
            self.O(x - 20, y - 20, x + 20, y + 20, '#a8f0ff', '', stipple='gray25')
            self.P([x, y - 15 + k, x + 9, y + k, x, y + 15 + k, x - 9, y + k],
                   '#7fe7ff', '#fff', 2)
            self.P([x, y - 15 + k, x + 4, y + k, x, y + 15 + k], '#d6faff')
            self.TX(x, y - 28, "SALIR", '#d6faff', 7)
            if any(o.tipo == 'corazon_cont' for o in self.drops):
                self.TX(x, y + 28, "(coge antes el corazón)", '#9ab8cc', 6, bold=False)

    def dibujar_llave(self, x, y, col, grande=False, off=HUD_H):
        k = 1.3 if grande else 1
        self.O(x - 5 * k, y - 8 * k, x + 5 * k, y + 2 * k, '', col, 3, off=off)
        self.R(x - 1.5 * k, y + 2 * k, x + 1.5 * k, y + 11 * k, col, off=off)
        self.R(x + 1 * k, y + 7 * k, x + 5 * k, y + 9 * k, col, off=off)

    def corazon(self, x, y, estado, off=HUD_H, tam=14, tag='din'):
        """Dibuja un corazón. estado: 2 lleno, 1 medio, 0 vacío."""
        k = tam / 14.0
        lleno, vacio = '#e5313f', '#3b1a22'
        izq = lleno if estado >= 1 else vacio
        der = lleno if estado >= 2 else vacio
        self.O(x, y, x + 8 * k, y + 8 * k, izq, off=off, tag=tag)
        self.O(x + 6 * k, y, x + 14 * k, y + 8 * k, der, off=off, tag=tag)
        self.P([x + 0.4 * k, y + 5 * k, x + 7 * k, y + 5 * k, x + 7 * k, y + 14 * k], izq,
               off=off, tag=tag)
        self.P([x + 7 * k, y + 5 * k, x + 13.6 * k, y + 5 * k, x + 7 * k, y + 14 * k], der,
               off=off, tag=tag)

    def dibujar_icono(self, obj, x, y, k=1.0, off=HUD_H):
        if obj == 'bombas':
            self.O(x - 8 * k, y - 5 * k, x + 8 * k, y + 11 * k, '#262626', '#000', 2, off=off)
            self.L([x + 3 * k, y - 5 * k, x + 7 * k, y - 11 * k], '#caa56a', 2, off=off)
            self.O(x + 5 * k, y - 15 * k, x + 10 * k, y - 10 * k, '#ff9a2a', off=off)
        elif obj == 'arco':
            self.cv.create_arc(x - 10 * k, y - 12 * k + off, x + 10 * k, y + 12 * k + off,
                               start=-80, extent=160, style='arc', outline='#c98a4a',
                               width=round(3 * ZOOM), tags='din')
            self.L([x + 3 * k, y - 11 * k, x + 3 * k, y + 11 * k], '#e8e0c0', 1, off=off)
            self.L([x - 9 * k, y, x + 9 * k, y], '#e8e0c0', 2, off=off)
            self.P([x + 12 * k, y, x + 6 * k, y - 3 * k, x + 6 * k, y + 3 * k], '#ccc', off=off)
        elif obj == 'gancho':
            for i in range(4):
                px, py = x - 9 * k + i * 4 * k, y + 9 * k - i * 4 * k
                self.O(px - 2 * k, py - 2 * k, px + 2 * k, py + 2 * k, '', '#a8a8b2', 1, off=off)
            self.P([x + 10 * k, y - 10 * k, x + 2 * k, y - 8 * k, x + 8 * k, y - 2 * k], '#d0d0d8',
                   '#3a3a44', 1, off=off)
            self.L([x + 2 * k, y - 8 * k, x - 1 * k, y - 12 * k], '#d0d0d8', 2, off=off)
            self.L([x + 8 * k, y - 2 * k, x + 12 * k, y + 1 * k], '#d0d0d8', 2, off=off)
        elif obj == 'luz':
            pul = 1 + (self.frame // 8) % 2
            self.O(x - 11 * k, y - 11 * k, x + 11 * k, y + 11 * k, '#fff2b0', '', off=off,
                   stipple='gray25')
            self.O(x - (7 + pul) * k, y - (7 + pul) * k, x + (7 + pul) * k, y + (7 + pul) * k,
                   '#fff8d0', '#d9b24a', 1, off=off)
            self.O(x - 3 * k, y - 3 * k, x + 3 * k, y + 3 * k, '#ffffff', off=off)
        elif obj == 'vara':
            self.L([x - 8 * k, y + 10 * k, x + 4 * k, y - 4 * k], '#8a5a2a', 3, off=off)
            self.O(x + 1 * k, y - 11 * k, x + 11 * k, y - 1 * k, '#ff7a2c', '#7a2a10', 1, off=off)
            self.O(x + 4 * k, y - 8 * k, x + 8 * k, y - 4 * k, '#fff2b0', off=off)
            fl = (self.frame // 5) % 2
            self.P([x + 3 * k, y - 10 * k, x + 6 * k, y - (16 + fl) * k, x + 9 * k, y - 10 * k],
                   '#ffd54a', off=off)
        else:
            self.L([x - 8 * k, y + 8 * k, x + 6 * k, y - 6 * k], '#aaa', 3, off=off)

    # ---- personajes ----
    # Altura de la cabeza y de los ojos de cada forma (para colocar los accesorios)
    TOPE = {'normal': -17, 'guerrera': -16, 'anciano': -27, 'robot': -25, 'babosa': -13,
            'caballero': -25, 'arbolito': -27, 'espectro': -18, 'gato': -20}
    OJOS = {'normal': -8, 'guerrera': -9, 'anciano': -8, 'robot': -12, 'babosa': -3,
            'caballero': -10, 'arbolito': -7, 'espectro': -10, 'gato': -10}

    def figura_heroe(self, x, y, cara, andando, off=HUD_H, anim=0, skin='azul', acc='ninguno'):
        """Dibuja al héroe con su skin (forma y colores) y su accesorio."""
        sk = SKINS['heroe'].get(skin) or SKINS['heroe']['azul']
        forma = sk.get('forma', 'normal')
        bob = math.sin(anim * 0.35) * 1.6 if andando else 0
        paso = math.sin(anim * 0.35) * 3 if andando else 0
        if forma == 'espectro':
            bob = math.sin(self.frame * 0.1) * 2 - 2              # flota
            self.O(x - 7, y + 8, x + 7, y + 12, '#111', off=off, stipple='gray25')
        else:
            self.O(x - 9, y + 7, x + 9, y + 12, '#111', off=off, stipple='gray50')
        ac = SKINS['accesorio'].get(acc or 'ninguno') or SKINS['accesorio']['ninguno']
        self.accesorio(ac, forma, x, y + bob, cara, off, 'detras')
        getattr(self, 'cuerpo_' + forma)(x, y, cara, bob, paso, sk, off, andando, anim)
        self.accesorio(ac, forma, x, y + bob, cara, off, 'delante')

    def ojos(self, x, y, cara, off, col='#222', r=1):
        """Dos ojos de frente, uno de lado, ninguno de espaldas."""
        if cara == 'S':
            self.O(x - 4, y - r, x - 4 + 2 * r, y + r, col, off=off)
            self.O(x + 4 - 2 * r, y - r, x + 4, y + r, col, off=off)
        elif cara == 'W':
            self.O(x - 5, y - r, x - 5 + 2 * r, y + r, col, off=off)
        elif cara == 'E':
            self.O(x + 5 - 2 * r, y - r, x + 5, y + r, col, off=off)

    def botas(self, x, y, paso, col, off):
        self.R(x - 6, y + 4, x - 1, y + 10 + paso * 0.5, col, off=off)
        self.R(x + 1, y + 4, x + 6, y + 10 - paso * 0.5, col, off=off)

    def cuerpo_normal(self, x, y, cara, bob, paso, sk, off, andando, anim):
        tun, tun_o, gor, gor_o = sk['cols']
        self.botas(x, y, paso, '#5a3a1a', off)
        self.O(x - 8, y - 5 + bob, x + 8, y + 8 + bob, tun, tun_o, 2, off=off)
        self.R(x - 8, y + 2 + bob, x + 8, y + 4 + bob, '#7a4a1e', off=off)          # cinturón
        self.O(x - 7, y - 15 + bob, x + 7, y - 2 + bob, '#f2c9a0', '#8a5a30', 1, off=off)
        if cara == 'N':
            self.O(x - 7, y - 15 + bob, x + 7, y - 5 + bob, '#6b3f1d', off=off)
        sx = {'W': 8, 'E': -8}.get(cara, 0)
        self.P([x - 8, y - 9 + bob, x - 6, y - 17 + bob, x + 6, y - 17 + bob, x + 8, y - 9 + bob,
                x + sx * 0.4, y - 11 + bob], gor, gor_o, 1, off=off)
        self.P([x + 4 * (1 if sx <= 0 else -1), y - 17 + bob, x + sx, y - 14 + bob,
                x + sx * 1.8, y - 8 + bob], gor, gor_o, 1, off=off)
        self.ojos(x, y - 8 + bob, cara, off)
        if cara in 'SEW':
            self.L([x - 6, y - 3 + bob, x - 11, y - 12 + bob], '#c8c8d0', 2, off=off)

    def cuerpo_guerrera(self, x, y, cara, bob, paso, sk, off, andando, anim):
        tun, tun_o, pelo, pelo_o = sk['cols']
        acc = sk.get('acento', '#e8c13a')
        b = y + bob
        self.botas(x, y, paso, '#6a3a1a', off)
        if cara != 'S':                                               # melena por detrás
            self.O(x - 8, b - 16, x + 8, b + 3, pelo, pelo_o, 1, off=off)
        self.P([x - 9, b + 7, x - 6, b - 1, x + 6, b - 1, x + 9, b + 7], tun, tun_o, 1, off=off)
        self.O(x - 6, b - 5, x + 6, b + 3, tun, tun_o, 1, off=off)
        self.R(x - 6, b - 1, x + 6, b + 1, acc, off=off)
        self.O(x - 10, b - 6, x - 4, b - 1, acc, tun_o, 1, off=off)                # hombreras
        self.O(x + 4, b - 6, x + 10, b - 1, acc, tun_o, 1, off=off)
        self.O(x - 6, b - 15, x + 6, b - 3, '#f2c9a0', '#8a5a30', 1, off=off)
        if cara == 'N':
            self.O(x - 7, b - 16, x + 7, b - 4, pelo, pelo_o, 1, off=off)
            self.L([x, b - 4, x + 1, b + 5], pelo, 3, off=off)                      # trenza
            self.O(x - 2, b + 4, x + 3, b + 8, acc, off=off)
        else:
            self.P([x - 7, b - 9, x - 6, b - 16, x + 6, b - 16, x + 7, b - 9, x + 3, b - 13,
                    x - 1, b - 11, x - 4, b - 13], pelo, pelo_o, 1, off=off)       # flequillo
            if cara == 'S':
                self.R(x - 8, b - 12, x - 5, b - 1, pelo, off=off)
                self.R(x + 5, b - 12, x + 8, b - 1, pelo, off=off)
            else:
                d = -1 if cara == 'E' else 1                                    # coleta
                ola = math.sin(self.frame * 0.2) * 1.5
                self.P([x + d * 5, b - 14, x + d * 14, b - 10 + ola, x + d * 12, b - 1 + ola,
                        x + d * 5, b - 8], pelo, pelo_o, 1, off=off)
            self.ojos(x, b - 9, cara, off)
            if cara == 'S':
                self.L([x - 5, b - 11, x - 3, b - 12], '#222', 1, off=off)          # pestañas
                self.L([x + 3, b - 12, x + 5, b - 11], '#222', 1, off=off)
                self.L([x - 1, b - 5, x + 1, b - 5], '#c0404a', 1, off=off)
        self.L([x - 6, b - 13, x + 6, b - 13], acc, 2, off=off)                     # diadema
        if sk.get('alas'):                                         # alitas de la valquiria
            self.P([x - 6, b - 14, x - 13, b - 20, x - 10, b - 12], '#ffffff', '#a0a8b8', 1, off=off)
            self.P([x + 6, b - 14, x + 13, b - 20, x + 10, b - 12], '#ffffff', '#a0a8b8', 1, off=off)

    def cuerpo_anciano(self, x, y, cara, bob, paso, sk, off, andando, anim):
        tun, tun_o, som, som_o = sk['cols']
        b = y + bob
        if cara != 'N':                                                 # bastón
            self.L([x + 11, b - 8, x + 11, y + 11], '#8a5a2a', 2, off=off)
            self.O(x + 8, b - 12, x + 14, b - 6, '#7fe7ff', '#2a6a80', 1, off=off)
        self.P([x - 10, y + 11, x - 7, b - 5, x + 7, b - 5, x + 10, y + 11], tun, tun_o, 2, off=off)
        self.L([x - 9, y + 9, x + 9, y + 9], som, 2, off=off)
        self.O(x - 12, b, x - 6, b + 6, '#f2c9a0', off=off)
        self.O(x + 6, b, x + 12, b + 6, '#f2c9a0', off=off)
        self.R(x - 7, b + 1, x + 7, b + 3, som, off=off)
        self.O(x - 6, b - 14, x + 6, b - 2, '#f2c9a0', '#8a5a30', 1, off=off)
        if cara == 'N':
            self.O(x - 6, b - 11, x + 6, b - 2, '#e8e8e8', off=off)
        else:
            d = {'E': 2, 'W': -2}.get(cara, 0)
            self.P([x - 6 + d, b - 6, x + 6 + d, b - 6, x + 4 + d, b + 3, x + d, b + 8,
                    x - 4 + d, b + 3], '#f4f4f4', '#b0b0b0', 1, off=off)           # barba
            if cara == 'S':
                self.L([x - 5, b - 10, x - 2, b - 10], '#ffffff', 2, off=off)       # cejas
                self.L([x + 2, b - 10, x + 5, b - 10], '#ffffff', 2, off=off)
                self.L([x - 4, b - 8, x - 2, b - 8], '#222', 1, off=off)            # ojos
                self.L([x + 2, b - 8, x + 4, b - 8], '#222', 1, off=off)
            else:
                self.L([x + d * 1.5 - 1, b - 8, x + d * 1.5 + 1, b - 8], '#222', 1, off=off)
        self.P([x - 10, b - 11, x + 10, b - 11, x + 4, b - 16, x + 1, b - 27, x - 3, b - 16],
               som, som_o, 1, off=off)                                          # sombrero
        self.P([x, b - 17, x + 1.5, b - 14, x - 1.5, b - 14], '#fff2b0', off=off)

    def cuerpo_robot(self, x, y, cara, bob, paso, sk, off, andando, anim):
        met, met_o, luz, luz_o = sk['cols']
        b = y + bob
        parp = (self.frame // 15) % 2
        self.R(x - 6, y + 3, x - 2, y + 10 + paso * 0.5, '#5a606a', met_o, 1, off=off)
        self.R(x + 2, y + 3, x + 6, y + 10 - paso * 0.5, '#5a606a', met_o, 1, off=off)
        self.R(x - 11, b - 4, x - 8, b + 3, met, met_o, 1, off=off)
        self.R(x + 8, b - 4, x + 11, b + 3, met, met_o, 1, off=off)
        self.R(x - 8, b - 5, x + 8, b + 5, met, met_o, 2, off=off)
        self.O(x - 2, b - 2, x + 2, b + 2, luz if parp else luz_o, off=off)
        self.L([x - 6, b + 3, x - 3, b + 3], met_o, 1, off=off)
        self.R(x - 2, b - 7, x + 2, b - 5, '#5a606a', off=off)
        self.R(x - 7, b - 17, x + 7, b - 6, met, met_o, 2, off=off)
        if cara == 'S':
            self.R(x - 5, b - 14, x + 5, b - 10, '#101418', off=off)
            px = x - 4 + (self.frame // 4) % 9
            self.O(px - 1.5, b - 13.5, px + 1.5, b - 10.5, luz, off=off)
        elif cara in 'EW':
            d = 1 if cara == 'E' else -1
            self.R(x + min(d * 6, -d), b - 14, x + max(d * 6, -d), b - 10, '#101418', off=off)
            self.O(x + d * 4 - 1.5, b - 13.5, x + d * 4 + 1.5, b - 10.5, luz, off=off)
        else:
            self.O(x - 4, b - 13, x - 2, b - 11, met_o, off=off)
            self.O(x + 2, b - 13, x + 4, b - 11, met_o, off=off)
        self.L([x, b - 17, x, b - 22], met_o, 1, off=off)
        self.O(x - 2, b - 25, x + 2, b - 21, luz if not parp else luz_o, off=off)
        self.O(x - 9, b - 13, x - 7, b - 10, met_o, off=off)
        self.O(x + 7, b - 13, x + 9, b - 10, met_o, off=off)

    def cuerpo_babosa(self, x, y, cara, bob, paso, sk, off, andando, anim):
        col, col_o, cor, cor_o = sk['cols']
        sq = math.sin(anim * 0.35) * 2.5 if andando else math.sin(self.frame * 0.08)
        self.O(x - 11 - sq, y - 12 + sq, x + 11 + sq, y + 9, col, col_o, 2, off=off)
        self.O(x - 7, y - 9 + sq, x - 2, y - 5 + sq, '#ffffff', off=off, stipple='gray50')
        d = {'E': 3, 'W': -3}.get(cara, 0)
        if cara != 'N':
            self.O(x - 6 + d, y - 6 + sq, x - 1 + d, y - 1 + sq, 'white', '#222', off=off)
            self.O(x + 1 + d, y - 6 + sq, x + 6 + d, y - 1 + sq, 'white', '#222', off=off)
            self.O(x - 4 + d, y - 4 + sq, x - 2 + d, y - 2 + sq, '#222', off=off)
            self.O(x + 3 + d, y - 4 + sq, x + 5 + d, y - 2 + sq, '#222', off=off)
            if cara == 'S':
                self.L([x - 2, y + 2, x, y + 3, x + 2, y + 2], col_o, 1, off=off)
        if sk.get('corona'):
            c = y - 12 + sq
            self.P([x - 7, c, x - 7, c - 6, x - 4, c - 3, x, c - 8, x + 4, c - 3, x + 7, c - 6,
                    x + 7, c], cor, cor_o, 1, off=off)
            self.O(x - 1.5, c - 3, x + 1.5, c, '#e5313f', off=off)

    def cuerpo_caballero(self, x, y, cara, bob, paso, sk, off, andando, anim):
        arm, arm_o, pen, pen_o = sk['cols']
        b = y + bob
        rey = sk.get('corona')
        self.botas(x, y, paso, '#3a3a44', off)
        if rey:                                                       # capa del Rey Ceniza
            self.P([x - 8, b - 4, x + 8, b - 4, x + 12, y + 11, x - 12, y + 11], '#2a0e0e',
                   '#05040a', 1, off=off)
        self.O(x - 8, b - 5, x + 8, b + 8, arm, arm_o, 2, off=off)
        self.L([x, b - 4, x, b + 7], arm_o, 1, off=off)
        self.R(x - 8, b + 2, x + 8, b + 4, pen_o, off=off)
        self.O(x - 11, b - 6, x - 5, b, arm, arm_o, 1, off=off)
        self.O(x + 5, b - 6, x + 11, b, arm, arm_o, 1, off=off)
        self.O(x - 7, b - 17, x + 7, b - 2, arm, arm_o, 2, off=off)
        ojo = pen if rey else '#05040a'
        if cara == 'S':
            self.R(x - 5, b - 11, x + 5, b - 8, '#05040a', off=off)
            if rey:
                self.O(x - 4, b - 11, x - 1, b - 8, ojo, off=off)
                self.O(x + 1, b - 11, x + 4, b - 8, ojo, off=off)
        elif cara in 'EW':
            d = 1 if cara == 'E' else -1
            self.R(x + min(0, d * 6), b - 11, x + max(0, d * 6), b - 8, '#05040a', off=off)
            if rey:
                self.O(x + d * 3 - 1.5, b - 11, x + d * 3 + 1.5, b - 8, ojo, off=off)
        else:
            self.L([x, b - 16, x, b - 3], arm_o, 1, off=off)
        if rey:
            self.P([x - 7, b - 15, x - 6, b - 23, x - 3, b - 18, x, b - 26, x + 3, b - 18,
                    x + 6, b - 23, x + 7, b - 15], '#8a2a1a', pen, 1, off=off)
            for i in range(3):
                a = self.frame * 0.05 + i * 2.1
                self.O(x + math.cos(a) * 13 - 1.5, b - 10 + math.sin(a) * 9 - 1.5,
                       x + math.cos(a) * 13 + 1.5, b - 10 + math.sin(a) * 9 + 1.5, '#8a8a92', off=off)
        else:
            self.P([x - 2, b - 16, x + 2, b - 16, x + 3, b - 24, x - 5, b - 25], pen, pen_o, 1, off=off)

    def cuerpo_arbolito(self, x, y, cara, bob, paso, sk, off, andando, anim):
        tr, tr_o, hoja, hoja_o = sk['cols']
        b = y + bob
        self.L([x - 4, y + 3, x - 6, y + 10 + paso * 0.5], tr_o, 3, off=off)
        self.L([x + 4, y + 3, x + 6, y + 10 - paso * 0.5], tr_o, 3, off=off)
        self.R(x - 7, b - 12, x + 7, b + 6, tr, tr_o, 2, off=off)
        self.L([x - 3, b - 10, x - 2, b + 4], tr_o, 1, off=off)
        self.L([x + 3, b - 6, x + 4, b + 5], tr_o, 1, off=off)
        sw = math.sin(self.frame * 0.1) * 2
        self.L([x - 7, b - 3, x - 13, b - 8 + sw, x - 15, b - 5 + sw], tr, 2, off=off)
        self.L([x + 7, b - 3, x + 13, b - 8 - sw, x + 15, b - 5 - sw], tr, 2, off=off)
        for dx, dy, r in ((-7, -14, 7), (7, -14, 7), (0, -19, 8), (-3, -12, 5), (4, -12, 5)):
            self.O(x + dx - r, b + dy - r, x + dx + r, b + dy + r, hoja, hoja_o, 1, off=off)
        if cara != 'N':
            self.ojos(x, b - 6, cara, off, '#ffd45a', 1.5)
            if cara == 'S':
                self.O(x - 2, b - 2, x + 2, b + 1, '#120804', off=off)

    def cuerpo_espectro(self, x, y, cara, bob, paso, sk, off, andando, anim):
        col, col_o, brillo, _ = sk['cols']
        b = y + bob
        self.O(x - 13, b - 21, x + 13, b + 11, brillo, '', off=off, stipple='gray12')
        k = (self.frame // 8) % 2 * 1.5
        self.P([x - 9, b - 9, x + 9, b - 9, x + 9, b + 8, x + 6, b + 4 + k, x + 3, b + 9,
                x, b + 4 + k, x - 3, b + 9, x - 6, b + 4 + k, x - 9, b + 8], col, col_o, 1, off=off)
        self.O(x - 9, b - 19, x + 9, b - 1, col, col_o, 1, off=off)
        self.R(x - 8, b - 10, x + 8, b - 6, col, off=off)
        self.P([x - 9, b - 4, x - 14, b + 1, x - 9, b + 2], col, col_o, 1, off=off)
        self.P([x + 9, b - 4, x + 14, b + 1, x + 9, b + 2], col, col_o, 1, off=off)
        if cara != 'N':
            d = {'E': 3, 'W': -3}.get(cara, 0)
            if cara == 'S':
                self.O(x - 5, b - 13, x - 2, b - 8, '#1a1030', off=off)
                self.O(x + 2, b - 13, x + 5, b - 8, '#1a1030', off=off)
            else:
                self.O(x + d - 1.5, b - 13, x + d + 1.5, b - 8, '#1a1030', off=off)
            self.O(x - 1.5 + d, b - 6, x + 1.5 + d, b - 3, '#1a1030', off=off)

    def cuerpo_gato(self, x, y, cara, bob, paso, sk, off, andando, anim):
        tun, tun_o, pel, pel_o = sk['cols']
        b = y + bob
        ola = math.sin(self.frame * 0.12) * 2
        if cara in 'SN':
            self.L([x + 6, y + 5, x + 12, y + 2, x + 13 + ola, y - 6], pel, 3, off=off, smooth=True)
        else:
            d = -1 if cara == 'E' else 1
            self.L([x + d * 6, y + 5, x + d * 12, y + 1, x + d * (12 + ola), y - 6], pel, 3,
                   off=off, smooth=True)
        self.botas(x, y, paso, '#4a3a2a', off)
        self.O(x - 8, b - 5, x + 8, b + 8, tun, tun_o, 2, off=off)
        self.R(x - 8, b + 2, x + 8, b + 4, '#7a4a1e', off=off)
        if cara != 'N':                                                  # farolillo
            lx = x + (9 if cara != 'W' else -13)
            self.R(lx, b, lx + 5, b + 6, '#ffd070' if (self.frame // 9) % 4 else '#ffb347',
                   '#3a3a44', 1, off=off)
        self.P([x - 8, b - 10, x - 7, b - 21, x - 2, b - 15], pel, pel_o, 1, off=off)
        self.P([x + 8, b - 10, x + 7, b - 21, x + 2, b - 15], pel, pel_o, 1, off=off)
        self.P([x - 6, b - 13, x - 6, b - 18, x - 3, b - 15], '#ffb0c0', off=off)
        self.P([x + 6, b - 13, x + 6, b - 18, x + 3, b - 15], '#ffb0c0', off=off)
        self.O(x - 8, b - 16, x + 8, b - 2, pel, pel_o, 1, off=off)
        if cara == 'N':
            self.L([x - 3, b - 14, x - 3, b - 10], pel_o, 1, off=off)
            self.L([x + 3, b - 14, x + 3, b - 10], pel_o, 1, off=off)
            return
        d = {'E': 2, 'W': -2}.get(cara, 0)
        self.O(x - 4 + d, b - 8, x + 4 + d, b - 3, '#fff2e0', off=off)
        self.P([x - 1.5 + d, b - 8, x + 1.5 + d, b - 8, x + d, b - 6], '#ff8aa0', off=off)
        if cara == 'S':
            for ex in (-4, 3):
                self.O(x + ex - 1.5, b - 12, x + ex + 1.5, b - 8, '#3a9a3a', off=off)
                self.L([x + ex, b - 12, x + ex, b - 8], '#111', 1, off=off)
        else:
            self.O(x + d * 2 - 1.5, b - 12, x + d * 2 + 1.5, b - 8, '#3a9a3a', off=off)
        for wy in (-6, -4):
            self.L([x - 4 + d, b + wy, x - 10 + d, b + wy - 1], '#ffffff', 1, off=off)
            self.L([x + 4 + d, b + wy, x + 10 + d, b + wy - 1], '#ffffff', 1, off=off)

    def accesorio(self, ac, forma, x, yb, cara, off, capa):
        """Dibuja el accesorio. 'capa' es 'detras' (antes del cuerpo) o 'delante' (después)."""
        f = ac.get('forma', 'ninguno')
        if f == 'ninguno':
            return
        col = ac.get('col', '#ffffff')
        top = yb + self.TOPE.get(forma, -17)
        ey = yb + self.OJOS.get(forma, -9)
        detras = capa == 'detras'
        if f == 'capa':
            if detras == (cara != 'N'):
                fl = math.sin(self.frame * 0.15) * 2
                self.P([x - 7, yb - 5, x + 7, yb - 5, x + 12 + fl, yb + 12, x - 12 - fl, yb + 12],
                       col, '#2a6a8a', 1, off=off)
                for i in range(4):
                    self.O(x - 6 + i * 4, yb + 3 + (i % 2) * 4, x - 5 + i * 4, yb + 4 + (i % 2) * 4,
                           '#ffffff', off=off)
        elif f == 'alas':
            if detras == (cara != 'N'):
                fl = math.sin(self.frame * 0.2) * 3
                for d in (-1, 1):
                    self.P([x + d * 5, yb - 4, x + d * 19, yb - 15 - fl, x + d * 23, yb - 7 - fl,
                            x + d * 17, yb + 1, x + d * 6, yb + 2], col, '#c9a020', 1, off=off)
                    self.L([x + d * 8, yb - 3, x + d * 18, yb - 11 - fl], '#ffffff', 1, off=off)
        elif f == 'bufanda':
            if detras and cara in 'EW':
                d = -1 if cara == 'E' else 1
                ola = math.sin(self.frame * 0.3) * 2
                self.P([x + d * 5, yb - 4, x + d * 15, yb - 3 + ola, x + d * 14, yb + 1 + ola,
                        x + d * 5, yb - 1], col, '#6a1010', 1, off=off)
            elif not detras:
                self.R(x - 7, yb - 4, x + 7, yb - 1, col, '#6a1010', 1, off=off)
                if cara in 'SN':
                    self.R(x + 2, yb - 2, x + 5, yb + 5, col, '#6a1010', 1, off=off)
        elif detras:
            return
        elif f == 'gafas' and cara != 'N':
            lentes = {'S': ((-6, -1), (1, 6)), 'E': ((1, 7),), 'W': ((-7, -1),)}[cara]
            for a, b in lentes:
                self.R(x + a, ey - 2, x + b, ey + 2, col, '#c9a020', 1, off=off)
                self.R(x + a + 1, ey - 1, x + a + 2, ey, '#ffffff', off=off)
            if cara == 'S':
                self.L([x - 1, ey - 1, x + 1, ey - 1], '#c9a020', 1, off=off)
        elif f == 'flor':
            fx_, fy_ = x + 5, top + 5
            for i in range(5):
                a = i * 1.2566
                self.O(fx_ + math.cos(a) * 3 - 2, fy_ + math.sin(a) * 3 - 2,
                       fx_ + math.cos(a) * 3 + 2, fy_ + math.sin(a) * 3 + 2, col, off=off)
            self.O(fx_ - 1.5, fy_ - 1.5, fx_ + 1.5, fy_ + 1.5, '#ffd54a', off=off)
        elif f == 'cuernos':
            bb = top + 5
            for d in (-1, 1):
                self.P([x + d * 4, bb, x + d * 9, bb - 4, x + d * 11, bb - 11, x + d * 7, bb - 6,
                        x + d * 3, bb - 3], col, '#000000', 1, off=off)
                self.O(x + d * 11 - 1.5, bb - 12, x + d * 11 + 1.5, bb - 9, '#ff8a2a', off=off)
        elif f == 'corona':
            bb = top + 1
            self.P([x - 7, bb, x - 7, bb - 6, x - 4, bb - 3, x, bb - 8, x + 4, bb - 3, x + 7, bb - 6,
                    x + 7, bb], col, '#8a6a10', 1, off=off)
            self.O(x - 1.5, bb - 4, x + 1.5, bb - 1, '#e5313f', off=off)
        elif f == 'aureola':
            hy = top - 5 + math.sin(self.frame * 0.1)
            self.O(x - 10, hy - 4, x + 10, hy + 4, col, '', off=off, stipple='gray25')
            self.O(x - 8, hy - 2, x + 8, hy + 2, '', col, 2, off=off)

    # ---- armas con forma ----
    def dibujar_hoja(self, x, y, fx, fy, L, sk, off=HUD_H):
        """Dibuja la espada desde (x, y) hacia (fx, fy) con la forma de su skin.
        Devuelve la posición de la punta (para el destello)."""
        def p(*pares):
            res = []
            for a, c in pares:
                res += [x + fx * a - fy * c, y + fy * a + fx * c]
            return res
        f = sk.get('forma', 'recta')
        a0 = 9
        hoja, borde, guarda = sk['hoja'], sk['borde'], sk['guarda']
        if f == 'ancha':
            self.P(p((a0, 5), (a0 + L + 2, 5), (a0 + L + 9, 0), (a0 + L + 2, -5), (a0, -5)),
                   hoja, borde, 1, off=off)
            self.L(p((a0 + 2, 0), (a0 + L, 0)), borde, 1, off=off)
            self.L(p((a0, -8), (a0, 8)), guarda, 4, off=off)
            return p((a0 + L + 9, 0))
        if f == 'zigzag':
            self.P(p((a0, 2), (a0 + L * 0.3, 4.5), (a0 + L * 0.45, -0.5), (a0 + L * 0.7, 4),
                     (a0 + L + 5, 0), (a0 + L * 0.62, -3.5), (a0 + L * 0.38, 1), (a0 + L * 0.2, -4),
                     (a0, -2)), hoja, borde, 1, off=off)
        elif f == 'curva':
            self.P(p((a0, 3), (a0 + L * 0.5, 4.5), (a0 + L * 0.9, 3), (a0 + L + 4, -2),
                     (a0 + L * 0.8, -1.5), (a0 + L * 0.4, -2), (a0, -2.5)), hoja, borde, 1, off=off)
            self.L(p((a0 + 2, 0.5), (a0 + L * 0.8, 1)), '#ffd54a', 1, off=off)
        elif f == 'cristal':
            self.P(p((a0, 2), (a0 + L * 0.35, 5), (a0 + L + 6, 0), (a0 + L * 0.35, -5), (a0, -2)),
                   hoja, borde, 1, off=off)
            self.L(p((a0, 0), (a0 + L + 4, 0)), '#ffffff', 1, off=off)
            self.L(p((a0 + L * 0.35, 5), (a0 + L * 0.6, 0)), '#ffffff', 1, off=off)
        elif f == 'rama':
            self.L(p((a0 - 2, 0), (a0 + L, 0)), hoja, 4, off=off)
            self.L(p((a0 + L * 0.5, 0), (a0 + L * 0.65, 5)), hoja, 2, off=off)
            for a, c, r in ((a0 + L * 0.68, 6, 3), (a0 + L + 2, 0, 3.5), (a0 + L * 0.3, -4, 3)):
                cx, cy = p((a, c))
                self.O(cx - r, cy - r, cx + r, cy + r, guarda, '#174a1c', 1, off=off)
            return p((a0 + L + 3, 0))
        elif f == 'llave':
            self.P(p((a0, 1.5), (a0 + L, 1.5), (a0 + L, -1.5), (a0, -1.5)), hoja, borde, 1, off=off)
            self.P(p((a0 + L - 9, 1.5), (a0 + L - 9, 6), (a0 + L - 6, 6), (a0 + L - 6, 1.5)),
                   hoja, borde, 1, off=off)
            self.P(p((a0 + L - 4, 1.5), (a0 + L - 4, 7), (a0 + L, 7), (a0 + L, 1.5)),
                   hoja, borde, 1, off=off)
            cx, cy = p((a0 - 1, 0))
            self.O(cx - 5, cy - 5, cx + 5, cy + 5, '', hoja, 3, off=off)
            return p((a0 + L, 0))
        elif f == 'pez':
            pts = []
            for i in range(12):
                t = i * math.pi / 6
                pts.append((a0 + L / 2 + math.cos(t) * (L / 2 + 1), math.sin(t) * 5))
            self.P(p((a0 + 1, 0), (a0 - 6, 6), (a0 - 6, -6)), guarda, borde, 1, off=off)
            self.P(p(*pts), hoja, borde, 1, off=off)
            self.P(p((a0 + L * 0.4, -4), (a0 + L * 0.55, -9), (a0 + L * 0.65, -4)), guarda, off=off)
            self.L(p((a0 + L + 1, 0), (a0 + L + 10, 0)), borde, 2, off=off)
            cx, cy = p((a0 + L - 4, -1.5))
            self.O(cx - 1.5, cy - 1.5, cx + 1.5, cy + 1.5, '#111', off=off)
            return p((a0 + L + 10, 0))
        elif f == 'laser':
            self.L(p((a0 - 4, 0), (a0 + 1, 0)), guarda, 5, off=off)
            self.L(p((a0 + 1, 0), (a0 + L + 3, 0)), hoja, 7, off=off, stipple='gray50')
            self.L(p((a0 + 1, 0), (a0 + L + 3, 0)), '#ffffff', 2, off=off)
            return p((a0 + L + 3, 0))
        else:                                    # recta (y base de 'llama')
            self.P(p((a0, 2.5), (a0 + L, 2.5), (a0 + L + 4, 0), (a0 + L, -2.5), (a0, -2.5)),
                   hoja, borde, 1, off=off)
            if f == 'llama':
                for i in range(3):
                    a = a0 + 3 + i * L / 3
                    k = (self.frame // 3 + i) % 3
                    self.P(p((a, 2.5), (a + 3, 6 + k), (a + 6, 2.5)), '#ff7a2c', off=off)
                    self.P(p((a, -2.5), (a + 3, -6 - k), (a + 6, -2.5)), '#ffd54a', off=off)
        self.L(p((a0, -5), (a0, 5)), guarda, 3, off=off)
        return p((a0 + L + 4, 0))

    def dibujar_flecha(self, x, y, fx, fy, sk, off=HUD_H, k=1.0):
        def p(*pares):
            res = []
            for a, c in pares:
                res += [x + (fx * a - fy * c) * k, y + (fy * a + fx * c) * k]
            return res
        f = sk.get('forma', 'normal')
        if f == 'estrella':
            rot = self.frame * 0.3
            pts = []
            for i in range(10):
                r = 7 if i % 2 == 0 else 3
                a = rot + i * math.pi / 5
                pts += [x + math.cos(a) * r * k, y + math.sin(a) * r * k]
            for i in range(3):
                cx, cy = p((-8 - i * 5, 0))
                rr = (2.5 - i * 0.6) * k
                self.O(cx - rr, cy - rr, cx + rr, cy + rr, sk['asta'], off=off)
            self.P(pts, sk['asta'], sk['punta'], 1, off=off)
            return
        if f == 'cristal':
            self.P(p((10, 0), (0, 4), (-12, 0), (0, -4)), sk['asta'], sk['punta'], 1, off=off)
            self.L(p((-10, 0), (8, 0)), '#ffffff', 1, off=off)
            return
        if f == 'pluma':
            for i in range(3):
                cx, cy = p((-13 - i * 5, math.sin(self.frame * 0.5 + i) * 2))
                rr = (3.5 - i * 0.8) * k
                self.O(cx - rr, cy - rr, cx + rr, cy + rr, ('#ffe94a', '#ff8a2a', '#c84a10')[i], off=off)
        self.L(p((-10, 0), (6, 0)), sk['asta'], 2, off=off)
        self.P(p((10, 0), (3, 4), (3, -4)), sk['punta'], off=off)
        if f == 'normal':
            self.P(p((-10, 0), (-14, 3), (-7, 0)), '#d9d0b0', off=off)
            self.P(p((-10, 0), (-14, -3), (-7, 0)), '#d9d0b0', off=off)

    def dibujar_jugador(self, j):
        x, y = j.x, j.y
        if not j.vivo:                                     # lápida del jugador caído
            self.O(x - 9, y + 6, x + 9, y + 11, '#111', stipple='gray50')
            self.R(x - 8, y - 8, x + 8, y + 8, '#8d8d94', '#3a3a42', 2)
            self.L([x, y - 5, x, y + 4], '#3a3a42', 2)
            self.L([x - 3, y - 2, x + 3, y - 2], '#3a3a42', 2)
            self.TX(x, y - 16, 'J%d' % (j.idx + 1), '#ddd', 7)
            return
        if self.estado == 'muerte' and self.t_muerte > 20:
            return
        if j.inv > 0 and (self.frame // 3) % 2 == 0:
            self.dibujar_espada(j)
            return
        self.figura_heroe(x, y, j.cara, j.moviendo, HUD_H, j.anim, self.skin_de(j, 'heroe'),
                          self.skin_de(j, 'accesorio'))
        self.dibujar_espada(j)
        if len(self.jugs) == 2:
            self.TX(x, y - 26, 'J%d' % (j.idx + 1), '#9fd0ff' if j.idx == 0 else '#ffd070', 7)

    def dibujar_espada(self, j):
        if j.espada_t <= 0:
            return
        fx, fy = VEC[j.cara]
        largo = 26 if j.espada_t > 2 else 16
        sk = SKINS['espada'][self.skin_de(j, 'espada')]
        tx, ty = self.dibujar_hoja(j.x, j.y - 2, fx, fy, largo, sk)
        # Destello pequeño solo en la punta de la espada
        if j.espada_t <= 8:
            ang = {'E': 0, 'N': 90, 'W': 180, 'S': 270}[j.cara]
            r = 7 + (8 - j.espada_t)
            self.cv.create_arc(tx - r, ty - r + HUD_H, tx + r, ty + r + HUD_H,
                               start=ang - 50, extent=100, style='arc', outline=sk['destello'],
                               width=round(2 * ZOOM), tags='din')

    def dibujar_npc(self, n):
        x, y = n.x, n.y
        if n.tipo == 'mercader':
            self.O(x - 15, y + 13, x + 15, y + 20, '#111', stipple='gray50')
            self.O(x - 17, y - 14, x + 4, y + 8, '#8a5a2e', '#4a2c12', 2)           # mochila
            self.P([x - 12, y + 14, x - 9, y - 6, x + 9, y - 6, x + 12, y + 14], '#7a3f9d',
                   '#3b1b4f', 2)                                                       # capa
            self.O(x - 9, y - 18, x + 9, y - 2, '#7a3f9d', '#3b1b4f', 2)               # capucha
            self.O(x - 6, y - 14, x + 6, y - 4, '#1a1020')
            self.O(x - 4, y - 11, x - 1, y - 8, '#ffd45a')
            self.O(x + 1, y - 11, x + 4, y - 8, '#ffd45a')
            self.R(x - 18, y + 8, x + 18, y + 18, '#8d5a2b', '#4a2c12', 2)             # mostrador
            self.O(x - 12, y + 8, x - 6, y + 14, '#222')
            self.R(x - 2, y + 9, x + 3, y + 15, '#d9d0b0')
            self.O(x + 8, y + 8, x + 13, y + 13, '#e5313f')
        elif n.tipo == 'piedra':   # piedra de Luma
            self.O(x - 13, y + 11, x + 13, y + 17, '#111', stipple='gray50')
            self.P([x - 12, y + 14, x - 14, y - 6, x - 6, y - 15, x + 6, y - 15, x + 14, y - 6,
                    x + 12, y + 14], '#7d8794', '#3a4350', 2)
            glow = ('#a9e8ff', '#6fd0ff')[(self.frame // 25) % 2]
            self.L([x, y - 9, x, y + 8], glow, 2)
            self.L([x - 5, y - 2, x + 5, y - 2], glow, 2)
            self.O(x - 4, y - 12, x + 4, y - 6, '', glow, 1)
        elif n.tipo == 'farol':
            luz = '#ffd070' if (self.frame // 9 + int(x)) % 5 else '#ffb347'
            self.O(x - 12, y - 22, x + 12, y + 2, '#fff2b0', '', stipple='gray12')
            self.R(x - 2, y - 6, x + 2, y + 14, '#3a3a44', '#15151c')
            self.R(x - 6, y + 12, x + 6, y + 15, '#3a3a44')
            self.P([x - 6, y - 6, x - 4, y - 16, x + 4, y - 16, x + 6, y - 6], luz, '#3a3a44', 2)
            self.P([x - 6, y - 16, x, y - 20, x + 6, y - 16], '#3a3a44')
        elif n.tipo in ('luma', 'luma_sub'):
            self.figura_heroe(x, y, 'S', False, HUD_H, 0, 'luma')
            self.O(x - 14, y - 26, x + 14, y + 10, '#fff2b0', '', stipple='gray12')
        elif n.tipo == 'carpa':
            self.O(x - 16, y + 9, x + 16, y + 15, '#111', stipple='gray50')
            self.P([x - 16, y + 12, x, y - 14, x + 16, y + 12], '#8a6a3a', '#3a2a10', 2)
            self.P([x - 5, y + 12, x, y - 2, x + 5, y + 12], '#2a1a0a')
            self.L([x, y - 14, x, y - 20], '#5a4a2a', 2)
            self.P([x, y - 20, x + 8, y - 18, x, y - 16], '#c43a3a')
        elif n.tipo == 'hoguera':
            luz = ('#ff8a2a', '#ffb347', '#ffd54a')[(self.frame // 5) % 3]
            self.O(x - 16, y - 16, x + 16, y + 12, '#ffb347', '', stipple='gray12')
            self.L([x - 9, y + 6, x + 9, y + 2], '#6a4a2a', 3)
            self.L([x - 9, y + 2, x + 9, y + 6], '#6a4a2a', 3)
            self.P([x - 7, y + 4, x - 3, y - 6, x, y, x + 2, y - 11, x + 5, y - 3, x + 7, y + 4], luz)
        elif n.tipo == 'bruno':                       # viejo capitán de la guardia
            self.O(x - 12, y + 12, x + 12, y + 17, '#111', stipple='gray50')
            self.P([x - 12, y + 14, x - 10, y - 2, x + 10, y - 2, x + 12, y + 14], '#8a8a98', '#3a3a44', 2)
            self.R(x - 10, y + 3, x + 10, y + 6, '#5a3a1a')
            self.O(x - 14, y - 5, x - 6, y + 2, '#a8a8b4', '#3a3a44', 1)
            self.O(x + 6, y - 5, x + 14, y + 2, '#a8a8b4', '#3a3a44', 1)
            self.O(x - 7, y - 16, x + 7, y - 2, '#e0b090', '#8a5a30', 1)
            self.P([x - 6, y - 7, x + 6, y - 7, x + 4, y + 2, x, y + 4, x - 4, y + 2], '#d8d8d8', '#9a9a9a')
            self.O(x - 4, y - 12, x - 2, y - 10, '#222')
            self.O(x + 2, y - 12, x + 4, y - 10, '#222')
            self.L([x + 2, y - 14, x + 5, y - 9], '#8a4a2a', 1)
            self.L([x + 14, y + 12, x + 14, y - 16], '#8a8a92', 2)
            self.P([x + 11, y - 16, x + 14, y - 24, x + 17, y - 16], '#c8c8d0', '#555', 1)
        elif n.tipo == 'mapi':                        # cartógrafa
            self.O(x - 11, y + 12, x + 11, y + 17, '#111', stipple='gray50')
            self.P([x - 11, y + 14, x - 9, y - 3, x + 9, y - 3, x + 11, y + 14], '#3a7a4a', '#163a20', 2)
            self.O(x - 7, y - 16, x + 7, y - 2, '#f2c9a0', '#8a5a30', 1)
            self.O(x - 8, y - 18, x + 8, y - 9, '#c8562a')
            self.R(x - 9, y - 12, x - 6, y - 2, '#c8562a')
            self.R(x + 6, y - 12, x + 9, y - 2, '#c8562a')
            self.O(x - 6, y - 11, x - 1, y - 6, '', '#3a3a44', 1)
            self.O(x + 1, y - 11, x + 6, y - 6, '', '#3a3a44', 1)
            self.R(x - 16, y + 1, x - 4, y + 9, '#f4f0d0', '#8a7a50', 1)
            self.L([x - 14, y + 4, x - 8, y + 6, x - 6, y + 3], '#c43a3a', 1)
            self.L([x + 10, y - 2, x + 15, y + 8], '#6a3a1a', 2)
        elif n.tipo == 'diana':
            self.O(x - 10, y + 7, x + 10, y + 12, '#111', stipple='gray50')
            self.L([x, y + 2, x, y + 10], '#6a4a2a', 3)
            for rr, col in ((10, '#e5313f'), (7, '#ffffff'), (4, '#e5313f')):
                self.O(x - rr, y - 6 - rr, x + rr, y - 6 + rr, col, '#5a1010' if rr == 10 else '', 1)
        elif n.tipo == 'cofre':
            abierto = self.tiene_espada
            self.O(x - 15, y + 7, x + 15, y + 13, '#111', stipple='gray50')
            self.R(x - 14, y - 4, x + 14, y + 10, '#8a5a2a', '#3a2010', 2)
            self.R(x - 14, y + 1, x + 14, y + 4, '#d9b24a')
            if abierto:
                self.R(x - 14, y - 16, x + 14, y - 6, '#7a4a20', '#3a2010', 2)
                self.R(x - 11, y - 5, x + 11, y - 1, '#1a0e06')
            else:
                self.R(x - 14, y - 12, x + 14, y - 3, '#9a6a32', '#3a2010', 2)
                self.R(x - 3, y - 4, x + 3, y + 3, '#f1c93b', '#6b5200', 1)
                if (self.frame // 20) % 2:
                    self.P([x, y - 22, x + 2, y - 17, x, y - 14, x - 2, y - 17], '#fff2b0')
        elif n.tipo == 'cama':
            self.R(x - 12, y - 14, x + 12, y + 14, '#6a4a2a', '#2a1a0a', 2)
            self.R(x - 10, y - 4, x + 10, y + 12, '#3b82c4', '#1c3f66', 1)
            self.R(x - 9, y - 12, x + 9, y - 5, '#f4f0e0', '#9a8a70', 1)
            self.L([x - 10, y + 3, x + 10, y + 3], '#1c3f66', 1)
        elif n.tipo == 'mesa':
            self.O(x - 14, y + 6, x + 14, y + 12, '#111', stipple='gray50')
            self.R(x - 14, y - 8, x + 14, y + 4, '#9a6a3a', '#4a2c12', 2)
            self.R(x - 12, y + 4, x - 9, y + 10, '#6a4a2a')
            self.R(x + 9, y + 4, x + 12, y + 10, '#6a4a2a')
            self.O(x - 8, y - 6, x - 2, y, '#f4f0e0', '#9a8a70', 1)
            self.R(x + 3, y - 10, x + 7, y - 3, '#f4f0e0')
            self.O(x + 4, y - 14, x + 6, y - 10, '#ffd54a')
        elif n.tipo == 'chimenea':
            luz = ('#ff8a2a', '#ffb347', '#ffd54a')[(self.frame // 6) % 3]
            self.R(x - 15, y - 14, x + 15, y + 12, '#7a7a84', '#2a2a30', 2)
            self.R(x - 9, y - 4, x + 9, y + 12, '#1a0a04')
            self.P([x - 6, y + 10, x - 3, y + 1, x, y + 7, x + 3, y - 2, x + 6, y + 10], luz)
            self.R(x - 17, y - 16, x + 17, y - 12, '#5a5a64')
        elif n.tipo == 'pilar':
            self.O(x - 12, y + 8, x + 12, y + 14, '#111', stipple='gray50')
            self.R(x - 9, y - 16, x + 9, y + 10, '#b8b0c8', '#4a4458', 2)
            self.R(x - 11, y - 18, x + 11, y - 14, '#d8d0e8', '#4a4458', 1)
            self.R(x - 11, y + 8, x + 11, y + 12, '#d8d0e8', '#4a4458', 1)
            for dx in (-4, 0, 4):
                self.L([x + dx, y - 13, x + dx, y + 7], '#8a84a0', 1)
        elif n.tipo == 'tablilla':
            self.O(x - 12, y + 7, x + 12, y + 12, '#111', stipple='gray50')
            self.P([x - 11, y + 10, x - 11, y - 6, x - 6, y - 12, x + 6, y - 12, x + 11, y - 6,
                    x + 11, y + 10], '#8a84a0', '#3a3650', 2)
            for i in range(3):
                self.L([x - 6, y - 5 + i * 5, x + 6, y - 5 + i * 5], '#3a3650', 1)
        elif n.tipo == 'estatua':
            ok = self.sk in self.est['resueltas'] and n.simbolo == self.est.get('enigma')
            self.O(x - 13, y + 10, x + 13, y + 16, '#111', stipple='gray50')
            self.R(x - 11, y + 4, x + 11, y + 14, '#6a6480', '#2a2638', 2)
            self.P([x - 7, y + 4, x - 5, y - 8, x + 5, y - 8, x + 7, y + 4], '#9a94b0', '#3a3650', 1)
            self.O(x - 6, y - 18, x + 6, y - 6, '#9a94b0', '#3a3650', 1)
            col = '#fff2b0' if ok else '#ffd54a'
            sy = y - 26
            if ok:
                self.O(x - 12, sy - 12, x + 12, sy + 12, '#fff2b0', '', stipple='gray25')
            if n.simbolo == 'sol':
                self.O(x - 5, sy - 5, x + 5, sy + 5, col, '#8a6a10', 1)
                for i in range(8):
                    a = i * math.pi / 4
                    self.L([x + math.cos(a) * 6, sy + math.sin(a) * 6, x + math.cos(a) * 9,
                            sy + math.sin(a) * 9], col, 1)
            elif n.simbolo == 'luna':
                self.O(x - 6, sy - 6, x + 6, sy + 6, '#e6f0ff', '#8a9ab0', 1)
                self.O(x - 2, sy - 7, x + 8, sy + 5, '#2a2638')
            else:
                pts = []
                for i in range(10):
                    rr = 7 if i % 2 == 0 else 3
                    a = -math.pi / 2 + i * math.pi / 5
                    pts += [x + math.cos(a) * rr, sy + math.sin(a) * rr]
                self.P(pts, col, '#8a6a10', 1)
        elif n.tipo == 'orbe':
            col = '#ff5a5a' if self.est['color'] == 0 else '#5aa8ff'
            self.O(x - 11, y + 6, x + 11, y + 12, '#111', stipple='gray50')
            self.R(x - 8, y + 2, x + 8, y + 10, '#6a6480', '#2a2638', 1)
            self.O(x - 13, y - 17, x + 13, y + 7, col, '', stipple='gray25')
            self.O(x - 9, y - 13, x + 9, y + 3, col, '#ffffff', 1)
            self.O(x - 5, y - 10, x - 1, y - 6, '#ffffff')
        elif n.tipo == 'kord':                        # maestro de armas
            self.O(x - 12, y + 12, x + 12, y + 17, '#111', stipple='gray50')
            self.P([x - 12, y + 14, x - 10, y - 3, x + 10, y - 3, x + 12, y + 14], '#8a2a2a', '#3a0a0a', 2)
            self.R(x - 10, y + 2, x + 10, y + 5, '#2a2a30')
            self.O(x - 13, y - 6, x - 6, y + 1, '#b8b8c0', '#4a4a55', 1)
            self.O(x + 6, y - 6, x + 13, y + 1, '#b8b8c0', '#4a4a55', 1)
            self.O(x - 7, y - 16, x + 7, y - 2, '#c8906a', '#6a3a1a', 1)
            self.O(x - 4, y - 11, x - 2, y - 9, '#222')
            self.O(x + 2, y - 11, x + 4, y - 9, '#222')
            self.L([x - 4, y - 5, x + 4, y - 5], '#3a1a0a', 2)
            self.L([x + 3, y - 15, x + 1, y - 9], '#6a3a1a', 1)
            self.R(x - 7, y - 18, x + 7, y - 14, '#2a2a30')
            self.L([x - 15, y + 12, x - 15, y - 14], '#8a5a2a', 2)
            self.P([x - 18, y - 14, x - 15, y - 22, x - 12, y - 14], '#c8c8d0', '#555', 1)
        elif n.tipo == 'fragua':
            luz = ('#ff8a2a', '#ffb347', '#ffd54a')[(self.frame // 6) % 3]
            self.O(x - 15, y + 8, x + 15, y + 15, '#111', stipple='gray50')
            self.R(x - 14, y - 6, x + 14, y + 12, '#5a5a64', '#22222a', 2)
            self.R(x - 8, y - 1, x + 8, y + 9, '#1a0a04')
            self.O(x - 7, y + 1, x + 7, y + 10, luz)
            self.R(x - 4, y - 18, x + 4, y - 6, '#4a4a54', '#22222a', 1)
            for i in range(2):
                hy = y - 22 - ((self.frame // 2 + i * 20) % 40) * 0.4
                self.O(x - 3 + i * 3, hy - 3, x + 3 + i * 3, hy + 3, '#b8b8c0', stipple='gray50')
        elif n.tipo == 'muneco':
            self.O(x - 12, y + 9, x + 12, y + 15, '#9ab8cc', stipple='gray50')
            self.O(x - 11, y - 2, x + 11, y + 13, '#ffffff', '#9ab8cc', 1)
            self.O(x - 8, y - 16, x + 8, y, '#ffffff', '#9ab8cc', 1)
            self.O(x - 4, y - 11, x - 2, y - 9, '#222')
            self.O(x + 2, y - 11, x + 4, y - 9, '#222')
            self.P([x, y - 8, x + 7, y - 6, x, y - 5], '#ff8a2a')
            self.R(x - 9, y - 18, x + 9, y - 15, '#2a2a30')
            self.R(x - 6, y - 26, x + 6, y - 16, '#2a2a30')
            self.L([x - 10, y + 2, x - 17, y - 5], '#6a4a2a', 2)
            self.L([x + 10, y + 2, x + 17, y - 5], '#6a4a2a', 2)
            self.R(x - 9, y - 3, x + 9, y, '#d8404a')
        elif n.tipo == 'rocco':                       # herrero minero
            self.O(x - 12, y + 12, x + 12, y + 17, '#111', stipple='gray50')
            self.P([x - 12, y + 14, x - 10, y - 2, x + 10, y - 2, x + 12, y + 14], '#6a4a2a', '#2a1a0a', 2)
            self.R(x - 7, y, x + 7, y + 12, '#3a3a44')
            self.O(x - 7, y - 16, x + 7, y - 2, '#e0a878', '#8a5a30', 1)
            self.P([x - 7, y - 8, x + 7, y - 8, x + 5, y + 4, x, y + 7, x - 5, y + 4], '#c8562a', '#6a2a10', 1)
            self.O(x - 4, y - 12, x - 2, y - 10, '#222')
            self.O(x + 2, y - 12, x + 4, y - 10, '#222')
            self.P([x - 9, y - 12, x - 7, y - 21, x + 7, y - 21, x + 9, y - 12], '#e8b830', '#7a5a10', 1)
            self.O(x - 3, y - 20, x + 3, y - 14, '#fff2b0', '#7a5a10', 1)
            self.L([x + 12, y + 10, x + 16, y - 8], '#8a5a2a', 3)
            self.P([x + 10, y - 10, x + 22, y - 6, x + 12, y - 4], '#8a8a92', '#333', 1)
        elif n.tipo == 'salvia':                      # alquimista
            self.O(x - 11, y + 12, x + 11, y + 17, '#111', stipple='gray50')
            self.P([x - 11, y + 14, x - 8, y - 2, x + 8, y - 2, x + 11, y + 14], '#6a3a9a', '#2a1440', 2)
            self.L([x - 8, y + 6, x + 8, y + 6], '#e8c13a', 2)
            self.O(x - 7, y - 16, x + 7, y - 2, '#f2c9a0', '#8a5a30', 1)
            self.P([x - 8, y - 14, x - 9, y + 2, x - 5, y - 6], '#3a2a1a')
            self.P([x + 8, y - 14, x + 9, y + 2, x + 5, y - 6], '#3a2a1a')
            self.R(x - 6, y - 11, x - 1, y - 7, '#7fe7ff', '#3a3a44', 1)
            self.R(x + 1, y - 11, x + 6, y - 7, '#7fe7ff', '#3a3a44', 1)
            self.P([x - 9, y - 13, x + 9, y - 13, x + 2, y - 18, x, y - 26, x - 3, y - 18], '#4a2a6a', '#1a0a2a', 1)
            burb = '#7fd35a' if (self.frame // 10) % 2 else '#b8ff9a'
            self.O(x + 9, y, x + 17, y + 9, burb, '#2a4a20', 1)
            self.R(x + 11, y - 4, x + 15, y + 1, '#c8c8d0', '#555', 1)
            hy = y - 4 - (self.frame % 30) * 0.5
            self.O(x + 13, hy - 2, x + 16, hy + 1, '#b8ff9a')
        elif n.tipo == 'nilo':                        # pescador
            self.O(x - 11, y + 12, x + 11, y + 17, '#111', stipple='gray50')
            self.P([x - 11, y + 14, x - 9, y - 3, x + 9, y - 3, x + 11, y + 14], '#3a6a9a', '#1a3450', 2)
            self.R(x - 9, y + 4, x + 9, y + 7, '#e8c13a')
            self.O(x - 7, y - 16, x + 7, y - 2, '#e8b898', '#8a5a30', 1)
            self.O(x - 4, y - 11, x - 2, y - 9, '#222')
            self.O(x + 2, y - 11, x + 4, y - 9, '#222')
            self.O(x - 2, y - 8, x + 2, y - 5, '#e08a7a')
            self.O(x - 8, y - 20, x + 8, y - 10, '#d8404a', '#6a1010', 1)
            self.R(x - 8, y - 13, x + 8, y - 10, '#f4f4f4')
            self.O(x - 3, y - 24, x + 3, y - 18, '#f4f4f4')
            self.L([x + 10, y + 8, x + 22, y - 18], '#8a5a2a', 2)
            self.L([x + 22, y - 18, x + 24, y + 6], '#e8eef5', 1)
            self.O(x + 22, y + 5, x + 27, y + 9, '#7fc8f0', '#2a6a8a', 1)
        elif n.tipo == 'brisa':                       # niña con coletas
            self.O(x - 9, y + 10, x + 9, y + 15, '#111', stipple='gray50')
            self.P([x - 9, y + 12, x - 6, y, x + 6, y, x + 9, y + 12], '#ff8ac0', '#8a2a5a', 2)
            self.R(x - 6, y - 4, x + 6, y, '#7fc8f0', '#2a6a8a', 1)
            self.O(x - 6, y - 15, x + 6, y - 3, '#f2c9a0', '#8a5a30', 1)
            self.O(x - 7, y - 17, x + 7, y - 9, '#a85a2a')
            self.O(x - 13, y - 14, x - 6, y - 6, '#a85a2a')
            self.O(x + 6, y - 14, x + 13, y - 6, '#a85a2a')
            self.O(x - 12, y - 16, x - 9, y - 13, '#ff4a8a')
            self.O(x + 9, y - 16, x + 12, y - 13, '#ff4a8a')
            self.O(x - 4, y - 10, x - 2, y - 8, '#222')
            self.O(x + 2, y - 10, x + 4, y - 8, '#222')
            self.L([x - 1, y - 6, x + 1, y - 6], '#c0404a', 1)
        elif n.tipo == 'mina':
            self.O(x - 11, y + 12, x + 11, y + 17, '#111', stipple='gray50')
            self.P([x - 11, y + 14, x - 7, y - 2, x + 7, y - 2, x + 11, y + 14], '#c9724a', '#6a3418', 2)
            self.P([x - 6, y + 14, x - 5, y + 2, x + 5, y + 2, x + 6, y + 14], '#f4f0e0', '#9a8a70', 1)
            self.O(x - 8, y - 19, x + 8, y - 7, '#6b3f1d')
            self.O(x - 4, y - 25, x + 4, y - 17, '#6b3f1d')
            self.O(x - 7, y - 16, x + 7, y - 2, '#f2c9a0', '#8a5a30', 1)
            self.R(x - 7, y - 4, x + 7, y - 1, '#d8404a')
            self.O(x - 4, y - 10, x - 2, y - 8, '#222')
            self.O(x + 2, y - 10, x + 4, y - 8, '#222')
        elif n.tipo == 'gaspar':
            self.O(x - 11, y + 12, x + 11, y + 17, '#111', stipple='gray50')
            self.P([x - 10, y + 14, x - 8, y - 2, x + 8, y - 2, x + 10, y + 14], '#5a6a50', '#2a3a28', 2)
            self.O(x - 7, y - 16, x + 7, y - 2, '#f2c9a0', '#8a5a30', 1)
            self.P([x - 7, y - 8, x + 7, y - 8, x + 4, y + 3, x, y + 7, x - 4, y + 3], '#e8e8e8', '#a8a8a8')
            self.O(x - 4, y - 12, x - 2, y - 10, '#222')
            self.O(x + 2, y - 12, x + 4, y - 10, '#222')
            self.P([x - 7, y - 14, x - 5, y - 22, x + 5, y - 22, x + 7, y - 14], '#7a5a2a', '#3a2a10')
            self.R(x - 10, y - 15, x + 10, y - 12, '#7a5a2a', '#3a2a10')
            self.L([x + 9, y + 2, x + 15, y + 2], '#3a3a44', 2)
            luz = '#ffd070' if (self.frame // 8) % 4 else '#ffb347'
            self.R(x + 12, y + 3, x + 20, y + 13, luz, '#3a3a44', 2)
        elif n.tipo == 'ovillo':
            self.O(x - 11, y + 12, x + 11, y + 17, '#111', stipple='gray50')
            self.P([x - 10, y + 12, x - 8, y - 2, x + 8, y - 2, x + 10, y + 12], '#d86aa0', '#6e2a4a', 2)
            self.O(x - 7, y - 16, x + 7, y - 2, '#f2c9a0', '#8a5a30', 1)
            self.O(x - 8, y - 20, x + 8, y - 10, '#5a3a8a')
            self.O(x - 4, y - 10, x - 2, y - 8, '#222')
            self.O(x + 2, y - 10, x + 4, y - 8, '#222')
            self.L([x - 8, y - 1, x - 2, y + 10, x + 4, y - 1], '#f0d060', 2)
            self.R(x - 18, y + 10, x + 18, y + 19, '#8d5a2b', '#4a2c12', 2)
            self.R(x - 15, y + 5, x - 7, y + 10, '#4aa8ff', '#1a4a80')
            self.R(x - 4, y + 5, x + 4, y + 10, '#e5313f', '#6a1010')
            self.R(x + 7, y + 5, x + 15, y + 10, '#7fd35a', '#2a6a20')
        elif n.tipo == 'yunque':
            self.O(x - 13, y + 12, x + 13, y + 17, '#111', stipple='gray50')
            self.R(x - 17, y - 2, x - 11, y + 8, '#e0b088', '#8a5a30')
            self.R(x + 11, y - 2, x + 17, y + 8, '#e0b088', '#8a5a30')
            self.P([x - 13, y + 12, x - 11, y - 4, x + 11, y - 4, x + 13, y + 12], '#6a4a2a', '#2a1a0a', 2)
            self.R(x - 7, y - 1, x + 7, y + 12, '#3a2a1a')
            self.O(x - 7, y - 18, x + 7, y - 4, '#e0b088', '#8a5a30', 1)
            self.P([x - 6, y - 9, x + 6, y - 9, x + 3, y - 2, x - 3, y - 2], '#4a2a1a')
            self.O(x - 4, y - 13, x - 2, y - 11, '#222')
            self.O(x + 2, y - 13, x + 4, y - 11, '#222')
            self.L([x + 15, y + 6, x + 19, y - 10], '#8a5a2a', 3)
            self.R(x + 14, y - 15, x + 24, y - 9, '#8a8a92', '#333', 1)
            self.P([x - 14, y + 10, x + 14, y + 10, x + 10, y + 14, x + 6, y + 19, x - 6, y + 19,
                    x - 10, y + 14], '#55555e', '#1e1e24', 2)
        elif n.tipo == 'tablon':
            self.R(x - 12, y - 4, x - 9, y + 14, '#6a4a2a')
            self.R(x + 9, y - 4, x + 12, y + 14, '#6a4a2a')
            self.R(x - 15, y - 15, x + 15, y + 5, '#8d5a2b', '#4a2c12', 2)
            self.R(x - 11, y - 11, x - 3, y + 1, '#f4f0e0', '#9a8a70')
            self.R(x + 1, y - 12, x + 10, y - 1, '#f4f0e0', '#9a8a70')
            self.P([x + 6, y - 22, x + 8, y - 18, x + 12, y - 18, x + 9, y - 15, x + 10, y - 11,
                    x + 6, y - 13, x + 2, y - 11, x + 3, y - 15, x, y - 18, x + 4, y - 18], '#ffd54a')
        marca = self.marca_mision(n.tipo) if self.estado != 'escena' else None
        if marca:
            self.TX(x, y - 32 + math.sin(self.frame * 0.12) * 2, marca, '#ffd54a', 14)

    def dibujar_enemigo(self, e):
        x, y, t = e.x, e.y, e.tipo
        blanco = e.flash > 0 and (e.flash // 2) % 2 == 0
        pal = PAL.get(self.dg['tema'], PAL['bosque'])
        if t == 'babosa':
            sq = math.sin(e.t * 0.2) * 2
            col = '#f4f4f4' if blanco else pal['babosa'][0]
            self.O(x - 11, y + 7, x + 11, y + 12, '#111', stipple='gray50')
            self.O(x - 11 - sq, y - 8 + sq, x + 11 + sq, y + 9, col, pal['babosa'][1], 2)
            self.O(x - 6, y - 4, x - 1, y + 1, 'white', '#222')
            self.O(x + 1, y - 4, x + 6, y + 1, 'white', '#222')
            self.O(x - 4, y - 2, x - 2, y, '#222')
            self.O(x + 2, y - 2, x + 4, y, '#222')
        elif t == 'escarabajo':
            col = '#f4f4f4' if blanco else pal['escar']
            horiz = abs(e.vx) > 0
            for i in (-1, 0, 1):
                if horiz:
                    self.L([x + i * 6, y - 11, x + i * 8, y + 11], '#111', 2)
                else:
                    self.L([x - 11, y + i * 6, x + 11, y + i * 8], '#111', 2)
            self.O(x - 10, y - 10, x + 10, y + 10, col, '#150f2e', 2)
            if horiz:
                self.L([x, y - 10, x, y + 10], '#150f2e', 2)
                self.O(x + (7 if e.vx > 0 else -11), y - 4, x + (11 if e.vx > 0 else -7), y + 4,
                       '#d84a4a')
            else:
                self.L([x - 10, y, x + 10, y], '#150f2e', 2)
                self.O(x - 4, y + (7 if e.vy > 0 else -11), x + 4, y + (11 if e.vy > 0 else -7),
                       '#d84a4a')
        elif t == 'planta':
            col = '#f4f4f4' if blanco else ('#ff7a3a' if e.carga > 0 else pal['petalo'])
            self.O(x - 11, y + 8, x + 11, y + 13, '#111', stipple='gray50')
            self.R(x - 3, y, x + 3, y + 11, '#2f8a3a', '#14471b')
            self.P([x, y + 6, x - 13, y + 1, x - 7, y + 10], '#3aa64a', '#14471b')
            self.P([x, y + 6, x + 13, y + 1, x + 7, y + 10], '#3aa64a', '#14471b')
            for a in range(6):
                ang = a * math.pi / 3
                self.O(x + math.cos(ang) * 8 - 5, y - 5 + math.sin(ang) * 8 - 5,
                       x + math.cos(ang) * 8 + 5, y - 5 + math.sin(ang) * 8 + 5, col, '#5a1030')
            self.O(x - 7, y - 12, x + 7, y + 2, '#f2d65a', '#6b5200', 2)
            self.O(x - 3, y - 7, x + 3, y - 1, '#4a2a10')
        elif t == 'murcielago':
            ala = math.sin(self.frame * 0.5) * 6
            col = '#f4f4f4' if blanco else pal['murc']
            self.P([x, y - 1, x - 16, y - 8 - ala, x - 9, y + 1, x - 5, y + 6], col, '#1c0f2b', 1)
            self.P([x, y - 1, x + 16, y - 8 - ala, x + 9, y + 1, x + 5, y + 6], col, '#1c0f2b', 1)
            self.O(x - 5, y - 6, x + 5, y + 6, col, '#1c0f2b', 1)
            self.O(x - 3, y - 3, x - 1, y - 1, '#ff4a4a')
            self.O(x + 1, y - 3, x + 3, y - 1, '#ff4a4a')
        elif t == 'chispa':
            c1, c2 = pal['chispa']
            if blanco:
                c1 = c2 = '#ffffff'
            if self.dg['tema'] == 'hielo':                     # copo de nieve que gira
                a0 = self.frame * 0.15
                for i in range(3):
                    a = a0 + i * math.pi / 3
                    self.L([x - math.cos(a) * 9, y - math.sin(a) * 9, x + math.cos(a) * 9,
                            y + math.sin(a) * 9], c2, 2)
                self.O(x - 4, y - 4, x + 4, y + 4, c1, c2)
            else:                                              # llamita
                k = (self.frame // 3) % 3
                self.O(x - 9, y - 9, x + 9, y + 9, c2, '', stipple='gray25')
                self.P([x - 7, y + 5, x - 5, y - 4, x - 1, y - 2, x, y - 11 - k, x + 3, y - 3,
                        x + 6, y - 6 + k, x + 7, y + 5], c2, c1, 1)
                self.O(x - 4, y - 3, x + 4, y + 6, c1)
            self.O(x - 3, y - 1, x - 1, y + 1, '#222')
            self.O(x + 1, y - 1, x + 3, y + 1, '#222')
        elif t == 'golem':
            c1, c2 = pal['golem']
            if blanco:
                c1 = '#f4f4f4'
            grieta = '#ff8a2a' if self.dg['tema'] == 'fuego' else '#ffffff'
            pas = math.sin(e.t * 0.15) * 2
            self.O(x - 15, y + 8, x + 15, y + 15, '#111', stipple='gray50')
            self.R(x - 9, y + 6, x - 3, y + 13 + pas, c2)
            self.R(x + 3, y + 6, x + 9, y + 13 - pas, c2)
            self.O(x - 17, y - 6 + pas, x - 9, y + 8 + pas, c1, c2, 2)
            self.O(x + 9, y - 6 - pas, x + 17, y + 8 - pas, c1, c2, 2)
            self.R(x - 11, y - 12, x + 11, y + 9, c1, c2, 2)
            self.L([x - 6, y - 10, x - 2, y - 2, x - 5, y + 6], grieta, 2)
            self.L([x + 7, y - 6, x + 3, y + 3], grieta, 2)
            self.R(x - 6, y - 8, x - 2, y - 5, '#ffd45a')
            self.R(x + 2, y - 8, x + 6, y - 5, '#ffd45a')
        elif t == 'torreta':
            c1, c2 = pal['torre']
            if blanco:
                c1 = '#f4f4f4'
            self.O(x - 14, y + 7, x + 14, y + 14, '#111', stipple='gray50')
            for (dx, dy) in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                self.R(x + dx * 13 - 3, y + dy * 13 - 3, x + dx * 13 + 3, y + dy * 13 + 3, c2)
            self.R(x - 11, y - 11, x + 11, y + 11, c1, c2, 2)
            ojo = '#ff3b2a' if e.carga > 0 and (self.frame // 3) % 2 else pal['bala']
            self.O(x - 6, y - 6, x + 6, y + 6, '#120c10', c2, 1)
            self.O(x - 3, y - 3, x + 3, y + 3, ojo)
        elif t == 'caballero':
            self.dibujar_caballero(e, blanco)
        elif t in ('limo', 'limito'):
            k = 1.0 if t == 'limo' else 0.55
            sq = math.sin(e.t * 0.2) * 2 * k
            col = '#f4f4f4' if blanco else '#7fffd4'
            self.O(x - 13 * k, y + 8 * k, x + 13 * k, y + 13 * k, '#111', stipple='gray50')
            self.O(x - 13 * k - sq, y - 10 * k + sq, x + 13 * k + sq, y + 10 * k, col, '#1a6a50', 2,
                   stipple='gray75')
            self.O(x - 5 * k, y - 3 * k, x + 5 * k, y + 5 * k, '#2a8a6a')            # núcleo
            self.O(x - 6 * k, y - 6 * k, x - 2 * k, y - 2 * k, '#222')
            self.O(x + 2 * k, y - 6 * k, x + 6 * k, y - 2 * k, '#222')
        elif t == 'sombra':
            if e.modo == 'vagar':                      # casi invisible
                self.O(x - 9, y - 10, x + 9, y + 10, '#1a1028', '', stipple='gray25')
                self.O(x - 4, y - 4, x - 1, y - 1, '#b88aff')
                self.O(x + 1, y - 4, x + 4, y - 1, '#b88aff')
            else:
                visible = e.modo == 'embestida' or (self.frame // 3) % 2
                col = '#f4f4f4' if blanco else ('#2a1a3a' if visible else '#4a2a6a')
                self.P([x - 10, y + 10, x - 8, y - 6, x, y - 12, x + 8, y - 6, x + 10, y + 10,
                        x + 4, y + 6, x, y + 11, x - 4, y + 6], col, '#b88aff', 1)
                self.O(x - 5, y - 5, x - 1, y - 1, '#ffffff')
                self.O(x + 1, y - 5, x + 5, y - 1, '#ffffff')
        elif t == 'copia':
            self.figura_vortak(x, y - 4, off=HUD_H)
        else:
            self.dibujar_jefe(e, blanco)

    def dibujar_caballero(self, e, blanco):
        x, y = e.x, e.y
        arm = '#f4f4f4' if blanco else '#4a4248'
        borde = '#120a0e'
        pas = math.sin(self.frame * 0.15) * 1.5
        self.O(x - 12, y + 9, x + 12, y + 15, '#111', stipple='gray50')
        self.R(x - 7, y + 4, x - 2, y + 12 + pas, '#2a2228')
        self.R(x + 2, y + 4, x + 7, y + 12 - pas, '#2a2228')
        self.O(x - 9, y - 6, x + 9, y + 8, arm, borde, 2)
        self.O(x - 7, y - 18, x + 7, y - 4, arm, borde, 2)
        ojos = '#ffd54a' if e.aturd > 0 else '#ff4a2a'
        if e.cara != 'N':
            self.R(x - 5, y - 13, x + 5, y - 10, '#060408')
            self.O(x - 4, y - 13, x - 1, y - 10, ojos)
            self.O(x + 1, y - 13, x + 4, y - 10, ojos)
        self.P([x - 2, y - 18, x + 2, y - 18, x + 1, y - 25, x - 3, y - 24], '#ff6a2a')
        fx, fy = VEC[e.cara]                                   # escudo hacia donde mira
        sx, sy = x + fx * 11, y + fy * 9 - 2
        if fx:
            self.R(sx - 3, sy - 10, sx + 3, sy + 10, '#6a5a60', '#ff6a2a', 2)
        else:
            self.R(sx - 10, sy - 4, sx + 10, sy + 4, '#6a5a60', '#ff6a2a', 2)
        if e.aturd > 0:
            for i in range(3):
                a = self.frame * 0.15 + i * 2.1
                self.O(x + math.cos(a) * 11 - 2, y - 26 + math.sin(a) * 3 - 2,
                       x + math.cos(a) * 11 + 2, y - 26 + math.sin(a) * 3 + 2, '#ffe27a')

    def figura_hueca(self, x, y, off=HUD_H, k=1.0, blanco=False):
        """La forma real de Luma: una llama negra y violeta con máscara blanca y corona de
        cristal."""
        if k <= 0.05:
            return
        f = self.frame
        oscuro = '#f4f4f4' if blanco else '#2a1a3a'
        self.O(x - 30 * k, y - 46 * k, x + 30 * k, y + 34 * k, '#b88aff', '', off=off,
               stipple='gray12')
        for i in range(5):                                  # lenguas de fuego negro
            a = f * 0.15 + i * 1.25
            px = x + (i - 2) * 9 * k
            self.P([px - 7 * k, y + 30 * k, px + math.sin(a) * 3 * k, y - (8 + (i % 2) * 10) * k,
                    px + 7 * k, y + 30 * k], '#4a2a6a', '#b88aff', 1, off=off)
        self.P([x - 18 * k, y + 32 * k, x - 12 * k, y - 8 * k, x, y - 26 * k, x + 12 * k, y - 8 * k,
                x + 18 * k, y + 32 * k], oscuro, '#7fffd4', 1, off=off)
        self.O(x - 10 * k, y - 36 * k, x + 10 * k, y - 14 * k, '#f4f0ff', '#8a7ab0', 1, off=off)
        self.P([x - 8 * k, y - 28 * k, x - 2 * k, y - 26 * k, x - 7 * k, y - 23 * k], '#1a0e28', off=off)
        self.P([x + 8 * k, y - 28 * k, x + 2 * k, y - 26 * k, x + 7 * k, y - 23 * k], '#1a0e28', off=off)
        self.O(x - 6 * k, y - 27 * k, x - 3 * k, y - 24 * k, '#7fffd4', off=off)
        self.O(x + 3 * k, y - 27 * k, x + 6 * k, y - 24 * k, '#7fffd4', off=off)
        self.L([x - 4 * k, y - 18 * k, x, y - 16 * k, x + 4 * k, y - 18 * k], '#4a2a6a', 1, off=off)
        self.P([x - 10 * k, y - 34 * k, x - 9 * k, y - 46 * k, x - 4 * k, y - 38 * k,
                x, y - 50 * k, x + 4 * k, y - 38 * k, x + 9 * k, y - 46 * k, x + 10 * k, y - 34 * k],
               '#7fffd4', '#ffffff', 1, off=off)

    def dibujar_hueca(self, e, blanco):
        x, y = e.x, e.y
        if e.estado == 'prep':
            x += math.sin(self.frame * 1.5) * 2.5
        self.O(x - 20, y + 32, x + 20, y + 40, '#000', stipple='gray75')
        if e.fase == 1 and e.aturd <= 0:                    # velo de llamas
            kk = (self.frame // 4) % 3
            self.O(x - 34 - kk, y - 54 - kk, x + 34 + kk, y + 40 + kk, '#4a2a6a', '', stipple='gray25')
        self.figura_hueca(x, y, HUD_H, 1.0, blanco and (self.frame // 2) % 2)
        for cr in e.cristales:                              # llamas huecas que la protegen
            px, py = self.pos_cristal(e, cr)
            col = '#ffffff' if cr['flash'] > 0 else '#2a1a3a'
            self.O(px - 10, py - 10, px + 10, py + 10, '#b88aff', '', stipple='gray25')
            self.P([px - 6, py + 8, px - 3, py - 4, px, py - 11, px + 3, py - 4, px + 6, py + 8],
                   col, '#7fffd4', 1)
        if e.aturd > 0 or e.estado == 'aturdido':
            for i in range(3):
                a = self.frame * 0.15 + i * 2.1
                self.O(x + math.cos(a) * 18 - 3, y - 58 + math.sin(a) * 5 - 3,
                       x + math.cos(a) * 18 + 3, y - 58 + math.sin(a) * 5 + 3, '#ffe27a')

    def dibujar_oscuridad(self):
        """Sala a oscuras: solo se ve cerca de los héroes (y los ojos de la Llama Hueca)."""
        luces = [(j.x, j.y) for j in self.jugs if j.vivo]
        for r in range(FILAS):
            for c in range(COLS):
                cx, cy = c * T + 16, r * T + 16
                d = min((math.hypot(cx - lx, cy - ly) for lx, ly in luces), default=999)
                if d > 105:
                    self.R(c * T, r * T, c * T + T, r * T + T, '#000000')
                elif d > 65:
                    self.R(c * T, r * T, c * T + T, r * T + T, '#000000', stipple='gray75')
        for e in self.enemigos:                           # sus ojos brillan en la oscuridad
            if e.tipo == 'jefe':
                self.O(e.x - 7, e.y - 28, e.x - 2, e.y - 23, '#7fffd4')
                self.O(e.x + 2, e.y - 28, e.x + 7, e.y - 23, '#7fffd4')

    def dibujar_vortak(self, e, blanco):
        x, y = e.x, e.y
        if e.estado == 'prep':
            x += math.sin(self.frame * 1.5) * 2.5
        self.O(x - 20, y + 32, x + 20, y + 40, '#000', stipple='gray75')   # ¡la de verdad tiene sombra!
        if e.fase == 1 and e.escudo:
            k = (self.frame // 4) % 3
            self.O(x - 34 - k, y - 50 - k, x + 34 + k, y + 44 + k, '#2a1a22', '', stipple='gray25')
            self.O(x - 32, y - 48, x + 32, y + 42, '', '#ff6a2a', 2)
        if e.fase == 3:
            for i in range(4):
                a = self.frame * 0.2 + i * 1.57
                self.P([x + math.cos(a) * 26 - 4, y + 30, x + math.cos(a) * 26, y + 14 - (i % 2) * 6,
                        x + math.cos(a) * 26 + 4, y + 30], '#ff6a2a')
        if blanco and (self.frame // 2) % 2:
            self.O(x - 16, y - 34, x + 16, y + 30, '#ffffff', stipple='gray50')
        self.figura_vortak(x, y - 4, off=HUD_H)
        if e.estado == 'aturdido':
            for i in range(3):
                a = self.frame * 0.15 + i * 2.1
                self.O(x + math.cos(a) * 18 - 3, y - 56 + math.sin(a) * 5 - 3,
                       x + math.cos(a) * 18 + 3, y - 56 + math.sin(a) * 5 + 3, '#ffe27a')

    def dibujar_jefe(self, e, blanco):
        getattr(self, 'dibujar_' + e.jefe)(e, blanco)

    def dibujar_brasaurio(self, e, blanco):
        x, y = e.x, e.y
        if e.oculto:                                  # bajo la lava: solo burbujas
            for i in range(4):
                a = self.frame * 0.1 + i * 1.6
                bx, by = x + math.cos(a) * 12, y + math.sin(a * 1.3) * 8
                self.O(bx - 3, by - 3, bx + 3, by + 3, '#ffe27a')
            return
        ob = self.objetivo(x, y)
        dx = 1 if ob.x >= x else -1
        aturd = e.aturd > 0
        cuerpo = '#f4f4f4' if blanco else ('#e85a1a' if e.fase == 3 else '#c8401a')
        borde = '#4a1206'
        placa = '#7a7a80' if aturd else ('#ffd54a' if (self.frame // 6) % 2 else '#ffb020')
        if e.estado == 'emerger':
            r = 20 + e.t
            self.O(x - r, y - r * 0.6, x + r, y + r * 0.6, '', '#ffb347', 2)
        self.O(x - 30, y + 12, x + 30, y + 22, '#111', stipple='gray50')
        ola = math.sin(self.frame * 0.2) * 6
        self.P([x - dx * 18, y - 6, x - dx * 44, y + ola, x - dx * 18, y + 7], cuerpo, borde, 2)
        for lx in (-12, 10):                              # patas
            for ly in (-13, 13):
                self.O(x + lx - 5, y + ly - 4, x + lx + 5, y + ly + 4, cuerpo, borde, 1)
        self.O(x - 24, y - 15, x + 24, y + 15, cuerpo, borde, 2)
        self.O(x - 14, y - 5, x + 14, y + 11, '#ffb060')                       # vientre
        for i in range(3):                                # coraza del lomo
            px = x - dx * 12 + dx * i * 10
            self.P([px - 5, y - 12, px, y - 19, px + 5, y - 12, px, y - 6], placa, borde, 1)
        hx = x + dx * 26
        self.O(hx - 14, y - 12, hx + 14, y + 10, cuerpo, borde, 2)
        ojo = '#ffffff' if aturd else '#ffe94a'
        self.O(hx + dx * 2 - 4, y - 9, hx + dx * 2 + 2, y - 3, ojo)
        self.O(hx + dx * 2 - 2, y - 8, hx + dx * 2 + 1, y - 4, '#120804')
        boca = 6 if (e.t % 100) > 80 or e.estado == 'emerger' else 2
        self.O(hx + dx * 4 - 8, y + 1, hx + dx * 4 + 8, y + 1 + boca, '#4a0c04', borde, 1)
        if aturd:
            for i in range(3):
                a = self.frame * 0.15 + i * 2.1
                self.O(hx + math.cos(a) * 16 - 3, y - 22 + math.sin(a) * 5 - 3,
                       hx + math.cos(a) * 16 + 3, y - 22 + math.sin(a) * 5 + 3, '#ffe27a')

    def dibujar_gelida(self, e, blanco):
        if e.oculto:
            return
        x, y = e.x, e.y
        sti = 'gray50' if e.estado in ('desvanecer', 'aparecer') else ''
        vestido = '#f4f4f4' if blanco else '#9fd8f0'
        self.O(x - 22, y + 22, x + 22, y + 30, '#1c3342', stipple='gray50')
        self.O(x - 26, y - 34, x + 26, y + 26, '#bff3ff', '', stipple='gray12')       # aura
        self.P([x - 9, y - 18, x - 13, y + 8, x + 13, y + 8, x + 9, y - 18], '#e6f7ff', '#8ac8e8',
               1, stipple=sti)                                                       # melena
        ola = (self.frame // 8) % 2 * 2
        self.P([x - 7, y - 6, x + 7, y - 6, x + 17, y + 20, x + 10, y + 17 + ola, x + 4, y + 21,
                x - 3, y + 17 + ola, x - 10, y + 21, x - 17, y + 19], vestido, '#3a8ab0', 2,
               stipple=sti)
        self.O(x - 7, y - 10, x + 7, y + 2, '#c8f0ff', '#3a8ab0', 1, stipple=sti)
        self.L([x - 7, y - 6, x - 15, y + 2], '#e6f7ff', 3)
        self.L([x + 7, y - 6, x + 15, y + 2], '#e6f7ff', 3)
        self.O(x - 7, y - 24, x + 7, y - 10, '#eef8ff', '#8ac8e8', 1, stipple=sti)    # cara
        ojo = '#ff4a8a' if e.fase == 3 else '#2a6a9a'
        self.O(x - 4, y - 19, x - 1, y - 15, ojo)
        self.O(x + 1, y - 19, x + 4, y - 15, ojo)
        self.L([x - 2, y - 12, x + 2, y - 12], '#8ac8e8', 1)
        self.P([x - 8, y - 23, x - 7, y - 31, x - 4, y - 25, x, y - 35, x + 4, y - 25, x + 7, y - 31,
                x + 8, y - 23], '#7fe7ff', '#ffffff', 1)                             # corona
        for cr in e.cristales:
            px, py = self.pos_cristal(e, cr)
            col = '#ffffff' if cr['flash'] > 0 else '#7fe7ff'
            self.O(px - 10, py - 10, px + 10, py + 10, '#bff3ff', '', stipple='gray25')
            self.P([px, py - 10, px + 6, py, px, py + 10, px - 6, py], col, '#ffffff', 1)
            self.L([px, py - 8, px, py + 8], '#e6f7ff', 1)

    def dibujar_custodio(self, e, blanco):
        x, y = e.x, e.y
        alto = e.fase == 2
        runa = {1: '#ffffff', 2: '#7fe7ff', 3: '#ff8a2a'}[e.fase]
        if e.aturd > 0:
            runa = '#7a7a80'
        piedra = '#f4f4f4' if blanco else '#8a84a0'
        borde = '#2a2638'
        if alto:
            self.O(x - 20, y + 34, x + 20, y + 42, '#111', stipple='gray50')
            y -= 4 + math.sin(self.frame * 0.1) * 3
            for d in (-1, 1):                                   # alas de piedra
                self.P([x + d * 18, y - 8, x + d * 40, y - 20, x + d * 36, y - 2, x + d * 20, y + 6],
                       '#6a6480', borde, 1)
        else:
            self.O(x - 26, y + 18, x + 26, y + 28, '#111', stipple='gray50')
        brazo = -8 if e.estado == 'prep' else 0
        self.R(x - 30, y - 10 + brazo, x - 18, y + 14 + brazo, piedra, borde, 2)
        self.R(x + 18, y - 10 + brazo, x + 30, y + 14 + brazo, piedra, borde, 2)
        if not alto:
            self.R(x - 14, y + 14, x - 4, y + 24, '#6a6480', borde, 1)
            self.R(x + 4, y + 14, x + 14, y + 24, '#6a6480', borde, 1)
        self.R(x - 19, y - 16, x + 19, y + 16, piedra, borde, 3)
        self.L([x - 12, y - 8, x, y, x - 10, y + 10], runa, 2)
        self.L([x + 12, y - 8, x + 4, y + 2, x + 12, y + 10], runa, 2)
        self.O(x - 5, y - 4, x + 5, y + 6, runa, borde, 1)
        self.R(x - 12, y - 32, x + 12, y - 15, piedra, borde, 2)
        self.R(x - 8, y - 27, x + 8, y - 22, '#120c18')
        ojo = (self.frame // 4) % 12
        self.O(x - 7 + ojo, y - 27, x - 3 + ojo, y - 22, runa)
        if e.fase == 3 and e.aturd <= 0:
            self.R(x - 21, y - 18, x + 21, y + 18, '', '#ff8a2a', 1)
        if e.aturd > 0:
            for i in range(3):
                a = self.frame * 0.15 + i * 2.1
                self.O(x + math.cos(a) * 18 - 3, y - 40 + math.sin(a) * 5 - 3,
                       x + math.cos(a) * 18 + 3, y - 40 + math.sin(a) * 5 + 3, '#ffe27a')

    def dibujar_raigon(self, e, blanco):
        x, y = e.x, e.y
        if e.estado == 'prep':
            x += math.sin(self.frame * 1.5) * 2.5
        furia = e.fase == 3
        madera = '#f4f4f4' if blanco else ('#8a3a2a' if furia else '#7a5230')
        oscuro = '#3a1c10'
        self.O(x - 30, y + 20, x + 30, y + 34, '#111', stipple='gray50')
        # raíces
        for dx in (-24, -12, 12, 24):
            self.L([x + dx * 0.5, y + 18, x + dx * 1.2, y + 32], oscuro, 4)
        # ramas / brazos
        sw = math.sin(self.frame * 0.1) * 3
        self.L([x - 22, y - 2, x - 38, y - 14 + sw, x - 44, y - 6 + sw], madera, 6)
        self.L([x + 22, y - 2, x + 38, y - 14 - sw, x + 44, y - 6 - sw], madera, 6)
        # tronco
        self.R(x - 24, y - 22, x + 24, y + 24, madera, oscuro, 3)
        for dx in (-14, -2, 12):
            self.L([x + dx, y - 20, x + dx + 3, y + 22], oscuro, 2)
        # copa
        verde = '#2f7a35' if not furia else '#6a8a2a'
        for dx, dy, r in ((-18, -30, 14), (0, -36, 17), (18, -30, 14), (-8, -26, 12), (10, -25, 12)):
            self.O(x + dx - r, y + dy - r, x + dx + r, y + dy + r, verde, '#174a1c', 2)
        # cara
        ojo = '#ff3b2a' if (furia or e.estado in ('prep', 'carga')) else '#ffd45a'
        self.P([x - 16, y - 12, x - 4, y - 8, x - 16, y - 2], '#120804')
        self.P([x + 16, y - 12, x + 4, y - 8, x + 16, y - 2], '#120804')
        self.O(x - 12, y - 10, x - 6, y - 5, ojo)
        self.O(x + 6, y - 10, x + 12, y - 5, ojo)
        boca = 14 if e.estado in ('prep', 'carga') or e.t % 105 > 85 else 6
        self.O(x - 10, y + 4, x + 10, y + 4 + boca, '#120804', oscuro, 2)
        if e.estado == 'aturdido':
            for i in range(3):
                a = self.frame * 0.15 + i * 2.1
                self.O(x + math.cos(a) * 22 - 3, y - 50 + math.sin(a) * 6 - 3,
                       x + math.cos(a) * 22 + 3, y - 50 + math.sin(a) * 6 + 3, '#ffe27a')

    def figura_vortak(self, x, y, off=0):
        """Vortak, el Rey Ceniza: capa negra, corona de brasas y ojos naranja."""
        self.P([x - 22, y + 40, x - 14, y - 10, x + 14, y - 10, x + 22, y + 40], '#15121c', '#2a2536', 2, off=off)
        self.O(x - 12, y - 30, x + 12, y - 6, '#1a1620', '#2a2536', 2, off=off)
        self.O(x - 7, y - 20, x - 2, y - 15, '#ff8a2a', off=off)
        self.O(x + 2, y - 20, x + 7, y - 15, '#ff8a2a', off=off)
        self.P([x - 13, y - 28, x - 10, y - 42, x - 5, y - 31, x, y - 46, x + 5, y - 31,
                x + 10, y - 42, x + 13, y - 28], '#8a2a1a', '#ff8a2a', 1, off=off)
        for i in range(6):
            a = self.frame * 0.03 + i
            self.O(x + math.cos(a) * 30 - 2, y - 10 + math.sin(a * 1.3) * 30 - 2,
                   x + math.cos(a) * 30 + 2, y - 10 + math.sin(a * 1.3) * 30 + 2, '#6a6a72', off=off)

    # ---- HUD ----
    def dibujar_hud(self):
        self.R(0, 0, ANCHO, HUD_H, '#14101c', '#000', 0, off=0)
        self.R(0, HUD_H - 2, ANCHO, HUD_H, '#6b5a2a', off=0)
        if len(self.jugs) == 1:
            j = self.jugs[0]
            # corazones (2 filas de 10)
            for i in range(j.corazones):
                est = max(0, min(2, j.vida - i * 2))
                self.corazon(8 + (i % 10) * 16, 6 + (i // 10) * 17, est, off=0)
            # monedas y llaves
            self.O(176, 7, 188, 19, '#f4c430', '#6b5200', 2, off=0)
            self.TX(194, 13, str(j.monedas), '#fff', 9, anchor='w', off=0)
            if self.mid:
                self.dibujar_llave(182, 31, '#f1c93b', off=0)
                self.TX(194, 31, str(self.est['llaves']), '#fff', 9, anchor='w', off=0)
                if self.est['llave_jefe']:
                    self.dibujar_llave(213, 30, '#d94141', grande=True, off=0)
            # objetos
            muchos = len(j.objetos) > 4                  # con 5 objetos se juntan un poco
            for i, o in enumerate(j.objetos):
                x0 = (222 + i * 37) if muchos else (246 + i * 42)
                ancho = 34 if muchos else 38
                sel = (i == j.sel % max(1, len(j.objetos)))
                self.R(x0, 4, x0 + ancho, 40, '#241c30', '#ffd54a' if sel else '#555',
                       2 if sel else 1, off=0)
                self.dibujar_icono(o, x0 + ancho / 2, 21, 0.85 if muchos else 0.9, off=0)
                n = {'bombas': j.bombas, 'arco': j.flechas, 'vara': j.cargas_vara}.get(o)
                if n is not None:
                    self.TX(x0 + ancho - 3, 36, str(n), '#fff', 8, anchor='e', off=0)
            self.dibujar_minimapa()
        else:
            self.hud_compacto(self.jugs[0], 4)
            self.hud_compacto(self.jugs[1], ANCHO - 4 - 112)
            if self.mid:                       # llaves: se comparten
                self.dibujar_llave(160, 12, '#f1c93b', off=0)
                self.TX(170, 12, str(self.est['llaves']), '#fff', 9, anchor='w', off=0)
                if self.est['llave_jefe']:
                    self.dibujar_llave(160, 31, '#d94141', grande=True, off=0)
            self.dibujar_minimapa(False)

    def hud_compacto(self, j, x0):
        """Bloque de HUD pequeño de un jugador (modo 2 jugadores)."""
        col = '#9fd0ff' if j.idx == 0 else '#ffd070'
        for i in range(j.corazones):
            est = max(0, min(2, j.vida - i * 2)) if j.vivo else 0
            self.corazon(x0 + (i % 8) * 13, 3 + (i // 8) * 12, est, off=0, tam=12)
        y = 33
        self.TX(x0, y, 'J%d' % (j.idx + 1), col, 8, anchor='w', off=0)
        self.O(x0 + 20, y - 5, x0 + 30, y + 5, '#f4c430', '#6b5200', 1, off=0)
        self.TX(x0 + 34, y, str(j.monedas), '#fff', 8, anchor='w', off=0)
        if j.objetos:
            o = j.objetos[j.sel % len(j.objetos)]
            self.dibujar_icono(o, x0 + 74, y, 0.6, off=0)
            n = {'bombas': j.bombas, 'arco': j.flechas, 'vara': j.cargas_vara}.get(o)
            if n is not None:
                self.TX(x0 + 84, y, str(n), '#fff', 8, anchor='w', off=0)

    def dibujar_minimapa(self, derecha=True):
        if self.modo != 'historia':                   # en los modos: ronda o jefe
            if self.coli:
                txt = "Ronda %d" % (self.coli.ronda + (1 if self.reto else 0))
            elif self.rush:
                txt = "Jefe %d/%d" % (min(self.rush.idx + 1, len(RUSH)), len(RUSH))
            else:
                txt = ""
            if derecha:
                self.TX(ANCHO - 4, 22, txt, '#d9c27a', 8, anchor='e', off=0)
            else:
                self.TX(262, 22, txt, '#d9c27a', 8, off=0)
            return
        if self.mid == 0:
            lugar = {'poblado': "Poblado", 'nevado': "Poblado", 'casa': "Casa",
                     'arena': "Arena", 'campamento': "Campamento"}.get(self.sdef.get('tema'),
                                                                        "Aldea")
            if self.sala == (2, 0):
                lugar = "Entrenamiento"
            if self.arena:
                tot = len(NIVELES_ARENA[self.arena.nivel][4])
                lugar = "Oleada %d/%d" % (max(1, self.arena.oleada), tot)
            if derecha:
                self.TX(ANCHO - 4, 22, lugar, '#d9c27a', 7, anchor='e', off=0)
            else:
                self.TX(262, 22, lugar, '#d9c27a', 8, off=0)
            return
        salas = self.dg['salas']
        xs = [s[0] for s in salas]
        ys = [s[1] for s in salas]
        cols, filas = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
        cel = min(int(96 / cols), int(36 / filas))
        ox = (ANCHO - 8 - cols * cel) if derecha else int(262 - cols * cel / 2)
        oy = (HUD_H - filas * cel) // 2
        desc = self.est['descubiertas']
        for s in salas:
            vecinas = [i['otro'] for i in self.dg['puertas'][s].values() if i['otro']]
            vis = clave(s) in desc
            if not vis and not any(clave(v) in desc for v in vecinas):
                continue
            x0 = ox + (s[0] - min(xs)) * cel
            y0 = oy + (s[1] - min(ys)) * cel
            if s == self.sala:
                col = '#ffd54a' if (self.frame // 20) % 2 else '#c9a020'
            elif vis:
                col = '#6a8a6a'
            else:
                col = '#2a2a33'
            self.R(x0, y0, x0 + cel - 1, y0 + cel - 1, col, '#000' if vis else '#555', 1, off=0)
        # sala del jefe marcada si se ha descubierto
        for s, d in self.dg['salas'].items():
            if any(row.count('J') for row in d['mapa']) and clave(s) in desc and s != self.sala:
                x0 = ox + (s[0] - min(xs)) * cel
                y0 = oy + (s[1] - min(ys)) * cel
                self.O(x0 + 2, y0 + 2, x0 + cel - 3, y0 + cel - 3, '#c43a3a', off=0)

    # ---- pantallas superpuestas ----
    def caja(self, x0, y0, x1, y1):
        self.R(x0, y0, x1, y1, '#14101c', '#e0c878', 3, off=0)
        self.R(x0 + 4, y0 + 4, x1 - 4, y1 - 4, '', '#6b5a2a', 1, off=0)

    def lista_opciones(self, titulo, ops, idx, y0=140, pie=None):
        self.R(0, HUD_H, ANCHO, ALTO, '#000', '', 0, off=0, stipple='gray50')
        h = 74 + 30 * len(ops)
        self.caja(120, y0 - 50, 360, y0 - 50 + h)
        self.TX(240, y0 - 28, titulo, '#ffd54a', 14, off=0)
        for i, o in enumerate(ops):
            y = y0 + 8 + i * 30
            col = '#ffffff' if i == idx else '#9a9aa8'
            if i == idx:
                self.P([150, y - 7, 164, y, 150, y + 7], '#ffd54a', off=0)
            self.TX(176, y, o, col, 12, anchor='w', off=0)
        if pie:
            self.TX(240, y0 - 50 + h - 14, pie, '#8a8a98', 7, bold=False, off=0)

    def dibujar_pausa(self):
        self.lista_opciones("PAUSA", self.opciones_pausa(), self.pausa_idx,
                            pie="M o Esc: volver al juego")

    def dibujar_muerte(self):
        self.R(0, HUD_H, ANCHO, ALTO, '#300', '', 0, off=0, stipple='gray50')
        self.TX(240, 170, "HAS CAÍDO", '#ff6a6a', 24, off=0)
        if self.t_muerte > 50:
            self.TX(240, 210, "Pulsa J o Enter para levantarte", '#fff', 10, off=0)

    def dibujar_dialogo(self):
        quien, texto = self.dialogo[min(self.dlg_i, len(self.dialogo) - 1)]
        self.caja(12, ALTO - 112, ANCHO - 12, ALTO - 12)
        col = {'Luma (voz)': '#7fe7ff', 'Narrador': '#e0c878', 'Tiro': '#7fd35a',
               'Nara': '#e8a92e', 'Mina': '#ffb0c0', 'Gaspar': '#ffd070',
               'Rocco': '#ff9a5a', 'Salvia': '#c8a0ff', 'Nilo': '#7fc8f0',
               'Brisa': '#ffd0e0', 'Pico': '#c8a0ff', 'Kord': '#ff9a7a', 'Bruno': '#d8d8e8',
               'Mapi': '#8ad89a', 'Luma': '#e8d8ff'}.get(quien, '#fff')
        self.TX(26, ALTO - 98, quien, col, 10, anchor='w', off=0)
        self.TX(26, ALTO - 78, texto, '#fff', 10, bold=False, anchor='nw', off=0, width=ANCHO - 60)
        if (self.frame // 25) % 2:
            self.TX(ANCHO - 26, ALTO - 24, "▼ J / Enter", '#e0c878', 8, anchor='e', off=0)

    def dibujar_escena(self):
        es = self.esc
        if es.tipo == 'traicion':
            return self.dibujar_traicion()
        if es.tipo == 'pueblo':
            return self.dibujar_pueblo()
        if es.modo == 'ceniza':                           # Vortak se deshace en ceniza
            if es.t < 60 or (es.t // 4) % 2 == 0 and es.t < 120:
                self.figura_vortak(es.vx, es.vy - 4, off=HUD_H)
            if es.t > 30:
                self.TX(240, 20, "¡Vortak se deshace en ceniza!", '#ffd0c0', 10)
        if es.modo in ('camina', 'dialogo', 'luz') or (es.modo == 'jaula' and es.t >= 20):
            cara = 'S' if es.modo == 'jaula' else 'N' if es.ly > self.jugs[0].y else 'S'
            self.figura_heroe(es.lx, es.ly, cara, es.modo == 'camina', HUD_H, es.t, 'luma')
            self.O(es.lx - 16, es.ly - 28, es.lx + 16, es.ly + 12, '#fff2b0', '', stipple='gray12')
        if es.modo == 'dialogo':
            self.dibujar_dialogo()
        if es.modo == 'luz':
            rad = es.t * 7
            self.O(es.lx - rad, es.ly + HUD_H - rad - HUD_H, es.lx + rad, es.ly + rad, '#fff8e0', '',
                   stipple='gray50' if es.t < 70 else '')
            if es.t > 70:
                self.R(0, 0, ANCHO, ALTO, '#fff8e0', off=0)

    def dibujar_traicion(self):
        es = self.esc
        if es.modo in ('risa', 'dialogo'):
            sacude = math.sin(self.frame * 1.2) * 2 if es.modo == 'risa' else 0
            self.figura_heroe(es.lx + sacude, es.ly, 'S', False, HUD_H, 0, 'luma')
            if es.modo == 'risa':
                for i in range(3):                          # carcajadas que suben
                    yy = es.ly - 30 - ((es.t * 1.2 + i * 25) % 70)
                    self.TX(es.lx + (i - 1) * 26, yy, "¡JA!", '#e8d8ff', 9)
            if es.modo == 'dialogo':
                self.dibujar_dialogo()
        elif es.modo == 'oscura':                           # parpadea: se ve su forma real
            if (es.t // 5) % 2:
                self.figura_hueca(es.lx, es.ly, HUD_H, 0.6)
            else:
                self.figura_heroe(es.lx, es.ly, 'S', False, HUD_H, 0, 'luma')
        else:
            self.figura_hueca(es.lx, es.ly, HUD_H, 0.6)

    def dibujar_pueblo(self):
        es = self.esc
        if es.modo in ('rayos',):                           # rayos de luz de todo el pueblo
            for a in es.aldeanos:
                self.L([a.x, a.y - 10, es.bx, es.by - 10], '#fff2b0', 2, dash=(6, 4))
            self.O(es.bx - 40, es.by - 50, es.bx + 40, es.by + 30, '#fff8d0', '', stipple='gray25')
        if es.modo not in ('dialogo4', 'creditos'):
            flash = es.modo == 'golpe' and 60 < es.t < 76
            if es.modo == 'rayos' and (self.frame // 3) % 2:
                self.figura_hueca(es.bx, es.by, HUD_H, es.tamano, True)
            else:
                self.figura_hueca(es.bx, es.by, HUD_H, es.tamano)
            if flash:
                self.R(0, 0, ANCHO, FILAS * T, '#e8d8ff', stipple='gray50')
        if es.modo != 'golpe' or es.t > 70:                 # el héroe, sin fuerzas
            for j in self.jugs:
                if es.modo not in ('dialogo4',):          # mareado: estrellitas y puntos
                    for i in range(3):
                        an = self.frame * 0.12 + i * 2.1
                        self.O(j.x + math.cos(an) * 10 - 2, j.y - 24 + math.sin(an) * 3 - 2,
                               j.x + math.cos(an) * 10 + 2, j.y - 24 + math.sin(an) * 3 + 2,
                               '#d0d0d8')
                    self.TX(j.x + 14, j.y - 30, "...", '#d0d0d8', 8)
        for a in es.aldeanos:
            if es.modo == 'llegan' and es.t < a.espera:
                continue
            if es.modo in ('golpe', 'dialogo1'):
                continue
            self.dibujar_npc(a)
        if es.modo.startswith('dialogo'):
            self.dibujar_dialogo()

    def dibujar_creditos(self):
        es = self.esc
        self.R(0, 0, ANCHO, ALTO, '#08060e', off=0)
        for i in range(30):                               # estrellas
            sx, sy = (i * 97) % ANCHO, (i * 53 + int(es.scroll * 0.3)) % ALTO
            self.R(sx, sy, sx + 2, sy + 2, '#fff2c0', off=0)
        for i, linea in enumerate(self.creditos()):
            y = ALTO + 20 + i * 26 - es.scroll
            if -20 < y < ALTO + 20:
                grande = linea in ("MAZMORRAS", "FIN", "¡GRACIAS POR JUGAR!", "EPÍLOGO")
                col = '#ffcf4a' if grande else ('#ff8a4a' if linea == "El Rey Ceniza" else '#e6e0f0')
                self.TX(240, y, linea, col, 22 if linea == "MAZMORRAS" else (14 if grande else 10),
                        off=0)
        self.R(0, 322, ANCHO, ALTO, '#08060e', off=0)
        self.L([40, 322, ANCHO - 40, 322], '#3a3050', 1, off=0)
        self.figura_heroe(200, 360, 'S', True, 0, self.frame, self.skin_de(0, 'heroe'),
                          self.skin_de(0, 'accesorio'))
        if es.tipo == 'pueblo':                           # el pueblo te acompaña
            for x, tipo in zip((60, 130, 350, 420), ('mina', 'kord', 'brisa', 'bruno')):
                self.dibujar_npc(Obj(tipo=tipo, x=x, y=360 - HUD_H, w=26, h=32))
        else:
            self.figura_heroe(240, 360, 'S', True, 0, self.frame, 'luma')
        if self.nj == 2:
            self.figura_heroe(280, 360, 'S', True, 0, self.frame, self.skin_de(1, 'heroe'),
                              self.skin_de(1, 'accesorio'))
        if es.t > 120:
            self.TX(ANCHO - 10, ALTO - 10, "J: continuar", '#8a8a98', 7, bold=False,
                    anchor='se', off=0)

    def dibujar_resultado(self):
        titulo, lineas, nuevo = self.resultado
        self.R(0, HUD_H, ANCHO, ALTO, '#000', '', 0, off=0, stipple='gray50')
        alto = 110 + 22 * len(lineas)
        self.caja(70, 110, 410, 110 + alto)
        self.TX(240, 134, titulo, '#ffd54a', 14, off=0)
        for i, t in enumerate(lineas):
            self.TX(240, 166 + i * 22, t, '#ffffff', 10, off=0)
        if nuevo:
            self.TX(240, 110 + alto - 38, "¡NUEVO RÉCORD!", '#7fd35a', 11, off=0)
        if self.t_resultado <= 0:
            self.TX(240, 110 + alto - 14, "J / Enter: volver", '#8a8a98', 7, bold=False, off=0)

    def dibujar_arena_menu(self):
        self.R(0, HUD_H, ANCHO, ALTO, '#000', '', 0, off=0, stipple='gray50')
        n = len(NIVELES_ARENA) + 1
        self.caja(50, 70, 430, 70 + 100 + 34 * n)
        self.TX(240, 92, "PRUEBAS DE KORD", '#ffd54a', 13, off=0)
        self.TX(240, 112, "Aguanta todas las oleadas. ¡Puedes repetirlas!", '#c8c8d8', 7,
                bold=False, off=0)
        for i in range(n):
            y = 140 + i * 34
            sel = i == self.arena_idx
            if sel:
                self.P([66, y - 7, 80, y, 66, y + 7], '#ffd54a', off=0)
            if i == len(NIVELES_ARENA):
                self.TX(90, y, "Salir", '#fff' if sel else '#9a9aa8', 11, anchor='w', off=0)
                continue
            clave_n, nombre, monedas, logro_id, oleadas = NIVELES_ARENA[i]
            self.TX(90, y - 5, nombre, '#fff' if sel else '#9a9aa8', 11, anchor='w', off=0)
            self.TX(90, y + 9, "%d oleadas" % len(oleadas), '#8a8a98', 7, bold=False,
                    anchor='w', off=0)
            self.TX(400, y, "%d ◉" % monedas, '#f4c430', 10, anchor='e', off=0)
            if logro_id in self.perfil['logros']:
                self.TX(330, y, "✔ superada", '#7fd35a', 8, anchor='e', off=0)
        self.TX(240, 70 + 100 + 34 * n - 14, "J / Enter: empezar    Esc: salir", '#8a8a98', 7,
                bold=False, off=0)

    def dibujar_tienda(self):
        arts = self.articulos_tienda()
        self.R(0, HUD_H, ANCHO, ALTO, '#000', '', 0, off=0, stipple='gray50')
        self.caja(60, 70, 420, 70 + 90 + 32 * len(arts))
        self.TX(240, 92, "TIENDA DE PICO" + ("  (J%d)" % (self.tienda_j.idx + 1) if self.nj == 2 else ""),
                '#ffd54a', 13, off=0)
        self.O(366, 80, 380, 94, '#f4c430', '#6b5200', 2, off=0)
        self.TX(374, 106, str(self.tienda_j.monedas), '#fff', 9, off=0)
        for i, (nombre, precio, tipo) in enumerate(arts):
            y = 130 + i * 32
            col = '#fff' if i == self.tienda_idx else '#9a9aa8'
            if i == self.tienda_idx:
                self.P([84, y - 7, 98, y, 84, y + 7], '#ffd54a', off=0)
            self.TX(108, y, nombre, col, 11, anchor='w', off=0)
            if precio:
                self.TX(392, y, "%d ◉" % precio, '#f4c430' if self.tienda_j.monedas >= precio else '#a05050',
                        11, anchor='e', off=0)
        self.TX(240, 70 + 90 + 32 * len(arts) - 12, "J: comprar    Esc: salir", '#8a8a98', 7,
                bold=False, off=0)
        txt, n = self.aviso
        if n > 0:
            self.TX(240, 76 + 90 + 32 * len(arts) + 12, txt, '#fff3c0', 9, off=0)

    # ---- menú de inicio ----
    def dibujar_menu(self):
        est = self.estado
        # cielo en franjas
        for i in range(14):
            r = int(24 + i * 9)
            g = int(14 + i * 3)
            b = int(48 - i * 2)
            self.R(0, i * 30, ANCHO, i * 30 + 30, '#%02x%02x%02x' % (min(r, 255), g, max(b, 0)),
                   off=0)
        self.O(380, 50, 430, 100, '#f3e7b8', off=0)
        self.O(392, 46, 442, 96, '#2c1a48', off=0)
        for i in range(25):
            sx, sy = (i * 97) % ANCHO, (i * 53) % 180
            if (self.frame // 20 + i) % 7:
                self.R(sx, sy, sx + 2, sy + 2, '#fff2c0', off=0)
        self.P([0, 330, 70, 240, 130, 300, 200, 220, 280, 310, 350, 250, 420, 320, 480, 260,
                480, 396, 0, 396], '#150f22', off=0)
        self.R(0, 340, ANCHO, ALTO, '#0d0916', off=0)
        # personajes (con 2 jugadores aparecen los dos héroes)
        self.figura_vortak(92, 295, off=0)
        self.dibujar_jaula(402, 322)
        dos = self.nj == 2 and est in ('menu', 'confirmar') or (est == 'jug' and self.jug_idx == 1)
        cara = 'N' if (self.frame // 90) % 2 else 'S'
        if dos:
            self.figura_heroe(222, 340, cara, False, 0, 0, self.skin_de(0, 'heroe'),
                              self.skin_de(0, 'accesorio'))
            self.figura_heroe(258, 340, cara, False, 0, 0, self.skin_de(1, 'heroe'),
                              self.skin_de(1, 'accesorio'))
        else:
            self.figura_heroe(240, 340, cara, False, 0, 0, self.skin_de(0, 'heroe'),
                              self.skin_de(0, 'accesorio'))
        # título
        self.TX(242, 42, "MAZMORRAS", '#2b1100', 36, off=0)
        self.TX(240, 40, "MAZMORRAS", '#ffcf4a', 36, off=0)
        self.TX(240, 76, "El Rey Ceniza", '#ff8a4a', 15, off=0)
        self.TX(240, 96, "Usuario: " + self.usuario, '#d6f0ff', 10, off=0)
        nombre_modo = [n for c, n, d in MODOS if c == self.modo][0]
        lineas = []
        if est == 'modo':
            sub = "Elige un modo de juego"
            ops = [n + ("" if d else "  (próximamente)") for _, n, d in MODOS] + \
                ["Logros", "Skins", "Salir"]
            idx = self.modo_idx
        elif est == 'jug':
            sub = "Modo " + nombre_modo
            ops = ["1 jugador", "2 jugadores (cooperativo)", "Volver"]
            idx = self.jug_idx
            if idx == 1:
                lineas = ["J1: WASD · Espada F/Espacio · Objeto G · Cambiar Q/E",
                          "J2: flechas · Espada P · Objeto O · Cambiar - (guion)",
                          "Pausa: M · Atrás: Esc · Aceptar: Enter"]
            else:
                lineas = ["Mover: WASD/flechas · Espada: J/Espacio · Objeto: K · Cambiar: Q/E",
                          "Pausa: M · Atrás: Esc · Aceptar: J / Enter"]
        elif est == 'confirmar':
            sub = "Ya hay una partida guardada. ¿Empezar de cero?"
            ops = ["Sí, borrar y empezar", "No, volver"]
            idx = self.conf_idx
        elif est == 'prox':
            sub = ""
            ops = []
            idx = 0
        else:
            sub = "%s · %s" % (nombre_modo, "1 jugador" if self.nj == 1 else "2 jugadores")
            ops = self.opciones_menu()
            idx = self.menu_idx
            lineas = ["Pausa: M · Atrás: Esc · Aceptar: J / Enter"]
            rec = self.perfil['records']
            if self.modo == 'coliseo':
                lineas = ["Retos al azar: duelos, aguantar, puntería y vasijas.",
                          "Cada 5 rondas, un campeón. Si fallas un reto, pierdes un corazón.",
                          "Récord: %d rondas" % rec.get('coliseo', 0),
                          "Las monedas que cojas se guardan para la Historia."]
            elif self.modo == 'bossrush':
                seg = rec.get('bossrush', 0) // 60
                lineas = ["Los 6 jefes seguidos, con todos los objetos.",
                          "Entre jefe y jefe recuperas un poco de vida.",
                          ("Mejor tiempo: %d:%02d" % (seg // 60, seg % 60)) if 'bossrush' in rec
                          else "Mejor tiempo: —",
                          "Las monedas que cojas se guardan para la Historia."]
        if sub:
            self.TX(240, 122, sub, '#ffd9a0', 9, off=0)
        for i, o in enumerate(ops):
            y = 148 + i * 24
            col = '#fff' if i == idx else '#9a9aa8'
            if i == idx:
                self.P([140, y - 7, 154, y, 140, y + 7], '#ffd54a', off=0)
            self.TX(166, y, o, col, 12, anchor='w', off=0)
        if est == 'prox':
            self.TX(240, 150, "%s: PRÓXIMAMENTE" % nombre_modo.upper(), '#ffd54a', 14, off=0)
            self.TX(240, 178, "Este modo se activará en una versión futura.", '#fff', 9, off=0)
            self.TX(240, 196, "Pulsa cualquier tecla para volver.", '#b8b8c8', 8, bold=False, off=0)
        for i, t in enumerate(lineas):
            self.TX(240, 236 + i * 12, t, '#b8b8c8', 7, bold=False, off=0)

    def dibujar_jaula(self, x, y):
        self.P([x - 10, y + 14, x - 11, y - 10, x + 11, y - 10, x + 10, y + 14], '#3a6bc4', '#1c3a77', 1, off=0)
        self.O(x - 7, y - 24, x + 7, y - 9, '#f2c9a0', '#8a5a30', off=0)
        self.P([x - 8, y - 24, x, y - 30, x + 8, y - 24, x + 7, y - 15, x - 7, y - 15], '#e8eef5', off=0)
        self.O(x - 4, y - 18, x - 2, y - 16, '#222', off=0)
        self.O(x + 2, y - 18, x + 4, y - 16, '#222', off=0)
        self.R(x - 18, y - 34, x + 18, y + 18, '', '#8a8a92', 2, off=0)
        for dx in range(-12, 13, 6):
            self.L([x + dx, y - 34, x + dx, y + 18], '#8a8a92', 2, off=0)


# ============================================================================
# 5. ARRANQUE
# ============================================================================
def main():
    usuario = parse_usuario(sys.argv[1:])
    raiz = tk.Tk()
    Juego(raiz, usuario)
    raiz.mainloop()


if __name__ == '__main__':
    main()