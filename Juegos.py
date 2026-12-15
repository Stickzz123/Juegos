# -*- coding: utf-8 -*-
"""
MIS JUEGOS  -  lanzador con usuarios
====================================
1) Primero, entras con tu usuario y tu contraseña (o creas una cuenta nueva).
2) Luego sale la lista de tus juegos, separados en VIDEOJUEGOS y JUEGOS DE MESA.
   Arrastra la lista hacia arriba o abajo (o usa la rueda del ratón) para ver más.
   Pulsa en un juego (o su número) y se abre con tu usuario: cada usuario tiene su
   propio progreso. Mientras juegas, esta ventana se esconde; al cerrar el juego, vuelve.
   La ventana se puede agrandar y encoger arrastrando el borde (o maximizar): el menú y
   los juegos se escalan solos.
3) En "Ajustes" puedes elegir el estilo de fondo (6 estilos), el tamaño en píxeles del menú
   y de los juegos, cambiar tu nombre de usuario (tu progreso en los juegos se va con él)
   y cambiar tu contraseña.
4) Las cuentas viven en el servidor del grupo (SERVIDOR, aquí abajo; mira GUIA_SERVIDOR.md):
   entras con tu usuario desde cualquier ordenador, tu progreso se baja al entrar y se sube
   al cerrar cada juego. Para crear una cuenta hace falta el código del grupo. Sin internet
   entras igual (en un ordenador donde ya hayas entrado) y se sincroniza la próxima vez.

Cómo usarlo:
    Guarda este archivo y, al lado, la carpeta con tus juegos (cada juego en su carpeta):
        Juegos/
            Juegos.py           <- este archivo
            usuarios.json       <- se crea solo
            Juegos/             <- (opcional) la carpeta con los juegos; si no existe,
                Ajedrez/            los juegos se buscan junto a este archivo
                    ajedrez.py
                Timebomb 2D/
                    TimeBomb.py
    y dale al botón ▶ en VS Code (o, en la terminal: python3 Juegos.py).
    Si un juego no está en la ruta que pone en JUEGOS, se busca solo en las subcarpetas.

Las cuentas se guardan en "usuarios.json", en esta carpeta. La contraseña NO se guarda
tal cual: se guarda "picada" (un hash con sal), así que nadie puede leerla en el archivo.
Si alguien olvida la suya, borra su usuario de ese archivo y que se cree la cuenta otra vez.

Cómo añadir un juego nuevo:
    Añade un bloque a la lista JUEGOS de aquí abajo, con:
        "nombre"      -> lo que sale en grande
        "archivo"     -> el archivo .py del juego (o su carpeta): por ejemplo "Snake/snake.py"
        "descripcion" -> una frase corta
        "color"       -> color del dibujo (en formato "#rrggbb")
        "icono"       -> "bomba", "mazmorra", "billar", "ajedrez", "lucha", "cumbre",
                         "salman", "futbol", "blackjack" o, si no, se dibujan las iniciales del nombre
        "categoria"   -> "videojuego", "mesa" (juegos de mesa), "deporte" o "casino"
    El juego se abre así:  python3 archivo.py --usuario NOMBRE
    Si quieres que tu juego guarde cosas por usuario, lee ese nombre de sys.argv
    (mira la función leer_usuario de TimeBomb.py).
"""

import datetime
import hashlib
import hmac
import json
import math
import os
import re
import runpy
import secrets
import subprocess
import sys
import threading
import tkinter as tk

try:
    import nube                      # cuenta en línea (nube.py, junto a este archivo)
except ImportError:
    nube = None

# ------------------------------------------------------------------ tus juegos
# Las categorías en el orden en que salen en la lista
CATEGORIAS = [("videojuego", "Videojuegos"), ("mesa", "Juegos de mesa"),
              ("deporte", "Deportes"), ("casino", "Casino")]

JUEGOS = [
    {"nombre": "Timebomb Duels 2D", "archivo": "Timebomb 2D/TimeBomb.py",
     "descripcion": "Pasa la bomba antes de que explote",
     "color": "#e13c37", "icono": "bomba", "categoria": "videojuego"},
    # "archivo" puede ser la carpeta: se abre el .py de dentro (main.py, mazmorras.py o el primero)
    {"nombre": "Mazmorras", "archivo": "Mazmorras",
     "descripcion": "El Rey Ceniza: aventura de mazmorras",
     "color": "#7b4fd1", "icono": "mazmorra", "categoria": "videojuego"},
    {"nombre": "Lucha callejera", "archivo": "Lucha/lucha.py",
     "descripcion": "Combates 1 contra 1: arcade o 2 jugadores",
     "color": "#e8602c", "icono": "lucha", "categoria": "videojuego"},
    {"nombre": "Cumbre", "archivo": "Celeste/celeste.py",
     "descripcion": "Plataformas de escalada: 8 niveles hasta la cima",
     "color": "#4ab8d8", "icono": "cumbre", "categoria": "videojuego"},
    {"nombre": "Salman", "archivo": "Salman/salman.py",
     "descripcion": "Plataformas de acción: salta, planea y rescata gotitas",
     "color": "#f6c453", "icono": "salman", "categoria": "videojuego"},
    {"nombre": "Billar", "archivo": "Billar/billar.py",
     "descripcion": "Bola 8: contra el bot o 2 jugadores",
     "color": "#17894a", "icono": "billar", "categoria": "mesa"},
    {"nombre": "Ajedrez", "archivo": "Ajedrez/ajedrez.py",
     "descripcion": "Ajedrez completo: bot de 3 niveles o 2 jugadores",
     "color": "#b58863", "icono": "ajedrez", "categoria": "mesa"},
    {"nombre": "Fútbol 2D", "archivo": "Futbol/futbol.py",
     "descripcion": "Fichas y balón: 1v1, 2v2 y modo historia",
     "color": "#2fa84f", "icono": "futbol", "categoria": "deporte"},
    {"nombre": "Blackjack", "archivo": "Blackjack/blackjack.py",
     "descripcion": "Las 21 con fichas de juguete (sin dinero real)",
     "color": "#c0392b", "icono": "blackjack", "categoria": "casino"},
    # Ejemplo de cómo añadir otro (quita el # del principio cuando lo tengas):
    # {"nombre": "Mi juego nuevo", "archivo": "MiJuego.py",
    #  "descripcion": "Lo que sea", "color": "#2a9d8f", "icono": "", "categoria": "videojuego"},
]

# ------------------------------------------------------------------ estilos de fondo (temas)
# Cada estilo cambia los colores (las MAYÚSCULAS) y el dibujo del fondo ("patron").
BASE = dict(
    FONDO="#0f1220", PANEL="#171b30", TARJETA="#1f2440", TARJETA_ENCIMA="#2a3160",
    BORDE="#2f3560", CAMPO="#0f1326", TEXTO="#f4f6ff", TEXTO_SUAVE="#9aa3d0",
    AZUL="#5b7cff", AZUL_OSC="#4663e6", DORADO="#ffcf5c", ROJO="#ff6b6b", VERDE="#4ade80",
    ARRIBA="#222a63", ABAJO="#0b0d1a", GRIS_BOTON="#2f3560", GRIS_BOTON_ENCIMA="#3b4377",
    TEXTO_GRIS="#ffffff", SOMBRA="#05060f")


def tema(nombre, patron, **colores):
    return dict(BASE, nombre=nombre, patron=patron, **colores)


TEMAS = {
    "noche": tema("Noche", "circulos"),
    "oceano": tema("Océano", "olas", FONDO="#07202b", PANEL="#0d2f3d", TARJETA="#123d4f",
                   TARJETA_ENCIMA="#1a526a", BORDE="#1f6a85", CAMPO="#062029", TEXTO="#eafcff",
                   TEXTO_SUAVE="#8fc7d6", AZUL="#19b4d9", AZUL_OSC="#1394b3", DORADO="#ffd36b",
                   ARRIBA="#0e5a73", ABAJO="#041419", GRIS_BOTON="#1f5870",
                   GRIS_BOTON_ENCIMA="#2a7090", SOMBRA="#020b0e"),
    "atardecer": tema("Atardecer", "sol", FONDO="#25101f", PANEL="#341830", TARJETA="#43203d",
                      TARJETA_ENCIMA="#5a2b4e", BORDE="#7a3b63", CAMPO="#1d0c18", TEXTO="#fff1ee",
                      TEXTO_SUAVE="#e0a8b8", AZUL="#ff6f5e", AZUL_OSC="#e0523f", DORADO="#ffd36b",
                      ARRIBA="#a2345f", ABAJO="#1a0b17", GRIS_BOTON="#6a2f55",
                      GRIS_BOTON_ENCIMA="#85406b", SOMBRA="#0d0509"),
    "bosque": tema("Bosque", "puntos", FONDO="#0d1a12", PANEL="#14281b", TARJETA="#1b3626",
                   TARJETA_ENCIMA="#25492f", BORDE="#2f6040", CAMPO="#0a140e", TEXTO="#effaf1",
                   TEXTO_SUAVE="#98c4a4", AZUL="#3dbb6b", AZUL_OSC="#2e9a56", DORADO="#f5d36a",
                   ARRIBA="#1f5c37", ABAJO="#07110b", GRIS_BOTON="#2b5a3b",
                   GRIS_BOTON_ENCIMA="#397550", SOMBRA="#030905"),
    "neon": tema("Neón", "rejilla", FONDO="#0a0a14", PANEL="#12121f", TARJETA="#1a1a2e",
                 TARJETA_ENCIMA="#26264a", BORDE="#4b2a7a", CAMPO="#08080f", TEXTO="#ffffff",
                 TEXTO_SUAVE="#b79df0", AZUL="#c13bff", AZUL_OSC="#9c24d6", DORADO="#27f2c2",
                 ARRIBA="#3a0f5e", ABAJO="#06060e", GRIS_BOTON="#3a2466",
                 GRIS_BOTON_ENCIMA="#4d3185", SOMBRA="#000000"),
    "claro": tema("Claro", "diagonales", FONDO="#eef1f8", PANEL="#ffffff", TARJETA="#ffffff",
                  TARJETA_ENCIMA="#e8eeff", BORDE="#cfd6ea", CAMPO="#f4f6fc", TEXTO="#1f2430",
                  TEXTO_SUAVE="#6b7490", AZUL="#2f6fe4", AZUL_OSC="#2459bd", DORADO="#9a5f00",
                  ROJO="#d93636", VERDE="#1a8f4a", ARRIBA="#bcd0ff", ABAJO="#eef1f8",
                  GRIS_BOTON="#d6dcef", GRIS_BOTON_ENCIMA="#c4cce6", TEXTO_GRIS="#1f2430",
                  SOMBRA="#ffffff"),
}
# colores actuales (los cambia aplicar_tema)
FONDO = BASE["FONDO"]
PANEL = BASE["PANEL"]
TARJETA = BASE["TARJETA"]
TARJETA_ENCIMA = BASE["TARJETA_ENCIMA"]
BORDE = BASE["BORDE"]
CAMPO = BASE["CAMPO"]
TEXTO = BASE["TEXTO"]
TEXTO_SUAVE = BASE["TEXTO_SUAVE"]
AZUL = BASE["AZUL"]
AZUL_OSC = BASE["AZUL_OSC"]
DORADO = BASE["DORADO"]
ROJO = BASE["ROJO"]
VERDE = BASE["VERDE"]
ARRIBA = BASE["ARRIBA"]
ABAJO = BASE["ABAJO"]
GRIS_BOTON = BASE["GRIS_BOTON"]
GRIS_BOTON_ENCIMA = BASE["GRIS_BOTON_ENCIMA"]
TEXTO_GRIS = BASE["TEXTO_GRIS"]
SOMBRA = BASE["SOMBRA"]
TEMA_ACTUAL = "noche"
PATRON = "circulos"


def aplicar_tema(nombre):
    """Cambia los colores del lanzador al estilo 'nombre' (las pantallas se dibujan después)."""
    global FONDO, PANEL, TARJETA, TARJETA_ENCIMA, BORDE, CAMPO, TEXTO, TEXTO_SUAVE, AZUL, AZUL_OSC, DORADO, ROJO, VERDE, ARRIBA, ABAJO, GRIS_BOTON, GRIS_BOTON_ENCIMA, TEXTO_GRIS, SOMBRA, TEMA_ACTUAL, PATRON
    if nombre not in TEMAS:
        nombre = "noche"
    t = TEMAS[nombre]
    FONDO, PANEL, TARJETA, TARJETA_ENCIMA, BORDE, CAMPO, TEXTO, TEXTO_SUAVE, AZUL, AZUL_OSC, DORADO, ROJO, VERDE, ARRIBA, ABAJO, GRIS_BOTON, GRIS_BOTON_ENCIMA, TEXTO_GRIS, SOMBRA = t["FONDO"], t["PANEL"], t["TARJETA"], t["TARJETA_ENCIMA"], t["BORDE"], t["CAMPO"], t["TEXTO"], t["TEXTO_SUAVE"], t["AZUL"], t["AZUL_OSC"], t["DORADO"], t["ROJO"], t["VERDE"], t["ARRIBA"], t["ABAJO"], t["GRIS_BOTON"], t["GRIS_BOTON_ENCIMA"], t["TEXTO_GRIS"], t["SOMBRA"]
    TEMA_ACTUAL, PATRON = nombre, t["patron"]


aplicar_tema("noche")

# ------------------------------------------------------------------ aspecto
# El servidor de cuentas en línea del grupo: sale ya puesto para todos (mira GUIA_SERVIDOR.md).
# Déjalo vacío ("") para que cada uno escriba el suyo.
SERVIDOR = "https://stickzz.pythonanywhere.com"

CARPETA = os.path.dirname(os.path.abspath(__file__))     # la carpeta donde está este archivo
ARCHIVO_USUARIOS = os.path.join(CARPETA, "usuarios.json")
FUENTE = "Helvetica"

ANCHO, ALTO = 640, 680       # tamaño de la ventana
LISTA_ANCHO = 580            # ancho de la lista de juegos
LISTA_ALTO = 404             # alto de la zona con scroll
TARJETA_ALTO = 96
K_MIN, K_MAX = 0.55, 3.0     # lo más pequeña y lo más grande que se puede poner la ventana (1 = 640 x 680)


def carpeta_juegos():
    """Donde están las carpetas de los juegos: la subcarpeta 'Juegos' si existe, o esta misma."""
    sub = os.path.join(CARPETA, "Juegos")
    return sub if os.path.isdir(sub) else CARPETA


