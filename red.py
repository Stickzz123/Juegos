# -*- coding: utf-8 -*-
"""
RED  -  conexión entre dos ordenadores de la misma red, para jugar online
=========================================================================
Va en la misma carpeta que Juegos.py. Solo usa la librería estándar de Python (socket, threading).

Cómo funciona
    1. En el lanzador, un jugador elige "Crear partida" (el anfitrión) y el otro "Unirme" escribiendo
       la dirección (IP) que le sale al anfitrión.
    2. El lanzador abre la ventanita de la sala (sala(), más abajo) hasta que los dos están conectados.
    3. Después abre el juego, que coge la conexión de  red.CONEXION  y se manda mensajes con el otro.

Cómo lo usa un juego (ejemplo)
    try:
        import red
    except ImportError:
        red = None
    ...
    con = red.CONEXION if red else None        # None = se juega sin online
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

CONEXION = None         # la conexión que deja puesta el lanzador antes de abrir el juego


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


# ============================================================== la ventanita de la sala
def sala(juego, usuario, modo, ip="", puerto=PUERTO):
    """Enseña una ventana con lo que pasa ('Esperando...', errores) hasta que haya otro jugador.
    Devuelve la Conexion, o None si se cancela o falla."""
    import tkinter as tk

    FONDO, TEXTO, SUAVE, ORO, ROJO = "#161b36", "#f2f4ff", "#a9b4e6", "#ffd23f", "#ff7a7a"
    root = tk.Tk()
    root.title(f"{juego.capitalize()} online")
    root.configure(bg=FONDO)
    root.resizable(False, False)
    ancho, alto = 460, 280
    x = max(0, (root.winfo_screenwidth() - ancho) // 2)
    y = max(0, (root.winfo_screenheight() - alto) // 3)
    root.geometry(f"{ancho}x{alto}+{x}+{y}")

    titulo = tk.Label(root, text="", bg=FONDO, fg=TEXTO, font=("Helvetica", 16, "bold"))
    titulo.pack(pady=(24, 6))
    grande = tk.Label(root, text="", bg=FONDO, fg=ORO, font=("Helvetica", 26, "bold"))
    grande.pack(pady=(4, 4))
    estado = tk.Label(root, text="", bg=FONDO, fg=SUAVE, font=("Helvetica", 11), wraplength=ancho - 50,
                      justify="center")
    estado.pack(pady=(4, 10), padx=20)
    resultado = {"conexion": None}
    busqueda = Busqueda(juego, usuario, modo, ip, puerto)

    def cerrar():
        busqueda.cancelar()
        root.destroy()

    boton = tk.Button(root, text="Cancelar", command=cerrar, font=("Helvetica", 11, "bold"), relief="flat",
                      bg="#2b3566", fg=TEXTO, activebackground="#3a4688", activeforeground=TEXTO,
                      padx=22, pady=5, cursor="hand2")
    boton.pack(pady=(4, 0))

    if modo == "anfitrion":
        titulo.configure(text="Has creado la partida")
        direccion = ip_local() + ("" if puerto == PUERTO else f":{puerto}")
        grande.configure(text=direccion)
        estado.configure(text="Dile a tu compañero que escriba esta dirección en «Unirme a una partida».\n"
                              "Esperando a que se una...")
    else:
        titulo.configure(text="Entrando en la partida")
        grande.configure(text=ip)
        estado.configure(text="Conectando...")

    def sondear():
        if busqueda.conexion is not None:
            resultado["conexion"] = busqueda.conexion
            root.destroy()
        elif busqueda.error:
            titulo.configure(text="No ha podido ser", fg=ROJO)
            estado.configure(text=busqueda.error)
            boton.configure(text="Cerrar")
        else:
            root.after(120, sondear)

    root.protocol("WM_DELETE_WINDOW", cerrar)
    root.after(120, sondear)
    root.mainloop()
    return resultado["conexion"]
