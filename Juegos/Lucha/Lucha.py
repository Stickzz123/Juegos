# -*- coding: utf-8 -*-
"""
LUCHA CALLEJERA  -  combates 1 contra 1
=======================================
Pantalla principal (clic, flechas + Enter, o teclas 1, 2 y 3):
    1) Partida rápida -> eliges modo, luchadores y escenario:
         Contra el bot            -> tú contra la máquina (aquí eliges la dificultad)
         1 contra 1 (dos personas)-> J1 y J2 en el mismo teclado
    2) Historia -> 5 capítulos con 3 episodios cada uno, con diálogos:
         calle, callejón, camino al templo, Campeonato nacional y Campeonato mundial.
         Cada episodio superado abre el siguiente, y al ganar a un rival nuevo se desbloquea.
    3) Modo infinito -> un combate tras otro contra rivales y escenarios distintos, cada vez más
         difíciles, hasta que pierdas. Se guarda tu récord de victorias seguidas.
Hay 12 luchadores (7 al principio), cada uno con su cuerpo, su ropa y su ESTILO de combate:
  - sus puntos de velocidad, fuerza, defensa y salto,
  - un rasgo propio (doble salto, armadura, furia, bloqueo de hierro...),
  - golpes normales distintos (más rápidos, más largos, más fuertes...),
  - DOS ataques especiales propios: bola, embestida, teletransporte, contraataque...
Eliges tu luchador en la Partida rápida y en la Historia.
Los combates son al mejor de 3 rondas. Todo está dibujado con formas en un Canvas.

Se abre con:   python3 lucha.py --usuario NOMBRE
Tu progreso se guarda en  partidas/NOMBRE.json  (al acabar cada combate, al cambiar opciones y al cerrar).

Controles
                      Jugador 1          Jugador 2
    Moverse           A  D               flechas  <  >
    Saltar            W                  flecha arriba
    Agacharse         S                  flecha abajo
    Puñetazo          F                  J
    Patada            G                  K
    Especial 1        H                  L
    Especial 2        S + H              flecha abajo + L   (agachado + especial)
    (contra el bot, e historia, valen las teclas de los dos)
    Esc               pausa  (en los menús, volver atrás)
    Menús             flechas arriba/abajo para moverte, izquierda/derecha para cambiar, Enter

Trucos
    - Para BLOQUEAR, mantén la dirección contraria al rival (casi no te hacen daño).
    - Agachado, las bolas altas pasan por encima. Saltando, casi todas también.
    - Agachado + patada = barrida (derriba). En el aire, puño y patada tienen su propio golpe.
    - La barra azul se llena sola y al pegar o recibir golpes. Cada especial gasta lo que
      marca su raya blanca. Mira la ficha de cada luchador para ver qué hace.
"""

import json
import math
import os
import random
import sys
import time
import tkinter as tk

# ============================================================== CONSTANTES
ANCHO, ALTO = 960, 640
FPS = 60
FUENTE = "Helvetica"

SUELO = 540                     # la "y" de los pies cuando están en el suelo
MARGEN = 50                     # los luchadores no pasan de aquí (x)
GRAVEDAD = 0.9
V_SALTO = 18.0
VEL_ANDAR = 3.6
VEL_SALTO = 4.0

VIDA = 100
TIEMPO_RONDA = 60               # segundos
RONDAS_PARA_GANAR = 2
ENERGIA_INICIAL = 35            # la energía con la que empieza cada ronda
REGEN_ENERGIA = 0.15
ARMADURA = 0.85                 # con armadura se recibe este trozo del daño (y no te interrumpen)
PARADA_GOLPE = 5                # pasos "congelados" al pegar (da sensación de golpe)
PARADA_KO = 14
ALTO_PIE, ALTO_BAJO = 130, 76   # altura del cuerpo de pie y agachado
MEDIO_CUERPO = 24

# colores de la interfaz
FONDO_MENU = "#12141d"
PANEL = "#1b1f2c"
ORO = "#ffd23f"
ROJO = "#e0453a"
APAGADO = "#4a5064"
CONTORNO = "#15151c"

CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_PARTIDAS = os.path.join(CARPETA, "partidas")


# ============================================================== DATOS
# Golpes normales. Las alturas (y0, y1) se miden desde los pies hacia arriba (negativas).
# "post" es la postura: pie, baja (agachado) o aire. Cada luchador cambia los suyos (ver "golpes").
ATAQUES = {
    "punio":       dict(inicio=4, activo=3, final=9, dano=7, alcance=62, y0=-122, y1=-92,
                        aturdir=15, empuje=3.0, derriba=False, tipo="punio"),
    "patada":      dict(inicio=7, activo=4, final=14, dano=11, alcance=84, y0=-98, y1=-56,
                        aturdir=19, empuje=5.0, derriba=False, tipo="patada"),
    "punio_ag":    dict(inicio=5, activo=3, final=9, dano=6, alcance=60, y0=-78, y1=-44,
                        aturdir=14, empuje=2.5, derriba=False, tipo="punio"),
    "patada_ag":   dict(inicio=8, activo=3, final=16, dano=9, alcance=92, y0=-26, y1=0,
                        aturdir=0, empuje=4.0, derriba=True, tipo="patada"),
    "punio_aire":  dict(inicio=3, activo=10, final=60, dano=8, alcance=58, y0=-95, y1=-40,
                        aturdir=16, empuje=3.0, derriba=False, tipo="punio"),
    "patada_aire": dict(inicio=4, activo=12, final=60, dano=10, alcance=72, y0=-62, y1=-2,
                        aturdir=18, empuje=4.0, derriba=False, tipo="patada"),
}
for _n, _a in ATAQUES.items():
    _a["post"] = "baja" if _n.endswith("_ag") else ("aire" if _n.endswith("_aire") else "pie")

# Ataques especiales. Cada luchador lleva dos: el primero con la tecla de especial y el segundo
# agachado + especial. El "tipo" dice cómo funciona:
#   bola       lanza proyectiles (n bolas, a las alturas de "alturas")
#   embestida  corre hacia delante pegando
#   ascenso    puñetazo hacia arriba, con invencibilidad al principio
#   giro       giro que pega a los dos lados
#   suelo      golpe al suelo con una onda que va a ras de suelo
#   tele       desaparece y sale por detrás del rival
#   picado     salta y cae en diagonal con los pies por delante
#   contra     se pone en guardia: si le pegan, contraataca
# "uso" = a qué distancia le conviene al bot; "info" = lo que sale en la ficha.
ESP_BASE = dict(inicio=14, activo=0, final=26, dano=16, alcance=0, y0=-120, y1=-80, aturdir=0,
                empuje=5.0, derriba=True, post="pie", coste=35, uso=(0, 900))


def _esp(**datos):
    return dict(ESP_BASE, **datos)


ESPECIALES = {
    "chispa": _esp(nombre="Chispa", info="bola rápida", tipo="bola", forma="chispa", inicio=8, final=16,
                   dano=11, aturdir=16, empuje=3.0, derriba=False, vel=13.0, radio=10, alturas=[100], coste=25,
                   colores=("#f5c518", "#fff3a0", "#ffffff"), uso=(160, 900)),
    "relampago": _esp(nombre="Relámpago", info="embestida", tipo="embestida", inicio=6, activo=12, final=18,
                      dano=14, alcance=70, y0=-125, y1=-20, empuje=6.0, vel=15.0, coste=40, uso=(120, 300)),
    "fuego": _esp(nombre="Bola de fuego", info="bola de fuego", tipo="bola", forma="llama", dano=16, vel=8.0,
                  radio=15, alturas=[100], coste=35, colores=("#e8782a", "#ffd23f", "#ffffff"), uso=(200, 900)),
    "garra": _esp(nombre="Garra ascendente", info="puño al cielo", tipo="ascenso", inicio=4, activo=9, final=22,
                  dano=15, alcance=56, y0=-190, y1=-20, empuje=4.0, salto=15.0, avance=1.5, inv=12,
                  coste=40, antiaire=True, uso=(0, 110)),
    "torbellino": _esp(nombre="Torbellino", info="giro de patadas", tipo="giro", inicio=6, activo=10, final=20,
                       dano=15, alcance=86, y0=-100, y1=-10, ambos=True, coste=25, uso=(0, 100)),
    "media_luna": _esp(nombre="Media luna", info="ola rasante", tipo="bola", forma="luna", inicio=10, final=22,
                       dano=14, vel=7.0, radio=14, alturas=[20], coste=30,
                       colores=("#e0508c", "#ffd6e6", "#ffffff"), uso=(160, 900)),
    "paso_sombra": _esp(nombre="Paso de sombra", info="sale a tu espalda", tipo="tele", inicio=12, activo=4,
                        final=14, tp=7, dano=15, alcance=66, y0=-120, y1=-40, aturdir=18, empuje=4.0,
                        derriba=False, inv=8, coste=30, uso=(150, 520)),
    "kunai": _esp(nombre="Kunai", info="dos estrellas", tipo="bola", forma="estrella", inicio=8, final=18,
                  dano=7, aturdir=14, empuje=2.5, derriba=False, vel=12.0, radio=9, alturas=[108, 52], coste=25,
                  colores=("#9be7ff", "#ffffff", "#ffffff"), uso=(180, 900)),
    "terremoto": _esp(nombre="Terremoto", info="onda en el suelo", tipo="suelo", inicio=16, activo=5, final=24,
                      dano=13, alcance=190, y0=-30, y1=0, empuje=7.0, armadura=True, coste=35, uso=(0, 190),
                      pisa=True),
    "toro": _esp(nombre="Embestida de toro", info="embestida blindada", tipo="embestida", inicio=12, activo=16,
                 final=26, dano=14, alcance=74, y0=-128, y1=-10, empuje=9.0, vel=7.0, armadura=True, coste=50,
                 uso=(80, 200)),
    "rafaga": _esp(nombre="Ráfaga", info="viento que empuja", tipo="bola", forma="remolino", inicio=12, final=24,
                   dano=9, aturdir=20, empuje=11.0, derriba=False, vel=6.0, radio=22, alturas=[90], coste=30,
                   colores=("#4aa3df", "#bfe8ff", "#ffffff"), uso=(100, 900)),
    "picado": _esp(nombre="Picado", info="salto y patada", tipo="picado", post="aire", inicio=9, activo=40,
                   final=10, dano=17, alcance=54, y0=-70, y1=8, empuje=5.0, coste=35, uso=(100, 230)),
    "contra": _esp(nombre="Contra", info="guardia que devuelve", tipo="contra", inicio=2, activo=26, final=20,
                   dano=20, empuje=8.0, coste=25, uso=(0, 150)),
    "roca": _esp(nombre="Roca", info="bola pesada", tipo="bola", forma="roca", inicio=18, final=30, dano=24,
                 vel=5.0, radio=20, alturas=[90], coste=45, colores=("#7a6a5a", "#b0a090", "#e0d4c4"),
                 uso=(200, 900)),
    "ascendente": _esp(nombre="Dragón ascendente", info="puño de campeón", tipo="ascenso", inicio=3, activo=10,
                       final=26, dano=17, alcance=60, y0=-200, y1=-20, empuje=5.0, salto=17.0, avance=2.0,
                       inv=12, coste=50, antiaire=True, uso=(0, 120)),
    "aliento": _esp(nombre="Aliento de dragón", info="gran bola de fuego", tipo="bola", forma="llama", inicio=12,
                    final=24, dano=15, vel=11.0, radio=20, alturas=[100], coste=45,
                    colores=("#8a1c1c", "#ff7a2a", "#ffe27a"), uso=(200, 900)),
    "gancho": _esp(nombre="Gancho", info="paso y gancho", tipo="embestida", inicio=5, activo=8, final=18,
                   dano=15, alcance=64, y0=-125, y1=-40, empuje=6.0, vel=10.0, coste=30, uso=(90, 200)),
    "salto_lince": _esp(nombre="Salto de lince", info="salto y patada", tipo="picado", post="aire", inicio=9,
                        activo=40, final=8, dano=14, alcance=54, y0=-70, y1=8, empuje=5.0, coste=30, uso=(100, 240)),
    "lava": _esp(nombre="Bola de lava", info="bola enorme", tipo="bola", forma="llama", inicio=16, final=28,
                 dano=20, vel=6.0, radio=24, alturas=[96], coste=40, colores=("#c0392b", "#ff9f1c", "#ffe08a"),
                 uso=(200, 900)),
    "erupcion": _esp(nombre="Erupción", info="estalla a su alrededor", tipo="suelo", inicio=14, activo=6,
                     final=26, dano=16, alcance=130, y0=-34, y1=0, ambos=True, empuje=7.0, coste=40, uso=(0, 140),
                     pisa=True),
    "carambano": _esp(nombre="Carámbano", info="bola de hielo", tipo="bola", forma="llama", inicio=10, final=20,
                     dano=15, aturdir=34, empuje=3.0, derriba=False, vel=10.0, radio=14, alturas=[100], coste=30,
                     colores=("#7fd0ff", "#d8f3ff", "#ffffff"), uso=(180, 900)),
    "ventisca": _esp(nombre="Ventisca", info="giro helado", tipo="giro", inicio=8, activo=10, final=20,
                     dano=12, aturdir=40, empuje=3.0, derriba=False, alcance=100, y0=-110, y1=-10, ambos=True,
                     coste=30, uso=(0, 110)),
    "haz": _esp(nombre="Haz solar", info="rayo de luz", tipo="bola", forma="llama", inicio=10, final=20,
                dano=14, vel=14.0, radio=16, alturas=[100], coste=40, colores=("#ffb703", "#fff1a8", "#ffffff"),
                uso=(200, 900)),
    "nova": _esp(nombre="Nova", info="estallido de luz", tipo="giro", inicio=8, activo=10, final=26, dano=20,
                 alcance=112, y0=-120, y1=-10, ambos=True, empuje=8.0, coste=55, uso=(0, 120)),
}

PIEL = ["#f2c9a0", "#d9a066", "#8d5a3b", "#f5d5b8"]

