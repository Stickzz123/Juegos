# -*- coding: utf-8 -*-
"""
TIMEBOMB DUELS 2D  (versión Tkinter)
====================================
Versión 2D (vista desde arriba) de "Timebomb Duels" de Roblox.

No hay que instalar nada: Tkinter viene con Python.

Pantalla principal (clic o teclas 1 a 4):
    1) Partida rápida -> eliges modo y mapa:
         2 contra 2   -> J1 y J2 (equipo AZUL) contra 2 bots (equipo ROJO)
         1 contra 1   -> J1 (AZUL) contra J2 (ROJO), las dos personas en el mismo teclado
         1 contra bot -> J1 (AZUL) contra 1 bot (ROJO)
    2) Historia -> 4 capítulos con diálogos; cada episodio abre el siguiente:
         1. La Ciudad del Reloj      (6 episodios; jefe: El Relojero)
         2. El Desierto de Arena     (4 episodios; jefe: La Reina de Arena)
         3. La Torre de la Tormenta  (4 episodios; jefe: El Señor de la Tormenta)
         4. El Corazón del Tiempo    (revancha contra los 3 jefes, hipnotizados, y el jefe final: Cronos)
    3) Torneos -> Copa del Reloj (8 luchadores: cuartos, semifinal y final) o
                  Copa de los Poderes (16 luchadores, siempre con poderes; en la final, un jefe)
    4) Jefes   -> 9 jefes con corona, más rápidos y con varios poderes
    5) Colores -> tu color y el de tu compañero (J2 o Compi; en 1 contra 1, el de tu rival J2)
Los combates de Historia, Torneo y Jefes son a 3 rondas. Antes de entrar eliges cómo jugar:
    Solo                 -> tú contra el rival (1 contra 1)
    Con un amigo         -> J1 (WASD + E) y J2 (flechas + P) contra el rival y su secuaz (2 contra 2)
    Con un bot compañero -> tú y Compi contra el rival y su secuaz (2 contra 2)
Los nombres encima de cada personaje van del color de su equipo (azul o rojo).
El progreso (episodios, jefes vencidos y copas) se guarda solo:
    - si abres el juego desde el lanzador (Juegos.py), cada usuario en su archivo, en la
      carpeta "partidas" (por ejemplo partidas/timebomb_xavi.json);
    - si abres este archivo directamente, en "timebomb_progreso.json".
La primera vez que un usuario entra, se queda con el progreso de "timebomb_progreso.json"
(el de antes de haber usuarios), si es que aún no se lo ha quedado otro.
Borra el archivo de progreso para empezar de cero.

Mapas (40, se definen en definir_mapas()). En la lista salen en este orden:
    - el Clásico;
    - "Clásico + poder", uno por cada poder (1 poder);
    - la Ruleta (el Clásico con un poder al azar en cada ronda);
    - "Doble: poder + ?", uno por cada poder (2 poderes: el del mapa y otro al azar en cada
      ronda; los bots tienen los mismos dos);
    - y los demás: Pilares, Cruz, Pasillos, Pequeño, Anillo, Laberinto (dash), Vallas (salto),
      Diagonales (escudo), Islas (imán), Rejilla (trampa), Dunas (muro), Reloj de Arena
      (cámara lenta), Rayos (confusión), Molino (teletransporte), Ojo del Huracán
      (teletransporte) y Corazón del Tiempo.
La lista de mapas se puede arrastrar hacia arriba o hacia abajo, o mover con la rueda del ratón.

Controles:
    Jugador 1 -> W A S D   (si juegas solo también vale con las flechas)
    Jugador 2 -> flechas
    Poder     -> J1: E, J2: P (si juegas solo, E o P). Depende del mapa (entre paréntesis, la espera).
    2º poder  -> (mapas "Doble") J1: Q, J2: Ñ (o el 0, si tu teclado no tiene Ñ).
                 Las barritas debajo de cada uno: gris = poder 1, morada = poder 2.
                 dash           (3 s): impulso corto hacia delante
                 misil          (3 s): sale hacia delante; el rival que toca se queda congelado 0,5 s
                 salto          (2 s): en el aire pasas por encima de las paredes y la bomba no te toca
                 escudo         (4 s): 1,2 s en los que no te pueden pasar la bomba
                 imán           (5 s): atrae hacia ti al rival más cercano (hasta 14 u, sin paredes en medio)
                 trampa         (5 s): dejas una trampa de hielo; el rival que la pisa se congela 1 s
                 muro           (4 s): una pared delante de ti durante 1 s; tus rivales no la pueden
                                       cruzar (tú, tu compañero y la bomba, sí)
                 bumerán        (4 s): con la bomba, la lanzas hacia delante; si no le da a nadie, vuelve
                 confusión      (4 s): disparo; al que le da, controles al revés 2 s (W=S, A=D)
                 teletransporte (4 s): apareces 9 pasos más adelante, aunque haya una pared
                 cámara lenta   (6 s): tus rivales van más lentos durante 2 s
                 Los bots también los usan.
    M         -> pausa: Continuar, Reiniciar o Menú (vuelve a la pantalla principal)
    R         -> reiniciar la partida (mismo modo y mapa)
    Esc       -> volver atrás (en la pantalla principal: salir)

Reglas importantes:
- La bomba se pasa a CUALQUIERA que toque (rival o compañero), también a través
  de las paredes si la bomba llega a tocarle.
- Tras un pase, sólo hay 1,05 s de espera para devolvérsela al que te la pasó.
  A cualquier otro (compañero o rival) se la puedes pasar al instante.
- La bomba pasa a quien la esté tocando, aunque ya estuviera dentro: no hace falta
  salir y volver a entrar. Si el que te la pasó sigue dentro cuando acaban sus
  1,05 s, se la lleva en ese momento.
- El que explota queda eliminado, pero la ronda sigue (1 contra 2) con la bomba
  de nuevo a 10 segundos en un jugador vivo al azar.
- La ronda la pierde el equipo que se queda sin nadie vivo.

Coordenadas: el mapa usa unidades (x, z) con el centro en (0, 0).
En el código la posición se guarda en un Vector donde:
    .x = x del mapa
    .y = z del mapa  (z crece hacia ABAJO en la pantalla, igual que en el Canvas)
Escala: 1 unidad = 12 píxeles, y luego todo se encoge con TAMANO_VENTANA.

Cómo funciona con Tkinter:
- Todo se dibuja en un Canvas. Cada figura (círculo, línea, texto...) se crea UNA vez
  y en cada frame sólo se cambia de sitio con canvas.coords(...).
- El juego dibuja como si la ventana midiera 768 x 878, y el Canvas (la clase Lienzo)
  encoge todo según TAMANO_VENTANA. Para cambiar el tamaño, cambia sólo ese número.
- El bucle del juego es una función que se vuelve a llamar con root.after(...).
- Las teclas se guardan en un conjunto (set) con <KeyPress> y <KeyRelease>, así
  los dos jugadores pueden moverse a la vez y en diagonal.
"""

import heapq
import json
import math
import os
import random
import sys
import time
import tkinter as tk

# red.py (modo online) está junto a Juegos.py, en la carpeta de arriba. Si no está, no hay botón Online.
try:
    import red
except ImportError:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        import red
    except ImportError:
        red = None

# ---------------------------------------------------------------------------
# CONFIGURACIÓN GENERAL
# ---------------------------------------------------------------------------
# Tamaño de la ventana: 1 = tamaño completo (768 x 878 píxeles).
# 0.85 = un 15 % más pequeña (653 x 746). Pon 0.75 para más pequeña o 1 para la completa.
TAMANO_VENTANA = 0.85

ESCALA = 12                     # píxeles por unidad del mapa (antes de aplicar TAMANO_VENTANA)
MEDIA_ARENA = 31                # paredes por dentro en x = ±31 y z = ±31
GROSOR_PARED = 1                # grosor visible de la pared exterior (unidades)
ALTO_HUD = 64                   # altura de la barra del marcador (píxeles)
ANCHO = (MEDIA_ARENA + GROSOR_PARED) * 2 * ESCALA    # 768 px
ALTO_MENSAJES = 46              # barra de abajo para los mensajes (ronda, ¡BOOM!, ganador)
ALTO = ANCHO + ALTO_HUD + ALTO_MENSAJES              # 878 px
CENTRO_X = ANCHO // 2
CENTRO_Y = ALTO_HUD + ANCHO // 2
FPS = 60

# Personajes y bomba
RADIO = 1.0                     # radio de la cabeza
LARGO_MANO = 2.0                # largo del palito
RADIO_BOMBA = 0.6               # radio de la bomba (círculo negro)
ALCANCE_PUNTA = RADIO + LARGO_MANO   # distancia del centro a la bomba
VEL_CON_BOMBA = 18.0
VEL_SIN_BOMBA = 16.0

# Habilidades (poderes): J1 con E, J2 con P. Cada mapa da una (o ninguna); los jefes tienen varias
COOLDOWN_HABILIDAD = {"dash": 3.0, "misil": 3.0, "salto": 2.0,     # segundos hasta poder repetir
                      "escudo": 4.0, "iman": 5.0, "trampa": 5.0,
                      "muro": 4.0, "bumeran": 4.0, "confusion": 4.0, "tele": 4.0, "lento": 6.0}
NOMBRE_HABILIDAD = {"dash": "dash", "misil": "misil", "salto": "salto",
                    "escudo": "escudo", "iman": "imán", "trampa": "trampa",
                    "muro": "muro", "bumeran": "bumerán", "confusion": "confusión",
                    "tele": "teletransporte", "lento": "cámara lenta"}
HABILIDADES_RULETA = list(COOLDOWN_HABILIDAD)       # mapas "Ruleta" y "Corazón": un poder al azar
DASH_DURACION = 0.15            # lo que dura el impulso del dash
VEL_DASH = 52.0                 # velocidad durante el impulso (unas 8 unidades en total)
MISIL_VEL = 42.0                # velocidad del misil
MISIL_ALCANCE = 28.0            # lo lejos que llega
MISIL_CONGELA = 0.5             # segundos que deja congelado al que toca
SALTO_DURACION = 0.6            # segundos en el aire (unas 10 unidades: salta cualquier pared)
ESCUDO_DURACION = 1.2           # segundos con el escudo puesto (la bomba no te toca)
IMAN_ALCANCE = 14.0             # el imán atrae al rival más cercano que esté a menos de esto
VEL_EMPUJE = 36.0               # velocidad a la que el imán arrastra al rival
TRAMPA_CONGELA = 1.0            # segundos congelado al pisar una trampa
TRAMPA_DURA = 10.0              # lo que dura una trampa en el suelo si nadie la pisa
# teclas del 2º poder (mapas "Doble"): J1 la Q; J2 la Ñ (o el 0, si el teclado no tiene Ñ)
TECLAS_J1_PODER2 = ("q",)
TECLAS_J2_PODER2 = ("ntilde", "0", "kp_0", "kp_insert")
MURO_DURA = 1.0                 # lo que dura el muro (pared delante de ti)
MURO_DIST = 2.6                 # distancia de tu centro al centro del muro
MURO_LARGO = 7.0                # largo del muro (y 1 de grosor)
BUMERAN_VEL = 40.0              # velocidad de la bomba lanzada con el bumerán
BUMERAN_ALCANCE = 13.0          # lo lejos que llega antes de volver
CONFUSION_DURA = 2.0            # segundos con los controles al revés (W=S, A=D)
TELE_DIST = 9.0                 # lo lejos que te lleva el teletransporte
LENTO_DURA = 2.0                # segundos que los rivales van a cámara lenta
LENTO_FACTOR = 0.6              # a cámara lenta se va al 60 % de la velocidad
UMBRAL_AMENAZA = 99.0           # con menos de esto en la bomba, los bots cuentan con que el rival
                                # cruce paredes con el teletransporte o el bumerán (99 = siempre)

# Reglas
TIEMPO_BOMBA = 10.0
COOLDOWN_PASE = 1.05            # tiempo sin poder DEVOLVÉRSELA al que te la acaba de pasar
PUNTOS_PARA_GANAR = 5
DIFERENCIA_PARA_GANAR = 2
TIEMPO_PREPARACION = 1.0        # segundos quietos al empezar la ronda
TIEMPO_EXPLOSION = 1.8          # duración del efecto antes de la siguiente ronda
TIEMPO_EXPLOSION_SIGUE = 1.3    # pausa tras una explosión cuando la ronda continúa

# Online (red local): el anfitrión juega la partida y le manda "fotos" al invitado
FOTOS_POR_SEGUNDO = 30
ESPERA_SALIR = 4.0              # segundos para confirmar la salida (pulsar Esc otra vez)
ONLINE_MODOS = (("1v1", "1 contra 1"), ("parejas", "2 contra 2: cada uno con un bot"),
                ("2v2", "2 contra 2: juntos contra 2 bots"), ("historia", "Historia: juntos"))
MODOS_RIVALES = ("1v1", "parejas")             # online: las dos personas, en equipos distintos
ONLINE_METAS = ((3, 1), (5, 2), (7, 2))         # (puntos para ganar, diferencia)
ONLINE_BOMBAS = (8, 10, 12, 15)                 # segundos de la bomba
ONLINE_NIVELES = ("facil", "normal", "dificil")
CLAVES_ONLINE = ("ganadas", "perdidas", "equipo_ganadas", "equipo_perdidas")

MARGEN_NAV = 0.95               # margen con las paredes para las líneas de visión de los bots

AZUL = "azul"
ROJO = "rojo"

# Colores (Tkinter los quiere en formato "#rrggbb")
COL_FONDO = "#e2e7ee"
COL_SUELO = "#f4f1e8"
COL_REJILLA = "#e9e5d9"
COL_PARED = "#40424a"
COL_MINIPARED = "#787b86"
COL_AZUL = "#2d6eeb"
COL_AZUL_2 = "#5596fa"
COL_ROJO = "#e13c37"
COL_ROJO_2 = "#f06e50"
COL_BORDE = "#23232d"
COL_SOMBRA = "#c8c4ba"
COL_TEXTO = "#282a32"
COL_TEXTO_SUAVE = "#6e727c"
COL_MADERA = "#7d5834"
COL_BOMBA = "#161618"
COL_VERDE = "#2dcd55"
COL_AMARILLO = "#f5cd28"
COL_ROJO_TIEMPO = "#f03c32"
COL_QUEMADO = "#46413c"
COL_BLANCO = "#ffffff"
COL_NEGRO = "#0f0f12"
COL_CAJA_OSCURA = "#202026"

FUENTE = "Arial"

# Colores que se pueden elegir en "Colores" (pantalla principal) para ti y tu compañero
PALETA = [("Azul", COL_AZUL), ("Celeste", COL_AZUL_2), ("Turquesa", "#2ec4b6"), ("Verde", "#38b000"),
          ("Lima", "#9ef01a"), ("Amarillo", "#ffd60a"), ("Naranja", "#fb8500"), ("Rojo", COL_ROJO),
          ("Rosa", "#ff70a6"), ("Morado", "#9b5de5"), ("Marrón", "#8d5b3a"), ("Gris", "#6c757d"),
          ("Negro", "#2b2d42"), ("Blanco", "#f8f9fa")]
COLOR_TU, COLOR_COMPI = COL_AZUL, COL_AZUL_2      # los de siempre


# ---------------------------------------------------------------------------
# VECTOR 2D (sustituye al pygame.Vector2)
# ---------------------------------------------------------------------------
class Vector:
    """Vector 2D sencillo. x = x del mapa, y = z del mapa."""
    __slots__ = ("x", "y")

    def __init__(self, x=0.0, y=None):
        if y is None:
            if isinstance(x, Vector):           # Vector(otro_vector) -> copia
                x, y = x.x, x.y
            elif isinstance(x, (tuple, list)):  # Vector((1, 2))
                x, y = x[0], x[1]
            else:
                y = 0.0
        self.x = float(x)
        self.y = float(y)

    def __add__(self, o):
        return Vector(self.x + o.x, self.y + o.y)

    def __sub__(self, o):
        return Vector(self.x - o.x, self.y - o.y)

    def __mul__(self, k):
        return Vector(self.x * k, self.y * k)

    __rmul__ = __mul__

    def __truediv__(self, k):
        return Vector(self.x / k, self.y / k)

    def __neg__(self):
        return Vector(-self.x, -self.y)

    def dot(self, o):
        return self.x * o.x + self.y * o.y

    def length_squared(self):
        return self.x * self.x + self.y * self.y

    def length(self):
        return math.hypot(self.x, self.y)

    def normalize(self):
        l = self.length()
        if l < 1e-12:
            return Vector()
        return Vector(self.x / l, self.y / l)

    def distance_to(self, o):
        return math.hypot(self.x - o.x, self.y - o.y)

    def __repr__(self):
        return f"Vector({self.x:.2f}, {self.y:.2f})"


# ---------------------------------------------------------------------------
# FUNCIONES DE AYUDA
# ---------------------------------------------------------------------------
def a_pantalla(p):
    """Convierte una posición del mapa (unidades) a píxeles del Canvas."""
    return (CENTRO_X + p.x * ESCALA, CENTRO_Y + p.y * ESCALA)


def coords_circulo(canvas, item, centro, radio_px):
    """Coloca un óvalo del Canvas como círculo con ese centro (píxeles) y radio."""
    x, y = centro
    canvas.coords(item, x - radio_px, y - radio_px, x + radio_px, y + radio_px)


class Lienzo(tk.Canvas):
    """Un Canvas que encoge (o agranda) todo lo que se dibuja según TAMANO_VENTANA.
    El resto del juego dibuja como si la ventana midiera ANCHO x ALTO (768 x 878);
    aquí se multiplican las coordenadas, los grosores y las letras por TAMANO_VENTANA,
    y al leer coordenadas (coords, bbox) se deshace el cambio."""

    def __init__(self, padre, **opciones):
        super().__init__(padre, width=round(ANCHO * TAMANO_VENTANA),
                         height=round(ALTO * TAMANO_VENTANA), **opciones)

    @staticmethod
    def _encoger(valores):
        """(1, 2, [3, 4]) -> [1*T, 2*T, 3*T, 4*T]"""
        planos = []
        for v in valores:
            if isinstance(v, (list, tuple)):
                planos.extend(v)
            else:
                planos.append(v)
        return [v * TAMANO_VENTANA for v in planos]

    @staticmethod
    def _opciones(opciones):
        """Encoge el grosor de las líneas y el tamaño de las letras."""
        if "width" in opciones:
            opciones["width"] = max(1, opciones["width"] * TAMANO_VENTANA)
        if "font" in opciones:
            familia, tam, *resto = opciones["font"]
            nuevo = max(6, round(abs(tam) * TAMANO_VENTANA))
            opciones["font"] = (familia, -nuevo if tam < 0 else nuevo, *resto)
        return opciones

    def create_line(self, *c, **o):
        return super().create_line(*self._encoger(c), **self._opciones(o))

    def create_oval(self, *c, **o):
        return super().create_oval(*self._encoger(c), **self._opciones(o))

    def create_rectangle(self, *c, **o):
        return super().create_rectangle(*self._encoger(c), **self._opciones(o))

    def create_polygon(self, *c, **o):
        return super().create_polygon(*self._encoger(c), **self._opciones(o))

    def create_text(self, *c, **o):
        return super().create_text(*self._encoger(c), **self._opciones(o))

    def coords(self, item, *c):
        if c:
            return super().coords(item, *self._encoger(c))
        return [v / TAMANO_VENTANA for v in super().coords(item)]

    def bbox(self, *items):
        caja = super().bbox(*items)
        return None if caja is None else tuple(v / TAMANO_VENTANA for v in caja)

    def itemconfigure(self, item, **o):
        return super().itemconfigure(item, **self._opciones(o))


def rect_redondeado(canvas, x0, y0, x1, y1, r, **opciones):
    """Rectángulo con las esquinas redondeadas (Tkinter no lo trae: es un polígono suavizado)."""
    puntos = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
              x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
    return canvas.create_polygon(puntos, smooth=True, **opciones)


def dist_punto_segmento(p, a, b):
    """Distancia del punto p al segmento a-b."""
    ab = b - a
    l2 = ab.length_squared()
    if l2 < 1e-9:
        return p.distance_to(a)
    t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
    return p.distance_to(a + ab * t)


def normalizar(v, por_defecto):
    """Normaliza un vector; si es casi cero devuelve el vector por defecto."""
    if v.length_squared() > 1e-9:
        return v.normalize()
    return Vector(por_defecto)


# Las 8 direcciones que se pueden hacer con WASD (o las flechas): rectas y diagonales
DIRECCIONES_WASD = [Vector(math.cos(k * math.pi / 4), math.sin(k * math.pi / 4)) for k in range(8)]


def direccion_wasd(hacia, anterior, mantener=True):
    """Convierte la dirección que quiere un bot en una de las 8 de WASD, como un humano.
    Si ya iba en una dirección que se parece bastante (menos de 35 grados), sigue con ella
    (como quien no suelta la tecla), para no ir en zigzag cambiando de tecla sin parar."""
    if hacia.length_squared() < 1e-12:
        return Vector()
    hacia = hacia.normalize()
    if mantener and anterior.length_squared() > 0 and anterior.dot(hacia) > math.cos(math.radians(35)):
        return Vector(anterior)
    return Vector(max(DIRECCIONES_WASD, key=lambda d: d.dot(hacia)))