# ------------------------------------------------------------------ cuentas (usuarios.json)
def cargar_usuarios():
    """{"ultimo": nombre, "tema": estilo, "menu_ancho": px, "juegos_ancho": px,
        "usuarios": {nombre en minúsculas: {"nombre", "sal", "clave", "creado", "tema"}}}
    (menu_ancho y juegos_ancho: ancho de las ventanas en píxeles; 0 = el tamaño original)
    "servidor": la última dirección de servidor usada. Una cuenta en línea lleva además
    "nube": {"url", "token"} (con eso se sincroniza el progreso)."""
    datos = {"ultimo": "", "tema": "noche", "menu_ancho": 0, "juegos_ancho": 0, "servidor": "", "usuarios": {}}
    try:
        with open(ARCHIVO_USUARIOS, encoding="utf-8") as f:
            leido = json.load(f)
        if isinstance(leido.get("usuarios"), dict):
            datos["usuarios"] = leido["usuarios"]
        for clave in ("ultimo", "servidor"):
            if isinstance(leido.get(clave), str):
                datos[clave] = leido[clave]
        if leido.get("tema") in TEMAS:
            datos["tema"] = leido["tema"]
        for clave in ("menu_ancho", "juegos_ancho"):
            if type(leido.get(clave)) is int and 0 <= leido[clave] <= 10000:
                datos[clave] = leido[clave]
    except (OSError, ValueError, AttributeError):
        pass                        # la primera vez no hay archivo
    return datos


def guardar_usuarios(datos):
    """Escribe en un archivo temporal y lo cambia de golpe: así nunca queda a medias."""
    tmp = ARCHIVO_USUARIOS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    os.replace(tmp, ARCHIVO_USUARIOS)


def picar(contrasena, sal):
    """La contraseña "picada": siempre da lo mismo con la misma sal, pero no se puede deshacer."""
    return hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), bytes.fromhex(sal), 120_000).hex()


def clave_correcta(cuenta, clave):
    """True si la contraseña coincide (y no peta si la cuenta del archivo está rara)."""
    try:
        return hmac.compare_digest(cuenta["clave"], picar(clave, cuenta["sal"]))
    except (KeyError, ValueError, TypeError):
        return False


def nombre_valido(nombre):
    """De 3 a 16 letras, números, _ o -."""
    return 3 <= len(nombre) <= 16 and all(c.isalnum() or c in "_-" for c in nombre)


def migrar_progreso(viejo, nuevo, otros):
    """Al cambiar de usuario, renombra sus archivos de partidas (carpetas 'partidas' de los juegos)
    para que no pierda su progreso. 'otros' = nombres (en minúsculas) de los demás usuarios.
    Devuelve (archivos movidos, archivos que no se han podido mover)."""
    def ascii_(n):
        return re.sub(r"[^A-Za-z0-9_\-]", "_", n)       # así los guarda Mazmorras

    pares = []
    for f in (lambda n: n, ascii_):
        par = (f(viejo), f(nuevo))
        if par[0] != par[1] and par not in pares:
            pares.append(par)
    sufijos = ("", "_2j", "_perfil", "_coliseo", "_bossrush", "_coliseo_2j", "_bossrush_2j")
    movidos = conflictos = 0
    for raiz, subs, _ in os.walk(CARPETA):
        if raiz[len(CARPETA):].count(os.sep) >= 3:
            subs[:] = []                                 # no bajar más de 3 niveles
        subs[:] = [d for d in subs if not d.startswith(".")]
        if os.path.basename(raiz) != "partidas":
            continue
        for archivo in os.listdir(raiz):
            for vo, vn in pares:
                destino = None
                if archivo == vo + ".json":
                    destino = vn + ".json"
                else:
                    for suf in sufijos:
                        if archivo == f"mazmorras_{vo}{suf}.json" and not (suf and (vo + suf).lower() in otros):
                            destino = f"mazmorras_{vn}{suf}.json"
                            break
                if destino is None:
                    continue
                if os.path.exists(os.path.join(raiz, destino)):
                    conflictos += 1
                else:
                    try:
                        os.rename(os.path.join(raiz, archivo), os.path.join(raiz, destino))
                        movidos += 1
                    except OSError:
                        conflictos += 1
                break
    return movidos, conflictos


