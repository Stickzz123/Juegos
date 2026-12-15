# -*- coding: utf-8 -*-
"""Blackjack (las 21) con fichas de juguete. No se usa dinero real.

Se abre con:  python3 blackjack.py --usuario NOMBRE
Solo usa Python 3 y tkinter. Todo se dibuja con formas en un Canvas.

Reglas: gana quien se acerque más a 21 sin pasarse. El crupier se planta con 17.
Blackjack (As + figura) paga 3 a 2. Se puede doblar con las dos primeras cartas.
Teclas: 1-4 fichas, Borrar, Enter = repartir; P = pedir, S = plantarse, D = doblar.
Esc (o el botón Pausa) para parar el juego cuando quieras; desde ahí puedes salir.
Si sales a mitad de mano, no pierdes la apuesta.
El crupier reparte con sus manos: coge cada carta del mazo y la lleva a la mesa.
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
ANCHO, ALTO = 820, 660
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
TRAJE = "#22222e"
CHALECO = "#7a1f2b"

FICHAS_INICIALES = 500
VALORES_FICHA = [10, 20, 50, 100]
COLOR_FICHA = {10: "#2f7de0", 20: "#c0392b", 50: "#2f9e5b", 100: "#2b2b36"}
BARAJAS = 4                            # barajas en el mazo
CARTA_W, CARTA_H = 72, 104
CX = ANCHO / 2 - 40                    # centro de la mesa
MAZO_POS = (560, 84)
CENTRO_MAZO = (MAZO_POS[0] + CARTA_W / 2, MAZO_POS[1] + CARTA_H / 2)
Y_CRUPIER, Y_JUGADOR = 190, 412

# el crupier: hombros, largo de los brazos y dónde descansan las manos
HOMBRO_D, HOMBRO_I = (CX + 85, 112), (CX - 85, 112)
LARGO_BRAZO = 100
ALCANCE = 170                          # hasta dónde llega con una carta antes de soltarla
REPOSO_D, REPOSO_I = (CX + 140, 176), (CX - 140, 176)
AGARRE = CARTA_H - 22                  # la mano sujeta la carta por abajo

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


def redondo(c, x0, y0, x1, y1, r, **kw):
    pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
           x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
    return c.create_polygon(pts, smooth=True, **kw)


def codo(hombro, mano, largo=LARGO_BRAZO):
    """Dónde queda el codo de un brazo de dos tramos iguales (el codo siempre cuelga hacia abajo)."""
    dx, dy = mano[0] - hombro[0], mano[1] - hombro[1]
    d = max(20.0, min(math.hypot(dx, dy), 2 * largo - 2))
    ang = math.atan2(dy, dx)
    mitad = d / 2
    alto = math.sqrt(max(0.0, largo * largo - mitad * mitad))
    puntos = []
    for lado in (1, -1):
        puntos.append((hombro[0] + math.cos(ang) * mitad - math.sin(ang) * alto * lado,
                       hombro[1] + math.sin(ang) * mitad + math.cos(ang) * alto * lado))
    return max(puntos, key=lambda p: p[1])


def limitar_alcance(hombro, punto, alcance=ALCANCE):
    """Acerca el punto al hombro si queda demasiado lejos para llegar con la mano."""
    dx, dy = punto[0] - hombro[0], punto[1] - hombro[1]
    d = math.hypot(dx, dy)
    if d <= alcance:
        return punto
    return hombro[0] + dx / d * alcance, hombro[1] + dy / d * alcance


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
        self.cola = []                         # cartas por repartir: (para quién, boca abajo)
        self.entrega = None                    # la carta que el crupier lleva ahora
        self.voltear = None                    # la carta que el crupier está dando la vuelta
        self.mano = [float(REPOSO_D[0]), float(REPOSO_D[1])]   # la mano derecha del crupier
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
        paso = min(CARTA_W + 12, 520 // max(1, len(mano)))
        ancho = paso * (len(mano) - 1) + CARTA_W
        x0 = CX - ancho / 2
        for i, carta in enumerate(mano):
            carta["tx"], carta["ty"] = x0 + paso * i, y

    def cartas(self, mano):
        return [(c["rango"], c["palo"]) for c in mano]

    def apostar(self, valor):
        if self.estado == "apuesta" and self.apuesta + valor <= self.stats["fichas"]:
            self.apuesta += valor

    def borrar_apuesta(self):
        if self.estado == "apuesta":
            self.apuesta = 0

    def repartir(self):
        if self.estado != "apuesta" or self.apuesta <= 0:
            return
        self.stats["fichas"] -= self.apuesta
        if len(self.mazo) < 52:
            self.mazo = nuevo_mazo()           # mazo nuevo cuando quedan pocas cartas
        self.jugador, self.crupier = [], []
        self.cola = [("jugador", False), ("crupier", False), ("jugador", False), ("crupier", True)]
        self.mensaje = ""
        self.premio = 0
        self.estado = "repartiendo"

    def pedir(self):
        if self.estado != "turno":
            return
        self.puede_doblar = False
        self.cola.append(("jugador", False))
        self.estado = "pidiendo"

    def plantarse(self):
        if self.estado == "turno":
            self.pasar_al_crupier()

    def pasar_al_crupier(self):
        self.puede_doblar = False
        self.estado = "crupier"
        self.espera = 30
        oculta = next((c for c in self.crupier if c["oculta"]), None)
        if oculta is not None:                 # el crupier da la vuelta a su carta
            self.voltear = {"carta": oculta, "fase": "ir", "t": 0.0}

    def doblar(self):
        if self.estado != "turno" or not self.puede_doblar or self.stats["fichas"] < self.apuesta:
            return
        self.stats["fichas"] -= self.apuesta
        self.apuesta *= 2
        self.puede_doblar = False
        self.cola.append(("jugador", False))
        self.estado = "doblando"

    def terminar(self, texto, perdida=False, devuelve=0, color=None):
        """Cierra la mano: 'devuelve' son las fichas que vuelven al jugador (apuesta incluida)."""
        self.estado = "resultado"
        self.cola, self.voltear = [], None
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
        self.jugador, self.crupier = [], []
        self.cola, self.entrega, self.voltear = [], None, None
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

    # ---------------------------------------------------------- lógica (un paso)
    def actualizar(self):
        self.t += 1
        self.mover_cartas()
        self.actualizar_brazo()
        self.actualizar_estado()

    def mover_cartas(self):
        for carta in self.jugador + self.crupier:
            if carta["agarrada"]:                      # va en la mano del crupier
                carta["x"] = self.mano[0] - CARTA_W / 2
                carta["y"] = self.mano[1] - AGARRE
            else:
                carta["x"] += (carta["tx"] - carta["x"]) * 0.22
                carta["y"] += (carta["ty"] - carta["y"]) * 0.22

    def ocupado(self):
        """True mientras el crupier reparte o gira una carta, o alguna carta aún se está moviendo."""
        if self.cola or self.entrega or self.voltear:
            return True
        return any(c["agarrada"] or abs(c["x"] - c["tx"]) > 1.5 or abs(c["y"] - c["ty"]) > 1.5
                   for c in self.jugador + self.crupier)

    def mover_mano(self, objetivo):
        """Acerca la mano del crupier al objetivo (suave). True cuando ya ha llegado."""
        dx, dy = objetivo[0] - self.mano[0], objetivo[1] - self.mano[1]
        d = math.hypot(dx, dy)
        paso = max(3.0, d * 0.2)
        if d <= paso:
            self.mano[0], self.mano[1] = objetivo[0], objetivo[1]
            return True
        self.mano[0] += dx / d * paso
        self.mano[1] += dy / d * paso
        return False

    def punto_entrega(self, carta):
        """Dónde suelta la carta: lo más cerca posible de su sitio sin estirar demasiado el brazo."""
        destino = (carta["tx"] + CARTA_W / 2, carta["ty"] + AGARRE)
        return limitar_alcance(HOMBRO_D, destino)

    def actualizar_brazo(self):
        if self.voltear is not None:
            self.paso_voltear()
        elif self.entrega is not None or self.cola:
            self.paso_entrega()
        else:
            self.mover_mano(REPOSO_D)

    def paso_entrega(self):
        e = self.entrega
        if e is None:
            para, oculta = self.cola.pop(0)
            e = self.entrega = {"fase": "ir", "para": para, "oculta": oculta, "carta": None}
        if e["fase"] == "ir":
            if self.mover_mano(CENTRO_MAZO):           # llega al mazo y coge la carta de arriba
                e["carta"] = self.sacar(e["oculta"], e["para"])
                e["carta"]["agarrada"] = True
                e["fase"] = "llevar"
        elif self.mover_mano(self.punto_entrega(e["carta"])):
            e["carta"]["agarrada"] = False             # la suelta y se desliza hasta su sitio
            self.entrega = None

    def paso_voltear(self):
        v = self.voltear
        c = v["carta"]
        if v["fase"] == "ir":
            if self.mover_mano((c["tx"] + CARTA_W / 2, c["ty"] + AGARRE)):
                v["fase"] = "girar"
        else:
            v["t"] += 1 / 18
            c["giro"] = min(1.0, v["t"])
            if v["t"] >= 0.5:
                c["oculta"] = False
            if v["t"] >= 1.0:
                c["giro"] = None
                self.voltear = None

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
            self.cola.append(("crupier", False))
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
        c.create_arc(110, 240, ANCHO - 110, 500, start=200, extent=140, style="arc",
                     outline="#2f9a68", width=3)
        c.create_text(CX, 352, text="BLACKJACK PAGA 3 A 2  ·  EL CRUPIER SE PLANTA CON 17",
                      fill="#2f9a68", font=(FUENTE, 11, "bold"))
        for i in range(4):                              # el mazo
            redondo(c, MAZO_POS[0] - i, MAZO_POS[1] - i, MAZO_POS[0] + CARTA_W - i, MAZO_POS[1] + CARTA_H - i,
                    8, fill="#2b4fa8", outline=BLANCO, width=2)

    def dibujar_cuerpo(self):
        """El crupier: traje, camisa, chaleco, corbatín y cara (los ojos siguen a su mano)."""
        c, cx = self.lienzo, CX
        redondo(c, cx - 105, 98, cx + 105, 190, 34, fill=TRAJE, outline="#101018", width=3)
        c.create_polygon(cx - 26, 100, cx + 26, 100, cx, 166, fill=BLANCO, outline="#cfcfc6")
        for lado in (-1, 1):
            c.create_polygon(cx + 26 * lado, 100, cx, 166, cx + 46 * lado, 190, cx + 72 * lado, 120,
                             fill=CHALECO, outline="#4d1019")
        for y in (142, 162):
            c.create_oval(cx - 3, y - 3, cx + 3, y + 3, fill=DORADO, outline="")
        c.create_rectangle(cx - 9, 84, cx + 9, 104, fill=PIEL, outline="")           # cuello
        for lado in (-1, 1):                                                          # corbatín
            c.create_polygon(cx, 108, cx + 18 * lado, 99, cx + 18 * lado, 117, fill=ROJO, outline="#8a1f1f")
        c.create_oval(cx - 4, 104, cx + 4, 112, fill="#8a1f1f", outline="")
        for lado in (-1, 1):                                                          # orejas
            c.create_oval(cx + 23 * lado - 5, 61, cx + 23 * lado + 5, 75, fill=PIEL, outline="#c79a70")
        c.create_oval(cx - 27, 38, cx + 27, 92, fill=PIEL, outline="#c79a70", width=2)  # cabeza
        c.create_arc(cx - 29, 38, cx + 29, 80, start=0, extent=180, fill="#2f9e5b", outline="#1d6b3c", width=2)
        c.create_polygon(cx - 34, 59, cx + 34, 59, cx + 30, 66, cx - 30, 66, fill="#1d6b3c", outline="")
        mx = max(-2.0, min(2.0, (self.mano[0] - cx) / 40))
        my = max(-1.5, min(2.0, (self.mano[1] - 70) / 60))
        for lado in (-1, 1):                                                          # ojos
            ox = cx + 10 * lado
            c.create_oval(ox - 5, 69, ox + 5, 80, fill="white", outline="#555555")
            c.create_oval(ox - 2 + mx, 72 + my, ox + 2 + mx, 77 + my, fill="#222222", outline="")
        c.create_oval(cx - 11, 80, cx - 1, 85, fill="#4a2a14", outline="")            # bigote
        c.create_oval(cx + 1, 80, cx + 11, 85, fill="#4a2a14", outline="")
        self.dibujar_boca()

    def dibujar_boca(self):
        c, cx = self.lienzo, CX
        if self.estado == "resultado" and self.premio > 0:                            # pierde: cara larga
            c.create_arc(cx - 8, 88, cx + 8, 100, start=20, extent=140, style="arc", outline="#7a3a2a", width=2)
        elif self.estado == "resultado" and self.premio < 0:                          # gana: sonrisa grande
            c.create_arc(cx - 10, 80, cx + 10, 94, start=200, extent=140, style="arc", outline="#7a3a2a", width=2)
        else:
            c.create_line(cx - 6, 89, cx + 6, 89, fill="#7a3a2a", width=2)

    def mano_izquierda(self):
        return (REPOSO_I[0] + math.sin(self.t / 50) * 2, REPOSO_I[1] + math.sin(self.t / 37) * 1.5)

    def dibujar_brazos(self):
        for hombro, mano in ((HOMBRO_I, self.mano_izquierda()), (HOMBRO_D, self.mano)):
            self.dibujar_brazo(hombro, mano)

    def dibujar_brazo(self, hombro, mano):
        c = self.lienzo
        e = codo(hombro, mano)
        c.create_line(hombro[0], hombro[1], e[0], e[1], mano[0], mano[1], fill="#101018", width=24,
                      capstyle="round", joinstyle="round")
        c.create_line(hombro[0], hombro[1], e[0], e[1], mano[0], mano[1], fill=TRAJE, width=19,
                      capstyle="round", joinstyle="round")
        ux, uy = e[0] - mano[0], e[1] - mano[1]                                       # puño blanco
        d = math.hypot(ux, uy) or 1.0
        ux, uy = ux / d, uy / d
        c.create_line(mano[0] + ux * 9, mano[1] + uy * 9, mano[0] + ux * 19, mano[1] + uy * 19,
                      fill=BLANCO, width=21)
        c.create_oval(mano[0] - 11, mano[1] - 11, mano[0] + 11, mano[1] + 11, fill=PIEL, outline="#c79a70", width=2)
        c.create_oval(mano[0] - 14, mano[1] - 5, mano[0] - 6, mano[1] + 5, fill=PIEL, outline="#c79a70")   # pulgar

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
        y = 600
        self.boton(ANCHO - 150, 26, ANCHO - 36, 60, "Pausa  [Esc]", self.alternar_pausa,
                   color="#7a5a3a", hover="#98714a", tam=11)
        if self.estado == "apuesta":
            s = self.stats["fichas"]
            if s < VALORES_FICHA[0] and self.apuesta == 0:
                c.create_text(CX, 548, text="Te has quedado sin fichas", fill=DORADO,
                              font=(FUENTE, 18, "bold"))
                self.boton(260, y - 8, 560, y + 38, f"Empezar de nuevo con {FICHAS_INICIALES} fichas",
                           self.reiniciar_fichas, color="#b8801f", hover="#d49a30", tam=13)
                return
            c.create_text(CX, 560, text="Elige tus fichas (teclas 1-4) y pulsa Repartir",
                          fill=TEXTO_SUAVE, font=(FUENTE, 12, "bold"))
            for i, v in enumerate(VALORES_FICHA):
                self.ficha(130 + i * 78, y + 12, v, activa=self.apuesta + v <= s)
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

    def dibujar_mensaje(self):
        if self.estado != "resultado":
            return
        c = self.lienzo
        extra = ""
        if self.premio > 0:
            extra = f"+{self.premio} fichas"
        elif self.premio < 0:
            extra = f"{self.premio} fichas"
        redondo(c, CX - 210, 336, CX + 210, 398, 20, fill="#06281a", outline=self.color_mensaje, width=3)
        c.create_text(CX, 358 if extra else 367, text=self.mensaje, fill=self.color_mensaje,
                      font=(FUENTE, 20, "bold"))
        if extra:
            c.create_text(CX, 384, text=extra, fill="white", font=(FUENTE, 13, "bold"))

    def dibujar_pausa(self):
        c = self.lienzo
        c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50", outline="")
        redondo(c, CX - 190, 230, CX + 190, 430, 24, fill="#06281a", outline=DORADO, width=3)
        c.create_text(CX, 270, text="PAUSA", fill=DORADO, font=(FUENTE, 28, "bold"))
        c.create_text(CX, 308, text="El juego está parado.\nSi sales a mitad de mano, recuperas tu apuesta.",
                      fill=TEXTO_SUAVE, font=(FUENTE, 11), justify="center")
        self.boton(CX - 150, 340, CX + 150, 380, "Continuar  [Esc]", self.alternar_pausa,
                   color="#2f9e5b", hover="#43b872")
        self.boton(CX - 150, 386, CX + 150, 424, "Guardar y salir  [Q]", self.salir,
                   color="#c0392b", hover="#e04c3c")

    def dibujar(self):
        c = self.lienzo
        c.delete("all")
        self.botones = []
        self.dibujar_mesa()
        self.dibujar_cuerpo()
        for carta in self.crupier + self.jugador:
            self.dibujar_carta(carta)
        self.dibujar_brazos()
        self.dibujar_totales()
        self.dibujar_hud()
        self.dibujar_mensaje()
        if self.pausa:
            self.dibujar_pausa()
        else:
            self.dibujar_controles()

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