#!/usr/bin/env python3
"""Servidor de cuentas de "Mis juegos" (solo Python 3 y librería estándar).

Guarda las cuentas y el progreso (los archivos "partidas/NOMBRE.json" de cada juego)
para poder entrar con tu usuario desde cualquier ordenador.

Uso (en el servidor):
    python3 servidor.py --codigo PALABRA_SECRETA
Opciones:
    --puerto 8080        puerto donde escucha (por defecto 8080)
    --direccion 0.0.0.0  127.0.0.1 si hay un proxy HTTPS delante (Caddy)
    --codigo TEXTO       sin este código del grupo nadie puede crear cuentas
    --proxy              fiarse de la cabecera X-Forwarded-For (solo detrás de Caddy/nginx)
    --cert / --clave     certificado y clave para servir HTTPS directamente
    --carpeta RUTA       dónde guardar los datos (por defecto "datos_servidor")
    --restablecer USER   pone una contraseña nueva a ese usuario (pregunta cuál) y sale

También funciona en hostings gratis de Python (PythonAnywhere): mira aplicacion_wsgi().

Las contraseñas se guardan "picadas" (PBKDF2 con sal), nunca en claro.
Usa siempre HTTPS: sin él, la contraseña viaja sin proteger por internet.
"""
import argparse
import hashlib
import hmac
import json
import os
import re
import secrets
import ssl
import sys
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# ------------------------------------------------------------------ constantes
PUERTO = 8080
MAX_CUERPO = 2 * 1024 * 1024         # lo más grande que acepta una petición
MAX_ARCHIVOS = 80                    # archivos de progreso por usuario
MAX_BYTES_USUARIO = 3 * 1024 * 1024  # espacio por usuario
VIDA_TOKEN = 30 * 86400              # 30 días con la sesión abierta
INTENTOS = 6                         # fallos de contraseña permitidos...
VENTANA = 600                        # ...cada 10 minutos
REGISTROS = 10                       # cuentas nuevas por IP...
VENTANA_REGISTRO = 3600              # ...cada hora
VUELTAS = 120_000                    # vueltas del PBKDF2 (igual que el lanzador)
SEGMENTO = re.compile(r"^[A-Za-z0-9_\-. ]{1,60}$")
CABECERA_TOKEN = "Authorization"


# ------------------------------------------------------------------ utilidades
def nombre_valido(nombre):
    """De 3 a 16 letras, números, _ o - (igual que en el lanzador)."""
    return (isinstance(nombre, str) and 3 <= len(nombre) <= 16
            and all(c.isalnum() or c in "_-" for c in nombre))


def ruta_valida(ruta):
    """Solo rutas como "Ajedrez/partidas/xavi.json": dentro de una carpeta 'partidas', sin '..'."""
    if not isinstance(ruta, str) or not 5 < len(ruta) <= 140 or not ruta.endswith(".json"):
        return False
    partes = ruta.split("/")
    if len(partes) < 2 or len(partes) > 4 or "partidas" not in partes[:-1]:
        return False
    return all(SEGMENTO.match(p) and p not in (".", "..") and not p.startswith(".") for p in partes)


def renombrar_ruta(ruta, viejo, nuevo, otros, ocupadas=()):
    """La ruta de un archivo de progreso con el nombre de usuario cambiado (igual que hace el lanzador):
    NOMBRE.json y mazmorras_NOMBRE[_sufijo].json. Si no es de este usuario, o el destino ya existe, no cambia."""
    carpeta, _, archivo = ruta.rpartition("/")
    sufijos = ("", "_2j", "_perfil", "_coliseo", "_bossrush", "_coliseo_2j", "_bossrush_2j")
    for vo, vn in ((viejo, nuevo), (re.sub(r"[^A-Za-z0-9_\-]", "_", viejo), re.sub(r"[^A-Za-z0-9_\-]", "_", nuevo))):
        if vo == vn:
            continue
        destino = None
        if archivo == vo + ".json":
            destino = vn + ".json"
        else:
            for suf in sufijos:
                if archivo == f"mazmorras_{vo}{suf}.json" and not (suf and (vo + suf).lower() in otros):
                    destino = f"mazmorras_{vn}{suf}.json"
                    break
        if destino:
            nueva = (carpeta + "/" if carpeta else "") + destino
            return ruta if nueva in ocupadas else nueva
    return ruta


