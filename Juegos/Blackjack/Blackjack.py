# -*- coding: utf-8 -*-
"""Blackjack (las 21) con fichas de juguete. No se usa dinero real.

Se abre con:  python3 blackjack.py --usuario NOMBRE
Solo usa Python 3 y tkinter. Todo se dibuja con formas en un Canvas.

Reglas: gana quien se acerque más a 21 sin pasarse. El crupier se planta con 17.
Blackjack (As + figura) paga 3 a 2. Se puede doblar con las dos primeras cartas.
Teclas: 1-4 fichas, Borrar, Enter = repartir; P = pedir, S = plantarse, D = doblar.
El progreso se guarda en partidas/NOMBRE.json (dentro de la clave "blackjack",
sin tocar lo que guardan los otros juegos).
"""

import json
import os
import random
import re
import sys
import tkinter as tk

# ------------------------------------------------------------------ constantes
ANCHO, ALTO = 820, 600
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

FICHAS_INICIALES = 500
VALORES_FICHA = [10, 20, 50, 100]
COLOR_FICHA = {10: "#2f7de0", 20: "#c0392b", 50: "#2f9e5b", 100: "#2b2b36"}
BARAJAS = 4                            # barajas en el mazo
CARTA_W, CARTA_H = 72, 104
MAZO_POS = (730, 120)
Y_CRUPIER, Y_JUGADOR = 150, 370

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
        self.jugador = []                      # cada carta: dict con rango, palo, x, y, tx, ty, oculta
        self.crupier = []
        self.cola = []                         # cartas por repartir
        self.espera = 0
        self.estado = "apuesta"                # apuesta, repartiendo, turno, crupier, resultado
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
                 "tx": 0.0, "ty": 0.0, "oculta": oculta}
        (self.jugador if para == "jugador" else self.crupier).append(carta)
        self.colocar(self.jugador)
        self.colocar(self.crupier)

    def colocar(self, mano):
        """Calcula dónde debe ir cada carta de una mano (centradas)."""
        if not mano:
            return
        y = Y_JUGADOR if mano is self.jugador else Y_CRUPIER
        paso = min(CARTA_W + 12, 520 // max(1, len(mano)))
        ancho = paso * (len(mano) - 1) + CARTA_W
        x0 = (ANCHO - ancho) / 2 - 40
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
        self.espera = 0
        self.mensaje = ""
        self.premio = 0
        self.estado = "repartiendo"

    def pedir(self):
        if self.estado != "turno":
            return
        self.puede_doblar = False
        self.sacar(para="jugador")
        total = total_mano(self.cartas(self.jugador))[0]
        if total > 21:
            self.terminar("Te pasas de 21", perdida=True)
        elif total == 21:
            self.plantarse()

    def plantarse(self):
        if self.estado != "turno":
            return
        self.puede_doblar = False
        self.estado = "crupier"
        self.espera = 45
        for c in self.crupier:
            c["oculta"] = False

    def doblar(self):
        if self.estado != "turno" or not self.puede_doblar or self.stats["fichas"] < self.apuesta:
            return
        self.stats["fichas"] -= self.apuesta
        self.apuesta *= 2
        self.puede_doblar = False
        self.sacar(para="jugador")
        if total_mano(self.cartas(self.jugador))[0] > 21:
            self.terminar("Te pasas de 21", perdida=True)
        else:
            self.plantarse()

    def terminar(self, texto, perdida=False, devuelve=0, color=None):
        """Cierra la mano: 'devuelve' son las fichas que vuelven al jugador (apuesta incluida)."""
        self.estado = "resultado"
        for c in self.crupier:
            c["oculta"] = False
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
        if bj_j or bj_c:
            for c in self.crupier:
                c["oculta"] = False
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
        self.mensaje = ""
        self.estado = "apuesta"

    def reiniciar_fichas(self):
        if self.estado == "apuesta" and self.stats["fichas"] < VALORES_FICHA[0]:
            self.stats["fichas"] = FICHAS_INICIALES
            self.stats["reinicios"] += 1
            self.apuesta = 0
            self.guardado_ok = guardar_stats(self.usuario, self.stats)

    # ---------------------------------------------------------- lógica (un paso)
    def actualizar(self):
        for mano in (self.jugador, self.crupier):
            for c in mano:
                c["x"] += (c["tx"] - c["x"]) * 0.22
                c["y"] += (c["ty"] - c["y"]) * 0.22
        if self.estado == "repartiendo":
            self.espera -= 1
            if self.espera <= 0:
                if self.cola:
                    para, oculta = self.cola.pop(0)
                    self.sacar(oculta=oculta, para=para)
                    self.espera = 16
                else:
                    self.comprobar_blackjacks()
        elif self.estado == "crupier":
            self.espera -= 1
            if self.espera <= 0:
                if total_mano(self.cartas(self.crupier))[0] < 17:
                    self.sacar(para="crupier")
                    self.espera = 38
                else:
                    self.resolver()

    # ---------------------------------------------------------- entradas
    def tecla(self, e):
        k = e.keysym.lower()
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
        redondo(c, x + 3, y + 4, x + CARTA_W + 3, y + CARTA_H + 4, 8, fill="#07241a", outline="")
        if carta["oculta"]:
            redondo(c, x, y, x + CARTA_W, y + CARTA_H, 8, fill="#2b4fa8", outline=BLANCO, width=2)
            redondo(c, x + 7, y + 7, x + CARTA_W - 7, y + CARTA_H - 7, 5, fill="#3a64cc", outline="#9bb6f0")
            c.create_text(x + CARTA_W / 2, y + CARTA_H / 2, text="21", fill="#cfe0ff", font=(FUENTE, 20, "bold"))
            return
        col = ROJO if carta["palo"] in ROJOS else "#1a1a22"
        redondo(c, x, y, x + CARTA_W, y + CARTA_H, 8, fill=BLANCO, outline="#2a2a2a", width=2)
        c.create_text(x + 9, y + 15, text=carta["rango"], anchor="w", fill=col, font=(FUENTE, 15, "bold"))
        c.create_text(x + 10, y + 33, text=carta["palo"], anchor="w", fill=col, font=(FUENTE, 14))
        c.create_text(x + CARTA_W / 2 + 4, y + CARTA_H / 2 + 8, text=carta["palo"], fill=col, font=(FUENTE, 32))
        c.create_text(x + CARTA_W - 9, y + CARTA_H - 15, text=carta["rango"], anchor="e", fill=col,
                      font=(FUENTE, 15, "bold"))

    def dibujar_mesa(self):
        c = self.lienzo
        c.create_rectangle(0, 0, ANCHO, ALTO, fill=MADERA, outline="")
        redondo(c, 14, 14, ANCHO - 14, ALTO - 14, 60, fill=FIELTRO, outline="#2a1608", width=6)
        c.create_arc(100, 205, ANCHO - 100, 475, start=200, extent=140, style="arc",
                     outline="#2f9a68", width=3)
        c.create_text(ANCHO / 2 - 40, 310, text="BLACKJACK PAGA 3 A 2  ·  EL CRUPIER SE PLANTA CON 17",
                      fill="#2f9a68", font=(FUENTE, 11, "bold"))
        # mazo
        for i in range(4):
            redondo(c, MAZO_POS[0] - i, MAZO_POS[1] - i, MAZO_POS[0] + CARTA_W - i, MAZO_POS[1] + CARTA_H - i,
                    8, fill="#2b4fa8", outline=BLANCO, width=2)

    def dibujar_totales(self):
        c = self.lienzo
        for mano, y, etiqueta in ((self.crupier, Y_CRUPIER - 30, "Crupier"), (self.jugador, Y_JUGADOR + CARTA_H + 26, "Tú")):
            if not mano:
                continue
            visibles = [(x["rango"], x["palo"]) for x in mano if not x["oculta"]]
            total, blando = total_mano(visibles)
            texto = f"{etiqueta}: {total}" + (" (blando)" if blando and total < 21 else "")
            if any(x["oculta"] for x in mano):
                texto += " + ?"
            col = ROJO if total > 21 else (DORADO if total == 21 else BLANCO)
            c.create_text(ANCHO / 2 - 40, y, text=texto, fill=col, font=(FUENTE, 15, "bold"))

    def dibujar_hud(self):
        c = self.lienzo
        s = self.stats
        redondo(c, 34, 30, 292, 100, 16, fill=FIELTRO_OSC, outline="#2f9a68", width=2)
        c.create_text(50, 52, text="FICHAS", anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10, "bold"))
        c.create_text(50, 80, text=str(s["fichas"]), anchor="w", fill=DORADO, font=(FUENTE, 24, "bold"))
        c.create_text(176, 52, text="APUESTA", anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10, "bold"))
        c.create_text(176, 80, text=str(self.apuesta), anchor="w", fill="white", font=(FUENTE, 24, "bold"))
        c.create_text(ANCHO / 2 - 40, 38, text=f"{self.usuario}  ·  manos {s['manos']}  ·  ganadas {s['ganadas']}"
                      f"  ·  récord {s['record']}", fill=TEXTO_SUAVE, font=(FUENTE, 10))
        if not self.guardado_ok:
            c.create_text(ANCHO / 2 - 40, 60, text="No se ha podido guardar tu progreso", fill=ROJO,
                          font=(FUENTE, 10, "bold"))

    def dibujar_controles(self):
        c = self.lienzo
        y = 522
        if self.estado == "apuesta":
            s = self.stats["fichas"]
            if s < VALORES_FICHA[0] and self.apuesta == 0:
                c.create_text(ANCHO / 2, 478, text="Te has quedado sin fichas", fill=DORADO,
                              font=(FUENTE, 18, "bold"))
                self.boton(260, 505, 560, 560, f"Empezar de nuevo con {FICHAS_INICIALES} fichas",
                           self.reiniciar_fichas, color="#b8801f", hover="#d49a30", tam=13)
                return
            c.create_text(ANCHO / 2, 478, text="Elige tus fichas (teclas 1-4) y pulsa Repartir",
                          fill=TEXTO_SUAVE, font=(FUENTE, 12, "bold"))
            for i, v in enumerate(VALORES_FICHA):
                self.ficha(130 + i * 78, y + 12, v, activa=self.apuesta + v <= s)
            self.boton(450, y - 8, 560, y + 32, "Borrar", self.borrar_apuesta, color="#7a5a3a",
                       hover="#98714a", activo=self.apuesta > 0)
            self.boton(574, y - 8, 744, y + 32, "Repartir  [Enter]", self.repartir, color="#2f9e5b",
                       hover="#43b872", activo=self.apuesta > 0)
        elif self.estado == "turno":
            self.boton(90, y - 8, 290, y + 38, "Pedir carta  [P]", self.pedir)
            self.boton(310, y - 8, 510, y + 38, "Plantarse  [S]", self.plantarse, color="#c0392b", hover="#e04c3c")
            puede = self.puede_doblar and self.stats["fichas"] >= self.apuesta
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
            extra = f"   +{self.premio}"
        elif self.premio < 0:
            extra = f"   {self.premio}"
        redondo(c, 150, 262, 570, 330, 20, fill="#06281a", outline=self.color_mensaje, width=3)
        c.create_text(360, 288, text=self.mensaje, fill=self.color_mensaje, font=(FUENTE, 20, "bold"))
        if extra:
            c.create_text(360, 314, text=extra.strip() + " fichas", fill="white", font=(FUENTE, 13, "bold"))

    def dibujar(self):
        c = self.lienzo
        c.delete("all")
        self.botones = []
        self.dibujar_mesa()
        for carta in self.crupier + self.jugador:
            self.dibujar_carta(carta)
        self.dibujar_totales()
        self.dibujar_hud()
        self.dibujar_mensaje()
        self.dibujar_controles()

    # ---------------------------------------------------------- bucle y salida
    def paso(self):
        self.actualizar()
        self.dibujar()
        self.despues = self.root.after(PASO_MS, self.paso)

    def salir(self):
        try:
            self.root.after_cancel(self.despues)
        except (AttributeError, tk.TclError, ValueError):
            pass
        if self.estado in ("repartiendo", "turno", "crupier"):
            self.stats["fichas"] += self.apuesta       # mano a medias: se devuelve la apuesta
        guardar_stats(self.usuario, self.stats)
        self.root.destroy()

    def ejecutar(self):
        self.root.mainloop()


def main():
    Juego(leer_usuario()).ejecutar()


if __name__ == "__main__":
    main()