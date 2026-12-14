# -*- coding: utf-8 -*-
"""
RED  -  conexión entre dos ordenadores de la misma red, para jugar online
=========================================================================
Va en la misma carpeta que Juegos.py. Solo usa la librería estándar de Python (socket, threading).

Cómo funciona
    1. Dentro del juego hay un botón «Online». Al pulsarlo se abre dialogo(): un jugador elige
       "Crear partida" (el anfitrión, que decide las reglas) y el otro "Unirme" con la dirección (IP)
       que le sale al anfitrión.
    2. Cuando los dos están conectados, dialogo() devuelve una Conexion.
    3. El juego se manda mensajes con el otro a través de ella.

Cómo lo usa un juego (ejemplo)
    try:
        import red
    except ImportError:
        red = None
    ...
    con, ip = red.dialogo(self.root, "ajedrez", usuario)   # (None si se cancela)
    if con:
        con.enviar("mov", m="e2e4")            # manda un mensaje {"t": "mov", "m": "e2e4"}
        for msg in con.recibir():              # los mensajes que han llegado (no espera)
            if msg["t"] == "mov": ...
            elif msg["t"] == "_desconectado": ...   # el otro se ha ido o se ha perdido la conexión
    con.rol          # "anfitrion" o "invitado"  (el anfitrión suele llevar el mando de la partida)
    con.rival        # el nombre del otro jugador
    con.cerrar()
"""

import json
import queue
import socket
import threading
import time

PUERTO = 5050
VERSION = 1
LATIDO = 2.0            # cada cuántos segundos se manda un "sigo aquí"
LIMITE = 12.0           # si pasa tanto sin recibir nada, se da por perdida la conexión


# ============================================================== utilidades
def ip_local():
    """La dirección de este ordenador en la red (la que tiene que escribir el otro jugador)."""
    for destino in (("8.8.8.8", 80), ("10.255.255.255", 1), ("192.168.255.255", 1)):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.connect(destino)                     # (no se envía nada: solo se mira por dónde saldría)
                ip = s.getsockname()[0]
            finally:
                s.close()
            if ip and not ip.startswith("127."):
                return ip
        except OSError:
            continue
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


def separar_direccion(texto, puerto=PUERTO):
    """'192.168.1.5' o '192.168.1.5:5051' -> ('192.168.1.5', 5051). None si no se entiende."""
    texto = (texto or "").strip()
    if not texto:
        return None
    ip, _, p = texto.partition(":")
    ip = ip.strip()
    if not ip or " " in ip:
        return None
    if p.strip():
        if not p.strip().isdigit() or not 1 <= int(p) <= 65535:
            return None
        puerto = int(p)
    return ip, puerto


def _leer_linea(sock, limite):
    """Lee una línea (un mensaje) del socket, esperando como mucho 'limite' segundos. None si falla."""
    fin = time.monotonic() + limite
    datos = b""
    while b"\n" not in datos:
        resto = fin - time.monotonic()
        if resto <= 0:
            return None
        sock.settimeout(resto)
        try:
            trozo = sock.recv(4096)
        except (OSError, socket.timeout):
            return None
        if not trozo:
            return None
        datos += trozo
        if len(datos) > 65536:
            return None
    linea, _, sobra = datos.partition(b"\n")
    try:
        return json.loads(linea.decode("utf-8")), sobra
    except ValueError:
        return None


def _mandar(sock, mensaje):
    sock.sendall((json.dumps(mensaje, separators=(",", ":")) + "\n").encode("utf-8"))