# Los luchadores.
#   stats    (velocidad, fuerza, defensa, salto), de 1 a 5
#   estilo / rasgo   su estilo de combate y su poder propio (sale en la ficha)
#   pelo     peinado: pinchos, corto, coleta, mono, calvo, gorro, melena, largo
#   cuerpo   esc (tamaño) y grosores de tronco, brazo, pierna y radio de la cabeza
#   top      adorno del pecho: rayo, rayas, kimono, peto, dragon, liso
#   pantalon largo o corto
#   acc      accesorios: capa, bufanda, hombreras, vendas, brazaletes, botas, mascara, barba, gafas, cinta
#   golpes   cambios en los golpes normales (ver ATAQUES)
#   esp      sus dos especiales (ver ESPECIALES)
#   reg, furia, ganancia, chip, doble   rasgos: energía que se regenera (x), daño extra con poca vida,
#            energía extra al pegar (x), daño que pasa al bloquear, doble salto
# IMPORTANTE: el progreso guardado usa la posición en esta lista; los nuevos, siempre al final.
PERSONAJES = [
    {"id": "rayo", "nombre": "Rayo", "stats": (5, 3, 2, 3), "estilo": "Velocista",
     "rasgo": "Puños rapidísimos y la energía le sube deprisa.",
     "pelo": "pinchos", "cuerpo": dict(esc=0.96, tronco=21, brazo=8, pierna=13, cabeza=13),
     "top": "rayo", "pantalon": "corto", "acc": ["botas", "cinta"],
     "golpes": {"punio": dict(inicio=3, final=7, dano=6, alcance=60),
                "punio_ag": dict(inicio=4, final=7),
                "patada": dict(inicio=6, dano=10, alcance=80)},
     "esp": ["chispa", "relampago"], "reg": 1.6,
     "paleta": {"traje": "#f5c518", "acento": "#2f6fe4", "pelo": "#3a2a10", "piel": PIEL[0]}},
    {"id": "tigre", "nombre": "Tigre", "stats": (3, 3, 3, 3), "estilo": "Salvaje",
     "rasgo": "Furia: con poca vida pega un 25% más fuerte.",
     "pelo": "melena", "cuerpo": dict(esc=1.0, tronco=24, brazo=10, pierna=14, cabeza=13),
     "top": "rayas", "pantalon": "largo", "acc": ["vendas"],
     "golpes": {"punio": dict(dano=8), "patada_aire": dict(dano=11)},
     "esp": ["fuego", "garra"], "furia": 0.25,
     "paleta": {"traje": "#e8782a", "acento": "#2a1408", "pelo": "#3a1c0a", "piel": PIEL[1]}},
    {"id": "coral", "nombre": "Coral", "stats": (4, 3, 3, 3), "estilo": "Bailarina",
     "rasgo": "Patadas largas y fuertes, pero puños flojos.",
     "pelo": "coleta", "cuerpo": dict(esc=1.0, tronco=20, brazo=8, pierna=13, cabeza=13),
     "top": "kimono", "pantalon": "corto", "acc": ["botas", "cinta"],
     "golpes": {"punio": dict(dano=5, alcance=56), "punio_ag": dict(dano=6),
                "patada": dict(dano=15, alcance=98), "patada_ag": dict(dano=11, alcance=106),
                "patada_aire": dict(dano=13, alcance=82)},
     "esp": ["torbellino", "media_luna"],
     "paleta": {"traje": "#e0508c", "acento": "#ffffff", "pelo": "#5a2a1a", "piel": PIEL[2]}},
    {"id": "sombra", "nombre": "Sombra", "stats": (5, 4, 1, 3), "estilo": "Ninja",
     "rasgo": "Cazador: gana mucha más energía al pegar.",
     "pelo": "mono", "cuerpo": dict(esc=0.97, tronco=19, brazo=8, pierna=12, cabeza=12),
     "top": "liso", "pantalon": "largo", "acc": ["mascara", "bufanda", "vendas"],
     "golpes": {"punio": dict(inicio=3, final=7, dano=8), "patada": dict(inicio=6, final=11, dano=12),
                "punio_aire": dict(inicio=2)},
     "esp": ["paso_sombra", "kunai"], "ganancia": 2.5,
     "paleta": {"traje": "#5b3a9e", "acento": "#9be7ff", "pelo": "#0d0d18", "piel": PIEL[3]}},
    {"id": "titan", "nombre": "Titán", "stats": (2, 4, 2, 2), "estilo": "Coloso",
     "rasgo": "Armadura: su puñetazo y sus especiales no se interrumpen.",
     "pelo": "calvo", "cuerpo": dict(esc=1.12, tronco=32, brazo=13, pierna=17, cabeza=14),
     "top": "liso", "pantalon": "largo", "acc": ["barba", "hombreras", "brazaletes"],
     "golpes": {"punio": dict(inicio=10, final=16, dano=10, alcance=66, aturdir=20, empuje=5.0, armadura=True),
                "patada": dict(inicio=11, final=20, dano=14, alcance=88, empuje=8.0),
                "punio_ag": dict(dano=9), "patada_ag": dict(dano=12)},
     "esp": ["terremoto", "toro"],
     "paleta": {"traje": "#2f6a4a", "acento": "#ffe27a", "pelo": "#101810", "piel": PIEL[2]}},
    {"id": "nube", "nombre": "Nube", "stats": (3, 2, 2, 5), "estilo": "Acróbata",
     "rasgo": "Doble salto y golpes en el aire más fuertes.",
     "pelo": "gorro", "cuerpo": dict(esc=0.98, tronco=20, brazo=8, pierna=13, cabeza=13),
     "top": "liso", "pantalon": "corto", "acc": ["gafas", "bufanda"],
     "golpes": {"punio": dict(dano=6), "patada": dict(dano=9),
                "punio_aire": dict(dano=11), "patada_aire": dict(dano=15, activo=14, alcance=80)},
     "esp": ["rafaga", "picado"], "doble": True,
     "paleta": {"traje": "#4aa3df", "acento": "#ffffff", "pelo": "#3a3a55", "piel": PIEL[3]}},
    {"id": "roble", "nombre": "Roble", "stats": (3, 3, 5, 2), "estilo": "Guardián",
     "rasgo": "Muralla: bloqueando casi no pierde vida.",
     "pelo": "corto", "cuerpo": dict(esc=1.04, tronco=30, brazo=11, pierna=16, cabeza=14),
     "top": "peto", "pantalon": "largo", "acc": ["barba", "brazaletes"],
     "golpes": {"punio": dict(inicio=5, dano=9, alcance=64),
                "patada": dict(inicio=9, final=16, dano=13, aturdir=22), "punio_ag": dict(dano=8)},
     "esp": ["contra", "roca"], "chip": 0.04,
     "paleta": {"traje": "#8d5b3a", "acento": "#7bd389", "pelo": "#1a1a10", "piel": PIEL[1]}},
    {"id": "dragon", "nombre": "Dragón", "stats": (4, 4, 3, 3), "estilo": "Maestro",
     "rasgo": "Campeón: recupera energía más deprisa.",
     "pelo": "largo", "cuerpo": dict(esc=1.06, tronco=25, brazo=10, pierna=15, cabeza=13),
     "top": "dragon", "pantalon": "largo", "acc": ["capa", "brazaletes", "cinta"],
     "golpes": {"punio": dict(dano=8), "patada": dict(dano=12, alcance=88),
                "punio_ag": dict(dano=7), "patada_ag": dict(dano=10)},
     "esp": ["ascendente", "aliento"], "reg": 1.2,
     "paleta": {"traje": "#8a1c1c", "acento": "#ffb347", "pelo": "#f0f0f0", "piel": PIEL[0]}},
    {"id": "lince", "nombre": "Lince", "stats": (4, 3, 2, 4), "estilo": "Boxeadora",
     "rasgo": "Puños rápidos y fuertes, patadas flojas.",
     "pelo": "rizos", "cuerpo": dict(esc=1.0, tronco=22, brazo=9, pierna=13, cabeza=13),
     "top": "liso", "pantalon": "corto", "acc": ["guantes", "botas"],
     "golpes": {"punio": dict(inicio=3, final=7, dano=9, alcance=64), "punio_ag": dict(inicio=4, dano=8),
                "punio_aire": dict(dano=10), "patada": dict(dano=8), "patada_ag": dict(dano=7),
                "patada_aire": dict(dano=8)},
     "esp": ["gancho", "salto_lince"],
     "paleta": {"traje": "#2aa876", "acento": "#ff5a5f", "pelo": "#2a1a10", "piel": PIEL[2]}},
    {"id": "volcan", "nombre": "Volcán", "stats": (2, 4, 3, 2), "estilo": "Brasa",
     "rasgo": "Rabia: con poca vida pega un 30% más fuerte.",
     "pelo": "cresta", "cuerpo": dict(esc=1.1, tronco=31, brazo=13, pierna=17, cabeza=14),
     "top": "rayo", "pantalon": "largo", "acc": ["capa", "brazaletes"],
     "golpes": {"punio": dict(dano=10, inicio=6), "patada": dict(dano=14, inicio=9, empuje=7.0),
                "punio_ag": dict(dano=8)},
     "esp": ["lava", "erupcion"], "furia": 0.3,
     "paleta": {"traje": "#3a2a2a", "acento": "#ff7a1a", "pelo": "#ff5a1a", "piel": PIEL[1]}},
    {"id": "escarcha", "nombre": "Escarcha", "stats": (4, 3, 3, 4), "estilo": "Gélida",
     "rasgo": "Hielo: sus golpes dejan al rival aturdido más tiempo.",
     "pelo": "largo", "cuerpo": dict(esc=0.98, tronco=20, brazo=8, pierna=13, cabeza=13),
     "top": "kimono", "pantalon": "largo", "acc": ["bufanda", "botas"],
     "golpes": {"punio": dict(aturdir=24, dano=9), "patada": dict(aturdir=28, dano=13),
                "punio_ag": dict(aturdir=22), "patada_aire": dict(aturdir=26, dano=11)},
     "esp": ["carambano", "ventisca"],
     "paleta": {"traje": "#b8e6ff", "acento": "#2b6fb5", "pelo": "#e8f6ff", "piel": PIEL[3]}},
    {"id": "eclipse", "nombre": "Eclipse", "stats": (4, 4, 3, 4), "estilo": "Soberana",
     "rasgo": "Doble salto y la energía le sube muy deprisa.",
     "pelo": "rizos", "cuerpo": dict(esc=1.05, tronco=25, brazo=10, pierna=15, cabeza=13),
     "top": "dragon", "pantalon": "largo", "acc": ["capa", "hombreras", "brazaletes"],
     "golpes": {"punio": dict(dano=9), "patada": dict(dano=13, alcance=88), "patada_aire": dict(dano=12)},
     "esp": ["haz", "nova"], "doble": True, "reg": 1.4,
     "paleta": {"traje": "#1b1b2f", "acento": "#ffd166", "pelo": "#0d0d18", "piel": PIEL[2]}},
]
IDX = {p["id"]: i for i, p in enumerate(PERSONAJES)}
# Episodios de la historia que hay que superar para poder elegir a cada luchador (los demás ya vienen abiertos)
DESBLOQUEO = {"dragon": 9, "lince": 10, "volcan": 11, "escarcha": 12, "eclipse": 15}

FONDOS = [   # escenarios
    {"nombre": "Puerto al atardecer", "cielo_a": "#ff7a4d", "cielo_b": "#ffd08a", "astro": "#fff3c4",
     "edificio": "#7a4a5a", "ventana": "#ffe08a", "suelo": "#6b5a52", "linea": "#8d7a70"},
    {"nombre": "Callejón de noche", "cielo_a": "#0b1030", "cielo_b": "#2a2f6b", "astro": "#e8ecff",
     "edificio": "#151a3a", "ventana": "#ffd36a", "suelo": "#2a2c3a", "linea": "#3c3f52"},
    {"nombre": "Azotea rosa", "cielo_a": "#ff8fb3", "cielo_b": "#ffd6e6", "astro": "#ffffff",
     "edificio": "#b45a86", "ventana": "#fff0a0", "suelo": "#8a5a78", "linea": "#a8738f"},
    {"nombre": "Mercado verde", "cielo_a": "#4fb286", "cielo_b": "#cdeed6", "astro": "#fffbd0",
     "edificio": "#2f7a5a", "ventana": "#fff2a8", "suelo": "#5a6b52", "linea": "#76896b"},
    {"nombre": "Templo rojo", "cielo_a": "#3a0d12", "cielo_b": "#9c2a2a", "astro": "#ffb347",
     "edificio": "#2a0a0e", "ventana": "#ff9a3c", "suelo": "#3a2224", "linea": "#5a3436"},
    {"nombre": "Estadio nacional", "cielo_a": "#1e5fae", "cielo_b": "#9fd0ff", "astro": "#ffffff",
     "edificio": "#2d4a78", "ventana": "#fff3b0", "suelo": "#4a5568", "linea": "#718096"},
    {"nombre": "Arena mundial", "cielo_a": "#1a0b3a", "cielo_b": "#6a3fb0", "astro": "#ffd166",
     "edificio": "#2a1650", "ventana": "#ffe08a", "suelo": "#2f2547", "linea": "#5b4a85"},
]
AL_AZAR = len(FONDOS)           # "escenario al azar" en la Partida rápida

MODOS = ["Contra el bot", "1 contra 1 (dos personas)"]
NIVELES = ["Fácil", "Normal", "Difícil"]
CLAVES_NIVEL = ["facil", "normal", "dificil"]
DIF_BOT = [0.12, 0.45, 0.85]    # lo bueno que es el bot en cada nivel (0 a 1)

# La Historia. "quien": t = tú, r = el rival, n = narrador.
HISTORIA = [
    {"nombre": "Puerto al atardecer", "episodios": [
        {"rival": "nube", "titulo": "El saludo", "fondo": 0, "dif": 0.10,
         "antes": [("r", "¡Eh, forastero! Soy Nube y este puerto es mi casa."),
                   ("t", "Vengo al Torneo de la Calle. ¿Me dejas pasar?"),
                   ("r", "Primero tendrás que ganarme. ¡A luchar!")],
         "despues": [("r", "¡Vaya! Pegas fuerte para ser nuevo."),
                     ("t", "Gracias, tú también luchas muy bien."),
                     ("r", "Sigue adelante: Roble vigila el muelle.")]},
        {"rival": "roble", "titulo": "El muelle", "fondo": 0, "dif": 0.20,
         "antes": [("r", "Nadie pasa por el muelle sin hablar conmigo."),
                   ("t", "Entonces hablaremos con los puños... limpios."),
                   ("r", "Me gusta tu espíritu. ¡Empecemos!")],
         "despues": [("r", "Eres duro como una roca. Te respeto."),
                     ("t", "Tú no te quedas atrás."),
                     ("r", "Tigre manda en el puerto. Prepárate.")]},
        {"rival": "tigre", "titulo": "El jefe del puerto", "fondo": 0, "dif": 0.30,
         "antes": [("r", "Así que tú eres el que está ganando a mi gente."),
                   ("t", "Solo quiero llegar al torneo."),
                   ("r", "¡Pues el camino pasa por mis garras!")],
         "despues": [("r", "¡Increíble! Nadie me había ganado aquí."),
                     ("t", "Ha sido un gran combate."),
                     ("r", "Ve al callejón. Cuidado con Sombra: ni lo verás venir.")]},
    ]},
    {"nombre": "Callejón de noche", "episodios": [
        {"rival": "rayo", "titulo": "Luces en la oscuridad", "fondo": 1, "dif": 0.35,
         "antes": [("n", "Es de noche. Un destello recorre el callejón."),
                   ("r", "¡Soy Rayo! ¿Crees que puedes seguirme?"),
                   ("t", "Voy a intentarlo.")],
         "despues": [("r", "¡Ni mi velocidad te ha parado!"),
                     ("t", "Es cuestión de practicar."),
                     ("r", "Coral baila más adelante. ¡Cuidado con sus patadas!")]},
        {"rival": "coral", "titulo": "La bailarina", "fondo": 1, "dif": 0.45,
         "antes": [("r", "¿Bailamos? Mis patadas marcan el ritmo."),
                   ("t", "Prefiero luchar sin pisarte los pies."),
                   ("r", "¡Ja, ja! Veamos si aguantas el compás.")],
         "despues": [("r", "Qué ritmo tienes... Me has ganado."),
                     ("t", "Ha sido un gran baile."),
                     ("r", "Sombra te espera al final del callejón.")]},
        {"rival": "sombra", "titulo": "El rival invisible", "fondo": 1, "dif": 0.55,
         "antes": [("n", "Las luces se apagan. Una silueta aparece."),
                   ("r", "Soy Sombra. Ya sabía que vendrías."),
                   ("t", "Entonces no hace falta presentarse.")],
         "despues": [("r", "No te vi venir... y eso casi nunca pasa."),
                     ("t", "Hoy tampoco me has parado."),
                     ("r", "Solo queda el Templo Rojo. Dragón te espera.")]},
    ]},
    {"nombre": "El camino al Templo", "episodios": [
        {"rival": "titan", "titulo": "Fuerte como una montaña", "fondo": 3, "dif": 0.65,
         "antes": [("r", "Soy Titán. Ningún golpe me mueve."),
                   ("t", "Entonces golpearé muchas veces."),
                   ("r", "¡Ja! Inténtalo.")],
         "despues": [("r", "Hasta las montañas se mueven a veces."),
                     ("t", "Gracias por el combate."),
                     ("r", "Sombra quiere su revancha en la azotea.")]},
        {"rival": "sombra", "titulo": "Revancha en la azotea", "fondo": 2, "dif": 0.75,
         "antes": [("r", "Esta vez no me ganarás."),
                   ("t", "Eso dijiste antes."),
                   ("r", "¡Esta vez vengo en serio!")],
         "despues": [("r", "Vale, vale... eres el mejor luchador de la calle."),
                     ("t", "Aún queda el templo."),
                     ("r", "Buena suerte. La vas a necesitar.")]},
        {"rival": "dragon", "titulo": "El campeón", "fondo": 4, "dif": 0.90,
         "antes": [("n", "Las puertas del Templo Rojo se abren de golpe."),
                   ("r", "Soy Dragón, el campeón de la calle. Nadie llega hasta aquí."),
                   ("t", "Pues hoy alguien ha llegado."),
                   ("r", "¡Lo veremos!")],
         "despues": [("r", "Mi corona es tuya. Eres el nuevo campeón."),
                     ("t", "Gracias, Dragón. Ha sido un honor."),
                     ("n", "¡Campeón de la calle! Ya puedes elegir a Dragón. Pero el campeonato nacional te espera.")]},
    ]},
    {"nombre": "Campeonato nacional", "episodios": [
        {"rival": "lince", "titulo": "El estadio nacional", "fondo": 5, "dif": 0.78,
         "antes": [("n", "Las luces del Estadio Nacional te deslumbran. Empieza el campeonato."),
                   ("r", "Soy Lince, la mejor boxeadora de la liga. ¿Tú eres el campeón de la calle?"),
                   ("t", "Eso dicen. Vengo a demostrarlo."),
                   ("r", "Pues sube al ring. ¡Y no bajes la guardia!")],
         "despues": [("r", "Qué derechazo... Pasas a la siguiente ronda."),
                     ("t", "Gracias, ha sido un combate limpio."),
                     ("r", "Cuidado con Volcán: nunca se rinde.")]},
        {"rival": "volcan", "titulo": "La semifinal", "fondo": 5, "dif": 0.84,
         "antes": [("r", "Soy Volcán. Cuanto más me pegan, más fuerte me pongo."),
                   ("t", "Entonces tendré que acabar rápido."),
                   ("r", "¡Ja! ¡A ver si te da tiempo!")],
         "despues": [("r", "Me has apagado... pero con honor."),
                     ("t", "Has sido un rival increíble."),
                     ("r", "La final es contra Escarcha. Es fría como el hielo.")]},
        {"rival": "escarcha", "titulo": "La final nacional", "fondo": 5, "dif": 0.90,
         "antes": [("n", "Final del campeonato nacional. El estadio entero guarda silencio."),
                   ("r", "Soy Escarcha, campeona nacional. Nadie me hace sudar."),
                   ("t", "Pues hoy vas a entrar en calor."),
                   ("r", "¡Eso lo veremos!")],
         "despues": [("r", "Mi título ya es tuyo. Eres el nuevo campeón nacional."),
                     ("t", "Gracias, Escarcha. Ha sido un honor."),
                     ("n", "¡Campeón nacional! Ahora te espera el Campeonato Mundial.")]},
    ]},
    {"nombre": "Campeonato mundial", "episodios": [
        {"rival": "rayo", "titulo": "La clasificación", "fondo": 6, "dif": 0.85,
         "antes": [("n", "El Campeonato Mundial reúne a los mejores luchadores del planeta."),
                   ("r", "¡Rayo otra vez! Ahora vengo como campeón de velocidad."),
                   ("t", "Pues hoy tendrás que ir aún más rápido.")],
         "despues": [("r", "Increíble... ¡ni a toda velocidad te alcanzo!"),
                     ("t", "He ganado por poco."),
                     ("r", "En cuartos te espera Dragón.")]},
        {"rival": "dragon", "titulo": "La revancha del campeón", "fondo": 6, "dif": 0.90,
         "antes": [("r", "Volvemos a vernos. Ahora peleo como campeón del templo."),
                   ("t", "Esta vez no te será tan fácil."),
                   ("r", "Eso espero. ¡Demuéstramelo!")],
         "despues": [("r", "Has mejorado muchísimo. Estás listo para el último combate."),
                     ("t", "¿Contra quién?"),
                     ("r", "Contra Eclipse, la campeona del mundo. Nadie sabe de dónde viene.")]},
        {"rival": "eclipse", "titulo": "La final mundial", "fondo": 6, "dif": 0.95,
         "antes": [("n", "La arena se oscurece. Un eclipse cubre el cielo y Eclipse entra en el ring."),
                   ("r", "Soy Eclipse, campeona del mundo. Nadie ha estado nunca a mi altura."),
                   ("t", "Entonces hoy cambiará la historia."),
                   ("r", "¡Que empiece la final!")],
         "despues": [("r", "Mi corona... ahora es tuya. Eres el mejor del mundo."),
                     ("t", "Gracias, Eclipse. Hemos hecho historia."),
                     ("n", "¡CAMPEÓN MUNDIAL! Has completado toda la historia.")]},
    ]},
]
CAMPEON = {8: "¡CAMPEÓN DE LA CALLE!", 11: "¡CAMPEÓN NACIONAL!", 14: "¡CAMPEÓN MUNDIAL!"}   # al ganar ese episodio
EPISODIOS = []                   # la misma lista, plana: el episodio número "gi"
for _ci, _cap in enumerate(HISTORIA):
    for _ei, _ep in enumerate(_cap["episodios"]):
        _ep.update(gi=len(EPISODIOS), cap=_ci, num=_ei + 1)
        EPISODIOS.append(_ep)