def picar(clave, sal):
    return hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), bytes.fromhex(sal), VUELTAS).hex()


def leer_json(ruta, defecto):
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return defecto


def escribir_json(ruta, datos):
    """Atómico: se escribe en .tmp y se cambia de golpe."""
    tmp = ruta + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False)
    os.replace(tmp, ruta)


# ------------------------------------------------------------------ datos
class Almacen:
    """Cuentas, archivos de progreso, sesiones y límites de intentos."""

    def __init__(self, carpeta, codigo):
        self.carpeta = carpeta
        self.codigo = codigo
        self.cerrojo = threading.Lock()
        os.makedirs(os.path.join(carpeta, "archivos"), exist_ok=True)
        self.f_cuentas = os.path.join(carpeta, "cuentas.json")
        self.cuentas = {}
        self.visto = None             # fecha de cuentas.json cuando se leyó
        self.refrescar()
        self.secreto = self.cargar_secreto()
        self.fallos = {}              # clave -> [momentos]
        self.altas = {}               # ip -> [momentos]

    def refrescar(self):
        """Vuelve a leer cuentas.json si ha cambiado (por ejemplo, si se ha editado a mano o con --restablecer):
        así no hace falta reiniciar el servidor."""
        try:
            fecha = os.stat(self.f_cuentas).st_mtime_ns
        except OSError:
            fecha = None
        if fecha != self.visto:
            leido = leer_json(self.f_cuentas, {})
            usuarios = leido.get("usuarios") if isinstance(leido, dict) else None
            self.cuentas = usuarios if isinstance(usuarios, dict) else {}
            self.visto = fecha

    def guardar_cuentas(self):
        escribir_json(self.f_cuentas, {"usuarios": self.cuentas})
        try:
            self.visto = os.stat(self.f_cuentas).st_mtime_ns
        except OSError:
            self.visto = None

    def cargar_secreto(self):
        ruta = os.path.join(self.carpeta, "secreto.key")
        try:
            with open(ruta, encoding="ascii") as f:
                return bytes.fromhex(f.read().strip())
        except (OSError, ValueError):
            secreto = secrets.token_bytes(32)
            with open(ruta, "w", encoding="ascii") as f:
                f.write(secreto.hex())
            try:
                os.chmod(ruta, 0o600)
            except OSError:
                pass
            return secreto

    # ---- límites
    def bloqueado(self, lista, clave, maximo, ventana):
        ahora = time.time()
        recientes = [t for t in lista.get(clave, []) if ahora - t < ventana]
        lista[clave] = recientes
        return len(recientes) >= maximo

    def anotar(self, lista, clave):
        lista.setdefault(clave, []).append(time.time())

    # ---- sesiones (token firmado, sobrevive a reinicios)
    def crear_token(self, usuario):
        caduca = int(time.time()) + VIDA_TOKEN
        cuerpo = f"{usuario}.{caduca}"
        firma = hmac.new(self.secreto, cuerpo.encode(), "sha256").hexdigest()
        return f"{cuerpo}.{firma}"

    def usuario_del_token(self, token):
        """El usuario de una sesión válida. Las sesiones anteriores a un cambio de contraseña ya no valen."""
        try:
            usuario, caduca, firma = token.rsplit(".", 2)
            esperada = hmac.new(self.secreto, f"{usuario}.{caduca}".encode(), "sha256").hexdigest()
            if not (hmac.compare_digest(firma, esperada) and int(caduca) > time.time()):
                return None
            with self.cerrojo:
                self.refrescar()
                cuenta = self.cuentas.get(usuario)
            emitido = int(caduca) - VIDA_TOKEN
            if isinstance(cuenta, dict) and emitido >= int(cuenta.get("cambio", 0)):
                return usuario
        except (ValueError, AttributeError, TypeError):
            pass
        return None

    # ---- cuentas
    def registrar(self, ip, nombre, clave, codigo):
        with self.cerrojo:
            self.refrescar()
            if self.bloqueado(self.altas, ip, REGISTROS, VENTANA_REGISTRO):
                return 429, "Demasiadas cuentas nuevas desde aquí. Prueba más tarde."
            if self.codigo and not hmac.compare_digest(str(codigo or ""), self.codigo):
                self.anotar(self.altas, ip)
                return 403, "El código del grupo no es correcto."
            if not nombre_valido(nombre):
                return 400, "El usuario tiene que tener de 3 a 16 letras, números, _ o -."
            if not isinstance(clave, str) or not 4 <= len(clave) <= 200:
                return 400, "La contraseña tiene que tener al menos 4 caracteres."
            if nombre.lower() in self.cuentas:
                return 409, "Ese usuario ya existe."
            sal = secrets.token_hex(16)
            self.cuentas[nombre.lower()] = {"nombre": nombre, "sal": sal, "clave": picar(clave, sal),
                                            "creado": time.strftime("%Y-%m-%d"), "cambio": int(time.time())}
            self.anotar(self.altas, ip)
            try:
                self.guardar_cuentas()
            except OSError:
                del self.cuentas[nombre.lower()]
                return 500, "El servidor no ha podido guardar la cuenta."
            return 200, nombre

    def comprobar(self, ip, nombre, clave):
        """(código, nombre o mensaje). Limita los intentos por IP y por usuario."""
        usuario = str(nombre).lower()
        with self.cerrojo:
            self.refrescar()
            if (self.bloqueado(self.fallos, "ip:" + ip, INTENTOS * 3, VENTANA)
                    or self.bloqueado(self.fallos, "u:" + usuario, INTENTOS, VENTANA)):
                return 429, "Demasiados intentos. Espera unos minutos."
            cuenta = self.cuentas.get(usuario)
            bien = False
            if cuenta and isinstance(clave, str):
                try:
                    bien = hmac.compare_digest(cuenta["clave"], picar(clave, cuenta["sal"]))
                except (KeyError, ValueError):
                    bien = False
            elif isinstance(clave, str):
                picar(clave, "00" * 16)               # tarda lo mismo aunque no exista
            if not bien:
                self.anotar(self.fallos, "ip:" + ip)
                self.anotar(self.fallos, "u:" + usuario)
                return 401, "Usuario o contraseña incorrectos."
            return 200, cuenta["nombre"]

    def cambiar_clave(self, ip, nombre, actual, nueva):
        """Cambia la contraseña si la actual es correcta. Las sesiones abiertas dejan de valer
        (la persona recibe una nueva). Devuelve (código, nombre o mensaje)."""
        if not isinstance(nueva, str) or not 4 <= len(nueva) <= 200:
            return 400, "La contraseña nueva tiene que tener al menos 4 caracteres."
        if nueva == actual:
            return 400, "La contraseña nueva es igual que la actual."
        codigo, res = self.comprobar(ip, nombre, actual)      # (también limita los intentos)
        if codigo != 200:
            return codigo, res
        with self.cerrojo:
            cuenta = self.cuentas.get(str(nombre).lower())
            if not isinstance(cuenta, dict):
                return 401, "Usuario o contraseña incorrectos."
            antes = dict(cuenta)
            cuenta["sal"] = secrets.token_hex(16)
            cuenta["clave"] = picar(nueva, cuenta["sal"])
            cuenta["cambio"] = int(time.time())
            try:
                self.guardar_cuentas()
            except OSError:
                cuenta.clear()
                cuenta.update(antes)
                return 500, "El servidor no ha podido guardar la contraseña."
            return 200, cuenta["nombre"]

    def cambiar_nombre(self, ip, nombre, clave, nuevo):
        """Cambia el nombre de usuario (con la contraseña actual) y mueve el progreso guardado al nombre nuevo.
        Las sesiones abiertas dejan de valer (la persona recibe una nueva). Devuelve (código, nombre o mensaje)."""
        if not nombre_valido(nuevo):
            return 400, "El usuario tiene que tener de 3 a 16 letras, números, _ o -."
        codigo, res = self.comprobar(ip, nombre, clave)       # (también limita los intentos)
        if codigo != 200:
            return codigo, res
        viejo, nuevo_min = str(nombre).lower(), nuevo.lower()
        with self.cerrojo:
            self.refrescar()
            cuenta = self.cuentas.get(viejo)
            if not isinstance(cuenta, dict):
                return 401, "Usuario o contraseña incorrectos."
            if nuevo == cuenta.get("nombre"):
                return 400, "Ese ya es tu nombre de usuario."
            if nuevo_min != viejo and nuevo_min in self.cuentas:
                return 409, "Ese usuario ya existe. Elige otro."
            antes = dict(cuenta)
            f_viejo, f_nuevo = self.f_archivos(viejo), self.f_archivos(nuevo_min)
            guardados = leer_json(f_viejo, {})
            if not isinstance(guardados, dict):
                guardados = {}
            otros = [u for u in self.cuentas if u != viejo]
            movidos = {renombrar_ruta(r, cuenta["nombre"], nuevo, otros, guardados): v for r, v in guardados.items()}
            if len(movidos) != len(guardados):                # dos rutas habrían chocado: no se toca nada
                return 500, "No he podido mover el progreso. Díselo a quien administra el servidor."
            try:
                if guardados or os.path.exists(f_viejo):
                    escribir_json(f_nuevo, movidos)
                cuenta["nombre"] = nuevo
                cuenta["cambio"] = int(time.time())
                self.cuentas.pop(viejo)
                self.cuentas[nuevo_min] = cuenta
                self.guardar_cuentas()
            except OSError:
                self.cuentas.pop(nuevo_min, None)
                self.cuentas[viejo] = antes
                if f_nuevo != f_viejo:
                    try:
                        os.remove(f_nuevo)
                    except OSError:
                        pass
                return 500, "El servidor no ha podido guardar el cambio."
            if f_nuevo != f_viejo:
                try:
                    os.remove(f_viejo)
                except OSError:
                    pass
            self.fallos.pop("u:" + viejo, None)
            return 200, nuevo

    def restablecer(self, nombre, nueva):
        """Para quien administra el servidor: pone una contraseña nueva sin saber la anterior.
        Devuelve True si la cuenta existe."""
        with self.cerrojo:
            self.refrescar()
            cuenta = self.cuentas.get(str(nombre).lower())
            if not isinstance(cuenta, dict) or not isinstance(nueva, str) or not 4 <= len(nueva) <= 200:
                return False
            cuenta["sal"] = secrets.token_hex(16)
            cuenta["clave"] = picar(nueva, cuenta["sal"])
            cuenta["cambio"] = int(time.time())
            self.guardar_cuentas()
            self.fallos.pop("u:" + str(nombre).lower(), None)
            return True

    # ---- progreso
    def f_archivos(self, usuario):
        return os.path.join(self.carpeta, "archivos", usuario + ".json")

    def sincronizar(self, usuario, recibidos):
        """Mezcla lo que manda el cliente con lo guardado: gana siempre lo más nuevo.
        Devuelve (código, mensaje) o (200, (archivos que el cliente debe copiar, cuántos se han guardado))."""
        with self.cerrojo:
            guardados = leer_json(self.f_archivos(usuario), {})
            if not isinstance(guardados, dict):
                guardados = {}
            cambio = 0
            for ruta, item in recibidos.items():
                mod, texto = item["mod"], item["texto"]
                if ruta not in guardados or mod > guardados[ruta]["mod"]:
                    guardados[ruta] = {"mod": mod, "texto": texto}
                    cambio += 1
            if len(guardados) > MAX_ARCHIVOS:
                return 413, "Hay demasiados archivos de progreso."
            if sum(len(v["texto"]) for v in guardados.values()) > MAX_BYTES_USUARIO:
                return 413, "El progreso ocupa demasiado."
            if cambio:
                try:
                    escribir_json(self.f_archivos(usuario), guardados)
                except OSError:
                    return 500, "El servidor no ha podido guardar el progreso."
            nuevos = {}
            for ruta, v in guardados.items():
                mio = recibidos.get(ruta)
                if mio is None or v["mod"] > mio["mod"]:
                    nuevos[ruta] = v
            return 200, (nuevos, cambio)


