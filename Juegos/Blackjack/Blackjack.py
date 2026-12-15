# -*- coding: utf-8 -*-
"""Blackjack (las 21) con fichas de juguete. No se usa dinero real.

Se abre con:  python3 blackjack.py --usuario NOMBRE
Solo usa Python 3 y tkinter. Todo se dibuja con formas en un Canvas.

Reglas: gana quien se acerque más a 21 sin pasarse. El crupier se planta con 17.
Blackjack (As + figura) paga 3 a 2. Se puede doblar con las dos primeras cartas.
Teclas: 1-4 fichas, Borrar, Enter = repartir; P = pedir, S = plantarse, D = doblar.
Esc (o el botón Pausa) para parar el juego cuando quieras; desde ahí puedes salir.
Si sales a mitad de mano, no pierdes la apuesta.

Se ven dos manos:
  - la del crupier (llega desde arriba): reparte, da la vuelta a su carta y se lleva las fichas que pierdes;
  - la tuya (llega desde abajo): lanza tus fichas a la mesa, las recoge cuando ganas y hace gestos
    (golpea la mesa para pedir, pasa la mano sobre las cartas para plantarte).
Tú hablas con un bocadillo: "¡Reparte!", "¡Carta!", "¡Me planto!", "¡Doblo!".

El progreso se guarda en partidas/NOMBRE.json (dentro de la clave "blackjack",
sin tocar lo que guardan los otros juegos).
"""

import json
import math
import os
import random
import re
import sys
import tkinter as tk

# ------------------------------------------------------------------ constantes
ANCHO, ALTO = 820, 620
PASO_MS = 1000 // 60                   # 60 pasos por segundo
FUENTE = "Helvetica"

FIELTRO = "#0f6b3f"
FIELTRO_OSC = "#0b5632"
MADERA = "#4a2a14"
BLANCO = "#f8f8f2"
DORADO = "#ffd24a"
ROJO = "#d93b3b"
VERDE = "#58e08a"
AZUL = "#3a7bd5"
AZUL_ENC = "#5b95e8"
GRIS = "#6c7a73"
TEXTO_SUAVE = "#bfe3cd"
PIEL = "#f1c9a0"
PIEL_BORDE = "#c79a70"

FICHAS_INICIALES = 500
VALORES_FICHA = [10, 20, 50, 100]
COLOR_FICHA = {10: "#2f7de0", 20: "#c0392b", 50: "#2f9e5b", 100: "#2b2b36"}
BARAJAS = 4                            # barajas en el mazo
CARTA_W, CARTA_H = 72, 104
CX = ANCHO / 2 - 40                    # centro de la mesa
MAZO_POS = (700, 110)
CENTRO_MAZO = (MAZO_POS[0] + CARTA_W / 2, MAZO_POS[1] + CARTA_H / 2)
Y_CRUPIER, Y_JUGADOR = 110, 340
Y_CONTROLES = 545
Y_FICHAS = Y_CONTROLES + 12            # la fila de fichas para elegir
X_FICHAS = 130                         # primera ficha de la fila (cada una a 78 de la anterior)

# las manos: de dónde sale la manga, dónde se esconde la mano y hasta dónde llega con una carta
ORIGEN_C, REPOSO_C = (CX + 120, -80), (CX + 120, -30)          # crupier (desde arriba)
ORIGEN_J, REPOSO_J = (CX, ALTO + 90), (CX, ALTO + 35)          # jugador (desde abajo)
ALCANCE = 390
AGARRE = 16                            # la mano sujeta la carta por arriba

# las fichas apostadas en la mesa: una columna por valor
PILA_X, PILA_Y = 690, 430
COL_X = {10: -66, 20: -22, 50: 22, 100: 66}
R_FICHA = 20

RANGOS = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
PALOS = ["♠", "♥", "♦", "♣"]
ROJOS = ("♥", "♦")

# ------------------------------------------------------------------ datos y guardado
CLAVE = "blackjack"                    # dónde guarda este juego en partidas/NOMBRE.json
STATS_INICIAL = {"fichas": FICHAS_INICIALES, "record": FICHAS_INICIALES, "manos": 0,
                 "ganadas": 0, "blackjacks": 0, "reinicios": 0}


def leer_usuario():
    """El nombre que manda el lanzador con --usuario (si no llega, 'invitado')."""
    args = sys.argv[1:]
    for i, a in enumerate(args):
        if a == "--usuario" and i + 1 < len(args) and args[i + 1].strip():
            return args[i + 1].strip()
        if a.startswith("--usuario=") and a.split("=", 1)[1].strip():
            return a.split("=", 1)[1].strip()
    return "invitado"


def ruta_guardado(usuario):
    carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "partidas")
    nombre = re.sub(r"[^A-Za-z0-9_\-]", "_", usuario)[:40] or "invitado"
    return carpeta, os.path.join(carpeta, nombre + ".json")


def leer_json(ruta):
    """El archivo entero del usuario (con los datos de todos los juegos) o {}."""
    try:
        with open(ruta, encoding="utf-8") as f:
            datos = json.load(f)
        return datos if isinstance(datos, dict) else {}
    except (OSError, ValueError):
        return {}                                      # sin partida guardada