# ============================================================== la conexión
class Conexion:
    """Una conexión ya establecida con el otro jugador. Los mensajes son diccionarios {"t": tipo, ...}."""

    def __init__(self, sock, rol, rival, sobra=b""):
        self.sock = sock
        self.rol = rol                  # "anfitrion" o "invitado"
        self.rival = rival              # nombre del otro jugador
        self.viva = True
        self.motivo = ""                # por qué se ha cortado (si se ha cortado)
        self.cola = queue.Queue()
        self.ultimo = time.monotonic()  # cuándo llegó lo último
        self._envio = threading.Lock()
        self._aviso = threading.Lock()
        self._sobra = sobra
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)   # sin esperar a juntar paquetes
        except OSError:
            pass
        threading.Thread(target=self._leer, daemon=True).start()
        threading.Thread(target=self._latir, daemon=True).start()

    # ---------------------------------------------------------- lo que usan los juegos
    def enviar(self, t, **datos):
        """Manda un mensaje. Devuelve False si la conexión ya no funciona."""
        if not self.viva:
            return False
        datos["t"] = t
        try:
            with self._envio:
                self.sock.settimeout(5.0)
                _mandar(self.sock, datos)
            return True
        except (OSError, socket.timeout):
            self._caer("Se ha perdido la conexión con el otro jugador.")
            return False

    def recibir(self):
        """Los mensajes que han llegado desde la última vez (sin esperar). Si se corta la conexión,
        llega uno {"t": "_desconectado", "motivo": ...}."""
        r = []
        while True:
            try:
                r.append(self.cola.get_nowait())
            except queue.Empty:
                return r

    def cerrar(self):
        """Cierra la conexión avisando al otro."""
        if self.viva:
            try:
                with self._envio:
                    self.sock.settimeout(1.0)
                    _mandar(self.sock, {"t": "_adios"})
            except (OSError, socket.timeout):
                pass
        self.viva = False
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass

    # ---------------------------------------------------------- por dentro
    def _caer(self, motivo):
        with self._aviso:
            if not self.viva:
                return
            self.viva = False
            self.motivo = motivo
        self.cola.put({"t": "_desconectado", "motivo": motivo})
        try:
            self.sock.close()
        except OSError:
            pass

    def _leer(self):
        datos = self._sobra
        try:
            while self.viva:
                while b"\n" in datos:
                    linea, _, datos = datos.partition(b"\n")
                    self._llega(linea)
                self.sock.settimeout(LIMITE)
                try:
                    trozo = self.sock.recv(65536)
                except socket.timeout:
                    self._caer("Hace tiempo que no llega nada del otro jugador.")
                    return
                if not trozo:
                    self._caer("El otro jugador se ha desconectado.")
                    return
                self.ultimo = time.monotonic()
                datos += trozo
                if len(datos) > 1_000_000:
                    self._caer("Llegan datos que no entiendo.")
                    return
        except OSError:
            self._caer("Se ha perdido la conexión con el otro jugador.")

    def _llega(self, linea):
        try:
            msg = json.loads(linea.decode("utf-8"))
        except ValueError:
            return
        if not isinstance(msg, dict):
            return
        t = msg.get("t")
        if t == "_p":                       # el "sigo aquí": no se enseña a los juegos
            return
        if t == "_adios":
            self._caer("El otro jugador ha salido.")
            return
        self.cola.put(msg)

    def _latir(self):
        while self.viva:
            time.sleep(LATIDO)
            if self.viva:
                self.enviar("_p")


# ============================================================== buscar o abrir una partida
class Busqueda:
    """Abre la conexión en un hilo (anfitrión: espera a que alguien se una; invitado: se conecta)."""

    def __init__(self, juego, usuario, modo, ip="", puerto=PUERTO):
        self.juego, self.usuario, self.modo = juego, usuario, modo
        self.ip, self.puerto = ip, puerto
        self.conexion = None            # cuando esté lista
        self.error = ""                 # si algo falla
        self.servidor = None
        self.parar = False
        threading.Thread(target=self._anfitrion if modo == "anfitrion" else self._invitado, daemon=True).start()

    def cancelar(self):
        self.parar = True
        for s in (self.servidor,):
            try:
                if s:
                    s.close()
            except OSError:
                pass

    def _saludo(self):
        return {"t": "hola", "juego": self.juego, "nombre": self.usuario, "v": VERSION}

    def _anfitrion(self):
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("", self.puerto))
            srv.listen(1)
            srv.settimeout(0.3)
            self.servidor = srv
        except OSError as e:
            self.error = f"No puedo abrir el puerto {self.puerto} (¿ya hay una partida abierta?). {e}"
            return
        while not self.parar:
            try:
                sock, _ = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                return
            r = _leer_linea(sock, 3.0)
            if r is None or r[0].get("t") != "hola":
                sock.close()
                continue
            hola, sobra = r
            if hola.get("juego") != self.juego or hola.get("v") != VERSION:
                try:
                    _mandar(sock, {"t": "error", "texto": "No estamos jugando al mismo juego."})
                except OSError:
                    pass
                sock.close()
                continue
            try:
                _mandar(sock, self._saludo())
            except OSError:
                sock.close()
                continue
            srv.close()
            self.conexion = Conexion(sock, "anfitrion", str(hola.get("nombre", "Rival"))[:20], sobra)
            return

    def _invitado(self):
        try:
            sock = socket.create_connection((self.ip, self.puerto), timeout=6.0)
        except (OSError, socket.timeout):
            self.error = f"No consigo conectar con {self.ip}. Mira que la dirección esté bien y que el " \
                         "otro jugador ya haya creado la partida."
            return
        try:
            _mandar(sock, self._saludo())
            r = _leer_linea(sock, 5.0)
        except OSError:
            r = None
        if r is None:
            sock.close()
            self.error = "El otro ordenador no ha contestado."
            return
        resp, sobra = r
        if resp.get("t") == "error":
            sock.close()
            self.error = str(resp.get("texto", "No se ha podido entrar en la partida."))
            return
        if resp.get("t") != "hola" or resp.get("juego") != self.juego:
            sock.close()
            self.error = "El otro ordenador no está jugando a este juego."
            return
        self.conexion = Conexion(sock, "invitado", str(resp.get("nombre", "Rival"))[:20], sobra)