def validar_archivos(cuerpo):
    """Comprueba el formato de lo que manda el cliente. Devuelve el dict limpio o None."""
    bruto = cuerpo.get("archivos") if isinstance(cuerpo, dict) else None
    if not isinstance(bruto, dict) or len(bruto) > MAX_ARCHIVOS:
        return None
    limpio = {}
    for ruta, item in bruto.items():
        if not ruta_valida(ruta) or not isinstance(item, dict):
            return None
        mod, texto = item.get("mod"), item.get("texto")
        if type(mod) not in (int, float) or not isinstance(texto, str) or len(texto) > 1_000_000:
            return None
        try:
            json.loads(texto)                      # tiene que ser un JSON de verdad
        except ValueError:
            return None
        limpio[ruta] = {"mod": float(mod), "texto": texto}
    return limpio


# ------------------------------------------------------------------ servidor web
class Manejador(BaseHTTPRequestHandler):
    server_version = "MisJuegos/1"
    sys_version = ""
    almacen = None
    confiar_proxy = False

    def log_message(self, formato, *args):
        sys.stderr.write("%s %s\n" % (time.strftime("%H:%M:%S"), formato % args))

    def ip(self):
        if self.confiar_proxy:
            reenviada = self.headers.get("X-Forwarded-For", "")
            if reenviada:
                return reenviada.split(",")[0].strip()[:64]
        return self.client_address[0]

    def responder(self, codigo, datos):
        cuerpo = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def error(self, codigo, texto):
        self.responder(codigo, {"ok": False, "error": texto})

    def leer_cuerpo(self):
        """Los bytes de la petición, o None si es demasiado grande."""
        try:
            largo = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            largo = -1
        if not 0 <= largo <= MAX_CUERPO:
            return None
        return self.rfile.read(largo)

    def do_GET(self):
        self.responder(*atender(self.almacen, "GET", self.path, "", b"", self.ip()))

    def do_POST(self):
        self.responder(*atender(self.almacen, "POST", self.path, self.headers.get(CABECERA_TOKEN, ""),
                                self.leer_cuerpo(), self.ip()))


