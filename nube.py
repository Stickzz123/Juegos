"""Cuenta en línea de "Mis juegos": habla con servidor.py (solo librería estándar).

Lo usa el lanzador (Juegos.py). Aquí no hay nada de dibujo:
    entrar / registrar   -> usuario y contraseña, devuelve un token
    sincronizar          -> sube y baja el progreso (partidas/NOMBRE.json de cada juego)

Para cada archivo gana siempre el más nuevo (por su fecha de modificación).
"""
import ipaddress
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

TIEMPO = 30                  # segundos que se espera al servidor (si estaba "dormido", tarda en despertar)
INTENTOS = 2                 # si no contesta, se vuelve a probar una vez
MAX_ARCHIVOS = 80
MAX_TEXTO = 1_000_000        # lo más grande que puede ser un archivo de progreso


# ------------------------------------------------------------------ direcciones
def limpiar_url(texto):
    """La dirección del servidor, bien escrita ("https://..." sin barra final), o None."""
    texto = (texto or "").strip().rstrip("/")
    if not texto:
        return None
    if "://" not in texto:
        texto = "https://" + texto
    partes = urllib.parse.urlsplit(texto)
    if partes.scheme not in ("http", "https") or not partes.hostname:
        return None
    return f"{partes.scheme}://{partes.netloc}"


def es_local(host):
    """True si es este mismo ordenador o una red de casa (192.168.x.x, 10.x.x.x...)."""
    if host in ("localhost",) or host.endswith(".local"):
        return True
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_loopback or ip.is_private
    except ValueError:
        return False


def url_permitida(url):
    """http solo se admite en red local; por internet hace falta https (si no, la contraseña viaja a la vista)."""
    partes = urllib.parse.urlsplit(url)
    return partes.scheme == "https" or es_local(partes.hostname or "")


# ------------------------------------------------------------------ certificados (HTTPS)
_contexto = None


def contexto_ssl():
    """Las autoridades de confianza para comprobar el HTTPS del servidor.
    En Windows se cogen las del sistema PERO sin las caducadas: algunos Windows guardan una
    copia vieja de "ISRG Root X2" (caducó en 2025) y Python se lía con ella y dice
    "certificate has expired" aunque el certificado del servidor sea bueno.
    La comprobación sigue siendo completa (nombre del servidor y cadena de confianza)."""
    global _contexto
    if _contexto is not None:
        return _contexto
    contexto = ssl.create_default_context()
    if sys.platform == "win32" and hasattr(ssl, "enum_certificates"):
        try:
            limpio = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)      # pide certificado y nombre correcto
            ahora = time.time()
            vistos = set()
            for almacen in ("ROOT", "CA"):
                for der, codificacion, uso in ssl.enum_certificates(almacen):
                    if codificacion != "x509_asn" or der in vistos:
                        continue
                    if uso is not True and ssl.Purpose.SERVER_AUTH.oid not in uso:
                        continue
                    vistos.add(der)
                    prueba = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
                    try:
                        prueba.load_verify_locations(cadata=der)
                        caduca = ssl.cert_time_to_seconds(prueba.get_ca_certs()[0]["notAfter"])
                    except (ssl.SSLError, ValueError, IndexError, KeyError):
                        continue
                    if caduca > ahora:
                        limpio.load_verify_locations(cadata=der)
            if limpio.get_ca_certs():
                contexto = limpio
        except (OSError, ssl.SSLError, AttributeError):
            pass                                                # si algo falla, el de siempre
    _contexto = contexto
    return contexto


# ------------------------------------------------------------------ peticiones
def pedir(url, ruta, datos, token=None):
    """POST con JSON. Devuelve (código, dict). Nunca lanza: los fallos de red salen como código 0.
    Si el servidor no contesta (o da un error suyo, 5xx), se prueba otra vez."""
    for intento in range(INTENTOS):
        codigo, r = pedir_una_vez(url, ruta, datos, token)
        if codigo != 0 and codigo < 500:
            break
    return codigo, r


def pedir_una_vez(url, ruta, datos, token=None):
    cuerpo = json.dumps(datos).encode("utf-8")
    cabeceras = {"Content-Type": "application/json"}
    if token:
        cabeceras["Authorization"] = "Bearer " + token
    peticion = urllib.request.Request(url + ruta, data=cuerpo, headers=cabeceras, method="POST")
    try:
        contexto = contexto_ssl() if url.startswith("https://") else None
        with urllib.request.urlopen(peticion, timeout=TIEMPO, context=contexto) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except (ValueError, OSError):
            return e.code, {"ok": False, "error": f"El servidor ha respondido con un error ({e.code})."}
    except urllib.error.URLError as e:
        return 0, {"ok": False, "error": f"No puedo conectar con el servidor ({e.reason})."}
    except TimeoutError:
        return 0, {"ok": False, "error": "El servidor ha tardado demasiado en contestar."}
    except (OSError, ValueError) as e:
        return 0, {"ok": False, "error": f"No he podido hablar con el servidor ({e})."}


def autenticar(url, ruta, datos):
    """Entrar o registrar. Devuelve (nombre, token, error, sin_red);
    sin_red es True si no se ha podido llegar al servidor (no hay internet o está apagado)."""
    if not url_permitida(url):
        return None, None, "Por internet hace falta una dirección https:// (si no, la contraseña no va protegida).", False
    codigo, r = pedir(url, ruta, datos)
    if codigo == 200 and r.get("ok") and r.get("token"):
        return r.get("nombre", datos.get("usuario", "")), r["token"], None, False
    return None, None, r.get("error", "No ha funcionado."), codigo == 0 or codigo >= 500


def entrar(url, usuario, clave):
    return autenticar(url, "/entrar", {"usuario": usuario, "clave": clave})