def cargar_stats(usuario):
    stats = dict(STATS_INICIAL)
    propios = leer_json(ruta_guardado(usuario)[1]).get(CLAVE)
    if isinstance(propios, dict):
        for clave in STATS_INICIAL:
            v = propios.get(clave)
            if type(v) is int and v >= 0:
                stats[clave] = v
    stats["record"] = max(stats["record"], stats["fichas"])
    return stats


def guardar_stats(usuario, stats):
    """Guarda de forma atómica (.tmp + os.replace) y respeta los datos de otros juegos."""
    carpeta, destino = ruta_guardado(usuario)
    tmp = destino + ".tmp"
    try:
        todo = leer_json(destino)
        todo[CLAVE] = stats
        os.makedirs(carpeta, exist_ok=True)
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(todo, f, ensure_ascii=False, indent=2)
        os.replace(tmp, destino)
        return True
    except OSError as error:
        print("No se pudo guardar la partida:", error, file=sys.stderr)
        try:
            os.remove(tmp)
        except OSError:
            pass
        return False


# ------------------------------------------------------------------ utilidades
def nuevo_mazo():
    mazo = [(r, p) for _ in range(BARAJAS) for r in RANGOS for p in PALOS]
    random.shuffle(mazo)
    return mazo


def valor_carta(rango):
    if rango == "A":
        return 11
    return 10 if rango in ("J", "Q", "K") else int(rango)


def total_mano(cartas):
    """(total, es_blando): los ases valen 11 mientras no te pases."""
    total = sum(valor_carta(r) for r, _ in cartas)
    ases = sum(1 for r, _ in cartas if r == "A")
    while total > 21 and ases:
        total -= 10
        ases -= 1
    return total, ases > 0 and total <= 21


def es_blackjack(cartas):
    return len(cartas) == 2 and total_mano(cartas)[0] == 21


def desglosar(cantidad):
    """Las fichas que hacen falta para pagar una cantidad (de las más grandes a las más pequeñas)."""
    fichas = []
    for v in sorted(VALORES_FICHA, reverse=True):
        while cantidad >= v:
            fichas.append(v)
            cantidad -= v
    return fichas


def pos_ficha_fila(valor):
    """Dónde está en la fila de abajo la ficha de ese valor."""
    return X_FICHAS + VALORES_FICHA.index(valor) * 78, Y_FICHAS


def redondo(c, x0, y0, x1, y1, r, **kw):
    pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
           x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
    return c.create_polygon(pts, smooth=True, **kw)


def limitar_alcance(origen, punto, alcance=ALCANCE):
    """Acerca el punto al origen si queda demasiado lejos para llegar con la mano."""
    dx, dy = punto[0] - origen[0], punto[1] - origen[1]
    d = math.hypot(dx, dy)
    if d <= alcance:
        return punto
    return origen[0] + dx / d * alcance, origen[1] + dy / d * alcance


def paso(a, hacer=None, hasta=None, vel=1.0):
    """Un paso de una tarea de una mano: ir a 'a' (punto o función que da el punto), hacer algo al
    llegar y, si hace falta, esperar a que se cumpla 'hasta'."""
    return {"a": a, "hacer": hacer, "hasta": hasta, "vel": vel, "llegado": False}


class Mano:
    """Una mano con su manga que hace tareas (listas de pasos). Sin tareas, se esconde en su reposo."""

    def __init__(self, origen, reposo, manga):
        self.origen, self.reposo, self.manga = origen, reposo, manga
        self.x, self.y = float(reposo[0]), float(reposo[1])
        self.cola = []                     # tareas que esperan
        self.pasos = []                    # la tarea de ahora

    def ocupada(self):
        return bool(self.pasos or self.cola)

    def anadir(self, pasos):
        self.cola.append(pasos)

    def cancelar(self):
        self.cola, self.pasos = [], []

    def mover(self, objetivo, vel=1.0):
        """Acerca la mano al objetivo (suave). True cuando ya ha llegado."""
        dx, dy = objetivo[0] - self.x, objetivo[1] - self.y
        d = math.hypot(dx, dy)
        salto = max(3.0 * vel, d * 0.2)
        if d <= salto:
            self.x, self.y = float(objetivo[0]), float(objetivo[1])
            return True
        self.x += dx / d * salto
        self.y += dy / d * salto
        return False

    def actualizar(self):
        if not self.pasos and self.cola:
            self.pasos = self.cola.pop(0)
        if not self.pasos:
            self.mover(self.reposo)
            return
        p = self.pasos[0]
        if not p["llegado"]:
            objetivo = p["a"]() if callable(p["a"]) else p["a"]
            if self.mover(objetivo, p["vel"]):
                p["llegado"] = True
                if p["hacer"]:
                    p["hacer"]()
        if p["llegado"] and (p["hasta"] is None or p["hasta"]()):
            self.pasos.pop(0)