def atender(a, metodo, ruta, autorizacion, cuerpo, ip):
    """Responde a una petición (lo usan el servidor propio y el modo WSGI).
    cuerpo: bytes, o None si era demasiado grande. Devuelve (código, dict)."""
    def error(codigo, texto):
        return codigo, {"ok": False, "error": texto}

    ruta = ruta.split("?", 1)[0]
    if metodo == "GET":
        if ruta in ("/", "/estado"):
            return 200, {"ok": True, "servidor": "mis-juegos", "version": 1, "pide_codigo": bool(a.codigo)}
        return error(404, "No existe.")
    if metodo != "POST":
        return error(405, "Método no permitido.")
    if cuerpo is None:
        return error(413, "Petición demasiado grande.")
    try:
        datos = json.loads(cuerpo.decode("utf-8") or "{}")
    except (ValueError, UnicodeDecodeError):
        datos = None
    if not isinstance(datos, dict):
        return error(400, "Petición mal formada.")
    if ruta in ("/registro", "/entrar"):
        if ruta == "/registro":
            codigo, res = a.registrar(ip, datos.get("usuario"), datos.get("clave"), datos.get("codigo"))
        else:
            codigo, res = a.comprobar(ip, datos.get("usuario"), datos.get("clave"))
        if codigo != 200:
            return error(codigo, res)
        return 200, {"ok": True, "nombre": res, "token": a.crear_token(res.lower())}
    if ruta == "/clave":
        codigo, res = a.cambiar_clave(ip, datos.get("usuario"), datos.get("actual"), datos.get("nueva"))
        if codigo != 200:
            return error(codigo, res)
        return 200, {"ok": True, "nombre": res, "token": a.crear_token(res.lower())}
    if ruta == "/nombre":
        codigo, res = a.cambiar_nombre(ip, datos.get("usuario"), datos.get("clave"), datos.get("nuevo"))
        if codigo != 200:
            return error(codigo, res)
        return 200, {"ok": True, "nombre": res, "token": a.crear_token(res.lower())}
    if ruta == "/sincronizar":
        usuario = a.usuario_del_token(autorizacion[7:] if autorizacion.startswith("Bearer ") else "")
        if usuario is None:
            return error(401, "La sesión ha caducado. Vuelve a entrar.")
        archivos = validar_archivos(datos)
        if archivos is None:
            return error(400, "Archivos de progreso no válidos.")
        codigo, res = a.sincronizar(usuario, archivos)
        if codigo != 200:
            return error(codigo, res)
        return 200, {"ok": True, "archivos": res[0], "guardados": res[1]}
    return error(404, "No existe.")