def cambiar_clave(url, usuario, actual, nueva):
    """Cambia la contraseña en el servidor. Devuelve (nombre, token nuevo, error, sin_red):
    las sesiones anteriores dejan de valer y esta trae la nueva."""
    return autenticar(url, "/clave", {"usuario": usuario, "actual": actual, "nueva": nueva})


def cambiar_nombre(url, usuario, clave, nuevo):
    """Cambia el nombre de usuario en el servidor (el progreso guardado allí se va al nombre nuevo).
    Devuelve (nombre, token nuevo, error, sin_red)."""
    return autenticar(url, "/nombre", {"usuario": usuario, "clave": clave, "nuevo": nuevo})


def registrar(url, usuario, clave, codigo):
    n, token, error, sin_red = autenticar(url, "/registro", {"usuario": usuario, "clave": clave, "codigo": codigo})
    if error and not sin_red and "existe" in error:
        # quizá se creó en un intento anterior cuya respuesta no llegó: si la contraseña es la misma, es tuya
        n2, token2, error2, _ = entrar(url, usuario, clave)
        if not error2:
            return n2, token2, None, False
    return n, token, error, sin_red


# ------------------------------------------------------------------ archivos de progreso
def en_minusculas(n):
    return re.sub(r"[^A-Za-z0-9_\-]", "_", n).lower()


def es_de(nombre_archivo, nombre, otros):
    """¿El archivo (sin .json) es del usuario 'nombre'? Vale NOMBRE, juego_NOMBRE y juego_NOMBRE_algo.
    No vale si es más bien de otro usuario con un nombre más largo (por ejemplo "ana_2" frente a "ana")."""
    def coincide(n):
        n = re.escape(n)
        return re.match(rf"^(?:[a-z0-9]+_)?{n}(?:_[a-z0-9_]+)?$", nombre_archivo) is not None

    mios = {nombre.lower(), en_minusculas(nombre)}
    if not any(coincide(n) for n in mios):
        return False
    mayor = max(len(n) for n in mios if coincide(n))
    for otro in otros:
        for n in {otro.lower(), en_minusculas(otro)}:
            if len(n) > mayor and coincide(n):
                return False
    return True


def buscar_archivos(base, nombre, otros=()):
    """{ruta relativa con '/': ruta real} de los archivos de progreso de este usuario,
    en las carpetas 'partidas' que haya dentro de 'base' (hasta 3 niveles)."""
    encontrados = {}
    base = os.path.abspath(base)
    for raiz, subs, archivos in os.walk(base):
        profundidad = os.path.relpath(raiz, base).count(os.sep) if raiz != base else 0
        if profundidad >= 3:
            subs[:] = []
        subs[:] = [d for d in subs if not d.startswith(".") and d != "__pycache__"]
        if os.path.basename(raiz) != "partidas":
            continue
        for archivo in archivos:
            if archivo.endswith(".json") and es_de(archivo[:-5].lower(), nombre, otros):
                real = os.path.join(raiz, archivo)
                rel = os.path.relpath(real, base).replace(os.sep, "/")
                if len(encontrados) < MAX_ARCHIVOS:
                    encontrados[rel] = real
    return encontrados


def leer_archivos(encontrados):
    """{ruta: {"mod", "texto"}} de los archivos que se pueden leer y son JSON válidos."""
    salida = {}
    for rel, real in encontrados.items():
        try:
            with open(real, encoding="utf-8") as f:
                texto = f.read()
            json.loads(texto)
            if len(texto) <= MAX_TEXTO:
                salida[rel] = {"mod": os.path.getmtime(real), "texto": texto}
        except (OSError, ValueError):
            continue                                 # un archivo roto no se sube
    return salida


def ruta_segura(base, rel):
    """La ruta real donde guardar 'rel', o None si se sale de 'base' o no es una carpeta 'partidas'."""
    partes = rel.split("/")
    if (not rel.endswith(".json") or len(partes) < 2 or "partidas" not in partes[:-1]
            or any(p in ("", ".", "..") or p.startswith(".") or "\\" in p or ":" in p for p in partes)):
        return None
    base = os.path.abspath(base)
    real = os.path.abspath(os.path.join(base, *partes))
    return real if os.path.commonpath([base, real]) == base else None


def guardar_archivo(real, texto, mod):
    """Escribe de forma atómica (.tmp + os.replace) y le pone su fecha."""
    os.makedirs(os.path.dirname(real), exist_ok=True)
    tmp = real + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto)
    os.replace(tmp, real)
    os.utime(real, (mod, mod))


def sincronizar(url, token, base, nombre, otros=()):
    """Sube lo más nuevo de aquí y baja lo más nuevo del servidor.
    Devuelve (subidos, bajados, error)."""
    if not url_permitida(url):
        return 0, 0, "Dirección no permitida."
    locales = leer_archivos(buscar_archivos(base, nombre, otros))
    codigo, r = pedir(url, "/sincronizar", {"archivos": locales}, token)
    if codigo != 200 or not r.get("ok"):
        return 0, 0, r.get("error", "No he podido sincronizar.")
    bajados = 0
    recibidos = r.get("archivos")
    if not isinstance(recibidos, dict):
        return 0, 0, "Respuesta rara del servidor."
    for rel, item in recibidos.items():
        real = ruta_segura(base, rel)
        try:
            texto, mod = item["texto"], float(item["mod"])
            json.loads(texto)
        except (KeyError, TypeError, ValueError):
            continue
        if real is None or len(texto) > MAX_TEXTO:
            continue                                  # nunca se escribe fuera de las carpetas 'partidas'
        try:
            guardar_archivo(real, texto, mod)
            bajados += 1
        except OSError:
            continue
    subidos = r.get("guardados") if type(r.get("guardados")) is int else 0
    return subidos, bajados, None