# ============================================================== la ventanita de "Online"
def dialogo(padre, juego, usuario, ip_inicial=""):
    """Ventana (encima del juego) para crear una partida o unirse a la de otro.
    Devuelve (conexion, ip_escrita): la conexion es None si se cancela o no se pudo conectar."""
    import tkinter as tk

    FONDO, PANEL, TEXTO, SUAVE = "#161b36", "#222a52", "#f2f4ff", "#a9b4e6"
    ORO, ROJO, VERDE, AZUL = "#ffd23f", "#ff7a7a", "#4ade80", "#4663e6"
    top = tk.Toplevel(padre)
    top.title(f"{juego.capitalize()} online")
    top.configure(bg=FONDO)
    top.resizable(False, False)
    ancho, alto = 460, 380
    x = padre.winfo_rootx() + max(0, (padre.winfo_width() - ancho) // 2)
    y = padre.winfo_rooty() + max(0, (padre.winfo_height() - alto) // 3)
    top.geometry(f"{ancho}x{alto}+{x}+{y}")
    try:
        top.transient(padre)
        top.grab_set()
    except tk.TclError:
        pass
    res = {"conexion": None, "ip": ip_inicial, "busqueda": None}

    def boton(padre_, texto, comando, color=AZUL):
        return tk.Button(padre_, text=texto, command=comando, font=("Helvetica", 12, "bold"), relief="flat",
                         bg=color, fg="white", activebackground=color, activeforeground="white",
                         padx=18, pady=7, cursor="hand2")

    cuerpo = tk.Frame(top, bg=FONDO)
    cuerpo.pack(fill="both", expand=True, padx=26, pady=20)

    def limpiar():
        for w in cuerpo.winfo_children():
            w.destroy()

    def cerrar():
        b = res["busqueda"]
        if b is not None:
            b.cancelar()
        top.destroy()

    def eleccion(error=""):
        limpiar()
        tk.Label(cuerpo, text="Jugar online", bg=FONDO, fg=TEXTO, font=("Helvetica", 18, "bold")).pack()
        tk.Label(cuerpo, text="Dos ordenadores de la misma red (mismo wifi o cable)", bg=FONDO, fg=SUAVE,
                 font=("Helvetica", 10)).pack(pady=(2, 14))
        boton(cuerpo, "Crear partida", crear, AZUL).pack(fill="x")
        tk.Label(cuerpo, text="Tú decides las reglas y se lo dices a tu compañero", bg=FONDO, fg=SUAVE,
                 font=("Helvetica", 9)).pack(pady=(2, 14))
        tk.Label(cuerpo, text="O únete a la partida de tu compañero:", bg=FONDO, fg=TEXTO,
                 font=("Helvetica", 11, "bold")).pack(anchor="w")
        entrada = tk.Entry(cuerpo, font=("Helvetica", 14), relief="flat", bg=PANEL, fg=TEXTO,
                           insertbackground=TEXTO, justify="center")
        entrada.pack(fill="x", ipady=6, pady=(4, 6))
        entrada.insert(0, res["ip"])
        boton(cuerpo, "Unirme", lambda: unirse(entrada), PANEL).pack(fill="x")
        entrada.bind("<Return>", lambda e: unirse(entrada))
        tk.Label(cuerpo, text=error, bg=FONDO, fg=ROJO, font=("Helvetica", 10, "bold"), wraplength=ancho - 60,
                 justify="center").pack(pady=(10, 0))
        entrada.focus_set()

    def esperar(titulo, grande, texto):
        limpiar()
        tk.Label(cuerpo, text=titulo, bg=FONDO, fg=TEXTO, font=("Helvetica", 16, "bold")).pack(pady=(10, 6))
        tk.Label(cuerpo, text=grande, bg=FONDO, fg=ORO, font=("Helvetica", 26, "bold")).pack(pady=4)
        tk.Label(cuerpo, text=texto, bg=FONDO, fg=SUAVE, font=("Helvetica", 11), wraplength=ancho - 60,
                 justify="center").pack(pady=(4, 14))
        boton(cuerpo, "Cancelar", cancelar, PANEL).pack()
        sondear()

    def cancelar():
        b = res["busqueda"]
        if b is not None:
            b.cancelar()
            res["busqueda"] = None
        eleccion()

    def crear():
        res["busqueda"] = Busqueda(juego, usuario, "anfitrion")
        esperar("Has creado la partida", ip_local(),
                "Dile a tu compañero que escriba esta dirección en «Unirme».\nEsperando a que se una...")

    def unirse(entrada):
        texto = entrada.get().strip()
        d = separar_direccion(texto)
        if d is None:
            return eleccion("Escribe la dirección de tu compañero, por ejemplo 192.168.1.23")
        res["ip"] = texto
        res["busqueda"] = Busqueda(juego, usuario, "invitado", d[0], d[1])
        esperar("Entrando en la partida", d[0], "Conectando...")

    def sondear():
        b = res["busqueda"]
        if b is None or not top.winfo_exists():
            return
        if b.conexion is not None:
            res["conexion"] = b.conexion
            top.destroy()
        elif b.error:
            res["busqueda"] = None
            eleccion(b.error)
        else:
            top.after(120, sondear)

    top.protocol("WM_DELETE_WINDOW", cerrar)
    top.bind("<Escape>", lambda e: cerrar())
    eleccion()
    padre.wait_window(top)
    return res["conexion"], res["ip"]