def aplicacion_wsgi(carpeta=None, codigo=None):
    """El servidor como aplicación WSGI, para hostings gratis como PythonAnywhere
    (ellos ponen el HTTPS y la dirección). En su archivo de configuración WSGI:
        import sys
        sys.path.insert(0, "/home/TU_USUARIO/misjuegos")
        from servidor import aplicacion_wsgi
        application = aplicacion_wsgi(codigo="PALABRA_DEL_GRUPO")
    """
    if carpeta is None:
        carpeta = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos_servidor")
    if codigo is None:
        codigo = os.environ.get("MISJUEGOS_CODIGO", "")
    almacen = Almacen(carpeta, codigo)

    def application(environ, start_response):
        try:
            largo = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            largo = -1
        cuerpo = environ["wsgi.input"].read(largo) if 0 <= largo <= MAX_CUERPO else None
        # detrás del proxy del hosting, la IP de verdad viene en estas cabeceras
        ip = (environ.get("HTTP_X_REAL_IP")
              or environ.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()
              or environ.get("REMOTE_ADDR", ""))[:64]
        codigo, datos = atender(almacen, environ.get("REQUEST_METHOD", "GET"), environ.get("PATH_INFO", "/"),
                                environ.get("HTTP_AUTHORIZATION", ""), cuerpo, ip)
        salida = json.dumps(datos, ensure_ascii=False).encode("utf-8")
        start_response(f"{codigo} {HTTPStatus(codigo).phrase}",
                       [("Content-Type", "application/json; charset=utf-8"),
                        ("Content-Length", str(len(salida))), ("Cache-Control", "no-store")])
        return [salida]
    return application