# ------------------------------------------------------------------ el juego
class Juego:
    def __init__(self, usuario):
        self.usuario = usuario
        self.stats = cargar_stats(usuario)
        self.guardado_ok = True
        self.root = tk.Tk()
        self.root.title(f"Blackjack - {usuario}")
        self.root.resizable(False, False)
        self.lienzo = tk.Canvas(self.root, width=ANCHO, height=ALTO, bg=MADERA, highlightthickness=0)
        self.lienzo.pack()
        self.botones = []                      # (x0, y0, x1, y1, accion)
        self.raton = (-1, -1)
        self.mazo = nuevo_mazo()
        self.apuesta = 0
        self.jugador = []                      # cada carta: dict con rango, palo, x, y, tx, ty, oculta...
        self.crupier = []
        self.pila = []                         # las fichas de la mesa (o que lleva una mano)
        self.apostadas = []                    # los valores de las fichas que has apostado (sin animar)
        self.mano_c = Mano(ORIGEN_C, REPOSO_C, "#22222e")      # la mano del crupier
        self.mano_j = Mano(ORIGEN_J, REPOSO_J, "#3a5ea8")      # tu mano
        self.voltear = None                    # la carta que el crupier está dando la vuelta
        self.dialogo = None                    # lo que dices ahora: [texto, pasos que quedan]
        self.espera = 0
        self.t = 0                             # pasos desde que se abrió el juego
        self.pausa = False
        self.estado = "apuesta"    # apuesta, repartiendo, turno, pidiendo, doblando, crupier, resultado
        self.mensaje = ""
        self.color_mensaje = BLANCO
        self.premio = 0
        self.puede_doblar = False

        self.root.protocol("WM_DELETE_WINDOW", self.salir)
        self.root.bind("<Key>", self.tecla)
        self.lienzo.bind("<Button-1>", self.clic)
        self.lienzo.bind("<Motion>", self.mover)
        self.paso()

    # ---------------------------------------------------------- reglas
    def sacar(self, oculta=False, para="jugador"):
        rango, palo = self.mazo.pop()
        carta = {"rango": rango, "palo": palo, "x": float(MAZO_POS[0]), "y": float(MAZO_POS[1]),
                 "tx": 0.0, "ty": 0.0, "oculta": oculta, "agarrada": False, "giro": None}
        (self.jugador if para == "jugador" else self.crupier).append(carta)
        self.colocar(self.jugador, Y_JUGADOR)
        self.colocar(self.crupier, Y_CRUPIER)
        return carta

    def colocar(self, mano, y):
        """Calcula dónde debe ir cada carta de una mano (centradas)."""
        if not mano:
            return
        paso_x = min(CARTA_W + 12, 520 // max(1, len(mano)))
        ancho = paso_x * (len(mano) - 1) + CARTA_W
        x0 = CX - ancho / 2
        for i, carta in enumerate(mano):
            carta["tx"], carta["ty"] = x0 + paso_x * i, y

    def cartas(self, mano):
        return [(c["rango"], c["palo"]) for c in mano]

    def decir(self, texto):
        self.dialogo = [texto, 110]

    def apostar(self, valor):
        if self.estado == "apuesta" and self.apuesta + valor <= self.stats["fichas"]:
            self.apuesta += valor
            self.apostadas.append(valor)
            self.mano_j.anadir(self.tarea_poner([valor], pos_ficha_fila(valor)))

    def borrar_apuesta(self):
        if self.estado != "apuesta" or self.apuesta <= 0:
            return
        self.apuesta = 0
        self.apostadas = []
        self.mano_j.cancelar()
        self.pila = [c for c in self.pila if not c["agarrada"]]       # la ficha que llevaba en la mano
        if self.pila:
            self.decir("Quito mis fichas")
            self.mano_j.anadir(self.tarea_barrer(self.mano_j, (PILA_X - 100, ALTO + 50)))

    def repartir(self):
        if self.estado != "apuesta" or self.apuesta <= 0:
            return
        self.decir("¡Reparte!")
        self.fichas_ya()
        self.stats["fichas"] -= self.apuesta
        if len(self.mazo) < 52:
            self.mazo = nuevo_mazo()           # mazo nuevo cuando quedan pocas cartas
        self.jugador, self.crupier = [], []
        for para, oculta in (("jugador", False), ("crupier", False), ("jugador", False), ("crupier", True)):
            self.mano_c.anadir(self.tarea_repartir(para, oculta))
        self.mensaje = ""
        self.premio = 0
        self.estado = "repartiendo"

    def pedir(self):
        if self.estado != "turno":
            return
        self.decir("¡Carta!")
        self.mano_j.anadir(self.tarea_golpe())
        self.puede_doblar = False
        self.mano_c.anadir(self.tarea_repartir("jugador", False))
        self.estado = "pidiendo"

    def plantarse(self):
        if self.estado == "turno":
            self.decir("¡Me planto!")
            self.mano_j.anadir(self.tarea_plantarse())
            self.pasar_al_crupier()

    def pasar_al_crupier(self):
        self.puede_doblar = False
        self.estado = "crupier"
        self.espera = 30
        oculta = next((c for c in self.crupier if c["oculta"]), None)
        if oculta is not None:                 # el crupier da la vuelta a su carta
            self.mano_c.anadir(self.tarea_voltear(oculta))

    def doblar(self):
        if self.estado != "turno" or not self.puede_doblar or self.stats["fichas"] < self.apuesta:
            return
        self.decir("¡Doblo!")
        self.mano_j.anadir(self.tarea_poner(desglosar(self.apuesta), (CX, Y_FICHAS)))
        self.stats["fichas"] -= self.apuesta
        self.apuesta *= 2
        self.puede_doblar = False
        self.mano_c.anadir(self.tarea_repartir("jugador", False))
        self.estado = "doblando"

    def terminar(self, texto, perdida=False, devuelve=0, color=None):
        """Cierra la mano: 'devuelve' son las fichas que vuelven al jugador (apuesta incluida)."""
        self.estado = "resultado"
        self.mano_c.cancelar()
        self.voltear = None
        for c in self.crupier + self.jugador:
            c["agarrada"] = False
        for c in self.crupier:
            c["oculta"], c["giro"] = False, None
        self.stats["fichas"] += devuelve
        self.premio = devuelve - self.apuesta
        self.stats["manos"] += 1
        if devuelve > self.apuesta:
            self.stats["ganadas"] += 1
        self.stats["record"] = max(self.stats["record"], self.stats["fichas"])
        self.mensaje = texto
        self.color_mensaje = color or (ROJO if perdida else (VERDE if self.premio > 0 else DORADO))
        self.guardado_ok = guardar_stats(self.usuario, self.stats)
        self.mover_fichas_final(devuelve)

    def mover_fichas_final(self, devuelve):
        """Si pierdes, el crupier se lleva las fichas; si no, el banco paga y las recoges tú."""
        if devuelve == 0:
            if self.pila:
                self.mano_c.anadir(self.tarea_barrer(self.mano_c, (PILA_X, -50)))
            return
        for v in desglosar(devuelve - self.apuesta):                   # el banco paga: llegan desde arriba
            self.pila.append({"v": v, "x": PILA_X + COL_X[v], "y": -30.0, "tx": 0.0, "ty": 0.0,
                              "agarrada": False, "ox": 0.0, "oy": 0.0, "mano": None})
        self.reasignar_fichas()
        self.mano_j.anadir(self.tarea_barrer(self.mano_j, (PILA_X - 100, ALTO + 50)))

    def fichas_ya(self):
        """Al dar a Repartir, las fichas que aún se estaban lanzando quedan puestas al momento
        y tu mano desaparece."""
        self.mano_j.cancelar()
        self.mano_j.x, self.mano_j.y = float(REPOSO_J[0]), float(REPOSO_J[1])
        self.pila = [{"v": v, "x": 0.0, "y": 0.0, "tx": 0.0, "ty": 0.0, "agarrada": False,
                      "ox": 0.0, "oy": 0.0, "mano": None} for v in self.apostadas]
        self.reasignar_fichas()
        for f in self.pila:
            f["x"], f["y"] = f["tx"], f["ty"]

    def resolver(self):
        tj = total_mano(self.cartas(self.jugador))[0]
        tc = total_mano(self.cartas(self.crupier))[0]
        if tc > 21:
            self.terminar("El crupier se pasa. ¡Ganas!", devuelve=self.apuesta * 2)
        elif tj > tc:
            self.terminar("¡Ganas!", devuelve=self.apuesta * 2)
        elif tj == tc:
            self.terminar("Empate: recuperas tu apuesta", devuelve=self.apuesta)
        else:
            self.terminar("Gana el crupier", perdida=True)

    def comprobar_blackjacks(self):
        bj_j = es_blackjack(self.cartas(self.jugador))
        bj_c = es_blackjack(self.cartas(self.crupier))
        if bj_j and bj_c:
            self.terminar("Los dos tenéis blackjack: empate", devuelve=self.apuesta)
        elif bj_j:
            self.stats["blackjacks"] += 1
            self.terminar("¡BLACKJACK!", devuelve=self.apuesta + self.apuesta * 3 // 2, color=DORADO)
        elif bj_c:
            self.terminar("El crupier tiene blackjack", perdida=True)
        else:
            self.puede_doblar = True
            self.estado = "turno"

    def nueva_mano(self):
        if self.estado != "resultado":
            return
        self.apuesta = 0
        self.jugador, self.crupier, self.pila, self.apostadas = [], [], [], []
        self.mano_c.cancelar()
        self.mano_j.cancelar()
        self.voltear = self.dialogo = None
        self.mensaje = ""
        self.estado = "apuesta"

    def reiniciar_fichas(self):
        if self.estado == "apuesta" and self.stats["fichas"] < VALORES_FICHA[0]:
            self.stats["fichas"] = FICHAS_INICIALES
            self.stats["reinicios"] += 1
            self.apuesta = 0
            self.guardado_ok = guardar_stats(self.usuario, self.stats)

    def alternar_pausa(self):
        self.pausa = not self.pausa

    # ---------------------------------------------------------- tareas de las manos
    def punto_entrega(self, carta):
        """Dónde suelta la carta: lo más cerca posible de su sitio sin estirar demasiado el brazo."""
        destino = (carta["tx"] + CARTA_W / 2, carta["ty"] + AGARRE)
        return limitar_alcance(ORIGEN_C, destino)

    def tarea_repartir(self, para, oculta):
        """El crupier coge la carta de arriba del mazo, la lleva a la mesa y la suelta."""
        caja = {}

        def coger():
            caja["c"] = self.sacar(oculta, para)
            caja["c"]["agarrada"] = True

        def soltar():
            caja["c"]["agarrada"] = False

        return [paso(CENTRO_MAZO, coger), paso(lambda: self.punto_entrega(caja["c"]), soltar)]

    def tarea_voltear(self, carta):
        def empezar():
            self.voltear = {"carta": carta, "t": 0.0}

        return [paso((carta["tx"] + CARTA_W / 2, carta["ty"] + AGARRE), empezar,
                     hasta=lambda: self.voltear is None)]

    def tarea_poner(self, valores, desde):
        """Tu mano coge fichas de la fila de abajo y las lanza sobre la mesa."""
        caja = []

        def coger():
            for i, v in enumerate(valores):
                ficha = {"v": v, "x": self.mano_j.x, "y": self.mano_j.y, "tx": 0.0, "ty": 0.0,
                         "agarrada": True, "ox": i * 3.0 - len(valores) * 1.5, "oy": 8.0 - i * 4,
                         "mano": self.mano_j}
                caja.append(ficha)
                self.pila.append(ficha)

        def soltar():
            for ficha in caja:
                ficha["agarrada"] = False
            self.reasignar_fichas()

        return [paso(desde, coger), paso((PILA_X, PILA_Y - 50), soltar, vel=1.3)]

    def tarea_barrer(self, mano, destino):
        """Una mano se lleva todas las fichas de la mesa hasta fuera de la pantalla."""
        def agarrar():
            for ficha in self.pila:
                ficha["agarrada"], ficha["mano"] = True, mano
                ficha["ox"], ficha["oy"] = ficha["x"] - mano.x, ficha["y"] - mano.y

        def soltar():
            self.pila = []

        return [paso((PILA_X, PILA_Y - 10), agarrar), paso(destino, soltar, vel=1.3)]

    def tarea_golpe(self):
        """Pedir carta: dos golpecitos en la mesa."""
        x, y = CX + 150, Y_JUGADOR + CARTA_H + 8
        return [paso((x, y)), paso((x, y + 12), vel=2.2), paso((x, y), vel=2.2),
                paso((x, y + 12), vel=2.2), paso((x, y), vel=2.2)]

    def tarea_plantarse(self):
        """Plantarse: la mano pasa plana por encima de las cartas."""
        y = Y_JUGADOR + 60
        return [paso((CX - 110, y)), paso((CX + 110, y), vel=1.6), paso((CX - 110, y), vel=1.6)]

    def reasignar_fichas(self):
        """Reparte las fichas sueltas en columnas, una por valor, unas encima de otras."""
        altura = {}
        for f in self.pila:
            if f["agarrada"]:
                continue
            n = altura.get(f["v"], 0)
            altura[f["v"]] = n + 1
            f["tx"], f["ty"] = PILA_X + COL_X[f["v"]], PILA_Y - min(n, 16) * 4

    # ---------------------------------------------------------- lógica (un paso)
    def actualizar(self):
        self.t += 1
        self.mover_cartas()
        self.mover_fichas()
        self.mano_c.actualizar()
        self.mano_j.actualizar()
        self.paso_voltear()
        if self.dialogo:
            self.dialogo[1] -= 1
            if self.dialogo[1] <= 0:
                self.dialogo = None
        self.actualizar_estado()

    def mover_cartas(self):
        for carta in self.jugador + self.crupier:
            if carta["agarrada"]:                      # va en la mano del crupier
                carta["x"] = self.mano_c.x - CARTA_W / 2
                carta["y"] = self.mano_c.y - AGARRE
            else:
                carta["x"] += (carta["tx"] - carta["x"]) * 0.22
                carta["y"] += (carta["ty"] - carta["y"]) * 0.22

    def mover_fichas(self):
        for f in self.pila:
            if f["agarrada"]:
                f["x"], f["y"] = f["mano"].x + f["ox"], f["mano"].y + f["oy"]
            else:
                f["x"] += (f["tx"] - f["x"]) * 0.28
                f["y"] += (f["ty"] - f["y"]) * 0.28

    def paso_voltear(self):
        v = self.voltear
        if v is None:
            return
        c = v["carta"]
        v["t"] += 1 / 18
        c["giro"] = min(1.0, v["t"])
        if v["t"] >= 0.5:
            c["oculta"] = False
        if v["t"] >= 1.0:
            c["giro"] = None
            self.voltear = None

    def ocupado(self):
        """True mientras el crupier reparte o gira una carta, o alguna carta aún se está moviendo."""
        if self.mano_c.ocupada() or self.voltear:
            return True
        return any(c["agarrada"] or abs(c["x"] - c["tx"]) > 1.5 or abs(c["y"] - c["ty"]) > 1.5
                   for c in self.jugador + self.crupier)

    def actualizar_estado(self):
        if self.estado == "repartiendo":
            if not self.ocupado():
                self.comprobar_blackjacks()
        elif self.estado in ("pidiendo", "doblando"):
            if not self.ocupado():
                self.tras_pedir()
        elif self.estado == "crupier":
            self.turno_crupier()

    def tras_pedir(self):
        total = total_mano(self.cartas(self.jugador))[0]
        if total > 21:
            self.terminar("Te pasas de 21", perdida=True)
        elif total == 21 or self.estado == "doblando":
            self.pasar_al_crupier()
        else:
            self.estado = "turno"

    def turno_crupier(self):
        if self.ocupado():
            return
        self.espera -= 1
        if self.espera > 0:
            return
        if total_mano(self.cartas(self.crupier))[0] < 17:
            self.mano_c.anadir(self.tarea_repartir("crupier", False))
            self.espera = 20
        else:
            self.resolver()

    # ---------------------------------------------------------- entradas
    def tecla(self, e):
        k = e.keysym.lower()
        if k == "escape":
            self.alternar_pausa()
            return
        if self.pausa:
            if k in ("return", "space"):
                self.alternar_pausa()
            elif k == "q":
                self.salir()
            return
        if self.estado == "apuesta":
            if k in ("1", "2", "3", "4"):
                self.apostar(VALORES_FICHA[int(k) - 1])
            elif k in ("backspace", "delete", "b"):
                self.borrar_apuesta()
            elif k in ("return", "space"):
                self.repartir()
        elif self.estado == "turno":
            if k in ("p", "h"):
                self.pedir()
            elif k in ("s", "space"):
                self.plantarse()
            elif k == "d":
                self.doblar()
        elif self.estado == "resultado" and k in ("return", "space"):
            self.nueva_mano()

    def mover(self, e):
        self.raton = (e.x, e.y)

    def clic(self, e):
        for x0, y0, x1, y1, accion in self.botones:
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                accion()
                return

    # ---------------------------------------------------------- dibujo
    def boton(self, x0, y0, x1, y1, texto, accion, color=AZUL, hover=AZUL_ENC, activo=True, tam=13):
        c = self.lienzo
        encima = activo and x0 <= self.raton[0] <= x1 and y0 <= self.raton[1] <= y1
        col = (hover if encima else color) if activo else "#44514b"
        redondo(c, x0 + 2, y0 + 4, x1 + 2, y1 + 4, 14, fill="#07241a", outline="")
        redondo(c, x0, y0, x1, y1, 14, fill=col, outline=BLANCO if activo else GRIS, width=2)
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=texto, fill="white" if activo else "#8a968f",
                      font=(FUENTE, tam, "bold"))
        if activo:
            self.botones.append((x0, y0, x1, y1, accion))

    def ficha(self, x, y, valor, r=28, activa=True):
        c = self.lienzo
        col = COLOR_FICHA[valor]
        encima = activa and (self.raton[0] - x) ** 2 + (self.raton[1] - y) ** 2 <= r * r
        c.create_oval(x - r + 2, y - r + 4, x + r + 2, y + r + 4, fill="#07241a", outline="")
        c.create_oval(x - r, y - r - (3 if encima else 0), x + r, y + r - (3 if encima else 0),
                      fill=col if activa else "#44514b", outline=BLANCO, width=3)
        c.create_oval(x - r + 8, y - r + 8 - (3 if encima else 0), x + r - 8, y + r - 8 - (3 if encima else 0),
                      fill="", outline=BLANCO, width=2, dash=(4, 3))
        c.create_text(x, y - (3 if encima else 0), text=str(valor), fill="white", font=(FUENTE, 13, "bold"))
        if activa:
            self.botones.append((x - r, y - r, x + r, y + r, lambda v=valor: self.apostar(v)))

    def dibujar_carta(self, carta):
        c = self.lienzo
        x, y = carta["x"], carta["y"]
        f = 1.0 if carta["giro"] is None else max(0.04, abs(math.cos(math.pi * carta["giro"])))
        w = CARTA_W * f                                 # al girar, la carta se estrecha y se ensancha
        x0 = x + (CARTA_W - w) / 2
        r = min(8, w / 2)
        redondo(c, x0 + 3, y + 4, x0 + w + 3, y + CARTA_H + 4, r, fill="#07241a", outline="")
        if carta["oculta"]:
            redondo(c, x0, y, x0 + w, y + CARTA_H, r, fill="#2b4fa8", outline=BLANCO, width=2)
            if f > 0.7:
                redondo(c, x0 + 7, y + 7, x0 + w - 7, y + CARTA_H - 7, 5, fill="#3a64cc", outline="#9bb6f0")
                c.create_text(x0 + w / 2, y + CARTA_H / 2, text="21", fill="#cfe0ff", font=(FUENTE, 20, "bold"))
            return
        col = ROJO if carta["palo"] in ROJOS else "#1a1a22"
        redondo(c, x0, y, x0 + w, y + CARTA_H, r, fill=BLANCO, outline="#2a2a2a", width=2)
        if f <= 0.7:
            return
        c.create_text(x0 + 9, y + 15, text=carta["rango"], anchor="w", fill=col, font=(FUENTE, 15, "bold"))
        c.create_text(x0 + 10, y + 33, text=carta["palo"], anchor="w", fill=col, font=(FUENTE, 14))
        c.create_text(x0 + w / 2 + 4, y + CARTA_H / 2 + 8, text=carta["palo"], fill=col, font=(FUENTE, 32))
        c.create_text(x0 + w - 9, y + CARTA_H - 15, text=carta["rango"], anchor="e", fill=col,
                      font=(FUENTE, 15, "bold"))

    def dibujar_mesa(self):
        c = self.lienzo
        c.create_rectangle(0, 0, ANCHO, ALTO, fill=MADERA, outline="")
        redondo(c, 14, 14, ANCHO - 14, ALTO - 14, 60, fill=FIELTRO, outline="#2a1608", width=6)
        c.create_arc(110, 200, ANCHO - 110, 440, start=200, extent=140, style="arc",
                     outline="#2f9a68", width=3)
        for i, texto in enumerate(("BLACKJACK PAGA 3 A 2", "EL CRUPIER SE PLANTA CON 17")):
            c.create_text(312, 64 + i * 20, text=texto, anchor="w", fill="#2f9a68", font=(FUENTE, 11, "bold"))
        c.create_oval(PILA_X - 100, PILA_Y - 36, PILA_X + 100, PILA_Y + 30, outline="#2f9a68", width=2, dash=(6, 5))
        for i in range(4):                              # el mazo
            redondo(c, MAZO_POS[0] - i, MAZO_POS[1] - i, MAZO_POS[0] + CARTA_W - i, MAZO_POS[1] + CARTA_H - i,
                    8, fill="#2b4fa8", outline=BLANCO, width=2)

    def dibujar_fichas_mesa(self):
        c = self.lienzo
        for f in sorted(self.pila, key=lambda f: -f["y"]):      # las de abajo primero
            x, y, r = f["x"], f["y"], R_FICHA
            c.create_oval(x - r + 2, y - r + 3, x + r + 2, y + r + 3, fill="#07241a", outline="")
            c.create_oval(x - r, y - r, x + r, y + r, fill=COLOR_FICHA[f["v"]], outline=BLANCO, width=2)
            c.create_oval(x - r + 6, y - r + 6, x + r - 6, y + r - 6, fill="", outline=BLANCO, dash=(3, 3))
            c.create_text(x, y, text=str(f["v"]), fill="white", font=(FUENTE, 9, "bold"))

    def dibujar_mano(self, m):
        """Una mano con su manga: la manga sale de fuera de la pantalla y los dedos apuntan al lado contrario."""
        c = self.lienzo
        o = m.origen
        c.create_line(o[0], o[1], m.x, m.y, fill="#101018", width=27, capstyle="round")
        c.create_line(o[0], o[1], m.x, m.y, fill=m.manga, width=22, capstyle="round")
        ux, uy = o[0] - m.x, o[1] - m.y
        d = math.hypot(ux, uy) or 1.0
        ux, uy = ux / d, uy / d                                         # hacia la manga
        px, py = -uy, ux
        c.create_line(m.x + ux * 12, m.y + uy * 12, m.x + ux * 22, m.y + uy * 22, fill=BLANCO, width=25)
        c.create_oval(m.x - 12, m.y - 12, m.x + 12, m.y + 12, fill=PIEL, outline=PIEL_BORDE, width=2)
        for k in (-1.5, -0.5, 0.5, 1.5):                                 # los dedos
            fx, fy = m.x - ux * 13 + px * k * 5.5, m.y - uy * 13 + py * k * 5.5
            c.create_oval(fx - 3.4, fy - 3.4, fx + 3.4, fy + 3.4, fill=PIEL, outline=PIEL_BORDE)
        tx, ty = m.x + px * 13, m.y + py * 13                            # el pulgar
        c.create_oval(tx - 4, ty - 4, tx + 4, ty + 4, fill=PIEL, outline=PIEL_BORDE)

    def dibujar_totales(self):
        c = self.lienzo
        for mano, y, etiqueta in ((self.crupier, Y_CRUPIER + CARTA_H + 22, "Crupier"),
                                  (self.jugador, Y_JUGADOR + CARTA_H + 26, "Tú")):
            vistas = [x for x in mano if not x["agarrada"]]
            if not vistas:
                continue
            visibles = [(x["rango"], x["palo"]) for x in vistas if not x["oculta"]]
            total, blando = total_mano(visibles)
            texto = f"{etiqueta}: {total}" + (" (blando)" if blando and total < 21 else "")
            if any(x["oculta"] for x in vistas):
                texto += " + ?"
            col = ROJO if total > 21 else (DORADO if total == 21 else BLANCO)
            c.create_text(CX, y, text=texto, fill=col, font=(FUENTE, 15, "bold"))

    def dibujar_hud(self):
        c = self.lienzo
        s = self.stats
        redondo(c, 34, 30, 292, 100, 16, fill=FIELTRO_OSC, outline="#2f9a68", width=2)
        c.create_text(50, 52, text="FICHAS", anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10, "bold"))
        c.create_text(50, 80, text=str(s["fichas"]), anchor="w", fill=DORADO, font=(FUENTE, 24, "bold"))
        c.create_text(176, 52, text="APUESTA", anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10, "bold"))
        c.create_text(176, 80, text=str(self.apuesta), anchor="w", fill="white", font=(FUENTE, 24, "bold"))
        c.create_text(CX, 26, text=f"{self.usuario}  ·  manos {s['manos']}  ·  ganadas {s['ganadas']}"
                      f"  ·  récord {s['record']}", fill=TEXTO_SUAVE, font=(FUENTE, 10))
        if not self.guardado_ok:
            c.create_text(34, 116, text="No se ha podido guardar tu progreso", anchor="w", fill=ROJO,
                          font=(FUENTE, 10, "bold"))

    def dibujar_controles(self):
        c = self.lienzo
        y = Y_CONTROLES
        self.boton(ANCHO - 150, 26, ANCHO - 36, 60, "Pausa  [Esc]", self.alternar_pausa,
                   color="#7a5a3a", hover="#98714a", tam=11)
        if self.estado == "apuesta":
            s = self.stats["fichas"]
            if s < VALORES_FICHA[0] and self.apuesta == 0:
                c.create_text(CX, 500, text="Te has quedado sin fichas", fill=DORADO,
                              font=(FUENTE, 18, "bold"))
                self.boton(260, y - 8, 560, y + 38, f"Empezar de nuevo con {FICHAS_INICIALES} fichas",
                           self.reiniciar_fichas, color="#b8801f", hover="#d49a30", tam=13)
                return
            c.create_text(CX, 500, text="Elige tus fichas (teclas 1-4) y pulsa Repartir",
                          fill=TEXTO_SUAVE, font=(FUENTE, 12, "bold"))
            for v in VALORES_FICHA:
                x, yf = pos_ficha_fila(v)
                self.ficha(x, yf, v, activa=self.apuesta + v <= s)
            self.boton(450, y - 8, 560, y + 32, "Borrar", self.borrar_apuesta, color="#7a5a3a",
                       hover="#98714a", activo=self.apuesta > 0)
            self.boton(574, y - 8, 744, y + 32, "Repartir  [Enter]", self.repartir, color="#2f9e5b",
                       hover="#43b872", activo=self.apuesta > 0)
        elif self.estado in ("turno", "pidiendo", "doblando"):
            libre = self.estado == "turno"
            self.boton(90, y - 8, 290, y + 38, "Pedir carta  [P]", self.pedir, activo=libre)
            self.boton(310, y - 8, 510, y + 38, "Plantarse  [S]", self.plantarse, color="#c0392b",
                       hover="#e04c3c", activo=libre)
            puede = libre and self.puede_doblar and self.stats["fichas"] >= self.apuesta
            self.boton(530, y - 8, 730, y + 38, "Doblar  [D]", self.doblar, color="#b8801f", hover="#d49a30",
                       activo=puede)
        elif self.estado == "resultado":
            self.boton(300, y - 8, 520, y + 38, "Siguiente mano  [Enter]", self.nueva_mano,
                       color="#2f9e5b", hover="#43b872")

    def dibujar_dialogo(self):
        """Lo que dices, en un bocadillo con la colita hacia tus cartas."""
        if not self.dialogo or self.estado == "resultado":
            return
        c = self.lienzo
        texto = self.dialogo[0]
        mitad = 14 + len(texto) * 5.5
        redondo(c, CX - mitad, 254, CX + mitad, 298, 18, fill=BLANCO, outline="#2a2a2a", width=2)
        c.create_polygon(CX - 26, 296, CX - 6, 296, CX - 22, 320, fill=BLANCO, outline="#2a2a2a", width=2)
        c.create_line(CX - 24, 297, CX - 8, 297, fill=BLANCO, width=3)
        c.create_text(CX, 276, text=texto, fill="#1a1a22", font=(FUENTE, 15, "bold"))

    def dibujar_mensaje(self):
        if self.estado != "resultado":
            return
        c = self.lienzo
        extra = ""
        if self.premio > 0:
            extra = f"+{self.premio} fichas"
        elif self.premio < 0:
            extra = f"{self.premio} fichas"
        redondo(c, CX - 210, 258, CX + 210, 324, 20, fill="#06281a", outline=self.color_mensaje, width=3)
        c.create_text(CX, 282 if extra else 291, text=self.mensaje, fill=self.color_mensaje,
                      font=(FUENTE, 20, "bold"))
        if extra:
            c.create_text(CX, 308, text=extra, fill="white", font=(FUENTE, 13, "bold"))

    def dibujar_pausa(self):
        c = self.lienzo
        c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50", outline="")
        redondo(c, CX - 190, 200, CX + 190, 400, 24, fill="#06281a", outline=DORADO, width=3)
        c.create_text(CX, 240, text="PAUSA", fill=DORADO, font=(FUENTE, 28, "bold"))
        c.create_text(CX, 278, text="El juego está parado.\nSi sales a mitad de mano, recuperas tu apuesta.",
                      fill=TEXTO_SUAVE, font=(FUENTE, 11), justify="center")
        self.boton(CX - 150, 310, CX + 150, 350, "Continuar  [Esc]", self.alternar_pausa,
                   color="#2f9e5b", hover="#43b872")
        self.boton(CX - 150, 356, CX + 150, 394, "Guardar y salir  [Q]", self.salir,
                   color="#c0392b", hover="#e04c3c")

    def dibujar(self):
        c = self.lienzo
        c.delete("all")
        self.botones = []
        self.dibujar_mesa()
        for carta in self.crupier + self.jugador:
            self.dibujar_carta(carta)
        self.dibujar_fichas_mesa()
        if not self.pausa:
            self.dibujar_controles()
        self.dibujar_mano(self.mano_c)
        self.dibujar_mano(self.mano_j)
        self.dibujar_totales()
        self.dibujar_hud()
        self.dibujar_dialogo()
        self.dibujar_mensaje()
        if self.pausa:
            self.dibujar_pausa()

    # ---------------------------------------------------------- bucle y salida
    def paso(self):
        if not self.pausa:
            self.actualizar()
        self.dibujar()
        self.despues = self.root.after(PASO_MS, self.paso)

    def salir(self):
        try:
            self.root.after_cancel(self.despues)
        except (AttributeError, tk.TclError, ValueError):
            pass
        if self.estado not in ("apuesta", "resultado"):
            self.stats["fichas"] += self.apuesta       # mano a medias: se devuelve la apuesta
        guardar_stats(self.usuario, self.stats)
        self.root.destroy()

    def ejecutar(self):
        self.root.mainloop()


def main():
    Juego(leer_usuario()).ejecutar()


if __name__ == "__main__":
    main()