# ------------------------------------------------------------------ dibujo: ayudantes
def mezclar(c1, c2, t):
    """Color intermedio entre dos colores "#rrggbb" (t de 0 a 1)."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def degradado(c, x0, y0, x1, y1, arriba, abajo, pasos=48, tag="bg"):
    """Rellena un rectángulo con un degradado vertical, hecho con franjas."""
    alto = (y1 - y0) / pasos
    for i in range(pasos):
        c.create_rectangle(x0, y0 + i * alto, x1, y0 + (i + 1) * alto + 1,
                           fill=mezclar(arriba, abajo, i / (pasos - 1)), outline="", tags=tag)


def redondo(c, x0, y0, x1, y1, r, **kw):
    """Rectángulo con las esquinas redondeadas (r = radio)."""
    r = max(0, min(r, (x1 - x0) / 2, (y1 - y0) / 2))
    p = [x1 - r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y0 + r, x1, y1 - r, x1, y1 - r, x1, y1,
         x1 - r, y1, x1 - r, y1, x0 + r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y1 - r,
         x0, y0 + r, x0, y0 + r, x0, y0, x0 + r, y0, x0 + r, y0]
    return c.create_polygon(p, smooth=True, **kw)


def dibujar_patron(c, x0, y0, x1, y1, patron):
    """El dibujo de fondo de cada estilo (circulos, olas, sol, puntos, rejilla o diagonales)."""
    ancho, alto = x1 - x0, y1 - y0
    linea = mezclar(ARRIBA, TEXTO_SUAVE, 0.22)
    if patron == "circulos":
        for fx, fy, r, col in ((0.875, 0.12, 170, "#7b4fd1"), (0.06, 0.48, 130, "#e13c37"),
                               (0.92, 0.9, 150, "#17894a"), (0.11, 0.95, 90, AZUL)):
            x, y = x0 + ancho * fx, y0 + alto * fy
            c.create_oval(x - r, y - r, x + r, y + r, fill=col, outline="", stipple="gray12", tags="bg")
    elif patron == "olas":
        for k in range(8):
            y = y0 + alto * (0.16 + 0.1 * k)
            pts = []
            for x in range(int(x0), int(x1) + 20, 20):
                pts += [x, y + 14 * math.sin(x / 55.0 + k)]
            c.create_line(pts, fill=linea, width=2, smooth=True, tags="bg")
    elif patron == "sol":
        cx, cy = x0 + ancho / 2, y1 - 40
        for r in (300, 230, 165, 110):
            c.create_oval(cx - r, cy - r, cx + r, cy + r, outline=linea, width=2, tags="bg")
        c.create_oval(cx - 80, cy - 80, cx + 80, cy + 80, fill="#ff9a5a", outline="",
                      stipple="gray25", tags="bg")
    elif patron == "puntos":
        for i in range(int(ancho // 40) + 1):
            for j in range(int(alto // 40) + 1):
                x, y = x0 + 20 + i * 40, y0 + 20 + j * 40
                c.create_oval(x - 2, y - 2, x + 2, y + 2, fill=linea, outline="", tags="bg")
    elif patron == "rejilla":
        for i in range(int(ancho // 40) + 1):
            c.create_line(x0 + i * 40, y0, x0 + i * 40, y1, fill=linea, tags="bg")
        for j in range(int(alto // 40) + 1):
            c.create_line(x0, y0 + j * 40, x1, y0 + j * 40, fill=linea, tags="bg")
    elif patron == "diagonales":
        for k in range(-int(alto), int(ancho), 36):
            c.create_line(x0 + k, y1, x0 + k + alto, y0, fill=linea, tags="bg")


def fondo_ventana(c):
    """Fondo de una pantalla entera: degradado + el dibujo del estilo elegido."""
    degradado(c, 0, 0, ANCHO, ALTO, ARRIBA, ABAJO)
    dibujar_patron(c, 0, 0, ANCHO, ALTO, PATRON)


def categoria_de(juego):
    """La categoría del juego; si no pone ninguna (o no existe), es un videojuego."""
    cat = juego.get("categoria", "videojuego")
    return cat if cat in dict(CATEGORIAS) else "videojuego"


# ------------------------------------------------------------------ lienzo que se escala
_CanvasBase = tk.Canvas        # el Canvas de verdad (aunque luego se cambie tk.Canvas)


class Lienzo(_CanvasBase):
    """Un Canvas que se dibuja en un tamaño fijo ("de diseño") y se escala al de la ventana.
    El programa sigue usando las coordenadas de diseño de siempre (por ejemplo 960 x 640):
    este lienzo las convierte solo (coordenadas, grosores, trazos discontinuos y letras).
    Si la ventana tiene otra forma, el dibujo se centra y quedan bandas a los lados.
    K_FIJA: si tiene valor, la escala la manda el lanzador; si es None, sigue a la ventana."""

    K_FIJA = None
    ANCHO_INICIAL = 0                # ancho (px) con el que se abre la ventana de un juego (0 = el de diseño)
    OPCIONES = ("width", "height", "dash", "font")          # lo que hay que escalar

    def __init__(self, master=None, cnf=None, **kw):
        self._dw = self._lz_numero(kw.get("width"), 378.0)
        self._dh = self._lz_numero(kw.get("height"), 265.0)
        self._auto = Lienzo.K_FIJA is None
        self._k = 1.0 if self._auto else float(Lienzo.K_FIJA)
        self._ox = self._oy = 0.0
        self._base = {}                  # item -> sus opciones de tamaño (en tamaño de diseño)
        self._espera = None              # cambio de tamaño pendiente (se juntan varios en uno)
        self._pendiente = (1, 1)
        kw["width"] = max(1, int(round(self._dw * self._k)))
        kw["height"] = max(1, int(round(self._dh * self._k)))
        super().__init__(master, cnf or {}, **kw)
        if self._auto:
            self.bind("<Configure>", self._lz_cambio, add="+")
            try:
                ventana = self.winfo_toplevel()
                ventana.resizable(True, True)
                ventana.minsize(int(self._dw * 0.4), int(self._dh * 0.4))
                if Lienzo.ANCHO_INICIAL:
                    self._lz_tam_inicial(ventana, Lienzo.ANCHO_INICIAL)
                    Lienzo.ANCHO_INICIAL = 0            # solo la primera vez (el lienzo principal)
            except tk.TclError:
                pass

    def _lz_tam_inicial(self, ventana, ancho):
        """Abre la ventana con el ancho elegido en Ajustes (y el alto con la misma forma)."""
        pantalla_w, pantalla_h = ventana.winfo_screenwidth(), ventana.winfo_screenheight()
        w = max(int(self._dw * 0.4), min(int(ancho), pantalla_w - 20))
        h = round(w * self._dh / self._dw)
        if h > pantalla_h - 80:
            h = pantalla_h - 80
            w = round(h * self._dw / self._dh)
        ventana.geometry(f"{w}x{h}")
        ventana.after(80, lambda: ventana.geometry(f"+{max(0, (pantalla_w - w) // 2)}+{max(0, (pantalla_h - h) // 3)}"))

    # ---------------------------------------------------------- conversiones
    @staticmethod
    def _lz_numero(v, defecto):
        try:
            return float(v)
        except (TypeError, ValueError):
            return defecto

    @staticmethod
    def _lz_planos(args):
        """Aplana (x, y, x, y...) o [(x, y), ...] en una sola lista."""
        r = []
        for a in args:
            if isinstance(a, (list, tuple)):
                r.extend(Lienzo._lz_planos(a))
            else:
                r.append(a)
        return r

    def _lz_real(self, pts):
        k, ox, oy = self._k, self._ox, self._oy
        r = list(pts)
        r[0::2] = [v * k + ox for v in pts[0::2]]
        r[1::2] = [v * k + oy for v in pts[1::2]]
        return r

    def _lz_diseno(self, pts):
        k, ox, oy = self._k, self._ox, self._oy
        r = list(pts)
        r[0::2] = [(v - ox) / k for v in pts[0::2]]
        r[1::2] = [(v - oy) / k for v in pts[1::2]]
        return r

    def _lz_fuente(self, f):
        """La fuente con la letra al tamaño real, o None si no se puede escalar."""
        if isinstance(f, str):
            partes = f.split()
            if len(partes) < 2 or not partes[1].lstrip("-").isdigit():
                return None
            f = (partes[0], int(partes[1])) + tuple(partes[2:])
        if isinstance(f, (tuple, list)) and len(f) >= 2 and isinstance(f[1], (int, float)) and f[1]:
            tam = max(4, int(round(abs(f[1]) * self._k)))
            return (f[0], tam if f[1] > 0 else -tam) + tuple(f[2:])
        return None

    def _lz_escalar_opcion(self, op, v):
        k = self._k
        if op == "font":
            return self._lz_fuente(v)
        if op == "dash":
            if isinstance(v, (tuple, list)) and v and all(isinstance(n, (int, float)) for n in v):
                return tuple(max(1, round(n * k)) for n in v)
            return None
        try:
            n = float(v)                                    # width o height
        except (TypeError, ValueError):
            return None
        return n * k if n < 1 else max(1.0, n * k)

    def _lz_opciones(self, kw):
        """(opciones con el tamaño real, las de tamaño de diseño que hay que recordar)."""
        if not (kw.keys() & self.OPCIONES):                 # lo normal: nada que escalar
            return kw, None
        nuevo, base = dict(kw), {}
        for op in self.OPCIONES:
            if op in kw:
                esc = self._lz_escalar_opcion(op, kw[op])
                if esc is not None:
                    nuevo[op], base[op] = esc, kw[op]
        return nuevo, base

    # ---------------------------------------------------------- crear elementos
    def _lz_crear(self, tipo, args, kw):
        metodo = getattr(_CanvasBase, tipo)
        try:
            if any(isinstance(a, (list, tuple)) for a in args):
                args = self._lz_planos(args)
            pts = self._lz_real(args)
            nuevo, base = self._lz_opciones(kw)
        except Exception:                                   # nada se rompe por escalar mal
            return metodo(self, *args, **kw)
        item = metodo(self, *pts, **nuevo)
        if base:
            self._base[item] = base
        return item

    def create_line(self, *a, **kw):
        return self._lz_crear("create_line", a, kw)

    def create_polygon(self, *a, **kw):
        return self._lz_crear("create_polygon", a, kw)

    def create_rectangle(self, *a, **kw):
        return self._lz_crear("create_rectangle", a, kw)

    def create_oval(self, *a, **kw):
        return self._lz_crear("create_oval", a, kw)

    def create_arc(self, *a, **kw):
        return self._lz_crear("create_arc", a, kw)

    def create_text(self, *a, **kw):
        return self._lz_crear("create_text", a, kw)

    def create_window(self, *a, **kw):
        return self._lz_crear("create_window", a, kw)

    def create_image(self, *a, **kw):
        return self._lz_crear("create_image", a, kw)

    def create_bitmap(self, *a, **kw):
        return self._lz_crear("create_bitmap", a, kw)

    # ---------------------------------------------------------- cambiar y consultar elementos
    def coords(self, tag, *args):
        if not args:
            return self._lz_diseno(_CanvasBase.coords(self, tag))
        return _CanvasBase.coords(self, tag, *self._lz_real(self._lz_planos(args)))

    def move(self, tag, dx, dy):
        return _CanvasBase.move(self, tag, dx * self._k, dy * self._k)

    def moveto(self, tag, x="", y=""):
        x = x if x == "" else x * self._k + self._ox
        y = y if y == "" else y * self._k + self._oy
        return _CanvasBase.moveto(self, tag, x, y)

    def scale(self, tag, ox, oy, xs, ys):
        return _CanvasBase.scale(self, tag, ox * self._k + self._ox, oy * self._k + self._oy, xs, ys)

    def bbox(self, *tags):
        caja = _CanvasBase.bbox(self, *tags)
        return tuple(self._lz_diseno(list(caja))) if caja else caja

    def itemconfigure(self, tag, cnf=None, **kw):
        if isinstance(cnf, dict):
            kw, cnf = dict(cnf, **kw), None
        if cnf is not None:
            return _CanvasBase.itemconfigure(self, tag, cnf)       # solo una pregunta
        if not kw:
            return _CanvasBase.itemconfigure(self, tag)
        try:
            nuevo, base = self._lz_opciones(kw)
            if base:
                for item in _CanvasBase.find_withtag(self, tag):
                    self._base.setdefault(item, {}).update(base)
        except Exception:
            nuevo = kw
        return _CanvasBase.itemconfigure(self, tag, **nuevo)

    itemconfig = itemconfigure

    def delete(self, *tags):
        if "all" in tags:
            self._base.clear()
        elif self._base:
            for tag in tags:
                for item in _CanvasBase.find_withtag(self, tag):
                    self._base.pop(item, None)
        return _CanvasBase.delete(self, *tags)

    def find_overlapping(self, x1, y1, x2, y2):
        return _CanvasBase.find_overlapping(self, *self._lz_real([x1, y1, x2, y2]))

    def find_enclosed(self, x1, y1, x2, y2):
        return _CanvasBase.find_enclosed(self, *self._lz_real([x1, y1, x2, y2]))

    def find_closest(self, x, y, halo=None, start=None):
        x, y = self._lz_real([x, y])
        return _CanvasBase.find_closest(self, x, y, None if halo is None else halo * self._k, start)

    # ---------------------------------------------------------- el tamaño del propio lienzo
    def winfo_width(self):
        return int(round(self._dw))                # el juego sigue viendo su tamaño de diseño

    def winfo_height(self):
        return int(round(self._dh))

    def configure(self, cnf=None, **kw):
        if isinstance(cnf, dict):
            kw, cnf = dict(cnf, **kw), None
        if cnf is None and ("width" in kw or "height" in kw):
            if "width" in kw:
                self._dw = self._lz_numero(kw["width"], self._dw)
                kw["width"] = max(1, int(round(self._dw * self._k)))
            if "height" in kw:
                self._dh = self._lz_numero(kw["height"], self._dh)
                kw["height"] = max(1, int(round(self._dh * self._k)))
            if self._auto:
                self.after_idle(self._lz_medir)
        if cnf is not None:
            return _CanvasBase.configure(self, cnf)
        return _CanvasBase.configure(self, **kw)

    config = configure

    def pack_configure(self, cnf=None, **kw):
        if self._auto:                              # que ocupe todo lo que se agrande la ventana
            kw.setdefault("fill", "both")
            kw.setdefault("expand", True)
        return _CanvasBase.pack_configure(self, cnf or {}, **kw)

    pack = pack_configure

    # ---------------------------------------------------------- seguir a la ventana
    def _lz_borde(self):
        try:
            return int(str(self.cget("highlightthickness"))) + int(str(self.cget("borderwidth")))
        except (tk.TclError, ValueError):
            return 0

    def _lz_medir(self):
        self._lz_ajustar(tk.Misc.winfo_width(self), tk.Misc.winfo_height(self))

    def _lz_cambio(self, e):
        self._pendiente = (e.width, e.height)
        if self._espera is None:                    # junta los cambios seguidos (al arrastrar el borde)
            self._espera = self.after(16, self._lz_aplicar_pendiente)

    def _lz_aplicar_pendiente(self):
        self._espera = None
        self._lz_ajustar(*self._pendiente)

    def _lz_ajustar(self, ancho, alto):
        ancho, alto = ancho - 2 * self._lz_borde(), alto - 2 * self._lz_borde()
        if ancho < 8 or alto < 8:
            return
        k = min(ancho / self._dw, alto / self._dh)
        self._lz_reescalar(k, (ancho - self._dw * k) / 2, (alto - self._dh * k) / 2)

    def _lz_reescalar(self, k, ox, oy):
        k0, ox0, oy0 = self._k, self._ox, self._oy
        if abs(k - k0) < 1e-6 and abs(ox - ox0) < 0.5 and abs(oy - oy0) < 0.5:
            return
        self._k, self._ox, self._oy = k, ox, oy
        # todo el dibujo de golpe: real = diseño * k + origen  ->  se amplía desde el origen viejo
        _CanvasBase.scale(self, "all", ox0, oy0, k / k0, k / k0)
        _CanvasBase.move(self, "all", ox - ox0, oy - oy0)
        for item, base in list(self._base.items()):
            nuevo = {op: self._lz_escalar_opcion(op, v) for op, v in base.items()}
            nuevo = {op: v for op, v in nuevo.items() if v is not None}
            try:
                _CanvasBase.itemconfigure(self, item, **nuevo)
            except tk.TclError:
                self._base.pop(item, None)             # el elemento ya no existe


def parchear_tkinter():
    """Hace que, en este programa, todos los Canvas de tkinter se escalen con la ventana
    (y que las ventanas se puedan agrandar y encoger). Así los juegos no hay que tocarlos."""
    Lienzo.K_FIJA = None
    tk.Canvas = Lienzo

    resizable = tk.Wm.resizable

    def redimensionable(self, width=None, height=None):
        if width is None and height is None:
            return resizable(self)
        return resizable(self, True, True)
    tk.Wm.resizable = tk.Wm.wm_resizable = redimensionable

    sustituir = tk.Misc._substitute
    raton = ("ButtonPress", "ButtonRelease", "Motion", "Enter", "Leave", "MouseWheel")

    def sustituir_con_escala(self, *args):
        resultado = sustituir(self, *args)
        try:
            e = resultado[0]
            w = getattr(e, "widget", None)
            if isinstance(w, Lienzo) and w._auto and getattr(e.type, "name", "") in raton:
                e.x = int(round((e.x - w._ox) / w._k))     # el raton, en coordenadas de diseño
                e.y = int(round((e.y - w._oy) / w._k))
        except Exception:
            pass
        return resultado
    tk.Misc._substitute = sustituir_con_escala


def ejecutar_escalado(ruta, usuario, ancho=0):
    """Abre un juego (este mismo programa lo lanza así) con la ventana redimensionable.
    'ancho' son los píxeles de ancho con los que se abre (0 = el tamaño original del juego)."""
    try:
        parchear_tkinter()
        Lienzo.ANCHO_INICIAL = ancho
    except Exception as error:                      # si falla, el juego se abre igualmente
        print("No he podido activar el cambio de tamaño:", error, file=sys.stderr)
    carpeta = os.path.dirname(os.path.abspath(ruta))
    sys.argv = [ruta, "--usuario", usuario]
    sys.path.insert(0, carpeta)
    os.chdir(carpeta)
    runpy.run_path(ruta, run_name="__main__")


class Lanzador:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Mis juegos")
        self.root.resizable(True, True)
        self.root.minsize(int(ANCHO * K_MIN), int(ALTO * K_MIN))
        self.K = 1.0                 # escala de la ventana (1 = tamaño de diseño)
        self.lista_alto = LISTA_ALTO  # alto real de la lista (en píxeles)
        self.volver = None           # (función, argumentos) para volver a dibujar la pantalla
        self.cita = None             # el redibujado que está esperando (al cambiar el tamaño)
        self.tam = (ANCHO, ALTO)     # el último tamaño de ventana que se ha dibujado
        self.proceso = None          # el juego que está abierto ahora (o None)
        self.usuario = None          # el nombre del usuario que ha entrado
        self.datos = cargar_usuarios()
        aplicar_tema(self.datos["tema"])
        self.root.configure(bg=FONDO)
        self.pantalla = None         # el Frame que se ve ahora (entrar o lista)
        self.filtro = "todos"        # "todos", "videojuego" o "mesa"
        self.visibles = []           # índices (en JUEGOS) de los juegos que se ven ahora
        self.destino = {}            # widget -> juego que se abre al pulsarlo
        self.n_botones = 0
        self.ver = False             # ¿se ve la contraseña?
        self.movido = False          # ¿se está arrastrando la lista?
        self.aj_tab = "aspecto"      # pestaña de Ajustes
        self.ocupado = False         # ¿se está hablando con el servidor para entrar?
        self.sincronizando = False   # ¿se está subiendo/bajando el progreso?
        self.mostrar_entrar()
        self.centrar()
        self.root.bind("<Configure>", self.al_redimensionar)

    def tam_menu(self, ancho):
        """(ancho, alto) de la ventana del menú para ese ancho en píxeles: nunca más grande que la pantalla."""
        pantalla_w, pantalla_h = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w = max(int(ANCHO * K_MIN), min(int(ancho), pantalla_w - 20))
        h = round(w * ALTO / ANCHO)
        if h > pantalla_h - 80:
            h = pantalla_h - 80
            w = round(h * ANCHO / ALTO)
        return w, h

    def poner_ventana(self, ancho):
        w, h = self.tam_menu(ancho)
        self.root.geometry(f"{w}x{h}")

    def centrar(self):
        w, h = self.tam_menu(self.datos["menu_ancho"] or ANCHO)
        x = max(0, (self.root.winfo_screenwidth() - w) // 2)
        y = max(0, (self.root.winfo_screenheight() - h) // 3)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

    def e(self, n):
        """Un tamaño de diseño pasado a píxeles reales (según lo grande que esté la ventana)."""
        return max(1, int(round(n * self.K)))

    def al_redimensionar(self, ev):
        """La ventana ha cambiado de tamaño: se vuelve a dibujar la pantalla (cuando se deja de mover)."""
        if ev.widget is not self.root or ev.width < 100 or ev.height < 100:
            return
        k = round(max(K_MIN, min(K_MAX, min(ev.width / ANCHO, ev.height / ALTO))) * 50) / 50
        en_lista = self.volver is not None and self.volver[0] == self.mostrar_lista
        cambia_alto = en_lista and abs(ev.height - self.tam[1]) >= 8
        if abs(k - self.K) < 0.001 and not cambia_alto:
            return
        self.K_nueva = k
        if self.cita is not None:
            self.root.after_cancel(self.cita)
        self.cita = self.root.after(120, self.reconstruir)

    def entradas(self, w):
        """Las cajas de texto que hay dentro de w, en orden."""
        r = []
        for hijo in w.winfo_children():
            if isinstance(hijo, tk.Entry):
                r.append(hijo)
            r.extend(self.entradas(hijo))
        return r

    def reconstruir(self):
        """Dibuja otra vez la pantalla con la escala nueva, sin perder lo que había escrito."""
        self.cita = None
        if self.volver is None or self.pantalla is None or self.root.state() not in ("normal", "zoomed"):
            return
        textos = [en.get() for en in self.entradas(self.pantalla)]
        lista = getattr(self, "lienzo", None) if self.volver[0] == self.mostrar_lista else None
        try:
            fraccion = lista.yview()[0] if lista is not None else 0.0
        except tk.TclError:
            fraccion = 0.0
        self.K = self.K_nueva
        self.tam = (self.root.winfo_width(), self.root.winfo_height())
        funcion, args = self.volver
        funcion(*args)
        for en, texto in zip(self.entradas(self.pantalla), textos):
            en.delete(0, "end")          # (puede traer ya algo, como el último usuario)
            en.insert(0, texto)
        if self.volver[0] == self.mostrar_lista:
            self.root.update_idletasks()
            self.lienzo.yview_moveto(fraccion)
            self.actualizar_barra()

    def cambiar_pantalla(self):
        """Quita la pantalla que había y las teclas que tenía."""
        Lienzo.K_FIJA = self.K           # los dibujos de esta pantalla salen a la escala de la ventana
        if self.pantalla is not None:
            self.pantalla.destroy()
        for tecla in ["<Return>", "<Escape>"] + [str(i) for i in range(1, 10)]:
            self.root.unbind(tecla)
        self.pantalla = tk.Frame(self.root, bg=FONDO)
        self.pantalla.pack(fill="both", expand=True)
        return self.pantalla

    def pildora(self, c, x0, y0, x1, y1, texto, comando, color=None, hover=None,
                fg="white", tamano=12):
        """Botón redondeado dibujado en un Canvas (cambia de color al pasar el ratón)."""
        color, hover = color or AZUL, hover or AZUL_OSC
        self.n_botones += 1
        tag = f"boton{self.n_botones}"
        fondo = redondo(c, x0, y0, x1, y1, (y1 - y0) / 2, fill=color, outline="", tags=tag)
        c.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=texto, fill=fg,
                      font=(FUENTE, tamano, "bold"), tags=tag)
        c.tag_bind(tag, "<Enter>", lambda e: (c.itemconfigure(fondo, fill=hover), c.configure(cursor="hand2")))
        c.tag_bind(tag, "<Leave>", lambda e: (c.itemconfigure(fondo, fill=color), c.configure(cursor="")))
        c.tag_bind(tag, "<ButtonRelease-1>", lambda e: comando())
        return fondo

    def enlace(self, c, x, y, texto, comando, anchor="center", tamano=10, subrayado=False):
        """Texto en el que se puede hacer clic."""
        self.n_botones += 1
        tag = f"enlace{self.n_botones}"
        t = c.create_text(x, y, text=texto, anchor=anchor, fill=AZUL, tags=tag,
                          font=(FUENTE, tamano, "bold underline" if subrayado else "bold"))
        c.tag_bind(tag, "<Enter>", lambda e: c.configure(cursor="hand2"))
        c.tag_bind(tag, "<Leave>", lambda e: c.configure(cursor=""))
        c.tag_bind(tag, "<ButtonRelease-1>", lambda e: comando())
        return t

    def campo(self, c, x, y, ancho, texto, oculto=False):
        """Una caja de texto con su etiqueta (la etiqueta en y, la caja justo debajo)."""
        c.create_text(x, y, text=texto, anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10, "bold"))
        marco = tk.Frame(c, bg=BORDE, padx=self.e(2), pady=self.e(2))
        e = tk.Entry(marco, font=(FUENTE, self.e(13)), show="•" if oculto else "", relief="flat", bd=0,
                     bg=CAMPO, fg=TEXTO, insertbackground=TEXTO, highlightthickness=0)
        e.pack(fill="both", expand=True, ipady=self.e(6), padx=self.e(8))
        e.bind("<FocusIn>", lambda ev: marco.configure(bg=AZUL))
        e.bind("<FocusOut>", lambda ev: marco.configure(bg=BORDE))
        c.create_window(x, y + 12, window=marco, anchor="nw", width=ancho, height=42)
        return e

    def cuenta_actual(self):
        return self.datos["usuarios"].get((self.usuario or "").lower())

    # ============================================================== ENTRAR / CREAR CUENTA
    # Con SERVIDOR puesto, las cuentas viven en el servidor del grupo: entras con tu usuario
    # desde cualquier ordenador y tu progreso te sigue. Aquí se guarda una copia (con la
    # contraseña picada) para poder entrar y jugar también sin internet.
    def servidor(self):
        """La dirección del servidor de cuentas, o None si no hay (todo queda en este ordenador)."""
        return nube.limpiar_url(SERVIDOR) if nube is not None else None

    def mostrar_entrar(self, crear=False):
        self.volver = (self.mostrar_entrar, (crear,))
        p = self.cambiar_pantalla()
        self.creando = crear
        self.ver = False
        c = Lienzo(p, width=ANCHO, height=ALTO, bg=FONDO, highlightthickness=0)
        c.pack()
        self.lienzo_login = c
        fondo_ventana(c)
        servidor = self.servidor()

        # fila con los iconos de los juegos
        n = min(len(JUEGOS), 5)
        ancho_fila = n * 64 + (n - 1) * 14
        for k in range(n):
            ic = Lienzo(c, width=64, height=64, highlightthickness=0,
                           bg=mezclar(ARRIBA, ABAJO, 56 / ALTO))
            c.create_window((ANCHO - ancho_fila) / 2 + k * 78, 24, window=ic, anchor="nw")
            self.dibujar_icono(ic, JUEGOS[k])

        c.create_text(ANCHO / 2 + 2, 122, text="MIS JUEGOS", fill=SOMBRA, font=(FUENTE, 34, "bold"))
        c.create_text(ANCHO / 2, 120, text="MIS JUEGOS", fill=TEXTO, font=(FUENTE, 34, "bold"))
        c.create_text(ANCHO / 2, 154, text="Videojuegos y juegos de mesa", fill=TEXTO_SUAVE,
                      font=(FUENTE, 12))

        # la tarjeta del formulario
        y0 = 186
        cx0, cx1 = 110, ANCHO - 110
        n_campos = 3 if crear else 2
        y_fin = y0 + 72 + 78 * (n_campos - 1) + 54          # donde acaba la última caja
        y1 = y_fin + 140
        redondo(c, cx0 + 4, y0 + 6, cx1 + 4, y1 + 6, 22, fill=SOMBRA, outline="", stipple="gray50")
        redondo(c, cx0, y0, cx1, y1, 22, fill=PANEL, outline=BORDE, width=2)
        c.create_text(ANCHO / 2, y0 + 27, text="Crea tu cuenta" if crear else "Entra con tu usuario",
                      fill=TEXTO, font=(FUENTE, 15, "bold"))
        if servidor:
            c.create_text(ANCHO / 2, y0 + 47, text="Tu cuenta sirve en cualquier ordenador",
                          fill=TEXTO_SUAVE, font=(FUENTE, 9))

        ancho = cx1 - cx0 - 60
        y = y0 + 72
        self.e_usuario = self.campo(c, cx0 + 30, y, ancho, "Usuario")
        y += 78
        self.e_clave = self.campo(c, cx0 + 30, y, ancho, "Contraseña", True)
        self.t_ver = self.enlace(c, cx1 - 30, y, "Mostrar", self.alternar_clave, anchor="e")
        self.e_clave2 = self.e_codigo = None
        if crear:
            y += 78
            if servidor:                             # repetir contraseña y código del grupo, en una fila
                mitad = (ancho - 12) / 2
                self.e_clave2 = self.campo(c, cx0 + 30, y, mitad, "Repite la contraseña", True)
                self.e_codigo = self.campo(c, cx0 + 30 + mitad + 12, y, mitad, "Código del grupo", True)
            else:
                self.e_clave2 = self.campo(c, cx0 + 30, y, ancho, "Repite la contraseña", True)

        self.aviso_id = c.create_text(ANCHO / 2, y_fin + 26, text="", fill=ROJO, font=(FUENTE, 10),
                                      width=ancho, justify="center")
        self.pildora(c, cx0 + 30, y_fin + 52, cx1 - 30, y_fin + 98,
                     "Crear cuenta" if crear else "Entrar", self.enviar, tamano=13)
        self.enlace(c, ANCHO / 2, y_fin + 120,
                    "Ya tengo cuenta: entrar" if crear else "¿No tienes cuenta? Crea una",
                    lambda: self.mostrar_entrar(not crear), subrayado=True)

        c.create_text(24, ALTO - 30, text="Enter: seguir  ·  Esc: salir", anchor="w",
                      fill=TEXTO_SUAVE, font=(FUENTE, 10))
        self.pildora(c, ANCHO - 112, ALTO - 46, ANCHO - 24, ALTO - 16, "Salir", self.root.destroy,
                     GRIS_BOTON, GRIS_BOTON_ENCIMA, TEXTO_GRIS, 10)

        self.root.bind("<Return>", lambda e: self.enviar())
        self.root.bind("<Escape>", lambda e: self.root.destroy())
        if self.datos["ultimo"] and not crear:      # se acuerda del último que entró
            self.e_usuario.insert(0, self.datos["ultimo"])
            self.e_clave.focus_set()
        else:
            self.e_usuario.focus_set()

    def alternar_clave(self):
        self.ver = not self.ver
        self.lienzo_login.itemconfigure(self.t_ver, text="Ocultar" if self.ver else "Mostrar")
        self.mostrar_clave()

    def mostrar_clave(self):
        for e in (self.e_clave, self.e_clave2):
            if e is not None:
                e.configure(show="" if self.ver else "•")

    def enviar(self):
        if self.ocupado:                             # ya se está hablando con el servidor
            return
        nombre = self.e_usuario.get().strip()
        clave = self.e_clave.get()
        clave_min = nombre.lower()
        usuarios = self.datos["usuarios"]
        servidor = self.servidor()
        if self.creando:
            if not nombre_valido(nombre):
                return self.avisar("El usuario tiene que tener de 3 a 16 letras, números, _ o - (sin espacios).")
            if clave_min in usuarios:
                return self.avisar("Ese usuario ya existe. Elige otro, o entra con él.")
            if len(clave) < 4:
                return self.avisar("La contraseña tiene que tener al menos 4 caracteres.")
            if clave != self.e_clave2.get():
                return self.avisar("Las dos contraseñas no son iguales.")
            if servidor:                             # la cuenta se crea en el servidor
                codigo = self.e_codigo.get().strip()
                if not codigo:
                    return self.avisar("Escribe el código del grupo (te lo da quien montó el servidor).")
                return self.hablar_servidor(servidor, nombre, clave, codigo)
            sal = secrets.token_hex(16)
            usuarios[clave_min] = {"nombre": nombre, "sal": sal, "clave": picar(clave, sal),
                                   "creado": datetime.date.today().isoformat(), "tema": TEMA_ACTUAL}
            return self.entrar_como(nombre)
        if not nombre or not clave:
            return self.avisar("Escribe tu usuario y tu contraseña.")
        cuenta = usuarios.get(clave_min)
        if isinstance(cuenta, dict) and clave_correcta(cuenta, clave):
            if self.entrar_como(cuenta.get("nombre", nombre)) and servidor:
                self.al_dia(servidor, clave)         # bajar lo más nuevo del servidor
            return
        if servidor:        # no está aquí, o la contraseña ha cambiado en otro ordenador: se pregunta al servidor
            return self.hablar_servidor(servidor, nombre, clave, None, habia_cuenta=cuenta is not None)
        self.avisar("Usuario o contraseña incorrectos.")

    def entrar_como(self, nombre, mensaje="Elige un juego", color=None):
        """Guarda quién ha entrado y enseña la lista de juegos. Devuelve False si no ha podido."""
        cuenta = self.datos["usuarios"].get(nombre.lower(), {})
        if cuenta.get("tema") in TEMAS:              # cada usuario tiene su estilo de fondo
            aplicar_tema(cuenta["tema"])
            self.root.configure(bg=FONDO)
        self.datos["ultimo"] = nombre
        self.datos["tema"] = TEMA_ACTUAL
        try:
            guardar_usuarios(self.datos)
        except OSError:
            self.avisar("No he podido guardar usuarios.json en esta carpeta.")
            return False
        self.usuario = nombre
        self.filtro = "todos"
        self.mostrar_lista(mensaje, color)
        return True

    def hablar_servidor(self, url, nombre, clave, codigo, habia_cuenta=False):
        """Entrar (codigo None) o crear la cuenta en el servidor; si va bien, se guarda la copia
        en este ordenador, se baja el progreso y se entra."""
        crear = codigo is not None
        otros = self.otros_usuarios(nombre)
        base = carpeta_juegos()

        def trabajo():
            if crear:
                n, token, error, sin_red = nube.registrar(url, nombre, clave, codigo)
            else:
                n, token, error, sin_red = nube.entrar(url, nombre, clave)
            if error:
                return None, None, error, sin_red, None
            return n, token, None, False, nube.sincronizar(url, token, base, n, otros)

        def hecho(res):
            self.ocupado = False
            if self.usuario is not None:             # mientras tanto ya ha entrado alguien
                return
            if res is None:
                return self.avisar("Algo ha fallado al hablar con el servidor. Prueba otra vez.")
            n, token, error, sin_red, sinc = res
            if sin_red and habia_cuenta:
                return self.avisar("Usuario o contraseña incorrectos. (Si la cambiaste en otro ordenador, "
                                   "hace falta internet para entrar con la nueva.)")
            if sin_red:
                return self.avisar(f"{error} Prueba otra vez en unos segundos." +
                                   ("" if crear else " (Sin internet solo puedes entrar en un ordenador "
                                                     "donde ya hayas entrado antes.)"))
            if error:
                return self.avisar(error)
            if not nombre_valido(n or ""):
                n = nombre
            usuarios = self.datos["usuarios"]
            copia = json.loads(json.dumps(self.datos))
            cuenta = usuarios.get(n.lower())
            if not isinstance(cuenta, dict):
                cuenta = {"creado": datetime.date.today().isoformat(), "tema": TEMA_ACTUAL}
            sal = secrets.token_hex(16)               # copia para entrar sin internet
            cuenta.update(nombre=n, sal=sal, clave=picar(clave, sal), nube={"url": url, "token": token})
            usuarios[n.lower()] = cuenta
            subidos, bajados, err = sinc
            if err:
                ok = self.entrar_como(n, f"Has entrado, pero sin sincronizar: {err}", ROJO)
            elif bajados:
                ok = self.entrar_como(n, f"Tu progreso ya está aquí ({bajados} archivo(s))", VERDE)
            else:
                ok = self.entrar_como(n, "Cuenta creada: ya puedes entrar desde cualquier ordenador"
                                      if crear else "Elige un juego", VERDE if crear else None)
            if not ok:
                self.datos = copia

        self.ocupado = True
        self.avisar("Conectando con el servidor…", TEXTO_SUAVE)
        self.en_segundo_plano(trabajo, hecho)

    def al_dia(self, url, clave):
        """Después de entrar con la copia de este ordenador: se renueva la sesión con el servidor
        y se sincroniza el progreso (en segundo plano; mientras tanto no se puede abrir un juego).
        Sin internet no pasa nada: se juega igual y se sincroniza la próxima vez."""
        if self.sincronizando:
            return
        nombre = self.usuario
        cuenta = self.cuenta_actual()
        otros = self.otros_usuarios(nombre)
        base = carpeta_juegos()
        en_linea = isinstance(cuenta.get("nube"), dict)
        self.sincronizando = True
        if en_linea:
            self.poner_subtitulo("Sincronizando tu progreso…", TEXTO_SUAVE)

        def trabajo():
            _, token, error, sin_red = nube.entrar(url, nombre, clave)
            if error:
                return None, error, sin_red, None
            return token, None, False, nube.sincronizar(url, token, base, nombre, otros)

        def hecho(res):
            self.sincronizando = False
            token, error, sin_red, sinc = res or (None, "ha fallado.", False, None)
            if token and self.cuenta_actual() is cuenta:
                cuenta["nube"] = {"url": url, "token": token}
                try:
                    guardar_usuarios(self.datos)
                except OSError:
                    pass
            if token:
                subidos, bajados, err = sinc
                if err:
                    self.poner_subtitulo(f"Sin sincronizar: {err}", ROJO)
                elif bajados:
                    self.poner_subtitulo(f"Progreso puesto al día ({bajados} archivo(s) nuevos)", VERDE)
                else:
                    self.poner_subtitulo("Progreso al día", VERDE)
            elif not en_linea:
                # una cuenta antigua que solo está en este ordenador (no existe en el servidor)
                if not sin_red:
                    self.poner_subtitulo("Esta cuenta es solo de este ordenador: súbela en Ajustes → Servidor", DORADO)
            elif sin_red:
                self.poner_subtitulo("Sin internet: juegas igual y se sincroniza la próxima vez", DORADO)
            elif "incorrectos" in (error or "").lower():
                self.poner_subtitulo("Tu contraseña cambió en otro ordenador: cierra sesión y entra con la nueva",
                                     DORADO)
            else:
                self.poner_subtitulo(f"Sin sincronizar: {error}", ROJO)
        self.en_segundo_plano(trabajo, hecho)

    def avisar(self, texto, color=None):
        try:
            self.lienzo_login.itemconfigure(self.aviso_id, text=texto, fill=color or ROJO)
        except tk.TclError:
            pass                                     # esa pantalla ya no está

    # ============================================================== SINCRONIZAR EL PROGRESO
    def nube_actual(self):
        """{"url", "token"} si el usuario que ha entrado tiene la cuenta en el servidor; si no, None."""
        datos = (self.cuenta_actual() or {}).get("nube")
        if nube is None or not isinstance(datos, dict) or not datos.get("url") or not datos.get("token"):
            return None
        return datos

    def otros_usuarios(self, nombre):
        """Los nombres de los demás usuarios de este ordenador (para no mezclar sus archivos)."""
        return [c.get("nombre", u) if isinstance(c, dict) else u
                for u, c in self.datos["usuarios"].items() if u != nombre.lower()]

    def en_segundo_plano(self, trabajo, al_terminar):
        """Hace trabajo() en otro hilo (la ventana no se congela mientras habla con el servidor)
        y luego, ya aquí, al_terminar(resultado). Si trabajo() falla, el resultado es None.
        El hilo no es "daemon": si cierras el lanzador a medias, la subida termina igual."""
        caja = []

        def hilo_trabajo():
            try:
                caja.append(trabajo())
            except Exception:                        # nunca debería pasar: nube.py no lanza
                pass

        hilo = threading.Thread(target=hilo_trabajo)
        hilo.start()

        def mirar():
            if hilo.is_alive():
                self.root.after(100, mirar)
            else:
                al_terminar(caja[0] if caja else None)
        self.root.after(100, mirar)

    def poner_subtitulo(self, texto, color):
        try:
            self.subtitulo.configure(text=texto, fg=color)
        except (AttributeError, tk.TclError):
            pass                                     # ahora no se ve la lista

    def sincronizar(self):
        """Sube lo más nuevo de aquí y baja lo más nuevo del servidor (en segundo plano).
        Se usa al cerrar cada juego."""
        datos = self.nube_actual()
        if datos is None or self.sincronizando:
            return
        url, token, nombre = datos["url"], datos["token"], self.usuario
        otros = self.otros_usuarios(nombre)
        base = carpeta_juegos()
        self.sincronizando = True

        def hecho(res):
            self.sincronizando = False
            subidos, bajados, error = res or (0, 0, "ha fallado la sincronización.")
            if error:
                if "sesión" in error.lower():
                    error += " Cierra sesión y vuelve a entrar."
                self.poner_subtitulo(f"Sin sincronizar: {error}", ROJO)
            else:
                self.poner_subtitulo(f"Progreso guardado en el servidor (subidos {subidos})", VERDE)
        self.en_segundo_plano(lambda: nube.sincronizar(url, token, base, nombre, otros), hecho)

    # ============================================================== AJUSTES
    def mostrar_ajustes(self, pestana=None, mensaje="", ok=False):
        if pestana:
            self.aj_tab = pestana
        self.volver = (self.mostrar_ajustes, (None, mensaje, ok))
        p = self.cambiar_pantalla()
        c = Lienzo(p, width=ANCHO, height=ALTO, bg=FONDO, highlightthickness=0)
        c.pack()
        self.lienzo_aj = c
        fondo_ventana(c)

        self.pildora(c, 24, 24, 140, 58, "← Volver", self.mostrar_lista, GRIS_BOTON,
                     GRIS_BOTON_ENCIMA, TEXTO_GRIS, 11)
        c.create_text(ANCHO / 2 + 2, 42, text="Ajustes", fill=SOMBRA, font=(FUENTE, 26, "bold"))
        c.create_text(ANCHO / 2, 40, text="Ajustes", fill=TEXTO, font=(FUENTE, 26, "bold"))
        en_linea = "  ·  en el servidor" if self.nube_actual() else ""
        c.create_text(ANCHO / 2, 74, text=f"Usuario: {self.usuario}{en_linea}", fill=DORADO,
                      font=(FUENTE, 12, "bold"))

        opciones = [("aspecto", "Aspecto"), ("ventana", "Ventana"), ("usuario", "Usuario"),
                    ("clave", "Contraseña")]
        if self.servidor():
            opciones.append(("servidor", "Servidor"))
        elif self.aj_tab == "servidor":
            self.aj_tab = "aspecto"
        w = 112 if len(opciones) == 4 else 104
        x = (ANCHO - (len(opciones) * w + (len(opciones) - 1) * 8)) / 2
        for clave, nombre in opciones:
            activa = clave == self.aj_tab
            self.pildora(c, x, 100, x + w, 134, nombre, lambda k=clave: self.mostrar_ajustes(k),
                         AZUL if activa else TARJETA, AZUL_OSC if activa else TARJETA_ENCIMA,
                         "white" if activa else TEXTO_SUAVE, 10)
            x += w + 8

        cx0, cx1, y0, y1 = 60, ANCHO - 60, 156, ALTO - 66
        redondo(c, cx0 + 4, y0 + 6, cx1 + 4, y1 + 6, 22, fill=SOMBRA, outline="", stipple="gray50")
        redondo(c, cx0, y0, cx1, y1, 22, fill=PANEL, outline=BORDE, width=2)
        self.aj_msg = c.create_text(ANCHO / 2, 0, text="", fill=VERDE if ok else ROJO,
                                    font=(FUENTE, 10, "bold"), width=cx1 - cx0 - 60, justify="center")
        self.aj_entradas = []
        self.aj_accion = None
        if self.aj_tab == "aspecto":
            self.ajustes_aspecto(c, cx0, cx1, y0)
            c.coords(self.aj_msg, ANCHO / 2, y1 - 22)
        elif self.aj_tab == "ventana":
            self.ajustes_ventana(c, cx0, cx1, y0)
            c.coords(self.aj_msg, ANCHO / 2, y0 + 388)
        elif self.aj_tab == "servidor":
            self.ajustes_servidor(c, cx0, cx1, y0)
        elif self.aj_tab == "usuario":
            self.ajustes_usuario(c, cx0, cx1, y0)
        else:
            self.ajustes_clave(c, cx0, cx1, y0)
        c.itemconfigure(self.aj_msg, text=mensaje)

        c.create_text(24, ALTO - 30, text="Esc: volver a los juegos", anchor="w", fill=TEXTO_SUAVE,
                      font=(FUENTE, 10))
        self.root.bind("<Escape>", lambda e: self.mostrar_lista())
        self.root.bind("<Return>", lambda e: self.aj_accion and self.aj_accion())
        if self.aj_entradas:
            self.aj_entradas[0].focus_set()

    def ajustes_aspecto(self, c, cx0, cx1, y0):
        c.create_text(cx0 + 30, y0 + 30, text="Estilo de fondo", anchor="w", fill=TEXTO,
                      font=(FUENTE, 15, "bold"))
        c.create_text(cx0 + 30, y0 + 54, text="Elige cómo se ve el lanzador. Se guarda en tu cuenta.",
                      anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10))
        w, h, hueco = 150, 104, 20
        x_ini = cx0 + (cx1 - cx0 - (3 * w + 2 * hueco)) / 2
        for k, (clave, t) in enumerate(TEMAS.items()):
            x = x_ini + (k % 3) * (w + hueco)
            y = y0 + 84 + (k // 3) * (h + 44)
            tag = f"tema_{clave}"
            elegido = clave == TEMA_ACTUAL
            degradado(c, x + 4, y + 4, x + w - 4, y + h - 4, t["ARRIBA"], t["ABAJO"], pasos=16, tag=tag)
            redondo(c, x + 14, y + 40, x + w - 14, y + 64, 8, fill=t["TARJETA"], outline=t["BORDE"], tags=tag)
            redondo(c, x + 20, y + 47, x + 70, y + 57, 5, fill=t["TEXTO_SUAVE"], outline="", tags=tag)
            redondo(c, x + 14, y + 72, x + 70, y + 92, 10, fill=t["AZUL"], outline="", tags=tag)
            redondo(c, x, y, x + w, y + h, 8, fill="", outline=AZUL if elegido else BORDE,
                    width=4 if elegido else 2, tags=tag)
            c.create_text(x + w / 2, y + h + 18, text=("✔ " if elegido else "") + t["nombre"],
                          fill=DORADO if elegido else TEXTO, font=(FUENTE, 11, "bold"), tags=tag)
            c.tag_bind(tag, "<Enter>", lambda e: c.configure(cursor="hand2"))
            c.tag_bind(tag, "<Leave>", lambda e: c.configure(cursor=""))
            c.tag_bind(tag, "<ButtonRelease-1>", lambda e, k=clave: self.poner_tema(k))

    def poner_tema(self, clave):
        aplicar_tema(clave)
        self.root.configure(bg=FONDO)
        self.datos["tema"] = clave
        cuenta = self.cuenta_actual()
        if cuenta is not None:
            cuenta["tema"] = clave
        try:
            guardar_usuarios(self.datos)
            self.mostrar_ajustes("aspecto", f"Estilo «{TEMAS[clave]['nombre']}» guardado.", True)
        except OSError:
            self.mostrar_ajustes("aspecto", "No he podido guardar el estilo en usuarios.json.")

    def ajustes_ventana(self, c, cx0, cx1, y0):
        c.create_text(cx0 + 30, y0 + 28, text="Tamaño de las ventanas", anchor="w", fill=TEXTO,
                      font=(FUENTE, 15, "bold"))
        c.create_text(cx0 + 30, y0 + 52, text="Elige cuántos píxeles de ancho. Vale para todos los usuarios.",
                      anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10))
        total = cx1 - cx0 - 60
        self.entradas_tam = {}
        bloques = (("menu", "Menú", y0 + 90, [480, 640, 800, 1000]),
                   ("juegos", "Juegos", y0 + 244, [0, 800, 960, 1200, 1440]))
        for clave, nombre, y, presets in bloques:
            guardado = self.datos[clave + "_ancho"]
            actual = guardado or (ANCHO if clave == "menu" else 0)
            c.create_text(cx0 + 30, y, text=nombre, anchor="w", fill=DORADO, font=(FUENTE, 13, "bold"))
            c.create_text(cx1 - 30, y, anchor="e", fill=TEXTO_SUAVE, font=(FUENTE, 10),
                          text="tamaño original" if not guardado else f"ahora: {guardado} px")
            n, hueco = len(presets), 8
            w = (total - hueco * (n - 1)) / n
            for k, px in enumerate(presets):
                x = cx0 + 30 + k * (w + hueco)
                activa = px == actual
                self.pildora(c, x, y + 16, x + w, y + 46, "Original" if px == 0 else f"{px} px",
                             lambda p=px, cl=clave: self.poner_tam(cl, p),
                             AZUL if activa else TARJETA, AZUL_OSC if activa else TARJETA_ENCIMA,
                             "white" if activa else TEXTO_SUAVE, 10)
            en = self.campo(c, cx0 + 30, y + 62, total - 118, "Otro ancho, en píxeles")
            en.insert(0, str(guardado) if guardado else "")
            self.entradas_tam[clave] = en
            self.pildora(c, cx1 - 30 - 104, y + 74, cx1 - 30, y + 116, "Aplicar",
                         lambda cl=clave: self.poner_tam(cl, None), tamano=11)
        self.pildora(c, cx0 + 30, y0 + 404, cx1 - 30, y0 + 440, "Volver a los tamaños originales",
                     self.restablecer_tam, GRIS_BOTON, GRIS_BOTON_ENCIMA, TEXTO_GRIS, 10)
        self.aj_entradas = list(self.entradas_tam.values())

        def aplicar_enter():
            foco = self.root.focus_get()
            for clave, en in self.entradas_tam.items():
                if foco is en:
                    return self.poner_tam(clave, None)
        self.aj_accion = aplicar_enter

    def poner_tam(self, clave, px):
        """Guarda el ancho elegido (px; None = el que está escrito en la caja). 0 = el original."""
        if px is None:
            texto = self.entradas_tam[clave].get().strip().lower().replace("px", "").strip()
            if not texto.isdigit():
                return self.aj_avisar("Escribe un número de píxeles, por ejemplo 800.")
            px = int(texto)
        pantalla = self.root.winfo_screenwidth()
        minimo = int(ANCHO * K_MIN) if clave == "menu" else 320
        if px and not minimo <= px <= pantalla:
            return self.aj_avisar(f"El ancho tiene que estar entre {minimo} y {pantalla} píxeles.")
        anterior = self.datos[clave + "_ancho"]
        self.datos[clave + "_ancho"] = px
        try:
            guardar_usuarios(self.datos)
        except OSError:
            self.datos[clave + "_ancho"] = anterior
            return self.aj_avisar("No he podido guardar usuarios.json en esta carpeta.")
        if clave == "menu":
            self.poner_ventana(px or ANCHO)
            texto = "Menú" + (f": {px} px." if px else ": tamaño original.")
        else:
            texto = "Juegos" + (f": {px} px (se verá al abrir un juego)." if px else ": tamaño original.")
        self.mostrar_ajustes("ventana", texto, True)

    def restablecer_tam(self):
        antes = (self.datos["menu_ancho"], self.datos["juegos_ancho"])
        self.datos["menu_ancho"] = self.datos["juegos_ancho"] = 0
        try:
            guardar_usuarios(self.datos)
        except OSError:
            self.datos["menu_ancho"], self.datos["juegos_ancho"] = antes
            return self.aj_avisar("No he podido guardar usuarios.json en esta carpeta.")
        self.poner_ventana(ANCHO)
        self.mostrar_ajustes("ventana", "Tamaños originales.", True)

    def ajustes_servidor(self, c, cx0, cx1, y0):
        """Ver si tu cuenta está en el servidor y, si es una cuenta antigua de este ordenador, subirla."""
        ancho = cx1 - cx0 - 60
        c.create_text(cx0 + 30, y0 + 30, text="Tu cuenta en el servidor", anchor="w", fill=TEXTO,
                      font=(FUENTE, 15, "bold"))
        if self.nube_actual():
            c.create_text(ANCHO / 2, y0 + 120, width=ancho, justify="center", fill=TEXTO_SUAVE,
                          font=(FUENTE, 11),
                          text=f"✔ Tu cuenta está en el servidor del grupo ({self.servidor()}).\n\n"
                               "Puedes entrar con tu usuario desde cualquier ordenador y tu progreso te sigue.")
            c.coords(self.aj_msg, ANCHO / 2, y0 + 220)
            return
        c.create_text(cx0 + 30, y0 + 64, anchor="nw", width=ancho, fill=TEXTO_SUAVE, font=(FUENTE, 10),
                      text="Ahora mismo esta cuenta (y su progreso) solo está en este ordenador. Súbela al "
                           "servidor para poder entrar con ella desde cualquier sitio. Se queda con el "
                           "mismo nombre y la misma contraseña.")
        e1 = self.campo(c, cx0 + 30, y0 + 130, ancho, "Tu contraseña", True)
        e2 = self.campo(c, cx0 + 30, y0 + 208, ancho, "Código del grupo (te lo da quien montó el servidor)", True)
        self.aj_entradas = [e1, e2]
        c.coords(self.aj_msg, ANCHO / 2, y0 + 292)
        self.pildora(c, cx0 + 30, y0 + 318, cx1 - 30, y0 + 362, "Subir mi cuenta al servidor",
                     self.subir_cuenta, tamano=13)
        self.aj_accion = self.subir_cuenta

    def subir_cuenta(self):
        """Crea en el servidor una cuenta antigua de este ordenador (mismo nombre y contraseña)
        y sube su progreso. Si ese nombre ya está en el servidor con la misma contraseña, se une."""
        if self.ocupado or self.sincronizando:
            return
        clave, codigo = (e.get() for e in self.aj_entradas)
        codigo = codigo.strip()
        cuenta, url, nombre = self.cuenta_actual(), self.servidor(), self.usuario
        if cuenta is None or url is None or not clave_correcta(cuenta, clave):
            return self.aj_avisar("La contraseña no es correcta.")
        if not codigo:
            return self.aj_avisar("Escribe el código del grupo.")
        otros = self.otros_usuarios(nombre)
        base = carpeta_juegos()

        def trabajo():
            n, token, error, sin_red = nube.registrar(url, nombre, clave, codigo)
            if error and not sin_red and "existe" in error:      # ya está: ¿es la misma persona?
                n, token, error2, sin_red = nube.entrar(url, nombre, clave)
                if error2:
                    error = ("Ese nombre ya lo usa otra cuenta del servidor. Si es tuya, la contraseña "
                             "tiene que ser la misma que la de aquí.")
                else:
                    error = None
            if error:
                return None, error, sin_red, None
            return token, None, False, nube.sincronizar(url, token, base, nombre, otros)

        def hecho(res):
            self.ocupado = False
            token, error, sin_red, sinc = res or (None, "Algo ha fallado. Prueba otra vez.", False, None)
            if self.usuario != nombre:
                return
            if sin_red:
                return self.aj_avisar("No puedo conectar con el servidor: hace falta internet.")
            if error:
                return self.aj_avisar(error)
            cuenta["nube"] = {"url": url, "token": token}
            try:
                guardar_usuarios(self.datos)
            except OSError:
                del cuenta["nube"]
                return self.aj_avisar("No he podido guardar usuarios.json en esta carpeta.")
            subidos, bajados, err = sinc
            texto = (f"¡Hecho! Tu cuenta ya está en el servidor. Progreso subido: {subidos} archivo(s)."
                     if not err else f"Cuenta subida, pero el progreso no: {err} Se subirá al cerrar un juego.")
            self.mostrar_ajustes("servidor", texto, not err)

        self.ocupado = True
        self.aj_avisar("Subiendo tu cuenta…", True)
        self.en_segundo_plano(trabajo, hecho)

    def ajustes_en_linea(self, c, cx0, cx1, y0):
        que = "nombre de usuario"
        c.create_text(cx0 + 30, y0 + 30, text=f"Cambiar {que}", anchor="w", fill=TEXTO,
                      font=(FUENTE, 15, "bold"))
        c.create_text(ANCHO / 2, y0 + 120, width=cx1 - cx0 - 60, justify="center", fill=TEXTO_SUAVE,
                      font=(FUENTE, 11),
                      text=f"Tu cuenta está en el servidor del grupo ({self.nube_actual()['url']}).\n\n"
                           f"Por ahora la {que} no se puede cambiar desde aquí.")
        c.coords(self.aj_msg, ANCHO / 2, y0 + 220)

    def ajustes_usuario(self, c, cx0, cx1, y0):
        ancho = cx1 - cx0 - 60
        c.create_text(cx0 + 30, y0 + 30, text="Cambiar nombre de usuario", anchor="w", fill=TEXTO,
                      font=(FUENTE, 15, "bold"))
        c.create_text(cx0 + 30, y0 + 54, text="Tu progreso en los juegos se va contigo al nombre nuevo.",
                      anchor="w", fill=TEXTO_SUAVE, font=(FUENTE, 10))
        e1 = self.campo(c, cx0 + 30, y0 + 90, ancho, "Nuevo nombre de usuario")
        e1.insert(0, self.usuario or "")
        e2 = self.campo(c, cx0 + 30, y0 + 168, ancho, "Tu contraseña actual", True)
        self.aj_entradas = [e1, e2]
        c.coords(self.aj_msg, ANCHO / 2, y0 + 250)
        self.pildora(c, cx0 + 30, y0 + 278, cx1 - 30, y0 + 322, "Guardar nombre", self.guardar_nombre, tamano=13)
        self.aj_accion = self.guardar_nombre

    def ajustes_clave(self, c, cx0, cx1, y0):
        ancho = cx1 - cx0 - 60
        c.create_text(cx0 + 30, y0 + 30, text="Cambiar contraseña", anchor="w", fill=TEXTO,
                      font=(FUENTE, 15, "bold"))
        e1 = self.campo(c, cx0 + 30, y0 + 78, ancho, "Contraseña actual", True)
        e2 = self.campo(c, cx0 + 30, y0 + 156, ancho, "Contraseña nueva (mínimo 4 caracteres)", True)
        e3 = self.campo(c, cx0 + 30, y0 + 234, ancho, "Repite la contraseña nueva", True)
        self.aj_entradas = [e1, e2, e3]
        c.coords(self.aj_msg, ANCHO / 2, y0 + 322)
        self.pildora(c, cx0 + 30, y0 + 348, cx1 - 30, y0 + 392, "Cambiar contraseña", self.guardar_clave, tamano=13)
        self.aj_accion = self.guardar_clave

    def aj_avisar(self, texto, ok=False):
        self.lienzo_aj.itemconfigure(self.aj_msg, text=texto, fill=VERDE if ok else ROJO)

    def guardar_nombre_servidor(self, nuevo, clave):
        """Cambia el nombre de una cuenta que está en el servidor: primero allí (con su progreso) y luego aquí."""
        if self.ocupado or self.sincronizando:
            return
        datos, viejo, cuenta = self.nube_actual(), self.usuario, self.cuenta_actual()

        def trabajo():
            return nube.cambiar_nombre(datos["url"], viejo, clave, nuevo)

        def hecho(res):
            self.ocupado = False
            if self.usuario != viejo or self.cuenta_actual() is not cuenta:
                return
            n, token, error, sin_red = res or (None, None, "Algo ha fallado. Prueba otra vez.", False)
            if sin_red:
                return self.aj_avisar("No hay conexión con el servidor: para cambiar el nombre hace falta internet.")
            if error:
                return self.aj_avisar(error)
            nombre = n or nuevo
            usuarios = self.datos["usuarios"]
            copia = json.loads(json.dumps(self.datos))
            usuarios.pop(viejo.lower(), None)
            cuenta["nombre"] = nombre
            cuenta["nube"] = {"url": datos["url"], "token": token}
            usuarios[nombre.lower()] = cuenta
            self.datos["ultimo"] = nombre
            try:
                guardar_usuarios(self.datos)
            except OSError:
                self.datos.clear()
                self.datos.update(copia)
                return self.aj_avisar("Se cambió en el servidor, pero no he podido guardarlo aquí: "
                                      f"cierra sesión y entra como «{nombre}».")
            movidos, conflictos = migrar_progreso(viejo, nombre, {u for u in usuarios if u != nombre.lower()})
            self.usuario = nombre
            texto = f"Listo: ahora eres «{nombre}». Progreso movido: {movidos} archivo(s)."
            if conflictos:
                texto += f" {conflictos} no se pudieron mover porque ya existían."
            texto += " En tus otros ordenadores, entra con el nombre nuevo."
            self.mostrar_ajustes("usuario", texto, conflictos == 0)

        self.ocupado = True
        self.aj_avisar("Cambiando el nombre en el servidor…", True)
        self.en_segundo_plano(trabajo, hecho)

    def guardar_nombre(self):
        nuevo = self.aj_entradas[0].get().strip()
        cuenta = self.cuenta_actual()
        viejo, usuarios = self.usuario, self.datos["usuarios"]
        if cuenta is None or not clave_correcta(cuenta, self.aj_entradas[1].get()):
            return self.aj_avisar("La contraseña actual no es correcta.")
        if not nombre_valido(nuevo):
            return self.aj_avisar("El usuario tiene que tener de 3 a 16 letras, números, _ o - (sin espacios).")
        if nuevo == viejo:
            return self.aj_avisar("Ese ya es tu nombre de usuario.")
        if nuevo.lower() != viejo.lower() and nuevo.lower() in usuarios:
            return self.aj_avisar("Ese usuario ya existe. Elige otro.")
        if self.nube_actual():
            return self.guardar_nombre_servidor(nuevo, self.aj_entradas[1].get())
        copia = json.loads(json.dumps(self.datos))              # por si hay que deshacer
        usuarios.pop(viejo.lower())
        cuenta["nombre"] = nuevo
        usuarios[nuevo.lower()] = cuenta
        self.datos["ultimo"] = nuevo
        try:
            guardar_usuarios(self.datos)
        except OSError:
            self.datos = copia
            return self.aj_avisar("No he podido guardar usuarios.json en esta carpeta.")
        otros = {u for u in usuarios if u != nuevo.lower()}
        movidos, conflictos = migrar_progreso(viejo, nuevo, otros)
        self.usuario = nuevo
        texto = f"Listo: ahora eres «{nuevo}». Progreso movido: {movidos} archivo(s)."
        if conflictos:
            texto += f" {conflictos} no se pudieron mover porque ya existían."
        self.mostrar_ajustes("usuario", texto, conflictos == 0)

    def guardar_clave_servidor(self, actual, nueva, repite):
        """Cambia la contraseña de una cuenta que está en el servidor (y la copia de este ordenador)."""
        if self.ocupado or self.sincronizando:
            return
        if not actual:
            return self.aj_avisar("Escribe tu contraseña actual.")
        if len(nueva) < 4:
            return self.aj_avisar("La contraseña nueva tiene que tener al menos 4 caracteres.")
        if nueva != repite:
            return self.aj_avisar("Las dos contraseñas nuevas no son iguales.")
        if nueva == actual:
            return self.aj_avisar("La contraseña nueva es igual que la actual.")
        datos, nombre, cuenta = self.nube_actual(), self.usuario, self.cuenta_actual()

        def trabajo():
            return nube.cambiar_clave(datos["url"], nombre, actual, nueva)

        def hecho(res):
            self.ocupado = False
            if self.usuario != nombre or self.cuenta_actual() is not cuenta:
                return
            n, token, error, sin_red = res or (None, None, "Algo ha fallado. Prueba otra vez.", False)
            if sin_red:
                return self.aj_avisar("No hay conexión con el servidor: para cambiar la contraseña hace falta internet.")
            if error:
                return self.aj_avisar(error)
            antes = (cuenta.get("sal"), cuenta.get("clave"), cuenta.get("nube"))
            cuenta["sal"] = secrets.token_hex(16)
            cuenta["clave"] = picar(nueva, cuenta["sal"])
            cuenta["nube"] = {"url": datos["url"], "token": token}
            try:
                guardar_usuarios(self.datos)
            except OSError:
                cuenta["sal"], cuenta["clave"], cuenta["nube"] = antes
                return self.aj_avisar("Se cambió en el servidor, pero no he podido guardarla aquí: "
                                      "entra otra vez con la contraseña nueva.")
            self.mostrar_ajustes("clave", "Contraseña cambiada en el servidor. En tus otros ordenadores "
                                          "entra con la nueva.", True)

        self.ocupado = True
        self.aj_avisar("Cambiando la contraseña en el servidor…", True)
        self.en_segundo_plano(trabajo, hecho)

    def guardar_clave(self):
        actual, nueva, repite = (e.get() for e in self.aj_entradas)
        if self.nube_actual():
            return self.guardar_clave_servidor(actual, nueva, repite)
        cuenta = self.cuenta_actual()
        if cuenta is None or not clave_correcta(cuenta, actual):
            return self.aj_avisar("La contraseña actual no es correcta.")
        if len(nueva) < 4:
            return self.aj_avisar("La contraseña nueva tiene que tener al menos 4 caracteres.")
        if nueva != repite:
            return self.aj_avisar("Las dos contraseñas nuevas no son iguales.")
        if nueva == actual:
            return self.aj_avisar("La contraseña nueva es igual que la actual.")
        antes = (cuenta.get("sal"), cuenta.get("clave"))
        cuenta["sal"] = secrets.token_hex(16)
        cuenta["clave"] = picar(nueva, cuenta["sal"])
        try:
            guardar_usuarios(self.datos)
        except OSError:
            cuenta["sal"], cuenta["clave"] = antes
            return self.aj_avisar("No he podido guardar usuarios.json en esta carpeta.")
        self.mostrar_ajustes("clave", "Contraseña cambiada.", True)

    # ============================================================== LISTA DE JUEGOS
    def mostrar_lista(self, mensaje="Elige un juego", color=None):
        self.volver = (self.mostrar_lista, ())
        color = color or TEXTO_SUAVE
        p = self.cambiar_pantalla()
        self.destino = {}
        e = self.e

        # --- pie y ayuda (se colocan primero para que siempre quepan): mensajes y botón de salir
        pie = tk.Frame(p, bg=PANEL)
        pie.pack(fill="x", side="bottom")
        self.subtitulo = tk.Label(pie, text=mensaje, bg=PANEL, fg=color, font=(FUENTE, e(11)))
        self.subtitulo.pack(side="left", padx=e(22), pady=e(12))
        tk.Button(pie, text="Salir", command=self.root.destroy, font=(FUENTE, e(11), "bold"),
                  relief="flat", bd=0, bg=GRIS_BOTON, fg=TEXTO_GRIS, activebackground=GRIS_BOTON_ENCIMA,
                  activeforeground=TEXTO_GRIS, highlightthickness=0, padx=e(18), pady=e(4),
                  cursor="hand2").pack(side="right", padx=e(22), pady=e(10))
        ayuda = tk.Label(p, text=f"Arrastra la lista o usa la rueda  ·  Teclas 1 a {max(1, min(len(JUEGOS), 9))} para jugar  ·  Esc: salir",
                         bg=FONDO, fg=TEXTO_SUAVE, font=(FUENTE, e(9)))
        ayuda.pack(side="bottom", pady=(e(6), e(4)))

        # --- cabecera con degradado, avatar y nombre
        cab = Lienzo(p, width=ANCHO, height=108, bg=FONDO, highlightthickness=0)
        cab.pack()
        degradado(cab, 0, 0, ANCHO, 108, ARRIBA, mezclar(ARRIBA, ABAJO, 0.6), pasos=24)
        cab.create_oval(26, 26, 78, 78, fill=AZUL, outline=mezclar(AZUL, "#ffffff", 0.4), width=2)
        cab.create_text(52, 52, text=(self.usuario or "?")[:1].upper(), fill="white",
                        font=(FUENTE, 22, "bold"))
        cab.create_text(96, 40, text="MIS JUEGOS", anchor="w", fill=TEXTO, font=(FUENTE, 24, "bold"))
        cab.create_text(96, 72, text=f"Hola, {self.usuario}", anchor="w", fill=DORADO,
                        font=(FUENTE, 13, "bold"))
        self.pildora(cab, ANCHO - 262, 38, ANCHO - 176, 72, "Ajustes", self.mostrar_ajustes,
                     GRIS_BOTON, GRIS_BOTON_ENCIMA, TEXTO_GRIS, 10)
        self.pildora(cab, ANCHO - 166, 38, ANCHO - 24, 72, "Cerrar sesión", self.cerrar_sesion,
                     GRIS_BOTON, GRIS_BOTON_ENCIMA, TEXTO_GRIS, 10)

        # --- pestañas: Todos / Videojuegos / Juegos de mesa / Deportes / Casino
        tabs = Lienzo(p, width=ANCHO, height=58, bg=FONDO, highlightthickness=0)
        tabs.pack()
        opciones = [("todos", "Todos", len(JUEGOS))]
        for clave, nombre in CATEGORIAS:
            opciones.append((clave, nombre, sum(1 for j in JUEGOS if categoria_de(j) == clave)))
        x = 22
        for clave, nombre, cuantos in opciones:
            texto = f"{nombre}  {cuantos}"
            ancho = 7 * len(texto) + 22
            activa = clave == self.filtro
            self.pildora(tabs, x, 12, x + ancho, 46, texto,
                         lambda k=clave: self.cambiar_filtro(k),
                         AZUL if activa else TARJETA, AZUL_OSC if activa else TARJETA_ENCIMA,
                         "white" if activa else TEXTO_SUAVE, tamano=9)
            x += ancho + 6

        # --- la lista, con scroll (se arrastra con el ratón, o con la rueda); ocupa lo que sobra
        p.update_idletasks()
        alto_ventana = self.root.winfo_height()
        if alto_ventana > 200:
            libre = alto_ventana - e(108) - e(58) - pie.winfo_reqheight() - ayuda.winfo_reqheight() - e(14)
            self.lista_alto = max(e(140), libre)
        else:
            self.lista_alto = e(LISTA_ALTO)
        marco = tk.Frame(p, bg=FONDO)
        marco.pack()
        self.lienzo = tk.Canvas(marco, width=e(LISTA_ANCHO), height=self.lista_alto, bg=FONDO, highlightthickness=0)
        self.lienzo.pack(side="left")
        self.barra = tk.Canvas(marco, width=e(8), height=self.lista_alto, bg=FONDO, highlightthickness=0)
        self.barra.pack(side="left", padx=(e(10), 0))
        self.interior = tk.Frame(self.lienzo, bg=FONDO)
        self.lienzo.create_window((0, 0), window=self.interior, anchor="nw", width=e(LISTA_ANCHO))
        self.llenar_lista()
        ayuda.configure(text=f"Arrastra la lista o usa la rueda  ·  Teclas 1 a {max(1, min(len(self.visibles), 9))} para jugar  ·  Esc: salir")
        self.interior.update_idletasks()
        self.lienzo.configure(scrollregion=(0, 0, e(LISTA_ANCHO), self.alto_total()))
        self.interior.bind("<Configure>", self.al_cambiar_interior)
        self.enlazar_scroll(self.lienzo)
        self.barra.bind("<ButtonPress-1>", self.mover_barra)
        self.barra.bind("<B1-Motion>", self.mover_barra)
        self.actualizar_barra()

        self.root.bind("<Escape>", lambda e: self.root.destroy())
        for k in range(min(len(self.visibles), 9)):
            self.root.bind(str(k + 1), lambda e, k=k: self.jugar(self.visibles[k]))
        self.root.focus_set()

    def cambiar_filtro(self, filtro):
        self.filtro = filtro
        self.mostrar_lista()

    def cerrar_sesion(self):
        if self.sincronizando:
            return self.poner_subtitulo("Espera un momento: se está sincronizando tu progreso…", DORADO)
        self.usuario = None
        self.mostrar_entrar()

    def llenar_lista(self):
        """Crea las tarjetas (con un título por cada categoría si se ven todas)."""
        self.visibles = []
        numero = 0
        for clave, nombre in CATEGORIAS:
            if self.filtro not in ("todos", clave):
                continue
            indices = [i for i, j in enumerate(JUEGOS) if categoria_de(j) == clave]
            if not indices:
                continue
            if self.filtro == "todos":
                tk.Label(self.interior, text=f"{nombre.upper()}   ·   {len(indices)}", bg=FONDO, fg=DORADO,
                         font=(FUENTE, self.e(10), "bold"), anchor="w").pack(fill="x", padx=self.e(6),
                                                                              pady=(self.e(10), self.e(2)))
            for i in indices:
                numero += 1
                self.crear_tarjeta(self.interior, i, JUEGOS[i], numero)
                self.visibles.append(i)
        if not self.visibles:
            tk.Label(self.interior, text="Todavía no hay juegos aquí.", bg=FONDO, fg=TEXTO_SUAVE,
                     font=(FUENTE, self.e(12))).pack(pady=self.e(40))

    def crear_tarjeta(self, padre, i, juego, numero):
        existe = os.path.exists(self.ruta(juego))
        color = juego.get("color", "#888888")
        c = Lienzo(padre, width=LISTA_ANCHO, height=TARJETA_ALTO, bg=FONDO, highlightthickness=0)
        c.pack(pady=self.e(5))
        fondo = redondo(c, 3, 3, LISTA_ANCHO - 3, TARJETA_ALTO - 3, 18, fill=TARJETA, outline=BORDE, width=2)
        redondo(c, 3, 22, 10, TARJETA_ALTO - 22, 3, fill=color, outline="")          # franja de color
        c.create_oval(24, 34, 52, 62, fill=CAMPO, outline="")
        c.create_text(38, 48, text=str(numero), fill=TEXTO, font=(FUENTE, 12, "bold"))
        icono = Lienzo(c, width=64, height=64, bg=TARJETA, highlightthickness=0)
        c.create_window(66, 16, window=icono, anchor="nw")
        self.dibujar_icono(icono, juego)
        c.create_text(148, 34, text=juego["nombre"], anchor="w", fill=TEXTO, font=(FUENTE, 15, "bold"))
        desc = juego["descripcion"] if existe else f"No encuentro {juego['archivo']} en esta carpeta"
        c.create_text(148, 66, text=desc, anchor="w", width=250, fill=TEXTO_SUAVE if existe else ROJO,
                      font=(FUENTE, 10))
        boton = redondo(c, LISTA_ANCHO - 118, 30, LISTA_ANCHO - 22, 66, 18,
                        fill=AZUL if existe else GRIS_BOTON, outline="")
        c.create_text(LISTA_ANCHO - 70, 48, text="Jugar" if existe else "No disponible",
                      fill="white" if existe else TEXTO_SUAVE, font=(FUENTE, 11 if existe else 9, "bold"))

        # al pasar el ratón por encima, la tarjeta se ilumina
        def encima(_e=None):
            c.itemconfigure(fondo, fill=TARJETA_ENCIMA, outline=color)
            icono.configure(bg=TARJETA_ENCIMA)
            if existe:
                c.itemconfigure(boton, fill=AZUL_OSC)
                c.configure(cursor="hand2")

        def fuera(_e=None):
            x, y = c.winfo_pointerxy()
            if c.winfo_containing(x, y) in (c, icono):      # sigue encima (solo cambió de widget)
                return
            c.itemconfigure(fondo, fill=TARJETA, outline=BORDE)
            icono.configure(bg=TARJETA)
            c.itemconfigure(boton, fill=AZUL if existe else GRIS_BOTON)
            c.configure(cursor="")

        for w in (c, icono):
            w.bind("<Enter>", encima)
            w.bind("<Leave>", fuera)
            if existe:
                self.destino[w] = i

    # -------------------------------------------------------------- scroll de la lista
    def alto_total(self):
        return max(self.interior.winfo_reqheight(), 1)

    def al_cambiar_interior(self, _e=None):
        self.lienzo.configure(scrollregion=(0, 0, self.e(LISTA_ANCHO), self.alto_total()))
        self.actualizar_barra()

    def ir_a(self, arriba):
        """Pone la lista de modo que la píxel 'arriba' quede en el borde superior."""
        total = self.alto_total()
        arriba = max(0, min(arriba, max(0, total - self.lista_alto)))
        self.lienzo.yview_moveto(arriba / total)
        self.actualizar_barra()

    def mover_lista(self, dy):
        self.ir_a(self.lienzo.canvasy(0) + dy)

    def actualizar_barra(self):
        b = self.barra
        b.delete("all")
        total = self.alto_total()
        h, ancho = self.lista_alto, self.e(8)
        if total <= h:
            return
        redondo(b, 0, 0, ancho, h, ancho / 2, fill=PANEL, outline="")
        alto = max(self.e(34), h * h / total)
        y0 = self.lienzo.canvasy(0) / (total - h) * (h - alto)
        redondo(b, 0, y0, ancho, y0 + alto, ancho / 2, fill=AZUL, outline="")

    def mover_barra(self, e):
        self.ir_a(e.y / self.lista_alto * self.alto_total() - self.lista_alto / 2)

    def enlazar_scroll(self, w):
        """Rueda del ratón y arrastre en la lista y en todo lo que hay dentro."""
        w.bind("<MouseWheel>", self.rueda, add="+")
        w.bind("<Button-4>", lambda e: self.mover_lista(-self.e(70)), add="+")
        w.bind("<Button-5>", lambda e: self.mover_lista(self.e(70)), add="+")
        w.bind("<ButtonPress-1>", self.agarrar, add="+")
        w.bind("<B1-Motion>", self.arrastrar, add="+")
        w.bind("<ButtonRelease-1>", self.soltar_lista, add="+")
        for hijo in w.winfo_children():
            self.enlazar_scroll(hijo)

    def rueda(self, e):
        self.mover_lista(-self.e(70) if e.delta > 0 else self.e(70))

    def agarrar(self, e):
        self.inicio_y = e.y_root
        self.inicio_arriba = self.lienzo.canvasy(0)
        self.movido = False

    def arrastrar(self, e):
        dy = e.y_root - self.inicio_y
        if abs(dy) > 5:
            self.movido = True
        if self.movido:
            self.ir_a(self.inicio_arriba - dy)       # arrastrar hacia arriba = bajar la lista

    def soltar_lista(self, e):
        if not self.movido:                          # un clic normal (no un arrastre): abrir el juego
            i = self.destino.get(e.widget)
            if i is not None:
                self.jugar(i)

    # -------------------------------------------------------------- iconos
    def dibujar_icono(self, c, juego):
        color = juego.get("color", "#888888")
        if juego.get("icono") == "bomba":
            c.create_rectangle(6, 6, 58, 58, fill="#f6f7fa", outline=BORDE)
            c.create_rectangle(17, 9, 47, 21, fill="#1a1d24", outline="")
            c.create_text(32, 15, text="9,9", fill="#3ddc5a", font=(FUENTE, 8, "bold"))
            c.create_line(37, 31, 43, 25, fill="#5a4a3a", width=2)          # mecha
            c.create_oval(41, 22, 46, 27, fill="#ffb347", outline="")       # chispa
            c.create_oval(19, 27, 41, 49, fill="#20232b", outline="")       # bomba
            c.create_oval(24, 31, 29, 36, fill="#5b6070", outline="")       # brillo
            c.create_line(8, 54, 56, 54, fill=color, width=3)
        elif juego.get("icono") == "mazmorra":
            # logotipo: puerta de piedra con portal morado, dos antorchas y corona de brasas
            c.create_rectangle(6, 6, 58, 58, fill="#1b1426", outline=BORDE)
            for x in (12, 49):                                              # antorchas
                c.create_rectangle(x, 36, x + 3, 48, fill="#7a4f30", outline="")
                c.create_polygon(x - 2, 36, x + 1, 26, x + 1.5, 31, x + 4, 27, x + 5, 36,
                                 fill="#ff9a2a", outline="")
                c.create_polygon(x, 36, x + 1.5, 31, x + 3, 36, fill="#ffe27a", outline="")
            c.create_rectangle(16, 28, 48, 56, fill="#7d8794", outline="#3a4350", width=2)   # piedra
            c.create_oval(16, 14, 48, 42, fill="#7d8794", outline="#3a4350", width=2)
            c.create_rectangle(22, 30, 42, 56, fill="#0c0814", outline="")                   # hueco
            c.create_oval(22, 20, 42, 40, fill="#0c0814", outline="")
            c.create_oval(25, 26, 39, 52, fill=color, outline="")                            # portal
            c.create_oval(29, 32, 35, 46, fill="#d9c2ff", outline="")
            c.create_polygon(21, 14, 20, 7, 26, 11, 32, 5, 38, 11, 44, 7, 43, 14,
                             fill="#ff8a2a", outline="#8a2a1a")                              # corona
            c.create_oval(30.5, 9, 33.5, 12, fill="#ffe27a", outline="")
            c.create_line(8, 56, 56, 56, fill=color, width=3)
        elif juego.get("icono") == "billar":
            # logotipo: mesa verde con bola 8, bola rayada, bolsillo y taco
            c.create_rectangle(6, 6, 58, 58, fill="#6b3f1d", outline=BORDE)               # madera
            c.create_rectangle(11, 11, 53, 53, fill=color, outline="#0f6b38", width=2)    # tela
            c.create_oval(8, 8, 20, 20, fill="#070707", outline="")                       # bolsillo
            c.create_line(54, 56, 30, 32, fill="#d9a65a", width=3)                        # taco
            c.create_line(31, 33, 27, 29, fill="#74c0e8", width=3)
            c.create_oval(30, 17, 46, 33, fill="#151515", outline="")                     # bola 8
            c.create_oval(35, 22, 41, 28, fill="#fdfdf8", outline="")
            c.create_text(38, 25, text="8", fill="#111111", font=(FUENTE, 6, "bold"))
            c.create_oval(17, 31, 29, 43, fill="#f6f6ef", outline="#0b0b0b")              # bola rayada
            c.create_rectangle(17, 35, 29, 39, fill="#f2c230", outline="")
            c.create_oval(19, 33, 22, 36, fill="#ffffff", outline="")                     # brillo
            c.create_line(8, 56, 56, 56, fill=color, width=3)
        elif juego.get("icono") == "ajedrez":
            # logotipo: tablero con un rey blanco
            for f in range(4):
                for k in range(4):
                    c.create_rectangle(6 + k * 13, 6 + f * 13, 19 + k * 13, 19 + f * 13, outline="",
                                       fill="#f0d9b5" if (f + k) % 2 == 0 else "#b58863")
            c.create_rectangle(6, 6, 58, 58, fill="", outline=BORDE)
            c.create_polygon(23, 50, 41, 50, 45, 33, 38, 27, 26, 27, 19, 33, fill="#fbfaf3",
                             outline="#1c1c1c", width=2)                                       # cuerpo
            c.create_rectangle(19, 49, 45, 54, fill="#fbfaf3", outline="#1c1c1c", width=2)      # base
            c.create_polygon(30, 8, 34, 8, 34, 13, 39, 13, 39, 17, 34, 17, 34, 27, 30, 27, 30, 17,
                             25, 17, 25, 13, 30, 13, fill="#fbfaf3", outline="#1c1c1c", width=2)  # cruz
        elif juego.get("icono") == "lucha":
            # logotipo: dos luchadores frente a frente y una bola de energía en medio
            c.create_rectangle(6, 6, 58, 58, fill="#1d1830", outline=BORDE)
            c.create_rectangle(6, 40, 58, 58, fill="#3a2a40", outline="")                  # suelo
            c.create_rectangle(6, 6, 58, 24, fill="#2c1f45", outline="")                   # cielo
            for x, col, d in ((15, "#4aa8ff", 1), (49, "#ff5a4a", -1)):
                c.create_oval(x - 4, 21, x + 4, 29, fill=col, outline="")                   # cabeza
                c.create_line(x, 29, x, 41, fill=col, width=4)                              # cuerpo
                c.create_line(x, 41, x - 4 * d, 53, fill=col, width=4)                      # piernas
                c.create_line(x, 41, x + 5 * d, 53, fill=col, width=4)
                c.create_line(x, 32, x + 11 * d, 33, fill=col, width=3)                     # brazo estirado
                c.create_line(x, 32, x - 5 * d, 37, fill=col, width=3)
            c.create_oval(24, 22, 40, 38, fill="#ff9a2a", outline="", stipple="gray50")     # brillo
            c.create_oval(27, 25, 37, 35, fill="#ffe27a", outline="#ff9a2a", width=2)       # bola
            c.create_oval(30, 28, 34, 32, fill="#ffffff", outline="")
            c.create_line(8, 56, 56, 56, fill=color, width=3)
        elif juego.get("icono") == "cumbre":
            # logotipo: montaña nevada de noche, una estrella y un escalador con bufanda roja
            c.create_rectangle(6, 6, 58, 58, fill="#1b2a5a", outline=BORDE)
            c.create_rectangle(6, 30, 58, 58, fill="#25336e", outline="")
            c.create_polygon(6, 58, 6, 44, 20, 32, 30, 42, 40, 36, 58, 50, 58, 58, fill="#34457f", outline="")
            c.create_polygon(10, 58, 34, 14, 58, 58, fill="#4a5fa8", outline="")              # montaña
            c.create_polygon(34, 14, 28, 25, 31, 23, 34, 27, 37, 23, 40, 25, fill="#f4f8ff", outline="")  # nieve
            c.create_polygon(34, 14, 40, 25, 37, 23, 34, 27, fill="#c9d8ff", outline="")
            c.create_polygon(48, 10, 49.5, 14, 54, 14, 50.5, 17, 52, 21, 48, 18.5, 44, 21, 45.5, 17,
                             42, 14, 46.5, 14, fill="#ffe27a", outline="")                    # estrella
            c.create_oval(24, 36, 30, 42, fill="#ffd9b0", outline="")                         # escalador
            c.create_rectangle(24, 41, 30, 49, fill=color, outline="")
            c.create_line(24, 40, 18, 39, fill="#ff5a6a", width=3)                            # bufanda
            c.create_line(8, 56, 56, 56, fill=color, width=3)
        elif juego.get("icono") == "salman":
            # logotipo: cielo con colinas, Salman (bola amarilla con bufanda roja) y una gotita azul
            c.create_rectangle(6, 6, 58, 58, fill="#a6dcd0", outline=BORDE)
            c.create_rectangle(6, 6, 58, 26, fill="#c5ebdf", outline="")                      # cielo
            c.create_oval(-4, 36, 34, 74, fill="#8fcb9e", outline="")                         # colinas
            c.create_oval(24, 40, 70, 80, fill="#5f9f6a", outline="")
            c.create_rectangle(6, 50, 58, 58, fill="#8b6b4a", outline="")                     # suelo
            c.create_rectangle(6, 47, 58, 51, fill="#6fbf4a", outline="")                     # hierba
            c.create_polygon(48, 12, 53, 22, 51, 27, 45, 27, 43, 22, fill="#58c8f5", outline="#2f8fc0")  # gotita
            c.create_oval(46, 20, 49, 23, fill="#ffffff", outline="")
            c.create_oval(12, 24, 38, 50, fill=color, outline="#9a6d12", width=2)              # Salman
            c.create_oval(18, 35, 32, 48, fill="#fff0b8", outline="")                         # barriga
            c.create_oval(21, 30, 25, 35, fill="#14121f", outline="")                         # ojos
            c.create_oval(27, 30, 31, 35, fill="#14121f", outline="")
            c.create_line(13, 40, 37, 38, fill="#e4572e", width=4)                            # bufanda
            c.create_line(15, 41, 9, 46, fill="#e4572e", width=3)
        elif juego.get("icono") == "futbol":
            # logotipo: campo visto desde arriba, una ficha roja, una azul y el balón en el centro
            c.create_rectangle(6, 6, 58, 58, fill=color, outline=BORDE)
            for k in range(0, 52, 13):
                c.create_rectangle(6 + k, 6, 19 + k, 58, fill="#27963f" if (k // 13) % 2 else color, outline="")
            c.create_rectangle(10, 10, 54, 54, fill="", outline="#f4f8ef", width=2)           # líneas
            c.create_line(32, 10, 32, 54, fill="#f4f8ef", width=2)
            c.create_oval(22, 22, 42, 42, fill="", outline="#f4f8ef", width=2)
            c.create_rectangle(6, 24, 12, 40, fill="#d6e3cb", outline="#1c2a96", width=2)     # porterías
            c.create_rectangle(52, 24, 58, 40, fill="#d6e3cb", outline="#1c2a96", width=2)
            c.create_oval(14, 25, 28, 39, fill="#e5392f", outline="#7d130d", width=2)         # ficha roja
            c.create_oval(37, 25, 51, 39, fill="#2f7fe0", outline="#0e377d", width=2)         # ficha azul
            c.create_oval(28, 28, 36, 36, fill="#ffffff", outline="#151515", width=2)         # balón
            c.create_oval(30.5, 30.5, 33.5, 33.5, fill="#222222", outline="")
        elif juego.get("icono") == "blackjack":
            # logotipo: mesa de fieltro con dos cartas (A y 10) y una ficha
            c.create_rectangle(6, 6, 58, 58, fill="#0f5a36", outline=BORDE)
            c.create_oval(10, 40, 54, 70, fill="#0b4a2c", outline="")
            c.create_polygon(14, 46, 14, 16, 34, 16, 34, 46, fill="#fbfaf3", outline="#1c1c1c", width=2)
            c.create_text(19, 22, text="A", fill="#1c1c1c", font=(FUENTE, 9, "bold"))
            c.create_text(24, 36, text="♠", fill="#1c1c1c", font=(FUENTE, 16))
            c.create_polygon(26, 48, 26, 18, 46, 18, 46, 48, fill="#fbfaf3", outline="#1c1c1c", width=2)
            c.create_text(33, 24, text="10", fill=color, font=(FUENTE, 8, "bold"))
            c.create_text(37, 38, text="♥", fill=color, font=(FUENTE, 16))
            c.create_oval(36, 40, 56, 56, fill=color, outline="#ffffff", width=2)            # ficha
            c.create_oval(41, 44, 51, 52, fill="", outline="#ffffff")
            c.create_text(46, 48, text="21", fill="#ffffff", font=(FUENTE, 6, "bold"))
        else:
            iniciales = "".join(p[0] for p in juego["nombre"].split()[:2]).upper()
            c.create_oval(6, 6, 58, 58, fill=color, outline="")
            c.create_text(32, 32, text=iniciales, fill="white", font=(FUENTE, 18, "bold"))

    # -------------------------------------------------------------- abrir un juego
    @staticmethod
    def py_de_carpeta(carpeta):
        """El .py que hay que abrir dentro de la carpeta de un juego."""
        pys = sorted(a for a in os.listdir(carpeta) if a.lower().endswith(".py"))
        preferidos = ("main.py", "mazmorras.py", "mazmorra.py", "juego.py",
                      os.path.basename(carpeta).lower() + ".py")
        for p in preferidos:
            for a in pys:
                if a.lower() == p:
                    return os.path.join(carpeta, a)
        return os.path.join(carpeta, pys[0] if pys else "(sin .py)")

    def ruta(self, juego):
        """Dónde está el juego: en la carpeta de juegos (o junto a este archivo) con la ruta que
        pone en JUEGOS o, si no está ahí, se busca un archivo con ese nombre (sin mirar mayúsculas)
        en las subcarpetas, hasta 3 niveles."""
        for base in dict.fromkeys([carpeta_juegos(), CARPETA]):
            ruta = os.path.join(base, juego["archivo"])
            if os.path.isdir(ruta):                 # si pone una carpeta, buscar el .py de dentro
                return self.py_de_carpeta(ruta)
            if os.path.exists(ruta):
                return ruta
        buscado = os.path.basename(juego["archivo"]).lower()
        for carpeta, subcarpetas, archivos in os.walk(CARPETA):
            if carpeta[len(CARPETA):].count(os.sep) >= 3:
                subcarpetas[:] = []             # no bajar más de 3 niveles
            subcarpetas[:] = [d for d in sorted(subcarpetas) if not d.startswith((".", "__"))]
            for a in archivos:
                if a.lower() == buscado:
                    return os.path.join(carpeta, a)
        return os.path.join(carpeta_juegos(), juego["archivo"])

    def jugar(self, i):
        if self.proceso is not None or i >= len(JUEGOS) or self.usuario is None:
            return                                   # ya hay un juego abierto
        if self.sincronizando:                       # que no abra un progreso viejo
            return self.poner_subtitulo("Espera un momento: se está sincronizando tu progreso…", DORADO)
        juego = JUEGOS[i]
        ruta = self.ruta(juego)
        if not os.path.exists(ruta):
            self.subtitulo.configure(text=f"No encuentro {juego['archivo']}", fg=ROJO)
            return
        # se abre con el mismo Python que este lanzador, desde la carpeta del juego,
        # y con tu usuario:  python3 TimeBomb.py --usuario NOMBRE
        self.proceso = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--escalar", ruta,
                                         "--usuario", self.usuario,
                                         "--ancho", str(self.datos["juegos_ancho"])],
                                        cwd=os.path.dirname(ruta))
        self.root.withdraw()                         # esconder el lanzador mientras juegas
        self.esperar()

    def esperar(self):
        """Mira cada medio segundo si el juego se ha cerrado; entonces vuelve el lanzador."""
        if self.proceso.poll() is None:
            self.root.after(500, self.esperar)
            return
        error = self.proceso.returncode != 0         # el juego ha terminado con un error
        self.proceso = None
        if error:
            self.subtitulo.configure(text="El juego se ha cerrado con un error (mira la terminal)", fg=ROJO)
        else:
            self.subtitulo.configure(text="Elige un juego", fg=TEXTO_SUAVE)
        self.root.deiconify()
        self.root.lift()
        if self.nube_actual():                       # cuenta en línea: subir lo que has jugado
            if not error:
                self.subtitulo.configure(text="Subiendo tu progreso…", fg=TEXTO_SUAVE)
            self.sincronizar()

    def ejecutar(self):
        self.root.mainloop()


def main():
    args = sys.argv[1:]
    if len(args) >= 2 and args[0] == "--escalar":         # así abre el lanzador cada juego
        def valor(nombre, defecto):
            resto = args[2:]
            return resto[resto.index(nombre) + 1] if nombre in resto[:-1] else defecto
        ancho = valor("--ancho", "0")
        ejecutar_escalado(args[1], valor("--usuario", "invitado"), int(ancho) if ancho.isdigit() else 0)
    else:
        Lanzador().ejecutar()


if __name__ == "__main__":
    main()