def crear_servidor(carpeta, codigo, direccion, puerto, proxy=False, cert=None, clave=None):
    """Devuelve (servidor, almacén) listo para serve_forever()."""
    Manejador.almacen = Almacen(carpeta, codigo)
    Manejador.confiar_proxy = proxy
    servidor = ThreadingHTTPServer((direccion, puerto), Manejador)
    servidor.daemon_threads = True
    if cert:
        contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        contexto.load_cert_chain(cert, clave)
        servidor.socket = contexto.wrap_socket(servidor.socket, server_side=True)
    return servidor, Manejador.almacen


def restablecer_desde_consola(carpeta, usuario):
    """python3 servidor.py --restablecer USUARIO  (pide la contraseña nueva sin enseñarla)."""
    import getpass
    almacen = Almacen(carpeta, "")
    if usuario.lower() not in almacen.cuentas:
        print(f"No existe el usuario «{usuario}» en {carpeta}.", file=sys.stderr)
        return 1
    nueva = getpass.getpass("Contraseña nueva (mínimo 4 caracteres): ")
    if nueva != getpass.getpass("Repítela: "):
        print("No son iguales. No he cambiado nada.", file=sys.stderr)
        return 1
    if not almacen.restablecer(usuario, nueva):
        print("La contraseña no vale (de 4 a 200 caracteres).", file=sys.stderr)
        return 1
    print(f"Hecho: «{usuario}» ya puede entrar con la contraseña nueva (no hace falta reiniciar el servidor).")
    return 0


def main():
    p = argparse.ArgumentParser(description="Servidor de cuentas de Mis juegos")
    p.add_argument("--puerto", type=int, default=PUERTO)
    p.add_argument("--direccion", default="0.0.0.0")
    p.add_argument("--codigo", default="", help="código del grupo para crear cuentas")
    p.add_argument("--proxy", action="store_true", help="fiarse de X-Forwarded-For (detrás de Caddy)")
    p.add_argument("--cert", default=None)
    p.add_argument("--clave", default=None)
    p.add_argument("--carpeta", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos_servidor"))
    p.add_argument("--restablecer", metavar="USUARIO", default=None,
                   help="poner una contraseña nueva a ese usuario (y salir)")
    a = p.parse_args()
    if a.restablecer:
        return restablecer_desde_consola(a.carpeta, a.restablecer)
    if not a.codigo:
        print("AVISO: sin --codigo, cualquiera que conozca la dirección puede crear cuentas.", file=sys.stderr)
    servidor, _ = crear_servidor(a.carpeta, a.codigo, a.direccion, a.puerto, a.proxy, a.cert, a.clave)
    print(f"Servidor en {'https' if a.cert else 'http'}://{a.direccion}:{a.puerto}  (Ctrl+C para parar)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nParado.")
    finally:
        servidor.server_close()


if __name__ == "__main__":
    sys.exit(main())