CONTROLES = [
    {"izq": "a", "der": "d", "arr": "w", "abj": "s", "punio": "f", "patada": "g", "esp": "h"},
    {"izq": "left", "der": "right", "arr": "up", "abj": "down", "punio": "j", "patada": "k", "esp": "l"},
]


# ============================================================== UTILIDADES
def limitar(v, a, b):
    return max(a, min(b, v))


def lerp(a, b, t):
    return a + (b - a) * t


def entre(a, b, t):
    """Punto que está a la fracción t del camino de a a b."""
    return (lerp(a[0], b[0], t), lerp(a[1], b[1], t))


def mezclar(c1, c2, t):
    """Color entre c1 y c2 (t de 0 a 1). Los colores son '#rrggbb'."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def solapan(a, b):
    """True si dos rectángulos (x0, y0, x1, y1) se tocan."""
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def entrada_vacia():
    return {"izq": False, "der": False, "arr": False, "abj": False,
            "punio": False, "patada": False, "esp": False}


def color_vida(v):
    """Verde, amarillo o rojo según la vida que queda (v de 0 a 1)."""
    if v > 0.5:
        return mezclar("#ffd23f", "#3ddc5a", (v - 0.5) * 2)
    return mezclar("#ff4d4d", "#ffd23f", v * 2)


def multiplicadores(stats):
    """De los puntos (1 a 5) a lo que cambia en el combate (3 puntos = normal)."""
    vel, fuerza, defensa, salto = stats
    return {"vel": 1 + (vel - 3) * 0.05, "fuerza": 1 + (fuerza - 3) * 0.06,
            "recibe": 1 - (defensa - 3) * 0.06, "salto": 1 + (salto - 3) * 0.05}


def armar_ataques(pj):
    """Todos los golpes de un luchador: los normales con sus cambios y sus dos especiales."""
    todos = {n: dict(a, **pj["golpes"].get(n, {})) for n, a in ATAQUES.items()}
    for i, clave in enumerate(pj["esp"]):
        todos["esp%d" % (i + 1)] = dict(ESPECIALES[clave])
    return todos


def paleta_alt(p):
    """Colores cambiados (traje y acento), para cuando los dos luchadores son el mismo."""
    return dict(p, traje=p["acento"], acento=p["traje"])


def paletas_de(p1, p2):
    return p1["paleta"], (paleta_alt(p2["paleta"]) if p1 is p2 else p2["paleta"])


def ik(s, e, a, b, lado):
    """Dos huesos de largo a y b: desde s intentan llegar a e. Devuelve (codo/rodilla, mano/pie)."""
    dx, dy = e[0] - s[0], e[1] - s[1]
    d = limitar(math.hypot(dx, dy), abs(a - b) + 0.01, a + b - 0.01)
    base = math.atan2(dy, dx)
    ang = math.acos(limitar((a * a + d * d - b * b) / (2 * a * d), -1.0, 1.0))
    joint = (s[0] + a * math.cos(base + lado * ang), s[1] + a * math.sin(base + lado * ang))
    fin = (s[0] + math.cos(base) * d, s[1] + math.sin(base) * d)
    return joint, fin


def extension(l):
    """Cuánto está estirado el golpe ahora (0 = recogido, 1 = del todo estirado)."""
    a = l.at()
    if l.f < a["inicio"]:
        return 0.6 * l.f / a["inicio"]
    if l.f < a["inicio"] + a["activo"]:
        return 1.0
    return max(0.0, 1.0 - (l.f - a["inicio"] - a["activo"]) / max(1, a["final"]))


def pose(l):
    """Dónde están la cabeza, las manos y los pies del luchador (mirando a la derecha, desde los pies)."""
    e = l.estado
    bob = math.sin(l.t * 0.12) * 2.0
    p = dict(cadera=(-2, -68), hombro=(4, -108 + bob), cabeza=(8, -122 + bob),
             mano_f=(34, -106 + bob), mano_t=(22, -100 + bob), pie_f=(22, 0), pie_t=(-20, 0), dy=0.0, sx=1.0)
    if e in ("caido", "ko"):
        p.update(cadera=(0, -16), hombro=(-38, -18), cabeza=(-56, -20), mano_f=(-24, -34),
                 mano_t=(-52, -6), pie_f=(30, -10), pie_t=(36, -34))
        return p
    if e == "victoria":
        p.update(mano_f=(22, -152), mano_t=(-16, -150), pie_f=(18, 0), pie_t=(-18, 0),
                 dy=-abs(math.sin(l.t * 0.1)) * 16)
        return p
    if e == "golpeado" and not l.en_bloqueo:
        p.update(cadera=(-6, -66), hombro=(-6, -104), cabeza=(-14, -116), mano_f=(10, -88),
                 mano_t=(0, -82), pie_f=(18, 0), pie_t=(-24, 0))
        return p
    baja = l.baja()
    en_aire = l.y < SUELO - 1
    if e == "ataque":
        post = l.at()["post"]
        baja, en_aire = post == "baja", post == "aire"
    if baja:
        p.update(cadera=(0, -30), hombro=(10, -62), cabeza=(16, -76), mano_f=(38, -66), mano_t=(26, -62),
                 pie_f=(26, 0), pie_t=(-20, 0))
    elif en_aire:
        p.update(cadera=(0, -72), hombro=(4, -112), cabeza=(8, -126), mano_f=(30, -112), mano_t=(18, -104),
                 pie_f=(20, -14), pie_t=(-14, -26))
    elif e == "andar":
        fase = l.t * 0.25
        p.update(pie_f=(14 + math.sin(fase) * 20, -max(0.0, math.cos(fase)) * 8),
                 pie_t=(-14 - math.sin(fase) * 20, -max(0.0, -math.cos(fase)) * 8))
    if e == "golpeado":                      # bloqueando: los brazos delante de la cara
        if baja:
            p.update(mano_f=(30, -74), mano_t=(22, -64))
        else:
            p.update(mano_f=(26, -122), mano_t=(20, -108))
    elif e == "ataque":
        pose_ataque(l, p, l.at(), extension(l))
    return p


def pose_ataque(l, p, a, x):
    """Cambia la pose según el tipo de golpe (x = cuánto está estirado, de 0 a 1)."""
    t = a["tipo"]
    ym = (a["y0"] + a["y1"]) / 2
    hx, hy = p["hombro"]
    if t in ("punio", "tele"):
        p["hombro"] = (hx + 6 * x, hy)
        p["mano_f"] = (lerp(26, a["alcance"] * 0.92, x), lerp(p["mano_f"][1], ym, x))
    elif t == "patada":
        p["hombro"] = (hx - 8 * x, hy)
        p["cabeza"] = (p["cabeza"][0] - 8 * x, p["cabeza"][1])
        p["pie_f"] = (lerp(20, a["alcance"] * 0.92, x), lerp(p["pie_f"][1], ym, x))
    elif t == "bola":                        # las dos manos al frente
        p["mano_f"] = (lerp(20, 54, x), -102)
        p["mano_t"] = (lerp(14, 44, x), -98)
    elif t == "embestida":                   # corriendo con el cuerpo inclinado
        fase = l.t * 0.5
        p.update(cadera=(4, -62), hombro=(24, -96), cabeza=(36, -104), mano_f=(56, -98), mano_t=(46, -88),
                 pie_f=(14 + math.sin(fase) * 24, -max(0.0, math.cos(fase)) * 10),
                 pie_t=(-14 - math.sin(fase) * 24, -max(0.0, -math.cos(fase)) * 10))
    elif t == "ascenso":                     # el puño sube con las rodillas dobladas
        p.update(cadera=(0, -72), hombro=(6, -110), cabeza=(10, -124), pie_f=(14, -30), pie_t=(-10, -44),
                 mano_f=(24, lerp(-100, -178, x)), mano_t=(0, -118))
    elif t == "giro":                        # gira (se aplasta de lado) con las piernas abiertas
        p.update(mano_f=(48, -104), mano_t=(-48, -104), pie_f=(72, -72), pie_t=(-62, -70),
                 sx=math.cos(l.f * 0.9))
    elif t == "suelo":                       # puños arriba y golpe al suelo
        p.update(cadera=(0, -34), hombro=(12, -66), cabeza=(18, -80), pie_f=(26, 0), pie_t=(-22, 0),
                 mano_f=(16, lerp(-170, -6, x)), mano_t=(8, lerp(-160, -8, x)))
    elif t == "picado":                      # encogido al subir, patada en picado al bajar
        p.update(cadera=(-4, -72), hombro=(-6, -108), cabeza=(-12, -120), mano_f=(-18, -140), mano_t=(-30, -126))
        if l.f >= a["inicio"]:
            p.update(pie_f=(52, -8), pie_t=(30, -26))
        else:
            p.update(pie_f=(16, -30), pie_t=(-6, -40))
    elif t == "contra":                      # guardia baja con los brazos cruzados
        p.update(cadera=(-2, -62), hombro=(2, -100), cabeza=(6, -114), mano_f=(28, -116), mano_t=(18, -100),
                 pie_f=(26, 0), pie_t=(-24, 0))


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


def esta_desbloqueado(i, superados):
    """True si el luchador número i ya se puede elegir (con tantos episodios superados)."""
    return superados >= DESBLOQUEO.get(PERSONAJES[i]["id"], 0)


def datos_nuevos():
    return {"version": 2, "personaje": 1, "perfectos": 0,
            "infinito": {"mejor": 0, "partidas": 0, "victorias": 0},
            "rapida": {"modo": 0, "rival": 0, "escenario": 0, "dificultad": 1,
                       "vs_bot": {k: {"ganadas": 0, "perdidas": 0} for k in CLAVES_NIVEL},
                       "humano": {"partidas": 0, "gana_j1": 0, "gana_j2": 0}},
            "historia": {"superados": 0, "completada": 0, "derrotas": 0}}


def entero(v):
    return v if type(v) is int and v >= 0 else 0


def dic(v):
    return v if isinstance(v, dict) else {}


def indice(v, defecto, tope):
    return v if type(v) is int and 0 <= v < tope else defecto


def limpiar_datos(leido):
    """Mezcla lo leído con los valores por defecto, sin fiarse de lo que haya en el archivo.
    También sabe leer lo guardado por la versión anterior (modo arcade y 2 jugadores)."""
    datos = datos_nuevos()
    leido = dic(leido)
    datos["personaje"] = indice(leido.get("personaje"), datos["personaje"], len(PERSONAJES))
    datos["perfectos"] = entero(leido.get("perfectos"))
    r, dr = dic(leido.get("rapida")), datos["rapida"]
    dr["modo"] = indice(r.get("modo"), 0, len(MODOS))
    dr["rival"] = indice(r.get("rival"), 0, len(PERSONAJES))
    dr["escenario"] = indice(r.get("escenario"), 0, len(FONDOS) + 1)
    dr["dificultad"] = indice(r.get("dificultad"), 1, len(NIVELES))
    for k in CLAVES_NIVEL:
        e = dic(dic(r.get("vs_bot")).get(k))
        dr["vs_bot"][k] = {"ganadas": entero(e.get("ganadas")), "perdidas": entero(e.get("perdidas"))}
    for k in dr["humano"]:
        dr["humano"][k] = entero(dic(r.get("humano")).get(k))
    if entero(leido.get("version")) < 2 and r.get("escenario") == 5:      # "al azar" tenía el número 5
        dr["escenario"] = AL_AZAR
    for k in datos["infinito"]:
        datos["infinito"][k] = entero(dic(leido.get("infinito")).get(k))
    h, dh = dic(leido.get("historia")), datos["historia"]
    for k in dh:
        dh[k] = entero(h.get(k))
    if "arcade" in leido and "historia" not in leido:           # guardado de la versión anterior
        viejo = dic(leido["arcade"])
        dh["superados"] = len(EPISODIOS) if entero(viejo.get("campeon")) else entero(viejo.get("desbloqueada")) * 2
        dh["completada"] = entero(viejo.get("campeon"))
        dh["derrotas"] = entero(viejo.get("derrotas"))
        datos["perfectos"] = entero(viejo.get("perfectos"))
        dr["dificultad"] = indice(leido.get("dificultad"), 1, len(NIVELES))
        for k in dr["humano"]:
            dr["humano"][k] = entero(dic(leido.get("dos_jugadores")).get(k))
    dh["superados"] = min(dh["superados"], len(EPISODIOS))
    if not esta_desbloqueado(datos["personaje"], dh["superados"]):       # nadie elegido sin desbloquear
        datos["personaje"] = 1
    if not esta_desbloqueado(dr["rival"], dh["superados"]):
        dr["rival"] = 0
    return datos


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            leido = json.load(f)
        return leido if isinstance(leido, dict) else {}
    except (OSError, ValueError):
        return {}                       # la primera vez no hay archivo


def cargar_datos(ruta):
    return limpiar_datos(leer_json(ruta).get("lucha"))


def guardar_datos(ruta, datos):
    """Guarda sin romper nada: escribe en .tmp y luego lo cambia de golpe (os.replace).
    Respeta lo que otros juegos hayan guardado en el mismo archivo."""
    try:
        todo = leer_json(ruta)
        todo["lucha"] = datos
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
class Proyectil:
    """Una bola (o estrella, o roca...) lanzada con un especial. Los datos vienen del especial."""

    def __init__(self, dueno, x, y, direccion, datos):
        self.dueno = dueno
        self.datos = datos
        self.x, self.y = float(x), float(y)
        self.vx = direccion * datos["vel"]
        self.radio = datos["radio"]
        self.vivo = True
        self.t = 0

    def caja(self):
        r = self.radio
        return (self.x - r, self.y - r, self.x + r, self.y + r)


class Luchador:
    """Un luchador: su cuerpo, su estado y lo que hace con las teclas que le llegan."""

    def __init__(self, idx, pj, paleta):
        self.idx = idx
        self.pj = pj                        # el personaje (nombre, stats, estilo...)
        self.paleta = paleta
        m = multiplicadores(pj["stats"])
        self.vel, self.fuerza, self.recibe, self.salto = m["vel"], m["fuerza"], m["recibe"], m["salto"]
        self.ataques = armar_ataques(pj)    # sus golpes y sus dos especiales
        self.reg = pj.get("reg", 1.0)       # rasgos del estilo
        self.furia = pj.get("furia", 0.0)
        self.ganancia = pj.get("ganancia", 1.0)
        self.chip = pj.get("chip", 0.15)
        self.doble = pj.get("doble", False)
        self.reiniciar(0, 1)

    def reiniciar(self, x, cara):
        self.x, self.y = float(x), float(SUELO)
        self.vx = self.vy = self.empuje = 0.0
        self.cara = cara                    # 1 = mira a la derecha, -1 = a la izquierda
        self.vida = VIDA
        self.vida_vis = float(VIDA)         # la barra roja que baja despacio
        self.energia = float(ENERGIA_INICIAL)
        self.estado = "quieto"              # quieto, andar, agachado, salto, ataque, golpeado, caido, ko, victoria
        self.t = 0
        self.ataque = None                  # el nombre del golpe (clave de self.ataques)
        self.f = 0                          # paso del golpe en el que va
        self.golpeo = False                 # el golpe actual ya ha pegado
        self.lanza = None                   # toca lanzar las bolas de este especial
        self.eventos = []                   # efectos que pide el golpe (ondas, humo...)
        self.inv = 0                        # pasos que quedan de invencibilidad
        self.saltos_aire = 0                # saltos extra gastados (doble salto)
        self.arr_ant = self.arr_nueva = False
        self.aturdido = 0
        self.en_bloqueo = False
        self.postura_baja = False
        self.bloqueando = False
        self.buffer = None                  # golpe pedido que espera su turno: [tipo, pasos que le quedan]
        self.bolas = 0
        self.gano = False
        self.destello = 0
        self.tumbado = False

    # ---------------------------------------------------------- consultas
    def at(self):
        """Los datos del golpe que está haciendo."""
        return self.ataques[self.ataque]

    def potencia(self):
        """La fuerza de sus golpes ahora (con poca vida, la furia la sube)."""
        return self.fuerza * (1 + self.furia if self.vida <= VIDA * 0.3 else 1)

    def baja(self):
        if self.estado == "agachado":
            return True
        if self.estado == "ataque":
            return self.at()["post"] == "baja"
        return self.estado == "golpeado" and self.en_bloqueo and self.postura_baja

    def haciendo(self, tipo):
        return self.estado == "ataque" and self.at()["tipo"] == tipo

    def invisible(self):
        """True mientras el paso de sombra lo tiene escondido."""
        return self.haciendo("tele") and 2 <= self.f < self.at()["tp"]

    def contra_activa(self):
        return self.haciendo("contra") and self.at()["inicio"] <= self.f < self.at()["inicio"] + self.at()["activo"]

    def armadura_activa(self):
        if self.estado != "ataque":
            return False
        a = self.at()
        return bool(a.get("armadura")) and self.f < a["inicio"] + a["activo"]

    def caja_cuerpo(self):
        alto = ALTO_BAJO if self.baja() else ALTO_PIE
        return (self.x - MEDIO_CUERPO, self.y - alto, self.x + MEDIO_CUERPO, self.y)

    def caja_ataque(self):
        """El rectángulo que pega ahora mismo (o None)."""
        if self.ataque is None or self.golpeo:
            return None
        a = self.at()
        if a["tipo"] in ("bola", "contra") or not (a["inicio"] <= self.f < a["inicio"] + a["activo"]):
            return None
        if a.get("ambos"):                  # el giro pega delante y detrás
            x0, x1 = self.x - a["alcance"], self.x + a["alcance"]
        else:
            x0, x1 = self.x + self.cara * 10, self.x + self.cara * a["alcance"]
        return (min(x0, x1), self.y + a["y0"], max(x0, x1), self.y + a["y1"])

    # ---------------------------------------------------------- cada paso
    def actualizar(self, ent, rival):
        self.t += 1
        if self.destello > 0:
            self.destello -= 1
        if self.inv > 0:
            self.inv -= 1
        self.energia = min(100.0, self.energia + REGEN_ENERGIA * self.reg)
        if self.vida_vis > self.vida:
            self.vida_vis = max(float(self.vida), self.vida_vis - 0.35)
        if self.buffer:
            self.buffer[1] -= 1
            if self.buffer[1] <= 0:
                self.buffer = None
        for k in ("punio", "patada", "esp"):
            if ent[k]:
                self.buffer = [k, 8]
        self.arr_nueva = ent["arr"] and not self.arr_ant     # "arriba" recién pulsado (doble salto)
        self.arr_ant = ent["arr"]

        e = self.estado
        if e == "ko":
            self.fisica()
            return
        if e == "caido":
            self.fisica()
            if self.tumbado:
                self.aturdido -= 1
                if self.aturdido <= 0:
                    self.estado, self.tumbado = "quieto", False
            return
        if self.gano and self.y >= SUELO and e in ("quieto", "andar", "agachado", "salto"):
            self.estado, self.vx = "victoria", 0.0
            e = "victoria"
        if e == "victoria":
            self.fisica()
            return
        if e == "golpeado":
            self.aturdido -= 1
            if self.aturdido <= 0:
                self.estado, self.en_bloqueo = "quieto", False
        elif e == "ataque":
            self.avanzar_ataque(rival)
        else:
            self.control(ent, rival)
        self.fisica()

    def control(self, ent, rival):
        suelo = self.y >= SUELO
        dx = (1 if ent["der"] else 0) - (1 if ent["izq"] else 0)
        if suelo:
            if rival.x != self.x:
                self.cara = 1 if rival.x > self.x else -1
            self.bloqueando = dx == -self.cara and dx != 0       # ir hacia atrás = protegerse
            if ent["abj"]:
                self.estado, self.vx = "agachado", 0.0
            elif ent["arr"]:
                self.vy, self.vx, self.estado = -V_SALTO * self.salto, dx * VEL_SALTO * self.vel, "salto"
                self.bloqueando = False
            else:
                self.vx = dx * VEL_ANDAR * self.vel
                self.estado = "andar" if dx else "quieto"
        else:
            self.bloqueando = False
            self.estado = "salto"
            if self.doble and self.arr_nueva and self.saltos_aire < 1:      # doble salto
                self.saltos_aire += 1
                self.vy = -V_SALTO * self.salto * 0.85
                self.vx = dx * VEL_SALTO * self.vel
                self.eventos.append(self.evento("anillo", dur=10, y=self.y - 6))
        if self.buffer and (not suelo or self.estado != "salto"):   # (si acaba de saltar, espera al aire)
            self.intentar_ataque(ent["abj"])

    def evento(self, tipo, dur=12, x=None, y=None):
        """Un efecto para dibujar (lo recoge el Combate)."""
        return {"x": self.x if x is None else x, "y": self.y - 40 if y is None else y, "t": 0,
                "tipo": tipo, "rot": random.random(), "dur": dur, "cara": self.cara}

    def intentar_ataque(self, agachado):
        tipo = self.buffer[0]
        suelo = self.y >= SUELO
        inv = 0
        if tipo == "esp":                   # especial 1, o el 2 si está agachado
            nombre = "esp2" if agachado else "esp1"
            e = self.ataques[nombre]
            if not suelo or self.energia < e["coste"] or (e["tipo"] == "bola" and self.bolas > 0):
                self.buffer = None
                return
            self.energia -= e["coste"]
            inv = e.get("inv", 0)
        elif not suelo:
            nombre = tipo + "_aire"
        elif agachado:
            nombre = tipo + "_ag"
        else:
            nombre = tipo
        self.ataque, self.f, self.golpeo, self.lanza = nombre, 0, False, None
        self.estado, self.buffer, self.bloqueando = "ataque", None, False
        self.inv = max(self.inv, inv)
        if suelo:
            self.vx = 0.0

    def avanzar_ataque(self, rival):
        a = self.at()
        t = a["tipo"]
        self.f += 1
        if self.y >= SUELO:
            self.vx = 0.0
        if t == "bola":
            if self.f == a["inicio"]:
                self.lanza = self.ataque
        elif t == "embestida":
            if a["inicio"] <= self.f < a["inicio"] + a["activo"] and not self.golpeo:
                self.vx = self.cara * a["vel"] * self.vel
                if self.f % 3 == 0:
                    self.eventos.append(self.evento("vel", dur=8))
        elif t == "ascenso":
            if self.f == a["inicio"]:
                self.vy, self.vx = -a["salto"] * self.salto, self.cara * a["avance"]
                self.eventos.append(self.evento("anillo", dur=10, y=self.y - 20))
        elif t == "giro":
            if self.f == a["inicio"]:
                self.eventos.append(self.evento("anillo", dur=14))
        elif t == "suelo":
            if self.f == a["inicio"]:
                self.eventos.append(self.evento("onda", dur=16, y=self.y))
        elif t == "picado":
            if self.f == 1:                 # primero sube hacia delante...
                self.vy, self.vx = -17.0 * self.salto, self.cara * 7.0 * self.vel
            elif self.f == a["inicio"]:     # ...y luego cae en diagonal
                self.vy, self.vx = 13.0, self.cara * 8.0 * self.vel
        elif t == "tele":
            if self.f == 2:
                self.eventos.append(self.evento("humo", dur=14))
            elif self.f == a["tp"]:
                self.teletransporte(rival)
                self.eventos.append(self.evento("humo", dur=14))
        if self.f >= a["inicio"] + a["activo"] + a["final"]:
            self.terminar_ataque()

    def teletransporte(self, rival):
        """Sale por la espalda del rival (o delante, si lo tiene contra la pared)."""
        lado = 1 if rival.x >= self.x else -1
        nx = rival.x + lado * 62
        if nx < MARGEN + 10 or nx > ANCHO - MARGEN - 10:
            nx = rival.x - lado * 62
        self.x = limitar(nx, MARGEN, ANCHO - MARGEN)
        if rival.x != self.x:
            self.cara = 1 if rival.x > self.x else -1

    def terminar_ataque(self):
        self.ataque = None
        self.estado = "quieto" if self.y >= SUELO else "salto"

    def contra_lograda(self):
        """Paró un golpe con la guardia: pasa directo a la parte final del movimiento."""
        a = self.at()
        self.f = a["inicio"] + a["activo"]
        self.destello = 0

    def fisica(self):
        self.x += self.vx + self.empuje
        self.empuje *= 0.88
        if abs(self.empuje) < 0.1:
            self.empuje = 0.0
        if self.y < SUELO or self.vy < 0:
            self.vy += GRAVEDAD
            self.y += self.vy
            if self.y >= SUELO:
                self.y, self.vy = float(SUELO), 0.0
                self.aterrizar()
        self.x = limitar(self.x, MARGEN, ANCHO - MARGEN)

    def aterrizar(self):
        self.saltos_aire = 0
        if self.estado == "salto":
            self.estado, self.vx = "quieto", 0.0
        elif self.estado == "ataque":
            a = self.at()
            if a["tipo"] == "picado":       # el picado acaba con una pausa al caer
                self.f = max(self.f, a["inicio"] + a["activo"])
                self.vx = 0.0
            elif a["post"] == "aire" or a["tipo"] == "ascenso":
                self.terminar_ataque()
                self.vx = 0.0
        elif self.estado == "caido" and not self.tumbado:
            self.tumbado, self.aturdido, self.vx = True, 45, 0.0
            self.empuje *= 0.4
        elif self.estado == "ko":
            self.vx = 0.0
            self.empuje *= 0.4

    # ---------------------------------------------------------- recibir un golpe
    def recibir(self, dano, aturdir, empuje, derriba, direccion):
        """direccion: hacia dónde sale empujado (1 = derecha).
        Devuelve 'golpe', 'bloqueo', 'contra' (paró el golpe con la guardia) o None."""
        if self.inv > 0 or self.estado in ("caido", "ko"):
            return None
        if self.contra_activa():
            return "contra"
        if self.armadura_activa() and self.vida - dano > 0:          # la armadura aguanta sin moverse
            self.vida -= max(1, round(dano * ARMADURA))
            self.destello = 8
            return "golpe"
        en_suelo = self.y >= SUELO
        libre = self.estado in ("quieto", "andar", "agachado") or (self.estado == "golpeado" and self.en_bloqueo)
        if en_suelo and self.bloqueando and libre:
            self.postura_baja = self.estado == "agachado" or (self.estado == "golpeado" and self.postura_baja)
            self.vida = max(1, self.vida - max(1, round(dano * self.chip)))      # bloqueando casi no duele
            self.estado, self.en_bloqueo, self.aturdido = "golpeado", True, 11
            self.vx, self.empuje = 0.0, direccion * empuje * 1.4
            self.ataque, self.buffer = None, None
            return "bloqueo"
        self.vida -= dano
        self.bloqueando = self.en_bloqueo = False
        self.ataque, self.buffer, self.lanza = None, None, None
        self.destello = 10
        self.vx = 0.0
        if self.vida <= 0:
            self.vida, self.estado = 0, "ko"
            self.vy, self.empuje = -10.0, direccion * 10.0
        elif derriba or not en_suelo:
            self.estado, self.tumbado = "caido", False
            self.vy, self.empuje = -9.0, direccion * (empuje + 3)
        else:
            self.estado, self.aturdido = "golpeado", aturdir
            self.empuje = direccion * empuje
        return "golpe"


class IA:
    """El cerebro del bot: cada pocos pasos decide qué hacer y lo hace "pulsando teclas"."""

    def __init__(self, dif):
        self.reaccion = int(30 - 20 * dif)          # cuanto más difícil, menos tarda en reaccionar
        self.p_bloqueo = 0.2 + 0.6 * dif
        self.p_ataque = 0.35 + 0.45 * dif
        self.p_especial = 0.08 + 0.25 * dif
        self.plan = None
        self.restante = 0
        self.nuevo = False

    def entrada(self, yo, rival, bolas):
        if self.restante <= 0:
            self.decidir(yo, rival, bolas)
        self.restante -= 1
        ent = entrada_vacia()
        p = self.plan
        if p is None:
            return ent
        m = p["mov"] * yo.cara                      # +1 = hacia el rival
        ent["der"], ent["izq"] = m > 0, m < 0
        ent["abj"] = p["abj"]
        ent["arr"] = p["arr"] and self.nuevo
        if self.nuevo and p["ataque"]:
            ent[p["ataque"]] = True
        self.nuevo = False
        if (yo.doble and yo.estado == "salto" and yo.saltos_aire < 1 and yo.vy > 1      # doble salto
                and abs(rival.x - yo.x) < 300 and random.random() < 0.03):
            ent["arr"] = True
        return ent

    def especial(self, yo, rival, d):
        """El especial (1 o 2) que le viene bien ahora mismo, o None."""
        buenos = []
        for n in (1, 2):
            e = yo.ataques["esp%d" % n]
            if yo.energia < e["coste"] or (e["tipo"] == "bola" and yo.bolas > 0):
                continue
            if not e["uso"][0] <= d <= e["uso"][1]:
                continue
            if e.get("pisa") and rival.y < SUELO - 5:               # la onda del suelo no alcanza a quien salta
                continue
            if e["tipo"] == "contra" and rival.estado != "ataque":  # la guardia es para cuando te van a pegar
                continue
            buenos.append(n)
        for n in buenos:                                            # contra el que salta, el antiaéreo
            if yo.ataques["esp%d" % n].get("antiaire") and rival.estado == "salto":
                return n
        return random.choice(buenos) if buenos else None

    def decidir(self, yo, rival, bolas):
        d = abs(rival.x - yo.x)
        r = random.random()
        plan = dict(mov=0, abj=False, arr=False, ataque=None)
        dur = self.reaccion + random.randint(0, 10)
        bola_cerca = any(b.dueno != yo.idx and abs(b.x - yo.x) < 260 and b.vx * (yo.x - b.x) > 0 for b in bolas)
        n = None                                    # el especial elegido (si lo hay)
        if bola_cerca:                              # esquivar o aguantar la bola
            if r < 0.4:
                plan.update(arr=True, mov=1)
            elif r < 0.7:
                plan.update(abj=True)
            else:
                plan.update(mov=-1)
            dur = 25
        elif rival.estado == "ataque" and rival.at()["tipo"] != "bola" and d < 140 and random.random() < self.p_bloqueo:
            n = self.especial(yo, rival, d) if random.random() < self.p_especial * 2 else None
            if not n:
                plan.update(mov=-1, abj=random.random() < 0.3)
                dur = 14
        elif rival.estado == "salto" and d < 140 and random.random() < self.p_ataque:
            n = self.especial(yo, rival, d) if random.random() < 0.6 else None
            if not n:
                plan.update(ataque="punio")         # bajarlo del aire
        elif d > 260:
            n = self.especial(yo, rival, d) if r < self.p_especial * 2 else None
            if not n:
                if r < 0.85:
                    plan.update(mov=1)
                else:
                    plan.update(arr=True, mov=1)
        elif d > 110:
            n = self.especial(yo, rival, d) if 0.5 <= r < 0.5 + self.p_especial * 1.5 else None
            if n:
                pass
            elif r < 0.5:
                plan.update(mov=1)
            elif r < 0.75 and d < 118:
                plan.update(abj=True, ataque="patada")
            else:
                plan.update(mov=random.choice([0, 1]))
        else:
            n = self.especial(yo, rival, d) if random.random() < self.p_especial else None
            if n:
                pass
            elif r < self.p_ataque:
                golpe = random.choice(["punio", "punio", "patada", "punio_ag", "barrida"])
                if golpe == "barrida":
                    plan.update(abj=True, ataque="patada")
                elif golpe == "punio_ag":
                    plan.update(abj=True, ataque="punio")
                else:
                    plan.update(ataque=golpe)
            elif r < self.p_ataque + 0.2:
                plan.update(mov=-1)
                dur = 20
            elif random.random() < 0.5:
                plan.update(mov=-1)
        if n:                                       # 1 = especial normal, 2 = agachado + especial
            plan.update(ataque="esp", abj=(n == 2))
        self.plan, self.restante, self.nuevo = plan, dur, True


class Combate:
    """Un combate completo: rondas, golpes, bolas de energía, reloj. No sabe nada de dibujar."""

    def __init__(self, nombres, pjs, paletas, ias, rondas=RONDAS_PARA_GANAR):
        self.rondas = rondas                        # rondas que hay que ganar (el modo infinito usa 1)
        self.nombres = nombres
        self.ias = ias                              # una IA por luchador (None si lo maneja una persona)
        self.lu = [Luchador(0, pjs[0], paletas[0]), Luchador(1, pjs[1], paletas[1])]
        self.victorias = [0, 0]
        self.perfectos = [0, 0]
        self.ronda = 1
        self.fin = False
        self.ganador = None
        self.nueva_ronda()

    def nueva_ronda(self):
        self.lu[0].reiniciar(300, 1)
        self.lu[1].reiniciar(660, -1)
        self.bolas = []
        self.efectos = []
        self.reloj = TIEMPO_RONDA * FPS
        self.fase = "intro"                         # intro, pelea, fin_ronda
        self.t_fase = 0
        self.parada = 0
        self.motivo = ""
        self.ganador_ronda = None
        self.perfecto = False

    def segundos(self):
        return max(0, -(-self.reloj // FPS))

    def paso(self, ents):
        """Avanza 1/60 de segundo. ents: la entrada de cada luchador (None = la decide la IA)."""
        if self.parada > 0:
            self.parada -= 1
            self.envejecer_efectos()
            return
        self.t_fase += 1
        a, b = self.lu
        if self.fase == "pelea":
            e = [ents[i] if ents[i] is not None else self.ias[i].entrada(self.lu[i], self.lu[1 - i], self.bolas)
                 for i in (0, 1)]
        else:
            e = [entrada_vacia(), entrada_vacia()]
        a.actualizar(e[0], b)
        b.actualizar(e[1], a)
        self.recoger_eventos()
        self.lanzar_bolas()
        self.mover_bolas()
        self.separar()
        if self.fase == "pelea":
            self.resolver_golpes()
            self.reloj -= 1
            self.comprobar_fin()
        elif self.fase == "intro":
            if self.t_fase >= 150:
                self.fase, self.t_fase = "pelea", 0
        elif self.t_fase >= 190:
            self.cerrar_ronda()
        self.envejecer_efectos()

    # ---------------------------------------------------------- bolas y efectos
    def recoger_eventos(self):
        for l in self.lu:
            self.efectos.extend(l.eventos)
            l.eventos.clear()

    def lanzar_bolas(self):
        for l in self.lu:
            if l.lanza:
                datos = l.ataques[l.lanza]
                l.lanza = None
                for altura in datos["alturas"]:
                    self.bolas.append(Proyectil(l.idx, l.x + l.cara * 46, l.y - altura, l.cara, datos))

    def mover_bolas(self):
        for b in self.bolas:
            b.x += b.vx
            b.t += 1
            if b.x < -40 or b.x > ANCHO + 40:
                b.vivo = False
        for i, b in enumerate(self.bolas):          # dos bolas que chocan se anulan
            for c in self.bolas[i + 1:]:
                if b.vivo and c.vivo and b.dueno != c.dueno and solapan(b.caja(), c.caja()):
                    b.vivo = c.vivo = False
                    self.efectos.append({"x": (b.x + c.x) / 2, "y": b.y, "t": 0, "tipo": "choque", "rot": 0.3})
        self.bolas = [b for b in self.bolas if b.vivo]
        for l in self.lu:
            l.bolas = sum(1 for b in self.bolas if b.dueno == l.idx)

    # ---------------------------------------------------------- choques entre luchadores
    def separar(self):
        a, b = self.lu
        if abs(a.y - b.y) >= 110:                   # uno salta por encima del otro
            return
        ancho = MEDIO_CUERPO * 2
        dx = b.x - a.x
        if abs(dx) >= ancho:
            return
        sentido = 1 if dx > 0 else (-1 if dx < 0 else -a.cara)
        sobra = ancho - abs(dx)
        a.x -= sentido * sobra / 2
        b.x += sentido * sobra / 2
        a.x, b.x = limitar(a.x, MARGEN, ANCHO - MARGEN), limitar(b.x, MARGEN, ANCHO - MARGEN)
        if abs(b.x - a.x) < ancho - 0.5:            # alguno está contra la pared
            if a.x <= MARGEN or a.x >= ANCHO - MARGEN:
                b.x = limitar(a.x + sentido * ancho, MARGEN, ANCHO - MARGEN)
            else:
                a.x = limitar(b.x - sentido * ancho, MARGEN, ANCHO - MARGEN)

    # ---------------------------------------------------------- golpes
    def resolver_golpes(self):
        a, b = self.lu
        golpes = []
        for atq, dfn in ((a, b), (b, a)):           # primero se mira quién pega, luego se aplica
            caja = atq.caja_ataque()
            if caja and dfn.inv <= 0 and solapan(caja, dfn.caja_cuerpo()):
                at = atq.at()
                atq.golpeo = True
                golpes.append((atq, dfn, at, atq.y + (at["y0"] + at["y1"]) / 2))
        for atq, dfn, at, y in golpes:
            x = dfn.x - atq.cara * MEDIO_CUERPO
            self.aplicar(atq, dfn, at, atq.cara, x, y)
        for bola in self.bolas:
            dfn = self.lu[1 - bola.dueno]
            if bola.vivo and dfn.inv <= 0 and solapan(bola.caja(), dfn.caja_cuerpo()):
                bola.vivo = False
                self.aplicar(self.lu[bola.dueno], dfn, bola.datos, 1 if bola.vx > 0 else -1, bola.x, bola.y, True)

    def aplicar(self, atq, dfn, at, direccion, x, y, proyectil=False):
        dano = max(1, round(at["dano"] * atq.potencia() * dfn.recibe))      # la fuerza y la defensa de cada uno
        res = dfn.recibir(dano, at["aturdir"], at["empuje"], at["derriba"], direccion)
        if res is None:
            return
        if res == "contra":
            self.contraatacar(atq, dfn, proyectil)
            return
        atq.energia = min(100.0, atq.energia + (8 if res == "golpe" else 3) * atq.ganancia)
        if res == "golpe":
            dfn.energia = min(100.0, dfn.energia + 5)
        self.efectos.append({"x": x, "y": y, "t": 0, "tipo": res, "rot": random.random()})
        self.parada = PARADA_KO if dfn.estado == "ko" else PARADA_GOLPE

    def contraatacar(self, atq, dfn, proyectil):
        """dfn paró el golpe con su guardia: si era un golpe de cerca, se lo devuelve; si era una bola, la apaga."""
        e = dfn.at()
        dfn.energia = min(100.0, dfn.energia + 12)
        self.efectos.append({"x": dfn.x + dfn.cara * 30, "y": dfn.y - 90, "t": 0, "tipo": "contra", "rot": 0.0,
                             "dur": 16})
        if not proyectil:
            dano = max(1, round(e["dano"] * dfn.potencia() * atq.recibe))
            atq.recibir(dano, 0, e["empuje"], True, dfn.cara)
            self.efectos.append({"x": atq.x, "y": atq.y - 70, "t": 0, "tipo": "golpe", "rot": random.random()})
        dfn.contra_lograda()
        self.parada = PARADA_GOLPE

    def envejecer_efectos(self):
        for ef in self.efectos:
            ef["t"] += 1
        self.efectos = [ef for ef in self.efectos if ef["t"] < ef.get("dur", 12)]

    # ---------------------------------------------------------- rondas
    def comprobar_fin(self):
        a, b = self.lu
        ko_a, ko_b = a.vida <= 0, b.vida <= 0
        if not (ko_a or ko_b or self.reloj <= 0):
            return
        if ko_a and ko_b:
            ganador, motivo = None, "¡DOBLE K.O.!"
        elif ko_a or ko_b:
            ganador, motivo = (1 if ko_a else 0), "¡K.O.!"
        else:
            motivo = "¡TIEMPO!"
            ganador = 0 if a.vida > b.vida else (1 if b.vida > a.vida else None)
            if ganador is None:
                motivo = "¡EMPATE!"
        self.fase, self.t_fase, self.motivo, self.ganador_ronda = "fin_ronda", 0, motivo, ganador
        if ganador is not None:
            self.victorias[ganador] += 1
            self.lu[ganador].gano = True
            self.perfecto = self.lu[ganador].vida >= VIDA
            if self.perfecto:
                self.perfectos[ganador] += 1

    def cerrar_ronda(self):
        if max(self.victorias) >= self.rondas:
            self.fin = True
            self.ganador = 0 if self.victorias[0] > self.victorias[1] else 1
            return
        if self.ganador_ronda is not None:          # si hubo empate, se repite la ronda
            self.ronda += 1
        self.nueva_ronda()


# ============================================================== EL JUEGO (ventana, menús, teclado y dibujo)
class Juego:
    def __init__(self, usuario):
        self.usuario = usuario
        self.ruta = ruta_partida(usuario)
        self.datos = cargar_datos(self.ruta)

        self.root = tk.Tk()
        self.root.title("Lucha callejera")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=ANCHO, height=ALTO, bg=FONDO_MENU, highlightthickness=0)
        self.canvas.pack()

        self.estado = "menu"        # menu, rapida, historia, dialogo, juego, pausa, resultado
        self.modo = "bot"           # el combate de ahora: bot, humano o historia
        self.volver = "rapida"      # a dónde se vuelve al dejar el combate
        self.pjs = (None, None)
        self.gi = 0                 # episodio de la historia que se está jugando
        self.cap = 0                # capítulo que se ve en la pantalla de la historia
        self.combate = None
        self.dialogo = None
        self.items = []             # botones de la pantalla: {caja, accion, selector, activo}
        self.foco = 0               # el botón marcado (con el ratón o con las flechas)
        self.botones_res = []       # botones de la pantalla de resultado
        self.texto_resultado = ""
        self.fondo_idx = None
        self.racha = 0              # modo infinito: victorias seguidas, rival y escenario de la pelea
        self.inf_rival = self.inf_fondo = None
        self.teclas = set()         # teclas pulsadas ahora
        self.nuevas = set()         # teclas recién pulsadas (para los golpes)
        self.pendientes = {}        # soltar-tecla que espera (en Linux las teclas repiten)

        self.root.bind("<KeyPress>", self.al_tecla)
        self.root.bind("<KeyRelease>", self.al_soltar_tecla)
        self.root.bind("<FocusOut>", self.al_perder_foco)
        self.canvas.bind("<Motion>", self.al_mover)
        self.canvas.bind("<ButtonPress-1>", self.al_pulsar)
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.centrar()
        self.ir_a("menu")
        self.proximo = time.monotonic()
        self.bucle()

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

    # ---------------------------------------------------------- bucle: 60 pasos por segundo
    def bucle(self):
        if self.estado == "juego":
            self.actualizar()
            if self.estado == "juego":
                self.dibujar()
        self.proximo += 1.0 / FPS
        espera = int((self.proximo - time.monotonic()) * 1000)
        if espera < -100:                       # si vamos muy tarde, no intentamos recuperar
            self.proximo = time.monotonic()
        self.root.after(max(1, espera), self.bucle)

    # ---------------------------------------------------------- lógica de la partida
    def actualizar(self):
        cb = self.combate
        ents = [self.entrada_humana(0), self.entrada_humana(1) if self.modo == "humano" else None]
        consumir = cb.parada == 0                # durante la parada del golpe se guardan las pulsaciones
        cb.paso(ents)
        if consumir:
            self.nuevas.clear()
        if cb.fin:
            self.terminar_partida()

    def entrada_humana(self, i):
        mapas = [CONTROLES[i]] if self.modo == "humano" else CONTROLES
        ent = entrada_vacia()
        for m in mapas:
            for k in ("izq", "der", "arr", "abj"):
                if m[k] in self.teclas:
                    ent[k] = True
            for k in ("punio", "patada", "esp"):
                if m[k] in self.nuevas:
                    ent[k] = True
        if ent["izq"] and ent["der"]:
            ent["izq"] = ent["der"] = False
        return ent

    def iniciar_combate(self, modo, p1, p2, fondo, ia, volver, rondas=RONDAS_PARA_GANAR):
        """modo: 'bot', 'humano', 'historia' o 'infinito'."""
        self.modo, self.volver, self.pjs = modo, volver, (p1, p2)
        n1, n2 = p1["nombre"], p2["nombre"]
        if modo == "humano":
            n1, n2 = "J1 · " + n1, "J2 · " + n2
        elif modo in ("bot", "infinito"):
            n2 += " (bot)"
        self.combate = Combate([n1, n2], [p1, p2], paletas_de(p1, p2), [None, ia], rondas)
        self.estado = "juego"
        self.items = []
        self.teclas.clear()
        self.nuevas.clear()
        self.canvas.delete("ui", "d", "fin", "pausa")
        self.dibujar_fondo(fondo)

    def empezar_rapida(self):
        r = self.datos["rapida"]
        esc = r["escenario"] if r["escenario"] < len(FONDOS) else random.randrange(len(FONDOS))
        p1, p2 = PERSONAJES[self.datos["personaje"]], PERSONAJES[r["rival"]]
        if r["modo"] == 0:
            self.iniciar_combate("bot", p1, p2, esc, IA(DIF_BOT[r["dificultad"]]), "rapida")
        else:
            self.iniciar_combate("humano", p1, p2, esc, None, "rapida")

    def empezar_episodio(self, gi):
        """Primero el diálogo de antes; al acabar, el combate."""
        self.gi = gi
        ep = EPISODIOS[gi]
        p1, p2 = PERSONAJES[self.datos["personaje"]], PERSONAJES[IDX[ep["rival"]]]
        self.abrir_dialogo(ep["antes"], p1, p2, ep["fondo"],
                           lambda: self.iniciar_combate("historia", p1, p2, ep["fondo"], IA(ep["dif"]), "historia"))

    def terminar_partida(self):
        cb, d = self.combate, self.datos
        g = cb.ganador
        p1, p2 = self.pjs
        d["perfectos"] += cb.perfectos[0]
        if self.modo == "historia":
            h = d["historia"]
            if g == 0:
                h["superados"] = max(h["superados"], self.gi + 1)
                if self.gi == len(EPISODIOS) - 1:
                    h["completada"] += 1
                self.guardar()
                ep = EPISODIOS[self.gi]
                self.abrir_dialogo(ep["despues"], p1, p2, ep["fondo"], self.resultado_historia)
                return
            h["derrotas"] += 1
            self.mostrar_resultado(f"{p2['nombre']} te ha ganado. ¡Inténtalo otra vez!",
                                   [("Reintentar", lambda: self.empezar_episodio(self.gi)),
                                    ("Historia", lambda: self.ir_a("historia"))])
        elif self.modo == "infinito":
            self.terminar_infinito(g, p2)
        elif self.modo == "bot":
            e = d["rapida"]["vs_bot"][CLAVES_NIVEL[d["rapida"]["dificultad"]]]
            e["ganadas" if g == 0 else "perdidas"] += 1
            texto = f"¡Has ganado a {p2['nombre']}!" if g == 0 else f"{p2['nombre']} te ha ganado. ¡Revancha!"
            self.mostrar_resultado(texto, self.botones_rapida())
        else:
            dj = d["rapida"]["humano"]
            dj["partidas"] += 1
            dj["gana_j1" if g == 0 else "gana_j2"] += 1
            self.mostrar_resultado(f"¡Gana el Jugador {g + 1} ({self.pjs[g]['nombre']})!", self.botones_rapida())
        self.guardar()

    # ---------------------------------------------------------- modo infinito
    def empezar_infinito(self):
        self.racha, self.inf_rival, self.inf_fondo = 0, None, None
        self.preparar_infinito()
        self.lanzar_infinito()

    def preparar_infinito(self):
        """Elige el siguiente rival y escenario (distintos de los de la pelea anterior)."""
        h = self.datos["historia"]["superados"]
        libres = [i for i in range(len(PERSONAJES)) if esta_desbloqueado(i, h) and i != self.inf_rival]
        self.inf_rival = random.choice(libres)
        fondos = [i for i in range(len(FONDOS)) if i != self.inf_fondo]
        self.inf_fondo = random.choice(fondos)

    def dif_infinito(self):
        return min(0.95, 0.15 + 0.06 * self.racha)          # cada victoria, un rival algo mejor

    def lanzar_infinito(self):
        p1, p2 = PERSONAJES[self.datos["personaje"]], PERSONAJES[self.inf_rival]
        self.iniciar_combate("infinito", p1, p2, self.inf_fondo, IA(self.dif_infinito()), "infinito", rondas=1)

    def terminar_infinito(self, g, p2):
        inf = self.datos["infinito"]
        if g == 0:
            self.racha += 1
            inf["victorias"] += 1
            nuevo = self.racha > inf["mejor"]
            inf["mejor"] = max(inf["mejor"], self.racha)
            self.preparar_infinito()
            sig = PERSONAJES[self.inf_rival]["nombre"]
            texto = (f"¡Victoria número {self.racha}!" + ("  ¡NUEVO RÉCORD!" if nuevo else "") +
                     f"  Siguiente: {sig} en {FONDOS[self.inf_fondo]['nombre']}.")
            self.mostrar_resultado(texto, [("Siguiente pelea", self.lanzar_infinito),
                                           ("Terminar", self.fin_infinito)])
        else:
            inf["partidas"] += 1
            self.mostrar_resultado(f"{p2['nombre']} te ha ganado.  Racha: {self.racha}  ·  Récord: {inf['mejor']}",
                                   [("Otra vez", self.empezar_infinito), ("Volver", lambda: self.ir_a("infinito"))])

    def fin_infinito(self):
        self.datos["infinito"]["partidas"] += 1
        self.guardar()
        self.ir_a("infinito")

    def botones_rapida(self):
        return [("Revancha", self.empezar_rapida), ("Cambiar luchadores", lambda: self.ir_a("rapida")),
                ("Menú", lambda: self.ir_a("menu"))]

    def resultado_historia(self):
        self.canvas.delete("ui")
        gi = self.gi
        texto = CAMPEON.get(gi, "¡Episodio superado!")
        nuevos = [p["nombre"] for p in PERSONAJES if DESBLOQUEO.get(p["id"]) == gi + 1]
        if nuevos:
            texto += f"  Has desbloqueado a {' y '.join(nuevos)}."
        botones = [("Historia", lambda: self.ir_a("historia"))]
        if gi < len(EPISODIOS) - 1:
            botones.insert(0, ("Siguiente episodio", lambda: self.empezar_episodio(gi + 1)))
            texto += f"  Siguiente: {EPISODIOS[gi + 1]['titulo']}."
        else:
            texto += "  ¡Has completado toda la historia!"
        self.mostrar_resultado(texto, botones)

    def mostrar_resultado(self, texto, botones):
        self.texto_resultado, self.botones_res = texto, botones
        self.estado, self.foco = "resultado", 0
        self.dibujar_resultado()

    # ---------------------------------------------------------- teclado y ratón
    def al_tecla(self, e):
        k = e.keysym.lower()
        repetida = k in self.pendientes          # el "repetir tecla" de Linux, no una pulsación nueva
        if repetida:
            self.root.after_cancel(self.pendientes.pop(k))
        elif k not in self.teclas:
            self.nuevas.add(k)
        self.teclas.add(k)
        if repetida and k in ("return", "kp_enter", "space", "escape", "p", "1", "2"):
            return
        est = self.estado
        if k == "escape":
            self.atras()
        elif est == "juego":
            if k == "p":
                self.atras()
        elif est == "dialogo":
            if k in ("return", "kp_enter", "space"):
                self.avanzar_dialogo()
        elif est == "pausa" and k == "p":
            self.atras()
        elif est == "menu" and k == "1":
            self.ir_a("rapida")
        elif est == "menu" and k == "2":
            self.ir_a("historia")
        elif est == "menu" and k == "3":
            self.ir_a("infinito")
        elif k in ("up", "down", "left", "right", "return", "kp_enter"):
            self.navegar(k)

    def al_soltar_tecla(self, e):
        k = e.keysym.lower()
        if k not in self.pendientes:
            self.pendientes[k] = self.root.after(30, lambda: self.quitar_tecla(k))

    def quitar_tecla(self, k):
        self.pendientes.pop(k, None)
        self.teclas.discard(k)

    def al_perder_foco(self, e):
        self.teclas.clear()
        self.nuevas.clear()

    def atras(self):
        est = self.estado
        if est == "menu":
            self.cerrar()
        elif est in ("rapida", "historia", "infinito"):
            self.ir_a("menu")
        elif est == "dialogo":
            self.fin_dialogo()
        elif est == "juego":
            self.estado, self.foco = "pausa", 0
            self.dibujar_pausa()
        elif est == "pausa":
            self.reanudar()
        elif est == "resultado":
            self.botones_res[-1][1]()

    def reanudar(self):
        self.canvas.delete("pausa")
        self.items = []
        self.estado = "juego"
        self.teclas.clear()
        self.nuevas.clear()

    # ---------------------------------------------------------- botones (ratón y flechas)
    def item(self, x0, y0, x1, y1, texto, accion, tamano=14, selector=False, activo=True, tag="ui"):
        """Un botón. accion(d): d vale -1 (a la izquierda), +1 (a la derecha) o +1 si se pulsa."""
        c = self.canvas
        marcado = self.foco == len(self.items) and activo
        c.create_rectangle(x0, y0, x1, y1, fill="#2a3150" if marcado else PANEL,
                           outline=ORO if marcado else APAGADO, width=3, tags=tag)
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=texto, fill="white" if activo else "#8a90a5",
                      font=(FUENTE, tamano, "bold"), tags=tag)
        self.items.append({"caja": (x0, y0, x1, y1), "accion": accion, "selector": selector, "activo": activo})

    def navegar(self, k):
        if not self.items:
            return
        n = len(self.items)
        actual = self.items[self.foco] if self.foco < n else None
        if k in ("left", "right") and actual and actual["selector"] and actual["activo"]:
            actual["accion"](-1 if k == "left" else 1)
        elif k in ("return", "kp_enter"):
            if actual and actual["activo"]:
                actual["accion"](1)
        else:
            paso = -1 if k in ("up", "left") else 1
            i = self.foco
            for _ in range(n):
                i = (i + paso) % n
                if self.items[i]["activo"]:
                    self.foco = i
                    break
            self.redibujar()

    def item_en(self, x, y):
        for i, it in enumerate(self.items):
            x0, y0, x1, y1 = it["caja"]
            if x0 <= x <= x1 and y0 <= y <= y1:
                return i
        return None

    def al_mover(self, e):
        if self.estado in ("juego", "dialogo"):
            return
        i = self.item_en(e.x, e.y)
        if i is not None and self.items[i]["activo"] and i != self.foco:
            self.foco = i
            self.redibujar()

    def al_pulsar(self, e):
        if self.estado == "dialogo":
            self.avanzar_dialogo()
            return
        i = self.item_en(e.x, e.y)
        if self.estado == "juego" or i is None or not self.items[i]["activo"]:
            return
        it = self.items[i]
        x0, _, x1, _ = it["caja"]
        self.foco = i
        it["accion"](-1 if it["selector"] and e.x < x0 + (x1 - x0) * 0.3 else 1)

    def redibujar(self):
        {"menu": self.dibujar_menu, "rapida": self.dibujar_rapida, "historia": self.dibujar_historia,
         "infinito": self.dibujar_infinito, "dialogo": self.dibujar_dialogo, "pausa": self.dibujar_pausa,
         "resultado": self.dibujar_resultado}.get(self.estado, lambda: None)()

    def ir_a(self, estado):
        """Cambia de pantalla (menu, rapida o historia) y limpia lo que había."""
        self.estado = estado
        self.combate = None
        self.items = []
        self.canvas.delete("ui", "d", "fin", "pausa")
        self.foco = 0
        if estado == "rapida":
            self.foco = 5                                   # ¡A LUCHAR!
        elif estado == "infinito":
            self.foco = 1                                   # ¡EMPEZAR!
        elif estado == "historia":
            h = self.datos["historia"]["superados"]
            self.cap = min(h // 3, len(HISTORIA) - 1)
            self.foco = 1 + min(h - self.cap * 3, len(HISTORIA[self.cap]["episodios"]) - 1)
        self.redibujar()

    # ---------------------------------------------------------- opciones de los menús
    def desbloqueado(self, i):
        return esta_desbloqueado(i, self.datos["historia"]["superados"])

    def cambiar_pj(self, donde, clave, d):
        i = donde[clave]
        for _ in range(len(PERSONAJES)):
            i = (i + d) % len(PERSONAJES)
            if self.desbloqueado(i):
                break
        donde[clave] = i
        self.guardar()
        self.redibujar()

    def cambiar_num(self, donde, clave, d, tope):
        donde[clave] = (donde[clave] + d) % tope
        self.guardar()
        self.redibujar()

    def cambiar_cap(self, d):
        h = self.datos["historia"]["superados"]
        for _ in range(len(HISTORIA)):
            self.cap = (self.cap + d) % len(HISTORIA)
            if HISTORIA[self.cap]["episodios"][0]["gi"] <= h:
                break
        self.redibujar()

    # ---------------------------------------------------------- pantallas
    def preparar(self, fondo, oscurecer=True):
        """Pone el escenario, borra la pantalla anterior y la oscurece un poco."""
        c = self.canvas
        self.asegurar_fondo(fondo)
        c.delete("ui")
        self.items = []
        if oscurecer:
            c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50", outline="", tags="ui")

    def titulo(self, x, y, texto, color, tam, tag="ui"):
        c = self.canvas
        c.create_text(x + 4, y + 4, text=texto, fill="#000000", font=(FUENTE, tam, "bold"), tags=tag)
        c.create_text(x, y, text=texto, fill=color, font=(FUENTE, tam, "bold"), tags=tag)

    def figura(self, pj, pal, x, cara, tag="ui"):
        l = Luchador(0, pj, pal)
        l.x, l.cara = x, cara
        self.sombra(l, tag)
        self.dibujar_luchador(l, tag)

    def ficha(self, x_centro, pj, etiqueta):
        """Nombre, estilo, puntos, rasgo y especiales de un luchador (encima de su dibujo)."""
        c = self.canvas
        c.create_text(x_centro, 84, text=etiqueta, fill="#aab0c8", font=(FUENTE, 11, "bold"), tags="ui")
        c.create_text(x_centro, 110, text=pj["nombre"].upper(), fill=mezclar(pj["paleta"]["traje"], "#ffffff", 0.3),
                      font=(FUENTE, 22, "bold"), tags="ui")
        c.create_text(x_centro, 136, text="Estilo " + pj["estilo"], fill=ORO, font=(FUENTE, 12, "bold"), tags="ui")
        x = x_centro - 88
        for k, (nombre, v) in enumerate(zip(("Velocidad", "Fuerza", "Defensa", "Salto"), pj["stats"])):
            y = 156 + k * 21
            c.create_text(x, y + 8, text=nombre, anchor="w", fill="white", font=(FUENTE, 11, "bold"), tags="ui")
            for q in range(5):
                c.create_rectangle(x + 76 + q * 17, y + 1, x + 76 + q * 17 + 14, y + 15,
                                   fill=ORO if q < v else "#0c0d14", outline=APAGADO, tags="ui")
        c.create_text(x_centro, 248, text=pj["rasgo"], width=200, justify="center", anchor="n", fill="#d0d4e8",
                      font=(FUENTE, 10, "italic"), tags="ui")
        for k, (etq, clave) in enumerate((("Especial", pj["esp"][0]), ("Agachado", pj["esp"][1]))):
            e = ESPECIALES[clave]
            y = 296 + k * 38
            c.create_text(x_centro, y, text=f"{etq}: {e['nombre']}", fill="white", font=(FUENTE, 11, "bold"),
                          tags="ui")
            c.create_text(x_centro, y + 15, text=f"{e['info']} · gasta {e['coste']}", fill="#aab0c8",
                          font=(FUENTE, 9), tags="ui")

    def dibujar_menu(self):
        c = self.canvas
        d = self.datos
        self.preparar(1)
        self.titulo(480, 62, "LUCHA CALLEJERA", ORO, 50)
        c.create_text(480, 112, text="Combates de calle, uno contra uno", fill="#e6e9f5", font=(FUENTE, 14), tags="ui")
        x0, x1 = 260, 700
        self.item(x0, 150, x1, 206, "1   PARTIDA RÁPIDA", lambda dd: self.ir_a("rapida"), 18)
        self.item(x0, 216, x1, 272, "2   HISTORIA", lambda dd: self.ir_a("historia"), 18)
        self.item(x0, 282, x1, 338, "3   MODO INFINITO", lambda dd: self.ir_a("infinito"), 18)
        self.item(x0, 348, x1, 392, "Salir", lambda dd: self.cerrar(), 14)
        h, r = d["historia"], d["rapida"]
        ganadas = sum(e["ganadas"] for e in r["vs_bot"].values())
        perdidas = sum(e["perdidas"] for e in r["vs_bot"].values())
        c.create_text(480, 418, fill="white", font=(FUENTE, 12, "bold"), tags="ui",
                      text=f"Hola, {self.usuario}  ·  Historia: {h['superados']} de {len(EPISODIOS)} episodios  ·  "
                           f"Récord infinito: {d['infinito']['mejor']}")
        c.create_text(480, 440, fill="#d0d4e8", font=(FUENTE, 11), tags="ui",
                      text=f"Rápida contra el bot: {ganadas} ganadas, {perdidas} perdidas  ·  "
                           f"1 contra 1: {r['humano']['partidas']} partidas  ·  {d['perfectos']} rondas perfectas")
        ayuda = ["Jugador 1:  A D moverse · W saltar · S agacharse · F puño · G patada · H especial · S+H especial 2",
                 "Jugador 2:  flechas moverse/saltar/agacharse · J puño · K patada · L especial · abajo+L especial 2",
                 "Para bloquear, mantén la dirección contraria al rival  ·  Esc: pausa  ·  Menús: flechas y Enter"]
        for i, t in enumerate(ayuda):
            c.create_text(480, 572 + i * 21, text=t, fill="#c3c8de", font=(FUENTE, 11), tags="ui")
        mio = PERSONAJES[d["personaje"]]
        libres = [i for i in range(len(PERSONAJES)) if self.desbloqueado(i)]
        otro = PERSONAJES[libres[(libres.index(d["personaje"]) + 3) % len(libres)]]
        self.figura(mio, mio["paleta"], 130, 1)
        self.figura(otro, *paletas_de(mio, otro)[1:], 830, -1)

    def dibujar_rapida(self):
        c = self.canvas
        d = self.datos
        r = d["rapida"]
        bot = r["modo"] == 0
        p1, p2 = PERSONAJES[d["personaje"]], PERSONAJES[r["rival"]]
        esc = r["escenario"]
        self.preparar(esc if esc < len(FONDOS) else 0)
        self.titulo(480, 44, "PARTIDA RÁPIDA", ORO, 34)
        x0, x1 = 290, 670
        nombre_esc = FONDOS[esc]["nombre"] if esc < len(FONDOS) else "Al azar"
        filas = [
            (f"Modo:  ◀  {MODOS[r['modo']]}  ▶", lambda dd: self.cambiar_num(r, "modo", dd, len(MODOS)), True),
            (f"Tu luchador:  ◀  {p1['nombre']}  ▶", lambda dd: self.cambiar_pj(d, "personaje", dd), True),
            (f"{'Rival' if bot else 'Jugador 2'}:  ◀  {p2['nombre']}  ▶",
             lambda dd: self.cambiar_pj(r, "rival", dd), True),
            (f"Escenario:  ◀  {nombre_esc}  ▶",
             lambda dd: self.cambiar_num(r, "escenario", dd, len(FONDOS) + 1), True),
            (f"Dificultad:  ◀  {NIVELES[r['dificultad']]}  ▶" if bot else "Dificultad: solo contra el bot",
             lambda dd: self.cambiar_num(r, "dificultad", dd, len(NIVELES)), bot),
        ]
        for k, (texto, accion, activo) in enumerate(filas):
            self.item(x0, 100 + k * 54, x1, 146 + k * 54, texto, accion, 14, selector=True, activo=activo)
        self.item(x0, 380, x1, 436, "¡A LUCHAR!", lambda dd: self.empezar_rapida(), 18)
        self.item(x0, 446, x1, 492, "Volver", lambda dd: self.ir_a("menu"), 14)
        ayuda = ("Tú: A D W S · F puño · G patada · H especial · S+H especial 2  (o flechas y J K L)" if bot else
                 "J1: A D W S · F G H · S+H        J2: flechas · J K L · abajo+L")
        c.create_text(480, 520, text=ayuda, fill="#c3c8de", font=(FUENTE, 11), tags="ui")
        pal = paletas_de(p1, p2)
        self.ficha(140, p1, "J1" if not bot else "TÚ")
        self.ficha(820, p2, "J2" if not bot else "BOT")
        self.figura(p1, pal[0], 140, 1)
        self.figura(p2, pal[1], 820, -1)

    def dibujar_infinito(self):
        c = self.canvas
        d = self.datos
        inf = d["infinito"]
        p1 = PERSONAJES[d["personaje"]]
        self.preparar(1)
        self.titulo(480, 44, "MODO INFINITO", ORO, 34)
        x0, x1 = 290, 670
        self.item(x0, 100, x1, 146, f"Tu luchador:  ◀  {p1['nombre']}  ▶",
                  lambda dd: self.cambiar_pj(d, "personaje", dd), 14, selector=True)
        self.item(x0, 164, x1, 220, "¡EMPEZAR!", lambda dd: self.empezar_infinito(), 18)
        self.item(x0, 232, x1, 278, "Volver", lambda dd: self.ir_a("menu"), 14)
        c.create_rectangle(270, 306, 690, 422, fill=PANEL, outline=APAGADO, width=2, tags="ui")
        c.create_text(480, 336, width=380, justify="center", fill="#e6e9f5", font=(FUENTE, 12),
                      text="Gana un combate y empieza otro contra otro luchador, en otro escenario. "
                           "Cada victoria hace al rival un poco mejor. ¡Sigue hasta que pierdas!", tags="ui")
        c.create_text(480, 400, text="Cada combate es a una sola ronda.", fill="#aab0c8", font=(FUENTE, 10), tags="ui")
        self.ficha(140, p1, "TÚ")
        self.figura(p1, p1["paleta"], 140, 1)
        c.create_text(820, 110, text="RÉCORD", fill="#aab0c8", font=(FUENTE, 14, "bold"), tags="ui")
        self.titulo(820, 190, str(inf["mejor"]), ORO, 64)
        c.create_text(820, 244, text="victorias seguidas", fill="white", font=(FUENTE, 12, "bold"), tags="ui")
        c.create_text(820, 290, text=f"Partidas jugadas: {inf['partidas']}", fill="#d0d4e8", font=(FUENTE, 11), tags="ui")
        c.create_text(820, 312, text=f"Victorias en total: {inf['victorias']}", fill="#d0d4e8", font=(FUENTE, 11),
                      tags="ui")

    def dibujar_historia(self):
        c = self.canvas
        d = self.datos
        h = d["historia"]["superados"]
        cap = HISTORIA[self.cap]
        eps = cap["episodios"]
        vista = eps[self.foco - 1] if 1 <= self.foco <= len(eps) else next((e for e in eps if e["gi"] >= h), eps[-1])
        mio, rival = PERSONAJES[d["personaje"]], PERSONAJES[IDX[vista["rival"]]]
        self.preparar(vista["fondo"])
        self.titulo(480, 44, "HISTORIA", ORO, 34)
        x0, x1 = 270, 690
        self.item(x0, 90, x1, 136, f"Capítulo {self.cap + 1}:  ◀  {cap['nombre']}  ▶",
                  lambda dd: self.cambiar_cap(dd), 14, selector=True)
        for k, ep in enumerate(eps):
            marca = "(superado)" if ep["gi"] < h else ("(¡nuevo!)" if ep["gi"] == h else "(bloqueado)")
            rv = PERSONAJES[IDX[ep["rival"]]]["nombre"]
            self.item(x0, 148 + k * 58, x1, 198 + k * 58, f"{ep['num']}. {ep['titulo']}  ·  {rv}   {marca}",
                      lambda dd, gi=ep["gi"]: self.empezar_episodio(gi), 13, activo=ep["gi"] <= h)
        y = 148 + len(eps) * 58
        self.item(x0, y, x1, y + 46, f"Tu luchador:  ◀  {mio['nombre']}  ▶",
                  lambda dd: self.cambiar_pj(d, "personaje", dd), 14, selector=True)
        self.item(x0, y + 56, x1, y + 102, "Volver", lambda dd: self.ir_a("menu"), 14)
        puntos = max(1, min(5, round(vista["dif"] * 5 + 0.3)))
        c.create_text(480, y + 128, text=f"Rival: {rival['nombre']}   ·   Dificultad: " + "●" * puntos + "○" * (5 - puntos),
                      fill="#d0d4e8", font=(FUENTE, 11, "bold"), tags="ui")
        self.ficha(140, mio, "TÚ")
        self.ficha(820, rival, "RIVAL")
        self.figura(mio, paletas_de(mio, rival)[0], 140, 1)
        self.figura(rival, paletas_de(mio, rival)[1], 820, -1)

    # ---------------------------------------------------------- diálogos de la historia
    def abrir_dialogo(self, lineas, p1, p2, fondo, al_final):
        self.dialogo = {"lineas": lineas, "i": 0, "p1": p1, "p2": p2, "fondo": fondo, "fin": al_final}
        self.estado = "dialogo"
        self.items = []
        self.canvas.delete("ui", "d", "fin", "pausa")
        self.dibujar_dialogo()

    def avanzar_dialogo(self):
        d = self.dialogo
        d["i"] += 1
        if d["i"] >= len(d["lineas"]):
            self.fin_dialogo()
        else:
            self.dibujar_dialogo()

    def fin_dialogo(self):
        fin = self.dialogo["fin"]
        self.dialogo = None
        fin()

    def dibujar_dialogo(self):
        c = self.canvas
        d = self.dialogo
        quien, texto = d["lineas"][d["i"]]
        p1, p2 = d["p1"], d["p2"]
        pal = paletas_de(p1, p2)
        self.preparar(d["fondo"], oscurecer=False)
        x1, x2 = 260, 700
        self.figura(p1, pal[0], x1, 1)
        self.figura(p2, pal[1], x2, -1)
        c.create_rectangle(30, 556, 930, 628, fill=PANEL, outline=ORO, width=3, tags="ui")
        if quien == "n":
            c.create_text(480, 592, text=texto, width=860, justify="center", fill="#e6e9f5",
                          font=(FUENTE, 15, "italic"), tags="ui")
        else:
            pj, x, color = (p1, x1, pal[0]["traje"]) if quien == "t" else (p2, x2, pal[1]["traje"])
            c.create_rectangle(x - 55, SUELO - 190, x + 55, SUELO - 164, fill=PANEL, outline=color, width=3, tags="ui")
            c.create_text(x, SUELO - 177, text=pj["nombre"].upper(), fill="white", font=(FUENTE, 12, "bold"), tags="ui")
            c.create_text(50, 572, text=pj["nombre"], anchor="w", fill=mezclar(color, "#ffffff", 0.3),
                          font=(FUENTE, 14, "bold"), tags="ui")
            c.create_text(50, 596, text=texto, anchor="w", width=860, fill="white", font=(FUENTE, 15), tags="ui")
        c.create_text(915, 616, text="Enter o clic: seguir  ·  Esc: saltar", anchor="e", fill="#8a90a5",
                      font=(FUENTE, 9), tags="ui")

    # ---------------------------------------------------------- pausa y resultado
    def dibujar_pausa(self):
        c = self.canvas
        c.delete("pausa")
        self.items = []
        c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50", outline="", tags="pausa")
        c.create_rectangle(300, 190, 660, 440, fill=PANEL, outline=ORO, width=4, tags="pausa")
        self.titulo(480, 240, "PAUSA", ORO, 36, "pausa")
        self.item(340, 290, 620, 340, "Continuar", lambda dd: self.reanudar(), 16, tag="pausa")
        self.item(340, 355, 620, 405, "Dejar el combate", lambda dd: self.ir_a(self.volver), 14, tag="pausa")
        c.create_text(480, 424, text="Esc: continuar", fill="#aab0c8", font=(FUENTE, 10), tags="pausa")

    def dibujar_resultado(self):
        c = self.canvas
        c.delete("fin")
        self.items = []
        n = len(self.botones_res)
        ancho = 190 * n + 14 * (n - 1)
        caja = max(ancho + 80, 560)                                 # ancho del cuadro
        ancho_texto = caja - 70
        lineas = max(1, -(-len(self.texto_resultado) * 12 // ancho_texto))     # lo que ocupa el texto (cálculo a ojo)
        alto_texto = lineas * 28
        alto = 40 + alto_texto + 34 + 56 + 50                       # texto, hueco, botones y pista
        y0 = ALTO / 2 - alto / 2
        x0 = 480 - ancho / 2
        c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50", outline="", tags="fin")
        c.create_rectangle(480 - caja / 2, y0, 480 + caja / 2, y0 + alto, fill=PANEL, outline=ORO, width=4, tags="fin")
        c.create_text(480, y0 + 36, text=self.texto_resultado, fill="white", width=ancho_texto, justify="center",
                      anchor="n", font=(FUENTE, 19, "bold"), tags="fin")
        yb = y0 + 40 + alto_texto + 34
        for k, (texto, accion) in enumerate(self.botones_res):
            x = x0 + k * 204
            self.item(x, yb, x + 190, yb + 56, texto, lambda dd, f=accion: f(), 13, tag="fin")
        c.create_text(480, yb + 80, text="Flechas y Enter  ·  Esc: volver", fill="#aab0c8", font=(FUENTE, 10), tags="fin")

    # ---------------------------------------------------------- escenario (se dibuja una sola vez)
    def asegurar_fondo(self, idx):
        if self.fondo_idx != idx:
            self.dibujar_fondo(idx)

    def dibujar_fondo(self, idx):
        c = self.canvas
        f = FONDOS[idx]
        rnd = random.Random(idx * 7 + 3)
        c.delete("fondo")
        base = SUELO - 40
        franjas = 24
        for i in range(franjas):
            c.create_rectangle(0, base * i / franjas, ANCHO, base * (i + 1) / franjas + 1,
                               fill=mezclar(f["cielo_a"], f["cielo_b"], i / (franjas - 1)), outline="", tags="fondo")
        for radio, t in ((64, 0.7), (50, 0.4), (38, 0.0)):                     # el sol o la luna con su brillo
            c.create_oval(730 - radio, 110 - radio, 730 + radio, 110 + radio,
                          fill=mezclar(f["astro"], f["cielo_b"], t), outline="", tags="fondo")
        x = -10
        while x < ANCHO:                                                       # edificios lejanos
            w, h = rnd.randint(60, 120), rnd.randint(110, 300)
            c.create_rectangle(x, base - h, x + w, base, fill=mezclar(f["edificio"], f["cielo_b"], 0.5),
                               outline="", tags="fondo")
            x += w + rnd.randint(0, 8)
        x = -20
        while x < ANCHO:                                                       # edificios cercanos
            w, h = rnd.randint(80, 150), rnd.randint(90, 230)
            c.create_rectangle(x, base - h, x + w, base, fill=f["edificio"], outline="", tags="fondo")
            for wy in range(int(base - h + 14), int(base - 20), 30):
                for wx in range(int(x + 12), int(x + w - 14), 22):
                    if rnd.random() < 0.35:
                        c.create_rectangle(wx, wy, wx + 10, wy + 14, fill=f["ventana"], outline="", tags="fondo")
            x += w + rnd.randint(4, 20)
        c.create_rectangle(0, base, ANCHO, SUELO, fill=mezclar(f["suelo"], "#000000", 0.35), outline="", tags="fondo")
        gente = mezclar(f["edificio"], "#000000", 0.45)
        for gx in range(10, ANCHO, 34):                                        # el público, de lejos
            gx += rnd.randint(-6, 6)
            gy = SUELO - rnd.randint(22, 34)
            c.create_rectangle(gx - 9, gy, gx + 9, SUELO, fill=gente, outline="", tags="fondo")
            c.create_oval(gx - 8, gy - 16, gx + 8, gy, fill=gente, outline="", tags="fondo")
        c.create_rectangle(0, SUELO, ANCHO, ALTO, fill=f["suelo"], outline="", tags="fondo")
        c.create_line(0, SUELO, ANCHO, SUELO, fill=f["linea"], width=4, tags="fondo")
        for k in range(-7, 8):
            c.create_line(ANCHO / 2 + k * 55, SUELO, ANCHO / 2 + k * 190, ALTO, fill=f["linea"], tags="fondo")
        for y in (SUELO + 30, SUELO + 75):
            c.create_line(0, y, ANCHO, y, fill=f["linea"], tags="fondo")
        for lx in (110, 850):                                                  # farolas
            c.create_rectangle(lx - 3, SUELO - 210, lx + 3, SUELO, fill="#20232b", outline="", tags="fondo")
            c.create_oval(lx - 24, SUELO - 236, lx + 24, SUELO - 196, fill=mezclar(f["ventana"], f["cielo_b"], 0.6),
                          outline="", tags="fondo")
            c.create_oval(lx - 12, SUELO - 228, lx + 12, SUELO - 204, fill=f["ventana"], outline="", tags="fondo")
        self.fondo_idx = idx

    # ---------------------------------------------------------- dibujo de cada paso
    def dibujar(self):
        c = self.canvas
        cb = self.combate
        c.delete("d")
        for l in cb.lu:
            self.sombra(l, "d")
        for l in cb.lu:
            self.dibujar_luchador(l, "d")
        for b in cb.bolas:
            self.dibujar_bola(b)
        for ef in cb.efectos:
            self.dibujar_efecto(ef)
        self.dibujar_hud()
        self.dibujar_fase()

    def sombra(self, l, tag):
        if l.invisible():
            return
        w = max(22.0, 34 - (SUELO - l.y) * 0.08)
        self.canvas.create_oval(l.x - w, SUELO - 7, l.x + w, SUELO + 9, fill="#000000", outline="",
                                stipple="gray50", tags=tag)

    def dibujar_luchador(self, l, tag):
        if l.invisible():
            return
        c = self.canvas
        p = pose(l)
        pj, pal = l.pj, l.paleta
        cu, acc, top = pj["cuerpo"], pj["acc"], pj["top"]
        esc, sx, cara = cu["esc"], p["sx"], l.cara
        traje, piel, pelo, acento = pal["traje"], pal["piel"], pal["pelo"], pal["acento"]
        if l.destello > 0 and l.destello % 6 < 3:           # parpadeo blanco al recibir un golpe
            traje = piel = "#ffffff"
        vuelo = math.sin(l.t * 0.2) * 3
        viento = -limitar(l.vx * cara, -6.0, 6.0) * 2.2     # capa, pelo y bufanda se echan atrás al correr
        cad, hom = p["cadera"], p["hombro"]

        def T(q):
            return l.x + cara * q[0] * esc * sx, l.y + p["dy"] + q[1] * esc

        def plano(pts):
            return [v for q in pts for v in T(q)]

        def miembro(pts, ancho, color):
            pl = plano(pts)
            c.create_line(*pl, width=ancho + 4, fill=CONTORNO, capstyle="round", joinstyle="round", tags=tag)
            c.create_line(*pl, width=ancho, fill=color, capstyle="round", joinstyle="round", tags=tag)

        def pierna(pie):
            rodilla, fin = ik(cad, pie, 34, 34, -1)
            if pj["pantalon"] == "corto":                   # pantalón corto: la pierna se ve
                miembro([cad, rodilla, fin], cu["pierna"] - 2, piel)
                miembro([cad, entre(cad, rodilla, 0.85)], cu["pierna"] + 1, traje)
            else:
                miembro([cad, rodilla, fin], cu["pierna"], traje)
            if "botas" in acc:
                miembro([entre(rodilla, fin, 0.45), fin], cu["pierna"] - 1, acento)
            fx, fy = T(fin)
            c.create_oval(fx - 8 + cara * 4, fy - 6, fx + 10 + cara * 4, fy + 5,
                          fill=acento if "botas" in acc else "#25252d", outline=CONTORNO, tags=tag)

        def brazo(mano):
            codo, fin = ik(hom, mano, 25, 25, 1)
            miembro([hom, codo, fin], cu["brazo"], piel)
            if "vendas" in acc:
                miembro([entre(codo, fin, 0.25), fin], cu["brazo"] + 3, "#efe8d4")
            elif "brazaletes" in acc:
                miembro([entre(codo, fin, 0.5), entre(codo, fin, 0.78)], cu["brazo"] + 3, ORO)
            mx, my = T(fin)
            r = 8 + (1 if cu["brazo"] >= 11 else 0) + (5 if "guantes" in acc else 0)
            c.create_oval(mx - r, my - r, mx + r, my + r, fill="#efe8d4" if "vendas" in acc else acento,
                          outline=CONTORNO, width=2, tags=tag)

        # --- auras (detrás de todo): guardia, armadura y furia
        aura = None
        if l.contra_activa():
            aura = (ORO, 3, (6, 4))
        elif l.armadura_activa():
            aura = ("#ff9a3c", 3, (4, 3))
        elif l.furia and l.vida <= VIDA * 0.3 and l.estado != "ko":
            aura = ("#ff4d4d", 2, (2, 5))
        if aura:
            c.create_oval(l.x - 40, l.y - 150, l.x + 40, l.y + 4, outline=aura[0], width=aura[1], dash=aura[2],
                          tags=tag)
        # --- la capa va detrás del cuerpo
        if "capa" in acc:
            c.create_polygon(*plano([(hom[0] - 2, hom[1]), (hom[0] - 6, hom[1] + 8),
                                     (-26 + viento + vuelo, cad[1] + 10), (-20 + viento * 0.8, cad[1] + 34 + vuelo),
                                     (cad[0] - 2, cad[1] + 18)]),
                             fill=mezclar(acento, "#000000", 0.35), outline=CONTORNO, tags=tag)
        pierna(p["pie_t"])
        brazo(p["mano_t"])
        # --- el tronco y lo que lleva puesto
        miembro([cad, hom], cu["tronco"], traje)
        w = cu["tronco"] / 2 - 2
        if top == "rayas":
            for t in (0.3, 0.55, 0.8):
                x0, y0 = T(entre(cad, hom, t))
                c.create_line(x0 - w, y0, x0 + w, y0, width=3, fill=acento, tags=tag)
        elif top == "rayo":
            m = entre(cad, hom, 0.5)
            zig = [(2, -14), (-5, 1), (0, 1), (-4, 14), (6, -3), (1, -3)]
            c.create_polygon(*plano([(m[0] + q[0], m[1] + q[1]) for q in zig]), fill=acento, outline="", tags=tag)
        elif top == "kimono":
            c.create_polygon(*plano([(cad[0] - 13, cad[1] - 2), (cad[0] + 13, cad[1] - 2),
                                     (cad[0] + 17, cad[1] + 26), (cad[0] - 17, cad[1] + 26)]),
                             fill=mezclar(traje, "#000000", 0.2), outline=CONTORNO, tags=tag)
            c.create_line(*plano([(hom[0] - 8, hom[1] + 2), entre(cad, hom, 0.45), (hom[0] + 8, hom[1] + 2)]),
                          width=3, fill=acento, tags=tag)
        elif top == "peto":
            c.create_line(*plano([entre(cad, hom, 0.12), entre(cad, hom, 0.95)]), width=cu["tronco"] - 5,
                          fill=mezclar(traje, "#ffffff", 0.35), capstyle="round", tags=tag)
            c.create_line(*plano([entre(cad, hom, 0.15), entre(cad, hom, 0.9)]), width=2, fill=acento, tags=tag)
        elif top == "dragon":
            mx, my = T(entre(cad, hom, 0.55))
            c.create_oval(mx - 8, my - 8, mx + 8, my + 8, fill=acento, outline=CONTORNO, tags=tag)
            c.create_oval(mx - 3, my - 3, mx + 3, my + 3, fill=traje, outline="", tags=tag)
        bx, by = T(cad)
        c.create_line(bx - w - 2, by - 2, bx + w + 2, by - 2, width=6, fill=acento, tags=tag)    # el cinturón
        if "hombreras" in acc:
            hx, hy = T(hom)
            c.create_oval(hx - 12, hy - 9, hx + 12, hy + 9, fill=acento, outline=CONTORNO, width=2, tags=tag)
        # --- la cabeza
        cx, cy = T(p["cabeza"])
        r = cu["cabeza"]
        if "bufanda" in acc:                                                    # la cola va detrás de la cabeza
            hx, hy = T(hom)
            c.create_line(*plano([(hom[0], hom[1] - 4), (hom[0] - 16 + viento * 0.5, hom[1] + 2 + vuelo),
                                  (hom[0] - 34 + viento, hom[1] + 8 + vuelo * 1.6)]),
                          width=7, fill=acento, capstyle="round", joinstyle="round", tags=tag)
            c.create_oval(hx - 8, hy - 10, hx + 8, hy + 2, fill=acento, outline=CONTORNO, tags=tag)
        estilo = pj["pelo"]
        if estilo == "coleta":                                                  # detrás de la cabeza
            c.create_line(cx - cara * 10, cy - 6, cx - cara * 22, cy + 4, cx - cara * (26 - viento * 0.4), cy + 16 + vuelo,
                          width=6, fill=pelo, capstyle="round", joinstyle="round", tags=tag)
        elif estilo == "largo":
            c.create_polygon(cx - cara * 8, cy - 10, cx - cara * (24 - viento * 0.5), cy + 4,
                             cx - cara * (30 - viento * 0.8), cy + 30 + vuelo, cx - cara * (14 - viento * 0.3), cy + 22,
                             cx - cara * 6, cy + 8, fill=pelo, outline="", tags=tag)
        elif estilo == "melena":
            for k in range(3):
                c.create_polygon(cx - cara * (4 + k * 5), cy - 12 + k * 5,
                                 cx - cara * (24 + k * 3 - viento * 0.4), cy - 6 + k * 9 + vuelo,
                                 cx - cara * (6 + k * 5), cy + 2 + k * 5, fill=pelo, outline="", tags=tag)
        if estilo == "rizos":                                                   # el pelo rizado rodea la cabeza
            c.create_oval(cx - r - 6, cy - r - 8, cx + r + 6, cy + r - 2, fill=pelo, outline=CONTORNO, width=2,
                          tags=tag)
        c.create_oval(cx - r, cy - r, cx + r, cy + r, fill=piel, outline=CONTORNO, width=2, tags=tag)
        if "barba" in acc:
            c.create_oval(cx - r * 0.7 + cara * 2, cy + 2, cx + r * 0.7 + cara * 2, cy + r + 6,
                          fill=pelo, outline="", tags=tag)
        if estilo == "gorro":
            c.create_arc(cx - r - 1, cy - r - 1, cx + r + 1, cy + r + 1, start=0, extent=180, fill=acento,
                         outline="", style="chord", tags=tag)
            c.create_oval(cx - 5, cy - r - 8, cx + 5, cy - r + 2, fill=pelo, outline="", tags=tag)
        elif estilo != "calvo":
            c.create_arc(cx - r, cy - r, cx + r, cy + r, start=0, extent=180, fill=pelo,
                         outline="", style="chord", tags=tag)
        if estilo == "cresta":                                                  # una cresta de llamas
            for k, dx in enumerate((-9, -3, 3, 9)):
                c.create_polygon(cx + dx - 4, cy - 9, cx + dx + cara * 2, cy - 22 - (k % 2) * 10, cx + dx + 4, cy - 9,
                                 fill=pelo, outline="", tags=tag)
        if estilo == "pinchos":
            for dx in (-8, 0, 8):
                c.create_polygon(cx + dx - 5, cy - 9, cx + dx, cy - 26, cx + dx + 5, cy - 9,
                                 fill=pelo, outline="", tags=tag)
        elif estilo == "mono":
            c.create_oval(cx - 6, cy - r - 10, cx + 6, cy - r + 2, fill=pelo, outline="", tags=tag)
        if "mascara" in acc:                                                    # tapa la mitad de abajo
            c.create_arc(cx - r, cy - r, cx + r, cy + r, start=180, extent=180, fill="#1d1d2e",
                         outline="", style="chord", tags=tag)
        if "cinta" in acc:                                                      # la cinta de la cabeza y sus colas
            for dy in (0, 5):
                c.create_line(cx - cara * 11, cy - 5, cx - cara * 26, cy - 3 + dy + vuelo, width=3,
                              fill=acento, tags=tag)
            c.create_line(cx - r + 1, cy - 5, cx + r - 1, cy - 5, width=4, fill=acento, tags=tag)
        if "gafas" in acc:
            c.create_line(cx - r, cy - 7, cx + r, cy - 7, width=2, fill=CONTORNO, tags=tag)
            for dx in (-6, 6):
                c.create_oval(cx + dx - 5, cy - 12, cx + dx + 5, cy - 3, fill="#9be7ff", outline=CONTORNO,
                              width=2, tags=tag)
        ox, oy = cx + cara * 6, cy + 1
        if l.estado in ("caido", "ko"):                                         # ojos de "X"
            c.create_line(ox - 3, oy - 3, ox + 3, oy + 3, ox, oy, ox - 3, oy + 3, ox + 3, oy - 3, width=2, tags=tag)
        else:
            if "mascara" in acc:                                                # el ojo se ve sobre la máscara
                c.create_oval(ox - 4, oy - 3, ox + 4, oy + 2, fill="#ffffff", outline="", tags=tag)
            c.create_oval(ox - 2, oy - 2, ox + 2, oy + 2, fill="#111111", outline="", tags=tag)
        if l.estado in ("golpeado", "caido", "ko") and not l.en_bloqueo:
            c.create_oval(cx + cara * 6 - 3, cy + 6, cx + cara * 6 + 3, cy + 11, fill="#401010", outline="", tags=tag)
        pierna(p["pie_f"])
        brazo(p["mano_f"])

    def dibujar_bola(self, b):
        """Cada especial tiene su forma: chispa, llama, luna, estrella, roca o remolino."""
        c = self.canvas
        d = b.datos
        ext, med, nuc = d["colores"]
        forma, r = d["forma"], b.radio
        s = 1 if b.vx > 0 else -1
        x, y = b.x, b.y
        if forma == "chispa":                                                   # estela en zigzag
            pts = []
            for i in range(5):
                pts += [x - s * i * 9, y + (6 if i % 2 else -6) * (i > 0)]
            c.create_line(*pts, width=3, fill=med, tags="d")
            c.create_oval(x - r, y - r, x + r, y + r, fill=ext, outline=nuc, width=2, tags="d")
            c.create_oval(x - r / 2, y - r / 2, x + r / 2, y + r / 2, fill=nuc, outline="", tags="d")
        elif forma == "llama":
            c.create_polygon(x - s * r * 2.8, y, x, y - r * 0.9, x, y + r * 0.9, fill=ext, outline="", tags="d")
            pulso = math.sin(b.t * 0.5) * 2
            c.create_oval(x - r - pulso, y - r - pulso, x + r + pulso, y + r + pulso, fill=ext, outline="", tags="d")
            c.create_oval(x - r * 0.72, y - r * 0.72, x + r * 0.72, y + r * 0.72, fill=med, outline="", tags="d")
            c.create_oval(x - r * 0.38, y - r * 0.38, x + r * 0.38, y + r * 0.38, fill=nuc, outline="", tags="d")
        elif forma == "luna":
            c.create_arc(x - r * 1.1, y - r * 2.2, x + r * 1.1, y + r * 2.2, start=-70 if s > 0 else 110,
                         extent=140, style="arc", width=8, outline=ext, tags="d")
            c.create_arc(x - r * 0.8, y - r * 1.8, x + r * 0.8, y + r * 1.8, start=-70 if s > 0 else 110,
                         extent=140, style="arc", width=3, outline=med, tags="d")
        elif forma == "estrella":                                               # estrella que gira
            pts = []
            for i in range(8):
                ang = b.t * 0.5 + i * math.pi / 4
                rr = r * 1.5 if i % 2 == 0 else r * 0.55
                pts += [x + math.cos(ang) * rr, y + math.sin(ang) * rr]
            c.create_line(x - s * r * 2, y, x - s * r * 5, y, width=2, fill=med, tags="d")
            c.create_polygon(pts, fill=ext, outline=CONTORNO, tags="d")
            c.create_oval(x - 2, y - 2, x + 2, y + 2, fill=CONTORNO, outline="", tags="d")
        elif forma == "roca":                                                   # roca que rueda
            pts = []
            for i in range(9):
                ang = b.t * 0.15 + i * 2 * math.pi / 9
                rr = r * (0.8 + 0.12 * ((i * 7) % 4))
                pts += [x + math.cos(ang) * rr, y + math.sin(ang) * rr]
            c.create_polygon(pts, fill=ext, outline=CONTORNO, width=2, tags="d")
            c.create_oval(x - r * 0.5, y - r * 0.6, x - r * 0.05, y - r * 0.2, fill=med, outline="", tags="d")
            c.create_oval(x - s * r * 2.2 - 3, y + r * 0.6, x - s * r * 2.2 + 3, y + r * 0.6 + 6, fill=med, outline="",
                          tags="d")
        else:                                                                   # remolino de viento
            for i in range(3):
                k = i * 4
                c.create_arc(x - r + k, y - r + k, x + r - k, y + r - k, start=(b.t * 18 + i * 120) % 360,
                             extent=220, style="arc", width=4, outline=med if i % 2 else ext, tags="d")
            c.create_oval(x - 4, y - 4, x + 4, y + 4, fill=nuc, outline="", tags="d")

    def dibujar_efecto(self, ef):
        c = self.canvas
        k = ef["t"] / ef.get("dur", 12)
        x, y = ef["x"], ef["y"]
        tipo = ef["tipo"]
        if tipo == "golpe":
            r1 = 10 + 26 * k
            puntos = []
            for i in range(16):
                ang = i * math.pi / 8 + ef["rot"]
                r = r1 if i % 2 == 0 else r1 * 0.45
                puntos += [x + math.cos(ang) * r, y + math.sin(ang) * r]
            c.create_polygon(puntos, fill=mezclar("#ffffff", ORO, k), outline="", tags="d")
        elif tipo == "onda":                                                    # el terremoto: pico de suelo que avanza
            s, largo = ef["cara"], 200 * k
            c.create_polygon(x, SUELO, x + s * largo * 0.45, SUELO - 34 * (1 - k), x + s * largo, SUELO,
                             fill=mezclar("#ffe9b0", "#6b5a52", k), outline="", tags="d")
            c.create_oval(x + s * largo - 12, SUELO - 14, x + s * largo + 12, SUELO + 2, fill="#cfc2b4",
                          outline="", stipple="gray50", tags="d")
        elif tipo == "humo":
            r = 16 + 22 * k
            c.create_oval(x - r, y - r, x + r, y + r, fill=mezclar("#dfe0f0", "#2a2c3a", k), outline="",
                          stipple="gray50", tags="d")
        elif tipo == "anillo":
            r = 24 + 60 * k
            c.create_oval(x - r, y - r * 0.8, x + r, y + r * 0.8, outline="#ffffff", width=max(1, 5 - int(4 * k)),
                          tags="d")
        elif tipo == "vel":                                                     # rayas de velocidad
            s = ef["cara"]
            for i in range(3):
                yy = y - 30 + i * 34
                c.create_line(x - s * (10 + 40 * k), yy, x - s * (50 + 40 * k), yy, width=3, fill="#ffffff", tags="d")
        elif tipo == "contra":
            r = 22 + 44 * k
            c.create_oval(x - r, y - r, x + r, y + r, outline=ORO, width=4, tags="d")
            c.create_oval(x - r * 0.6, y - r * 0.6, x + r * 0.6, y + r * 0.6, outline="#ffffff", width=2, tags="d")
        else:                                                                   # bloqueo o choque de bolas
            r = 8 + 20 * k
            c.create_oval(x - r, y - r, x + r, y + r, outline="#7fd0ff" if tipo == "bloqueo" else "#ffffff",
                          width=3, tags="d")

    def dibujar_hud(self):
        c = self.canvas
        cb = self.combate
        for j in (0, 1):
            l = cb.lu[j]
            # la barra de vida: pegada al centro, se va acortando hacia el borde
            ancho = 400
            sentido = -1 if j == 0 else 1
            ini = 440 if j == 0 else 520
            borde = ini + sentido * ancho
            c.create_rectangle(min(ini, borde) - 3, 27, max(ini, borde) + 3, 53, fill="#0c0d14", outline="white",
                               width=2, tags="d")
            for valor, color in ((l.vida_vis, "#ff8a3d"), (l.vida, color_vida(l.vida / VIDA))):
                fin = ini + sentido * ancho * valor / VIDA
                if valor > 0:
                    c.create_rectangle(min(ini, fin), 30, max(ini, fin), 50, fill=color, outline="", tags="d")
            c.create_text(40 if j == 0 else 920, 14, text=cb.nombres[j], anchor="w" if j == 0 else "e",
                          fill="white", font=(FUENTE, 13, "bold"), tags="d")
            # la barra de energía (especial)
            ini_e = 40 if j == 0 else 920
            fin_e = ini_e + (160 if j == 0 else -160)
            c.create_rectangle(min(ini_e, fin_e), 58, max(ini_e, fin_e), 68, fill="#0c0d14", outline=APAGADO, tags="d")
            lleno = ini_e + (1 if j == 0 else -1) * 160 * l.energia / 100
            costes = [l.ataques["esp1"]["coste"], l.ataques["esp2"]["coste"]]
            listo = l.energia >= min(costes)
            c.create_rectangle(min(ini_e, lleno), 60, max(ini_e, lleno), 66,
                               fill=ORO if listo else "#3a7bd5", outline="", tags="d")
            for coste in costes:                                # una raya blanca por cada especial
                marca = ini_e + (1 if j == 0 else -1) * 160 * coste / 100
                c.create_line(marca, 57, marca, 69, fill="white", tags="d")
            e1, e2 = l.ataques["esp1"], l.ataques["esp2"]
            c.create_text(ini_e, 84, text=f"{e1['nombre']}  /  agachado: {e2['nombre']}", anchor="w" if j == 0 else "e",
                          fill="#c3c8de", font=(FUENTE, 9), tags="d")
            # rondas ganadas
            for i in range(cb.rondas):
                cx = (428 - i * 24) if j == 0 else (532 + i * 24)
                c.create_oval(cx - 8, 62, cx + 8, 78, fill=ORO if i < cb.victorias[j] else "#0c0d14",
                              outline="white", width=2, tags="d")
        if self.modo == "infinito":
            c.create_text(480, 96, text=f"Racha {self.racha}  ·  Récord {self.datos['infinito']['mejor']}", fill=ORO,
                          font=(FUENTE, 12, "bold"), tags="d")
        seg = cb.segundos()
        c.create_rectangle(448, 22, 512, 62, fill="#0c0d14", outline="white", width=2, tags="d")
        c.create_text(480, 42, text=str(seg), fill=ROJO if seg <= 10 else "white", font=(FUENTE, 24, "bold"), tags="d")

    def dibujar_fase(self):
        cb = self.combate
        c = self.canvas
        if cb.fase == "intro":
            if cb.t_fase < 85:
                if self.modo == "infinito":
                    self.titulo(480, 230, f"PELEA {self.racha + 1}", "white", 64, "d")
                    c.create_text(480, 290, text=f"{self.pjs[1]['nombre']}  ·  {FONDOS[self.inf_fondo]['nombre']}",
                                  fill="white", font=(FUENTE, 16, "bold"), tags="d")
                else:
                    self.titulo(480, 230, f"RONDA {cb.ronda}", "white", 64, "d")
                if self.modo == "historia":
                    ep = EPISODIOS[self.gi]
                    c.create_text(480, 290, text=f"Capítulo {ep['cap'] + 1} · Episodio {ep['num']}: {ep['titulo']}",
                                  fill="white", font=(FUENTE, 16, "bold"), tags="d")
            elif cb.t_fase < 135:
                self.titulo(480, 230, "¡LUCHA!", ROJO, 72, "d")
        elif cb.fase == "fin_ronda" and cb.t_fase > 6:
            self.titulo(480, 220, cb.motivo, ROJO if "K.O." in cb.motivo else ORO, 70, "d")
            if cb.ganador_ronda is not None:
                if cb.perfecto:
                    self.titulo(480, 290, "¡PERFECTO!", ORO, 36, "d")
                else:
                    c.create_text(480, 290, text=f"Punto para {cb.nombres[cb.ganador_ronda]}", fill="white",
                                  font=(FUENTE, 18, "bold"), tags="d")


# ============================================================== PRINCIPAL
def main():
    juego = Juego(leer_usuario())
    juego.root.mainloop()


if __name__ == "__main__":
    main()