def mezclar_color(c1, c2, f):
    """Mezcla dos colores "#rrggbb": f = 0 da c1, f = 1 da c2."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in zip(a, b))


def color_tiempo(t):
    """Verde por encima de 5, amarillo de 5 a 3, rojo por debajo de 3."""
    if t > 5:
        return COL_VERDE
    if t >= 3:
        return COL_AMARILLO
    return COL_ROJO_TIEMPO


def formato_tiempo(t):
    """10.0 -> '10,0' (con coma decimal)."""
    return f"{t:.1f}".replace(".", ",")


def segmento_toca_rect(a, b, rect, margen):
    """¿El segmento a-b pasa a menos de 'margen' unidades del rectángulo?
    (el margen tiene las esquinas redondeadas, como un círculo que roza la pared)"""
    # descarte rápido con las cajas
    if (max(a.x, b.x) < rect[0] - margen or min(a.x, b.x) > rect[1] + margen or
            max(a.y, b.y) < rect[2] - margen or min(a.y, b.y) > rect[3] + margen):
        return False
    # ¿atraviesa el rectángulo de verdad?
    if _liang_barsky(a, b, rect):
        return True
    if margen <= 0:
        return False
    # si no lo atraviesa: distancia mínima entre el segmento y el rectángulo
    x0, x1, z0, z1 = rect
    for p in (a, b):
        cx = min(max(p.x, x0), x1)
        cz = min(max(p.y, z0), z1)
        if (p.x - cx) ** 2 + (p.y - cz) ** 2 < margen * margen:
            return True
    for esquina in ((x0, z0), (x0, z1), (x1, z0), (x1, z1)):
        if dist_punto_segmento(Vector(esquina), a, b) < margen:
            return True
    return False


def _segmento_toca_rect_rapido(ax, ay, bx, by, x0, x1, z0, z1, margen):
    """Lo mismo que segmento_toca_rect, pero con números sueltos (más rápido)."""
    # ¿atraviesa el rectángulo? (Liang-Barsky)
    t0, t1 = 0.0, 1.0
    dx, dz = bx - ax, by - ay
    corta = True
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dz, ay - z0), (dz, z1 - ay)):
        if -1e-12 < p < 1e-12:
            if q < 0:
                corta = False
                break
        else:
            t = q / p
            if p < 0:
                if t > t1:
                    corta = False
                    break
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    corta = False
                    break
                if t < t1:
                    t1 = t
    if corta:
        return True
    if margen <= 0:
        return False
    m2 = margen * margen
    # extremos del segmento cerca del rectángulo
    for px, py in ((ax, ay), (bx, by)):
        cx = x0 if px < x0 else (x1 if px > x1 else px)
        cy = z0 if py < z0 else (z1 if py > z1 else py)
        if (px - cx) ** 2 + (py - cy) ** 2 < m2:
            return True
    # esquinas del rectángulo cerca del segmento
    l2 = dx * dx + dz * dz
    for ex, ey in ((x0, z0), (x0, z1), (x1, z0), (x1, z1)):
        if l2 < 1e-12:
            qx, qy = ax, ay
        else:
            t = ((ex - ax) * dx + (ey - ay) * dz) / l2
            t = 0.0 if t < 0 else (1.0 if t > 1 else t)
            qx, qy = ax + dx * t, ay + dz * t
        if (ex - qx) ** 2 + (ey - qy) ** 2 < m2:
            return True
    return False


def _liang_barsky(a, b, rect):
    """¿El segmento a-b atraviesa el rectángulo? (algoritmo de Liang-Barsky)"""
    x0, x1, z0, z1 = rect
    t0, t1 = 0.0, 1.0
    dx, dz = b.x - a.x, b.y - a.y
    for p, q in ((-dx, a.x - x0), (dx, x1 - a.x), (-dz, a.y - z0), (dz, z1 - a.y)):
        if abs(p) < 1e-12:
            if q < 0:
                return False
        else:
            t = q / p
            if p < 0:
                if t > t1:
                    return False
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return False
                if t < t1:
                    t1 = t
    return True


# ---------------------------------------------------------------------------
# MAPAS (datos)
# ---------------------------------------------------------------------------
# Cada mapa es un diccionario:
#   clave, nombre, descripcion  -> para la pantalla de elegir mapa
#   paredes   -> rectángulos (x_min, x_max, z_min, z_max) dentro de la arena
#   bolsillos -> escondites con "centro", dos "entradas" y su "zona" (rectángulos).
#                Los bots se esconden ahí con una pared entre ellos y el rival.
#   nodos     -> (opcional) puntos de navegación para los bots. Si no se ponen,
#                se calculan solos alrededor de las esquinas de las paredes.
#   habilidad -> None, "dash", "misil" o "salto" (se usa con E / P)
#   tamano    -> (opcional) media arena: las paredes de fuera están en ±tamano (31 = 62 x 62)
#   salida_x  -> (opcional) dónde empiezan: azules en -salida_x, rojos en +salida_x (20)
# Los puntos de salida (±salida_x, z = -4 / +4 / 0) tienen que quedar libres.

def rect_con_signo(sx, sz, x0, x1, z0, z1):
    """Rectángulo de la esquina (+,+) llevado a la esquina de signos (sx, sz)."""
    xs = sorted((x0 * sx, x1 * sx))
    zs = sorted((z0 * sz, z1 * sz))
    return (xs[0], xs[1], zs[0], zs[1])


def bloque(cx, cz, ancho, alto):
    """Rectángulo centrado en (cx, cz)."""
    return (cx - ancho / 2, cx + ancho / 2, cz - alto / 2, cz + alto / 2)


def definir_mapas():
    mapas = []

    # --- CLÁSICO: una L en cada esquina, con su bolsillo detrás ---
    paredes, bolsillos, nodos = [], {}, [Vector(0, 0)]
    for sx in (1, -1):
        for sz in (1, -1):
            paredes.append(rect_con_signo(sx, sz, 20, 21, 10, 21))     # brazo en x = ±20..±21
            paredes.append(rect_con_signo(sx, sz, 10, 21, 20, 21))     # brazo en z = ±20..±21
            bolsillos[(sx, sz)] = {
                "centro": Vector(26 * sx, 26 * sz),
                "entradas": (Vector(26 * sx, 7.5 * sz), Vector(7.5 * sx, 26 * sz)),
                "zona": [rect_con_signo(sx, sz, 21, 31, 10, 31), rect_con_signo(sx, sz, 10, 31, 21, 31)],
            }
            nodos += [
                Vector(26 * sx, 26 * sz),     # centro del bolsillo
                Vector(26 * sx, 7.5 * sz),    # entrada 1 (fuera de la punta de la L)
                Vector(7.5 * sx, 26 * sz),    # entrada 2
                Vector(17 * sx, 7.5 * sz),    # junto a la punta, por dentro
                Vector(7.5 * sx, 17 * sz),
            ]
    clasico = {"clave": "clasico", "nombre": "Clásico", "descripcion": "Una L en cada esquina",
               "paredes": paredes, "bolsillos": bolsillos, "nodos": nodos, "habilidad": None}
    mapas.append(clasico)

    # --- CLÁSICO + DASH: el mismo mapa, pero con dash ---
    mapas.append(dict(clasico, clave="dash", nombre="Clásico + dash",
                      descripcion="Dash hacia delante · J1 E · J2 P · 3 s", habilidad="dash"))

    # --- CLÁSICO + MISIL: el mismo mapa, con un misil que congela ---
    mapas.append(dict(clasico, clave="misil", nombre="Clásico + misil",
                      descripcion="Misil que congela 0,5 s · J1 E · J2 P · 3 s", habilidad="misil"))

    # --- PILARES: ocho columnas para esconderse y despistar ---
    pilares = [bloque(x, z, 4, 4) for (x, z) in
               ((-14, -14), (0, -14), (14, -14), (-14, 0), (14, 0), (-14, 14), (0, 14), (14, 14))]
    mapas.append({"clave": "pilares", "nombre": "Pilares", "descripcion": "Ocho columnas en medio",
                  "paredes": pilares, "bolsillos": {}, "habilidad": None})

    # --- CRUZ: una cruz en el centro y un bloque en cada esquina ---
    cruz = [(-12, 12, -1, 1), (-1, 1, -12, 12)]
    cruz += [bloque(22 * sx, 22 * sz, 4, 4) for sx in (1, -1) for sz in (1, -1)]
    mapas.append({"clave": "cruz", "nombre": "Cruz", "descripcion": "Una cruz en el centro",
                  "paredes": cruz, "bolsillos": {}, "habilidad": None})

    # --- PASILLOS: dos paredes largas forman un pasillo arriba y otro abajo ---
    pasillos = [(-18, 18, -11, -10), (-18, 18, 10, 11), bloque(0, 0, 6, 2)]
    bolsillos_p = {}
    for clave, s in (("arriba", -1), ("abajo", 1)):
        bolsillos_p[clave] = {
            "centro": Vector(0, 21 * s),
            "entradas": (Vector(-22, 21 * s), Vector(22, 21 * s)),
            "zona": [(-18, 18, *sorted((11 * s, 31 * s)))],
        }
    mapas.append({"clave": "pasillos", "nombre": "Pasillos", "descripcion": "Un pasillo arriba y otro abajo",
                  "paredes": pasillos, "bolsillos": bolsillos_p, "habilidad": None})

    # --- PEQUEÑO: arena de 36 x 36 con un bloque en el centro: no hay dónde esconderse ---
    mapas.append({"clave": "pequeno", "nombre": "Pequeño", "descripcion": "Arena de 36 x 36, todo muy cerca",
                  "paredes": [bloque(0, 0, 4, 4)], "bolsillos": {}, "habilidad": None,
                  "tamano": 18, "salida_x": 11})

    # --- ANILLO: un cuadrado de paredes en el centro con un hueco en cada lado ---
    anillo = []
    for s in (-1, 1):
        anillo += [(-12, -3, 11.5 * s - 0.5, 11.5 * s + 0.5), (3, 12, 11.5 * s - 0.5, 11.5 * s + 0.5),
                   (11.5 * s - 0.5, 11.5 * s + 0.5, -12, -3), (11.5 * s - 0.5, 11.5 * s + 0.5, 3, 12)]
    anillo += [bloque(24 * sx, 22 * sz, 3, 3) for sx in (1, -1) for sz in (1, -1)]
    mapas.append({"clave": "anillo", "nombre": "Anillo", "descripcion": "Un anillo en el centro con 4 huecos",
                  "paredes": anillo, "bolsillos": {}, "habilidad": None})

    # --- LABERINTO (con dash): pasillos y esquinas por todas partes ---
    laberinto = [
        (-24, -8, -24, -23), (8, 24, -24, -23), (-0.5, 0.5, -31, -16),      # arriba
        (-24, -8, 23, 24), (8, 24, 23, 24), (-0.5, 0.5, 16, 31),            # abajo
        (-16, -15, -16, -5), (15, 16, -16, -5), (-16, -15, 5, 16), (15, 16, 5, 16),   # laterales
        (-8, 8, -9, -8), (-8, 8, 8, 9), (-0.5, 0.5, -3, 3),                  # centro
        (-31, -25, -0.5, 0.5), (25, 31, -0.5, 0.5),                           # desde las paredes
    ]
    mapas.append({"clave": "laberinto", "nombre": "Laberinto", "descripcion": "Paredes por todas partes, con dash",
                  "paredes": laberinto, "bolsillos": {}, "habilidad": "dash"})

    # --- VALLAS (con salto): vallas bajas que se pueden saltar ---
    vallas = [(-20, -8, -12.5, -11.5), (8, 20, -12.5, -11.5), (-20, -8, 11.5, 12.5), (8, 20, 11.5, 12.5),
              (-6, 6, -0.5, 0.5), (-0.5, 0.5, -24, -16), (-0.5, 0.5, 16, 24),
              (-26.5, -25.5, -6, 6), (25.5, 26.5, -6, 6)]
    mapas.append({"clave": "vallas", "nombre": "Vallas", "descripcion": "Salta vallas y la bomba · J1 E · J2 P · 2 s",
                  "paredes": vallas, "bolsillos": {}, "habilidad": "salto"})

    # --- DIAGONALES (con escudo): ocho bloques en dos diagonales que se cruzan en el centro ---
    diagonales = [bloque(d * sx, d * sz, 4, 4) for d in (9, 19) for sx in (1, -1) for sz in (1, -1)]
    mapas.append({"clave": "diagonales", "nombre": "Diagonales",
                  "descripcion": "Escudo: la bomba no te toca 1,2 s · 4 s",
                  "paredes": diagonales, "bolsillos": {}, "habilidad": "escudo"})

    # --- ISLAS (con imán): cuatro islas grandes; el imán no atraviesa paredes ---
    islas = [bloque(13 * sx, 13 * sz, 8, 8) for sx in (1, -1) for sz in (1, -1)]
    mapas.append({"clave": "islas", "nombre": "Islas",
                  "descripcion": "Imán: atrae al rival más cercano · 5 s",
                  "paredes": islas, "bolsillos": {}, "habilidad": "iman"})

    # --- REJILLA (con trampas): 16 pilares en cuadrícula ---
    rejilla = [bloque(x, z, 2, 2) for x in (-21, -7, 7, 21) for z in (-21, -7, 7, 21)]
    mapas.append({"clave": "rejilla", "nombre": "Rejilla",
                  "descripcion": "Trampa: congela 1 s al que la pisa · 5 s",
                  "paredes": rejilla, "bolsillos": {}, "habilidad": "trampa"})

    # --- RULETA: el clásico, pero cada ronda toca un poder distinto al azar ---
    mapas.append(dict(clasico, clave="ruleta", nombre="Ruleta",
                      descripcion="El clásico · cada ronda, un poder al azar", habilidad="ruleta"))

    # --- EL CLÁSICO CON LOS PODERES NUEVOS ---
    for clave, nombre, descripcion in (
            ("muro", "Clásico + muro", "Una pared delante de ti 1 s: tus rivales no la cruzan · 4 s"),
            ("bumeran", "Clásico + bumerán", "Lanza la bomba; si no da a nadie, vuelve · 4 s"),
            ("confusion", "Clásico + confusión", "Disparo que pone los controles al revés 2 s · 4 s"),
            ("tele", "Clásico + teletransporte", "Apareces 9 pasos más adelante · 4 s"),
            ("lento", "Clásico + cámara lenta", "Tus rivales van más lentos 2 s · 6 s")):
        mapas.append(dict(clasico, clave=clave, nombre=nombre, descripcion=descripcion, habilidad=clave))

    # --- DUNAS (con muro): filas de dunas bajas, unas a la izquierda y otras a la derecha ---
    dunas = [(-24, -12, -18.5, -17.5), (0, 12, -18.5, -17.5), (-12, 0, -9.5, -8.5), (12, 24, -9.5, -8.5),
             (-24, -12, 8.5, 9.5), (0, 12, 8.5, 9.5), (-12, 0, 17.5, 18.5), (12, 24, 17.5, 18.5)]
    mapas.append({"clave": "dunas", "nombre": "Dunas", "descripcion": "Filas de dunas en el desierto, con muro",
                  "paredes": dunas, "bolsillos": {}, "habilidad": "muro"})

    # --- RELOJ DE ARENA (con cámara lenta): dos bulbos unidos por un cuello en el centro ---
    reloj_arena = []
    for s in (-1, 1):
        for ancho, hasta in ((4, 8), (10, 14), (16, 20)):
            if ancho == 4:
                reloj_arena.append((-4, 4, *sorted((31 * s, hasta * s))))
            else:
                reloj_arena.append((-ancho, -ancho + 6, *sorted((31 * s, hasta * s))))
                reloj_arena.append((ancho - 6, ancho, *sorted((31 * s, hasta * s))))
    reloj_arena += [bloque(25 * sx, 17 * sz, 3, 3) for sx in (1, -1) for sz in (1, -1)]
    mapas.append({"clave": "reloj_arena", "nombre": "Reloj de Arena",
                  "descripcion": "Dos bulbos y un cuello estrecho, con cámara lenta",
                  "paredes": reloj_arena, "bolsillos": {}, "habilidad": "lento"})

    # --- RAYOS (con confusión): dos rayos en zigzag ---
    rayos = [(-22, -6, -15, -14), (-7, -6, -15, -7), (-7, 12, -8, -7),
             (6, 22, 14, 15), (6, 7, 7, 15), (-12, 7, 7, 8),
             bloque(-20, 21, 3, 3), bloque(20, -21, 3, 3)]
    mapas.append({"clave": "rayos", "nombre": "Rayos", "descripcion": "Dos rayos en zigzag, con confusión",
                  "paredes": rayos, "bolsillos": {}, "habilidad": "confusion"})

    # --- MOLINO (con teletransporte): un molinillo de viento de cuatro aspas ---
    molino = [(2, 14, -0.5, 0.5), (13.5, 14.5, 0.5, 8),          # aspa derecha
              (-0.5, 0.5, 2, 14), (-8, -0.5, 13.5, 14.5),        # aspa de abajo
              (-14, -2, -0.5, 0.5), (-14.5, -13.5, -8, -0.5),    # aspa izquierda
              (-0.5, 0.5, -14, -2), (0.5, 8, -14.5, -13.5)]      # aspa de arriba
    molino += [bloque(23 * sx, 23 * sz, 4, 4) for sx in (1, -1) for sz in (1, -1)]
    mapas.append({"clave": "molino", "nombre": "Molino", "descripcion": "Un molinillo de cuatro aspas, con teletransporte",
                  "paredes": molino, "bolsillos": {}, "habilidad": "tele"})

    # --- OJO DEL HURACÁN (con teletransporte): dos anillos con huecos, como un remolino.
    # El de fuera tiene los huecos arriba y abajo; el de dentro, a izquierda y derecha:
    # para llegar al centro hay que dar la vuelta... o teletransportarse a través.
    huracan = []
    for s in (-1, 1):
        a, b = sorted((14.5 * s, 15.5 * s))            # anillo de fuera (mide 31 x 31)
        huracan += [(-15.5, -3, a, b), (3, 15.5, a, b),  # arriba / abajo, con hueco en medio
                    (a, b, -15.5, 15.5)]                 # izquierda / derecha, enteros
        a, b = sorted((6.5 * s, 7.5 * s))                # anillo de dentro (mide 15 x 15)
        huracan += [(-7.5, 7.5, a, b),                   # arriba / abajo, enteros
                    (a, b, -7.5, -2.5), (a, b, 2.5, 7.5)]  # izquierda / derecha, con hueco
    huracan += [bloque(24 * sx, 24 * sz, 3, 3) for sx in (1, -1) for sz in (1, -1)]
    mapas.append({"clave": "huracan", "nombre": "Ojo del Huracán",
                  "descripcion": "Dos anillos con huecos, como un remolino, con teletransporte",
                  "paredes": huracan, "bolsillos": {}, "habilidad": "tele"})

    # --- CORAZÓN DEL TIEMPO (ruleta): la esfera de un reloj, con sus 12 horas y sus agujas ---
    corazon = [bloque(round(24 * math.cos(k * math.pi / 6), 2), round(24 * math.sin(k * math.pi / 6), 2), 2.5, 2.5)
               for k in range(12)]
    corazon += [bloque(0, 0, 5, 5), (-0.5, 0.5, -13, -2.5), (2.5, 15, -0.5, 0.5)]
    mapas.append({"clave": "corazon", "nombre": "Corazón del Tiempo",
                  "descripcion": "La esfera de un reloj · cada ronda, un poder al azar",
                  "paredes": corazon, "bolsillos": {}, "habilidad": "ruleta"})

    # --- DOBLE PODER: el clásico con dos poderes. El primero (E / P) es el del mapa;
    # el segundo (Q / Ñ o 0) toca al azar en cada ronda. Los bots tienen los mismos dos.
    for hab in ("dash", "misil", "salto", "escudo", "iman", "trampa",
                "muro", "bumeran", "confusion", "tele", "lento"):
        nombre = NOMBRE_HABILIDAD[hab]
        mapas.append(dict(clasico, clave="doble_" + hab, nombre=f"Doble: {nombre} + ?",
                          descripcion=f"{nombre.capitalize()} (E/P) + otro al azar cada ronda (Q/Ñ)",
                          habilidad=hab, doble=True))

    # --- el CLÁSICO con los poderes que sólo tenían su propio mapa ---
    for clave, nombre, descripcion in (
            ("salto", "Clásico + salto", "Salta por encima de las paredes y de la bomba · 2 s"),
            ("escudo", "Clásico + escudo", "1,2 s en los que no te pueden pasar la bomba · 4 s"),
            ("iman", "Clásico + imán", "Atrae hacia ti al rival más cercano · 5 s"),
            ("trampa", "Clásico + trampa", "Trampa de hielo: el que la pisa, congelado 1 s · 5 s")):
        mapas.append(dict(clasico, clave=clave, nombre=nombre, descripcion=descripcion, habilidad=clave))

    # --- ORDEN DE LA LISTA: primero el Clásico; luego todos los "Clásico + poder"; luego la
    # Ruleta; luego todos los "Doble" (2 poderes); y después los demás mapas, en el orden de arriba.
    poderes = ("dash", "misil", "salto", "escudo", "iman", "trampa",
               "muro", "bumeran", "confusion", "tele", "lento")
    orden = ["clasico"] + list(poderes) + ["ruleta"] + ["doble_" + hab for hab in poderes]
    por_clave = {m["clave"]: m for m in mapas}
    return [por_clave[c] for c in orden] + [m for m in mapas if m["clave"] not in orden]


MAPAS = definir_mapas()


# ---------------------------------------------------------------------------
# MAPA
# ---------------------------------------------------------------------------
class Mapa:
    """Arena cuadrada de 62 x 62 con las paredes de uno de los MAPAS."""

    def __init__(self, definicion):
        self.clave = definicion["clave"]
        self.nombre = definicion["nombre"]
        self.habilidad = definicion.get("habilidad")         # None, "dash", "misil" o "salto"
        self.doble = definicion.get("doble", False)          # True: además, un 2º poder al azar
        self.media = definicion.get("tamano", MEDIA_ARENA)    # las paredes de fuera están en ±media
        self.salida_x = definicion.get("salida_x", 20)
        # Miniparedes: rectángulos (x_min, x_max, z_min, z_max)
        self.miniparedes = list(definicion["paredes"])
        # Bolsillos (escondites detrás de una pared): centro, dos entradas y su zona
        self.bolsillos = definicion["bolsillos"]
        self.nodos_fijos = definicion.get("nodos")
        # Muros del poder "muro": paredes que duran 1 segundo (las pone y las quita el Juego).
        # Sólo frenan a los ENEMIGOS del que los pone: bloquean[equipo] = los muros que no
        # deja cruzar a ese equipo. La bomba, los misiles y los compañeros sí los cruzan.
        self.temporales = []
        self.bloquean = {}
        # Red de navegación para los bots
        self.nav = Navegacion(self)

    # ----------------------------------------------------------- colisiones
    def resolver_colision(self, pos, r, con_paredes=True, equipo=None):
        """Saca un círculo (pos, r) de las paredes. Modifica pos directamente.
        Al empujar sólo en la dirección de la pared, el personaje 'resbala' por ella.
        con_paredes=False (saltando): sólo cuentan las paredes de fuera.
        equipo: el del personaje; los muros de su propio equipo no le frenan."""
        lim = self.media - r
        pos.x = max(-lim, min(lim, pos.x))
        pos.y = max(-lim, min(lim, pos.y))
        # (los muros del poder, primero: así nadie acaba dentro de una pared de verdad)
        muros = self.temporales if equipo is None else self.bloquean.get(equipo, ())
        paredes = (list(muros) + self.miniparedes if muros else self.miniparedes) if con_paredes else ()
        for (x0, x1, z0, z1) in paredes:
            cx = min(max(pos.x, x0), x1)
            cz = min(max(pos.y, z0), z1)
            dx, dz = pos.x - cx, pos.y - cz
            d2 = dx * dx + dz * dz
            if d2 >= r * r:
                continue
            if d2 > 1e-9:
                d = math.sqrt(d2)
                k = (r - d) / d
                pos.x += dx * k
                pos.y += dz * k
            else:
                # el centro está dentro del rectángulo: sale por el lado más cercano
                opciones = [(pos.x - x0, 0), (x1 - pos.x, 1), (pos.y - z0, 2), (z1 - pos.y, 3)]
                _, lado = min(opciones)
                if lado == 0:
                    pos.x = x0 - r
                elif lado == 1:
                    pos.x = x1 + r
                elif lado == 2:
                    pos.y = z0 - r
                else:
                    pos.y = z1 + r

    def linea_libre(self, a, b, margen=MARGEN_NAV):
        """True si el segmento a-b no pasa a menos de 'margen' de ninguna minipared.
        (Es lo que más veces se calcula en el juego: está escrito con números sueltos,
        sin Vector, para que vaya rápido.)"""
        ax, ay, bx, by = a.x, a.y, b.x, b.y
        minx, maxx = (ax, bx) if ax < bx else (bx, ax)
        miny, maxy = (ay, by) if ay < by else (by, ay)
        for (x0, x1, z0, z1) in self.miniparedes:
            # descarte rápido: la caja del segmento ni se acerca a la pared
            if maxx < x0 - margen or minx > x1 + margen or maxy < z0 - margen or miny > z1 + margen:
                continue
            if _segmento_toca_rect_rapido(ax, ay, bx, by, x0, x1, z0, z1, margen):
                return False
        return True

    def punto_valido(self, q, margen=1.3):
        """True si un personaje cabe en q con cierta holgura."""
        lim = self.media - margen
        if abs(q.x) > lim or abs(q.y) > lim:
            return False
        for (x0, x1, z0, z1) in self.miniparedes + self.temporales:
            cx = min(max(q.x, x0), x1)
            cz = min(max(q.y, z0), z1)
            if (q.x - cx) ** 2 + (q.y - cz) ** 2 < margen * margen:
                return False
        return True

    def en_bolsillo(self, q, esquina):
        """¿Está q dentro de ese bolsillo?"""
        return any(x0 < q.x < x1 and z0 < q.y < z1 for (x0, x1, z0, z1) in self.bolsillos[esquina]["zona"])

    # ------------------------------------------------------------- dibujo
    def dibujar(self, canvas):
        """El mapa no se mueve: se dibuja una sola vez al empezar."""
        ext = MEDIA_ARENA + GROSOR_PARED
        m = self.media
        # pared exterior (bloque oscuro) y suelo encima (en un mapa pequeño, el suelo es más pequeño)
        canvas.create_rectangle(*self._rect_pantalla(-ext, ext, -ext, ext), fill=COL_PARED, outline="")
        canvas.create_rectangle(*self._rect_pantalla(-m, m, -m, m), fill=COL_SUELO, outline="")
        # rejilla suave cada 5 unidades
        for v in range(-30, 31, 5):
            if abs(v) >= m:
                continue
            canvas.create_line(*a_pantalla(Vector(v, -m)), *a_pantalla(Vector(v, m)), fill=COL_REJILLA)
            canvas.create_line(*a_pantalla(Vector(-m, v)), *a_pantalla(Vector(m, v)), fill=COL_REJILLA)
        r = 4 * ESCALA
        ultimo = canvas.create_oval(CENTRO_X - r, CENTRO_Y - r, CENTRO_X + r, CENTRO_Y + r,
                                    outline=COL_REJILLA, width=2)
        # miniparedes
        for (x0, x1, z0, z1) in self.miniparedes:
            ultimo = canvas.create_rectangle(*self._rect_pantalla(x0, x1, z0, z1), fill=COL_MINIPARED,
                                             outline="")
        return ultimo           # la última figura del mapa (lo que va "en el suelo" se pone encima)

    @staticmethod
    def _rect_pantalla(x0, x1, z0, z1):
        return (*a_pantalla(Vector(x0, z0)), *a_pantalla(Vector(x1, z1)))


# ---------------------------------------------------------------------------
# NAVEGACIÓN (para que los bots rodeen las paredes)
# ---------------------------------------------------------------------------
class Navegacion:
    """Grafo de puntos clave del mapa. Los bots calculan caminos y distancias
    'reales' (rodeando las paredes) con Dijkstra sobre este grafo."""

    def __init__(self, mapa):
        self.mapa = mapa
        if mapa.nodos_fijos is not None:
            nodos = [Vector(n) for n in mapa.nodos_fijos]
        else:
            nodos = self._nodos_automaticos(mapa)
        self.nodos = nodos
        n = len(nodos)
        # aristas entre nodos que se ven (precalculado una vez)
        self.ady = [[] for _ in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                if mapa.linea_libre(nodos[i], nodos[j]):
                    d = nodos[i].distance_to(nodos[j])
                    self.ady[i].append((j, d))
                    self.ady[j].append((i, d))

        # puntos candidatos para huir (rejilla + bolsillos)
        self.candidatos = []
        borde = mapa.media - 4
        n = int(borde * 2 // 6) + 1
        inicio = -(n - 1) * 3
        for i in range(n):
            for k in range(n):
                q = Vector(inicio + 6 * i, inicio + 6 * k)
                if mapa.punto_valido(q, 1.4):
                    self.candidatos.append(q)
        for b in mapa.bolsillos.values():
            self.candidatos.append(Vector(b["centro"]))

        # caché de visibilidad de los puntos fijos (y de los de este frame)
        self._vis_cache = {}
        self._vis_frame = {}
        fijos = list(self.candidatos)
        for b in mapa.bolsillos.values():
            fijos += [b["centro"], b["entradas"][0], b["entradas"][1]]
        for q in fijos:
            self._vis_cache[(q.x, q.y)] = self._calcular_visibles(q)

    @staticmethod
    def _nodos_automaticos(mapa):
        """Un punto junto a cada esquina de cada pared (por fuera, en diagonal), más el
        centro y los bolsillos. Rodear una pared = ir de esquina en esquina."""
        candidatos = [Vector(0, 0)]
        for (x0, x1, z0, z1) in mapa.miniparedes:
            for x, dx in ((x0, -1.6), (x1, 1.6)):
                for z, dz in ((z0, -1.6), (z1, 1.6)):
                    candidatos.append(Vector(x + dx, z + dz))
        for b in mapa.bolsillos.values():
            candidatos += [b["centro"], *b["entradas"]]
        nodos = []
        for q in candidatos:
            if mapa.punto_valido(q, 1.2) and all(q.distance_to(n) > 0.5 for n in nodos):
                nodos.append(Vector(q))
        return nodos

    def _calcular_visibles(self, q):
        return [(i, q.distance_to(nd)) for i, nd in enumerate(self.nodos)
                if self.mapa.linea_libre(q, nd)]

    def visibles(self, q):
        """Nodos que se ven desde q, con su distancia. Los puntos fijos están guardados desde
        el principio; los demás (las posiciones de los personajes) se guardan durante un frame,
        porque en un mismo frame se preguntan muchas veces."""
        clave = (q.x, q.y)
        cache = self._vis_cache.get(clave)
        if cache is not None:
            return cache
        cache = self._vis_frame.get(clave)
        if cache is None:
            cache = self._calcular_visibles(q)
            self._vis_frame[clave] = cache
        return cache

    def nuevo_frame(self):
        """Olvida lo guardado del frame anterior (los personajes se han movido)."""
        self._vis_frame = {}

    def campo(self, origen, peligros=()):
        """Dijkstra desde 'origen'. 'peligros' = [(punto, radio)] encarece pasar cerca."""
        n = len(self.nodos)
        castigo = [0.0] * n
        for (c, radio) in peligros:
            for i, nd in enumerate(self.nodos):
                d = nd.distance_to(c)
                if d < radio:
                    castigo[i] += (radio - d) * 3.0
        dist = [math.inf] * n
        padre = [-1] * n
        cola = []
        for i, d in self.visibles(origen):
            dd = d + castigo[i]
            if dd < dist[i]:
                dist[i] = dd
                heapq.heappush(cola, (dd, i))
        while cola:
            d, i = heapq.heappop(cola)
            if d > dist[i]:
                continue
            for j, w in self.ady[i]:
                nd = d + w + castigo[j]
                if nd < dist[j]:
                    dist[j] = nd
                    padre[j] = i
                    heapq.heappush(cola, (nd, j))
        return Campo(self, Vector(origen), dist, padre)


class Campo:
    """Resultado de un Dijkstra: distancias y caminos desde un origen."""

    def __init__(self, nav, origen, dist, padre):
        self.nav = nav
        self.origen = origen
        self.dist = dist
        self.padre = padre
        self._cache = {}

    def distancia(self, q):
        """Distancia rodeando paredes desde el origen hasta q."""
        clave = (q.x, q.y)
        if clave in self._cache:
            return self._cache[clave]
        mejor = math.inf
        if self.nav.mapa.linea_libre(self.origen, q):
            mejor = self.origen.distance_to(q)
        for i, d in self.nav.visibles(q):
            v = self.dist[i] + d
            if v < mejor:
                mejor = v
        if mejor == math.inf:
            # respaldo (no debería pasar): línea recta con un recargo
            mejor = self.origen.distance_to(q) * 1.5
        self._cache[clave] = mejor
        return mejor

    def camino(self, q):
        """Lista de puntos para ir desde el origen hasta q."""
        if self.nav.mapa.linea_libre(self.origen, q):
            return [Vector(q)]
        mejor, mejor_i = math.inf, -1
        for i, d in self.nav.visibles(q):
            if self.dist[i] + d < mejor:
                mejor, mejor_i = self.dist[i] + d, i
        if mejor_i < 0:
            return [Vector(q)]
        ruta = []
        i = mejor_i
        while i != -1:
            ruta.append(Vector(self.nav.nodos[i]))
            i = self.padre[i]
        ruta.reverse()
        ruta.append(Vector(q))
        return ruta


class CampoConTele:
    """Como un Campo, pero para un rival que puede cruzar paredes: con el teletransporte
    (salta 9 pasos) o con el bumerán (la bomba vuela 13 pasos). Además de ir rodeando
    paredes, puede ir en línea recta y cubrir los últimos 'alcance' pasos a través de la pared.
    Así los bots saben que una pared no les protege de eso."""

    def __init__(self, campo, alcance):
        self.campo = campo
        self.origen = campo.origen
        self.alcance = alcance

    def distancia(self, q):
        rodeando = self.campo.distancia(q)
        saltando = max(0.0, self.origen.distance_to(q) - self.alcance) + 1.5
        return min(rodeando, saltando)

    def camino(self, q):
        return self.campo.camino(q)


# ---------------------------------------------------------------------------
# BOMBA
# ---------------------------------------------------------------------------
class Bomba:
    """La única bomba: quién la tiene, el temporizador y los pases."""

    def __init__(self):
        self.reiniciar(None)

    def reiniciar(self, portador, segundos=TIEMPO_BOMBA):
        self.portador = portador
        self.decimas = int(round(segundos * 10))        # el tiempo se guarda en décimas
        self.acumulado = 0.0
        self.bloqueado = None       # el que acaba de pasarla: no se le puede devolver todavía
        self.bloqueo = 0.0          # segundos que le quedan a ese bloqueo
        self.vuelo = None           # bumerán: la bomba va volando (pos, dir, fase "ida" o "vuelta")

    def posicion(self):
        """Dónde está la bomba: en la punta del palito o, si la han lanzado, volando."""
        return self.vuelo["pos"] if self.vuelo else self.portador.punta()

    @property
    def tiempo(self):
        return self.decimas / 10.0

    def puede_pasar_a(self, p):
        """Se le puede pasar a cualquiera menos al que te la acaba de pasar (durante 1,05 s)."""
        return not (p is self.bloqueado and self.bloqueo > 0)

    def bloqueo_para(self, p):
        """Segundos que faltan para poder pasársela a p (0 si ya se puede)."""
        return self.bloqueo if p is self.bloqueado else 0.0

    def actualizar(self, dt):
        """Baja el tiempo de 0,1 en 0,1. Devuelve True si explota."""
        self.bloqueo = max(0.0, self.bloqueo - dt)
        self.acumulado += dt
        while self.acumulado >= 0.1 and self.decimas > 0:
            self.acumulado -= 0.1
            self.decimas -= 1
        return self.decimas <= 0

    def contactos(self, personajes, mapa):
        """Personajes vivos (rivales o compañeros) cuyo círculo toca la bomba.
        Como en Roblox, la bomba también toca a través de las paredes.
        'personajes' debe ser la lista de vivos."""
        h = self.portador
        punta = self.posicion()
        res = set()
        if h.en_el_aire and not self.vuelo:
            return res              # saltando, su bomba va por el aire: no toca a nadie
        for p in personajes:
            if p is h or p.protegido:
                continue            # al que salta le pasa por debajo; el escudo la para
            if p.pos.distance_to(punta) <= RADIO + RADIO_BOMBA:
                res.add(p)          # (la bomba cruza todas las paredes, también los muros)
        return res

    def comprobar_pase(self, personajes, mapa):
        """Pasa la bomba a quien la esté tocando, aunque ya estuviera dentro antes
        (no hace falta salir y volver a entrar). Vale cualquiera (rival o compañero)
        menos el que te la acaba de pasar, mientras dure su bloqueo de 1,05 s:
        si sigue dentro cuando se le acaba el bloqueo, se la lleva en ese momento.
        Devuelve (anterior, receptor) o None."""
        candidatos = [p for p in self.contactos(personajes, mapa) if self.puede_pasar_a(p)]
        if not candidatos:
            return None
        punta = self.posicion()
        receptor = min(candidatos, key=lambda p: p.pos.distance_to(punta))
        anterior = self.portador
        self.portador = receptor
        self.vuelo = None           # si iba volando (bumerán), ya la tiene el que ha tocado
        # sólo el que la ha pasado queda bloqueado: no se la pueden devolver en 1,05 s
        self.bloqueado = anterior
        self.bloqueo = COOLDOWN_PASE
        return anterior, receptor

    # ------------------------------------------------------------- dibujo
    def crear_dibujo(self, cv):
        """Crea (una vez) las figuras de la mano y la bomba. Todas llevan la etiqueta 'bomba'."""
        self.id_palo = cv.create_line(0, 0, 0, 0, fill=COL_MADERA, width=4, tags="bomba")
        self.id_bola = cv.create_oval(0, 0, 0, 0, fill=COL_BOMBA, outline="", tags="bomba")
        self.id_brillo = cv.create_oval(0, 0, 0, 0, fill="#5a5a5f", outline="", tags="bomba")
        # anillo alrededor del que no puede recibirla de vuelta todavía
        self.id_anillo = cv.create_oval(0, 0, 0, 0, outline="#8c919b", width=2, dash=(4, 3), tags="bomba")
        self.id_chispa = cv.create_oval(0, 0, 0, 0, fill="#ffaa28", outline="", tags="bomba")
        self.id_fondo_txt = cv.create_rectangle(0, 0, 0, 0, fill=COL_CAJA_OSCURA, outline="", tags="bomba")
        self.id_txt = cv.create_text(0, 0, text="", font=(FUENTE, -15, "bold"), anchor="s", tags="bomba")

    def actualizar_dibujo(self, cv, visible, t_anim):
        if not visible:
            cv.itemconfigure("bomba", state="hidden")
            return
        cv.itemconfigure("bomba", state="normal")
        h = self.portador
        x0, y0 = a_pantalla(h.pos + h.mira * RADIO)
        x1, y1 = a_pantalla(self.posicion())
        if self.vuelo:                  # lanzada: el palito se queda vacío (muy corto)
            x1p, y1p = a_pantalla(h.pos + h.mira * (RADIO + 0.6))
            cv.coords(self.id_palo, x0, y0, x1p, y1p)
        rb = RADIO_BOMBA * ESCALA
        # el palito (la "mano") y la bomba en la punta
        if not self.vuelo:
            cv.coords(self.id_palo, x0, y0, x1, y1)
        coords_circulo(cv, self.id_bola, (x1, y1), rb)
        coords_circulo(cv, self.id_brillo, (x1 - 2, y1 - 2), 2)
        # anillo discontinuo alrededor del que te la acaba de pasar (no se le puede devolver aún)
        b = self.bloqueado
        if b is not None and self.bloqueo > 0 and b.vivo:
            coords_circulo(cv, self.id_anillo, a_pantalla(b.pos), RADIO * ESCALA + 5)
            cv.itemconfigure(self.id_anillo, state="normal")
        else:
            cv.itemconfigure(self.id_anillo, state="hidden")
        # chispa de la mecha (parpadea)
        coords_circulo(cv, self.id_chispa, (x1 + rb - 1, y1 - rb + 1), 2)
        cv.itemconfigure(self.id_chispa, state="normal" if int(t_anim * 12) % 2 == 0 else "hidden")
        # el tiempo encima de la bomba, sobre una cajita oscura
        t = self.tiempo
        cv.coords(self.id_txt, x1, y1 - rb - 4)
        cv.itemconfigure(self.id_txt, text=formato_tiempo(t), fill=color_tiempo(t))
        bx0, by0, bx1, by1 = cv.bbox(self.id_txt)
        cv.coords(self.id_fondo_txt, bx0 - 4, by0, bx1 + 4, by1)


# ---------------------------------------------------------------------------
# PERSONAJES
# ---------------------------------------------------------------------------
class Personaje:
    """Base común: círculo con dirección. La bomba se dibuja aparte."""
    corona = False          # los jefes llevan corona
    es_jefe = False

    def __init__(self, nombre, equipo, color):
        self.nombre = nombre
        self.equipo = equipo
        self.color = color
        self.pos = Vector()
        self.mira = Vector(1, 0)        # hacia dónde mira (vector unitario)
        self.dir_mov = Vector()         # hacia dónde se mueve este frame (unitario o cero)
        self.vivo = True                # False = ha explotado y está fuera hasta la próxima ronda
        self._dibujado_vivo = None      # para cambiar el dibujo sólo cuando muere o revive
        # habilidades (poderes): las del mapa, o las propias si es un jefe. Se usan con E / P
        self.habilidades = []           # p. ej. ["dash"]; los jefes tienen varias
        self.cds = {}                   # cooldown que le queda a cada habilidad
        self.pide_habilidad = None      # habilidad que quiere usar este frame (tecla, o decisión del bot)
        self.dash_t = 0.0               # > 0 mientras dura el impulso del dash
        self.dash_dir = Vector()
        self.estela = []                # posiciones recientes durante el dash (para dibujar la estela)
        self.salto_t = 0.0              # > 0 mientras está en el aire
        self.congelado_t = 0.0          # > 0 mientras está congelado (misil o trampa)
        self.escudo_t = 0.0             # > 0 mientras tiene el escudo puesto
        self.empuje_t = 0.0             # > 0 mientras un imán tira de él
        self.empuje_dir = Vector()
        self.bono_vel = 0.0             # los jefes corren un poco más
        self.confuso_t = 0.0            # > 0: controles al revés (le ha dado un disparo de confusión)
        self.lento_t = 0.0              # > 0: va a cámara lenta

    def colocar(self, x, z, mira):
        self.pos = Vector(x, z)
        self.mira = Vector(mira)
        self.dir_mov = Vector()
        self.vivo = True
        self.parar_habilidades()
        self.cds = {}

    def parar_habilidades(self):
        self.pide_habilidad = None
        self.dash_t = 0.0
        self.salto_t = 0.0
        self.congelado_t = 0.0
        self.escudo_t = 0.0
        self.empuje_t = 0.0
        self.confuso_t = 0.0
        self.lento_t = 0.0
        self.estela = []

    @property
    def en_el_aire(self):
        """Saltando: pasa por encima de las paredes y la bomba no le toca."""
        return self.salto_t > 0

    @property
    def protegido(self):
        """La bomba no le puede tocar: saltando o con el escudo puesto."""
        return self.salto_t > 0 or self.escudo_t > 0

    def lista_para(self, hab):
        """¿Tiene esa habilidad y ya se le ha acabado el cooldown?"""
        return hab in self.habilidades and self.cds.get(hab, 0.0) <= 0

    def barra_cooldown(self, i=0):
        """(lo que le queda, total) del cooldown del poder número i, o None si está listo."""
        if i < len(self.habilidades):
            hab = self.habilidades[i]
            if self.cds.get(hab, 0.0) > 0:
                return self.cds[hab], COOLDOWN_HABILIDAD[hab]
        return None

    def velocidad(self, bomba):
        if self.empuje_t > 0:
            return VEL_EMPUJE
        lento = LENTO_FACTOR if self.lento_t > 0 else 1.0
        if self.dash_t > 0:
            return VEL_DASH * lento
        base = VEL_CON_BOMBA if bomba.portador is self else VEL_SIN_BOMBA
        return (base + self.bono_vel) * lento

    def actualizar_habilidad(self, juego, dt):
        """Usa la habilidad pedida si la tiene y está lista:
        - dash: va recto hacia donde miraba al empezar (y la bomba apunta hacia ahí);
        - misil: sale un misil hacia delante (lo crea el Juego);
        - salto: un rato en el aire;
        - escudo: un rato en el que la bomba no le toca;
        - imán: atrae al rival más cercano (si hay alguno a tiro);
        - trampa: deja una trampa en el suelo;
        - muro: una pared delante durante 1 s (no deja pasar a los enemigos; la bomba sí);
        - bumerán: con la bomba, la lanza hacia delante; si no le da a nadie, vuelve;
        - confusión: un disparo que pone los controles al revés al que toca;
        - teletransporte: aparece 9 unidades más adelante (aunque haya una pared);
        - cámara lenta: los rivales van más lentos un rato.
        Los que no se pueden usar en ese momento (bumerán sin bomba, imán sin nadie a tiro...)
        no gastan el cooldown.
        Si está congelado, no se mueve ni puede usarlas. Si un imán tira de él, va hacia allí."""
        for hab in self.cds:
            self.cds[hab] = max(0.0, self.cds[hab] - dt)
        self.dash_t = max(0.0, self.dash_t - dt)
        self.salto_t = max(0.0, self.salto_t - dt)
        self.congelado_t = max(0.0, self.congelado_t - dt)
        self.escudo_t = max(0.0, self.escudo_t - dt)
        self.empuje_t = max(0.0, self.empuje_t - dt)
        self.confuso_t = max(0.0, self.confuso_t - dt)
        self.lento_t = max(0.0, self.lento_t - dt)
        if self.congelado_t > 0:
            self.dir_mov = Vector()
            self.dash_t = 0.0
            self.pide_habilidad = None
        hab = self.pide_habilidad
        if hab and self.lista_para(hab) and self.dash_t <= 0 and self.salto_t <= 0 and self.empuje_t <= 0:
            usada = True
            if hab == "dash":
                self.dash_t = DASH_DURACION
                self.dash_dir = Vector(self.mira)
            elif hab == "salto":
                self.salto_t = SALTO_DURACION
            elif hab == "misil":
                juego.lanzar_misil(self)
            elif hab == "confusion":
                juego.lanzar_misil(self, "confusion")
            elif hab == "muro":
                usada = juego.poner_muro(self)
            elif hab == "bumeran":
                usada = juego.lanzar_bumeran(self)
            elif hab == "tele":
                usada = juego.teletransportar(self)
            elif hab == "lento":
                juego.camara_lenta(self)
            elif hab == "escudo":
                self.escudo_t = ESCUDO_DURACION
            elif hab == "iman":
                usada = juego.usar_iman(self)       # sin nadie a tiro no se gasta
            elif hab == "trampa":
                juego.poner_trampa(self)
            if usada:
                self.cds[hab] = COOLDOWN_HABILIDAD[hab]
        self.pide_habilidad = None
        if self.empuje_t > 0:
            self.dir_mov = Vector(self.empuje_dir)
        if self.dash_t > 0:
            self.dir_mov = Vector(self.dash_dir)
            self.mira = Vector(self.dash_dir)
            self.estela.append(Vector(self.pos))
            self.estela = self.estela[-7:]
        elif self.estela:
            self.estela.pop(0)          # al acabar, la estela se va borrando

    def punta(self):
        """Posición de la bomba (la punta del palito)."""
        return self.pos + self.mira * ALCANCE_PUNTA

    def decidir(self, juego, dt):
        """Cada subclase decide dir_mov y mira."""
        pass

    # ------------------------------------------------------------- dibujo
    # Se crean por separado (marcas, sombras, cuerpos, nombres) para que en el Canvas
    # las marcas de los eliminados queden en el suelo, debajo de todo, y los nombres encima.
    def crear_marca(self, cv):
        """Mancha quemada en el suelo que se ve cuando el personaje está eliminado."""
        self.id_marca = cv.create_oval(0, 0, 0, 0, fill="#9a948a", outline="#6a655d", width=2,
                                       state="hidden")
        self.id_marca_txt = cv.create_text(0, 0, text="X", fill="#4a463f",
                                           font=(FUENTE, -13, "bold"), state="hidden")

    def crear_sombra(self, cv):
        # estela del dash: 3 círculos del color del personaje, más claros
        self.ids_estela = [cv.create_oval(0, 0, 0, 0, fill=mezclar_color(self.color, COL_SUELO, f),
                                          outline="", state="hidden") for f in (0.45, 0.62, 0.78)]
        self.id_sombra = cv.create_oval(0, 0, 0, 0, fill=COL_SOMBRA, outline="")

    def crear_cuerpo(self, cv):
        self.id_cuerpo = cv.create_oval(0, 0, 0, 0, fill=self.color, outline=COL_BORDE,
                                        width=3 if self.corona else 2)
        # corona (sólo los jefes)
        self.id_corona = cv.create_polygon(0, 0, 0, 0, 0, 0, fill="#ffd23f", outline="#8a6d00", width=2,
                                           state="normal" if self.corona else "hidden")
        self.id_ojo = cv.create_oval(0, 0, 0, 0, fill=COL_BLANCO, outline="")
        self.id_pupila = cv.create_oval(0, 0, 0, 0, fill=COL_NEGRO, outline="")
        # anillo azul cuando está congelado (misil o trampa)
        self.id_hielo = cv.create_oval(0, 0, 0, 0, outline="#5cc8ff", width=3, state="hidden")
        # burbuja del escudo
        self.id_escudo = cv.create_oval(0, 0, 0, 0, outline="#22c7b8", width=3, dash=(5, 3), state="hidden")
        # cámara lenta: anillo gris de puntitos; confusión: un "?" morado encima
        self.id_lento = cv.create_oval(0, 0, 0, 0, outline="#8d99ae", width=3, dash=(2, 4), state="hidden")
        self.id_confuso = cv.create_text(0, 0, text="?", fill="#9b5de5", font=(FUENTE, -20, "bold"),
                                         state="hidden")
        # barrita de cooldown de la habilidad, debajo del personaje
        self.id_cd_fondo = cv.create_rectangle(0, 0, 0, 0, fill="#d6d6dc", outline="", state="hidden")
        self.id_cd_barra = cv.create_rectangle(0, 0, 0, 0, fill="#6b7080", outline="", state="hidden")
        # la del 2º poder (mapas "Doble"), justo debajo y en morado
        self.id_cd_fondo2 = cv.create_rectangle(0, 0, 0, 0, fill="#e2d6f3", outline="", state="hidden")
        self.id_cd_barra2 = cv.create_rectangle(0, 0, 0, 0, fill="#8a5cc7", outline="", state="hidden")

    def crear_nombre(self, cv):
        self.id_nombre = cv.create_text(0, 0, text=self.nombre,          # nombre del color de su equipo
                                        fill=COL_AZUL if self.equipo == AZUL else "#c62828",
                                        font=(FUENTE, -13, "bold"), anchor="s")

    def actualizar_dibujo(self, cv):
        x, y = a_pantalla(self.pos)
        r = RADIO * ESCALA
        # al morir o revivir: mostrar el cuerpo o la marca del suelo
        if self._dibujado_vivo != self.vivo:
            self._dibujado_vivo = self.vivo
            estado_cuerpo = "normal" if self.vivo else "hidden"
            estado_marca = "hidden" if self.vivo else "normal"
            for item in (self.id_sombra, self.id_cuerpo, self.id_ojo, self.id_pupila, self.id_nombre):
                cv.itemconfigure(item, state=estado_cuerpo)
            if self.corona:
                cv.itemconfigure(self.id_corona, state=estado_cuerpo)
            cv.itemconfigure(self.id_marca, state=estado_marca)
            cv.itemconfigure(self.id_marca_txt, state=estado_marca)
        if not self.vivo:
            coords_circulo(cv, self.id_marca, (x, y), r * 0.9)
            cv.coords(self.id_marca_txt, x, y)
            for item in self.ids_estela + [self.id_cd_fondo, self.id_cd_barra, self.id_cd_fondo2, self.id_cd_barra2,
                                           self.id_hielo, self.id_escudo,
                                           self.id_lento, self.id_confuso]:
                cv.itemconfigure(item, state="hidden")
            return
        # estela del dash (de la posición más reciente a la más antigua)
        for k, item in enumerate(self.ids_estela):
            i = len(self.estela) - 2 - 2 * k
            if i >= 0:
                coords_circulo(cv, item, a_pantalla(self.estela[i]), r * (0.9 - 0.12 * k))
                cv.itemconfigure(item, state="normal")
            else:
                cv.itemconfigure(item, state="hidden")
        # salto: el cuerpo se ve más grande (más cerca de la cámara) y la sombra se queda
        # en el suelo, más pequeña y separada
        crece = 1.0
        if self.salto_t > 0:
            avance = 1 - self.salto_t / SALTO_DURACION
            crece = 1 + 0.4 * math.sin(math.pi * avance)
        rc = r * crece
        if self.salto_t > 0:
            # el que salta se ve por encima de los demás (y de las bombas), pero no del marcador
            for item in (self.id_cuerpo, self.id_ojo, self.id_pupila, self.id_hielo, self.id_corona,
                         self.id_nombre):
                cv.tag_lower(item, "hud")
        if crece > 1:
            coords_circulo(cv, self.id_sombra, (x + 2 + 10 * (crece - 1), y + 3 + 14 * (crece - 1)), r * 0.8)
        else:
            coords_circulo(cv, self.id_sombra, (x + 2, y + 3), r)
        coords_circulo(cv, self.id_cuerpo, (x, y), rc)
        # ojo: muestra hacia dónde mira
        coords_circulo(cv, self.id_ojo, a_pantalla(self.pos + self.mira * 0.52 * crece), 4 * crece)
        coords_circulo(cv, self.id_pupila, a_pantalla(self.pos + self.mira * 0.66 * crece), 2 * crece)
        alto_corona = 0
        if self.corona:
            w, h = 0.85 * ESCALA * crece, 0.95 * ESCALA * crece
            yb = y - rc + 3
            cv.coords(self.id_corona, x - w, yb, x - w, yb - h * 0.55, x - w * 0.5, yb - h * 0.2, x, yb - h,
                      x + w * 0.5, yb - h * 0.2, x + w, yb - h * 0.55, x + w, yb)
            alto_corona = h - 3
        cv.coords(self.id_nombre, x, y - rc - 2 - alto_corona)
        # congelado: anillo azul
        if self.congelado_t > 0:
            coords_circulo(cv, self.id_hielo, (x, y), rc + 4)
            cv.itemconfigure(self.id_hielo, state="normal")
        else:
            cv.itemconfigure(self.id_hielo, state="hidden")
        # escudo: burbuja alrededor (parpadea cuando se va a acabar)
        if self.escudo_t > 0 and (self.escudo_t > 0.3 or int(self.escudo_t * 20) % 2 == 0):
            coords_circulo(cv, self.id_escudo, (x, y), rc + 8)
            cv.itemconfigure(self.id_escudo, state="normal")
        else:
            cv.itemconfigure(self.id_escudo, state="hidden")
        if self.lento_t > 0:
            coords_circulo(cv, self.id_lento, (x, y), rc + 5)
            cv.itemconfigure(self.id_lento, state="normal")
        else:
            cv.itemconfigure(self.id_lento, state="hidden")
        if self.confuso_t > 0:
            bote = 3 * math.sin(self.confuso_t * 14)
            cv.coords(self.id_confuso, x + rc + 7, y - rc - 2 + bote)
            cv.itemconfigure(self.id_confuso, state="normal")
        else:
            cv.itemconfigure(self.id_confuso, state="hidden")
        # barritas de cooldown de los poderes (gris: el 1º; morada: el 2º): se van llenando
        # y desaparecen cuando ya se puede usar
        for i, (fondo, barra_id) in enumerate(((self.id_cd_fondo, self.id_cd_barra),
                                                (self.id_cd_fondo2, self.id_cd_barra2))):
            barra = self.barra_cooldown(i)
            if barra is not None:
                lleno = 1 - barra[0] / barra[1]
                yb = y + r + 6 + 6 * i
                cv.coords(fondo, x - 12, yb, x + 12, yb + 4)
                cv.coords(barra_id, x - 12, yb, x - 12 + 24 * lleno, yb + 4)
                cv.itemconfigure(fondo, state="normal")
                cv.itemconfigure(barra_id, state="normal")
            else:
                cv.itemconfigure(fondo, state="hidden")
                cv.itemconfigure(barra_id, state="hidden")


class Jugador(Personaje):
    """Humano controlado con el teclado (o, online, con las teclas que manda el invitado)."""
    remoto = False          # True: el invitado online (sus teclas llegan por la red)

    def __init__(self, nombre, equipo, color, *juegos_de_teclas, teclas_habilidad=(), teclas_habilidad2=()):
        super().__init__(nombre, equipo, color)
        # uno o varios juegos de teclas (arriba, abajo, izquierda, derecha), con el nombre de Tkinter
        self.juegos_de_teclas = juegos_de_teclas
        self.teclas_habilidad = teclas_habilidad    # tecla(s) del poder 1, p. ej. ("e",)
        self.teclas_habilidad2 = teclas_habilidad2  # tecla(s) del poder 2 (mapas "Doble"), p. ej. ("q",)

    def decidir(self, juego, dt):
        pulsadas = juego.teclas_remotas if self.remoto else juego.teclas_pulsadas
        dx = dz = 0
        for arriba, abajo, izq, der in self.juegos_de_teclas:
            dx += int(der in pulsadas) - int(izq in pulsadas)
            dz += int(abajo in pulsadas) - int(arriba in pulsadas)
        d = Vector(max(-1, min(1, dx)), max(-1, min(1, dz)))
        if self.confuso_t > 0:
            d = -d                      # confusión: W es S, A es D (y al revés)
        if d.length_squared() > 0:
            d = d.normalize()
            self.mira = Vector(d)       # mira hacia donde se mueve (también en diagonal)
            self.dir_mov = d
        else:
            self.dir_mov = Vector()     # se queda mirando a la última dirección


class Bot(Personaje):
    """Bot del equipo rojo, organizado por estados."""

    # Ventanas de pase (inicio, fin): el rival la recibe con ~7, ~5 o ~3 segundos.
    # Nunca entre 4,95 y 3,6 ni entre 2,3 y 0,85.
    VENTANAS_PASE = ((7.1, 6.6), (5.3, 4.96), (3.2, 2.35))
    MARGEN_ESQUINA = 0.8    # segundos de ventaja mínimos para meterse en un bolsillo

    # Dificultad: cada cuánto vuelve a pensar (los fáciles reaccionan tarde)
    REFLEJOS = {"facil": 0.30, "normal": 0.12, "dificil": 0.0}

    def __init__(self, nombre, equipo, color, retraso=0.0, nivel="dificil"):
        super().__init__(nombre, equipo, color)
        self.companero = None
        self.retraso = retraso      # desfase para que los dos bots no piensen en el mismo frame
        self.nivel = nivel
        self.reflejos = self.REFLEJOS[nivel]
        self.t_reflejo = 0.0
        self.dt_pendiente = 0.0
        self.invertido = False      # True si este frame camina al revés (confusión)
        self.reiniciar_ia()

    def reiniciar_ia(self):
        self.objetivo = None        # punto al que quiere ir (None = quieto)
        self.peligros = []          # zonas que evita al calcular el camino
        self.camino = []
        self.objetivo_plan = None
        self.t_replan = 0.0
        self.t_eval = self.retraso
        self.esquina = None         # bolsillo elegido
        self.esquina_vetada = None
        self.t_veto = 0.0
        self.saliendo_por = None    # entrada por la que está saliendo del bolsillo
        self.punto_huida = None
        self.grab_t = -1.0          # >= 0 mientras intenta coger la bomba
        self.t_huida_grab = 0.0     # huida tras un grab fallido
        self.t_sin_grab = 0.0
        self.relevo_t = 0.0         # > 0 mientras intenta pasarle la bomba a su compañero
        self.t_sin_relevo = 0.0     # espera antes de poder hacer otro relevo (evita ping-pong)
        self.modo_hold = None       # qué hace con la bomba: "hold", "acecho", "ataque", "relevo"
        self.objetivo_bomba = None  # rival al que quiere pasarle la bomba
        self.espera_actual = 0.0    # segundos que faltan para poder pasársela bien (con la bomba)
        self.margenes_esquinas = {} # segundos de ventaja con los que llegaría a cada bolsillo
        self.t_campo_abierto = 0.0  # > 0: ningún bolsillo es seguro, huye por campo abierto
        self.hold_mov = None        # en hold: None (quieto), "atras" (se aleja) o "delante" (le sigue)

    def companero_vivo(self):
        """El compañero, o None si no hay o está eliminado."""
        c = self.companero
        return c if (c is not None and c.vivo) else None

    # ================================================================ cerebro
    def decidir(self, juego, dt):
        """Piensa (pensar) y, si tiene los controles al revés (confusión), camina al contrario
        de lo que quería, como le pasaría a una persona."""
        if self.invertido:                      # deshacer el giro del frame anterior
            self.dir_mov = -self.dir_mov
            if self.dir_mov.length_squared() > 0:
                self.mira = Vector(self.dir_mov)
        self.pensar(juego, dt)
        self.invertido = self.confuso_t > 0 and self.dir_mov.length_squared() > 0
        if self.invertido:
            self.dir_mov = -self.dir_mov
            self.mira = Vector(self.dir_mov)

    def pensar(self, juego, dt):
        # Bots fáciles o normales: sólo vuelven a pensar cada 'reflejos' segundos; mientras,
        # siguen haciendo lo último que decidieron (como alguien que reacciona tarde)
        if self.reflejos > 0:
            self.dt_pendiente += dt
            self.t_reflejo -= dt
            if self.t_reflejo > 0:
                if juego.bomba.portador is self and self.dir_mov.length_squared() > 0 and (
                        self.modo_hold in ("hold", "acecho", "relevo", "pegado")
                        or (self.modo_hold == "ataque" and self.espera_actual > 0)):
                    self.dir_mov = self.direccion_segura(juego, self.dir_mov)
                    if self.dir_mov.length_squared() > 0:
                        self.mira = Vector(self.dir_mov)
                self.pide_habilidad = None
                return
            self.t_reflejo = self.reflejos * random.uniform(0.7, 1.3)
            dt, self.dt_pendiente = self.dt_pendiente, 0.0
        self.t_eval -= dt
        self.t_replan -= dt
        self.t_sin_grab = max(0.0, self.t_sin_grab - dt)
        self.t_huida_grab = max(0.0, self.t_huida_grab - dt)
        self.relevo_t = max(0.0, self.relevo_t - dt)
        self.t_sin_relevo = max(0.0, self.t_sin_relevo - dt)
        self.t_campo_abierto = max(0.0, self.t_campo_abierto - dt)
        if self.t_veto > 0:
            self.t_veto -= dt
            if self.t_veto <= 0:
                self.esquina_vetada = None
        self.peligros = []

        bomba = juego.bomba
        if bomba.portador is self:
            self.ia_con_bomba(juego)
        elif bomba.portador.equipo == self.equipo:
            self.ia_companero_con_bomba(juego)
        else:
            self.ia_rival_con_bomba(juego, dt)
        self.seguir_objetivo(juego)
        self.esquivar_bumeran(juego)
        # si me llega la bomba en mitad de un dash y no es momento de pasarla, freno el dash
        # (si no, el impulso podría meter la bomba en un rival en mal momento)
        if (juego.bomba.portador is self and self.dash_t > 0
                and not (self.modo_hold == "ataque" and self.espera_actual <= 0)):
            self.dash_t = 0.0
        self.pide_habilidad = self.quiere_habilidad(juego)

    def esquivar_bumeran(self, juego):
        """Si un rival ha lanzado la bomba (bumerán) y viene hacia mí en línea recta, me aparto
        hacia un lado (la bomba va recta: con apartarse un poco, no toca)."""
        b = juego.bomba
        v = b.vuelo
        if (v is None or b.portador.equipo == self.equipo or self.grab_t >= 0 or self.protegido
                or not b.puede_pasar_a(self)):
            return
        if v["fase"] == "ida":
            d = v["dir"]
            resto = BUMERAN_ALCANCE - v["recorrido"] + 2.0
        else:
            hacia = b.portador.punta() - v["pos"]
            d = normalizar(hacia, Vector(1, 0))
            resto = hacia.length() + 2.0
        rel = self.pos - v["pos"]
        delante = rel.dot(d)
        n = Vector(-d.y, d.x)
        lado = rel.dot(n)
        if delante < -1.5 or delante > resto or abs(lado) > RADIO + RADIO_BOMBA + 1.5:
            return
        huida = n if lado >= 0 else -n                  # hacia el lado en el que ya estoy
        # de las 8 direcciones, la más apartada de la línea que no me meta en una pared
        mejor = None
        for u in sorted(DIRECCIONES_WASD, key=lambda u: -u.dot(huida)):
            if u.dot(huida) < 0.3:
                break
            if juego.mapa.punto_valido(self.pos + u * 2.5, RADIO + 0.1):
                mejor = u
                break
        if mejor is None:
            mejor = max(DIRECCIONES_WASD, key=lambda u: u.dot(-huida))   # contra la pared: al otro lado
        self.dir_mov = Vector(mejor)
        self.mira = Vector(mejor)

    # orden en el que un bot con varias habilidades (un jefe) piensa en usarlas
    PRIORIDAD_HABILIDADES = ("escudo", "salto", "tele", "dash", "muro", "lento", "iman", "bumeran",
                             "misil", "confusion", "trampa")

    def quiere_habilidad(self, juego):
        """¿Qué habilidad uso ahora? Devuelve su nombre, o None."""
        if self.dash_t > 0 or self.salto_t > 0 or self.congelado_t > 0 or self.empuje_t > 0:
            return None
        decisiones = {"dash": self.quiere_dash, "misil": self.quiere_misil, "salto": self.quiere_saltar,
                      "escudo": self.quiere_escudo,
                      "iman": self.quiere_iman, "trampa": self.quiere_trampa,
                      "muro": self.quiere_muro, "bumeran": self.quiere_bumeran,
                      "confusion": self.quiere_confusion,
                      "tele": self.quiere_tele, "lento": self.quiere_lento}
        for hab in self.PRIORIDAD_HABILIDADES:
            if self.lista_para(hab) and decisiones[hab](juego):
                return hab
        return None

    def quiere_escudo(self, juego):
        """Escudo: como el salto (esquivar la bomba que está a punto de tocarme), pero sólo
        al final (menos de 1,3 s): así, cuando se acaba el escudo, ya no le da tiempo a
        pasármela. Antes, me la pasaría igual al acabarse... y más tarde, que es peor."""
        return juego.bomba.tiempo < 1.3 and self.quiere_saltar(juego)

    def quiere_iman(self, juego):
        """Imán: con la bomba y la ventana buena abierta, atraer al rival que persigo para
        que se coma la bomba (si está a tiro, pero no ya encima)."""
        bomba = juego.bomba
        r = self.objetivo_bomba
        if bomba.portador is not self or self.modo_hold != "ataque" or r is None or not r.vivo:
            return False
        if self.espera_actual > 0 or r.protegido or not bomba.puede_pasar_a(r):
            return False
        T = bomba.tiempo
        queda = next((T - fin for ini, fin in self.VENTANAS_PASE + (self.VENTANA_FINAL,)
                      if fin <= T <= ini), 0.0)
        dist = self.pos.distance_to(r.pos)
        return queda >= 0.4 and 6.0 < dist < IMAN_ALCANCE and juego.mapa.linea_libre(self.pos, r.pos, 0.0)

    def ventana_que_queda(self, T):
        """Segundos que quedan de la ventana buena de pase abierta ahora (0 si no hay)."""
        return next((T - fin for ini, fin in self.VENTANAS_PASE + (self.VENTANA_FINAL,)
                     if fin <= T <= ini), 0.0)

    def rival_portador_viene(self, juego, lejos):
        """Si un rival tiene la bomba, está a menos de 'lejos' y viene a por mí, lo devuelve.
        Sólo al final (menos de 1,3 s): con más tiempo, que me la pase no es grave (se la
        devuelvo luego), y escapar antes sólo hace que me la pase más tarde, que es peor."""
        bomba = juego.bomba
        h = bomba.portador
        if (h is self or h.equipo == self.equipo or self.grab_t >= 0 or bomba.bloqueo_para(self) > 0.2
                or bomba.tiempo > 1.3):
            return None
        d = self.pos.distance_to(h.pos)
        if d >= lejos or h.dir_mov.length_squared() == 0:
            return None
        if h.dir_mov.dot(normalizar(self.pos - h.pos, Vector(1, 0))) < 0.5:
            return None
        return h

    def quiere_muro(self, juego):
        """Muro: el rival con la bomba viene a por mí -> me giro hacia él y le pongo un muro
        delante, para frenarle mientras sigo huyendo. Sólo si no hay ya una pared en medio."""
        h = self.rival_portador_viene(juego, 7.5)
        if h is None or self.pos.distance_to(h.pos) < 3.0 or not juego.mapa.linea_libre(self.pos, h.pos, 0.0):
            return False
        self.mira = direccion_wasd(h.pos - self.pos, Vector(), False)   # el muro sale hacia donde miro
        return True

    def quiere_bumeran(self, juego):
        """Bumerán: con la bomba y la ventana buena abierta, lanzársela al rival que persigo
        si lo tengo justo delante, a tiro."""
        bomba = juego.bomba
        r = self.objetivo_bomba
        if (bomba.portador is not self or bomba.vuelo or self.modo_hold != "ataque" or r is None
                or not r.vivo or r.protegido or self.espera_actual > 0 or not bomba.puede_pasar_a(r)):
            return False
        if self.ventana_que_queda(bomba.tiempo) < 0.5:
            return False
        rel = r.pos - self.pos
        delante = rel.dot(self.mira)
        al_lado = abs(rel.x * self.mira.y - rel.y * self.mira.x)
        return 5.0 < delante < BUMERAN_ALCANCE - 1 and al_lado < RADIO + 0.4

    def quiere_tele(self, juego):
        """Teletransporte:
        - con la bomba: para plantarme al lado del rival cuando la ventana buena está abierta;
        - sin ella: para escapar cuando la bomba del rival está a punto de tocarme;
        - y para atajar: si para llegar a donde voy hay que dar mucha vuelta a una pared,
          la cruzo teletransportándome."""
        return self.tele_pase_o_escape(juego) or self.atajo_tele(juego)

    def atajo_tele(self, juego):
        """Si el camino rodeando paredes hasta mi objetivo es mucho más largo que en línea
        recta, busco la dirección (de las 8) en la que teletransportarme me ahorra más camino,
        sin caer cerca de la bomba del rival (ni, si la llevo yo, encima de un rival)."""
        obj = self.objetivo
        bomba = juego.bomba
        if (obj is None or self.grab_t >= 0 or self.confuso_t > 0 or bomba.vuelo
                or self.pos.distance_to(obj) < 6.0 or juego.mapa.linea_libre(self.pos, obj)):
            return False
        # sin la bomba, guardo el teletransporte para escapar al final: sólo atajo si lo
        # vuelvo a tener antes de los últimos 1,3 s (o si la bomba la lleva mi equipo)
        if (bomba.portador is not self and bomba.portador.equipo != self.equipo
                and bomba.tiempo - COOLDOWN_HABILIDAD["tele"] < 1.3):
            return False
        # con la bomba, lo guardo para el pase: sólo atajo si lo vuelvo a tener antes de atacar
        if bomba.portador is self and (self.modo_hold in ("ataque", "pegado")
                                       or self.espera_actual < COOLDOWN_HABILIDAD["tele"] + 0.5):
            return False
        campo_obj = juego.nav.campo(obj)                # distancias (rodeando) hasta el objetivo
        ahora = campo_obj.distancia(self.pos)
        if ahora < self.pos.distance_to(obj) + 8.0:
            return False                                # la vuelta es pequeña: no merece la pena
        mejor, mejor_u = 12.0, None                     # tiene que ahorrar al menos 12 de camino
        for u in DIRECCIONES_WASD:
            destino = juego.destino_tele(self, u)
            if destino is None or not self.aterrizaje_seguro(juego, destino, u):
                continue
            ahorro = ahora - campo_obj.distancia(destino)
            if ahorro > mejor:
                mejor, mejor_u = ahorro, u
        if mejor_u is None:
            return False
        self.mira = Vector(mejor_u)                     # me giro hacia allí y me teletransporto
        return True

    def aterrizaje_seguro(self, juego, destino, u):
        bomba = juego.bomba
        h = bomba.portador
        if h is self:                                   # con la bomba: que no toque a nadie al caer
            punta = destino + u * ALCANCE_PUNTA
            return all(destino.distance_to(r.pos) > 6.5 and punta.distance_to(r.pos) > 4.0
                       for r in juego.rivales_de(self))
        if h.equipo == self.equipo:                     # la lleva mi compañero: no meterme en su bomba
            return destino.distance_to(h.punta()) > 3.5
        # la lleva un rival: lejos de él y de su bomba, y no más cerca de lo que estoy
        return (destino.distance_to(h.punta()) > 6.0
                and destino.distance_to(h.pos) >= min(self.pos.distance_to(h.pos), 9.0))

    def tele_pase_o_escape(self, juego):
        bomba = juego.bomba
        h = bomba.portador
        if h is self:
            # pase: me teletransporto (en la dirección de las 8 que mejor venga, aunque haya
            # una pared en medio) para que al aparecer la bomba quede encima del rival
            r = self.objetivo_bomba
            if self.modo_hold != "ataque" or r is None or not r.vivo or bomba.vuelo or r.protegido:
                return False
            if self.proximo_pase(bomba, r, bomba.tiempo) > 0 or self.ventana_que_queda(bomba.tiempo) < 0.35:
                return False
            if self.pos.distance_to(r.pos) <= 5.0:
                return False                            # ya casi le toco andando
            mejor, mejor_u = 2.4, None
            for u in DIRECCIONES_WASD:
                destino = juego.destino_tele(self, u)
                if destino is None:
                    continue
                cerca = (destino + u * ALCANCE_PUNTA).distance_to(r.pos)
                if cerca < mejor:
                    mejor, mejor_u = cerca, u
            if mejor_u is None:
                return False
            self.mira = Vector(mejor_u)
            return True
        if self.dir_mov.length_squared() == 0:
            return False
        destino = juego.destino_tele(self)
        if destino is None:
            return False
        if (h.equipo == self.equipo or self.grab_t >= 0 or bomba.bloqueo_para(self) > 0.2
                or bomba.tiempo > 1.3):
            return False
        punta = h.punta()
        return (self.pos.distance_to(punta) < 4.0
                and destino.distance_to(h.pos) > self.pos.distance_to(h.pos) + 5.0)

    def quiere_lento(self, juego):
        """Cámara lenta: con la bomba, cuando voy a por el rival (no se me escapa);
        sin ella, cuando el rival con la bomba viene a por mí."""
        bomba = juego.bomba
        if any(r.lento_t > 0 for r in juego.rivales_de(self)):
            return False
        if bomba.portador is self:
            # sólo para el último pase: si le frenase antes, luego no podría devolvérmela
            # a tiempo... y me la pasaría tarde
            r = self.objetivo_bomba
            return (r is not None and r.vivo and self.modo_hold == "ataque" and self.espera_actual <= 0.2
                    and bomba.tiempo < 2.6 and 4.5 < self.pos.distance_to(r.pos) < 14.0)
        return self.rival_portador_viene(juego, 7.0) is not None

    def quiere_confusion(self, juego):
        """Confusión: como el misil, pero sin la bomba sólo al final (si no, el rival
        despistado me la pasaría tarde)."""
        if juego.bomba.portador is not self and juego.bomba.tiempo > 2.6:
            return False
        return self.quiere_misil(juego)

    def quiere_trampa(self, juego):
        """Trampa: huyendo del rival que tiene la bomba, dejársela en el camino."""
        h = juego.bomba.portador
        if h is self or h.equipo == self.equipo or self.dir_mov.length_squared() == 0:
            return False
        d = self.pos.distance_to(h.pos)
        return d < 10.0 and self.dir_mov.dot(normalizar(self.pos - h.pos, Vector(1, 0))) > 0.5

    def en_linea_de_tiro(self, juego, r):
        """¿Un misil lanzado ahora (hacia donde miro) le daría a r?"""
        rel = r.pos - self.pos
        delante = rel.dot(self.mira)
        al_lado = abs(rel.x * self.mira.y - rel.y * self.mira.x)
        return (2.0 < delante < MISIL_ALCANCE - 2 and al_lado < RADIO + 0.3 and not r.en_el_aire
                and juego.mapa.linea_libre(self.pos, r.pos, 0.0))

    def quiere_misil(self, juego):
        """Misil (sale hacia donde miro):
        - con la bomba: al rival que persigo, si está a más de 5 y casi puedo pasársela
          (congelado no se escapa);
        - sin la bomba: al rival que la tiene, si viene a por mí (congelado no me pilla)."""
        bomba = juego.bomba
        h = bomba.portador
        if any(m["dueno"] is self for m in juego.misiles):
            return False                        # espero a ver si el que he tirado le da
        if h is self:
            r = self.objetivo_bomba
            return (r is not None and r.vivo and self.modo_hold in ("ataque", "acecho")
                    and self.espera_actual <= 0.6 and self.pos.distance_to(r.pos) > 5.0
                    and self.en_linea_de_tiro(juego, r))
        if h.equipo == self.equipo:
            return False
        return self.pos.distance_to(h.pos) < 16 and self.en_linea_de_tiro(juego, h)

    def quiere_saltar(self, juego):
        """Salto (o escudo): para esquivar la bomba del rival cuando está a punto de tocarme
        (y no la quiero: no estoy intentando robarla)."""
        bomba = juego.bomba
        h = bomba.portador
        if h is self or h.equipo == self.equipo or self.grab_t >= 0:
            return False
        if bomba.bloqueo_para(self) > 0.1:
            return False                        # no me la pueden pasar todavía
        return self.pos.distance_to(h.punta()) < 2.8

    def quiere_dash(self, juego):
        """¿Hago dash ahora? (hacia donde camino, que es hacia donde miro)
        - con la bomba: para lanzarme a por el rival cuando la ventana buena está abierta;
        - robando: para llegar a la bomba del rival;
        - huyendo: si la bomba del rival está a punto de tocarme y me estoy alejando de ella."""
        if self.dir_mov.length_squared() == 0:
            return False
        bomba = juego.bomba
        h = bomba.portador
        d = self.dir_mov
        T = bomba.tiempo
        if h is self:
            r = self.objetivo_bomba
            if self.modo_hold != "ataque" or r is None or not r.vivo:
                return False
            if self.proximo_pase(bomba, r, T) > 0:
                return False                    # la ventana aún no está abierta
            # que quede ventana para llegar (el dash dura poco, pero luego hay que tocarle)
            queda = next((T - fin for ini, fin in self.VENTANAS_PASE + (self.VENTANA_FINAL,)
                          if fin <= T <= ini), 0.0)
            dist = self.pos.distance_to(r.pos)
            return (queda >= 0.35 and 5.0 < dist < 11.0 and d.dot(normalizar(r.pos - self.pos, d)) > 0.92
                    and juego.mapa.linea_libre(self.pos, r.pos, 0.3))
        if h.equipo == self.equipo:
            return False
        punta = h.punta()
        if self.grab_t >= 0:                    # robando la bomba
            dist = self.pos.distance_to(punta)
            return (3.5 < dist < 9.0 and d.dot(normalizar(punta - self.pos, d)) > 0.9
                    and juego.mapa.linea_libre(self.pos, punta, 0.3))
        # huyendo: la bomba me va a tocar y me estoy alejando de ella
        if bomba.bloqueo_para(self) > 0.2:
            return False                        # no me la pueden pasar todavía
        return (self.pos.distance_to(punta) < 4.5
                and d.dot(normalizar(self.pos - punta, d)) > 0.5)

    def al_pasar_bomba(self, anterior, receptor):
        """Avisos del juego cuando la bomba cambia de manos."""
        self.grab_t = -1.0
        self.t_eval = 0.0
        self.punto_huida = None
        self.saliendo_por = None
        self.relevo_t = 0.0
        if receptor is self:
            self.esquina = None
            # empiezo pensando en el que me la ha pasado (si es un rival): no me voy
            # corriendo a por el otro salvo que el otro sea claramente mejor
            self.objetivo_bomba = anterior if anterior.equipo != self.equipo else None
        # pase entre los dos bots: un rato sin relevos para que no se la devuelvan sin parar
        if anterior.equipo == self.equipo and receptor.equipo == self.equipo:
            self.t_sin_relevo = 2.5

    # ------------------------------------------------------- CON LA BOMBA
    def ia_con_bomba(self, juego):
        bomba = juego.bomba
        T = bomba.tiempo
        rivales = juego.rivales_de(self)
        comp = self.companero_vivo()
        # objetivo: el rival al que antes podré pasársela en un buen momento
        # (al que me la acaba de pasar no se la puedo devolver hasta dentro de 1,05 s)
        r = self.elegir_objetivo(juego, bomba, T, rivales)
        self.objetivo_bomba = r
        otros = [p for p in rivales if p is not r]
        d = self.pos.distance_to(r.pos)
        espera = self.proximo_pase(bomba, r, T)     # segundos hasta poder pasársela bien a r
        bloqueado = bomba.bloqueo_para(r) > 0       # ¿es el que me la acaba de pasar?
        # IMPORTANTE: el bot mira siempre hacia donde camina, y la bomba con él (como los humanos).
        # Por eso, para pasarla, camina hacia el rival; y para esconderla, se aleja de él.
        if self.modo_hold != "hold":
            self.hold_mov = None
        en_ventana, falta = self.estado_ventana(T)
        # ¿toca pasarla ya o muy pronto? (ventana buena, a punto de empezar, o el final)
        urgente = en_ventana or (falta is not None and falta <= 1.2) or T < 2.3

        # 1) RELEVO: toca pasarla, yo estoy lejos y mi compañero está mejor colocado
        if comp is not None and T > 0.4 and (self.relevo_t > 0 or
                                              (urgente and self.quiere_relevo(juego, T, comp, rivales))):
            if self.relevo_t <= 0:
                self.relevo_t = 2.0     # lo intenta durante 2 segundos como mucho
            self.modo_hold = "relevo"
            self.hacer_relevo(juego, comp, rivales, bomba.puede_pasar_a(comp))
            return

        # 1b) PEGADO: me la acaba de pasar y su bloqueo de 1,05 s se acaba ya al final (con 0,85
        #     o menos): me pego a él. Mientras está bloqueado no pasa nada aunque le toque, y en
        #     cuanto se le acaba, la bomba le pasa sola... y ya no le da tiempo a devolvérmela.
        #     (Si me quedase esperando a 6 pasos, se escaparía corriendo, o teletransportándose.)
        if self.pegarse_a(bomba, r, T):
            self.modo_hold = "pegado"
            self.espera_actual = bomba.bloqueo_para(r)
            self.objetivo = Vector(r.pos)
            return

        # 2) Ya puedo pasársela en buen momento (ventana de 7, 5 o 3, o menos de 0,85):
        #    camina hacia él y la bomba le toca.
        #    Salgo un poco antes, lo justo para llegar cuando se abre la ventana. Si él huye,
        #    sólo le gano 2 u/s, así que salgo bastante antes. Mientras la ventana no está
        #    abierta, la bomba no le toca (ver direccion_segura): le presiono sin pasársela.
        self.espera_actual = espera
        u = normalizar(r.pos - self.pos, Vector(1, 0))
        huye = max(0.0, r.dir_mov.dot(u) * r.velocidad(bomba))          # lo rápido que se aleja de mí
        acerca = max(2.0, VEL_CON_BOMBA - huye)                           # lo rápido que me acerco
        llegada = min(1.5, max(0.0, juego.campo_de(self).distancia(r.pos) - 4.6) / acerca)
        if espera <= llegada:
            self.modo_hold = "ataque"
            self.objetivo = Vector(r.pos)
            return

        # 3) Podré pasársela pronto: espero cerca, a 5,5-6 unidades (la bomba aún no le toca).
        #    - Si es el que me la acaba de pasar y su bloqueo acaba a tiempo, me quedo cerca de él
        #      en vez de irme corriendo a por el otro.
        #    - Con menos de 2,3 s espero a que baje de 0,85 para que no pueda devolverla.
        anticipacion = 0.3 + max(0.0, d - 5.5) / 10.0
        if bloqueado:
            anticipacion = max(anticipacion, 1.3)
        if T < 2.3:
            anticipacion = max(anticipacion, 1.5)
        if espera <= anticipacion:
            self.modo_hold = "acecho"
            # a 5,5-6 la bomba (que apunta hacia él) no le toca aunque él dé un paso hacia mí
            radio = 6.0 if (bloqueado or T < 2.3) else 5.5
            self.objetivo = self.punto_alrededor(juego, r.pos, radio, otros)
            return

        # 4) HOLD tranquilo: a unas 10 unidades del rival, sin rondarle.
        #    - si se acerca a menos de 8 -> se aleja (caminando hacia fuera: la bomba queda lejos)
        #    - si se va a más de 12      -> le sigue
        #    - entre 8 y 12              -> se queda quieto
        self.modo_hold = "hold"
        if self.hold_mov == "atras" and d >= 10:
            self.hold_mov = None
        elif self.hold_mov == "delante" and d <= 9:
            # al seguirle se acerca hasta 9 (no 10): así no se para y arranca a cada momento
            self.hold_mov = None
        if self.hold_mov is None:
            if d < 8:
                self.hold_mov = "atras"
            elif d > 12:
                self.hold_mov = "delante"
        if self.hold_mov is None:
            self.objetivo = None        # quieto, sin girar
        else:
            radio = 9.0 if self.hold_mov == "delante" else 10.0
            self.objetivo = self.punto_alrededor(juego, r.pos, radio, otros)

    @staticmethod
    def pegarse_a(bomba, r, T):
        """¿r me la acaba de pasar y su bloqueo se acaba cuando ya no le dará tiempo a devolvérmela?"""
        bloqueo = bomba.bloqueo_para(r)
        return bloqueo > 0 and T - bloqueo <= 0.85 and r.vivo

    def quiere_relevo(self, juego, T, comp, rivales):
        """¿Merece la pena pasarle la bomba al compañero?
        Como el que la recibe sólo tiene bloqueado devolvérmela a MÍ, mi compañero
        puede pasársela a un rival en cuanto la tenga."""
        if self.t_sin_relevo > 0 or T < 0.4:
            return False
        campo_yo = juego.campo_de(self)
        campo_comp = juego.campo_de(comp)
        d_yo = min(campo_yo.distancia(r.pos) for r in rivales)        # mi distancia al rival más cercano
        d_comp = min(campo_comp.distancia(r.pos) for r in rivales)    # la de mi compañero
        d_yo_comp = campo_yo.distancia(comp.pos)                      # lo que me cuesta llegar a él
        # Yo no tengo a ningún rival al alcance, mi compañero está bastante más cerca de uno
        # (lo está marcando), y llegar hasta mi compañero no me cuesta más que llegar al rival.
        return d_yo > 7.0 and d_comp < 9.0 and d_comp + 3.0 < d_yo and d_yo_comp < d_yo + 2.0

    def hacer_relevo(self, juego, comp, rivales, puede_pasar):
        """Caminar hacia el compañero: la bomba va delante y le toca."""
        # si hay un rival en el camino, la bomba le tocaría a él: mejor esperar a 5,5 del compañero
        rival_en_medio = any(dist_punto_segmento(r.pos, self.pos, comp.pos) < 2.8 for r in rivales)
        if puede_pasar and not rival_en_medio:
            self.objetivo = Vector(comp.pos)
        else:
            self.objetivo = self.punto_alrededor(juego, comp.pos, 5.5, rivales)

    # además de las ventanas buenas, con 0,85 o menos ya no le da tiempo a devolverla
    # (el marcador va de 0,1 en 0,1: el primer valor que cumple es 0,8)
    VENTANA_FINAL = (0.8, 0.0)

    def proximo_pase(self, bomba, p, T):
        """Segundos que faltan para poder pasarle la bomba a p en un buen momento:
        dentro de una ventana (7, 5, 3) o con 0,85 o menos, y sin el bloqueo de 1,05 s.
        0 = ya; infinito = ya no hay ningún buen momento."""
        t_bloqueo = bomba.bloqueo_para(p)
        for ini, fin in self.VENTANAS_PASE + (self.VENTANA_FINAL,):
            if T - fin >= t_bloqueo:            # la ventana no ha acabado cuando acabe el bloqueo
                return max(t_bloqueo, T - ini, 0.0)
        return math.inf

    def elegir_objetivo(self, juego, bomba, T, rivales):
        """Rival al que perseguir: el que antes puedo alcanzar en un buen momento.
        No cambia de objetivo si el otro no es claramente mejor (0,4 s), así que si
        el que me la pasó va a poder recibirla pronto, me quedo con él."""
        campo = juego.campo_de(self)

        def coste(p):
            llegar = max(0.0, campo.distancia(p.pos) - 4.5) / VEL_CON_BOMBA
            return max(self.proximo_pase(bomba, p, T), llegar)

        mejor = min(rivales, key=lambda p: (coste(p), self.pos.distance_to(p.pos)))
        anterior = self.objetivo_bomba
        if anterior is not mejor and anterior in rivales and coste(anterior) <= coste(mejor) + 0.4:
            return anterior
        return mejor

    def estado_ventana(self, T):
        """Devuelve (estoy_en_ventana, segundos_hasta_la_siguiente)."""
        for ini, fin in self.VENTANAS_PASE:
            if T >= fin:
                if T <= ini:
                    return True, 0.0
                return False, T - ini
        return False, None

    def punto_alrededor(self, juego, centro, radio, evitar, preferido=None, lejos=()):
        """Punto a 'radio' unidades de 'centro', alcanzable y cómodo.
        Por defecto, el más cercano a mí; con 'preferido', el más cercano a ese punto.
        'evitar': personajes de los que no ponerse a menos de 5.
        'lejos': lista de (posición, distancia mínima) de la que conviene mantenerse."""
        ref = preferido if preferido is not None else self.pos
        base = ref - centro
        if base.length_squared() < 1e-6:
            base = Vector(1, 0)
        ang0 = math.atan2(base.y, base.x)
        mejor, mejor_p = math.inf, None
        for k in range(16):
            a = ang0 + k * math.tau / 16       # k = 0 es el punto "natural"
            p = centro + Vector(math.cos(a), math.sin(a)) * radio
            if not juego.mapa.punto_valido(p, 1.2):
                continue
            coste = p.distance_to(ref)
            for e in evitar:
                de = p.distance_to(e.pos)
                if de < 5:
                    coste += (5 - de) * 3
            for (q, minimo) in lejos:
                dq = p.distance_to(q)
                if dq < minimo:
                    coste += (minimo - dq) * 8
            if not juego.mapa.linea_libre(centro, p, 0.5):
                coste += 6      # al otro lado de una pared: no sirve
            if coste < mejor:
                mejor, mejor_p = coste, p
        if mejor_p is None:
            mejor_p = centro + base.normalize() * radio
        return mejor_p

    # ------------------------------------------- LA BOMBA LA TIENE UN COMPAÑERO
    def ia_companero_con_bomba(self, juego):
        h = juego.bomba.portador
        humanos = juego.rivales_de(self)
        # ¿Mi compañero quiere pasármela? -> me pego al rival más cercano (a 4,5 unidades)
        # y espero a que llegue. Así, al recibirla, se la puedo pasar al rival al momento
        # (a mí sólo me bloquea devolvérsela a mi compañero).
        if isinstance(h, Bot) and h.relevo_t > 0:
            r = min(humanos, key=lambda p: self.pos.distance_to(p.pos))
            self.objetivo = self.punto_alrededor(juego, r.pos, 4.5, [])
            self.peligros = []
            self.t_eval = 0.0       # al acabar el relevo, volver a pensar dónde ponerse
            return
        # Si no, nos repartimos el trabajo (marcaje):
        # - mi compañero va a por un humano (su objetivo);
        # - yo marco al OTRO humano a unas 7 unidades, para tenerlo cerca si hace falta un relevo;
        # - si sólo queda un humano, me pongo al otro lado de él, a 10 (lo encerramos entre los dos).
        # Y siempre a 12 o más del humano al que mi compañero va a pasársela: cuando la reciba,
        # vendrá a por mí, y con la bomba corre más que yo.
        if isinstance(h, Bot) and h.objetivo_bomba in humanos:
            objetivo_comp = h.objetivo_bomba
        else:
            objetivo_comp = min(humanos, key=lambda p: h.pos.distance_to(p.pos))
        otros = [p for p in humanos if p is not objetivo_comp]
        if otros:
            marcado = otros[0]
            radio = 7.0
            preferido = None                                         # el punto más cómodo para mí
        else:
            marcado = objetivo_comp
            radio = 10.0
            preferido = marcado.pos + normalizar(marcado.pos - h.pos, Vector(1, 0)) * radio
        self.objetivo = self.punto_alrededor(juego, marcado.pos, radio, [h], preferido,
                                             lejos=[(objetivo_comp.pos, 12.0)])
        # que no se cruce por en medio de su compañero, ni toque su bomba sin querer,
        # ni pase cerca del humano que la va a recibir
        self.peligros = [(h.pos, 6.0), (h.punta(), 4.0), (objetivo_comp.pos, 8.0)]

    # --------------------------------------------- LA BOMBA LA TIENE UN RIVAL
    def ia_rival_con_bomba(self, juego, dt):
        bomba = juego.bomba
        h = bomba.portador
        T = bomba.tiempo
        punta = h.punta()
        d_h = self.pos.distance_to(h.pos)
        d_punta = self.pos.distance_to(punta)
        campo_rival = juego.campo_amenaza(h)
        d_camino = campo_rival.distancia(self.pos)
        self.peligros = [(h.pos, 7.0), (punta, 4.5)]

        # --- GRAB: intentar tocar la bomba del rival ---
        if self.grab_t >= 0:
            self.grab_t += dt
            if self.grab_t > 0.5:
                # no lo ha conseguido: sale corriendo lejos
                self.grab_t = -1.0
                self.t_huida_grab = 1.2
                self.t_sin_grab = 1.0
                self.t_eval = 0.0
                self.punto_huida = None
            else:
                self.objetivo = punta + h.dir_mov * h.velocidad(bomba) * 0.08
                self.peligros = []
                return
        elif (self.t_sin_grab <= 0 and self.t_huida_grab <= 0 and bomba.bloqueo_para(self) <= 0.15
              and self.ventana_grab(T, d_h) and d_punta <= 5.5
              and juego.mapa.linea_libre(self.pos, punta, 0.3)):
            self.grab_t = 0.0
            self.objetivo = Vector(punta)
            self.peligros = []
            return

        # --- HUIR ---
        if (self.t_huida_grab > 0 or self.t_campo_abierto > 0 or d_camino < 5.5
                or (T <= 2.5 and d_camino < 12)):
            self.saliendo_por = None
            self.huida_libre(juego, h, punta)
        elif not juego.mapa.bolsillos:
            # mapa sin escondites (Pilares, Cruz): huir buscando paredes entre él y yo
            self.saliendo_por = None
            self.huida_libre(juego, h, punta)
        else:
            self.punto_huida = None
            self.ia_bolsillo(juego, h, punta)

    @staticmethod
    def ventana_grab(T, d_rival):
        """Momentos en los que merece la pena robar la bomba."""
        if T >= 6.0:
            return True
        if 4.0 <= T <= 4.5:
            return True
        if 1.1 <= T <= 2.05 and d_rival < 4.5:
            return True
        return False

    def ia_bolsillo(self, juego, h, punta):
        """Ir al bolsillo de una esquina lejana y esconderse detrás de la L."""
        mapa = juego.mapa
        campo_rival = juego.campo_amenaza(h)

        # Saliendo por la otra punta de la L
        if self.saliendo_por is not None:
            self.objetivo = self.saliendo_por
            if self.pos.distance_to(self.saliendo_por) < 2.5:
                self.saliendo_por = None
                self.t_eval = 0.0
            return

        # ¿El rival está entrando en mi bolsillo? -> salgo por la otra punta
        if self.esquina is not None and mapa.en_bolsillo(self.pos, self.esquina):
            b = mapa.bolsillos[self.esquina]
            if campo_rival.distancia(b["centro"]) < 18:
                e1, e2 = b["entradas"]
                salida = e1 if campo_rival.distancia(e1) > campo_rival.distancia(e2) else e2
                self.saliendo_por = Vector(salida)
                self.esquina_vetada = self.esquina
                self.t_veto = 3.0
                self.esquina = None
                self.objetivo = self.saliendo_por
                return

        if self.t_eval <= 0 or self.esquina is None:
            self.t_eval = 0.3
            self.esquina = self.elegir_esquina(juego, h, punta)
            # ¿ningún bolsillo es seguro (el rival llegaría casi a la vez)? -> huir por campo abierto
            # un rato y luego volver a mirar
            if not mapa.en_bolsillo(self.pos, self.esquina) and \
                    self.margenes_esquinas.get(self.esquina, 0.0) <= self.MARGEN_ESQUINA:
                self.esquina = None
                self.t_campo_abierto = 0.5
                self.huida_libre(juego, h, punta)
                return
        self.objetivo = mapa.bolsillos[self.esquina]["centro"]

    def valores_esquinas(self, juego, h, punta):
        """Lo buena que es cada esquina para MÍ: lejos del rival, que llegue antes que él,
        y mejor si me pilla cerca (así no me cruzo con mi compañero)."""
        campo_mio = juego.nav.campo(self.pos, [(h.pos, 7.0), (punta, 4.5)])
        campo_rival = juego.campo_amenaza(h)
        vr = h.velocidad(juego.bomba)
        valores = {}
        self.margenes_esquinas = {}
        for esq, b in juego.mapa.bolsillos.items():
            P = b["centro"]
            dm = campo_mio.distancia(P)
            dr = campo_rival.distancia(P)
            margen = dr / vr - dm / VEL_SIN_BOMBA        # segundos de ventaja
            self.margenes_esquinas[esq] = margen
            # sólo sirve si llego con ventaja: si el rival viene justo detrás, en el pasillo
            # del bolsillo me alcanza (con la bomba corre más)
            s = dr if margen > self.MARGEN_ESQUINA else -1000 + margen * 10
            s -= 0.6 * dm                                # mejor la de mi lado
            if esq == self.esquina:
                s += 4                                   # algo de "cabezonería"
            if esq == self.esquina_vetada:
                s -= 500
            valores[esq] = s
        return valores

    def busca_esquina(self):
        """¿Está yendo a una esquina (y no huyendo, saliendo de un bolsillo o robando)?"""
        return (self.vivo and self.grab_t < 0 and self.t_huida_grab <= 0 and self.t_campo_abierto <= 0
                and self.saliendo_por is None and self.punto_huida is None)

    def elegir_esquina(self, juego, h, punta):
        """El bolsillo más lejos del rival al que llego antes que él.
        Si mi compañero también busca esquina, nos las repartimos entre los dos a la vez
        (el mejor reparto para el equipo), así cada uno va a la de su lado y no nos cruzamos."""
        mias = self.valores_esquinas(juego, h, punta)
        comp = self.companero_vivo()
        if comp is not None and comp.busca_esquina() and len(mias) >= 2:
            suyas = comp.valores_esquinas(juego, h, punta)
            mia, suya = max(((a, b) for a in mias for b in suyas if a != b),
                            key=lambda par: mias[par[0]] + suyas[par[1]])
            comp.esquina = suya         # se la asigno también a él
            return mia
        if comp is not None and comp.esquina is not None:
            mias[comp.esquina] -= 300   # está ocupado (huyendo...): no ir a su esquina
        return max(mias, key=mias.get)

    def huida_libre(self, juego, h, punta):
        """Huir a un punto donde llegue antes que el rival, mejor con una L en medio
        y sin pasar a menos de 4 unidades de la bomba."""
        if self.t_eval <= 0 or self.punto_huida is None:
            self.t_eval = 0.2
            mapa = juego.mapa
            campo_mio = juego.nav.campo(self.pos, [(punta, 4.5), (h.pos, 6.0)])
            campo_rival = juego.campo_amenaza(h)
            vr = h.velocidad(juego.bomba)
            comp = self.companero_vivo()
            obj_comp = comp.objetivo if comp is not None else None
            mejor, mejor_q = -math.inf, None
            for q in juego.nav.candidatos:
                dm = campo_mio.distancia(q)
                if dm == math.inf:
                    continue
                dr = campo_rival.distancia(q)
                s = dr / vr - dm / VEL_SIN_BOMBA            # ventaja de tiempo
                s += min(dr, 30) * 0.03                     # mejor lejos del rival
                if not mapa.linea_libre(h.pos, q, 0.3):
                    s += 0.6                                # una L en medio
                if mapa.linea_libre(self.pos, q) and dist_punto_segmento(punta, self.pos, q) < 4.0:
                    s -= 3                                  # el camino pasa junto a la bomba
                if obj_comp is not None and q.distance_to(obj_comp) < 6:
                    s -= 0.8                                # no amontonarse con el compañero
                if self.punto_huida is not None and q.distance_to(self.punto_huida) < 0.1:
                    s += 0.25                               # estabilidad
                if s > mejor:
                    mejor, mejor_q = s, q
            self.punto_huida = Vector(mejor_q) if mejor_q is not None else Vector(self.pos)
        self.objetivo = self.punto_huida

    # ------------------------------------------------------- MOVIMIENTO
    def seguir_objetivo(self, juego):
        """Convierte el objetivo en dir_mov siguiendo un camino que rodea las L.
        El bot va SIEMPRE a su velocidad (16, o 18 con la bomba), como un humano:
        o se mueve a tope, o está quieto. Para no dar pasitos (arrancar y pararse sin
        parar, que parece que acelera y frena), si está quieto no arranca hasta que el
        objetivo se haya alejado al menos 1 unidad."""
        en_marcha = self.dir_mov.length_squared() > 0
        if en_marcha:
            margen = 0.35
        else:
            # en el hold está lejos de todo: puede esperar a que el objetivo se aleje más
            con_bomba_en_hold = juego.bomba.portador is self and self.modo_hold == "hold"
            margen = 2.0 if con_bomba_en_hold else 1.0
        if self.objetivo is None or self.pos.distance_to(self.objetivo) < margen:
            self.dir_mov = Vector()
        else:
            if (self.t_replan <= 0 or not self.camino or self.objetivo_plan is None
                    or self.objetivo_plan.distance_to(self.objetivo) > 1.5):
                campo = juego.nav.campo(self.pos, self.peligros)
                self.camino = campo.camino(self.objetivo)
                self.objetivo_plan = Vector(self.objetivo)
                self.t_replan = 0.15
            self.camino[-1] = Vector(self.objetivo)
            while len(self.camino) > 1 and self.pos.distance_to(self.camino[0]) < 0.8:
                self.camino.pop(0)
            if len(self.camino) > 1 and juego.mapa.linea_libre(self.pos, self.camino[1]):
                self.camino.pop(0)      # atajo: ya ve el siguiente punto
            hacia = self.camino[0] - self.pos
            # como un humano con WASD: sólo 8 direcciones
            self.dir_mov = direccion_wasd(hacia, self.dir_mov, hacia.length() > 1.5)
            # con la bomba y sin querer pasarla (todavía): que el paso no meta la bomba en un rival
            if juego.bomba.portador is self and (
                    self.modo_hold in ("hold", "acecho", "relevo", "pegado")
                    or (self.modo_hold == "ataque" and self.espera_actual > 0)):
                self.dir_mov = self.direccion_segura(juego, self.dir_mov)
        # orientación: siempre hacia donde camina (y la bomba con él). Quieto: no gira.
        if self.dir_mov.length_squared() > 0:
            self.mira = Vector(self.dir_mov)

    def direccion_segura(self, juego, d):
        """Si caminar en la dirección d hace que la bomba toque a un rival (y el bot no
        quiere pasársela todavía), usa la dirección de WASD más parecida que no le toque.
        Si ninguna sirve, se queda quieto. (Al que me pego, bloqueado, sí le puede tocar.)"""
        rivales = juego.rivales_de(self)
        if self.modo_hold == "pegado":
            rivales = [r for r in rivales if r is not self.objetivo_bomba]
        paso = self.velocidad(juego.bomba) / FPS

        def toca(u):
            punta = self.pos + u * (paso + ALCANCE_PUNTA)
            return any(punta.distance_to(r.pos) < RADIO + RADIO_BOMBA + 0.5 for r in rivales)

        if not toca(d):
            return d
        for u in sorted(DIRECCIONES_WASD, key=lambda u: -u.dot(d)):
            if not toca(u):
                return Vector(u)
        return Vector()


# ---------------------------------------------------------------------------
# JEFES
# ---------------------------------------------------------------------------
# Cada jefe: nombre, color, sus poderes (los usa todos, y no dependen del mapa),
# un poco más de velocidad, su mapa y una frase para presentarse.
JEFES = [
    {"clave": "chispa", "nombre": "Chispa", "color": "#ff9f1c", "habilidades": ["dash"], "bono": 1.0,
     "mapa": "laberinto", "descripcion": "Corre más que nadie y hace dash cada 3 s",
     "frase": "¿Tú, pillarme a mí? ¡Ni con dash!", "poder_jugador": None},
    {"clave": "hielo", "nombre": "Doctor Hielo", "color": "#4cc9f0", "habilidades": ["misil", "trampa"],
     "bono": 0.5, "mapa": "cruz", "descripcion": "Misiles que congelan y trampas de hielo",
     "frase": "Quieto ahí... ¡que te congelo!", "poder_jugador": "escudo"},
    {"clave": "rebote", "nombre": "Rebote", "color": "#80b918", "habilidades": ["salto", "escudo"],
     "bono": 0.5, "mapa": "vallas", "descripcion": "Salta y se protege con escudo",
     "frase": "¡Boing! A ver si me alcanzas en el aire.", "poder_jugador": None},
    {"clave": "relojero", "nombre": "El Relojero", "color": "#9d4edd",
     "habilidades": ["dash", "misil", "iman", "escudo"], "bono": 1.0, "mapa": "clasico",
     "descripcion": "Dash, misil, imán y escudo",
     "frase": "Tic, tac... se te acaba el tiempo.", "poder_jugador": "dash", "extra_furioso": "bumeran"},
    # --- capítulo 2: el Desierto de Arena ---
    {"clave": "escarabajo", "nombre": "Escarabajo de Oro", "corto": "Escarabajo", "color": "#40916c",
     "habilidades": ["muro", "tele"], "bono": 0.5, "mapa": "tele",
     "descripcion": "Se tapa con muros y se teletransporta",
     "frase": "Clic, clac... Por esta puerta no pasa nadie.", "poder_jugador": None},
    {"clave": "reina", "nombre": "La Reina de Arena", "corto": "Reina", "color": "#d4a373",
     "habilidades": ["bumeran", "muro", "lento", "dash"], "bono": 1.0, "mapa": "reloj_arena",
     "descripcion": "Lanza la bomba, pone muros y frena el tiempo",
     "frase": "Cada grano de arena es un segundo... y todos son míos.", "poder_jugador": None,
     "extra_furioso": "tele"},
    # --- capítulo 3: la Torre de la Tormenta ---
    {"clave": "voltio", "nombre": "Doctor Voltio", "corto": "Voltio", "color": "#ffd60a",
     "habilidades": ["confusion", "misil", "escudo"], "bono": 0.5, "mapa": "rayos",
     "descripcion": "Rayos que te ponen los controles al revés",
     "frase": "¡Bzzzt! ¿Izquierda? ¿Derecha? Ya no lo sabrás.", "poder_jugador": None},
    {"clave": "tormenta", "nombre": "El Señor de la Tormenta", "corto": "Tormenta", "color": "#6c757d",
     "habilidades": ["confusion", "tele", "lento", "iman"], "bono": 1.0, "mapa": "molino",
     "descripcion": "Confusión, teletransporte, cámara lenta e imán",
     "frase": "Aquí arriba mando yo: el viento, los rayos... y el tiempo.", "poder_jugador": None,
     "extra_furioso": "escudo"},
    # --- capítulo 4: el jefe final ---
    {"clave": "cronos", "nombre": "Cronos", "corto": "Cronos", "color": "#343a40",
     "habilidades": ["tele", "bumeran", "confusion", "lento", "muro", "escudo"], "bono": 1.5, "mapa": "corazon",
     "descripcion": "EL JEFE FINAL: casi todos los poderes",
     "frase": "Yo me como los segundos. Y los tuyos están contados.", "poder_jugador": None},
]


# ---------------------------------------------------------------------------
# HISTORIA: "La Ciudad del Reloj"
# ---------------------------------------------------------------------------
# Quién habla en los diálogos: (nombre, color, ¿lleva corona?)
HABLANTES = {
    "narrador": ("Narrador", "#6e727c", False),
    "tu": ("Tú", COL_AZUL, False),
    "tic": ("Tic", "#e76f51", False),
    "tac": ("Tac", "#2a9d8f", False),
    "presentadora": ("Presentadora", "#f4a261", False),
    "duna": ("Duna", "#f4a259", False),
    "siroco": ("Siroco", "#c9ada7", False),
    "nimbo": ("Nimbo", "#8d99ae", False),
    "granizo": ("Granizo", "#a8dadc", False),
}
for _j in JEFES:
    HABLANTES[_j["clave"]] = (_j["nombre"], _j["color"], True)

# La historia tiene 4 capítulos, y cada capítulo varios episodios (combates).
# Cada episodio: título, descripción, rival (un bot o un jefe; "furioso" = más rápido y con
# un poder más), mapa, poder extra para ti (si el mapa no da), y los diálogos de antes y después.
EPISODIOS_1 = [
    {"titulo": "La primera chispa", "descripcion": "Contra Tic, en la plaza (Clásico)",
     "rival": {"tipo": "bot", "nombre": "Tic", "color": "#e76f51", "nivel": "facil"},
     "mapa": "clasico", "hablante": "tic",
     "antes": [
         ("narrador", "En la Ciudad del Reloj todo pasaba siempre a su hora... hasta esta mañana."),
         ("narrador", "El Relojero ha robado el Corazón del Tiempo y ha llenado las calles de bombas."),
         ("tic", "¡Eh, tú! Nadie cruza mi plaza sin jugar una partida de Timebomb."),
         ("tu", "Pues juguemos. Tengo prisa: hay que recuperar el Corazón del Tiempo."),
         ("narrador", "Si la bomba llega a 0 en tus manos, explotas. Para pasarla, tócale con ella."),
         ("narrador", "Gana 3 rondas. ¡Ojo! Después de pasarla, no te la pueden devolver durante 1 segundo."),
     ],
     "despues": [
         ("tic", "¡Vale, vale! Eres bueno... Mi hermano Tac vigila los Pasillos."),
         ("tic", "Él es más listo que yo. Bueno... un poco."),
     ]},
    {"titulo": "Los Pasillos", "descripcion": "Contra Tac, que se esconde en los pasillos",
     "rival": {"tipo": "bot", "nombre": "Tac", "color": "#2a9d8f", "nivel": "normal"},
     "mapa": "pasillos", "hablante": "tac",
     "antes": [
         ("tac", "Así que has vencido a Tic. Aquí los pasillos son largos... y yo me los sé de memoria."),
         ("tu", "Pues ya me los aprenderé yo también."),
         ("narrador", "Truco: los bots se esconden detrás de las paredes. Córtales el camino por el otro lado."),
     ],
     "despues": [
         ("tac", "Uf... Vale. Chispa, la mensajera del Relojero, está en el Laberinto."),
         ("tac", "Corre más que nadie y hace dash. No la pierdas de vista."),
     ]},
    {"titulo": "Chispa en el Laberinto", "descripcion": "JEFE · Laberinto, con dash para los dos",
     "rival": {"tipo": "jefe", "clave": "chispa"}, "mapa": "laberinto", "hablante": "chispa",
     "antes": [
         ("chispa", "¿Tú eres quien viene a por el Relojero? ¡Ja! Primero tendrás que pillarme."),
         ("narrador", "En este mapa tienes dash: pulsa E para dar un impulso hacia donde miras."),
         ("narrador", "Los jefes llevan corona, corren un poco más y tienen varios poderes."),
     ],
     "despues": [
         ("chispa", "¡Me has pillado! Nadie me había pillado nunca..."),
         ("chispa", "El Doctor Hielo guarda la Cruz. Cuidado con sus misiles: congelan."),
     ]},
    {"titulo": "El frío de la Cruz", "descripcion": "JEFE · Cruz; te dan un escudo",
     "rival": {"tipo": "jefe", "clave": "hielo"}, "mapa": "cruz", "hablante": "hielo",
     "poder_jugador": "escudo",
     "antes": [
         ("hielo", "Brrr... Bienvenido a mi Cruz. Aquí todo se congela."),
         ("narrador", "Sus misiles te dejan quieto medio segundo, y sus trampas, uno entero."),
         ("narrador", "Te han dado un escudo: pulsa E y durante un rato la bomba y los misiles no te tocan."),
     ],
     "despues": [
         ("hielo", "Me has descongelado el orgullo... Rebote te espera en las Vallas."),
         ("hielo", "Ese no toca el suelo ni para dormir."),
     ]},
    {"titulo": "Saltando las Vallas", "descripcion": "JEFE · Vallas, con salto para los dos",
     "rival": {"tipo": "jefe", "clave": "rebote"}, "mapa": "vallas", "hablante": "rebote",
     "antes": [
         ("rebote", "¡Boing! ¿Sabes saltar? Yo salto las vallas... y las bombas."),
         ("narrador", "Aquí tienes salto: pulsa E. En el aire, la bomba no te toca y pasas las vallas."),
     ],
     "despues": [
         ("rebote", "¡Boing... ay! Vale, vale. El Relojero está en la plaza del Gran Reloj."),
         ("rebote", "Tiene TODOS los poderes. Bueno, casi todos."),
     ]},
    {"titulo": "El Relojero", "descripcion": "JEFE DEL CAPÍTULO · Clásico; te dan dash",
     "rival": {"tipo": "jefe", "clave": "relojero"}, "mapa": "clasico", "hablante": "relojero",
     "poder_jugador": "dash",
     "antes": [
         ("relojero", "Así que tú has vencido a mis ayudantes. Tic, tac... se te acaba el tiempo."),
         ("tu", "Devuelve el Corazón del Tiempo a la ciudad."),
         ("relojero", "Ven a por él. Tengo dash, misiles, imán y escudo. ¿Y tú?"),
         ("narrador", "Te dan dash: pulsa E. ¡Mucho cuidado con su imán: te atrae hacia su bomba!"),
     ],
     "despues": [
         ("relojero", "¡No puede ser! Mi tiempo... se ha acabado."),
         ("narrador", "El Corazón del Tiempo vuelve a latir... pero muy flojito. Le falta un trozo."),
         ("relojero", "Lo siento... Yo sólo obedecía. Una voz que salía de un reloj de arena me lo ordenó."),
         ("relojero", "Se llevó un trozo del Corazón al Desierto de Arena. Tienes que ir a por él."),
         ("tic", "¡Nosotros cuidaremos la ciudad mientras tanto!"),
         ("narrador", "FIN DEL CAPÍTULO 1."),
     ]},
]

EPISODIOS_2 = [
    {"titulo": "Las Dunas", "descripcion": "Contra Duna, en las Dunas (con muro)",
     "rival": {"tipo": "bot", "nombre": "Duna", "color": "#f4a259", "nivel": "normal"},
     "mapa": "dunas", "hablante": "duna",
     "antes": [
         ("narrador", "Más allá de la ciudad empieza el Desierto de Arena: dunas que se mueven solas "
                      "y relojes de arena gigantes."),
         ("duna", "¿Un forastero? En mis dunas, la arena se levanta en forma de muro."),
         ("narrador", "Aquí tienes MURO: pulsa E y sale una pared delante de ti durante 1 segundo."),
         ("narrador", "Tus rivales no la pueden cruzar (tú sí, y la bomba también): úsala para "
                      "cortarles el paso."),
     ],
     "despues": [
         ("duna", "Vale, vale... Ya te dejo pasar. Pero Siroco, el viento del desierto, no será tan amable."),
     ]},
    {"titulo": "El viento Siroco", "descripcion": "Contra Siroco, que lanza la bomba (bumerán)",
     "rival": {"tipo": "bot", "nombre": "Siroco", "color": "#c9ada7", "nivel": "dificil"},
     "mapa": "bumeran", "hablante": "siroco",
     "antes": [
         ("siroco", "Fiuuuu... Yo no corro detrás de nadie. Yo LANZO."),
         ("narrador", "Aquí tienes BUMERÁN: con la bomba, pulsa E y la lanzas hacia delante."),
         ("narrador", "Si le da a alguien, se la queda. Si no le da a nadie, vuelve a tu mano."),
     ],
     "despues": [
         ("siroco", "Fiu... Me has dejado sin aire. El Escarabajo de Oro guarda la puerta del palacio."),
         ("siroco", "Desaparece aquí y aparece allí. ¡Ojo!"),
     ]},
    {"titulo": "El Escarabajo de Oro", "descripcion": "JEFE · muros y teletransporte",
     "rival": {"tipo": "jefe", "clave": "escarabajo"}, "mapa": "tele", "hablante": "escarabajo",
     "antes": [
         ("escarabajo", "Clic, clac... Por esta puerta no pasa nadie."),
         ("narrador", "Aquí tienes TELETRANSPORTE: pulsa E y apareces 9 pasos más adelante, "
                      "¡aunque haya una pared en medio!"),
         ("narrador", "Él también se teletransporta, y se tapa con muros. No le pierdas de vista."),
     ],
     "despues": [
         ("escarabajo", "Clic... clac... Me rindo. La Reina de Arena te espera en su gran reloj."),
     ]},
    {"titulo": "La Reina de Arena", "descripcion": "JEFE DEL CAPÍTULO · Reloj de Arena (cámara lenta)",
     "rival": {"tipo": "jefe", "clave": "reina"}, "mapa": "reloj_arena", "hablante": "reina",
     "antes": [
         ("reina", "Así que tú eres quien ha despertado al Relojero."),
         ("reina", "Cada grano de arena es un segundo... ¡y todos son míos!"),
         ("narrador", "En su palacio tienes CÁMARA LENTA: pulsa E y tus rivales van más lentos 2 segundos."),
         ("narrador", "Cuidado: ella también la tiene. Y lanza la bomba como un bumerán."),
     ],
     "despues": [
         ("reina", "Mi arena... se ha parado."),
         ("reina", "Toma tu trozo del Corazón. Pero yo no lo robé todo: el Señor de la Tormenta tiene otro."),
         ("narrador", "Una nube negra cruza el cielo hacia la Torre de la Tormenta."),
         ("narrador", "FIN DEL CAPÍTULO 2."),
     ]},
]

EPISODIOS_3 = [
    {"titulo": "Nubes negras", "descripcion": "Contra Nimbo (cámara lenta)",
     "rival": {"tipo": "bot", "nombre": "Nimbo", "color": "#8d99ae", "nivel": "dificil"},
     "mapa": "lento", "hablante": "nimbo",
     "antes": [
         ("narrador", "La Torre de la Tormenta flota entre nubes y rayos. Hay que subir piso a piso."),
         ("nimbo", "Soy Nimbo. Aquí arriba el tiempo va despacito... para ti."),
         ("narrador", "Aquí los dos tenéis cámara lenta. Guárdala para cuando la necesites de verdad."),
     ],
     "despues": [
         ("nimbo", "Uf, qué rápido eres. Granizo vigila el siguiente piso. Dispara bolitas que te lían."),
     ]},
    {"titulo": "Granizo", "descripcion": "Contra Granizo (confusión)",
     "rival": {"tipo": "bot", "nombre": "Granizo", "color": "#a8dadc", "nivel": "dificil"},
     "mapa": "confusion", "hablante": "granizo",
     "antes": [
         ("granizo", "¡Plic, plic! Cuando te dé, la izquierda será la derecha."),
         ("narrador", "Aquí tienes CONFUSIÓN: un disparo hacia delante. Al que le da, se le ponen "
                      "los controles al revés 2 segundos."),
         ("narrador", "W es S, A es D... ¡y al revés! Si te da a ti, piensa al revés."),
     ],
     "despues": [
         ("granizo", "Plic... El Doctor Voltio cuida el pararrayos. Él inventó la confusión."),
     ]},
    {"titulo": "Doctor Voltio", "descripcion": "JEFE · Rayos (confusión)",
     "rival": {"tipo": "jefe", "clave": "voltio"}, "mapa": "rayos", "hablante": "voltio",
     "antes": [
         ("voltio", "¡Bzzzt! ¿Izquierda? ¿Derecha? Ya no lo sabrás."),
         ("narrador", "Sus rayos te ponen los controles al revés, y sus misiles te congelan."),
         ("narrador", "En los Rayos tú también tienes confusión: ¡devuélvesela!"),
     ],
     "despues": [
         ("voltio", "¡Bzzz... cortocircuito! El Señor de la Tormenta está arriba del todo, en el Molino."),
     ]},
    {"titulo": "El Señor de la Tormenta", "descripcion": "JEFE DEL CAPÍTULO · Molino (teletransporte)",
     "rival": {"tipo": "jefe", "clave": "tormenta"}, "mapa": "molino", "hablante": "tormenta",
     "antes": [
         ("tormenta", "¿Has subido hasta aquí? Valiente... o despistado."),
         ("tormenta", "Me teletransporto, freno el tiempo, te atraigo con mi imán y te lío la cabeza."),
         ("narrador", "En el Molino tienes teletransporte: úsalo para escapar, ¡incluso a través de las aspas!"),
     ],
     "despues": [
         ("tormenta", "Imposible... Él no me lo perdonará."),
         ("tu", "¿Quién?"),
         ("tormenta", "Cronos, el Devorador de Segundos. Vive dentro del Corazón del Tiempo... y se ha despertado."),
         ("narrador", "FIN DEL CAPÍTULO 3."),
     ]},
]

EPISODIOS_4 = [
    {"titulo": "Revancha: El Relojero", "descripcion": "JEFE HIPNOTIZADO · Ruleta (un poder al azar)",
     "rival": {"tipo": "jefe", "clave": "relojero", "furioso": True}, "mapa": "ruleta", "hablante": "relojero",
     "antes": [
         ("narrador", "Dentro del Corazón del Tiempo todo da vueltas. Y Cronos ha hipnotizado a los tres "
                      "grandes jefes."),
         ("relojero", "Tic... tac... no puedo... pararme. ¡Tendrás que vencerme otra vez!"),
         ("narrador", "Los jefes hipnotizados corren más y tienen un poder más. Aquí, cada ronda "
                      "toca un poder al azar."),
     ],
     "despues": [
         ("relojero", "Gracias... Ya vuelvo a ser yo. ¡Ve a por la Reina!"),
     ]},
    {"titulo": "Revancha: La Reina de Arena", "descripcion": "JEFA HIPNOTIZADA · Reloj de Arena",
     "rival": {"tipo": "jefe", "clave": "reina", "furioso": True}, "mapa": "reloj_arena", "hablante": "reina",
     "antes": [
         ("reina", "Mi arena ya no me obedece... ¡y yo tampoco me obedezco a mí misma!"),
         ("narrador", "Ahora también se teletransporta. ¡Mucho cuidado!"),
     ],
     "despues": [
         ("reina", "Has roto el hechizo. El Señor de la Tormenta es el siguiente."),
     ]},
    {"titulo": "Revancha: El Señor de la Tormenta", "descripcion": "JEFE HIPNOTIZADO · Ojo del Huracán",
     "rival": {"tipo": "jefe", "clave": "tormenta", "furioso": True}, "mapa": "huracan", "hablante": "tormenta",
     "antes": [
         ("tormenta", "¡Cronos me obliga! ¡Apártate!"),
         ("narrador", "Esta vez te espera en el Ojo del Huracán: dos anillos con huecos que giran como "
                      "un remolino. Con el teletransporte puedes cruzarlos."),
         ("narrador", "Ahora también tiene escudo. Paciencia: el escudo dura poco."),
     ],
     "despues": [
         ("tormenta", "Gracias, pequeño. Cronos te espera en el centro del Corazón."),
         ("relojero", "¡Todos estamos contigo!"),
     ]},
    {"titulo": "Cronos, el Devorador de Segundos", "descripcion": "JEFE FINAL · Corazón del Tiempo",
     "rival": {"tipo": "jefe", "clave": "cronos"}, "mapa": "corazon", "hablante": "cronos",
     "antes": [
         ("cronos", "Por fin. El que ha despertado a todos mis relojes."),
         ("cronos", "Yo me como los segundos. Y los tuyos están contados."),
         ("narrador", "Cronos tiene casi todos los poderes. En su arena, cada ronda tú tienes uno al azar."),
         ("tu", "Pues que empiece la cuenta atrás."),
     ],
     "despues": [
         ("cronos", "No... ¡NO! Mis segundos... se escapan..."),
         ("narrador", "El Corazón del Tiempo vuelve a estar entero. Todos los relojes del mundo laten a la vez."),
         ("reina", "La arena vuelve a caer como siempre."),
         ("tormenta", "Y el viento sopla a su hora."),
         ("tic", "¡Lo has conseguido!"),
         ("tac", "Bueno... con un poco de ayuda de todos."),
         ("narrador", "FIN. ¡Has salvado el Tiempo! Gracias por jugar."),
     ]},
]

HISTORIA = [
    {"titulo": "La Ciudad del Reloj", "hablante": "relojero", "episodios": EPISODIOS_1},
    {"titulo": "El Desierto de Arena", "hablante": "reina", "episodios": EPISODIOS_2},
    {"titulo": "La Torre de la Tormenta", "hablante": "tormenta", "episodios": EPISODIOS_3},
    {"titulo": "El Corazón del Tiempo", "hablante": "cronos", "episodios": EPISODIOS_4},
]
# todos los episodios seguidos: (capítulo, episodio dentro del capítulo, datos)
EPISODIOS = [(c, e, ep) for c, cap in enumerate(HISTORIA) for e, ep in enumerate(cap["episodios"])]

# Luchadores del torneo (además de ti)
LUCHADORES = [("Bip", "#e76f51"), ("Nuez", "#bc6c25"), ("Tornillo", "#6c757d"), ("Mecha", "#ef233c"),
              ("Pólvora", "#8338ec"), ("Tuerca", "#3a86ff"), ("Muelle", "#2a9d8f")]
RONDAS_TORNEO = [("Cuartos de final", "facil"), ("Semifinal", "normal"), ("Final", "dificil")]
NOMBRE_NIVEL = {"facil": "fácil", "normal": "normal", "dificil": "difícil"}
# compañeros de los luchadores en el torneo 2 contra 2 (cada luchador, uno distinto)
AYUDANTES_TORNEO = [("Perno", "#a5a58d"), ("Clic", "#4cc9f0"), ("Gancho", "#b56576"), ("Rulo", "#e9c46a"),
                    ("Chapa", "#577590"), ("Bujía", "#f3722c"), ("Grillo", "#90be6d")]
NOMBRE_NIVEL["jefe"] = "jefe"

# Segundo torneo: la Copa de los Poderes (16 luchadores, siempre con poderes, y en la final
# te espera el campeón de la última copa: un jefe)
LUCHADORES_PODERES = [("Bólido", "#ef476f"), ("Cometa", "#f78c6b"), ("Turbo", "#e63946"), ("Pila", "#06d6a0"),
                      ("Brújula", "#118ab2"), ("Yunque", "#6d6875"), ("Péndulo", "#b5838d"), ("Gong", "#cb997e"),
                      ("Fósforo", "#ff7b00"), ("Remolino", "#00b4d8"), ("Petardo", "#d00000"),
                      ("Sirena", "#ff70a6"), ("Badajo", "#7f5539"), ("Clavo", "#adb5bd")]
AYUDANTES_PODERES = [("Pinza", "#c9ada7"), ("Botón", "#e5989b"), ("Lupa", "#a2d2ff"), ("Tiza", "#f1faee"),
                     ("Grapa", "#9a8c98"), ("Cable", "#52b788"), ("Llave", "#ffb703"), ("Dado", "#e76f51"),
                     ("Rueda", "#6c757d"), ("Chicle", "#ffafcc"), ("Mecano", "#4ea8de"), ("Pito", "#b8c0ff"),
                     ("Cuerda", "#bc6c25"), ("Imán", "#d62828")]
RONDAS_PODERES = [("Octavos de final", "normal"), ("Cuartos de final", "normal"), ("Semifinal", "dificil"),
                  ("Final", "jefe")]
TORNEOS = {
    "reloj": {"nombre": "Copa del Reloj", "copas": "copas",
              "descripcion": "8 luchadores  ·  cuartos, semifinal y final  ·  mapas al azar",
              "luchadores": LUCHADORES, "ayudantes": AYUDANTES_TORNEO, "rondas": RONDAS_TORNEO,
              "campeones": None, "solo_poderes": False,
              "intro": ["¡Bienvenidos a la Copa del Reloj! Ocho luchadores, una sola copa.",
                        "Cada combate es a 3 rondas, en un mapa al azar. Y cada rival es más difícil.",
                        "Si pierdes, quedas eliminado. ¿Preparado?"]},
    "poderes": {"nombre": "Copa de los Poderes", "copas": "copas_poderes",
                "descripcion": "16 luchadores  ·  todos con poderes  ·  la final, contra un jefe",
                "luchadores": LUCHADORES_PODERES, "ayudantes": AYUDANTES_PODERES, "rondas": RONDAS_PODERES,
                "campeones": ["escarabajo", "reina", "voltio", "tormenta"], "solo_poderes": True,
                "intro": ["¡Bienvenidos a la Copa de los Poderes! Dieciséis luchadores... ¡y todos con poderes!",
                          "Octavos, cuartos, semifinal y final. Cada combate, a 3 rondas, en un mapa con poder.",
                          "Y en la final te espera el campeón de la última copa: {campeon}. ¿Te atreves?"]},
}


class Jefe(Bot):
    """Un bot especial: corona, varios poderes propios, un poco más rápido y siempre difícil."""
    es_jefe = True
    corona = True

    def __init__(self, datos, retraso=0.0, furioso=False):
        super().__init__(datos["nombre"], ROJO, datos["color"], retraso=retraso, nivel="dificil")
        self.clave = datos["clave"]
        self.habilidades = list(datos["habilidades"])
        self.bono_vel = datos["bono"]
        if furioso:             # hipnotizado (capítulo 4): más rápido y con un poder más
            self.bono_vel += 0.5
            if datos.get("extra_furioso"):
                self.habilidades.append(datos["extra_furioso"])


def datos_jefe(clave):
    return next(j for j in JEFES if j["clave"] == clave)


def crear_jefe(clave, retraso=0.0, furioso=False):
    return Jefe(datos_jefe(clave), retraso, furioso)


# Cómo jugar Historia, Torneo y Jefes (se elige antes de entrar):
#   "solo"  -> tú contra el rival (1 contra 1)
#   "amigo" -> J1 y J2 (dos personas) contra el rival y su secuaz (2 contra 2)
#   "bot"   -> tú y un bot compañero contra el rival y su secuaz (2 contra 2)
FORMATOS = [
    ("solo", "Solo  (1 contra 1)", "Tú contra el rival  ·  WASD o flechas, poder con E o P"),
    ("amigo", "Con un amigo  (2 contra 2)", "J1: WASD + E  ·  J2: flechas + P  ·  contra el rival y su secuaz"),
    ("bot", "Con un bot compañero  (2 contra 2)", "Tú y Compi contra el rival y su secuaz"),
]
COMPI = ("Compi", COL_AZUL_2)            # el bot compañero (formato "bot")

# En los 2 contra 2 cada rival viene con un secuaz: (nombre, color).
# Los secuaces de los jefes no tienen corona ni poderes propios (usan el del mapa).
SECUACES = {
    "Tic": ("Toc", "#f4a261"), "Tac": ("Toc", "#f4a261"),
    "chispa": ("Chispita", "#ffb703"), "hielo": ("Cubito", "#b8c0cc"),
    "rebote": ("Rebotín", "#b5e48c"), "relojero": ("Cuco", "#c77dff"),
    "Duna": ("Arenilla", "#e6ccb2"), "Siroco": ("Brisa", "#e0e1dd"),
    "escarabajo": ("Larva", "#95d5b2"), "reina": ("Granito", "#ddb892"),
    "Nimbo": ("Gotita", "#cdb4db"), "Granizo": ("Copo", "#e9ecef"),
    "voltio": ("Chispazo", "#fff3b0"), "tormenta": ("Relámpago", "#ced4da"),
    "cronos": ("Segundero", "#8e9aaf"),
}


# ---------------------------------------------------------------------------
# PROGRESO (se guarda en un archivo al lado del juego)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# PROGRESO (y usuario)
# ---------------------------------------------------------------------------
# Si abres el juego desde el lanzador (Juegos.py), te abre así:
#     python3 TimeBomb.py --usuario NOMBRE
# y cada usuario tiene su progreso en la carpeta "partidas", junto a este archivo.
# Si abres TimeBomb.py directamente, sin usuario, se usa "timebomb_progreso.json" (como antes).
CARPETA_JUEGO = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_PROGRESO_GENERAL = os.path.join(CARPETA_JUEGO, "timebomb_progreso.json")


def leer_usuario(argv):
    """El nombre que va detrás de --usuario, o None."""
    if "--usuario" in argv:
        i = argv.index("--usuario")
        if i + 1 < len(argv) and argv[i + 1].strip():
            return argv[i + 1].strip()
    return None


def archivo_progreso(usuario):
    if not usuario:
        return ARCHIVO_PROGRESO_GENERAL
    seguro = "".join(c if c.isalnum() or c in "_-" else "_" for c in usuario)
    return os.path.join(CARPETA_JUEGO, "partidas", f"timebomb_{seguro}.json")


USUARIO = leer_usuario(sys.argv)
ARCHIVO_PROGRESO = archivo_progreso(USUARIO)


def cargar_progreso():
    """Lee el progreso guardado (episodios de la historia, jefes vencidos y copas).
    La primera vez que entra un usuario, si había un progreso de antes (el de
    timebomb_progreso.json, de cuando no había usuarios) y nadie se lo ha quedado aún,
    ese usuario sigue desde ahí."""
    progreso = {"historia": 0, "jefes": [], "copas": 0, "copas_poderes": 0, "formato": "solo",
                "color_tu": COLOR_TU, "color_compi": COLOR_COMPI,
                "online": {k: 0 for k in CLAVES_ONLINE}, "ip": ""}
    ruta = ARCHIVO_PROGRESO
    heredado = None
    if USUARIO and ruta != ARCHIVO_PROGRESO_GENERAL and not os.path.exists(ruta):
        try:
            with open(ARCHIVO_PROGRESO_GENERAL, encoding="utf-8") as f:
                viejo = json.load(f)
            if isinstance(viejo, dict) and not viejo.get("dueno"):
                heredado = viejo
        except (OSError, ValueError):
            pass
    try:
        if heredado is not None:
            guardado = heredado
        else:
            with open(ruta, encoding="utf-8") as f:
                guardado = json.load(f)
        progreso.update({k: guardado[k] for k in progreso          # (sólo si el tipo es el bueno)
                         if k in guardado and isinstance(guardado[k], type(progreso[k]))})
    except (OSError, ValueError, TypeError, AttributeError):
        pass                    # la primera vez no hay archivo: se empieza de cero
    for clave in ("color_tu", "color_compi"):         # un color raro en el archivo -> el de siempre
        if progreso[clave] not in [c for _, c in PALETA]:
            progreso[clave] = COLOR_TU if clave == "color_tu" else COLOR_COMPI
    progreso["online"] = limpiar_online(progreso["online"])
    progreso["ip"] = progreso["ip"].strip()[:60]
    if heredado is not None:
        guardar_progreso(progreso)                  # ya es de este usuario...
        heredado["dueno"] = USUARIO                 # ...y queda apuntado, para que no lo herede otro
        escribir_json(ARCHIVO_PROGRESO_GENERAL, heredado)
    return progreso


def r2(x):
    """Número con 2 decimales (las fotos online van más cortas)."""
    return round(x, 2)


def nombre_corto(nombre, si_no="Rival"):
    nombre = str(nombre or "").strip()[:12]
    return nombre or si_no


def leer_inicio(msg):
    """Invitado: comprueba las reglas que manda el anfitrión. Devuelve los datos o None."""
    try:
        claves = [m["clave"] for m in MAPAS]
        paleta = [c for _, c in PALETA]
        datos = {
            "n": int(msg["n"]), "modo": msg["modo"], "mapa": msg["mapa"],
            "meta": [max(1, min(20, int(msg["meta"][0]))), max(1, min(5, int(msg["meta"][1])))],
            "bomba": max(3.0, min(30.0, float(msg["bomba"]))), "bots": msg["bots"],
            "nombres": [nombre_corto(n, "Rival") for n in msg["nombres"][:2]],
            "colores": [c if c in paleta else por_defecto
                        for c, por_defecto in zip(msg["colores"][:3], (COLOR_TU, COLOR_COMPI, COLOR_COMPI))],
            "episodio": max(0, min(len(EPISODIOS) - 1, int(msg.get("episodio", 0)))),
        }
    except (KeyError, TypeError, IndexError, ValueError):
        return None
    if (datos["modo"] not in [m for m, _ in ONLINE_MODOS] or datos["mapa"] not in claves
            or datos["bots"] not in ONLINE_NIVELES or len(datos["nombres"]) != 2 or len(datos["colores"]) < 2):
        return None
    if len(datos["colores"]) == 2:
        datos["colores"].append(COLOR_COMPI)
    return datos


def limpiar_online(datos):
    """Estadísticas online: sólo números enteros y no negativos (lo raro, a 0)."""
    return {k: v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else 0
            for k, v in ((k, datos.get(k)) for k in CLAVES_ONLINE)}


def escribir_json(ruta, datos):
    """Guarda sin riesgo: primero en un .tmp y luego lo cambia de nombre de golpe (si se
    cierra el juego a mitad, el archivo de antes sigue entero). Devuelve True si ha ido bien."""
    try:
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)
        return True
    except OSError:
        return False            # si no se puede guardar (carpeta de sólo lectura...), se sigue jugando


def guardar_progreso(progreso):
    escribir_json(ARCHIVO_PROGRESO, progreso)


# ---------------------------------------------------------------------------
# JUEGO
# ---------------------------------------------------------------------------
class Juego:
    # Modos de la pantalla de inicio: (clave, título, descripción, controles)
    MODOS = (
        ("2v2", "2 contra 2", "J1 y J2 contra 2 bots", "J1: WASD  ·  J2: flechas"),
        ("1v1", "1 contra 1", "J1 contra J2, en el mismo teclado", "J1: WASD  ·  J2: flechas"),
        ("1vbot", "1 contra bot", "J1 contra 1 bot", "J1: WASD o flechas"),
    )

    def __init__(self):
        # --- Ventana y Canvas ---
        self.root = tk.Tk()
        self.root.title("Timebomb Duels 2D" + (f"  ·  {USUARIO}" if USUARIO else ""))
        self.root.resizable(False, False)
        self.canvas = Lienzo(self.root, bg=COL_FONDO, highlightthickness=0)
        self.canvas.pack()

        # --- Teclado: conjunto de teclas pulsadas ---
        self.teclas_pulsadas = set()
        self._sueltas = {}          # teclas soltadas pendientes de confirmar
        self.root.bind("<KeyPress>", self._al_pulsar)
        self.root.bind("<KeyRelease>", self._al_soltar)
        self.root.bind("<FocusOut>", lambda e: self.teclas_pulsadas.clear())
        self.root.protocol("WM_DELETE_WINDOW", self.salir)
        self.vivo = True

        # --- Mundo ---
        self._mapas_hechos = {}         # cada mapa se prepara una vez (su navegación tarda un poco)
        self.mapa = self.preparar_mapa(MAPAS[0]["clave"])
        self.nav = self.mapa.nav
        self.bomba = Bomba()
        self.modo_elegido = None        # modo elegido en la primera pantalla, antes de elegir mapa
        self.hab_ronda = None           # poder de la ronda actual (el del mapa, o el de la ruleta)
        self.hab_ronda2 = None          # segundo poder de la ronda (mapas "Doble")
        self.combate = None             # combate de historia, torneo o jefes (o None en partida rápida)
        self.meta = (PUNTOS_PARA_GANAR, DIFERENCIA_PARA_GANAR)   # puntos para ganar y diferencia
        self.nombres = {AZUL: "AZUL", ROJO: "ROJO"}               # nombres en el marcador
        self.t_fin = 0.0
        self.progreso = cargar_progreso()
        self.formato = self.progreso["formato"] if self.progreso["formato"] in [f[0] for f in FORMATOS] else "solo"
        self.torneo = None              # torneo en marcha (o None)
        self.escena = None
        self.pantalla = "modos"         # "modos" o "mapas" (las dos pantallas del menú)
        self.estado_previo = "jugando"  # estado de la partida antes de poner la pausa (M)
        self.rect_botones_pausa = []

        # Los personajes se crean al elegir un modo en la pantalla de inicio
        self.modo = None
        self.personajes = []
        self.bots = []

        self.particulas = []
        self.onda = None
        self.misiles = []               # misiles en vuelo (poder "misil")
        self.trampas = []               # trampas en el suelo (poder "trampa")
        self.rayos = []                 # rayos del imán (sólo para dibujarlos)
        self.muros = []                 # muros en pie (poder "muro")
        self.destellos = []             # anillos que se abren (teletransporte, cámara lenta)
        self.id_suelo = None            # última figura del suelo del mapa (las trampas van encima)
        self.tiempo_bomba = TIEMPO_BOMBA
        self.t_anim = 0.0
        self._campos = {}
        self._clave_mensaje = None

        # --- Ratón (para la pantalla de inicio) ---
        self.canvas.bind("<Motion>", self._al_mover_raton)
        self.canvas.bind("<ButtonPress-1>", self._al_apretar_raton)
        self.canvas.bind("<B1-Motion>", self._al_arrastrar)
        self.canvas.bind("<ButtonRelease-1>", self._al_clicar)
        self.root.bind("<MouseWheel>", self._al_rueda)                      # Windows y Mac
        self.root.bind("<Button-4>", lambda e: self._al_rueda(e, -1))      # Linux: rueda arriba
        self.root.bind("<Button-5>", lambda e: self._al_rueda(e, 1))       # Linux: rueda abajo
        self._arrastre = None

        # --- Online (ver la parte "ONLINE" al final de la clase) ---
        self.con = None                 # conexión con el otro ordenador (red.Conexion) o None
        self.online = None              # None, "anfitrion" o "invitado"
        self.reglas = {"modo": 0, "mapa": 0, "meta": 1, "bomba": 1, "bots": 1, "episodio": 0}   # índices
        self.sel_regla = 0
        self.botones_online = []        # [(rect, acción)] de la pantalla online que se ve
        self.rect_online = None         # botón "Online (O)" del menú principal
        self.aviso_online = ""          # se enseña en el menú al volver
        self.teclas_remotas = set()     # anfitrión: teclas que tiene pulsadas el invitado
        self.eventos = []               # anfitrión: explosiones y destellos para la próxima foto
        self.datos_online = None
        self.resultado_online = None
        self.color_invitado = None
        self.historia_invitado = 0      # anfitrión: episodios superados por el invitado
        self.quiero_revancha = self.quiere_revancha = False
        self.rival_fuera = False
        self.cita_salir = -99.0
        self.n_partida = 0
        self._ultima_foto = 0.0
        self._estado_enviado = None
        self._teclas_enviadas = None
        self._clave_muros = None

        self.mostrar_menu()

    # ------------------------------------------------------------ modos

    @property
    def color_tu(self):
        return self.progreso["color_tu"]

    @property
    def color_compi(self):
        """El de tu compañero (J2 o Compi)... y el de tu rival J2 en el 1 contra 1."""
        return self.progreso["color_compi"]

    def crear_personajes(self, modo):
        """Crea los personajes del modo elegido. Teclas con el nombre de Tkinter, en minúsculas."""
        wasd = ("w", "s", "a", "d")
        flechas = ("up", "down", "left", "right")
        if self.online:
            self.crear_personajes_online(modo, wasd, flechas)
        elif modo == "2v2":
            j1 = Jugador("J1", AZUL, self.color_tu, wasd, teclas_habilidad=("e",), teclas_habilidad2=TECLAS_J1_PODER2)
            j2 = Jugador("J2", AZUL, self.color_compi, flechas, teclas_habilidad=("p",), teclas_habilidad2=TECLAS_J2_PODER2)
            b1 = Bot("Bot 1", ROJO, COL_ROJO, retraso=0.0)
            b2 = Bot("Bot 2", ROJO, COL_ROJO_2, retraso=0.1)
            b1.companero = b2
            b2.companero = b1
            self.personajes = [j1, j2, b1, b2]
        elif modo == "1v1":
            j1 = Jugador("J1", AZUL, self.color_tu, wasd, teclas_habilidad=("e",), teclas_habilidad2=TECLAS_J1_PODER2)
            # J2 en el equipo rojo, con el color del compañero (se elige en "Colores")
            j2 = Jugador("J2", ROJO, self.color_compi, flechas, teclas_habilidad=("p",), teclas_habilidad2=TECLAS_J2_PODER2)
            self.personajes = [j1, j2]
        elif modo == "combate":
            # historia, torneo y jefes: tu equipo (según el formato) contra los rivales del combate
            formato = self.combate.get("formato", "solo")
            if formato == "amigo":              # dos personas, como en el 2 contra 2
                mios = [Jugador("J1", AZUL, self.color_tu, wasd, teclas_habilidad=("e",), teclas_habilidad2=TECLAS_J1_PODER2),
                        Jugador("J2", AZUL, self.color_compi, flechas, teclas_habilidad=("p",), teclas_habilidad2=TECLAS_J2_PODER2)]
            else:                               # una persona: WASD o flechas, y E o P
                mios = [Jugador("Tú", AZUL, self.color_tu, wasd, flechas, teclas_habilidad=("e", "p"),
                            teclas_habilidad2=TECLAS_J1_PODER2 + TECLAS_J2_PODER2)]
                if formato == "bot":            # ... y un bot en tu equipo
                    mios.append(Bot(COMPI[0], AZUL, self.color_compi, retraso=0.05, nivel="dificil"))
            rivales = []
            for i, r in enumerate(self.combate["rivales"]):
                if r["tipo"] == "jefe":
                    rivales.append(crear_jefe(r["clave"], retraso=0.07 * i, furioso=r.get("furioso", False)))
                else:
                    rivales.append(Bot(r["nombre"], ROJO, r["color"], retraso=0.07 * i, nivel=r["nivel"]))
            if len(rivales) == 2:
                rivales[0].companero = rivales[1]
                rivales[1].companero = rivales[0]
            self.personajes = mios + rivales
        else:  # "1vbot"
            # una sola persona: vale WASD o flechas, y E o P para el dash
            j1 = Jugador("J1", AZUL, self.color_tu, wasd, flechas, teclas_habilidad=("e", "p"),
                            teclas_habilidad2=TECLAS_J1_PODER2 + TECLAS_J2_PODER2)
            b1 = Bot("Bot", ROJO, COL_ROJO)
            self.personajes = [j1, b1]
        self.bots = [p for p in self.personajes if isinstance(p, Bot)]

    def crear_personajes_online(self, modo, wasd, flechas):
        """Online: el anfitrión (azul) y el invitado (rojo en 1v1; azul, con él, en 2v2).
        Los dos juegan con WASD o flechas, E y Q, cada uno en su ordenador."""
        d = self.datos_online
        anfitrion = Jugador(d["nombres"][0], AZUL, d["colores"][0], wasd, flechas, teclas_habilidad=("e", "p"),
                            teclas_habilidad2=TECLAS_J1_PODER2 + TECLAS_J2_PODER2)
        invitado = Jugador(d["nombres"][1], ROJO if modo in MODOS_RIVALES else AZUL, d["colores"][1], wasd)
        invitado.remoto = True          # (en el anfitrión, se mueve con lo que llega por la red)
        self.personajes = [anfitrion, invitado]
        if modo == "parejas":           # cada persona con un bot en su equipo
            self.personajes += [Bot(COMPI[0], AZUL, d["colores"][2], retraso=0.05, nivel=d["bots"]),
                                Bot("Ayudante", ROJO, COL_ROJO_2, retraso=0.1, nivel=d["bots"])]
        elif modo == "historia":        # como el formato "amigo": contra el rival y su secuaz
            rivales = []
            for i, r in enumerate(self.combate["rivales"]):
                if r["tipo"] == "jefe":
                    rivales.append(crear_jefe(r["clave"], retraso=0.07 * i, furioso=r.get("furioso", False)))
                else:
                    rivales.append(Bot(r["nombre"], ROJO, r["color"], retraso=0.07 * i, nivel=r["nivel"]))
            if len(rivales) == 2:
                rivales[0].companero, rivales[1].companero = rivales[1], rivales[0]
            self.personajes += rivales
        elif modo == "2v2":
            b1 = Bot("Bot 1", ROJO, COL_ROJO, retraso=0.0, nivel=d["bots"])
            b2 = Bot("Bot 2", ROJO, COL_ROJO_2, retraso=0.1, nivel=d["bots"])
            b1.companero, b2.companero = b2, b1
            self.personajes += [b1, b2]

    def preparar_mapa(self, clave):
        if clave not in self._mapas_hechos:
            definicion = next(m for m in MAPAS if m["clave"] == clave)
            self._mapas_hechos[clave] = Mapa(definicion)
        return self._mapas_hechos[clave]

    def empezar_modo(self, modo, mapa="clasico"):
        """Desde el menú: prepara el modo y el mapa, y empieza la partida."""
        self.modo = modo
        if modo == "combate":
            self.meta = self.combate.get("meta", (3, 1))
            self.nombres = self.combate.get("nombres", {AZUL: "TÚ", ROJO: "RIVAL"})
        else:
            self.combate = None
            self.meta = (PUNTOS_PARA_GANAR, DIFERENCIA_PARA_GANAR)
            self.nombres = {AZUL: "AZUL", ROJO: "ROJO"}
        self.tiempo_bomba = TIEMPO_BOMBA
        self.preparar_arena(mapa)
        self.reiniciar_partida()

    def preparar_arena(self, mapa):
        """Mapa, personajes y dibujo de la partida (todo limpio)."""
        self.mapa = self.preparar_mapa(mapa)
        self.nav = self.mapa.nav
        self.canvas.delete("all")       # borra la pantalla de inicio
        self._clave_mensaje = None
        self.misiles = []
        self.trampas = []
        self.rayos = []
        self.muros = []
        self.destellos = []
        self.mapa.temporales = []
        self.mapa.bloquean = {}
        self.particulas = []
        self.onda = None
        self.teclas_pulsadas.clear()
        self.crear_personajes(self.modo)
        self.crear_dibujo()

    def _limpiar_para_menu(self, pantalla):
        self.estado = "menu"
        self.pantalla = pantalla
        self.modo = None
        self.personajes = []
        self.bots = []
        self.misiles = []
        self.trampas = []
        self.rayos = []
        self.muros = []
        self.destellos = []
        self.mapa.temporales = []
        self.mapa.bloquean = {}
        self.particulas = []
        self.onda = None
        self._clave_mensaje = None
        self.teclas_pulsadas.clear()
        self.canvas.delete("all")
        self.combate = None             # si se estaba en un combate, se abandona
        self.rect_tarjetas = []
        self.rect_online = None
        self.botones_online = []
        self.menu_ids = {"tarjetas": []}
        self.seleccion = 0              # tarjeta resaltada (se cambia con flechas/WASD o el ratón)

    # ------------------------------------------------------------ pantallas del menú
    def items_principal(self):
        """Tarjetas de la pantalla principal (con el progreso guardado)."""
        pr = self.progreso
        jefes = [(datos_jefe(c).get("corto", "Relojero"), datos_jefe(c)["color"], True)
                 for c in ("relojero", "reina", "tormenta", "cronos")]
        gris = "#9aa0ad"
        return [
            ("rapida", "Partida rápida", "2 contra 2, 1 contra 1 o contra un bot",
             f"{len(MAPAS)} mapas  ·  {len(COOLDOWN_HABILIDAD)} poderes",
             ([("J1", self.color_tu), ("J2", self.color_compi)], [("Bot", COL_ROJO), ("Bot", COL_ROJO_2)])),
            ("historia", "Historia", f"{len(HISTORIA)} capítulos  ·  {len(EPISODIOS)} episodios",
             f"Episodios superados: {min(pr['historia'], len(EPISODIOS))}/{len(EPISODIOS)}",
             ([("Tú", self.color_tu)], [("Cronos", datos_jefe("cronos")["color"], True)])),
            ("torneo", "Torneo", "Copa del Reloj y Copa de los Poderes",
             f"Copas: {pr['copas']} del Reloj  ·  {pr['copas_poderes']} de los Poderes",
             ([("Tú", self.color_tu)], [("?", gris), ("?", gris), ("?", gris)])),
            ("jefes", "Jefes", f"{len(JEFES)} jefes con corona",
             f"Vencidos: {len(pr['jefes'])}/{len(JEFES)}", ([("Tú", self.color_tu)], jefes)),
            ("colores", "Colores", "Elige tu color y el de tu compañero",
             "En 1 contra 1, el de tu compañero es el de tu rival",
             ([("Tú", self.color_tu), ("Compi", self.color_compi)], [])),
        ]

    def items_modos(self):
        equipos = {
            "2v2": ([("J1", self.color_tu), ("J2", self.color_compi)], [("Bot", COL_ROJO), ("Bot", COL_ROJO_2)]),
            "1v1": ([("J1", self.color_tu)], [("J2", self.color_compi)]),
            "1vbot": ([("J1", self.color_tu)], [("Bot", COL_ROJO)]),
        }
        return [(clave, titulo, desc, controles, equipos[clave]) for clave, titulo, desc, controles in self.MODOS]

    def mostrar_menu(self):
        """Pantalla principal: Partida rápida, Historia, Torneo y Jefes."""
        self._limpiar_para_menu("principal")
        aviso, self.aviso_online = self.aviso_online, ""     # lo de online se ve una vez
        self.crear_menu(self.items_principal(), aviso or (f"¿A qué quieres jugar, {USUARIO}?" if USUARIO
                                                          else "¿A qué quieres jugar?"),
                        "Clic, o teclas 1 a 5   ·   ↑ ↓ y Enter   ·   Esc: salir", alto=86, paso=96)
        self.dibujar_boton_online()
        self.actualizar_menu()

    def mostrar_modos(self):
        """Partida rápida: 2 contra 2, 1 contra 1 o 1 contra bot."""
        self._limpiar_para_menu("modos")
        self.crear_menu(self.items_modos(), "Partida rápida: elige modo",
                        "Clic, o teclas 1 · 2 · 3   ·   ↑ ↓ y Enter   ·   Esc: volver")
        self.actualizar_menu()

    def mostrar_lista(self, titulo, subtitulo, items, volver, ayuda=None):
        """Pantalla de lista (con scroll): mapas, capítulos, jefes, torneo, resultados...
        Cada item: nombre, descripcion, y opcionales etiqueta (texto, color), dibujo
        (función que dibuja la miniatura), bloqueado y accion (qué pasa al elegirlo)."""
        self._limpiar_para_menu("lista")
        self.lista_titulo, self.lista_subtitulo = titulo, subtitulo
        self.lista_items, self.lista_volver = items, volver
        n = len(items)
        self.lista_ayuda = ayuda or (f"Arrastra o usa la rueda  ·  teclas 1 a {min(n, 9)}" + (" y 0" if n >= 10 else "")
                                     + "  ·  ↑ ↓ y Enter  ·  Esc: volver")
        self.crear_menu_lista()

    def mostrar_mapas(self):
        """Partida rápida: elegir mapa para el modo ya elegido."""
        etiquetas = {"dash": ("DASH", COL_AMARILLO), "misil": ("MISIL", "#ffab8f"), "salto": ("SALTO", "#a6e3a1"),
                     "escudo": ("ESCUDO", "#9fe7df"), "iman": ("IMÁN", "#d3b5f7"),
                     "trampa": ("TRAMPA", "#b7e2f5"), "ruleta": ("RULETA", "#f7c6e0"),
                     "muro": ("MURO", "#e9d8a6"), "bumeran": ("BUMERÁN", "#ffd6a5"),
                     "confusion": ("CONFUSIÓN", "#e0c3fc"), "tele": ("TELE", "#cdb4db"),
                     "lento": ("LENTO", "#dee2e6")}
        items = []
        for m in MAPAS:
            items.append({
                "nombre": m["nombre"], "descripcion": m["descripcion"],
                "etiqueta": ("DOBLE", "#ffc8dd") if m.get("doble") else etiquetas.get(m.get("habilidad")),
                "dibujo": lambda x, y, lado, tags, m=m: self.dibujar_miniatura(m, x, y, lado, tags),
                "accion": lambda clave=m["clave"]: self.empezar_modo(self.modo_elegido, clave),
            })
        nombre_modo = next(m[1] for m in self.MODOS if m[0] == self.modo_elegido)
        self.mostrar_lista("Elige un mapa", f"Modo: {nombre_modo}", items, self.mostrar_modos)

    # ------------------------------------------------------------ colores
    def dibujo_color(self, color):
        """Miniatura: un muñequito de ese color."""
        def dibujo(x, y, lado, tags):
            self.canvas.create_rectangle(x, y, x + lado, y + lado, fill="#f6f7fa", outline="#d0d3da", tags=tags)
            self.dibujar_retrato(x + lado / 2, y + lado / 2, lado * 0.32, color, False, tags)
        return dibujo

    def nombre_color(self, color):
        return next((n for n, c in PALETA if c == color), "?")

    def mostrar_colores(self):
        """Elegir tu color y el de tu compañero (que, en 1 contra 1, es el de tu rival J2)."""
        items = [
            {"nombre": f"Tu color: {self.nombre_color(self.color_tu)}",
             "descripcion": "J1 en partida rápida, y tú en Historia, Torneos y Jefes",
             "dibujo": self.dibujo_color(self.color_tu), "accion": lambda: self.mostrar_paleta("color_tu")},
            {"nombre": f"Tu compañero: {self.nombre_color(self.color_compi)}",
             "descripcion": "J2 en 2 contra 2, Compi... y en 1 contra 1, tu rival J2",
             "dibujo": self.dibujo_color(self.color_compi), "accion": lambda: self.mostrar_paleta("color_compi")},
            {"nombre": "Los colores de siempre", "descripcion": "Azul para ti y celeste para tu compañero",
             "accion": self.colores_de_siempre},
        ]
        self.mostrar_lista("Colores", "Los nombres siguen saliendo del color del equipo (azul o rojo)",
                           items, self.mostrar_menu,
                           ayuda="Clic, o teclas 1 · 2 · 3   ·   ↑ ↓ y Enter   ·   Esc: volver")

    def mostrar_paleta(self, clave):
        """Los colores para elegir. Si eliges el que tiene el otro, os los cambiáis."""
        otra = "color_compi" if clave == "color_tu" else "color_tu"
        actual = self.progreso[clave]
        items = []
        for nombre, color in PALETA:
            if color == actual:
                etiqueta = ("ELEGIDO", "#a6e3a1")
            elif color == self.progreso[otra]:
                etiqueta = ("COMPAÑERO" if clave == "color_tu" else "TÚ", "#cfe0ff")
            else:
                etiqueta = None
            items.append({"nombre": nombre, "descripcion": "", "etiqueta": etiqueta,
                          "dibujo": self.dibujo_color(color),
                          "accion": lambda color=color: self.elegir_color(clave, color)})
        titulo = "Tu color" if clave == "color_tu" else "Color de tu compañero"
        self.mostrar_lista(titulo, "Si eliges el del otro, os los cambiáis", items, self.mostrar_colores)
        i = [c for _, c in PALETA].index(actual)
        self.seleccion = i
        self.asegurar_visible(i)
        self.actualizar_menu()

    def elegir_color(self, clave, color):
        otra = "color_compi" if clave == "color_tu" else "color_tu"
        if self.progreso[otra] == color:                # el del otro: os los cambiáis
            self.progreso[otra] = self.progreso[clave]
        self.progreso[clave] = color
        guardar_progreso(self.progreso)
        self.mostrar_colores()

    def colores_de_siempre(self):
        self.progreso["color_tu"], self.progreso["color_compi"] = COLOR_TU, COLOR_COMPI
        guardar_progreso(self.progreso)
        self.mostrar_colores()

    def mostrar_resultado(self, titulo, subtitulo, opciones):
        """Pantalla tras un combate de historia, torneo o jefes: [(texto, acción), ...]."""
        items = [{"nombre": texto, "descripcion": "", "accion": accion} for texto, accion in opciones]
        self.mostrar_lista(titulo, subtitulo, items, opciones[-1][1],
                           ayuda="Clic, o teclas 1 a %d   ·   ↑ ↓ y Enter" % len(opciones))

    def opciones_menu(self):
        if self.pantalla == "principal":
            return self.items_principal()
        if self.pantalla == "modos":
            return self.MODOS
        if self.pantalla == "lista":
            return self.lista_items
        return []

    def elegir_opcion(self, i):
        """Se ha elegido la tarjeta i de la pantalla actual del menú."""
        if self.pantalla == "principal":
            clave = self.items_principal()[i][0]
            if clave == "rapida":
                self.mostrar_modos()
            elif clave == "colores":
                self.mostrar_colores()
            elif clave == "torneo" and getattr(self, "torneo", None) is not None:
                self.mostrar_torneo()           # torneo a medias: se sigue como se empezó
            else:
                self.elegir_formato({"historia": self.mostrar_historia, "torneo": self.mostrar_torneos,
                                     "jefes": self.mostrar_jefes}[clave])
        elif self.pantalla == "modos":
            self.modo_elegido = self.MODOS[i][0]
            self.mostrar_mapas()
        elif self.pantalla == "lista":
            item = self.lista_items[i]
            if not item.get("bloqueado"):
                item["accion"]()

    def volver_menu(self):
        """Esc en una pantalla del menú."""
        if self.pantalla == "principal":
            self.salir()
        elif self.pantalla == "modos":
            self.mostrar_menu()
        elif self.pantalla == "lista":
            self.lista_volver()
        elif self.pantalla == "escena":
            self.avanzar_escena(saltar=True)

    def jugar_combate(self, combate):
        """Empieza un combate de historia, torneo o jefes (ver crear_personajes, modo 'combate').
        En los 2 contra 2 el rival viene con su secuaz."""
        combate = dict(combate)
        formato = combate.setdefault("formato", self.formato)
        if formato != "solo" and len(combate["rivales"]) == 1:
            combate["rivales"] = combate["rivales"] + [self.secuaz_de(combate["rivales"][0])]
        combate["nombres"] = dict(combate["nombres"])
        combate["nombres"][AZUL] = {"solo": "TÚ", "amigo": "J1 + J2", "bot": "TÚ + COMPI"}[formato]
        self.combate = combate
        self.empezar_modo("combate", combate["mapa"])

    def secuaz_de(self, rival):
        """El compañero del rival en los 2 contra 2 (un bot normal: sin corona)."""
        if rival.get("secuaz"):
            nombre, color = rival["secuaz"]
        else:
            nombre, color = SECUACES.get(rival.get("clave") or rival.get("nombre"), ("Ayudante", "#adb5bd"))
        nivel = "normal" if rival["tipo"] == "jefe" else rival["nivel"]
        return {"tipo": "bot", "nombre": nombre, "color": color, "nivel": nivel}

    def texto_formato(self):
        return {"solo": "jugando solo (1 contra 1)", "amigo": "2 contra 2 con un amigo",
                "bot": "2 contra 2 con Compi"}[self.formato]

    def texto_derrota(self, nombre, rival, formato=None):
        if (formato or self.formato) == "solo":
            return f"{nombre} te ha ganado"
        return f"{nombre} y {self.nombre_secuaz(rival)} os han ganado"

    def nombre_secuaz(self, rival):
        return self.secuaz_de(rival)["nombre"]

    def linea_formato(self, rival, nombre_rival):
        """Frase del narrador antes de un combate 2 contra 2 (o nada si juegas solo)."""
        secuaz = self.nombre_secuaz(rival)
        if self.formato == "amigo":
            return [("narrador", f"Hoy sois dos contra dos: {nombre_rival} viene con {secuaz}. "
                                 "J1 juega con WASD y E; J2, con las flechas y P.")]
        if self.formato == "bot":
            return [("narrador", f"Hoy sois dos contra dos: {nombre_rival} viene con {secuaz}, "
                                 f"y tú vienes con {COMPI[0]}, tu bot compañero.")]
        return []

    def elegir_formato(self, destino):
        """Antes de Historia, Torneo o Jefes: ¿solo, con un amigo o con un bot compañero?"""
        def dibujo_formato(clave):
            azules = {"solo": [self.color_tu], "amigo": [self.color_tu, self.color_compi],
                      "bot": [self.color_tu, self.color_compi]}[clave]
            rojos = ["#9d4edd"] if clave == "solo" else ["#9d4edd", SECUACES["relojero"][1]]

            def dibujo(x, y, lado, tags):
                self.canvas.create_rectangle(x, y, x + lado, y + lado, fill="#f6f7fa", outline="#d0d3da",
                                             tags=tags)
                for fila, colores in ((0.3, azules), (0.76, rojos)):
                    for k, color in enumerate(colores):
                        cx = x + lado * (0.5 + (k - (len(colores) - 1) / 2) * 0.4)
                        self.dibujar_retrato(cx, y + lado * fila, lado * 0.11, color,
                                             fila > 0.5 and k == 0, tags)
            return dibujo

        def elegir(clave):
            self.formato = clave
            if self.progreso.get("formato") != clave:
                self.progreso["formato"] = clave
                guardar_progreso(self.progreso)
            destino()

        items = [{"nombre": nombre, "descripcion": desc,
                  "dibujo": dibujo_formato(clave), "accion": lambda clave=clave: elegir(clave)}
                 for clave, nombre, desc in FORMATOS]
        self.mostrar_lista("¿Cómo queréis jugar?", "Historia, Torneo y Jefes: solo o 2 contra 2",
                           items, self.mostrar_menu,
                           ayuda="Clic, o teclas 1 · 2 · 3   ·   ↑ ↓ y Enter   ·   Esc: volver")
        self.seleccion = [f[0] for f in FORMATOS].index(self.formato)
        self.actualizar_menu()

    # ------------------------------------------------------------ teclado
    def _al_pulsar(self, e):
        k = e.keysym.lower()
        pendiente = self._sueltas.pop(k, None)
        if pendiente is not None:
            self.root.after_cancel(pendiente)
        nueva = k not in self.teclas_pulsadas
        self.teclas_pulsadas.add(k)
        if not nueva:
            return                      # tecla mantenida: sólo cuenta para moverse

        if self.online and self.estado != "menu":
            self.tecla_partida_online(k)
            return
        if self.estado == "menu" and self.pantalla in ("online_reglas", "online_espera"):
            self.tecla_pantalla_online(k)
            return
        if self.estado == "menu" and self.pantalla == "principal" and k == "o" and red is not None:
            self.abrir_online()
            return

        if self.estado == "menu" and self.pantalla == "escena":
            # diálogo de la historia: Enter, espacio (o clic) siguen; Esc lo salta
            if k in ("return", "kp_enter", "space"):
                self.avanzar_escena()
            elif k == "escape":
                self.avanzar_escena(saltar=True)
            return

        if self.estado == "menu":
            # menú: los números eligen; flechas o W/S mueven; Enter o espacio aceptan
            n = len(self.opciones_menu())
            if n == 0:
                return
            numeros = {str((i + 1) % 10): i for i in range(min(n, 10))}       # 1..9, y 0 = el 10
            numeros.update({f"kp_{(i + 1) % 10}": i for i in range(min(n, 10))})
            numeros.update({k2: i for i, k2 in enumerate(("kp_end", "kp_down", "kp_next", "kp_left", "kp_begin"))
                            if i < n})
            if k in numeros:
                self.elegir_opcion(numeros[k])
            elif k in ("up", "w", "down", "s"):
                self.seleccion = (self.seleccion + (-1 if k in ("up", "w") else 1)) % n
                if self.pantalla == "lista":
                    self.asegurar_visible(self.seleccion)
                self.actualizar_menu()
            elif k in ("return", "kp_enter", "space"):
                self.elegir_opcion(self.seleccion)
            elif k == "escape":
                self.volver_menu()
            return

        if self.estado == "pausa":
            # menú de pausa: 1/2/3 eligen; flechas o W/S mueven; Enter o espacio aceptan
            if k in ("m", "escape"):
                self.elegir_pausa(0)                    # continuar
            elif k in ("1", "2", "3", "kp_1", "kp_2", "kp_3"):
                self.elegir_pausa(int(k[-1]) - 1)
            elif k in ("up", "w", "down", "s"):
                self.sel_pausa = (self.sel_pausa + (-1 if k in ("up", "w") else 1)) % len(self.OPCIONES_PAUSA)
                self.actualizar_pausa()
            elif k in ("return", "kp_enter", "space"):
                self.elegir_pausa(self.sel_pausa)
            return

        if k == "m":
            self.pausar()
        elif k == "escape":
            self.mostrar_menu()
        elif k == "r":
            self.reiniciar_partida()
        elif self.estado == "jugando":
            # poder del mapa: J1 con E, J2 con P; el 2º poder (mapas "Doble"): J1 con Q, J2 con Ñ o 0
            for p in self.vivos():
                if isinstance(p, Jugador) and k in p.teclas_habilidad and p.habilidades:
                    p.pide_habilidad = p.habilidades[0]
                elif isinstance(p, Jugador) and k in p.teclas_habilidad2 and len(p.habilidades) > 1:
                    p.pide_habilidad = p.habilidades[1]

    # ------------------------------------------------------------ ratón
    def _tarjeta_en(self, x, y):
        """Índice de la tarjeta del menú que hay en (x, y) (píxeles reales del ratón), o None."""
        x, y = x / TAMANO_VENTANA, y / TAMANO_VENTANA      # al tamaño "grande" con el que se dibuja
        for i, (x0, y0, x1, y1) in enumerate(self.rect_tarjetas):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return i
        return None

    # ------------------------------------------------------------ pausa (M)
    OPCIONES_PAUSA = ("Continuar", "Reiniciar", "Menú")

    def pausar(self):
        """Para todo (bomba, movimientos, misiles) y enseña el menú de pausa."""
        self.estado_previo = self.estado
        self.estado = "pausa"
        self.sel_pausa = 0
        cv = self.canvas
        ancho, alto = 340, 300
        x0, y0 = CENTRO_X - ancho / 2, CENTRO_Y - alto / 2
        rect_redondeado(cv, x0 + 5, y0 + 7, x0 + ancho + 5, y0 + alto + 7, 22, fill="#9b978c", outline="",
                        tags="pausa")
        rect_redondeado(cv, x0, y0, x0 + ancho, y0 + alto, 22, fill=COL_BLANCO, outline="#3c3e46", width=2,
                        tags="pausa")
        cv.create_text(CENTRO_X, y0 + 44, text="Pausa", fill=COL_TEXTO, font=(FUENTE, -34, "bold"), tags="pausa")
        self.rect_botones_pausa = []
        self.ids_pausa = []
        for i, texto in enumerate(self.OPCIONES_PAUSA):
            by0 = y0 + 86 + i * 66
            rect = (x0 + 40, by0, x0 + ancho - 40, by0 + 52)
            self.rect_botones_pausa.append(rect)
            fondo = rect_redondeado(cv, *rect, 12, fill=COL_BLANCO, outline="#d0d3da", width=2, tags="pausa")
            numero = rect_redondeado(cv, rect[0] + 12, by0 + 10, rect[0] + 44, by0 + 42, 8,
                                     fill=COL_CAJA_OSCURA, outline="", tags="pausa")
            cv.create_text(rect[0] + 28, by0 + 26, text=str(i + 1), fill=COL_BLANCO,
                           font=(FUENTE, -18, "bold"), tags="pausa")
            cv.create_text(rect[0] + 62, by0 + 26, anchor="w", text=texto, fill=COL_TEXTO,
                           font=(FUENTE, -22, "bold"), tags="pausa")
            self.ids_pausa.append((fondo, numero))
        self.actualizar_pausa()

    def actualizar_pausa(self):
        for i, (fondo, numero) in enumerate(self.ids_pausa):
            elegida = i == self.sel_pausa
            self.canvas.itemconfigure(fondo, fill="#eef3ff" if elegida else COL_BLANCO,
                                      outline=COL_AZUL if elegida else "#d0d3da", width=3 if elegida else 2)
            self.canvas.itemconfigure(numero, fill=COL_AZUL if elegida else COL_CAJA_OSCURA)

    def elegir_pausa(self, i):
        self.canvas.delete("pausa")
        self.canvas.configure(cursor="")
        if i == 0:              # continuar: todo sigue justo donde estaba
            self.estado = self.estado_previo
        elif i == 1:            # reiniciar la partida (mismo modo y mapa)
            self.estado = self.estado_previo
            self.reiniciar_partida()
        else:                   # volver a la pantalla de inicio (2v2, 1v1, 1 contra bot)
            self.mostrar_menu()

    def _boton_pausa_en(self, x, y):
        x, y = x / TAMANO_VENTANA, y / TAMANO_VENTANA
        for i, (x0, y0, x1, y1) in enumerate(self.rect_botones_pausa):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return i
        return None

    def _al_mover_raton(self, e):
        if self.pantalla_con_botones():
            encima = self._boton_online_en(e.x, e.y) is not None
            self.canvas.configure(cursor="hand2" if encima else "")
            return
        if self.estado == "pausa":
            i = self._boton_pausa_en(e.x, e.y)
            if i is not None and i != self.sel_pausa:
                self.sel_pausa = i
                self.actualizar_pausa()
            self.canvas.configure(cursor="hand2" if i is not None else "")
            return
        if self.estado != "menu":
            return
        i = self._tarjeta_en(e.x, e.y)
        if i is not None and i != self.seleccion:
            self.seleccion = i
            self.actualizar_menu()
        encima = i is not None or (self.pantalla == "principal" and self.en_boton_online(e.x, e.y))
        self.canvas.configure(cursor="hand2" if encima else "")

    def _al_apretar_raton(self, e):
        # puede ser un clic o el principio de un arrastre (en la lista de mapas)
        self._arrastre = {"y": e.y, "scroll": getattr(self, "scroll", 0.0), "movido": False}

    def _al_arrastrar(self, e):
        if self.estado != "menu" or self.pantalla != "lista" or self._arrastre is None:
            return
        dy = (e.y - self._arrastre["y"]) / TAMANO_VENTANA
        if abs(dy) > 6:
            self._arrastre["movido"] = True
        if self._arrastre["movido"]:
            self.mover_scroll(self._arrastre["scroll"] - dy)   # arrastrar hacia arriba = bajar la lista

    def _al_rueda(self, e, sentido=None):
        if self.estado != "menu" or self.pantalla != "lista":
            return
        if sentido is None:                 # Windows: delta = ±120 por "clic"; Mac: ±1, 2, 3...
            sentido = -1 if e.delta > 0 else 1
        self.mover_scroll(self.scroll + sentido * 60)

    def _al_clicar(self, e):
        """Al soltar el botón: si no se ha arrastrado, es un clic en la tarjeta."""
        arrastre, self._arrastre = self._arrastre, None
        if self.pantalla_con_botones():
            i = self._boton_online_en(e.x, e.y)
            if i is not None:
                self.canvas.configure(cursor="")
                self.botones_online[i][1]()
            return
        if self.estado == "menu" and self.pantalla == "principal" and self.en_boton_online(e.x, e.y):
            self.canvas.configure(cursor="")
            self.abrir_online()
            return
        if self.estado == "pausa":
            i = self._boton_pausa_en(e.x, e.y)
            if i is not None:
                self.elegir_pausa(i)
            return
        if self.estado != "menu" or (arrastre is not None and arrastre["movido"]):
            return
        if self.pantalla == "escena":
            self.avanzar_escena()
            return
        i = self._tarjeta_en(e.x, e.y)
        if i is not None:
            self.canvas.configure(cursor="")
            self.elegir_opcion(i)

    def _al_soltar(self, e):
        # En algunos sistemas (Linux), al mantener una tecla llegan "soltar + pulsar"
        # falsos muy seguidos. Esperamos 30 ms antes de darla por soltada.
        k = e.keysym.lower()
        pendiente = self._sueltas.pop(k, None)
        if pendiente is not None:
            self.root.after_cancel(pendiente)
        self._sueltas[k] = self.root.after(30, lambda: self._soltar(k))

    def _soltar(self, k):
        self._sueltas.pop(k, None)
        self.teclas_pulsadas.discard(k)

    # ------------------------------------------------------- partida y rondas
    def reiniciar_partida(self):
        self.puntos = {AZUL: 0, ROJO: 0}
        self.ronda = 0
        self.ganador = None
        self.equipo_siguiente = random.choice([AZUL, ROJO])
        self.nueva_ronda()

    def nueva_ronda(self):
        self.ronda += 1
        # todos a su sitio: azules a la izquierda (x = -salida_x), rojos a la derecha (x = +salida_x)
        # con dos por equipo, en z = -4 y z = +4; con uno, en el centro (z = 0)
        sx = self.mapa.salida_x
        for equipo, x, mira in ((AZUL, -sx, (1, 0)), (ROJO, sx, (-1, 0))):
            del_equipo = [p for p in self.personajes if p.equipo == equipo]
            filas = [-4, 4] if len(del_equipo) == 2 else [0]
            for p, z in zip(del_equipo, filas):
                p.colocar(x, z, mira)
        # poderes de esta ronda: el del mapa (en "Ruleta", uno al azar cada ronda);
        # los jefes tienen siempre los suyos
        hab = self.mapa.habilidad
        if hab == "ruleta":
            hab = random.choice(HABILIDADES_RULETA)
        self.hab_ronda = hab
        # mapas "Doble": un segundo poder, al azar en cada ronda (distinto del primero)
        self.hab_ronda2 = random.choice([h for h in HABILIDADES_RULETA if h != hab]) if self.mapa.doble else None
        poder_jugador = self.combate.get("poder_jugador") if self.combate else None
        for p in self.personajes:
            if p.es_jefe:
                continue
            if poder_jugador and p.equipo == AZUL:
                p.habilidades = [poder_jugador]     # en algunos combates te dan un poder (a tu equipo)
            else:
                p.habilidades = [h for h in (hab, self.hab_ronda2) if h]
        for b in self.bots:
            b.reiniciar_ia()
        # la bomba empieza en alguien al azar; el equipo que empieza va alternando
        equipo = self.equipo_siguiente
        self.equipo_siguiente = ROJO if equipo == AZUL else AZUL
        candidatos = [p for p in self.personajes if p.equipo == equipo]
        self.bomba.reiniciar(random.choice(candidatos), self.tiempo_bomba)
        self.canvas.delete("fx")        # restos de la explosión anterior
        self.borrar_misiles()
        self.particulas = []
        self.onda = None
        self.continuacion = False       # False = ronda nueva; True = la ronda sigue tras una muerte
        self.estado = "preparando"
        self.t_estado = TIEMPO_PREPARACION

    def explotar(self):
        """La bomba explota: el que la tiene queda eliminado.
        Si a su equipo no le queda nadie, pierde la ronda; si no, la ronda sigue."""
        perdedor = self.bomba.portador
        perdedor.vivo = False
        self.ultimo_perdedor = perdedor
        self.crear_explosion(perdedor.pos + perdedor.mira * 1.5)
        quedan = [p for p in self.vivos() if p.equipo == perdedor.equipo]
        self.estado = "explosion"
        if quedan:
            # sigue la ronda (por ejemplo, 1 contra 2)
            self.fin_de_ronda = False
            self.t_estado = TIEMPO_EXPLOSION_SIGUE
        else:
            # equipo sin nadie vivo: el otro equipo gana la ronda
            self.fin_de_ronda = True
            ganador_ronda = ROJO if perdedor.equipo == AZUL else AZUL
            self.puntos[ganador_ronda] += 1
            self.ultimo_ganador_ronda = ganador_ronda
            a, r = self.puntos[AZUL], self.puntos[ROJO]
            if max(a, r) >= self.meta[0] and abs(a - r) >= self.meta[1]:
                self.ganador = AZUL if a > r else ROJO
            self.t_estado = TIEMPO_EXPLOSION

    def continuar_ronda(self):
        """Tras una muerte la ronda sigue: todos se quedan donde están, 1 segundo quietos,
        y la bomba vuelve a 10 segundos en un jugador vivo al azar."""
        vivos = self.vivos()
        for p in self.personajes:
            p.dir_mov = Vector()
            p.parar_habilidades()       # si alguien estaba saltando, cae ya (fuera de las paredes)
            self.mapa.resolver_colision(p.pos, RADIO)
        self.borrar_misiles()
        portador = random.choice(vivos)
        self.bomba.reiniciar(portador, self.tiempo_bomba)
        # si al darle la bomba ya está tocando a alguien, se gira hacia el otro lado
        # (si no, se la pasaría nada más empezar)
        if self.bomba.contactos(vivos, self.mapa):
            otro = min((p for p in vivos if p is not portador), key=lambda p: p.pos.distance_to(portador.pos))
            giro = direccion_wasd(portador.pos - otro.pos, Vector(), False)
            if giro.length_squared() > 0:
                portador.mira = giro
        for b in self.bots:
            b.reiniciar_ia()
        self.continuacion = True
        self.estado = "preparando"
        self.t_estado = TIEMPO_PREPARACION

    # -------------------------------------------------------------- ayudas
    def vivos(self):
        return [p for p in self.personajes if p.vivo]

    def rivales_de(self, p):
        """Rivales vivos de p."""
        return [q for q in self.personajes if q.vivo and q.equipo != p.equipo]

    def contar_vivos(self, equipo):
        return sum(1 for p in self.personajes if p.vivo and p.equipo == equipo)

    def campo_de(self, p):
        """Distancias 'rodeando paredes' desde un personaje (caché por frame)."""
        c = self._campos.get(id(p))
        if c is None:
            c = self.nav.campo(p.pos)
            self._campos[id(p)] = c
        return c

    def campo_amenaza(self, h):
        """Lo lejos que está de cada sitio el rival que lleva la bomba. Si tiene el
        teletransporte o el bumerán y lo puede usar antes de que explote, cuenta con que
        cruza paredes (una pared no protege de eso)."""
        campo = self.campo_de(h)
        T = self.bomba.tiempo
        if T > UMBRAL_AMENAZA:
            return campo
        alcance = 0.0
        if "tele" in h.habilidades and h.cds.get("tele", 0.0) < T:
            alcance = TELE_DIST
        if "bumeran" in h.habilidades and h.cds.get("bumeran", 0.0) < T and not self.bomba.vuelo:
            alcance = max(alcance, BUMERAN_ALCANCE)
        return CampoConTele(campo, alcance) if alcance else campo

    # ------------------------------------------------------------ bucle
    def ejecutar(self):
        self._ultimo = time.perf_counter()
        self._siguiente = self._ultimo
        self.bucle()
        self.root.mainloop()

    def bucle(self):
        """Un frame del juego. Se vuelve a programar a sí mismo con root.after()."""
        if not self.vivo:
            return
        ahora = time.perf_counter()
        dt = min(ahora - self._ultimo, 0.05)     # tiempo real desde el frame anterior
        self._ultimo = ahora
        if self.con is not None:
            self.procesar_red()                 # lo que llega del otro ordenador
        if not self.vivo:
            return
        self.actualizar(dt)
        if self.online and self.estado != "menu":
            self.despues_de_actualizar_online()
        self.dibujar()
        # programar el siguiente frame para mantener ~60 FPS
        self._siguiente += 1.0 / FPS
        espera = self._siguiente - time.perf_counter()
        if espera < 0:
            self._siguiente = time.perf_counter()   # vamos tarde: no acumular retraso
            espera = 0
        self.root.after(max(1, int(espera * 1000)), self.bucle)

    def salir(self):
        """Cerrar la ventana (o Esc en el menú principal). Online, en plena partida, es abandonar."""
        if self.con is not None:
            if self.partida_online_en_marcha():
                self.con.enviar("abandono")
                self.contar_online(False, abandono=True)
            self.con.cerrar()
            self.con = None
        guardar_progreso(self.progreso)
        self.vivo = False
        self.root.destroy()

    def actualizar(self, dt):
        if self.estado == "pausa":
            return                      # en pausa no se mueve nada (ni la bomba, ni los misiles)
        self.t_anim += dt
        if self.estado == "menu":
            return                      # en la pantalla de inicio no se juega
        if self.online == "invitado":
            self.actualizar_invitado(dt)    # el invitado no calcula nada: dibuja lo que le llega
            return
        self._campos = {}
        self.nav.nuevo_frame()
        self.actualizar_efectos(dt)

        if self.estado == "preparando":
            self.t_estado -= dt
            if self.t_estado <= 0:
                self.estado = "jugando"

        elif self.estado == "jugando":
            vivos = self.vivos()
            for p in vivos:
                p.decidir(self, dt)
            for p in vivos:
                p.actualizar_habilidad(self, dt)    # el dash y la congelación mandan sobre la dirección
            self.actualizar_misiles(dt)
            self.actualizar_trampas(dt)
            self.actualizar_muros(dt)
            self.mover(dt)
            self.actualizar_bumeran(dt)
            pase = self.bomba.comprobar_pase(vivos, self.mapa)
            if pase:
                anterior, receptor = pase
                for b in self.bots:
                    b.al_pasar_bomba(anterior, receptor)
            if self.bomba.actualizar(dt):
                self.explotar()

        elif self.estado == "explosion":
            self.t_estado -= dt
            if self.t_estado <= 0:
                if not self.fin_de_ronda:
                    self.continuar_ronda()
                elif self.ganador:
                    self.estado = "fin"
                    self.t_fin = 0.0
                else:
                    self.nueva_ronda()

        elif self.estado == "fin" and self.combate is not None and not self.online:
            # historia, torneo o jefes: un momento para ver el resultado y se sigue
            self.t_fin += dt
            if self.t_fin > 2.5:
                combate, self.combate = self.combate, None
                combate["al_terminar"](self.ganador == AZUL)

    def mover(self, dt):
        """Mueve a los vivos con colisiones contra paredes y entre ellos.
        (los eliminados no chocan: son sólo una marca en el suelo)"""
        pasos = 2
        h = dt / pasos
        vivos = self.vivos()
        for _ in range(pasos):
            for p in vivos:
                if p.dir_mov.length_squared() > 0:
                    p.pos = p.pos + p.dir_mov * (p.velocidad(self.bomba) * h)
                self.mapa.resolver_colision(p.pos, RADIO, not p.en_el_aire, p.equipo)
            # los personajes no se atraviesan: se empujan a partes iguales
            # (el que salta pasa por encima de los demás)
            n = len(vivos)
            for i in range(n):
                for k in range(i + 1, n):
                    a, b = vivos[i], vivos[k]
                    if a.en_el_aire or b.en_el_aire:
                        continue
                    d = b.pos - a.pos
                    dist = d.length()
                    if dist < 2 * RADIO:
                        normal = d / dist if dist > 1e-6 else Vector(1, 0)
                        solape = 2 * RADIO - dist
                        a.pos = a.pos - normal * (solape / 2)
                        b.pos = b.pos + normal * (solape / 2)
            for p in vivos:
                self.mapa.resolver_colision(p.pos, RADIO, not p.en_el_aire, p.equipo)

    # ------------------------------------------------------------ misiles
    def lanzar_misil(self, p, tipo="misil"):
        """p lanza un misil hacia delante (hacia donde mira). tipo "misil" congela;
        tipo "confusion" (morado) pone los controles al revés."""
        m = self.nuevo_misil(tipo)
        m.update({"pos": p.pos + p.mira * (RADIO + 0.6), "dir": Vector(p.mira), "dueno": p, "recorrido": 0.0})
        self.misiles.append(m)

    def nuevo_misil(self, tipo):
        """Las figuras de un misil (naranja) o de un disparo de confusión (morado)."""
        cv = self.canvas
        estela, relleno, borde = (("#ffb347", "#e0502a", "#7a2410") if tipo == "misil"
                                  else ("#d0a6f7", "#9b5de5", "#4a1d7a"))
        return {"tipo": tipo, "pos": Vector(), "dir": Vector(1, 0),
                "id_estela": cv.create_line(0, 0, 0, 0, fill=estela, width=4, tags="misil"),
                "id": cv.create_oval(0, 0, 0, 0, fill=relleno, outline=borde, width=2, tags="misil")}

    def actualizar_misiles(self, dt):
        """Los misiles avanzan; si tocan a un rival lo congelan 0,5 s; las paredes los paran."""
        quedan = []
        for m in self.misiles:
            vivo = True
            avance = MISIL_VEL * dt
            pasos = max(1, int(avance / 0.4) + 1)
            for _ in range(pasos):
                m["pos"] = m["pos"] + m["dir"] * (avance / pasos)
                m["recorrido"] += avance / pasos
                q = m["pos"]
                if (abs(q.x) > self.mapa.media or abs(q.y) > self.mapa.media or m["recorrido"] > MISIL_ALCANCE
                        or any(x0 <= q.x <= x1 and z0 <= q.y <= z1
                               for (x0, x1, z0, z1) in self.mapa.miniparedes)):
                    vivo = False
                    break
                tocado = next((r for r in self.rivales_de(m["dueno"])
                               if not r.en_el_aire and r.pos.distance_to(q) < RADIO + 0.35), None)
                if tocado is not None:
                    if tocado.escudo_t > 0:             # el escudo para el misil
                        pass
                    elif m["tipo"] == "confusion":
                        tocado.confuso_t = CONFUSION_DURA
                    else:
                        tocado.congelado_t = max(tocado.congelado_t, MISIL_CONGELA)
                        tocado.dash_t = 0.0
                    vivo = False
                    break
            if vivo:
                quedan.append(m)
            else:
                self.canvas.delete(m["id"])
                self.canvas.delete(m["id_estela"])
        self.misiles = quedan

    def borrar_misiles(self):
        """Quita misiles, trampas y rayos de imán (al empezar o seguir una ronda)."""
        self.canvas.delete("misil")
        self.canvas.delete("trampa")
        self.canvas.delete("rayo")
        self.canvas.delete("muro")
        self.canvas.delete("destello")
        self.misiles = []
        self.trampas = []
        self.rayos = []
        self.muros = []
        self.destellos = []
        self.mapa.temporales = []
        self.mapa.bloquean = {}

    # ------------------------------------------------------------ imán y trampas
    def usar_iman(self, p):
        """p atrae hacia él a un rival a tiro (el que persigue, si es un bot, o el más cercano).
        Devuelve False si no hay nadie a tiro (y así no se gasta)."""
        a_tiro = [r for r in self.rivales_de(p)
                  if not r.protegido and p.pos.distance_to(r.pos) < IMAN_ALCANCE
                  and self.mapa.linea_libre(p.pos, r.pos, 0.0)]
        if not a_tiro:
            return False
        preferido = getattr(p, "objetivo_bomba", None)
        r = preferido if preferido in a_tiro else min(a_tiro, key=lambda q: p.pos.distance_to(q.pos))
        dist = p.pos.distance_to(r.pos)
        r.empuje_dir = normalizar(p.pos - r.pos, Vector(1, 0))
        r.empuje_t = max(0.05, (dist - 2.6) / VEL_EMPUJE)       # le deja a unos 2,6 de mí
        r.dash_t = 0.0
        self.rayos.append({"de": p, "a": r, "t": max(0.2, r.empuje_t),
                           "id": self.canvas.create_line(0, 0, 0, 0, fill="#a35cf0", width=4,
                                                         dash=(6, 4), tags="rayo")})
        return True

    def poner_trampa(self, p):
        """p deja una trampa donde está (sólo una por persona: la nueva quita la vieja)."""
        for t in [t for t in self.trampas if t["dueno"] is p]:
            self.canvas.delete(t["id"])
            self.canvas.delete(t["id2"])
            self.trampas.remove(t)
        id1, id2 = self.nueva_trampa_dibujo()
        self.trampas.append({"pos": Vector(p.pos), "dueno": p, "t": TRAMPA_DURA, "id": id1, "id2": id2})

    def nueva_trampa_dibujo(self):
        cv = self.canvas
        id1 = cv.create_oval(0, 0, 0, 0, fill="#bfefff", outline="#2f9fd1", width=2, tags="trampa")
        id2 = cv.create_oval(0, 0, 0, 0, fill="#2f9fd1", outline="", tags="trampa")
        if self.id_suelo is not None:                   # en el suelo: debajo de los personajes
            cv.tag_raise("trampa", self.id_suelo)
        return id1, id2

    def actualizar_trampas(self, dt):
        """Las trampas se activan a los 0,4 s; el primer rival que pisa una se queda congelado 1 s
        (el escudo lo protege). Los rayos de imán se apagan solos."""
        quedan = []
        for t in self.trampas:
            t["t"] -= dt
            pisada = None
            if TRAMPA_DURA - t["t"] > 0.4:
                pisada = next((r for r in self.rivales_de(t["dueno"])
                               if not r.en_el_aire and r.pos.distance_to(t["pos"]) < RADIO + 0.6), None)
            if pisada is not None and pisada.escudo_t <= 0:
                pisada.congelado_t = max(pisada.congelado_t, TRAMPA_CONGELA)
                pisada.dash_t = 0.0
            if pisada is not None or t["t"] <= 0:
                self.canvas.delete(t["id"])
                self.canvas.delete(t["id2"])
            else:
                quedan.append(t)
        self.trampas = quedan
        for r in self.rayos:
            r["t"] -= dt
            if r["t"] <= 0:
                self.canvas.delete(r["id"])
        self.rayos = [r for r in self.rayos if r["t"] > 0]

    def dibujar_trampas(self, cv):
        for t in self.trampas:
            x, y = a_pantalla(t["pos"])
            armada = TRAMPA_DURA - t["t"] > 0.4
            latido = 1 + 0.12 * math.sin(self.t_anim * 8) if armada else 0.7
            coords_circulo(cv, t["id"], (x, y), 0.85 * ESCALA * latido)
            coords_circulo(cv, t["id2"], (x, y), 0.3 * ESCALA)
        for r in self.rayos:
            cv.coords(r["id"], *a_pantalla(r["de"].pos), *a_pantalla(r["a"].pos))

    # ------------------------------------------------------------ muro
    def poner_muro(self, p):
        """Pared delante de p durante 1 s. Mirando recto: una pared atravesada de 7 de largo.
        Mirando en diagonal: una esquina (dos paredes en L) que le tapa por delante."""
        sx = (p.mira.x > 0.3) - (p.mira.x < -0.3)
        sz = (p.mira.y > 0.3) - (p.mira.y < -0.3)
        m = 0.5                                     # medio grosor
        if sx and sz:                               # diagonal: esquina en L
            cx, cz = p.pos.x + sx * 2.8, p.pos.y + sz * 2.8
            rects = [(min(cx - sx * 4.5, cx + sx * m), max(cx - sx * 4.5, cx + sx * m), cz - m, cz + m),
                     (cx - m, cx + m, min(cz - sz * 4.5, cz + sz * m), max(cz - sz * 4.5, cz + sz * m))]
        elif sx:                                    # mirando a izquierda o derecha
            cx = p.pos.x + sx * MURO_DIST
            rects = [(cx - m, cx + m, p.pos.y - MURO_LARGO / 2, p.pos.y + MURO_LARGO / 2)]
        else:                                       # mirando arriba o abajo
            cz = p.pos.y + (sz or 1) * MURO_DIST
            rects = [(p.pos.x - MURO_LARGO / 2, p.pos.x + MURO_LARGO / 2, cz - m, cz + m)]
        lim = self.mapa.media
        rects = [(max(-lim, x0), min(lim, x1), max(-lim, z0), min(lim, z1)) for (x0, x1, z0, z1) in rects]
        rects = [r for r in rects if r[1] - r[0] > 0.2 and r[3] - r[2] > 0.2]

        def pisa_a_alguien(r):
            x0, x1, z0, z1 = r
            return any((q.pos.x - min(max(q.pos.x, x0), x1)) ** 2 + (q.pos.y - min(max(q.pos.y, z0), z1)) ** 2
                       < (RADIO + 0.1) ** 2 for q in self.rivales_de(p) if not q.en_el_aire)
        rects = [r for r in rects if not pisa_a_alguien(r)]      # no aparece encima de un enemigo
        if not rects:
            return False                            # no cabe: no se gasta
        ids = self.dibujar_muro(rects, p.equipo)
        self.muros.append({"rects": rects, "t": MURO_DURA, "ids": ids, "equipo": p.equipo})
        self.actualizar_temporales()
        return True

    def dibujar_muro(self, rects, equipo):
        cv = self.canvas
        borde = COL_AZUL if equipo == AZUL else COL_ROJO        # el borde, del color del equipo
        ids = [cv.create_rectangle(*Mapa._rect_pantalla(*r), fill="#c8a165", outline=borde, width=3,
                                   tags="muro") for r in rects]
        if self.id_suelo is not None:
            cv.tag_raise("muro", self.id_suelo)     # en el suelo, por debajo de los personajes
        return ids

    def actualizar_temporales(self):
        """Pasa al mapa los muros en pie: todos (temporales) y los que frenan a cada equipo."""
        self.mapa.temporales = [r for mu in self.muros for r in mu["rects"]]
        self.mapa.bloquean = {e: [r for mu in self.muros if mu["equipo"] != e for r in mu["rects"]]
                              for e in (AZUL, ROJO)}

    def actualizar_muros(self, dt):
        quedan = []
        for mu in self.muros:
            mu["t"] -= dt
            if mu["t"] > 0:
                quedan.append(mu)
            else:
                for item in mu["ids"]:
                    self.canvas.delete(item)
        if len(quedan) != len(self.muros):
            self.muros = quedan
            self.actualizar_temporales()
        self.actualizar_destellos(dt)

    def actualizar_destellos(self, dt):
        for d in self.destellos:
            d["t"] += dt
        for d in [d for d in self.destellos if d["t"] >= d["dur"]]:
            self.canvas.delete(d["id"])
        self.destellos = [d for d in self.destellos if d["t"] < d["dur"]]

    # ------------------------------------------------------------ bumerán
    def lanzar_bumeran(self, p):
        """p lanza su bomba hacia delante. Sin la bomba (o si ya está volando) no se gasta."""
        b = self.bomba
        if b.portador is not p or b.vuelo or p.en_el_aire:
            return False
        b.vuelo = {"pos": p.punta(), "dir": Vector(p.mira), "fase": "ida", "recorrido": 0.0}
        return True

    def actualizar_bumeran(self, dt):
        """La bomba lanzada va recta hasta 13 unidades (o hasta un muro o el borde) y vuelve
        a la mano del que la lanzó. Si por el camino toca a alguien, se la queda (ver
        Bomba.comprobar_pase). Las paredes (y los muros) las atraviesa, como siempre."""
        v = self.bomba.vuelo
        if v is None:
            return
        lim = self.mapa.media - RADIO_BOMBA
        if v["fase"] == "ida":
            paso = BUMERAN_VEL * dt
            v["pos"] = v["pos"] + v["dir"] * paso
            v["recorrido"] += paso
            q = v["pos"]
            if v["recorrido"] >= BUMERAN_ALCANCE or abs(q.x) > lim or abs(q.y) > lim:
                v["pos"] = Vector(max(-lim, min(lim, q.x)), max(-lim, min(lim, q.y)))
                v["fase"] = "vuelta"
        else:
            mano = self.bomba.portador.punta()
            hacia = mano - v["pos"]
            d = hacia.length()
            paso = BUMERAN_VEL * 1.2 * dt
            if d <= max(paso, 0.8):
                self.bomba.vuelo = None             # vuelve a la mano
            else:
                v["pos"] = v["pos"] + hacia * (paso / d)

    # ------------------------------------------------------------ teletransporte y cámara lenta
    def destino_tele(self, p, direccion=None):
        """Dónde aparecería p con el teletransporte: 9 unidades hacia donde mira (o hacia
        'direccion'); si ahí hay una pared, un poco antes. None si no hay sitio a más de 3."""
        u = p.mira if direccion is None else direccion
        dist = TELE_DIST
        while dist >= 3.0:
            q = p.pos + u * dist
            if self.mapa.punto_valido(q, RADIO + 0.15):
                return q
            dist -= 0.5
        return None

    def teletransportar(self, p):
        destino = self.destino_tele(p)
        if destino is None:
            return False
        self.destello(p.pos, "#9b5de5", 0.6, 2.4)
        p.pos = destino
        p.dash_t = 0.0
        p.estela = []
        self.destello(destino, "#9b5de5", 2.4, 0.6)
        return True

    def camara_lenta(self, p):
        """Todos los rivales de p van a cámara lenta durante 2 segundos."""
        for r in self.rivales_de(p):
            r.lento_t = LENTO_DURA
        self.destello(p.pos, "#8d99ae", 1.5, 16.0, dur=0.5)

    def destello(self, centro, color, r0, r1, dur=0.3):
        """Anillo que se abre (o se cierra) de r0 a r1 unidades en 'dur' segundos."""
        if self.online == "anfitrion":
            self.eventos.append(["d", r2(centro.x), r2(centro.y), color, r0, r1, dur])
        item = self.canvas.create_oval(0, 0, 0, 0, outline=color, width=3, tags="destello")
        self.destellos.append({"pos": Vector(centro), "color": color, "r0": r0, "r1": r1,
                               "t": 0.0, "dur": dur, "id": item})

    def dibujar_destellos(self, cv):
        for d in self.destellos:
            f = min(1.0, d["t"] / d["dur"])
            coords_circulo(cv, d["id"], a_pantalla(d["pos"]), (d["r0"] + (d["r1"] - d["r0"]) * f) * ESCALA)
            cv.itemconfigure(d["id"], width=max(1, int(4 * (1 - f)) + 1))
        for mu in self.muros:                       # el muro parpadea justo antes de desaparecer
            visible = mu["t"] > 0.25 or int(mu["t"] * 24) % 2 == 0
            for item in mu["ids"]:
                cv.itemconfigure(item, state="normal" if visible else "hidden")

    def dibujar_misiles(self, cv):
        for m in self.misiles:
            x, y = a_pantalla(m["pos"])
            cola = a_pantalla(m["pos"] - m["dir"] * 1.6)
            cv.coords(m["id_estela"], *cola, x, y)
            coords_circulo(cv, m["id"], (x, y), 0.45 * ESCALA)

    # ------------------------------------------------------------ efectos
    def crear_explosion(self, centro):
        """Crea las partículas y la onda. Cada una tiene su óvalo en el Canvas,
        que se crea aquí una vez y luego sólo se mueve."""
        cv = self.canvas
        if self.online == "anfitrion":
            self.eventos.append(["x", r2(centro.x), r2(centro.y)])
        cv.delete("fx")
        self.particulas = []
        colores = ["#ffd246", "#ff9628", "#f05023", "#5a5855"]
        for _ in range(70):
            ang = random.uniform(0, math.tau)
            vel = random.uniform(4, 24)
            vida = random.uniform(0.4, 1.1)
            color = random.choice(colores)
            self.particulas.append({
                "pos": Vector(centro),
                "vel": Vector(math.cos(ang), math.sin(ang)) * vel,
                "vida": vida, "vida_max": vida,
                "radio": random.uniform(0.35, 0.9),
                "id": cv.create_oval(0, 0, 0, 0, fill=color, outline="", tags="fx"),
            })
        self.onda = [Vector(centro), 0.0, cv.create_oval(0, 0, 0, 0, outline="#ffaa3c", tags="fx")]
        cv.tag_lower("fx", "hud")       # que no tapen el marcador

    def actualizar_efectos(self, dt):
        vivas = []
        for p in self.particulas:
            p["pos"] = p["pos"] + p["vel"] * dt
            p["vel"] = p["vel"] * max(0.0, 1 - 3 * dt)
            p["vida"] -= dt
            if p["vida"] > 0:
                vivas.append(p)
            else:
                self.canvas.delete(p["id"])     # la partícula se apaga
        self.particulas = vivas
        if self.onda is not None:
            self.onda[1] += dt
            if self.onda[1] > 0.6:
                self.canvas.delete(self.onda[2])
                self.onda = None

    # ------------------------------------------------------------- dibujo
    def crear_dibujo(self):
        """Crea todas las figuras del Canvas una sola vez (el orden decide quién va encima)."""
        cv = self.canvas
        self.id_suelo = self.mapa.dibujar(cv)
        for p in self.personajes:
            p.crear_marca(cv)
        for p in self.personajes:
            p.crear_sombra(cv)
        for p in self.personajes:
            p.crear_cuerpo(cv)
        for p in self.personajes:
            p.crear_nombre(cv)
        self.bomba.crear_dibujo(cv)
        # marcador (HUD)
        cv.create_rectangle(0, 0, ANCHO, ALTO_HUD, fill="#fafafc", outline="", tags="hud")
        cv.create_line(0, ALTO_HUD - 1, ANCHO, ALTO_HUD - 1, fill="#c8ccd4", width=2, tags="hud")
        self.id_puntos_azul = cv.create_text(18, 4, anchor="nw", fill=COL_AZUL,
                                             font=(FUENTE, -28, "bold"), tags="hud")
        self.id_puntos_rojo = cv.create_text(ANCHO - 18, 4, anchor="ne", fill=COL_ROJO,
                                             font=(FUENTE, -28, "bold"), tags="hud")
        cv.create_rectangle(CENTRO_X - 55, 4, CENTRO_X + 55, 42, fill=COL_CAJA_OSCURA, outline="", tags="hud")
        self.id_tiempo = cv.create_text(CENTRO_X, 23, font=(FUENTE, -30, "bold"), tags="hud")
        if self.modo == "combate":
            poder = self.combate.get("poder_jugador") or self.mapa.habilidad
            if self.combate.get("formato") == "amigo":
                controles = "J1: WASD + E  ·  J2: flechas + P" if poder else "J1: WASD  ·  J2: flechas"
            else:
                controles = "Tú: WASD o flechas" + (
                    f"  ·  {NOMBRE_HABILIDAD.get(poder, 'poder')}: E o P" if poder else "")
        elif self.online:
            controles = ""                      # (se pone más abajo)
        else:
            controles = next(m[3] for m in self.MODOS if m[0] == self.modo)
        if self.mapa.habilidad and self.modo != "combate":
            nombre = "poder" if self.mapa.habilidad == "ruleta" else NOMBRE_HABILIDAD[self.mapa.habilidad]
            controles = {"2v2": "J1: WASD + E  ·  J2: flechas + P",
                         "1v1": "J1: WASD + E  ·  J2: flechas + P"}.get(
                self.modo, f"J1: WASD o flechas  ·  {nombre}: E o P")
        if self.mapa.doble and not (self.combate and self.combate.get("poder_jugador")):
            dos_personas = self.modo in ("2v2", "1v1") or (self.combate and self.combate.get("formato") == "amigo")
            controles = ("J1: WASD + E/Q  ·  J2: flechas + P/Ñ" if dos_personas
                         else "Tú: WASD o flechas  ·  poderes: E y Q")
        ayuda = "M: pausa  ·  R: reiniciar  ·  Esc: menú"
        if self.online:
            poder = (self.combate or {}).get("poder_jugador") or self.mapa.habilidad
            doble = self.mapa.doble and not (self.combate or {}).get("poder_jugador")
            controles = "Tú: WASD o flechas" + ("  ·  E y Q" if doble else "  ·  poder: E" if poder else "")
            ayuda = "Online  ·  Esc: salir (abandonar)"
        cv.create_text(18, 44, anchor="nw", text=controles, fill=COL_TEXTO_SUAVE,
                       font=(FUENTE, -13), tags="hud")
        cv.create_text(ANCHO - 18, 44, anchor="ne", text=ayuda,
                       fill=COL_TEXTO_SUAVE, font=(FUENTE, -13), tags="hud")
        self.id_ronda = cv.create_text(CENTRO_X, 46, anchor="n", fill=COL_TEXTO_SUAVE,
                                       font=(FUENTE, -13), tags="hud")
        # barra de mensajes, debajo de la arena
        y0 = ALTO - ALTO_MENSAJES
        cv.create_rectangle(0, y0, ANCHO, ALTO, fill="#fafafc", outline="", tags="hud")
        cv.create_line(0, y0 + 1, ANCHO, y0 + 1, fill="#c8ccd4", width=2, tags="hud")
        # un puntito por jugador al lado de los puntos: de color si sigue vivo
        self.id_puntitos = {}
        for p in self.personajes:
            self.id_puntitos[p] = cv.create_oval(0, 0, 0, 0, outline="", tags="hud")

    def dibujar(self):
        cv = self.canvas
        if self.estado == "menu":
            self.animar_menu()
            return
        for p in self.personajes:
            p.actualizar_dibujo(cv)
        estado = self.estado_previo if self.estado == "pausa" else self.estado
        self.bomba.actualizar_dibujo(cv, estado in ("preparando", "jugando"), self.t_anim)
        self.dibujar_misiles(cv)
        self.dibujar_trampas(cv)
        self.dibujar_destellos(cv)
        self.dibujar_efectos(cv)
        self.dibujar_hud(cv)
        self.dibujar_mensajes(cv)

    def dibujar_efectos(self, cv):
        if self.onda is not None:
            c, t, item = self.onda
            radio = (2 + 12 * t / 0.6) * ESCALA
            coords_circulo(cv, item, a_pantalla(c), radio)
            cv.itemconfigure(item, width=max(1, int(8 * (1 - t / 0.6))))
        for p in self.particulas:
            r = max(1.0, p["radio"] * ESCALA * (p["vida"] / p["vida_max"]))
            coords_circulo(cv, p["id"], a_pantalla(p["pos"]), r)

    def dibujar_hud(self, cv):
        cv.itemconfigure(self.id_puntos_azul, text=f"{self.nombres[AZUL]}  {self.puntos[AZUL]}")
        cv.itemconfigure(self.id_puntos_rojo, text=f"{self.puntos[ROJO]}  {self.nombres[ROJO]}")
        t = self.bomba.tiempo
        cv.itemconfigure(self.id_tiempo, text=formato_tiempo(t), fill=color_tiempo(t))
        meta = f"a {self.meta[0]}" + (f" (+{self.meta[1]})" if self.meta[1] > 1 else "")
        cv.itemconfigure(self.id_ronda, text=f"Ronda {self.ronda}  ·  {self.mapa.nombre}  ·  {meta}")
        # puntitos de jugadores vivos: a la derecha de "AZUL n" y a la izquierda de "n ROJO"
        _, _, x_azul, _ = cv.bbox(self.id_puntos_azul)
        x_rojo, _, _, _ = cv.bbox(self.id_puntos_rojo)
        i_azul = i_rojo = 0
        for p in self.personajes:
            if p.equipo == AZUL:
                x = x_azul + 14 + 16 * i_azul
                i_azul += 1
            else:
                x = x_rojo - 14 - 16 * i_rojo
                i_rojo += 1
            item = self.id_puntitos[p]
            coords_circulo(cv, item, (x, 22), 6)
            cv.itemconfigure(item, fill=p.color if p.vivo else "#d4d4da")

    def dibujar_mensajes(self, cv):
        """Mensaje (ronda, explosión, ganador, pausa) en la barra de ABAJO, fuera de la arena,
        para que no tape el juego. Es una línea: un título en negrita y un detalle.
        Sólo se rehace cuando cambia."""
        if self.online and self.estado != "menu" and self.mensaje_online():
            partes = self.mensaje_online()
        elif self.estado == "pausa":
            partes = [("Pausa", COL_TEXTO), ("M o Esc: continuar  ·  1 Continuar · 2 Reiniciar · 3 Menú",
                                             COL_TEXTO_SUAVE)]
        elif self.estado == "preparando":
            col = COL_AZUL if self.bomba.portador.equipo == AZUL else COL_ROJO
            if self.continuacion:
                partes = [("¡Sigue la ronda!", COL_TEXTO),
                          (f"Azul {self.contar_vivos(AZUL)} contra {self.contar_vivos(ROJO)} Rojo"
                           f"  ·  bomba: {self.bomba.portador.nombre}", col)]
            else:
                detalle = f"Empieza con la bomba: {self.bomba.portador.nombre}"
                if self.hab_ronda2:
                    detalle += (f"  ·  poderes: {NOMBRE_HABILIDAD[self.hab_ronda]} (E/P)"
                                f" + {NOMBRE_HABILIDAD[self.hab_ronda2]} (Q/Ñ)")
                elif self.mapa.habilidad == "ruleta" and self.hab_ronda:
                    detalle += f"  ·  poder: {NOMBRE_HABILIDAD[self.hab_ronda]}"
                partes = [(f"Ronda {self.ronda}", COL_TEXTO), (detalle, col)]
        elif self.estado == "explosion":
            if self.fin_de_ronda:
                g = self.ultimo_ganador_ronda
                col = COL_AZUL if g == AZUL else COL_ROJO
                txt = f"{self.ultimo_perdedor.nombre} ha explotado  ·  punto para {self.nombre_equipo(g)}"
            else:
                col = COL_TEXTO
                txt = f"{self.ultimo_perdedor.nombre} ha explotado  ·  ¡la ronda sigue!"
            partes = [("¡BOOM!", COL_ROJO_TIEMPO), (txt, col)]
        elif self.estado == "fin":
            col = COL_AZUL if self.ganador == AZUL else COL_ROJO
            if self.modo == "1v1":
                titulo = f"¡Gana {self.nombre_equipo(self.ganador)}!"
            else:
                titulo = f"¡Gana el equipo {self.ganador.upper()}!"
            partes = [(titulo, col),
                      (f"Azul {self.puntos[AZUL]} - {self.puntos[ROJO]} Rojo  ·  "
                       f"R: otra vez  ·  Esc: menú", COL_TEXTO_SUAVE)]
        else:
            partes = []

        clave = (self.estado, tuple(p[0] for p in partes))
        if clave == self._clave_mensaje:
            return
        self._clave_mensaje = clave
        cv.delete("msg")
        if not partes:
            return
        # título en negrita + detalle, uno al lado del otro y centrados en la barra
        y = ALTO - ALTO_MENSAJES / 2
        (titulo, col_t), (detalle, col_d) = partes
        id_t = cv.create_text(0, y, text=titulo, fill=col_t, anchor="w",
                              font=(FUENTE, -22, "bold"), tags="msg")
        id_d = cv.create_text(0, y, text=detalle, fill=col_d, anchor="w",
                              font=(FUENTE, -16), tags="msg")
        ancho_t = cv.bbox(id_t)[2] - cv.bbox(id_t)[0]
        ancho_d = cv.bbox(id_d)[2] - cv.bbox(id_d)[0]
        x = CENTRO_X - (ancho_t + 16 + ancho_d) / 2
        cv.coords(id_t, x, y)
        cv.coords(id_d, x + ancho_t + 16, y)

    def nombre_equipo(self, equipo):
        """'J1'/'J2' en el 1 contra 1 entre personas; el nombre del combate en historia, torneo
        y jefes; 'AZUL'/'ROJO' en los demás modos."""
        if self.modo == "combate" or self.online:
            return self.nombres[equipo]
        if self.modo == "1v1":
            return "J1" if equipo == AZUL else "J2"
        return equipo.upper()

    # ------------------------------------------------------ pantalla de inicio
    # ------------------------------------------------------------ escenas (diálogos)
    def mostrar_escena(self, titulo, lineas, al_acabar):
        """Diálogo: una frase cada vez, con el retrato de quien habla. lineas = [(hablante, texto)]."""
        self._limpiar_para_menu("escena")
        self.escena = {"titulo": titulo, "lineas": lineas, "i": 0, "al_acabar": al_acabar}
        self.panel = self.crear_fondo_menu()
        self.dibujar_escena()

    def avanzar_escena(self, saltar=False):
        e = self.escena
        e["i"] = len(e["lineas"]) if saltar else e["i"] + 1
        if e["i"] >= len(e["lineas"]):
            e["al_acabar"]()
        else:
            self.dibujar_escena()

    def dibujar_escena(self):
        cv = self.canvas
        cv.delete("escena")
        px0, py0, px1, py1 = self.panel
        e = self.escena
        quien, texto = e["lineas"][e["i"]]
        nombre, color, corona = HABLANTES[quien]
        if quien == "tu":
            color = self.color_tu                   # tú, con tu color
        cv.create_text(CENTRO_X, 146, text=e["titulo"], fill=COL_TEXTO, font=(FUENTE, -28, "bold"),
                       width=px1 - px0 - 60, justify="center", tags="escena")
        cv.create_text(CENTRO_X, 190, text=f"{e['i'] + 1} / {len(e['lineas'])}", fill=COL_TEXTO_SUAVE,
                       font=(FUENTE, -14), tags="escena")
        self.dibujar_retrato(CENTRO_X, 320, 62, color, corona, "escena", reloj=(quien == "narrador"))
        cv.create_text(CENTRO_X, 422, text=nombre, fill=color if quien != "narrador" else COL_TEXTO,
                       font=(FUENTE, -26, "bold"), tags="escena")
        rect_redondeado(cv, px0 + 40, 462, px1 - 40, 712, 18, fill="#f6f7fa", outline="#d0d3da", width=2,
                        tags="escena")
        cv.create_text(CENTRO_X, 587, text=texto, fill=COL_TEXTO, font=(FUENTE, -22),
                       width=px1 - px0 - 130, justify="center", tags="escena")
        cv.create_text(CENTRO_X, py1 - 30, fill=COL_TEXTO_SUAVE, font=(FUENTE, -13), tags="escena",
                       text="Enter, espacio o clic: seguir   ·   Esc: saltar")

    def dibujar_retrato(self, cx, cy, r, color, corona, tags, reloj=False):
        """Cara de un personaje (o un reloj para el narrador), con corona si es un jefe."""
        cv = self.canvas
        if reloj:
            cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#fdfcf7", outline=COL_PARED, width=4, tags=tags)
            for k in range(12):
                a = k * math.tau / 12
                cv.create_line(cx + math.cos(a) * r * 0.78, cy + math.sin(a) * r * 0.78,
                               cx + math.cos(a) * r * 0.9, cy + math.sin(a) * r * 0.9,
                               fill=COL_PARED, width=2, tags=tags)
            cv.create_line(cx, cy, cx, cy - r * 0.6, fill=COL_PARED, width=4, tags=tags)
            cv.create_line(cx, cy, cx + r * 0.42, cy + r * 0.1, fill=COL_ROJO, width=3, tags=tags)
            cv.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=COL_PARED, outline="", tags=tags)
            return
        cv.create_oval(cx - r + 3, cy - r + 5, cx + r + 3, cy + r + 5, fill=COL_SOMBRA, outline="", tags=tags)
        cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=color, outline=COL_BORDE, width=3, tags=tags)
        ox, oy = cx + r * 0.42, cy - r * 0.05
        cv.create_oval(ox - r * 0.2, oy - r * 0.2, ox + r * 0.2, oy + r * 0.2, fill=COL_BLANCO, outline="",
                       tags=tags)
        cv.create_oval(ox - r * 0.02, oy - r * 0.1, ox + r * 0.18, oy + r * 0.1, fill=COL_NEGRO, outline="",
                       tags=tags)
        if corona:
            w, h, yb = r * 0.8, r * 0.85, cy - r * 0.78
            cv.create_polygon(cx - w, yb, cx - w, yb - h * 0.55, cx - w * 0.5, yb - h * 0.2, cx, yb - h,
                              cx + w * 0.5, yb - h * 0.2, cx + w, yb - h * 0.55, cx + w, yb,
                              fill="#ffd23f", outline="#8a6d00", width=2, tags=tags)

    def miniatura_retrato(self, quien):
        """Función para dibujar el retrato de 'quien' en la caja de una tarjeta de lista."""
        nombre, color, corona = HABLANTES[quien] if quien in HABLANTES else (quien, "#9aa0ad", False)

        def dibujo(x, y, lado, tags, color=color, corona=corona):
            self.canvas.create_rectangle(x, y, x + lado, y + lado, fill="#f6f7fa", outline="#d0d3da", tags=tags)
            self.dibujar_retrato(x + lado / 2, y + lado * 0.58, lado * 0.3, color, corona, tags)
        return dibujo

    # ------------------------------------------------------------ historia
    def mostrar_historia(self):
        """Los 4 capítulos. Un capítulo se abre al superar el anterior."""
        hechos = self.progreso["historia"]          # episodios superados (contando todos seguidos)
        items = []
        primero = 0                                 # índice del primer episodio de cada capítulo
        for c, cap in enumerate(HISTORIA):
            n = len(cap["episodios"])
            superados = max(0, min(n, hechos - primero))
            bloqueado = hechos < primero
            if superados == n:
                etiqueta = ("SUPERADO", "#a6e3a1")
            elif c == len(HISTORIA) - 1:
                etiqueta = ("FINAL", "#ffd23f")
            else:
                etiqueta = None
            desc = (f"Supera el capítulo {c} para abrirlo" if bloqueado
                    else f"{n} episodios  ·  superados: {superados}/{n}")
            items.append({"nombre": f"Capítulo {c + 1}: {cap['titulo']}", "descripcion": desc,
                          "etiqueta": etiqueta, "bloqueado": bloqueado,
                          "dibujo": self.miniatura_retrato(cap["hablante"]),
                          "accion": lambda c=c: self.mostrar_capitulo(c)})
            primero += n
        self.mostrar_lista("Historia", f"Episodios superados: {min(hechos, len(EPISODIOS))}/{len(EPISODIOS)}"
                           f"  ·  {self.texto_formato()}", items, self.mostrar_menu)
        siguiente = next((c for c, it in enumerate(items) if it["etiqueta"] != ("SUPERADO", "#a6e3a1")
                          and not it["bloqueado"]), 0)
        self.seleccion = siguiente
        self.asegurar_visible(siguiente)
        self.actualizar_menu()

    def mostrar_capitulo(self, c):
        """Los episodios de un capítulo."""
        hechos = self.progreso["historia"]
        items = []
        for n, (cc, e, ep) in enumerate(EPISODIOS):
            if cc != c:
                continue
            es_jefe = ep["rival"]["tipo"] == "jefe"
            etiqueta = ("SUPERADO", "#a6e3a1") if n < hechos else (("JEFE", "#ffd23f") if es_jefe else None)
            items.append({"nombre": f"{e + 1}. {ep['titulo']}", "descripcion": ep["descripcion"],
                          "etiqueta": etiqueta, "bloqueado": n > hechos,
                          "dibujo": self.miniatura_retrato(ep["hablante"]),
                          "accion": lambda n=n: self.jugar_episodio(n)})
        self.mostrar_lista(f"Capítulo {c + 1}: {HISTORIA[c]['titulo']}", self.texto_formato(),
                           items, self.mostrar_historia)
        actual = min(max(0, hechos - self.primer_episodio(c)), len(items) - 1)
        self.seleccion = actual
        self.asegurar_visible(actual)
        self.actualizar_menu()

    @staticmethod
    def primer_episodio(c):
        return sum(len(cap["episodios"]) for cap in HISTORIA[:c])

    def titulo_episodio(self, n):
        c, e, ep = EPISODIOS[n]
        return f"Capítulo {c + 1} · {e + 1}: {ep['titulo']}"

    def jugar_episodio(self, n, con_escena=True):
        c, e, ep = EPISODIOS[n]
        if con_escena:
            lineas = ep["antes"] + self.linea_formato(ep["rival"], HABLANTES[ep["hablante"]][0])
            self.mostrar_escena(self.titulo_episodio(n), lineas,
                                lambda: self.jugar_combate(self.combate_episodio(n)))
        else:
            self.jugar_combate(self.combate_episodio(n))

    def combate_episodio(self, n):
        c, e, ep = EPISODIOS[n]
        rival = ep["rival"]
        nombre = HABLANTES[ep["hablante"]][0]
        if rival["tipo"] == "jefe":
            corto = datos_jefe(rival["clave"]).get("corto", nombre)
        else:
            corto = nombre

        def al_terminar(gano):
            if not gano:
                self.mostrar_resultado("Derrota", f"{self.texto_derrota(nombre, rival)}. ¡Inténtalo otra vez!",
                                       [("Reintentar", lambda: self.jugar_episodio(n, con_escena=False)),
                                        ("Volver al capítulo", lambda: self.mostrar_capitulo(c))])
                return
            if self.progreso["historia"] < n + 1:
                self.progreso["historia"] = n + 1
            if rival["tipo"] == "jefe" and rival["clave"] not in self.progreso["jefes"]:
                self.progreso["jefes"].append(rival["clave"])
            guardar_progreso(self.progreso)
            if n + 1 == len(EPISODIOS):         # el último de todos
                fin = lambda: self.mostrar_resultado("¡Has salvado el Tiempo!", "Historia completada",
                                                     [("Menú", self.mostrar_menu)])
            elif EPISODIOS[n + 1][0] != c:      # se acaba el capítulo
                siguiente = HISTORIA[c + 1]["titulo"]
                fin = lambda: self.mostrar_resultado(
                    f"¡Capítulo {c + 1} superado!", f"Ahora: capítulo {c + 2}, {siguiente}",
                    [("Siguiente capítulo", lambda: self.jugar_episodio(n + 1)),
                     ("Volver a la historia", self.mostrar_historia)])
            else:
                fin = lambda: self.mostrar_resultado(
                    "¡Episodio superado!", f"Has vencido a {nombre}",
                    [("Siguiente episodio", lambda: self.jugar_episodio(n + 1)),
                     ("Volver al capítulo", lambda: self.mostrar_capitulo(c))])
            self.mostrar_escena(self.titulo_episodio(n), ep["despues"], fin)

        return {"mapa": ep["mapa"], "rivales": [rival], "meta": (3, 1),
                "nombres": {AZUL: "TÚ", ROJO: corto.upper()},
                "poder_jugador": ep.get("poder_jugador"), "al_terminar": al_terminar}

    # ------------------------------------------------------------ jefes
    def mostrar_jefes(self):
        vencidos = self.progreso["jefes"]
        items = []
        for j in JEFES:
            nombre_mapa = next(m["nombre"] for m in MAPAS if m["clave"] == j["mapa"])
            items.append({"nombre": j["nombre"], "descripcion": f"{j['descripcion']}  ·  {nombre_mapa}",
                          "etiqueta": ("VENCIDO", "#a6e3a1") if j["clave"] in vencidos else None,
                          "dibujo": self.miniatura_retrato(j["clave"]),
                          "accion": lambda j=j: self.pelear_jefe(j)})
        self.mostrar_lista("Jefes", f"Gana 3 rondas para vencerlos  ·  {self.texto_formato()}",
                           items, self.mostrar_menu)

    def pelear_jefe(self, j, con_escena=True):
        def al_terminar(gano):
            if gano:
                if j["clave"] not in self.progreso["jefes"]:
                    self.progreso["jefes"].append(j["clave"])
                    guardar_progreso(self.progreso)
                self.mostrar_resultado(f"¡Has vencido a {j['nombre']}!",
                                       f"Jefes vencidos: {len(self.progreso['jefes'])}/{len(JEFES)}",
                                       [("Volver a los jefes", self.mostrar_jefes), ("Menú", self.mostrar_menu)])
            else:
                self.mostrar_resultado(self.texto_derrota(j["nombre"], {"tipo": "jefe", "clave": j["clave"]}),
                                       "¡A por la revancha!",
                                       [("Reintentar", lambda: self.pelear_jefe(j, con_escena=False)),
                                        ("Volver a los jefes", self.mostrar_jefes)])

        combate = {"mapa": j["mapa"], "rivales": [{"tipo": "jefe", "clave": j["clave"]}], "meta": (3, 1),
                   "nombres": {AZUL: "TÚ", ROJO: j.get("corto", j["nombre"]).upper()},
                   "poder_jugador": j.get("poder_jugador"), "al_terminar": al_terminar}
        if con_escena:
            lineas = [(j["clave"], j["frase"])] + self.linea_formato({"tipo": "jefe", "clave": j["clave"]},
                                                                      j["nombre"])
            self.mostrar_escena(j["nombre"], lineas, lambda: self.jugar_combate(combate))
        else:
            self.jugar_combate(combate)

    # ------------------------------------------------------------ torneo
    def mostrar_torneos(self):
        """Elegir torneo: la Copa del Reloj o la Copa de los Poderes."""
        items = []
        for clave, t in TORNEOS.items():
            copas = self.progreso[t["copas"]]
            figura = (("?", "#c4c7cf") if clave == "reloj"
                      else (datos_jefe("reina")["nombre"], datos_jefe("reina")["color"], "reina"))
            items.append({"nombre": t["nombre"], "descripcion": t["descripcion"],
                          "etiqueta": (f"{copas} COPA{'S' if copas != 1 else ''}", "#ffd23f") if copas else None,
                          "dibujo": self.dibujo_luchador(figura),
                          "accion": lambda clave=clave: self.empezar_torneo(clave)})
        self.mostrar_lista("Torneos", self.texto_formato(), items, self.mostrar_menu,
                           ayuda="Clic, o teclas 1 · 2   ·   ↑ ↓ y Enter   ·   Esc: volver")

    def nuevo_torneo(self, clave="reloj"):
        """Cuadro del torneo: tú y los demás (2, 4, 8 o 16 en total según las rondas).
        Cada combate, en un mapa al azar, a 3 rondas; los rivales son cada vez más difíciles.
        En la Copa de los Poderes, un jefe (el campeón) va por el otro lado del cuadro y
        siempre gana sus combates: te espera en la final."""
        d = TORNEOS[clave]
        total = 2 ** len(d["rondas"])
        campeon = random.choice(d["campeones"]) if d["campeones"] else None
        rivales = random.sample(d["luchadores"], total - 1 - (1 if campeon else 0))
        if campeon:
            jd = datos_jefe(campeon)
            rivales.append((jd["nombre"], jd["color"], campeon))      # (nombre, color, clave del jefe)
        # en los 2 contra 2 cada luchador hace pareja con otro (que sólo le ayuda)
        parejas = dict(zip([n for n, _ in d["luchadores"]], random.sample(d["ayudantes"], len(d["luchadores"]))))
        claves = [m["clave"] for m in MAPAS if m.get("habilidad") or not d["solo_poderes"]]
        if campeon:                                 # la final, en el mapa del jefe (y no se repite)
            claves.remove(datos_jefe(campeon)["mapa"])
            mapas = random.sample(claves, len(d["rondas"]) - 1) + [datos_jefe(campeon)["mapa"]]
        else:
            mapas = random.sample(claves, len(d["rondas"]))
        yo = {"solo": "Tú", "amigo": "J1 y J2", "bot": "Tú y Compi"}[self.formato]
        self.torneo = {"clave": clave, "rondas": [[(yo, self.color_tu)] + rivales], "mapas": mapas,
                       "formato": self.formato, "parejas": parejas, "campeon": campeon}

    def empezar_torneo(self, clave):
        self.nuevo_torneo(clave)
        d = TORNEOS[clave]
        campeon = datos_jefe(self.torneo["campeon"])["nombre"] if self.torneo["campeon"] else ""
        lineas = [("presentadora", texto.format(campeon=campeon)) for texto in d["intro"]]
        if self.formato != "solo":
            lineas.append(("presentadora", "¡Y hoy es por parejas: cada luchador trae un compañero! 2 contra 2."))
        self.mostrar_escena(d["nombre"], lineas, self.mostrar_torneo)

    def mostrar_torneo(self):
        if getattr(self, "torneo", None) is None:
            self.mostrar_torneos()
            return
        t = self.torneo
        d = TORNEOS[t["clave"]]
        k = len(t["rondas"]) - 1                # ronda que toca
        items = []
        for r, (nombre_ronda, nivel) in enumerate(d["rondas"]):
            mapa = next(m["nombre"] for m in MAPAS if m["clave"] == t["mapas"][r])
            if r < k:
                rival = t["rondas"][r][1][0]
                items.append({"nombre": nombre_ronda, "descripcion": f"Ganaste a {rival}  ·  {mapa}",
                              "etiqueta": ("GANADO", "#a6e3a1"), "dibujo": self.dibujo_luchador(t["rondas"][r][1]),
                              "accion": lambda: None})
            elif r == k:
                rival = t["rondas"][r][1]
                contra = rival[0]
                if t["formato"] != "solo":
                    contra += " y " + self.nombre_secuaz(self.rival_torneo(rival, nivel))
                items.append({"nombre": nombre_ronda, "descripcion": f"Contra {contra} ({NOMBRE_NIVEL[nivel]})  ·  {mapa}",
                              "etiqueta": ("¡AHORA!", COL_AMARILLO), "dibujo": self.dibujo_luchador(rival),
                              "accion": self.jugar_ronda_torneo})
            elif nivel == "jefe":
                jd = datos_jefe(t["campeon"])
                items.append({"nombre": nombre_ronda, "descripcion": f"Te espera {jd['nombre']} (jefe)  ·  {mapa}",
                              "bloqueado": True, "dibujo": self.dibujo_luchador((jd["nombre"], jd["color"], jd["clave"])),
                              "accion": lambda: None})
            else:
                items.append({"nombre": nombre_ronda, "descripcion": f"Rival por decidir  ·  {mapa}",
                              "bloqueado": True, "dibujo": self.dibujo_luchador(("?", "#c4c7cf")),
                              "accion": lambda: None})

        def abandonar():
            self.torneo = None
            self.mostrar_menu()
        items.append({"nombre": "Abandonar el torneo", "descripcion": "Vuelve al menú (el torneo se pierde)",
                      "accion": abandonar})
        quedan = t["rondas"][k]
        if len(quedan) <= 8:
            cuadro = "Quedan: " + "  ·  ".join(e[0] for e in quedan)
        else:
            cuadro = f"Quedan {len(quedan)} luchadores  ·  el campeón: {quedan[-1][0]}"
        titulo = d["nombre"] + ("" if t["formato"] == "solo" else "  ·  2 contra 2")
        self.mostrar_lista(titulo, cuadro, items, self.mostrar_menu)
        self.seleccion = k
        self.asegurar_visible(k)
        self.actualizar_menu()

    def dibujo_luchador(self, luchador):
        nombre, color = luchador[0], luchador[1]
        corona = len(luchador) > 2

        def dibujo(x, y, lado, tags):
            self.canvas.create_rectangle(x, y, x + lado, y + lado, fill="#f6f7fa", outline="#d0d3da", tags=tags)
            self.dibujar_retrato(x + lado / 2, y + lado * (0.58 if corona else 0.5), lado * (0.3 if corona else 0.32),
                                 color, corona, tags)
        return dibujo

    def rival_torneo(self, entrada, nivel):
        """El rival de un combate del torneo (un bot del nivel de la ronda, o el jefe)."""
        if len(entrada) > 2:
            return {"tipo": "jefe", "clave": entrada[2]}
        return {"tipo": "bot", "nombre": entrada[0], "color": entrada[1], "nivel": nivel,
                "secuaz": self.torneo["parejas"][entrada[0]]}

    def jugar_ronda_torneo(self):
        t = self.torneo
        d = TORNEOS[t["clave"]]
        k = len(t["rondas"]) - 1
        nombre_ronda, nivel = d["rondas"][k]
        entrada = t["rondas"][k][1]
        rival_nombre = entrada[0]
        rival = self.rival_torneo(entrada, nivel)
        corto = datos_jefe(entrada[2]).get("corto", rival_nombre) if len(entrada) > 2 else rival_nombre

        def al_terminar(gano):
            if not gano:
                self.torneo = None
                self.mostrar_resultado(f"Eliminado en {nombre_ronda.lower()}",
                                       self.texto_derrota(rival_nombre, rival, t["formato"]),
                                       [("Otro torneo", lambda: self.empezar_torneo(t["clave"])),
                                        ("Menú", self.mostrar_menu)])
                return
            if k + 1 == len(d["rondas"]):
                self.torneo = None
                self.progreso[d["copas"]] += 1
                if rival["tipo"] == "jefe" and rival["clave"] not in self.progreso["jefes"]:
                    self.progreso["jefes"].append(rival["clave"])
                guardar_progreso(self.progreso)
                copas = self.progreso[d["copas"]]
                self.mostrar_escena("¡Campeón!", [
                    ("presentadora", f"¡Increíble! ¡Has ganado la final contra {rival_nombre}!"),
                    ("presentadora", f"¡La {d['nombre']} es tuya! Ya llevas {copas}."),
                ], lambda: self.mostrar_resultado(f"¡Campeón de la {d['nombre']}!", f"Copas ganadas: {copas}",
                                                  [("Otro torneo", lambda: self.empezar_torneo(t["clave"])),
                                                   ("Menú", self.mostrar_menu)]))
                return
            # siguiente ronda: tú contra el ganador del otro combate de tu lado (los demás, al azar;
            # el jefe campeón gana siempre)
            actuales = t["rondas"][k]
            siguientes = [actuales[0]]
            for a in range(2, len(actuales), 2):
                pareja = actuales[a:a + 2]
                jefe = [e for e in pareja if len(e) > 2]
                siguientes.append(jefe[0] if jefe else random.choice(pareja))
            t["rondas"].append(siguientes)
            prox_nivel = d["rondas"][k + 1][1]
            prox = siguientes[1][0]
            if t["formato"] != "solo":
                prox += f" (con {self.nombre_secuaz(self.rival_torneo(siguientes[1], prox_nivel))})"
            self.mostrar_resultado(f"¡Pasas a la {d['rondas'][k + 1][0].lower()}!" if k + 2 == len(d["rondas"])
                                   or "Semi" in d["rondas"][k + 1][0]
                                   else f"¡Pasas a {d['rondas'][k + 1][0].lower()}!",
                                   f"Tu próximo rival: {prox}",
                                   [("Seguir", self.mostrar_torneo), ("Menú", self.mostrar_menu)])

        self.jugar_combate({"mapa": t["mapas"][k], "rivales": [rival], "formato": t["formato"],
                            "meta": (3, 1), "nombres": {AZUL: "TÚ", ROJO: corto.upper()},
                            "al_terminar": al_terminar})

    def crear_fondo_menu(self):
        """Fondo de las pantallas de menú: suelo, pared, una L en cada esquina y el panel blanco.
        Devuelve los bordes del panel (x0, y0, x1, y1)."""
        cv = self.canvas
        # fondo: como el suelo de la arena, con su pared y una L en cada esquina
        cv.create_rectangle(0, 0, ANCHO, ALTO, fill=COL_PARED, outline="")
        cv.create_rectangle(12, 12, ANCHO - 12, ALTO - 12, fill=COL_SUELO, outline="")
        for x in range(72, ANCHO - 12, 60):
            cv.create_line(x, 12, x, ALTO - 12, fill=COL_REJILLA)
        for y in range(72, ALTO - 12, 60):
            cv.create_line(12, y, ANCHO - 12, y, fill=COL_REJILLA)
        for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
            x = 36 if sx == 0 else ANCHO - 36
            y = 36 if sy == 0 else ALTO - 36
            dx = 120 if sx == 0 else -120
            dy = 120 if sy == 0 else -120
            g = 12 if sx == 0 else -12
            h = 12 if sy == 0 else -12
            cv.create_rectangle(x, y, x + dx, y + h, fill=COL_MINIPARED, outline="")
            cv.create_rectangle(x, y, x + g, y + dy, fill=COL_MINIPARED, outline="")

        # panel blanco central
        px0, py0, px1, py1 = 64, 92, ANCHO - 64, ALTO - 36
        rect_redondeado(cv, px0 + 4, py0 + 6, px1 + 4, py1 + 6, 22, fill=COL_SOMBRA, outline="")
        rect_redondeado(cv, px0, py0, px1, py1, 22, fill=COL_BLANCO, outline="#c8ccd4", width=2)
        return px0, py0, px1, py1

    def crear_menu(self, items, subtitulo, ayuda, alto=120, paso=140):
        """Pantalla con el título, la bomba animada y unas tarjetas grandes (principal y modos).
        items: (clave, título, descripción, detalle, (figuras de la izquierda, de la derecha)).
        Lo que cambia se guarda en self.menu_ids."""
        cv = self.canvas
        px0, py0, px1, py1 = self.crear_fondo_menu()

        # todo el contenido un poco más abajo, para que quede centrado en el panel
        oy = ALTO_MENSAJES // 2

        # bomba animada con su temporizador
        bx, by = CENTRO_X, 172 + oy
        self.menu_ids = {}
        self.menu_ids["tiempo_fondo"] = rect_redondeado(cv, bx - 34, by - 64, bx + 34, by - 36, 8,
                                                        fill=COL_CAJA_OSCURA, outline="")
        self.menu_ids["tiempo"] = cv.create_text(bx, by - 50, font=(FUENTE, -18, "bold"))
        cv.create_line(bx + 14, by - 14, bx + 24, by - 26, fill=COL_MADERA, width=4)   # mecha
        cv.create_oval(bx - 22, by - 22, bx + 22, by + 22, fill=COL_BOMBA, outline="")
        cv.create_oval(bx - 12, by - 12, bx - 4, by - 4, fill="#5a5a5f", outline="")
        self.menu_ids["chispa"] = cv.create_oval(bx + 20, by - 32, bx + 30, by - 22,
                                                 fill="#ffaa28", outline="")

        # título
        cv.create_text(CENTRO_X, 232 + oy, text="TIMEBOMB DUELS 2D", fill=COL_TEXTO,
                       font=(FUENTE, -42, "bold"))
        cv.create_text(CENTRO_X, 270 + oy, text=subtitulo, fill=COL_TEXTO_SUAVE,
                       font=(FUENTE, -17))

        # tarjetas de modo
        self.rect_tarjetas = []
        self.menu_ids["tarjetas"] = []
        cx0, cx1 = px0 + 30, px1 - 30
        d = (alto - 120) / 2            # para centrar lo de dentro si la tarjeta es más baja
        for i, (clave, titulo, descripcion, controles, figuras) in enumerate(items):
            y0 = 300 + oy + i * paso
            y1 = y0 + alto
            self.rect_tarjetas.append((cx0, y0, cx1, y1))
            fondo = rect_redondeado(cv, cx0, y0, cx1, y1, 16, fill=COL_BLANCO, outline="#d0d3da", width=2)
            # número (la tecla para elegirlo)
            numero_fondo = rect_redondeado(cv, cx0 + 22, y0 + 34 + d, cx0 + 74, y0 + 86 + d, 10,
                                           fill=COL_CAJA_OSCURA, outline="")
            cv.create_text(cx0 + 48, y0 + 60 + d, text=str(i + 1), fill=COL_BLANCO, font=(FUENTE, -28, "bold"))
            # textos
            cv.create_text(cx0 + 96, y0 + 24 + d * 0.6, anchor="nw", text=titulo, fill=COL_TEXTO,
                           font=(FUENTE, -24, "bold"))
            cv.create_text(cx0 + 96, y0 + 58 + d * 1.1, anchor="nw", text=descripcion, fill=COL_TEXTO,
                           font=(FUENTE, -15))
            cv.create_text(cx0 + 96, y0 + 82 + d * 1.4, anchor="nw", text=controles, fill=COL_TEXTO_SUAVE,
                           font=(FUENTE, -13))
            # muñequitos: azules  vs  rojos
            izquierda, derecha = figuras
            yc = y0 + 52 + d
            # más separación si hay nombres largos (los jefes)
            largo = max(len(f[0]) for f in izquierda + derecha)
            sep = 54 if largo > 7 else 44 if largo > 4 else 30
            x = cx1 - 26 - sep * (len(izquierda) + len(derecha)) - 30 + (sep - 30)
            for lado, gente in enumerate((izquierda, derecha)):
                if lado == 1 and gente:
                    cv.create_text(x - (sep - 30) / 2, yc, text="vs", fill=COL_TEXTO_SUAVE,
                                   font=(FUENTE, -14, "bold"))
                    x += 30
                for figura in gente:
                    nombre, color = figura[0], figura[1]
                    corona = len(figura) > 2 and figura[2]
                    cv.create_oval(x - 11, yc - 11, x + 11, yc + 11, fill=color, outline=COL_BORDE, width=2)
                    ojo = 4 if lado == 0 else -4        # se miran entre ellos
                    cv.create_oval(x + ojo - 3, yc - 3, x + ojo + 3, yc + 3, fill=COL_BLANCO, outline="")
                    if corona:
                        cv.create_polygon(x - 9, yc - 8, x - 9, yc - 16, x - 4, yc - 12, x, yc - 19, x + 4, yc - 12,
                                          x + 9, yc - 16, x + 9, yc - 8, fill="#ffd23f", outline="#8a6d00")
                    cv.create_text(x, yc + 24, text=nombre, fill=COL_TEXTO, font=(FUENTE, -11, "bold"))
                    x += sep
            self.menu_ids["tarjetas"].append((i, fondo, numero_fondo))

        # ayuda abajo
        cv.create_text(CENTRO_X, py1 - 30, fill=COL_TEXTO_SUAVE, font=(FUENTE, -13),
                       text=ayuda)

    # zona visible de la lista de mapas (se puede arrastrar / usar la rueda para moverla)
    LISTA_Y0, LISTA_Y1 = 204, 742
    TARJETA_ALTO, TARJETA_PASO = 96, 108

    def crear_menu_lista(self):
        """Pantalla de lista (mapas, capítulos, jefes...): tarjetas (con miniatura) que se
        pueden arrastrar hacia arriba o hacia abajo, o mover con la rueda del ratón."""
        cv = self.canvas
        self.panel = self.crear_fondo_menu()
        self.scroll = 0.0
        self.redibujar_lista()

    def scroll_maximo(self):
        total = len(self.lista_items) * self.TARJETA_PASO - (self.TARJETA_PASO - self.TARJETA_ALTO)
        return max(0.0, total - (self.LISTA_Y1 - self.LISTA_Y0))

    def mover_scroll(self, nuevo):
        nuevo = max(0.0, min(self.scroll_maximo(), nuevo))
        if abs(nuevo - self.scroll) > 0.01:
            self.scroll = nuevo
            self.redibujar_lista()

    def asegurar_visible(self, i):
        """Mueve la lista lo justo para que se vea entera la tarjeta i."""
        arriba = i * self.TARJETA_PASO
        abajo = arriba + self.TARJETA_ALTO
        vista = self.LISTA_Y1 - self.LISTA_Y0
        if arriba < self.scroll:
            self.mover_scroll(arriba)
        elif abajo > self.scroll + vista:
            self.mover_scroll(abajo - vista)

    def redibujar_lista(self):
        """Dibuja las tarjetas que se ven con el scroll actual, y encima las 'tapas' de
        arriba y abajo (con el título y la ayuda), que recortan las tarjetas a medio ver."""
        cv = self.canvas
        cv.delete("lista")
        cv.delete("tapa")
        px0, py0, px1, py1 = self.panel
        cx0, cx1 = px0 + 30, px1 - 30
        self.menu_ids = {"tarjetas": []}
        self.rect_tarjetas = []
        for i, m in enumerate(self.lista_items):
            y0 = self.LISTA_Y0 + i * self.TARJETA_PASO - self.scroll
            y1 = y0 + self.TARJETA_ALTO
            self.rect_tarjetas.append((cx0, max(y0, self.LISTA_Y0), cx1, min(y1, self.LISTA_Y1)))
            if y1 < self.LISTA_Y0 or y0 > self.LISTA_Y1:
                continue                                    # no se ve: no se dibuja
            bloqueado = m.get("bloqueado", False)
            fondo = rect_redondeado(cv, cx0, y0, cx1, y1, 14, fill=COL_BLANCO, outline="#d0d3da",
                                    width=2, tags="lista")
            numero_fondo = rect_redondeado(cv, cx0 + 20, y0 + 24, cx0 + 68, y0 + 72, 10,
                                           fill=COL_CAJA_OSCURA, outline="", tags="lista")
            cv.create_text(cx0 + 44, y0 + 48, text=str(i + 1), fill=COL_BLANCO,
                           font=(FUENTE, -26 if i < 9 else -22, "bold"), tags="lista")
            col_titulo = "#a4a8b2" if bloqueado else COL_TEXTO
            sin_desc = not m.get("descripcion")
            id_titulo = cv.create_text(cx0 + 90, y0 + (36 if sin_desc else 22), anchor="nw", text=m["nombre"],
                                       fill=col_titulo, font=(FUENTE, -22, "bold"), tags="lista")
            if not sin_desc:
                cv.create_text(cx0 + 90, y0 + 56, anchor="nw", text=m["descripcion"], fill=COL_TEXTO_SUAVE,
                               font=(FUENTE, -14), tags="lista")
            etiqueta = ("BLOQUEADO", "#d6d8de") if bloqueado else m.get("etiqueta")
            ancho = max(72, 10 * len(etiqueta[0]) + 14) if etiqueta else 0
            # si el nombre es muy largo (y no cabe con su etiqueta), se escribe más pequeño
            limite = cx1 - (106 if m.get("dibujo") else 20) - (ancho + 12 if etiqueta else 0)
            tamano = 22
            while cv.bbox(id_titulo)[2] > limite and tamano > 15:
                tamano -= 1
                cv.itemconfigure(id_titulo, font=(FUENTE, -tamano, "bold"))
            if etiqueta:                # etiqueta al lado del nombre (DASH, JEFE, SUPERADO...)
                texto, color = etiqueta
                xt = cv.bbox(id_titulo)[2] + 12
                rect_redondeado(cv, xt, y0 + 24, xt + ancho, y0 + 46, 8, fill=color, outline="", tags="lista")
                cv.create_text(xt + ancho / 2, y0 + 35, text=texto, fill=COL_TEXTO, font=(FUENTE, -12, "bold"),
                               tags="lista")
            if m.get("dibujo"):
                m["dibujo"](cx1 - 96, y0 + 10, 76, "lista")
            self.menu_ids["tarjetas"].append((i, fondo, numero_fondo))

        # tapas: arriba (con el título) y abajo (con la ayuda), por encima de la lista
        rect_redondeado(cv, px0 + 1, py0 + 1, px1 - 1, py0 + 60, 22, fill=COL_BLANCO, outline="", tags="tapa")
        cv.create_rectangle(px0 + 1, py0 + 30, px1 - 1, self.LISTA_Y0 - 1, fill=COL_BLANCO, outline="",
                            tags="tapa")
        cv.create_text(CENTRO_X, 142, text=self.lista_titulo, fill=COL_TEXTO, font=(FUENTE, -34, "bold"),
                       tags="tapa")
        cv.create_text(CENTRO_X, 180, text=self.lista_subtitulo, fill=COL_TEXTO_SUAVE,
                       font=(FUENTE, -16), tags="tapa")
        cv.create_rectangle(px0 + 1, self.LISTA_Y1 + 1, px1 - 1, py1 - 30, fill=COL_BLANCO, outline="",
                            tags="tapa")
        rect_redondeado(cv, px0 + 1, py1 - 60, px1 - 1, py1 - 1, 22, fill=COL_BLANCO, outline="", tags="tapa")
        # línea fina que marca dónde se corta la lista, y sombra suave si hay más
        if self.scroll > 0:
            cv.create_line(cx0, self.LISTA_Y0, cx1, self.LISTA_Y0, fill="#d0d3da", width=2, tags="tapa")
        if self.scroll < self.scroll_maximo():
            cv.create_line(cx0, self.LISTA_Y1, cx1, self.LISTA_Y1, fill="#d0d3da", width=2, tags="tapa")
        cv.create_text(CENTRO_X, py1 - 30, fill=COL_TEXTO_SUAVE, font=(FUENTE, -13), tags="tapa",
                       text=self.lista_ayuda)
        # barra de scroll a la derecha (sólo si la lista no cabe)
        if self.scroll_maximo() <= 0:
            self.actualizar_menu()
            return
        bx = px1 - 19
        alto_vista = self.LISTA_Y1 - self.LISTA_Y0
        total = alto_vista + self.scroll_maximo()
        alto_pulgar = max(40, alto_vista * alto_vista / total)
        y_pulgar = self.LISTA_Y0 + (alto_vista - alto_pulgar) * (self.scroll / max(1, self.scroll_maximo()))
        rect_redondeado(cv, bx, self.LISTA_Y0, bx + 6, self.LISTA_Y1, 3, fill="#e6e8ee", outline="", tags="tapa")
        rect_redondeado(cv, bx, y_pulgar, bx + 6, y_pulgar + alto_pulgar, 3, fill="#9aa0ad", outline="",
                        tags="tapa")
        self.actualizar_menu()

    def dibujar_miniatura(self, m, x, y, lado, tags=()):
        """Dibujo pequeño del mapa m en un cuadrado de 'lado' píxeles con la esquina en (x, y)."""
        cv = self.canvas
        s = lado / (2 * MEDIA_ARENA)
        media = m.get("tamano", MEDIA_ARENA)

        def px(ux, uz):
            return x + (ux + MEDIA_ARENA) * s, y + (uz + MEDIA_ARENA) * s

        cv.create_rectangle(x - 3, y - 3, x + lado + 3, y + lado + 3, fill=COL_PARED, outline="", tags=tags)
        cv.create_rectangle(*px(-media, -media), *px(media, media), fill=COL_SUELO, outline="", tags=tags)
        for (x0, x1, z0, z1) in m["paredes"]:
            cv.create_rectangle(*px(x0, z0), *px(x1, z1), fill=COL_MINIPARED, outline="", tags=tags)
        # dónde empieza cada equipo
        sx = m.get("salida_x", 20)
        for ux, color in ((-sx, COL_AZUL), (sx, COL_ROJO)):
            cx, cz = px(ux, 0)
            cv.create_oval(cx - 3, cz - 3, cx + 3, cz + 3, fill=color, outline="", tags=tags)

    def actualizar_menu(self):
        """Resalta la tarjeta seleccionada."""
        for i, fondo, numero_fondo in self.menu_ids["tarjetas"]:
            elegida = i == self.seleccion
            self.canvas.itemconfigure(fondo, fill="#eef3ff" if elegida else COL_BLANCO,
                                      outline=COL_AZUL if elegida else "#d0d3da", width=3 if elegida else 2)
            self.canvas.itemconfigure(numero_fondo, fill=COL_AZUL if elegida else COL_CAJA_OSCURA)

    def animar_menu(self):
        """La bomba del título cuenta de 10 a 0 una y otra vez, y la mecha chispea."""
        if "puntos" in self.menu_ids:  # pantalla de espera online: puntos suspensivos
            n = int(self.t_anim * 3) % 4
            self.canvas.itemconfigure(self.menu_ids["puntos"], text="Está eligiendo las reglas" + "." * n)
        if "tiempo" not in self.menu_ids:
            return                      # la pantalla de mapas no tiene bomba
        t = max(0.0, 10.0 - (self.t_anim * 1.6) % 11.0)
        t = math.floor(t * 10) / 10                     # de 0,1 en 0,1, como en el juego
        self.canvas.itemconfigure(self.menu_ids["tiempo"], text=formato_tiempo(t), fill=color_tiempo(t))
        visible = int(self.t_anim * 12) % 2 == 0
        self.canvas.itemconfigure(self.menu_ids["chispa"], state="normal" if visible else "hidden")

    # ======================================================================== ONLINE
    # Dos ordenadores de la misma red (red.py). El ANFITRIÓN elige las reglas y juega la
    # partida entera (física, bomba, bots, quién gana). El INVITADO no calcula nada: manda
    # sus teclas cuando cambian y dibuja las "fotos" del estado que le llegan (30 por segundo).

    RECT_ONLINE = (ANCHO - 64 - 176, 92 + 16, ANCHO - 64 - 18, 92 + 56)   # botón "Online (O)"

    # ------------------------------------------------------------ botones y ratón
    def dibujar_boton_online(self):
        """Botón "Online (O)" en la esquina del menú principal (si hay red.py)."""
        self.rect_online = None
        if red is None:
            return
        cv = self.canvas
        x0, y0, x1, y1 = self.RECT_ONLINE
        rect_redondeado(cv, x0, y0, x1, y1, 10, fill="#eef3ff", outline=COL_AZUL, width=2)
        cv.create_text((x0 + x1) / 2, (y0 + y1) / 2, text="Online  (O)", fill=COL_AZUL, font=(FUENTE, -17, "bold"))
        self.rect_online = self.RECT_ONLINE

    def en_boton_online(self, x, y):
        if self.rect_online is None:
            return False
        x, y = x / TAMANO_VENTANA, y / TAMANO_VENTANA
        x0, y0, x1, y1 = self.rect_online
        return x0 <= x <= x1 and y0 <= y <= y1

    def pantalla_con_botones(self):
        """¿Se ve una pantalla online con botones (reglas, espera o final de la partida)?"""
        if self.estado == "menu":
            return self.pantalla in ("online_reglas", "online_espera")
        return bool(self.online) and self.resultado_online is not None

    def _boton_online_en(self, x, y):
        x, y = x / TAMANO_VENTANA, y / TAMANO_VENTANA
        for i, ((x0, y0, x1, y1), _) in enumerate(self.botones_online):
            if x0 <= x <= x1 and y0 <= y <= y1:
                return i
        return None

    def boton(self, rect, texto, accion, principal=False, activo=True, tags=()):
        """Botón redondeado; si está activo, se apunta en self.botones_online."""
        cv = self.canvas
        if principal:
            fondo, borde, color = (COL_VERDE if activo else "#b9c0cc"), "", COL_BLANCO
        else:
            fondo, borde, color = COL_BLANCO, "#c8ccd4", (COL_TEXTO if activo else COL_TEXTO_SUAVE)
        rect_redondeado(cv, *rect, 12, fill=fondo, outline=borde, width=2, tags=tags)
        cv.create_text((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, text=texto, fill=color,
                       font=(FUENTE, -19, "bold"), tags=tags)
        if activo:
            self.botones_online.append((rect, accion))

    def texto_estadisticas(self):
        o = self.progreso["online"]
        return (f"Tus partidas online  ·  Contra tu rival: {o['ganadas']} ganadas, {o['perdidas']} perdidas"
                f"  ·  En equipo: {o['equipo_ganadas']} - {o['equipo_perdidas']}")

    # ------------------------------------------------------------ conectar
    def abrir_online(self):
        """Ventanita de red.py: crear partida o unirse. Luego, reglas (anfitrión) o espera (invitado)."""
        if red is None or self.con is not None:
            return
        try:
            con, ip = red.dialogo(self.root, "timebomb", USUARIO or "invitado", self.progreso["ip"])
        except tk.TclError:
            return                      # se ha cerrado la ventana mientras tanto
        self.teclas_pulsadas.clear()    # (las teclas se han soltado en la ventanita)
        if not self.vivo:
            if con is not None:
                con.cerrar()
            return
        ip = ip.strip() if isinstance(ip, str) else ""
        if ip and len(ip) <= 60 and ip != self.progreso["ip"]:
            self.progreso["ip"] = ip    # para la próxima vez
            guardar_progreso(self.progreso)
        if con is None:
            return
        self.con = con
        self.online = con.rol
        self.n_partida = 0
        self.color_invitado = None
        if self.online == "invitado":
            # mi color y hasta dónde llevo la historia (el anfitrión los usa)
            con.enviar("color", c=self.color_tu, historia=self.progreso["historia"])
            self.mostrar_espera_online()
        else:
            self.sel_regla = 0
            self.historia_invitado = 0
            self.reglas["episodio"] = min(self.progreso["historia"], len(EPISODIOS) - 1)
            self.mostrar_reglas_online()

    def rival(self):
        return nombre_corto(self.con.rival if self.con is not None else "", "Rival")

    # ------------------------------------------------------------ reglas (anfitrión)
    def opciones_reglas(self):
        """Filas de la pantalla de reglas: (nombre, textos de cada opción, clave en self.reglas)."""
        modo = ONLINE_MODOS[self.reglas["modo"]][0]
        if modo == "historia":
            return [("Modo", [t for _, t in ONLINE_MODOS], "modo"),
                    ("Episodio", [self.nombre_episodio_corto(n) for n in range(self.tope_episodio() + 1)],
                     "episodio"),
                    ("Puntos", ["a 3  (como en la historia)"], "meta"),
                    ("Bomba", [f"{TIEMPO_BOMBA:g} segundos"], "bomba"),
                    ("Rivales", ["Los del episodio"], "bots")]
        dos = modo != "1v1"
        return [
            ("Modo", [t for _, t in ONLINE_MODOS], "modo"),
            ("Mapa", ["Al azar"] + [m["nombre"] for m in MAPAS], "mapa"),
            ("Puntos", [f"a {a}" + (f"  (+{b})" if b > 1 else "") for a, b in ONLINE_METAS], "meta"),
            ("Bomba", [f"{s} segundos" for s in ONLINE_BOMBAS], "bomba"),
            ("Bots", [NOMBRE_NIVEL[n].capitalize() for n in ONLINE_NIVELES] if dos
             else ["(sólo en 2 contra 2)"], "bots"),
        ]

    # ------------------------------------------------------------ historia online
    def tope_episodio(self):
        """El último episodio que se puede jugar online: el más avanzado de los dos."""
        return min(len(EPISODIOS) - 1, max(self.progreso["historia"], self.historia_invitado))

    def nombre_episodio_corto(self, n):
        c, e, ep = EPISODIOS[n]
        return f"{c + 1}.{e + 1}  {ep['titulo']}"

    def combate_online(self, n):
        """El combate del episodio n para dos personas (como el formato "amigo")."""
        c, e, ep = EPISODIOS[n]
        rival = ep["rival"]
        nombre = HABLANTES[ep["hablante"]][0]
        corto = datos_jefe(rival["clave"]).get("corto", nombre) if rival["tipo"] == "jefe" else nombre
        return {"mapa": ep["mapa"], "rivales": [rival, self.secuaz_de(rival)], "meta": (3, 1),
                "formato": "amigo", "poder_jugador": ep.get("poder_jugador"),
                "nombres": {AZUL: "VOSOTROS", ROJO: corto.upper()}, "episodio": n, "rival": nombre}

    def cuenta_para(self, n, historia):
        """¿Ganar el episodio n hace avanzar a quien lleva 'historia' episodios? (sólo si lo tenía abierto)"""
        return n <= historia

    def guardar_historia_online(self, n):
        """Episodio ganado online: cada uno guarda SU progreso, como en local."""
        if not self.cuenta_para(n, self.progreso["historia"]):
            return False
        rival = EPISODIOS[n][2]["rival"]
        self.progreso["historia"] = max(self.progreso["historia"], n + 1)
        if rival["tipo"] == "jefe" and rival["clave"] not in self.progreso["jefes"]:
            self.progreso["jefes"].append(rival["clave"])
        guardar_progreso(self.progreso)
        return True

    def mostrar_reglas_online(self):
        """El anfitrión elige modo, mapa, puntos, tiempo de la bomba y nivel de los bots."""
        self._limpiar_para_menu("online_reglas")
        cv = self.canvas
        px0, py0, px1, py1 = self.crear_fondo_menu()
        cv.create_text(CENTRO_X, 140, text="PARTIDA ONLINE", fill=COL_TEXTO, font=(FUENTE, -40, "bold"))
        cv.create_text(CENTRO_X, 182, text=f"Tu rival: {self.rival()}  ·  Tú decides las reglas",
                       fill=COL_TEXTO_SUAVE, font=(FUENTE, -17))
        cv.create_text(CENTRO_X, 210, text="↑ ↓ elegir  ·  ← → cambiar  ·  Enter: empezar  ·  Esc: cancelar",
                       fill=COL_TEXTO_SUAVE, font=(FUENTE, -13))
        x0, x1 = px0 + 30, px1 - 30
        for i, (nombre, textos, clave) in enumerate(self.opciones_reglas()):
            y0 = 232 + i * 66
            y1 = y0 + 58
            elegida = i == self.sel_regla
            activo = len(textos) > 1
            rect_redondeado(cv, x0, y0, x1, y1, 14, fill="#eef3ff" if elegida else COL_BLANCO,
                            outline=COL_AZUL if elegida else "#d0d3da", width=3 if elegida else 2)
            cv.create_text(x0 + 24, (y0 + y1) / 2, anchor="w", text=nombre, fill=COL_TEXTO,
                           font=(FUENTE, -20, "bold"))
            izq, der = (x0 + 150, y0 + 10, x0 + 188, y1 - 10), (x1 - 58, y0 + 10, x1 - 20, y1 - 10)
            for rect, flecha, paso in ((izq, "◀", -1), (der, "▶", 1)):
                rect_redondeado(cv, *rect, 8, fill=COL_CAJA_OSCURA if activo else "#d6d6dc", outline="")
                cv.create_text((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2, text=flecha, fill=COL_BLANCO,
                               font=(FUENTE, -15, "bold"))
                if activo:
                    self.botones_online.append((rect, lambda i=i, paso=paso: self.tocar_regla(i, paso)))
            valor = textos[min(self.reglas[clave], len(textos) - 1)]
            cv.create_text((izq[2] + der[0]) / 2, (y0 + y1) / 2, text=valor,
                           fill=COL_TEXTO if activo else COL_TEXTO_SUAVE, font=(FUENTE, -18, "bold"))
            self.botones_online.append(((x0, y0, x1, y1), lambda i=i: self.tocar_regla(i, 0)))
        # el mapa elegido (o el episodio)
        ty, lado = 574, 118
        if ONLINE_MODOS[self.reglas["modo"]][0] == "historia":
            n = min(self.reglas["episodio"], self.tope_episodio())
            ep = EPISODIOS[n][2]
            m = next(m for m in MAPAS if m["clave"] == ep["mapa"])
            self.dibujar_miniatura(m, x0 + 10, ty, lado)
            nombre = self.titulo_episodio(n)
            quien = [nom for nom, h in ((nombre_corto(USUARIO, "Tú"), self.progreso["historia"]),
                                        (self.rival(), self.historia_invitado)) if self.cuenta_para(n, h)]
            desc = (f"{ep['descripcion']}  ·  Mapa: {m['nombre']}.\nSi ganáis, cuenta para: "
                    + (" y ".join(quien) if len(quien) > 0 else "nadie"))
        elif self.reglas["mapa"] == 0:
            cv.create_rectangle(x0 + 10, ty, x0 + 10 + lado, ty + lado, fill="#f6f7fa", outline="#d0d3da", width=2)
            cv.create_text(x0 + 10 + lado / 2, ty + lado / 2, text="?", fill=COL_TEXTO_SUAVE,
                           font=(FUENTE, -54, "bold"))
            nombre, desc = "Al azar", "Un mapa cualquiera de los %d (otro en cada revancha)." % len(MAPAS)
        else:
            m = MAPAS[self.reglas["mapa"] - 1]
            self.dibujar_miniatura(m, x0 + 10, ty, lado)
            nombre, desc = m["nombre"], m["descripcion"]
        cv.create_text(x0 + lado + 34, ty + 8, anchor="nw", text=nombre, fill=COL_TEXTO, font=(FUENTE, -20, "bold"))
        cv.create_text(x0 + lado + 34, ty + 40, anchor="nw", text=desc, fill=COL_TEXTO_SUAVE, font=(FUENTE, -14),
                       width=x1 - (x0 + lado + 34))
        cv.create_text(CENTRO_X, 716, text=self.texto_estadisticas(), fill=COL_TEXTO_SUAVE, font=(FUENTE, -12))
        self.boton((CENTRO_X - 230, 742, CENTRO_X - 10, 798), "¡EMPEZAR!", self.empezar_online, principal=True)
        self.boton((CENTRO_X + 10, 742, CENTRO_X + 230, 798), "Cancelar", self.dejar_online)

    def tocar_regla(self, fila, paso):
        """Clic en una fila (paso 0) o en sus flechas (paso -1 o +1)."""
        self.sel_regla = fila
        if paso:
            self.cambiar_regla(fila, paso)
        else:
            self.mostrar_reglas_online()

    def cambiar_regla(self, fila, paso):
        _, textos, clave = self.opciones_reglas()[fila]
        if len(textos) > 1:
            self.reglas[clave] = (min(self.reglas[clave], len(textos) - 1) + paso) % len(textos)
        self.mostrar_reglas_online()

    def mostrar_espera_online(self):
        """El invitado espera a que el anfitrión elija las reglas."""
        self._limpiar_para_menu("online_espera")
        cv = self.canvas
        self.crear_fondo_menu()
        cv.create_text(CENTRO_X, 220, text="PARTIDA ONLINE", fill=COL_TEXTO, font=(FUENTE, -40, "bold"))
        cv.create_text(CENTRO_X, 300, text=f"Conectado con {self.rival()}", fill=COL_AZUL, font=(FUENTE, -24, "bold"))
        self.menu_ids["puntos"] = cv.create_text(CENTRO_X, 360, text="Está eligiendo las reglas",
                                                 fill=COL_TEXTO, font=(FUENTE, -20))
        cv.create_text(CENTRO_X, 450, text="Cuando empiece, juegas en tu ordenador con WASD o flechas,\n"
                                           "E (poder) y Q (2º poder).", justify="center",
                       fill=COL_TEXTO_SUAVE, font=(FUENTE, -15))
        cv.create_text(CENTRO_X, 716, text=self.texto_estadisticas(), fill=COL_TEXTO_SUAVE, font=(FUENTE, -12))
        self.boton((CENTRO_X - 110, 742, CENTRO_X + 110, 798), "Cancelar  (Esc)", self.dejar_online)

    def tecla_pantalla_online(self, k):
        """Teclas en las pantallas de reglas y de espera."""
        if k == "escape":
            self.dejar_online()
            return
        if self.pantalla != "online_reglas":
            return
        n = len(self.opciones_reglas())
        if k in ("up", "w", "down", "s"):
            self.sel_regla = (self.sel_regla + (-1 if k in ("up", "w") else 1)) % n
            self.mostrar_reglas_online()
        elif k in ("left", "a", "right", "d"):
            self.cambiar_regla(self.sel_regla, -1 if k in ("left", "a") else 1)
        elif k in ("return", "kp_enter", "space"):
            self.empezar_online()

    # ------------------------------------------------------------ empezar
    def empezar_online(self):
        """Anfitrión: manda las reglas al invitado y empiezan los dos (también en la revancha)."""
        if self.online != "anfitrion" or self.con is None:
            return
        r = self.reglas
        modo = ONLINE_MODOS[r["modo"]][0]
        mapa = random.choice(MAPAS)["clave"] if r["mapa"] == 0 else MAPAS[r["mapa"] - 1]["clave"]
        episodio = min(r["episodio"], self.tope_episodio())
        if modo == "historia":
            mapa = EPISODIOS[episodio][2]["mapa"]
        yo = self.color_tu
        otro = self.color_invitado
        if otro is None or otro == yo:          # mismo color: el invitado lleva el de tu compañero
            otro = self.color_compi if self.color_compi != yo else COLOR_COMPI
        nombres = [nombre_corto(USUARIO, "Anfitrión"), self.rival()]
        if nombres[1] == nombres[0]:
            nombres[1] = (nombres[1][:10] + " 2")
        historia = modo == "historia"
        datos = {"n": self.n_partida + 1, "modo": modo, "mapa": mapa, "episodio": episodio,
                 "meta": [3, 1] if historia else list(ONLINE_METAS[r["meta"]]),
                 "bomba": TIEMPO_BOMBA if historia else ONLINE_BOMBAS[r["bomba"]], "bots": ONLINE_NIVELES[r["bots"]],
                 "nombres": nombres, "colores": [yo, otro, self.color_compi]}
        self.con.enviar("inicio", **datos)
        self.arrancar_online(datos)

    def arrancar_online(self, datos):
        """Los dos: prepara la partida con las reglas recibidas."""
        self.datos_online = datos
        self.n_partida = datos["n"]
        self.modo = datos["modo"]
        self.combate = self.combate_online(datos["episodio"]) if self.modo == "historia" else None
        self.meta = tuple(datos["meta"])
        self.tiempo_bomba = float(datos["bomba"])
        n0, n1 = datos["nombres"]
        if self.modo in MODOS_RIVALES:
            self.nombres = {AZUL: n0.upper(), ROJO: n1.upper()}
        elif self.combate is not None:
            self.nombres = dict(self.combate["nombres"])
        else:
            self.nombres = {AZUL: "VOSOTROS", ROJO: "BOTS"}
        self.resultado_online = None
        self.quiero_revancha = self.quiere_revancha = False
        self.rival_fuera = False
        self.cita_salir = -99.0
        self.botones_online = []
        self.teclas_remotas = set()
        self.eventos = []
        self._teclas_enviadas = None
        self._estado_enviado = None
        self._ultima_foto = 0.0
        self._clave_muros = None
        self.canvas.configure(cursor="")
        self.preparar_arena(datos["mapa"])
        self.reiniciar_partida()        # (en el invitado lo que cuenta es lo que llega en las fotos)
        self.eventos = []

    def mi_equipo(self):
        return ROJO if self.online == "invitado" and self.modo in MODOS_RIVALES else AZUL

    def partida_online_en_marcha(self):
        return bool(self.online) and self.estado not in ("menu",) and self.resultado_online is None

    # ------------------------------------------------------------ durante la partida
    def tecla_partida_online(self, k):
        if self.resultado_online is not None:          # pantalla final
            if k in ("r", "1", "kp_1", "return", "kp_enter", "space"):
                self.pedir_revancha()
            elif k in ("escape", "2", "kp_2"):
                self.dejar_online()
            return
        if k == "escape":
            self.salir_online()
            return
        n = 1 if k in ("e", "p") else 2 if k in TECLAS_J1_PODER2 + TECLAS_J2_PODER2 else 0
        if not n:
            return
        if self.online == "anfitrion":
            self.pedir_poder(self.personajes[0], n)
        elif self.con is not None:
            self.con.enviar("poder", n=n)               # el poder lo usa el anfitrión

    def pedir_poder(self, p, n):
        """Poder 1 (E) o 2 (Q) del personaje p, si se está jugando."""
        if self.estado == "jugando" and p.vivo and len(p.habilidades) >= n:
            p.pide_habilidad = p.habilidades[n - 1]

    def despues_de_actualizar_online(self):
        """Cada paso, online: el anfitrión manda la foto; el invitado, sus teclas. Y el final."""
        if self.online == "anfitrion" and self.con is not None and self._estado_enviado != "fin":
            self.enviar_foto()
        elif self.online == "invitado" and self.con is not None and self.resultado_online is None:
            self.enviar_teclas()
        if self.estado == "fin" and self.resultado_online is None:
            self.fin_online()

    def enviar_teclas(self):
        """Invitado: manda (arriba, abajo, izquierda, derecha) sólo cuando cambian."""
        k = self.teclas_pulsadas
        d = [int("w" in k or "up" in k), int("s" in k or "down" in k),
             int("a" in k or "left" in k), int("d" in k or "right" in k)]
        if d != self._teclas_enviadas:
            self._teclas_enviadas = d
            self.con.enviar("teclas", d=d)

    def salir_online(self):
        """Esc en plena partida: la primera vez avisa; la segunda (en 4 s), abandona."""
        if self.resultado_online is not None:
            self.dejar_online()
            return
        ahora = time.monotonic()
        if ahora - self.cita_salir > ESPERA_SALIR:
            self.cita_salir = ahora
            return
        if self.con is not None:
            self.con.enviar("abandono")
        self.contar_online(False, abandono=True)
        self.dejar_online("Has abandonado la partida online" +
                          (" (cuenta como perdida)." if self.modo in MODOS_RIVALES else "."))

    def mensaje_online(self):
        """Mensaje de la barra de abajo propio del online (o None para el normal)."""
        r = self.resultado_online
        if r is not None:
            seguir = "revancha" if self.modo != "historia" else "seguir"
            extra = "Esc: salir al menú" if self.rival_fuera else f"R: {seguir}  ·  Esc: salir al menú"
            return [(r["titulo"], r["color"]), (extra, COL_TEXTO_SUAVE)]
        if time.monotonic() - self.cita_salir < ESPERA_SALIR:
            aviso = ("Si sales, abandonas y pierdes." if self.modo in MODOS_RIVALES
                     else "Si sales, se acaba la partida para los dos.")
            return [("¿Salir?", COL_ROJO_TIEMPO), (aviso + "  Pulsa Esc otra vez para salir.", COL_TEXTO)]
        return None

    # ------------------------------------------------------------ mensajes de la red
    def procesar_red(self):
        for msg in self.con.recibir():
            if self.con is None:
                break                   # (un mensaje anterior nos ha sacado del online)
            self.aplicar_mensaje(msg)

    def aplicar_mensaje(self, msg):
        t = msg.get("t")
        if t == "_desconectado":
            self.rival_se_va(False)
        elif t == "abandono":
            self.rival_se_va(True)
        elif t == "revancha":
            self.quiere_revancha = True
            if self.resultado_online is not None:
                self.dibujar_fin_online()
                self.mirar_revancha()
        elif self.online == "anfitrion":
            if t == "teclas":
                d = msg.get("d")
                if isinstance(d, list) and len(d) == 4:
                    self.teclas_remotas = {k for k, pulsada in zip("wsad", d) if pulsada}
            elif t == "poder":
                if msg.get("n") in (1, 2) and self.estado != "menu" and len(self.personajes) > 1:
                    self.pedir_poder(self.personajes[1], msg["n"])
            elif t == "color":
                if msg.get("c") in [c for _, c in PALETA]:
                    self.color_invitado = msg["c"]
                h = msg.get("historia")
                if isinstance(h, int) and not isinstance(h, bool):
                    self.historia_invitado = max(0, min(len(EPISODIOS), h))
                if self.estado == "menu" and self.pantalla == "online_reglas":
                    self.mostrar_reglas_online()    # (puede abrir más episodios)
        else:
            if t == "inicio":
                datos = leer_inicio(msg)
                if datos is not None:
                    self.arrancar_online(datos)
            elif t == "foto" and self.estado != "menu":
                try:
                    self.aplicar_foto(msg)
                except (KeyError, TypeError, IndexError, ValueError, tk.TclError):
                    pass                # foto rara: se espera a la siguiente

    def rival_se_va(self, abandono):
        """El otro ha salido (abandono) o se ha perdido la conexión."""
        if self.estado == "menu":                   # aún eligiendo reglas
            self.dejar_online("Tu rival se ha ido de la partida online.")
        elif self.resultado_online is None:         # en plena partida
            self.terminar_por_rival(abandono)
        else:                                       # en la pantalla final: ya no hay revancha
            self.rival_fuera = True
            self.dibujar_fin_online()

    def terminar_por_rival(self, abandono):
        """En 1 contra 1 gana el que sigue; en 2 contra 2 se acaba sin contar."""
        self.rival_fuera = True
        quien = self.rival()
        if self.modo in MODOS_RIVALES:
            self.ganador = self.mi_equipo()
            self.contar_online(True)
            detalle = f"{quien} ha abandonado" if abandono else f"{quien} se ha desconectado"
            self.resultado_online = {"titulo": "¡Has ganado!", "detalle": detalle, "color": COL_VERDE}
        else:
            detalle = f"Tu compañero {quien} se ha ido" + (
                " (no se guarda nada)" if self.modo == "historia" else " (no cuenta)")
            self.resultado_online = {"titulo": "Partida terminada", "detalle": detalle, "color": COL_TEXTO}
        self.estado = "fin"
        self.dibujar_fin_online()

    # ------------------------------------------------------------ fotos (anfitrión -> invitado)
    def enviar_foto(self):
        """Unas 30 por segundo (y siempre que cambia el estado: ronda, explosión, fin)."""
        ahora = time.perf_counter()
        if self.estado == self._estado_enviado and ahora - self._ultima_foto < 1.0 / FOTOS_POR_SEGUNDO - 0.002:
            return
        self._ultima_foto = ahora
        self._estado_enviado = self.estado
        self.con.enviar("foto", **self.hacer_foto())
        self.eventos = []

    def hacer_foto(self):
        """El estado de la partida en listas cortas de números (para que vaya fluido por wifi)."""
        indice = {id(p): i for i, p in enumerate(self.personajes)}

        def i_de(p):
            return indice.get(id(p), -1) if p is not None else -1
        pj = [[r2(p.pos.x), r2(p.pos.y), r2(p.mira.x), r2(p.mira.y), int(p.vivo), r2(p.dash_t), r2(p.salto_t),
               r2(p.congelado_t), r2(p.escudo_t), r2(p.confuso_t), r2(p.lento_t),
               [[h, r2(p.cds.get(h, 0.0))] for h in p.habilidades]] for p in self.personajes]
        b = self.bomba
        vuelo = [r2(b.vuelo["pos"].x), r2(b.vuelo["pos"].y)] if b.vuelo else None
        return {
            "n": self.n_partida, "e": self.estado, "ro": self.ronda, "pu": [self.puntos[AZUL], self.puntos[ROJO]],
            "g": self.ganador, "c": int(self.continuacion), "fr": int(getattr(self, "fin_de_ronda", False)),
            "ug": getattr(self, "ultimo_ganador_ronda", None), "up": i_de(getattr(self, "ultimo_perdedor", None)),
            "h": [self.hab_ronda, self.hab_ronda2], "pj": pj,
            "b": [i_de(b.portador), b.decimas, i_de(b.bloqueado), r2(b.bloqueo), vuelo],
            "mi": [[r2(m["pos"].x), r2(m["pos"].y), r2(m["dir"].x), r2(m["dir"].y), int(m["tipo"] == "confusion")]
                   for m in self.misiles],
            "tr": [[r2(t["pos"].x), r2(t["pos"].y), r2(t["t"])] for t in self.trampas],
            "ra": [[i_de(r["de"]), i_de(r["a"])] for r in self.rayos],
            "mu": [[[[r2(v) for v in rc] for rc in mu["rects"]], r2(mu["t"]), mu["equipo"]] for mu in self.muros],
            "ev": self.eventos,
        }

    def aplicar_foto(self, f):
        """Invitado: copia el estado de la foto (sólo lo que hace falta para dibujar)."""
        if f["n"] != self.n_partida or self.resultado_online is not None:
            return                      # de una partida anterior, o ya ha acabado
        gente = self.personajes
        if len(f["pj"]) != len(gente):
            return

        def persona(i):
            return gente[i] if isinstance(i, int) and 0 <= i < len(gente) else None
        habs = [h for h in f["h"] if h in COOLDOWN_HABILIDAD]
        self.hab_ronda, self.hab_ronda2 = (habs + [None, None])[:2]
        for p, d in zip(gente, f["pj"]):
            p.pos = Vector(float(d[0]), float(d[1]))
            p.mira = Vector(float(d[2]), float(d[3]))
            p.vivo = bool(d[4])
            p.dash_t, p.salto_t, p.congelado_t, p.escudo_t, p.confuso_t, p.lento_t = (float(v) for v in d[5:11])
            suyas = [(h, float(v)) for h, v in d[11] if h in COOLDOWN_HABILIDAD]
            p.habilidades = [h for h, _ in suyas]
            p.cds = dict(suyas)
        b, fb = self.bomba, f["b"]
        b.portador = persona(fb[0]) or b.portador or gente[0]
        b.decimas = int(fb[1])
        b.bloqueado = persona(fb[2])
        b.bloqueo = float(fb[3])
        b.vuelo = {"pos": Vector(float(fb[4][0]), float(fb[4][1]))} if fb[4] else None
        if f["e"] in ("preparando", "jugando", "explosion", "fin"):
            self.estado = f["e"]
        self.ronda = int(f["ro"])
        self.puntos = {AZUL: int(f["pu"][0]), ROJO: int(f["pu"][1])}
        self.ganador = f["g"] if f["g"] in (AZUL, ROJO) else None
        self.continuacion = bool(f["c"])
        self.fin_de_ronda = bool(f["fr"])
        if f["ug"] in (AZUL, ROJO):
            self.ultimo_ganador_ronda = f["ug"]
        if persona(f["up"]) is not None:
            self.ultimo_perdedor = persona(f["up"])
        self.sinc_misiles(f["mi"])
        self.sinc_trampas(f["tr"], persona)
        self.sinc_rayos(f["ra"], persona)
        self.sinc_muros(f["mu"])
        for ev in f["ev"]:
            if ev[0] == "x":
                self.crear_explosion(Vector(float(ev[1]), float(ev[2])))
            elif ev[0] == "d":
                self.destello(Vector(float(ev[1]), float(ev[2])), str(ev[3]), float(ev[4]), float(ev[5]),
                              float(ev[6]))

    def sinc_misiles(self, lista):
        tipos = ["confusion" if d[4] else "misil" for d in lista]
        if tipos != [m["tipo"] for m in self.misiles]:          # cambian: se rehacen sus figuras
            self.canvas.delete("misil")
            self.misiles = [self.nuevo_misil(t) for t in tipos]
        for m, d in zip(self.misiles, lista):
            m["pos"] = Vector(float(d[0]), float(d[1]))
            m["dir"] = Vector(float(d[2]), float(d[3]))

    def sinc_trampas(self, lista, persona):
        if len(lista) != len(self.trampas):
            self.canvas.delete("trampa")
            self.trampas = []
            for _ in lista:
                id1, id2 = self.nueva_trampa_dibujo()
                self.trampas.append({"pos": Vector(), "dueno": None, "t": TRAMPA_DURA, "id": id1, "id2": id2})
        for t, d in zip(self.trampas, lista):
            t["pos"] = Vector(float(d[0]), float(d[1]))
            t["t"] = float(d[2])

    def sinc_rayos(self, lista, persona):
        rayos = [(persona(a), persona(b)) for a, b in lista]
        rayos = [(a, b) for a, b in rayos if a is not None and b is not None]
        if len(rayos) != len(self.rayos):
            self.canvas.delete("rayo")
            self.rayos = [{"t": 1.0, "id": self.canvas.create_line(0, 0, 0, 0, fill="#a35cf0", width=4,
                                                                   dash=(6, 4), tags="rayo")} for _ in rayos]
        for r, (a, b) in zip(self.rayos, rayos):
            r["de"], r["a"] = a, b

    def sinc_muros(self, lista):
        clave = [([tuple(rc) for rc in d[0]], d[2]) for d in lista]
        if clave != self._clave_muros:
            self._clave_muros = clave
            self.canvas.delete("muro")
            self.muros = [{"rects": rects, "t": MURO_DURA, "equipo": equipo,
                           "ids": self.dibujar_muro(rects, equipo)} for rects, equipo in clave]
        for mu, d in zip(self.muros, lista):
            mu["t"] = float(d[1])

    def actualizar_invitado(self, dt):
        """Invitado: sólo los efectos que se ven (partículas, anillos, estela del dash)."""
        self.actualizar_efectos(dt)
        self.actualizar_destellos(dt)
        for p in self.personajes:
            if p.dash_t > 0 and p.vivo:
                p.estela.append(Vector(p.pos))
                p.estela = p.estela[-7:]
            elif p.estela:
                p.estela.pop(0)

    # ------------------------------------------------------------ final, revancha y salir
    def fin_online(self):
        """Se acaba la partida: estadísticas y pantalla con Revancha / Salir al menú."""
        gano = self.ganador == self.mi_equipo()
        self.contar_online(gano)
        a, r = self.puntos[AZUL], self.puntos[ROJO]
        detalle = f"Azul {a} - {r} Rojo"
        if self.modo in MODOS_RIVALES:
            titulo = "¡Has ganado!" if gano else f"¡Ha ganado {self.rival()}!"
        elif self.modo == "historia":
            titulo, detalle = self.fin_episodio_online(gano, detalle)
        else:
            titulo = "¡Habéis ganado!" if gano else "Han ganado los bots"
        self.resultado_online = {"titulo": titulo, "detalle": detalle, "gano": gano,
                                 "color": COL_VERDE if gano else COL_ROJO_TIEMPO}
        self.dibujar_fin_online()

    def fin_episodio_online(self, gano, detalle):
        """Historia online: cada uno guarda su progreso si ganan (y si el episodio ya lo tenía)."""
        n = self.datos_online["episodio"]
        if not gano:
            return "Derrota", f"{detalle}  ·  {self.combate['rival']} os ha ganado"
        guardado = self.guardar_historia_online(n)
        if self.online == "anfitrion" and self.cuenta_para(n, self.historia_invitado):
            self.historia_invitado = max(self.historia_invitado, n + 1)    # (lo mismo que guarda él)
        titulo = "¡Historia completada!" if n + 1 == len(EPISODIOS) else "¡Episodio superado!"
        return titulo, detalle + ("  ·  progreso guardado" if guardado else "  ·  aún no lo tenías: no cuenta")

    def texto_boton_otra(self):
        """El botón de seguir: Revancha, o en la historia Siguiente episodio / Reintentar."""
        if self.modo != "historia":
            return "Revancha  (R)"
        if not self.resultado_online.get("gano"):
            return "Reintentar  (R)"
        return "Siguiente  (R)" if self.datos_online["episodio"] + 1 < len(EPISODIOS) else "Repetir  (R)"

    def contar_online(self, gano, abandono=False):
        """Suma la partida a las estadísticas online (en 2 contra 2, abandonar no cuenta)."""
        o = self.progreso["online"]
        if self.modo in MODOS_RIVALES:
            o["ganadas" if gano else "perdidas"] += 1
        elif not abandono and self.modo != "historia":   # (la historia guarda su progreso aparte)
            o["equipo_ganadas" if gano else "equipo_perdidas"] += 1
        guardar_progreso(self.progreso)

    def dibujar_fin_online(self):
        """Cartel en medio de la arena con el resultado y los botones."""
        cv = self.canvas
        cv.delete("fin_online")
        self.botones_online = []
        r = self.resultado_online
        ancho, alto = 460, 262
        x0, y0 = CENTRO_X - ancho / 2, CENTRO_Y - alto / 2
        tags = ("fin_online",)
        rect_redondeado(cv, x0 + 5, y0 + 7, x0 + ancho + 5, y0 + alto + 7, 22, fill="#9b978c", outline="", tags=tags)
        rect_redondeado(cv, x0, y0, x0 + ancho, y0 + alto, 22, fill=COL_BLANCO, outline="#3c3e46", width=2, tags=tags)
        cv.create_text(CENTRO_X, y0 + 46, text=r["titulo"], fill=r["color"], font=(FUENTE, -32, "bold"), tags=tags)
        cv.create_text(CENTRO_X, y0 + 88, text=r["detalle"], fill=COL_TEXTO, font=(FUENTE, -17), tags=tags)
        o = self.progreso["online"]
        stats = (f"Online contra tu rival: {o['ganadas']} ganadas · {o['perdidas']} perdidas"
                 if self.modo in MODOS_RIVALES
                 else f"Online en equipo: {o['equipo_ganadas']} ganadas · {o['equipo_perdidas']} perdidas")
        cv.create_text(CENTRO_X, y0 + 118, text=stats, fill=COL_TEXTO_SUAVE, font=(FUENTE, -13), tags=tags)
        hay_revancha = self.con is not None and self.con.viva and not self.rival_fuera
        if not hay_revancha:
            estado = ("Tu rival" if self.modo in MODOS_RIVALES else "Tu compañero") + " se ha ido: no se puede seguir"
        elif self.quiero_revancha:
            estado = f"Esperando a {self.rival()}..."
        elif self.quiere_revancha:
            estado = f"¡{self.rival()} quiere seguir!"
        else:
            estado = "¿Otra? Tenéis que pulsarlo los dos"
        cv.create_text(CENTRO_X, y0 + 150, text=estado, fill=COL_AZUL, font=(FUENTE, -15, "bold"), tags=tags)
        yb0, yb1 = y0 + 180, y0 + 234
        if hay_revancha:
            self.boton((x0 + 26, yb0, CENTRO_X - 8, yb1), self.texto_boton_otra(), self.pedir_revancha, principal=True,
                       activo=not self.quiero_revancha, tags=tags)
            self.boton((CENTRO_X + 8, yb0, x0 + ancho - 26, yb1), "Salir al menú", self.dejar_online, tags=tags)
        else:
            self.boton((CENTRO_X - 120, yb0, CENTRO_X + 120, yb1), "Salir al menú", self.dejar_online, tags=tags)
        cv.tag_raise("fin_online")

    def pedir_revancha(self):
        if self.con is None or not self.con.viva or self.rival_fuera or self.quiero_revancha:
            return
        self.quiero_revancha = True
        self.con.enviar("revancha")
        self.dibujar_fin_online()
        self.mirar_revancha()

    def mirar_revancha(self):
        """Si los dos quieren, el anfitrión vuelve a empezar (con las mismas reglas)."""
        if self.quiero_revancha and self.quiere_revancha and self.online == "anfitrion":
            if self.modo == "historia" and self.resultado_online.get("gano"):
                n = self.datos_online["episodio"]
                self.reglas["episodio"] = min(n + 1, len(EPISODIOS) - 1)   # el siguiente episodio
            self.empezar_online()

    def dejar_online(self, aviso=""):
        """Cierra la conexión y vuelve al menú normal del juego."""
        con, self.con = self.con, None
        if con is not None:
            con.cerrar()
        self.online = None
        self.datos_online = None
        self.resultado_online = None
        self.color_invitado = None
        self.teclas_remotas = set()
        self.eventos = []
        self.canvas.configure(cursor="")
        self.aviso_online = aviso
        guardar_progreso(self.progreso)
        self.mostrar_menu()


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    Juego().ejecutar()