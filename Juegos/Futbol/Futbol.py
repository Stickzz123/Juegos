# -*- coding: utf-8 -*-
"""
FÚTBOL 2D  -  al estilo Haxball
================================
Fichas redondas, un balón y dos porterías. Gana quien marque más goles.

Se abre con:   python3 futbol.py --usuario NOMBRE
Tu progreso se guarda en  partidas/NOMBRE.json  (al acabar cada partido y al cerrar).

Modos
    PARTIDA RÁPIDA
        1 contra 1      tú contra el bot
        1 contra 1      dos humanos en el mismo teclado
        2 contra 2      2 humanos contra 2 bots
        2 contra 2      1 humano y 1 bot contra 2 bots
        (nivel del bot y duración del partido se eligen en la pantalla; si hay empate: gol de oro)
    MODO HISTORIA
        6 capítulos de 4 partidos, con diálogos: el barrio, la liga escolar, el torneo de la ciudad,
        el campeonato nacional, la selección y el Mundial. Cada partido es un poco más difícil.
        Algunos tienen sorpresas: porterías diminutas, balón gigante, hielo, 1 contra 2, 2 contra 3...
        Cada partido se desbloquea al ganar el anterior. Hasta 3 estrellas según los goles que encajes.
        En los partidos de dos (2 contra 2, 2 contra 3) tu compañero puede ser Bruno (un bot) u otra
        persona en el mismo teclado (Jugador 2): se elige en la ficha del partido.

Online (red local)
    Botón «Online (O)» del menú: dos ordenadores de la misma wifi. Necesita red.py (va junto a Juegos.py).
    El que crea la partida (el anfitrión) elige el modo y las reglas y simula el partido; el otro manda
    sus teclas y ve lo que pasa. Modos:
        1 contra 1        tú contra tu amigo
        2 contra 2        cada uno con un bot de compañero
        Historia juntos   los dos en el mismo equipo contra los bots, en un partido de dos de la historia.
                          Al ganar, cada uno se lleva las estrellas en SU historia (solo si ya había
                          llegado a ese partido). Los diálogos no salen en online.
    Sin pausa: Esc dos veces seguidas = abandonar (en 1 contra 1 y 2 contra 2 cuenta como derrota).
    Al acabar, revancha (cambiando de lado; en la historia, repetir), cambiar el modo o volver al menú.
    Si alguien se desconecta, el partido termina y no se guarda nada de la historia.

Skins
    Campos y balones (se desbloquean con estrellas de la historia y victorias contra el bot)
    y el color de las fichas de tu equipo y del rival (todos libres).

Controles
    Jugador 1     mover: W A S D          chutar: ESPACIO (o Mayús izquierda)
    Jugador 2     mover: flechas          chutar: ENTER (o Control derecho)
    Si juegas tú solo puedes usar cualquiera de los dos juegos de teclas.
    Para chutar, pulsa la tecla cuando toques el balón (vale pulsarla justo un poquito antes).
    También puedes dejarla pulsada: chutarás cada vez que toques el balón... pero te vas
    poniendo pesado y cada vez vas más lento. Suéltala y se te pasa.
    Esc o P: pausa
"""

import json
import math
import os
import random
import sys
import time
import tkinter as tk

try:
    import red                  # red.py (junto a Juegos.py): lo usa el modo online en red local
except ImportError:
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # la carpeta de Juegos.py
    try:
        import red
    except ImportError:
        red = None

# ============================================================== CONSTANTES
ANCHO, ALTO = 960, 640
FPS = 60
FUENTE = "Helvetica"

# el campo: de portería a portería (X0..X1) y de banda a banda (Y0..Y1)
X0, X1 = 80, 880
Y0, Y1 = 140, 540
CX, CY = (X0 + X1) / 2, (Y0 + Y1) / 2
PROF_RED = 38                   # lo que se mete la red hacia atrás
R_CENTRO = 70                   # círculo central
ALTO_PORTERIA = 130             # hueco normal entre los postes
R_POSTE = 5
CHAFLAN = 40                    # las esquinas del campo están cortadas en diagonal: el balón no se encaja

# física (velocidades en píxeles por paso de 1/60 s)
SUBPASOS = 3                    # cada paso se calcula en trozos pequeños
R_JUG, R_BOLA = 16, 10
MASA_JUG = 2.0
ACEL, AMORT_JUG = 0.11, 0.96
ACEL_HIELO, AMORT_HIELO = 0.045, 0.985
AMORT_BOLA, AMORT_BOLA_HIELO = 0.99, 0.994
FUERZA_PATADA = 5.0
MARGEN_PATADA = 4               # se puede chutar a esta distancia del balón (desde el borde)
VENTANA_PATADA = 8              # pasos que vale una pulsación de chutar (por si pulsas un poco antes)
RECARGA_PATADA = 15             # con la tecla pulsada, pasos entre un chut y el siguiente
# dejar pulsada la tecla de chutar te pone pesado (peso de 0 a 1) y te mueves más despacio
GRACIA_PESO = 15                # pasos con la tecla pulsada antes de empezar a pesar
CARGA_PESO = 90                 # pasos más hasta pesar del todo
ALIVIO_PESO = 1 / 40            # peso que se quita en cada paso al soltar la tecla
FRENO_PESO = 0.75               # con el peso al máximo solo te queda un 25 % de fuerza al correr
E_BOLA_JUG, E_JUG_JUG = 0.5, 0.3            # lo que rebotan entre sí
E_BOLA_PARED, E_JUG_PARED = 0.55, 0.15      # y contra las bandas
FRAMES_CUENTA = 75              # 3, 2, 1... antes de cada saque
FRAMES_GOL = 110                # lo que dura la celebración
FRAMES_SAQUE_MAX = 7 * FPS      # si nadie toca el balón en el saque, se suelta
ORO_MAX = 90                    # segundos máximos de gol de oro (después, empate)
# balón atascado junto a una banda o en una esquina (los jugadores lo chutan y no sale de ahí)
RADIO_ATASCO = 40               # si no se aleja más que esto de donde estaba...
BANDA_ATASCO = 55               # ...y está a menos de esto de una banda o de la línea de fondo:
ATASCO_BOT = 30                 # pasos atascado: los bots van directos a por él (o se apartan)
FRAMES_ATASCO = 4 * FPS         # pasos atascado: el árbitro pita y lo saca hacia dentro
SACAR_ATASCO = 110              # cuánto lo mete hacia el centro del campo
# cómo se reparten el trabajo los de un equipo (para que los bots no cambien de idea a cada momento)
CAMBIO_ROL = 45                 # otro pasa a ir a por el balón solo si está esto más cerca que el que iba
CONTROL = 8                     # a esta distancia (desde el borde) se tiene el balón controlado
CAMBIO_CARRIL = 60              # el ayudante cambia de lado cuando el balón cruza el centro esto
AYUDA_PASOS = 45                # cuando va a echar una mano a un compañero, va decidido este rato
QUIETO_APOYO = 12               # el ayudante, a menos de esto de su sitio, se queda quieto
DOMINIO = 0.03                  # lo deprisa que cambia cuánto lleva cada equipo la jugada
# online
FOTOS_SEG = 30                  # fotos del partido que manda el anfitrión cada segundo
REENVIO_TECLAS = 0.5            # el invitado repite sus teclas cada tanto, aunque no cambien
ESC_ABANDONO = 4.0              # segundos para pulsar Esc la segunda vez y abandonar

# colores
# (los colores del campo, del balón y de las fichas están en las skins: CAMPOS, BALONES y COLORES_FICHA)
PANEL = "#12241a"
BOTON, BOTON_ON, BORDE_BOTON = "#1d3a24", "#2d5c38", "#9fd38a"
ORO = "#ffd23f"
TEXTO_SUAVE = "#cfe8c4"

# ============================================================== DATOS
NIVELES = ["Fácil", "Normal", "Difícil"]
CLAVES_NIVEL = ["facil", "normal", "dificil"]
TIEMPOS = [60, 120, 180, 300]
NOMBRE_TIEMPO = ["1 min", "2 min", "3 min", "5 min"]

# cómo juega el bot con dificultad 0 (Fácil), 0.5 (Normal) y 1 (Difícil); entre medias se mezcla:
#   vel = fracción de la velocidad máxima, reaccion = cada cuántos pasos piensa,
#   error = cuánto falla al apuntar, pred = cuánto adelanta la posición del balón,
#   cos = lo bien alineado que tiene que estar para chutar
BOT = [
    {"vel": 0.72, "reaccion": 14, "error": 0.30, "pred": 0.0, "cos": 0.50},
    {"vel": 0.88, "reaccion": 7, "error": 0.12, "pred": 0.6, "cos": 0.70},
    {"vel": 1.00, "reaccion": 3, "error": 0.04, "pred": 1.0, "cos": 0.82},
]
NIVEL_DIF = [0.0, 0.5, 1.0]     # la dificultad de cada nivel de la partida rápida
COMPANEROS = {"bot": "Bruno (bot)", "humano": "Jugador 2 (otra persona)"}   # tu compañero en la historia
BRUNO = 0.7                     # en la historia, tu compañero juega con esta parte de la dificultad
DIF_DEFIENDE = 0.3              # desde esta dificultad, el bot se pone delante de los tiros

# dónde se colocan al sacar (distancia al centro en x, desplazamiento en y), según cuántos son
FORMACION = {1: [(130, 0)], 2: [(100, -60), (230, 60)], 3: [(100, -60), (220, 80), (300, -70)]}

# Partida rápida. "equipos" = quién controla a cada jugador (rojo, azul): j1, j2 o bot.
MODOS = [
    {"clave": "1v1_bot", "titulo": "1 CONTRA 1", "sub": "Tú contra el bot",
     "equipos": (["j1"], ["bot"]), "nombres": ("{u}", "Bot {n}"),
     "iconos": (["TÚ"], ["bot"])},
    {"clave": "1v1_humano", "titulo": "1 CONTRA 1", "sub": "Dos humanos, mismo teclado",
     "equipos": (["j1"], ["j2"]), "nombres": ("Jugador 1", "Jugador 2"),
     "iconos": (["J1"], ["J2"])},
    {"clave": "2v2_humanos", "titulo": "2 CONTRA 2", "sub": "2 humanos contra 2 bots",
     "equipos": (["j1", "j2"], ["bot", "bot"]), "nombres": ("Humanos", "Bots {n}"),
     "iconos": (["J1", "J2"], ["bot", "bot"])},
    {"clave": "2v2_mixto", "titulo": "2 CONTRA 2", "sub": "1 humano y 1 bot contra 2 bots",
     "equipos": (["j1", "bot"], ["bot", "bot"]), "nombres": ("{u} y bot", "Bots {n}"),
     "iconos": (["J1", "bot"], ["bot", "bot"])},
]

# Modo historia: capítulos con sus partidos, de novato del barrio a campeón del mundo.
#   rival / capitan   el equipo contrario y quien habla por él
#   formato           "2v2" = tú y Bruno (tu compañero bot) contra 2; "1v2" = tú solo contra 2...
#   dif               lo bueno que es el bot, de 0 (muy fácil) a 1 (difícil). Bruno aprende contigo,
#                     pero los rivales mejoran más deprisa: él juega con dif x BRUNO
#                     (en los partidos de 1 contra 2 o 2 contra 3, la dif es más baja: ya cuesta bastante)
#   goles             el primero en llegar gana; tiempo en segundos (si se acaba, gana quien vaya ganando)
#   estrellas         (goles que puedes encajar para ★★★, para ★★); con más, ★
#   extras            porterias = (la tuya, la del rival) respecto al tamaño normal, bola = radio, hielo
#   antes / despues   el diálogo. Habla: t = tú, b = Bruno, m = el míster Pita, r = el capitán rival,
#                     n = narrador
# IMPORTANTE: el progreso guardado usa el orden de los partidos: no los cambies de sitio.
def _partido(titulo, rival, capitan, formato, dif, goles, tiempo, estrellas, antes, despues, **extras):
    aliados, rivales = (int(n) for n in formato.split("v"))
    return dict(titulo=titulo, rival=rival, capitan=capitan, aliados=aliados, rivales=rivales, dif=dif,
                goles=goles, tiempo=tiempo, tres=estrellas[0], dos=estrellas[1], antes=antes,
                despues=despues, **extras)


HISTORIA = [
    {"nombre": "El barrio", "equipo": "Los Chapas", "trofeo": "Copa del Barrio",
     "lema": "Donde empieza todo: un balón, un patio y muchas ganas.", "partidos": [
        _partido("Primer entrenamiento", "Míster Pita", "Míster Pita", "1v1", 0.0, 2, 120, (0, 1),
                 [("n", "Primer día en Los Chapas, el equipo del barrio. Tus botas te quedan grandes."),
                  ("r", "¡Bienvenido! Soy el míster Pita. Muévete con W A S D y chuta con Espacio."),
                  ("t", "¿Y si fallo?"),
                  ("r", "Pues lo vuelves a intentar. ¡Métenos dos goles!")],
                 [("r", "¡Eso ha sido de futbolista de verdad!"),
                  ("t", "¡He marcado!"),
                  ("r", "Mañana ven al patio del cole: Los Pelotas quieren jugar contigo.")]),
        _partido("Partido en el patio", "Los Pelotas", "Toni Pelotas", "1v1", 0.06, 3, 150, (0, 1),
                 [("n", "Hora del recreo. Todo el colegio se asoma a las ventanas."),
                  ("r", "¿Tú eres el nuevo? En este patio mando yo."),
                  ("t", "Pues juguemos, y que mande el balón.")],
                 [("r", "Vale, vale... juegas mejor que yo."),
                  ("t", "Ha estado muy igualado."),
                  ("n", "Desde la banda, un chico con el pelo de punta no te quita ojo.")]),
        _partido("Un compañero nuevo", "Los Churros FC", "Marga Churros", "2v2", 0.10, 3, 180, (1, 2),
                 [("b", "¡Hola! Soy Bruno. Te vi en el patio. ¿Jugamos juntos?"),
                  ("t", "¡Claro! Dos contra dos es más divertido."),
                  ("r", "Los Churros FC no perdemos nunca... bueno, casi nunca."),
                  ("b", "¡Pásamela! Bueno, o chuta tú, que yo aún estoy aprendiendo.")],
                 [("b", "¡Hacemos un equipazo!"),
                  ("r", "Os invitamos a churros. Os los habéis ganado."),
                  ("m", "Bruno, desde hoy también eres de Los Chapas.")]),
        _partido("La final del barrio", "Atlético Charco", "Lucía Charco", "2v2", 0.14, 3, 180, (1, 2),
                 [("n", "Final de la Copa del Barrio. Las vecinas han colgado pancartas."),
                  ("r", "El Atlético Charco gana esta copa todos los años."),
                  ("b", "Este año no. ¿Verdad?"),
                  ("t", "¡Verdad!")],
                 [("r", "Os la habéis ganado. ¡Enhorabuena!"),
                  ("m", "¡Campeones del barrio! Y el colegio ya pregunta por vosotros...")]),
    ]},
    {"nombre": "Liga escolar", "equipo": "Los Chapas", "trofeo": "Liga Escolar",
     "lema": "Colegios de toda la zona y un solo campeón.", "partidos": [
        _partido("Porterías de bolsillo", "Los Estrechos", "Paco Rendija", "1v1", 0.30, 2, 150, (0, 1),
                 [("n", "El Colegio Rendija tiene unas porterías diminutas."),
                  ("r", "Aquí meter un gol es casi imposible. Para ti, claro."),
                  ("t", "Afinaré la puntería.")],
                 [("r", "¡Por ese huequito! No me lo creo."),
                  ("m", "Puntería de relojero. ¡Seguimos!")], porterias=(0.65, 0.65)),
        _partido("Balón de feria", "Los Globos", "Rita Globo", "1v1", 0.32, 3, 150, (0, 1),
                 [("r", "En nuestro colegio jugamos con el balón de la feria. ¡Es gigante!"),
                  ("t", "Así no hay quien falle."),
                  ("r", "Eso dicen todos... hasta que intentan moverlo.")],
                 [("r", "Lo has movido como si fuera de papel."),
                  ("t", "Pesa un montón, ¿eh?")], bola=17),
        _partido("Tú contra dos", "Los Gemelos Rayo", "Gemelo Rayo", "1v2", 0.10, 2, 150, (1, 2),
                 [("b", "¡Ay! Me he torcido el tobillo. Hoy no puedo jugar."),
                  ("r", "¡Ja! Dos contra uno. Esto está hecho."),
                  ("t", "Ya veremos."),
                  ("b", "¡Tú puedes! Te animo desde el banquillo.")],
                 [("r", "Dos contra uno... ¡y nos has ganado!"),
                  ("b", "¡Lo sabía!")]),
        _partido("Final escolar", "Colegio Pizarra", "Nico Pizarra", "2v2", 0.36, 3, 180, (1, 2),
                 [("n", "Final de la Liga Escolar. El gimnasio está a rebosar."),
                  ("r", "Lo tenemos todo apuntado en la pizarra. Hasta tus regates."),
                  ("b", "Pues improvisaremos.")],
                 [("r", "Habrá que borrar la pizarra y empezar de nuevo."),
                  ("m", "¡Campeones de la Liga Escolar! Un ojeador del club de la ciudad os ha visto.")]),
    ]},
    {"nombre": "Torneo de la ciudad", "equipo": "Chapas FC", "trofeo": "Copa de la Ciudad",
     "lema": "Primer club de verdad y camisetas con número.", "partidos": [
        _partido("La pelotita", "Los Escurridizos", "Lía Veloz", "1v1", 0.40, 3, 150, (1, 2),
                 [("m", "Ahora sois el Chapas FC. ¡Estrenamos camisetas!"),
                  ("r", "Aquí jugamos con una pelotita minúscula. Se escurre por todas partes."),
                  ("t", "Pues la cazaré.")],
                 [("r", "Nadie me la había quitado así."),
                  ("t", "Hay que estar muy atento.")], bola=6),
        _partido("Campo helado", "Unión Polar", "Iker Escarcha", "2v2", 0.44, 3, 180, (1, 2),
                 [("n", "Ha helado esta noche. El campo es una pista de patinaje."),
                  ("b", "¡Uy! ¡Que me caigo!"),
                  ("r", "Nosotros entrenamos así todo el invierno.")],
                 [("b", "¡Hemos patinado y hemos ganado!"),
                  ("r", "Sois de hielo... y de fuego.")], hielo=True),
        _partido("Tormenta de goles", "Rayo Tormenta", "Dani Trueno", "2v2", 0.50, 6, 240, (3, 4),
                 [("r", "Porterías enormes. El primero que llegue a 6 goles, gana."),
                  ("b", "¡Aquí no vale esconderse atrás!"),
                  ("t", "¡Pues a atacar!")],
                 [("r", "¡Menudo festival de goles!"),
                  ("n", "El público no se ha sentado ni un minuto.")], porterias=(1.6, 1.6)),
        _partido("Final de la ciudad", "Real Farola", "Sara Farola", "2v2", 0.55, 3, 210, (1, 2),
                 [("n", "Final de la Copa de la Ciudad, en el estadio municipal."),
                  ("r", "El Real Farola ilumina todos los partidos."),
                  ("b", "Pues hoy se va a ir la luz.")],
                 [("r", "Habéis apagado la Farola. ¡Bien jugado!"),
                  ("m", "¡Campeones de la ciudad! El Campeonato Nacional os espera.")]),
    ]},
    {"nombre": "Campeonato nacional", "equipo": "Chapas FC", "trofeo": "Copa Nacional",
     "lema": "Los mejores clubes del país, en estadios de verdad.", "partidos": [
        _partido("Estadio de verdad", "Deportivo Faro", "Mar Faro", "2v2", 0.58, 3, 180, (1, 2),
                 [("n", "Por primera vez jugáis en un estadio con gradas de verdad."),
                  ("b", "¡Mira cuánta gente!"),
                  ("r", "No te despistes mirando la grada, novato.")],
                 [("r", "Ya no eres ningún novato."),
                  ("t", "¡Gracias!")]),
        _partido("Solo ante el peligro", "Los Mellizos Trueno", "Mellizo Trueno", "1v2", 0.30, 2, 180, (1, 2),
                 [("m", "Bruno tiene fiebre y se ha quedado en casa. Hoy juegas tú solo."),
                  ("r", "¿Uno contra dos? Qué fácil."),
                  ("t", "Eso me dijeron una vez... y gané.")],
                 [("r", "¡Corres por tres!"),
                  ("m", "¡Increíble! Bruno lo ha visto todo por la tele.")]),
        _partido("El muro", "Atlético Muralla", "Berta Muro", "2v2", 0.65, 2, 180, (0, 1),
                 [("r", "Nuestra portería es más pequeña y nuestra defensa, de cemento."),
                  ("b", "Habrá que buscar el hueco."),
                  ("t", "Siempre hay un hueco.")],
                 [("r", "Habéis encontrado el hueco..."),
                  ("m", "¡Estamos en la final nacional!")], porterias=(1.0, 0.75)),
        _partido("Final nacional", "Real Corona", "Leo Corona", "2v2", 0.72, 3, 210, (1, 2),
                 [("n", "Final del Campeonato Nacional. Todo el país lo ve por la tele."),
                  ("r", "El Real Corona lleva diez años sin perder una final."),
                  ("b", "Siempre hay una primera vez.")],
                 [("r", "Os merecéis la copa. Enhorabuena."),
                  ("n", "Esa noche suena el teléfono del míster: ¡la selección os llama a los dos!")]),
    ]},
    {"nombre": "La selección", "equipo": "La Selección", "trofeo": "Copa Continental",
     "lema": "Defiendes los colores de tu país contra todo el continente.", "partidos": [
        _partido("Primer día con la selección", "Nordlandia", "Olaf Ventisca", "2v2", 0.74, 3, 180, (1, 2),
                 [("m", "¡Me han nombrado seleccionador! Seguimos juntos los tres."),
                  ("b", "¡Con la camiseta de la selección!"),
                  ("r", "En Nordlandia el campo siempre está helado. Bienvenidos.")],
                 [("r", "Patináis mejor que nosotros."),
                  ("t", "Hemos practicado mucho.")], hielo=True),
        _partido("Calor en Dunaria", "Dunaria", "Samira Duna", "2v2", 0.78, 3, 180, (1, 2),
                 [("n", "Partido en el desierto de Dunaria. Hace un calor tremendo."),
                  ("r", "Aquí jugamos con un balón grande y pesado."),
                  ("b", "¡Como el de la feria del cole!")],
                 [("r", "Nunca nos habían ganado en casa."),
                  ("m", "Bebed agua, que todavía queda mucho.")], bola=15),
        _partido("Semifinal continental", "Monteroca", "Hugo Roca", "2v3", 0.62, 2, 210, (1, 2),
                 [("r", "En Monteroca jugamos tres contra dos. Es la regla de nuestra montaña."),
                  ("b", "¿Tres? ¡Qué cara más dura!"),
                  ("t", "Cuanto más difícil, más bonito.")],
                 [("r", "Tres contra dos, y aun así... ¡chapó!"),
                  ("m", "¡A la final continental!")]),
        _partido("Final continental", "Brumaria", "Clara Bruma", "2v2", 0.85, 3, 240, (1, 2),
                 [("n", "Final de la Copa Continental, bajo una niebla espesa."),
                  ("r", "Brumaria es la campeona. Nadie nos ve venir."),
                  ("t", "Nosotros tampoco nos escondemos.")],
                 [("r", "Sois los nuevos campeones del continente."),
                  ("n", "¡Y con este título, la selección se clasifica para el Mundial!")]),
    ]},
    {"nombre": "El Mundial", "equipo": "La Selección", "trofeo": "Copa del Mundo",
     "lema": "El torneo más grande del planeta. De novato a leyenda.", "partidos": [
        _partido("Fase de grupos", "Tropicalia", "Ana Palmera", "2v2", 0.86, 3, 180, (1, 2),
                 [("n", "Empieza el Mundial. Treinta y dos selecciones y una sola copa."),
                  ("r", "¡Bienvenidos al Mundial! Aquí se juega con alegría."),
                  ("b", "Y con muchos nervios...")],
                 [("r", "¡Qué partidazo! Suerte en lo que viene."),
                  ("m", "Primer paso dado. Ni uno menos.")]),
        _partido("Cuartos de final", "Volcania", "Teo Lava", "2v3", 0.72, 2, 210, (1, 2),
                 [("r", "Volcania sale con tres jugadores. ¡Somos así de valientes!"),
                  ("b", "¡Otra vez tres!"),
                  ("t", "Ya sabemos cómo se hace.")],
                 [("r", "Os habéis comido el volcán."),
                  ("m", "¡Semifinales del Mundial!")]),
        _partido("Semifinal mundial", "Glaciaria", "Nora Glaciar", "2v2", 0.94, 2, 210, (0, 1),
                 [("n", "Semifinal en un estadio de hielo."),
                  ("r", "Glaciaria nunca ha encajado más de un gol en un Mundial."),
                  ("b", "Pues hoy encajará dos.")],
                 [("r", "Dos goles... Os lo habéis ganado."),
                  ("n", "¡LA SELECCIÓN ESTÁ EN LA FINAL DEL MUNDIAL!")], hielo=True),
        _partido("La gran final", "Imperia", "Max Invicto", "2v2", 1.0, 3, 240, (1, 2),
                 [("n", "Final del Mundial. Todo el planeta mira el mismo partido."),
                  ("r", "Imperia nunca ha perdido un partido. Nunca."),
                  ("m", "Os conocí en el patio del barrio. Mirad dónde estáis ahora."),
                  ("b", "Vamos a por ellos, compañero."),
                  ("t", "¡A por la copa!")],
                 [("r", "Los invencibles ahora sois vosotros."),
                  ("b", "¡¡CAMPEONES DEL MUNDO!!"),
                  ("n", "De novato del barrio a campeón del mundo. ¡Has completado la historia!")]),
    ]},
]
RETOS = []                       # la misma lista, plana: el partido número "gi"
for _ci, _cap in enumerate(HISTORIA):
    for _pi, _p in enumerate(_cap["partidos"]):
        _p.update(gi=len(RETOS), cap=_ci, num=_pi + 1)
        RETOS.append(_p)

# quién habla en los diálogos (nombre, colores de su ficha, letras); al rival se le pone su nombre
# (el color: 0 = el de tu equipo, 1 = el del rival, o unos colores propios)
HABLA = {"t": (None, 0, "TÚ"), "b": ("Bruno", 0, "B"),
         "m": ("Míster Pita", ("#f2a33a", "#8a5a10"), "M"), "r": (None, 1, "")}

# Skins. "req" = lo que hace falta para desbloquearla: None (gratis), ("estrellas", n) de la historia
# o ("victorias", n) en partida rápida contra el bot. Los colores de las fichas son todos gratis.
CAMPOS = [
    {"id": "clasico", "nombre": "Clásico", "req": None, "fuera": "#557a40", "raya_a": "#78a653",
     "raya_b": "#64934a", "linea": "#f4f8ef", "red": "#6c9455", "red_borde": "#d6e3cb", "red_hilo": "#7da566",
     "poste": "#1c2a96", "sombra": "#3d5a2b"},
    {"id": "patio", "nombre": "Patio del cole", "req": ("estrellas", 3), "fuera": "#7d6248", "raya_a": "#b8916a",
     "raya_b": "#a9825c", "linea": "#fff6e0", "red": "#9b7a58", "red_borde": "#efe3cf", "red_hilo": "#b09070",
     "poste": "#6b3f1d", "sombra": "#7a5a3c"},
    {"id": "playa", "nombre": "Playa", "req": ("estrellas", 9), "fuera": "#2f8fb8", "raya_a": "#f2d79b",
     "raya_b": "#e8c985", "linea": "#ffffff", "red": "#e0c27a", "red_borde": "#ffffff", "red_hilo": "#d4b46a",
     "poste": "#e65c3c", "sombra": "#c9a865"},
    {"id": "noche", "nombre": "Estadio de noche", "req": ("victorias", 2), "fuera": "#0f2418",
     "raya_a": "#2d6b3a", "raya_b": "#255c31", "linea": "#dff7ff", "red": "#1f4a2a", "red_borde": "#bfe6ff",
     "red_hilo": "#2f6a3f", "poste": "#ffd23f", "sombra": "#163a22"},
    {"id": "hielo", "nombre": "Pista de hielo", "req": ("estrellas", 20), "fuera": "#7fb2cc",
     "raya_a": "#e4f4fb", "raya_b": "#d3ebf6", "linea": "#3a7fb0", "red": "#c4e2ef", "red_borde": "#3a7fb0",
     "red_hilo": "#a9d3e6", "poste": "#1d4f7a", "sombra": "#a9cde0"},
    {"id": "neon", "nombre": "Neón", "req": ("victorias", 6), "fuera": "#0b0b1a", "raya_a": "#1b1b3a",
     "raya_b": "#161632", "linea": "#00e5ff", "red": "#22224a", "red_borde": "#ff3df5", "red_hilo": "#2c2c5c",
     "poste": "#ff3df5", "sombra": "#0f0f24"},
    {"id": "mundial", "nombre": "Final del Mundial", "req": ("estrellas", 48), "fuera": "#1a1240",
     "raya_a": "#3fa34d", "raya_b": "#36924a", "linea": "#ffd23f", "red": "#2e7a3d", "red_borde": "#ffd23f",
     "red_hilo": "#3f8f4c", "poste": "#ffd23f", "sombra": "#24603a"},
]

BALONES = [
    {"id": "clasico", "nombre": "Clásico", "req": None, "relleno": "#ffffff", "borde": "#151515",
     "mancha": "#222222"},
    {"id": "naranja", "nombre": "Naranja", "req": ("estrellas", 2), "relleno": "#ff9a2a", "borde": "#7a3a00",
     "mancha": "#ffffff"},
    {"id": "rayo", "nombre": "Rayo", "req": ("victorias", 1), "relleno": "#ffe14a", "borde": "#5a4a00",
     "mancha": "#2f6fe4"},
    {"id": "sandia", "nombre": "Sandía", "req": ("estrellas", 12), "relleno": "#3cb54a", "borde": "#1f5a24",
     "mancha": "#e5392f"},
    {"id": "galaxia", "nombre": "Galaxia", "req": ("victorias", 4), "relleno": "#2a1a5e", "borde": "#0b0620",
     "mancha": "#ff7ae0"},
    {"id": "hielo", "nombre": "Cristal", "req": ("estrellas", 28), "relleno": "#cfefff", "borde": "#2a6fa8",
     "mancha": "#4aa3df"},
    {"id": "oro", "nombre": "Balón de oro", "req": ("estrellas", 60), "relleno": "#ffd23f", "borde": "#7a5a00",
     "mancha": "#fff6c0"},
]

# colores de las fichas: (nombre, relleno, borde). Por defecto, tú rojo y el rival azul.
COLORES_FICHA = [("Rojo", "#e5392f", "#7d130d"), ("Azul", "#2f7fe0", "#0e377d"),
                 ("Verde", "#2fb84a", "#11581f"), ("Amarillo", "#f5c518", "#7a5c00"),
                 ("Morado", "#8a4fd1", "#3d1a73"), ("Naranja", "#ff8a2a", "#7a3a00"),
                 ("Rosa", "#ff5fa8", "#8a1a4f"), ("Celeste", "#5fd0ff", "#1a6a8a"),
                 ("Blanco", "#f2f2f2", "#8a8a8a"), ("Negro", "#2a2a2a", "#000000")]
SKINS = {"campo": CAMPOS, "balon": BALONES}
PESTANAS = [("campo", "Campo"), ("balon", "Balón"), ("fichas", "Fichas")]


# Online: las reglas que elige el anfitrión. Cada opción es (texto, valor para el Partido).
OPC_ONLINE = {
    "tiempo": [("1 min", 60), ("2 min", 120), ("3 min", 180), ("5 min", 300)],
    "goles": [("Sin límite", None), ("Primero a 3", 3), ("Primero a 5", 5), ("Primero a 7", 7)],
    "porterias": [("Normales", (1.0, 1.0)), ("Diminutas", (0.65, 0.65)), ("Enormes", (1.6, 1.6))],
    "bola": [("Normal", R_BOLA), ("Gigante", 17), ("Minúsculo", 6)],
    "hielo": [("Césped", False), ("Hielo", True)],
    "dif": [("Fáciles", 0.0), ("Normales", 0.5), ("Difíciles", 1.0)],     # los bots (solo en 2 contra 2)
}
NOMBRE_OPC = {"tiempo": "Duración", "goles": "Goles", "porterias": "Porterías", "bola": "Balón", "hielo": "Suelo",
              "dif": "Bots"}
SEL_ONLINE = {"tiempo": 1, "goles": 1, "porterias": 0, "bola": 0, "hielo": 0, "dif": 1}   # lo que sale al principio
# los modos online: (clave, nombre). En "historia" los dos juegan juntos un partido de dos de la historia.
MODOS_ONLINE = [("1v1", "1 contra 1"), ("2v2", "2 contra 2"), ("historia", "Historia juntos")]
RETOS_JUNTOS = [r["gi"] for r in RETOS if r["aliados"] >= 2]     # los partidos de la historia para dos
ESTADOS_PARTIDO = ["cuenta", "juego", "gol", "fin"]                               # (en las fotos van como número)

AYUDA = [
    "Mete el balón en la portería rival. Gana quien marque más goles.",
    "",
    "Jugador 1:   mover con  W A S D   ·   chutar con  ESPACIO  (o Mayús izquierda)",
    "Jugador 2:   mover con las  FLECHAS   ·   chutar con  ENTER  (o Control derecho)",
    "Si juegas tú solo puedes usar cualquiera de las dos formas.",
    "",
    "Para chutar, pulsa la tecla cuando toques el balón (vale pulsar justo antes).",
    "Con la tecla pulsada chutas cada vez que lo tocas (verás un aro blanco),",
    "¡pero te pones pesado y cada vez vas más lento! Suéltala y se te pasa.",
    "",
    "Si hay empate al acabar el tiempo, el siguiente gol gana (¡gol de oro!).",
    "Si el balón se queda atascado contra la banda, el árbitro lo saca hacia dentro.",
    "Esc o P: pausa.",
]

MAPA_J1 = {"izq": ("a",), "der": ("d",), "arriba": ("w",), "abajo": ("s",),
           "patada": ("space", "shift_l")}
MAPA_J2 = {"izq": ("left",), "der": ("right",), "arriba": ("up",), "abajo": ("down",),
           "patada": ("return", "kp_enter", "control_r", "kp_0", "shift_r")}

CARPETA = os.path.dirname(os.path.abspath(__file__))
CARPETA_PARTIDAS = os.path.join(CARPETA, "partidas")


# ============================================================== UTILIDADES
def limitar(v, a, b):
    return max(a, min(b, v))


def mezclar(c1, c2, t):
    """Color entre c1 y c2 (t de 0 a 1). Los colores son '#rrggbb'."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def color_texto(relleno):
    """Texto oscuro sobre colores claros y blanco sobre los oscuros."""
    r, g, b = (int(relleno[i:i + 2], 16) for i in (1, 3, 5))
    return "#1a1a1a" if 0.299 * r + 0.587 * g + 0.114 * b > 170 else "white"


def buscar_skin(cat, ident):
    for sk in SKINS[cat]:
        if sk["id"] == ident:
            return sk
    return SKINS[cat][0]


def texto_requisito(req):
    tipo, n = req
    if tipo == "estrellas":
        return f"Consigue {n} ★ en la historia"
    return f"Gana {n} {'partido' if n == 1 else 'partidos'} rápidos al bot"


def formato_tiempo(seg):
    m, s = divmod(max(0, int(seg)), 60)
    return f"{m}:{s:02d}"


def estrellas_texto(n):
    return "★" * n + "☆" * (3 - n)


def titulo_historia(ganador):
    """El título del final de un partido de la historia (tu equipo es el 0)."""
    return "¡Victoria!" if ganador == 0 else ("¡Empate!" if ganador is None else "Derrota")


def params_bot(dif):
    """Cómo juega un bot con dificultad dif (de 0 a 1): mezcla las filas de BOT."""
    dif = limitar(dif, 0.0, 1.0)
    a, b, t = (BOT[0], BOT[1], dif * 2) if dif < 0.5 else (BOT[1], BOT[2], (dif - 0.5) * 2)
    par = {k: a[k] * (1 - t) + b[k] * t for k in ("vel", "error", "pred", "cos")}
    par["reaccion"] = round(a["reaccion"] * (1 - t) + b["reaccion"] * t)
    par["defiende"] = dif >= DIF_DEFIENDE
    return par


def puntos_dif(dif):
    """La dificultad en bolitas: ●●○○○."""
    n = max(1, min(5, round(dif * 4) + 1))
    return "●" * n + "○" * (5 - n)


def rarezas(r):
    """Lo que tiene de especial un partido de la historia (lista de textos cortos)."""
    extras = []
    mia, suya = r.get("porterias", (1.0, 1.0))
    if mia == suya and suya < 1:
        extras.append("porterías diminutas")
    elif mia == suya and suya > 1:
        extras.append("porterías enormes")
    elif suya < mia:
        extras.append("portería rival pequeña")
    if r.get("bola", R_BOLA) > R_BOLA:
        extras.append("balón gigante")
    if r.get("bola", R_BOLA) < R_BOLA:
        extras.append("balón minúsculo")
    if r.get("hielo"):
        extras.append("campo de hielo")
    return extras


def texto_reglas(r, companero="bot", amigo=None):
    """Las reglas de un partido de la historia, en frases cortas. amigo = tu compañero online."""
    a, b = r["aliados"], r["rivales"]
    quien = "tú solo" if a == 1 else ("tú y Bruno, tu compañero bot" if companero == "bot" else
                                      "tú y el Jugador 2, en el mismo teclado")
    if amigo and a >= 2:
        quien = f"tú y {amigo}, cada uno en su ordenador"
    lineas = [f"{a} contra {b}  ({quien})"]
    lineas.append(f"Gana el primero que llegue a {r['goles']} goles, o quien vaya ganando a los "
                  f"{formato_tiempo(r['tiempo'])}")
    lineas.append(f"Dificultad: {puntos_dif(r['dif'])}  ·  si hay empate, gol de oro")
    extras = rarezas(r)
    if extras:
        lineas.append("Ojo: " + ", ".join(extras))
    lineas.append("★ ganar   ★★ y encajar " + (f"{r['dos']} gol" if r["dos"] == 1 else f"{r['dos']} goles")
                  + " o menos   ★★★ y encajar " + ("ninguno" if r["tres"] == 0 else
                                                  f"{r['tres']} o menos"))
    return lineas


def limpiar_sel(sel):
    """Las reglas online que llegan por la red, sin fiarse: índices válidos de OPC_ONLINE."""
    sel = dic(sel)
    return {k: sel[k] if type(sel.get(k)) is int and 0 <= sel[k] < len(OPC_ONLINE[k]) else SEL_ONLINE[k]
            for k in OPC_ONLINE}


def reglas_online(sel):
    """De las reglas elegidas (índices) a la configuración de un Partido."""
    return {k: OPC_ONLINE[k][i][1] for k, i in limpiar_sel(sel).items()}


def opciones_online(modo):
    """Las reglas que se pueden cambiar en cada modo online (en la historia vienen del partido)."""
    if modo == "historia":
        return []
    return [k for k in OPC_ONLINE if k != "dif" or modo == "2v2"]


def texto_reglas_online(sel, modo="1v1"):
    sel = limpiar_sel(sel)
    partes = [OPC_ONLINE["tiempo"][sel["tiempo"]][0], OPC_ONLINE["goles"][sel["goles"]][0].lower()]
    if modo == "2v2":
        partes.insert(0, "2 contra 2 (bots " + OPC_ONLINE["dif"][sel["dif"]][0].lower() + ")")
    if sel["porterias"]:
        partes.append("porterías " + OPC_ONLINE["porterias"][sel["porterias"]][0].lower())
    if sel["bola"]:
        partes.append("balón " + OPC_ONLINE["bola"][sel["bola"]][0].lower())
    if sel["hielo"]:
        partes.append("hielo")
    return "  ·  ".join(partes)


def evento_red(e):
    """Un evento del partido ("patada", x, y...) listo para mandarlo: con los números redondeados."""
    return [round(v, 1) if isinstance(v, float) else v for v in e]


def limpiar_abiertos(lista):
    """Los partidos de la historia que tiene abiertos el otro (llegan por la red, sin fiarse)."""
    lista = lista if isinstance(lista, list) else []
    return {v for v in lista[:len(RETOS)] if type(v) is int and 0 <= v < len(RETOS)}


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


def stats_nuevas():
    return {"partidas": 0, "ganadas": 0, "perdidas": 0, "empates": 0, "gf": 0, "gc": 0}


def datos_nuevos():
    # historia: estrellas de cada partido y "abiertos" = partidos abiertos sin jugar
    # (vienen de la primera versión del juego, que tenía 12 retos sueltos)
    return {"version": 2, "nivel": 1, "duracion": 1,
            "rapida": {m["clave"]: stats_nuevas() for m in MODOS},
            "historia": {"estrellas": [0] * len(RETOS), "abiertos": 0, "companero": "bot"},
            "skins": {"campo": "clasico", "balon": "clasico", "color": 0, "color_rival": 1},
            "online": {"jugadas": 0, "ganadas": 0, "perdidas": 0, "empates": 0, "gf": 0, "gc": 0},
            "ip": ""}                       # la última dirección escrita para unirse online


def entero(v):
    return v if type(v) is int and v >= 0 else 0


def dic(v):
    return v if isinstance(v, dict) else {}


def limpiar_datos(leido):
    """Mezcla lo leído con los valores por defecto, sin fiarse de lo que haya en el archivo."""
    datos = datos_nuevos()
    leido = dic(leido)
    if type(leido.get("nivel")) is int and 0 <= leido["nivel"] < len(NIVELES):
        datos["nivel"] = leido["nivel"]
    if type(leido.get("duracion")) is int and 0 <= leido["duracion"] < len(TIEMPOS):
        datos["duracion"] = leido["duracion"]
    for m in MODOS:
        e = dic(dic(leido.get("rapida")).get(m["clave"]))
        datos["rapida"][m["clave"]] = {k: entero(e.get(k)) for k in stats_nuevas()}
    sk, elegidas = datos["skins"], dic(leido.get("skins"))
    for cat in SKINS:
        if any(x["id"] == elegidas.get(cat) for x in SKINS[cat]):
            sk[cat] = elegidas[cat]
    for clave in ("color", "color_rival"):
        if type(elegidas.get(clave)) is int and 0 <= elegidas[clave] < len(COLORES_FICHA):
            sk[clave] = elegidas[clave]
    if sk["color"] == sk["color_rival"]:                    # los dos equipos no pueden ir igual
        sk["color_rival"] = (sk["color"] + 1) % len(COLORES_FICHA)
    o = dic(leido.get("online"))
    datos["online"] = {k: entero(o.get(k)) for k in datos["online"]}
    if isinstance(leido.get("ip"), str) and len(leido["ip"]) <= 60:
        datos["ip"] = leido["ip"].strip()
    h = dic(leido.get("historia"))
    lista = h.get("estrellas")
    lista = lista if isinstance(lista, list) else []
    if entero(leido.get("version")) < 2:
        # guardado de la primera versión (12 retos): no se mezclan sus estrellas con los partidos
        # nuevos, pero se abren tantos partidos como valían los retos que ganaste (cada uno, 2)
        ganados = sum(1 for v in lista if type(v) is int and v > 0)
        datos["historia"]["abiertos"] = min(len(RETOS) - 1, ganados * 2)
        return datos
    datos["historia"]["estrellas"] = [
        lista[i] if i < len(lista) and type(lista[i]) is int and 0 <= lista[i] <= 3 else 0
        for i in range(len(RETOS))]
    datos["historia"]["abiertos"] = min(len(RETOS) - 1, entero(h.get("abiertos")))
    if h.get("companero") in COMPANEROS:
        datos["historia"]["companero"] = h["companero"]
    return datos


def leer_json(ruta):
    try:
        with open(ruta, encoding="utf-8") as f:
            leido = json.load(f)
        return leido if isinstance(leido, dict) else {}
    except (OSError, ValueError):
        return {}                       # la primera vez no hay archivo


def cargar_datos(ruta):
    return limpiar_datos(leer_json(ruta).get("futbol"))


def guardar_datos(ruta, datos):
    """Guarda sin romper nada: escribe en .tmp y luego lo cambia de golpe (os.replace).
    Respeta lo que otros juegos hayan guardado en el mismo archivo."""
    try:
        todo = leer_json(ruta)
        todo["futbol"] = datos
        os.makedirs(CARPETA_PARTIDAS, exist_ok=True)
        tmp = ruta + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(todo, f, ensure_ascii=False, indent=2)
        os.replace(tmp, ruta)
        return True
    except (OSError, TypeError, ValueError) as e:
        print(f"No he podido guardar la partida: {e}")
        return False


# ============================================================== LÓGICA (sin dibujar nada)
class Cuerpo:
    """Un círculo que se mueve: el balón o un jugador. im = masa inversa (0 = no se mueve)."""

    def __init__(self, x, y, r, masa):
        self.x, self.y = float(x), float(y)
        self.vx = self.vy = 0.0
        self.r = r
        self.im = 1.0 / masa


class Jugador(Cuerpo):
    def __init__(self, equipo, control, dif):
        super().__init__(CX, CY, R_JUG, MASA_JUG)
        self.equipo = equipo            # 0 = rojo (ataca hacia la derecha), 1 = azul
        self.control = control          # "j1", "j2" o "bot"
        self.dif = dif                  # si es un bot: lo bueno que es (de 0 a 1)
        self.dx = self.dy = 0.0         # hacia dónde quiere ir (de -1 a 1)
        self.patada = False             # ¿tiene pulsada la tecla de chutar?
        self.antes = False              # ¿la tenía pulsada en el paso anterior?
        self.ventana = 0                # pasos que le quedan a la última pulsación para chutar
        self.bloqueada = False          # ya ha chutado con esta pulsación
        self.recarga = 0                # pasos que faltan para poder volver a chutar
        self.carga = 0                  # pasos seguidos con la tecla de chutar pulsada
        self.peso = 0.0                 # lo pesado que está por dejarla pulsada (de 0 a 1)
        self.flash = 0                  # pasos que dura el destello del chut


class Partido:
    """El campo, el balón, los jugadores, las reglas y el reloj."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.nombres = list(cfg["nombres"])
        self.dif = cfg.get("dif", 0.5)
        self.meta = cfg.get("goles")                        # goles para ganar (None = solo tiempo)
        self.restante = cfg["tiempo"] * FPS if cfg.get("tiempo") else None
        self.altos = [ALTO_PORTERIA * f for f in cfg.get("porterias", (1.0, 1.0))]
        hielo = cfg.get("hielo", False)
        self.acel = ACEL_HIELO if hielo else ACEL
        self.amort_jug = AMORT_HIELO if hielo else AMORT_JUG
        self.amort_bola = AMORT_BOLA_HIELO if hielo else AMORT_BOLA
        radio = cfg.get("bola", R_BOLA)
        self.bola = Cuerpo(CX, CY, radio, radio / R_BOLA)
        self.fuerza_patada = FUERZA_PATADA / math.sqrt(radio / R_BOLA)
        self.jugadores = []
        for eq, controles in enumerate(cfg["equipos"]):
            for c in controles:
                dif = cfg.get("dif_aliado", self.dif) if (c == "bot" and eq == 0) else self.dif
                self.jugadores.append(Jugador(eq, c, dif))
        self.cuerpos = self.jugadores + [self.bola]
        self.bots = [Bot(self, j) for j in self.jugadores if j.control == "bot"]
        self.construir_paredes()
        self.marcador = [0, 0]
        self.oro = False
        self.t_oro = 0
        self.ganador = None             # 0, 1 o None (empate) cuando acaba
        self.ultimo = 0                 # quién marcó el último gol
        self.decidido = False
        self.espera = 0
        self.eventos = []
        self.n_pasos = 0                # pasos desde que empezó (lo usan los bots para acordarse)
        self.saca = random.choice((0, 1))
        self.nuevo_saque()

    # ---------------------------------------------------------- el campo
    def construir_paredes(self):
        """Paredes como segmentos (ax, ay, bx, by): bandas, esquinas en diagonal y redes. Y los 4 postes."""
        hi, hd, k = self.altos[0] / 2, self.altos[1] / 2, CHAFLAN
        self.paredes = [
            (X0 + k, Y0, X1 - k, Y0), (X0 + k, Y1, X1 - k, Y1),                     # bandas
            (X0, Y0 + k, X0, CY - hi), (X0, CY + hi, X0, Y1 - k),                   # fondos
            (X1, Y0 + k, X1, CY - hd), (X1, CY + hd, X1, Y1 - k),
            (X0, Y0 + k, X0 + k, Y0), (X1 - k, Y0, X1, Y0 + k),                     # esquinas
            (X0, Y1 - k, X0 + k, Y1), (X1 - k, Y1, X1, Y1 - k),
            (X0 - PROF_RED, CY - hi, X0, CY - hi), (X0 - PROF_RED, CY + hi, X0, CY + hi),     # redes
            (X0 - PROF_RED, CY - hi, X0 - PROF_RED, CY + hi),
            (X1, CY - hd, X1 + PROF_RED, CY - hd), (X1, CY + hd, X1 + PROF_RED, CY + hd),
            (X1 + PROF_RED, CY - hd, X1 + PROF_RED, CY + hd)]
        self.postes = [(X0, CY - hi), (X0, CY + hi), (X1, CY - hd), (X1, CY + hd)]

    def posicion_saque(self, j):
        mismos = [o for o in self.jugadores if o.equipo == j.equipo]
        tabla = FORMACION[min(len(mismos), 3)]
        dx, dy = tabla[min(mismos.index(j), len(tabla) - 1)]
        return (CX - dx if j.equipo == 0 else CX + dx), CY + dy

    def nuevo_saque(self):
        """Todos a su sitio, el balón en el centro y cuenta atrás."""
        for j in self.jugadores:
            j.x, j.y = self.posicion_saque(j)
            j.vx = j.vy = j.dx = j.dy = 0.0
            j.patada = j.antes = j.bloqueada = False
            j.ventana = j.carga = j.recarga = 0
            j.peso = 0.0
        for b in self.bots:
            b.espera = 0
        self.bola.x, self.bola.y = CX, CY
        self.bola.vx = self.bola.vy = 0.0
        self.estado = "cuenta"
        self.cuenta = FRAMES_CUENTA
        self.saque = False
        self.t_saque = 0
        self.ancla = (CX, CY)           # dónde estaba el balón cuando empezó a atascarse
        self.t_atasco = 0               # pasos que lleva atascado
        self.atacante = {}              # quién va a por el balón en cada equipo {equipo: jugador}
        self.posesion = self.saca       # el equipo que tiene el balón (o None)
        self.dominio = [0.5, 0.5]       # cuánto lleva cada equipo la jugada (de 0 a 1, cambia despacio)

    # ---------------------------------------------------------- un paso de 1/60 s
    def paso(self):
        self.eventos = []
        self.n_pasos += 1
        if self.estado == "fin":
            return
        if self.estado == "cuenta":
            self.cuenta -= 1
            if self.cuenta <= 0:
                self.estado = "juego"
                self.saque, self.t_saque = True, 0
                self.eventos.append(("silbato",))
            return
        juego = self.estado == "juego"
        if juego:
            self.actualizar_roles()
            for b in self.bots:
                b.mandar()
        self.acelerar(juego)
        if juego:
            self.patear()
        for _ in range(SUBPASOS):
            self.mover(1.0 / SUBPASOS)
        self.frenar()
        if juego:
            self.vigilar_saque()
            self.vigilar_atasco()
            self.comprobar_gol()
            self.contar_tiempo()
        else:
            self.espera -= 1
            if self.espera <= 0:
                if self.decidido:
                    self.terminar(self.ultimo)
                else:
                    self.nuevo_saque()

    def actualizar_roles(self):
        """Quién va a por el balón en cada equipo y qué equipo lo tiene. Con margen: el papel solo
        cambia si otro está claramente más cerca, para que los bots no cambien de idea a cada momento."""
        b = self.bola

        def dist(j):
            return math.hypot(j.x - b.x, j.y - b.y)

        for eq in (0, 1):
            equipo = [j for j in self.jugadores if j.equipo == eq]
            if not equipo:
                continue
            mejor, actual = min(equipo, key=dist), self.atacante.get(eq)
            if actual not in equipo or dist(mejor) < dist(actual) - CAMBIO_ROL:
                self.atacante[eq] = mejor
        cerca = {j.equipo for j in self.jugadores if dist(j) < j.r + b.r + CONTROL}
        if len(cerca) == 1:                         # solo uno de los equipos lo toca: es suyo
            self.posesion = cerca.pop()
        for eq in (0, 1):
            meta = 0.5 if self.posesion is None else (1.0 if self.posesion == eq else 0.0)
            self.dominio[eq] += (meta - self.dominio[eq]) * DOMINIO

    def acelerar(self, juego):
        for j in self.jugadores:
            dx, dy = (j.dx, j.dy) if juego else (0.0, 0.0)
            m = math.hypot(dx, dy)
            if m > 1.0:
                dx, dy = dx / m, dy / m
            a = self.acel * (1 - FRENO_PESO * j.peso)       # cuanto más pesado, más lento
            j.vx += dx * a
            j.vy += dy * a

    def patear(self):
        """Con la tecla de chutar pulsada, chutas cada vez que tocas el balón (uno cada RECARGA_PATADA
        pasos). Si la sueltas, aún vale un momento (por si pulsaste un poco antes de llegar).
        Dejarla pulsada mucho rato te pone pesado (ver pesar)."""
        b = self.bola
        for j in self.jugadores:
            j.flash = max(0, j.flash - 1)
            j.recarga = max(0, j.recarga - 1)
            if j.patada and not j.antes:
                j.recarga = 0                           # una pulsación nueva siempre puede chutar
            if j.patada:
                j.ventana = VENTANA_PATADA              # mientras está pulsada, siempre lista
            else:
                j.bloqueada = False
            j.antes = j.patada
            self.pesar(j)
            if j.ventana <= 0 or j.recarga > 0:
                j.ventana = max(0, j.ventana - (0 if j.patada else 1))
                continue
            j.ventana -= 1
            dx, dy = b.x - j.x, b.y - j.y
            d = math.hypot(dx, dy)
            if 0 < d <= j.r + b.r + MARGEN_PATADA:
                b.vx += dx / d * self.fuerza_patada
                b.vy += dy / d * self.fuerza_patada
                j.ventana = 0
                j.recarga = RECARGA_PATADA
                j.bloqueada = True
                j.flash = 8
                self.posesion = j.equipo
                self.eventos.append(("patada", j.x + dx / d * j.r, j.y + dy / d * j.r))

    def pesar(self, j):
        """Con la tecla de chutar pulsada mucho rato, el peso sube; al soltarla, baja poco a poco."""
        if j.patada:
            j.carga += 1
            j.peso = max(j.peso, limitar((j.carga - GRACIA_PESO) / CARGA_PESO, 0.0, 1.0))
        else:
            j.carga = 0
            j.peso = max(0.0, j.peso - ALIVIO_PESO)

    def frenar(self):
        for j in self.jugadores:
            j.vx *= self.amort_jug
            j.vy *= self.amort_jug
        b = self.bola
        b.vx *= self.amort_bola
        b.vy *= self.amort_bola
        if abs(b.vx) < 0.004 and abs(b.vy) < 0.004:
            b.vx = b.vy = 0.0

    # ---------------------------------------------------------- física
    def mover(self, dt):
        for c in self.cuerpos:
            c.x += c.vx * dt
            c.y += c.vy * dt
        js = self.jugadores
        for i, a in enumerate(js):
            for o in js[i + 1:]:
                self.chocar(a, o, E_JUG_JUG)
            self.chocar(a, self.bola, E_BOLA_JUG)
        for c in self.cuerpos:
            e = E_BOLA_PARED if c is self.bola else E_JUG_PARED
            self.contra_paredes(c, e)
            self.contra_postes(c, e)
            c.x = limitar(c.x, X0 - PROF_RED + c.r, X1 + PROF_RED - c.r)     # por si acaso
            c.y = limitar(c.y, Y0 + c.r, Y1 - c.r)

    def chocar(self, a, b, e):
        """Choque de dos círculos: se separan y se reparten la velocidad según su masa."""
        dx, dy = b.x - a.x, b.y - a.y
        rr = a.r + b.r
        d2 = dx * dx + dy * dy
        if d2 >= rr * rr:
            return
        d = math.sqrt(d2)
        nx, ny = (dx / d, dy / d) if d > 1e-6 else (1.0, 0.0)
        tot = a.im + b.im
        sobra = rr - d
        a.x -= nx * sobra * a.im / tot
        a.y -= ny * sobra * a.im / tot
        b.x += nx * sobra * b.im / tot
        b.y += ny * sobra * b.im / tot
        rv = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
        if rv < 0:
            j = -(1 + e) * rv / tot
            a.vx -= j * a.im * nx
            a.vy -= j * a.im * ny
            b.vx += j * b.im * nx
            b.vy += j * b.im * ny

    def contra_paredes(self, c, e):
        for ax, ay, bx, by in self.paredes:
            sx, sy = bx - ax, by - ay
            t = limitar(((c.x - ax) * sx + (c.y - ay) * sy) / (sx * sx + sy * sy), 0.0, 1.0)
            dx, dy = c.x - (ax + sx * t), c.y - (ay + sy * t)        # desde el punto más cercano de la pared
            d2 = dx * dx + dy * dy
            if d2 >= c.r * c.r:
                continue
            d = math.sqrt(d2)
            if d > 1e-6:
                nx, ny = dx / d, dy / d
            else:                               # justo encima de la pared: se queda del lado de donde venía
                largo = math.hypot(sx, sy)
                nx, ny = -sy / largo, sx / largo
                if c.vx * nx + c.vy * ny > 0:
                    nx, ny = -nx, -ny
            c.x += nx * (c.r - d)
            c.y += ny * (c.r - d)
            vn = c.vx * nx + c.vy * ny
            if vn < 0:
                c.vx -= (1 + e) * vn * nx
                c.vy -= (1 + e) * vn * ny

    def contra_postes(self, c, e):
        for px, py in self.postes:
            dx, dy = c.x - px, c.y - py
            rr = c.r + R_POSTE
            d2 = dx * dx + dy * dy
            if d2 >= rr * rr:
                continue
            d = math.sqrt(d2)
            nx, ny = (dx / d, dy / d) if d > 1e-6 else (0.0, 1.0)
            c.x += nx * (rr - d)
            c.y += ny * (rr - d)
            vn = c.vx * nx + c.vy * ny
            if vn < 0:
                c.vx -= (1 + e) * vn * nx
                c.vy -= (1 + e) * vn * ny

    # ---------------------------------------------------------- reglas
    def vigilar_saque(self):
        """En el saque, cada equipo en su mitad y el rival fuera del círculo central."""
        if not self.saque:
            return
        self.t_saque += 1
        b = self.bola
        if (math.hypot(b.x - CX, b.y - CY) > 1.0 or math.hypot(b.vx, b.vy) > 0.05
                or self.t_saque > FRAMES_SAQUE_MAX):
            self.saque = False
            return
        for j in self.jugadores:
            if j.equipo == 0 and j.x > CX - j.r:
                j.x, j.vx = CX - j.r, min(j.vx, 0.0)
            elif j.equipo == 1 and j.x < CX + j.r:
                j.x, j.vx = CX + j.r, max(j.vx, 0.0)
            if j.equipo != self.saca:
                dx, dy = j.x - CX, j.y - CY
                d, lim = math.hypot(dx, dy), R_CENTRO + j.r
                if d < lim:
                    nx, ny = (dx / d, dy / d) if d > 1e-6 else ((-1.0 if j.equipo == 0 else 1.0), 0.0)
                    j.x, j.y = CX + nx * lim, CY + ny * lim

    def junto_a_banda(self):
        b = self.bola
        return min(b.x - X0, X1 - b.x, b.y - Y0, Y1 - b.y) < BANDA_ATASCO

    def vigilar_atasco(self):
        """Cuenta cuánto lleva el balón sin salir de un sitio pegado a la banda."""
        b = self.bola
        lejos = math.hypot(b.x - self.ancla[0], b.y - self.ancla[1]) > RADIO_ATASCO
        if self.saque or lejos or not self.junto_a_banda():
            self.ancla, self.t_atasco = (b.x, b.y), 0
            return
        self.t_atasco += 1
        if self.t_atasco >= FRAMES_ATASCO:
            self.sacar_atasco()

    def sacar_atasco(self):
        """El árbitro pita: pone el balón parado hacia el centro y aparta a los que estaban encima."""
        b = self.bola
        dx, dy = CX - b.x, CY - b.y
        d = math.hypot(dx, dy) or 1.0
        b.x = limitar(b.x + dx / d * SACAR_ATASCO, X0 + b.r, X1 - b.r)
        b.y = limitar(b.y + dy / d * SACAR_ATASCO, Y0 + b.r, Y1 - b.r)
        b.vx = b.vy = 0.0
        for j in self.jugadores:
            ex, ey = j.x - b.x, j.y - b.y
            e, lim = math.hypot(ex, ey), j.r + b.r + 45
            if e < lim:
                nx, ny = (ex / e, ey / e) if e > 1e-6 else (-dx / d, -dy / d)
                j.x = limitar(b.x + nx * lim, X0 + j.r, X1 - j.r)
                j.y = limitar(b.y + ny * lim, Y0 + j.r, Y1 - j.r)
                j.vx = j.vy = 0.0
        self.ancla, self.t_atasco = (b.x, b.y), 0
        self.eventos.append(("atasco", b.x, b.y))

    def comprobar_gol(self):
        b = self.bola
        if b.x + b.r < X0:
            self.marcar(1)
        elif b.x - b.r > X1:
            self.marcar(0)

    def marcar(self, eq):
        self.marcador[eq] += 1
        self.ultimo = eq
        self.saca = 1 - eq
        self.estado = "gol"
        self.espera = FRAMES_GOL
        self.decidido = self.oro or (self.meta is not None and self.marcador[eq] >= self.meta)
        for j in self.jugadores:
            j.dx = j.dy = 0.0
            j.patada = False
        self.eventos.append(("gol", eq))

    def contar_tiempo(self):
        if self.oro:
            self.t_oro += 1
            if self.t_oro >= ORO_MAX * FPS:
                self.terminar(None)
        elif self.restante is not None:
            self.restante -= 1
            if self.restante <= 0:
                m = self.marcador
                if m[0] != m[1]:
                    self.terminar(0 if m[0] > m[1] else 1)
                else:
                    self.oro = True
                    self.eventos.append(("oro",))

    def terminar(self, ganador):
        self.estado = "fin"
        self.ganador = ganador
        self.eventos.append(("fin",))

    def segundos(self):
        return math.ceil(self.restante / FPS) if self.restante is not None else 0

    # ---------------------------------------------------------- online: fotos del estado
    def a_foto(self):
        """(Anfitrión) El estado del partido en pocos números, para mandarlo por la red."""
        b = self.bola
        return {"e": ESTADOS_PARTIDO.index(self.estado), "c": self.cuenta, "r": self.restante,
                "o": int(self.oro), "to": self.t_oro, "m": list(self.marcador), "s": self.saca,
                "u": self.ultimo, "es": self.espera, "sq": int(self.saque),
                "b": [round(b.x, 1), round(b.y, 1), round(b.vx, 2), round(b.vy, 2)],
                "j": [[round(j.x, 1), round(j.y, 1), round(j.vx, 2), round(j.vy, 2), round(j.peso, 2),
                       int(j.ventana > 0), j.flash] for j in self.jugadores]}

    def de_foto(self, f):
        """(Invitado) Copia una foto del anfitrión. Devuelve dónde deben estar el balón y los jugadores,
        [(x, y, vx, vy), ...]: el dibujo los va acercando poco a poco, para que no vaya a saltos."""
        jugadores = [[float(v) for v in d[:5]] + [int(d[5]), int(d[6])] for d in f["j"]]
        bola = [float(v) for v in f["b"][:4]]
        if len(jugadores) != len(self.jugadores) or len(bola) != 4:
            raise ValueError("foto incompleta")
        self.estado = ESTADOS_PARTIDO[int(f["e"])]
        self.cuenta, self.espera, self.t_oro = int(f["c"]), int(f["es"]), int(f["to"])
        self.restante = None if f["r"] is None else int(f["r"])
        self.oro, self.saque = bool(f["o"]), bool(f["sq"])
        self.marcador = [int(f["m"][0]), int(f["m"][1])]
        self.saca, self.ultimo = int(f["s"]) % 2, int(f["u"]) % 2
        self.bola.vx, self.bola.vy = bola[2], bola[3]
        for j, d in zip(self.jugadores, jugadores):
            j.vx, j.vy, j.peso, j.ventana, j.flash = d[2], d[3], limitar(d[4], 0.0, 1.0), d[5], d[6]
        return [tuple(bola)] + [tuple(d[:4]) for d in jugadores]


class Bot:
    """El jugador de la máquina. Cada pocos pasos decide a dónde ir y chuta si le conviene."""

    def __init__(self, partido, jugador):
        self.p, self.j = partido, jugador
        self.par = params_bot(jugador.dif)
        self.espera = random.randint(0, self.par["reaccion"])
        self.obj = (jugador.x, jugador.y)       # el punto al que va
        self.u = (1.0 if jugador.equipo == 0 else -1.0, 0.0)    # hacia dónde quiere mandar el balón
        self.lado = random.choice((-1, 1))
        self.pausa_patada = 0                   # pasos que esperará antes de volver a chutar
        self.retirada = 0                       # pasos que se aparta de un balón atascado
        self.adelanto = random.uniform(80, 130)   # cuánto sube por delante del balón al ayudar
        self.abierto = random.uniform(100, 160)   # y cuánto se abre hacia el otro lado
        self.carril = random.choice((-1, 1))      # por qué lado sube al ayudar (-1 arriba, 1 abajo)
        self.ayuda = 0                          # pasos que le quedan yendo a echar una mano
        self.apoyando = False                   # ¿está colocándose para ayudar?
        self.sitio = (jugador.x, jugador.y)     # el sitio al que va al ayudar (se mueve poco a poco)
        self.t_apoyo = -999                     # cuándo estuvo ayudando por última vez
        self.fallo = random.gauss(0, self.par["error"] * 100)   # su fallo al apuntar (cambia de vez en cuando)
        self.rodeo = 1                          # por qué lado rodea el balón

    def mandar(self):
        """Deja puestas en el jugador sus 'teclas': hacia dónde va y si chuta."""
        j = self.j
        self.espera -= 1
        if self.espera <= 0:
            self.espera = self.par["reaccion"]
            self.pensar()
        if self.retirada > 0:
            self.retirada -= 1
            self.apartarse()
        self.ayuda = max(0, self.ayuda - 1)
        dx, dy = self.obj[0] - j.x, self.obj[1] - j.y
        d = math.hypot(dx, dy)
        if d < (QUIETO_APOYO if self.apoyando else 2):     # ya está en su sitio: quieto, sin bailar
            j.dx = j.dy = 0.0
        else:
            f = self.par["vel"] * min(1.0, d / 14)
            j.dx, j.dy = dx / d * f, dy / d * f
        quiere = self.quiere_chutar() and self.retirada == 0
        if j.bloqueada:                         # acaba de chutar: suelta la tecla un momento
            self.pausa_patada = 10
        if self.pausa_patada > 0:
            self.pausa_patada -= 1
            quiere = False
        j.patada = quiere

    def pensar(self):
        p, j, b = self.p, self.j, self.p.bola
        sentido = 1 if j.equipo == 0 else -1                    # hacia dónde ataca (en x)
        gx_rival, gx_propia = (X1, X0) if j.equipo == 0 else (X0, X1)
        alto_rival, alto_propio = p.altos[1 - j.equipo], p.altos[j.equipo]
        self.u = (float(sentido), 0.0)
        if p.saque and j.equipo != p.saca:                      # espera a que el rival saque
            self.obj = p.posicion_saque(j)
            return
        d = math.hypot(b.x - j.x, b.y - j.y)
        self.apoyando = False
        if self.retirada > 0:
            return
        if p.t_atasco > ATASCO_BOT and d < 110:                 # balón atascado junto a la banda
            rival_cerca = any(o.equipo != j.equipo and math.hypot(o.x - b.x, o.y - b.y) < 60 for o in p.jugadores)
            if rival_cerca and random.random() < 0.3:
                self.retirada = random.randint(35, 60)          # me aparto para que salga
            else:
                self.cargar(b.x, b.y)                           # sin dar vueltas: directo a por él
            return
        equipo = [o for o in p.jugadores if o.equipo == j.equipo]
        atacante = p.atacante.get(j.equipo, j)                  # el de mi equipo que va a por el balón
        if self.par["defiende"] and (atacante is not j or len(equipo) == 1):   # los demás paran los tiros
            punto = self.punto_parada(sentido, gx_propia, alto_propio)
            if punto and d > 40:
                self.obj = punto
                return
        # dónde estará el balón dentro de un momento
        t = min(30.0, d / 2.5) * self.par["pred"]
        k = (1 - p.amort_bola ** t) / (1 - p.amort_bola)
        bx = limitar(b.x + b.vx * k, X0 + b.r, X1 - b.r)
        by = limitar(b.y + b.vy * k, Y0 + b.r, Y1 - b.r)
        if atacante is j or d < 35 or self.toca_ayudar(atacante, d):
            self.atacar(bx, by, gx_rival, alto_rival)
        else:
            otros = [o for o in equipo if o is not atacante]
            self.apoyar(sentido, gx_propia, gx_rival, alto_propio, otros.index(j), p.dominio[j.equipo])

    def toca_ayudar(self, atacante, d):
        """True si voy a echar una mano: mi compañero pelea el balón con un rival encima y yo estoy cerca.
        Una vez decidido, va un rato seguido (sin arrepentirse a mitad de camino)."""
        p, b = self.p, self.p.bola
        if d > 260:
            self.ayuda = 0
        if self.ayuda > 0:
            return True
        if d > 170 or math.hypot(atacante.x - b.x, atacante.y - b.y) > 40:
            return False
        if any(o.equipo != self.j.equipo and math.hypot(o.x - b.x, o.y - b.y) < 40 for o in p.jugadores):
            self.ayuda = AYUDA_PASOS
            return True
        return False

    def punto_parada(self, sentido, gx_propia, alto):
        """Si el balón va hacia mi portería, el punto donde me pongo en su camino (o None)."""
        b, j = self.p.bola, self.j
        if b.vx * sentido > -1.5:
            return None
        xi = gx_propia + sentido * (j.r + 18)
        t = (xi - b.x) / b.vx
        if not 0 < t < 100:
            return None
        yi = b.y + b.vy * t
        if abs(yi - CY) > alto / 2 + 40:
            return None
        return xi, limitar(yi, CY - alto / 2 + 8, CY + alto / 2 - 8)

    def atacar(self, bx, by, gx_rival, alto):
        """Ir a por el balón por detrás (viendo la portería rival) para chutarlo hacia ella."""
        p, j, b = self.p, self.j, self.p.bola
        rivales = [o for o in p.jugadores if o.equipo != j.equipo]
        cerca = min(rivales, key=lambda o: abs(o.x - gx_rival))
        lado = -1 if cerca.y > CY else 1                        # tira al lado que deja libre el portero
        if self.par["error"] > 0.2:
            lado = self.lado                                    # los novatos ni miran
        if random.random() < 0.08:                              # el fallo cambia de vez en cuando,
            self.fallo = random.gauss(0, self.par["error"] * 100)   # no en cada decisión
        ay = CY + lado * alto * 0.28 + self.fallo
        ux, uy = self.sin_paredes(bx, by, gx_rival - bx, ay - by, alto)
        self.u = (ux, uy)
        vx, vy = j.x - bx, j.y - by
        atras = -(vx * ux + vy * uy)                            # > 0: estoy detrás del balón
        lateral = vx * uy - vy * ux
        sep = j.r + b.r
        if atras > 4 and abs(lateral) < sep * 1.3:
            self.obj = (bx + ux * 12, by + uy * 12)             # en línea: a por él
        elif atras > 4:
            self.obj = (bx - ux * (sep + 16), by - uy * (sep + 16))     # detrás pero torcido: me alineo
        else:                                                   # delante o al lado: rodeo el balón
            nx, ny = -uy, ux
            lado_ahora = vx * nx + vy * ny
            if abs(lado_ahora) > 8:                             # el lado solo cambia si está claro
                self.rodeo = 1 if lado_ahora > 0 else -1
            s = self.rodeo
            c = sep + 30
            self.obj = (bx + nx * s * c - ux * c * 0.7, by + ny * s * c - uy * c * 0.7)
        libre = (limitar(self.obj[0], X0 + j.r, X1 - j.r), limitar(self.obj[1], Y0 + j.r, Y1 - j.r))
        if math.hypot(libre[0] - self.obj[0], libre[1] - self.obj[1]) > 14:
            self.cargar(bx, by)             # balón en una esquina (o atascado): a por él, sea como sea
        else:
            self.obj = libre

    def sin_paredes(self, bx, by, ux, uy, alto):
        """Dirección de tiro (unitaria). Si el balón está pegado a una banda no se puede uno poner
        detrás de él mirando hacia dentro: entonces se le pega a lo largo de la banda."""
        j, b = self.j, self.p.bola
        sentido = 1 if j.equipo == 0 else -1
        largo = j.r + b.r + 16                                  # a qué distancia detrás me coloco
        n = math.hypot(ux, uy) or 1.0
        ux, uy = ux / n, uy / n
        paredes = [(0, 1, by - Y0), (0, -1, Y1 - by)]
        if abs(by - CY) > alto / 2:                             # (por la boca de la portería sí se puede)
            paredes += [(1, 0, bx - X0), (-1, 0, X1 - bx)]
        for nx, ny, dist in paredes:
            dot = ux * nx + uy * ny                             # > 0: quiero mandarlo hacia dentro
            tope = max(0.0, (dist - 4) / largo)
            if dot > tope:
                ux -= nx * (dot - tope)
                uy -= ny * (dot - tope)
                m = math.hypot(ux, uy)
                if m < 0.15:                                    # justo de cara a la banda: a lo largo
                    ux, uy = (float(sentido), 0.0) if nx == 0 else (0.0, -1.0 if by > CY else 1.0)
                else:
                    ux, uy = ux / m, uy / m
        return ux, uy

    def apartarse(self):
        """Se echa atrás, hacia el centro del campo, dejando sitio al balón."""
        b = self.p.bola
        dx, dy = CX - b.x, CY - b.y
        d = math.hypot(dx, dy) or 1.0
        self.obj = (b.x + dx / d * 90, b.y + dy / d * 90)

    def cargar(self, bx, by):
        """Ir directo al balón y chutarlo desde donde llegue (para desatascar esquinas)."""
        j = self.j
        self.obj = (bx, by)
        d = math.hypot(bx - j.x, by - j.y) or 1.0
        self.u = ((bx - j.x) / d, (by - j.y) / d)

    def apoyar(self, sentido, gx_propia, gx_rival, alto, k, dominio):
        """Dónde se pone el que no va a por el balón. dominio (de 0 a 1) = cuánto lleva mi equipo la
        jugada; cambia poco a poco, así que el sitio va de defender a atacar sin dar bandazos:
        - atacando (dominio 1): un poco por delante del balón, por el otro lado, para un rebote o un pase;
        - defendiendo (dominio 0): entre el balón y su portería, cerca de la jugada (no de portero);
        - en equipos de 3, el segundo ayudante se queda de cierre, más atrás."""
        b = self.p.bola
        if b.y > CY + CAMBIO_CARRIL:                # el carril (arriba o abajo) solo cambia si el balón
            self.carril = -1                        # se va claramente al otro lado
        elif b.y < CY - CAMBIO_CARRIL:
            self.carril = 1
        dx = gx_propia + sentido * limitar(abs(b.x - gx_propia) * 0.5, 70, 280)      # defendiendo
        lim = alto / 2 + 60
        dy = limitar(CY + (b.y - CY) * 0.6, CY - lim, CY + lim)
        if k >= 1:
            x = gx_propia + sentido * max(80, abs(b.x - gx_propia) * 0.4)
            y = CY + (b.y - CY) * 0.4
        else:
            ax = b.x + sentido * self.adelanto                                      # atacando
            ax = min(ax, gx_rival - 90) if sentido > 0 else max(ax, gx_rival + 90)
            ay = CY + self.carril * self.abierto
            x, y = dx + (ax - dx) * dominio, dy + (ay - dy) * dominio
        self.ir_a_sitio(limitar(x, X0 + 40, X1 - 40), limitar(y, Y0 + 40, Y1 - 40))
        self.u = (float(sentido), 0.0)

    def ir_a_sitio(self, x, y):
        """El sitio de ayudar se mueve poco a poco, nunca más deprisa de lo que corre el jugador:
        así no da medias vueltas cada vez que el balón cambia de dueño."""
        j, n = self.j, self.p.n_pasos
        if n - self.t_apoyo > 2 * self.par["reaccion"] + 2:
            self.sitio = (j.x, j.y)                 # hacía rato que no ayudaba: empieza desde donde está
        sx, sy = self.sitio
        mx, my = (x - sx) * 0.5, (y - sy) * 0.5
        m, tope = math.hypot(mx, my), 3.0 * self.par["reaccion"]
        if m > tope:
            mx, my = mx / m * tope, my / m * tope
        self.sitio = (sx + mx, sy + my)
        self.obj = self.sitio
        self.apoyando, self.t_apoyo = True, n

    def quiere_chutar(self):
        p, j, b = self.p, self.j, self.p.bola
        if p.estado != "juego":
            return False
        dx, dy = b.x - j.x, b.y - j.y
        d = math.hypot(dx, dy)
        if d == 0 or d > j.r + b.r + MARGEN_PATADA - 1:
            return False
        ux, uy = self.u
        if (dx * ux + dy * uy) / d > self.par["cos"]:
            return True
        sentido = 1 if j.equipo == 0 else -1
        gx_propia = X0 if j.equipo == 0 else X1
        return abs(b.x - gx_propia) < 170 and dx * sentido > 0      # despejar si hay peligro


# ============================================================== EL JUEGO (ventana y dibujo)
class Juego:
    def __init__(self, usuario):
        self.usuario = usuario
        self.ruta = ruta_partida(usuario)
        self.datos = cargar_datos(self.ruta)

        self.root = tk.Tk()
        self.root.title("Fútbol 2D")
        self.root.resizable(False, False)
        self.canvas = tk.Canvas(self.root, width=ANCHO, height=ALTO, highlightthickness=0)
        self.canvas.pack()
        self.aplicar_skins()
        self.pestana = "campo"      # pestaña abierta en la pantalla de skins

        self.estado = "menu"        # menu, rapida, mapa, dialogo, intro, ayuda, skins, partido, pausa, fin
        self.modo = "rapida"        # rapida o historia
        self.clave = MODOS[0]["clave"]
        self.nreto = 0              # partido de la historia que se juega (su número en RETOS)
        self.cap = 0                # capítulo que se ve en la pantalla de la historia
        self.dialogo = None         # {"lineas", "i", "fin", "t"} mientras se lee un diálogo
        self.partido = None
        self.botones = []           # (x0, y0, x1, y1, acción)
        self.hover = None
        self.teclas = set()         # teclas pulsadas ahora mismo
        self.sueltas = {}           # soltar una tecla se retrasa un poco (por el "repetir" de Linux)
        self.fin_titulo = ""
        self.fin_lineas = []
        self.fin_ops = []
        self.t_fin = 0.0
        self.dos_humanos = False
        self.cache = {}             # último texto de cada elemento del dibujo
        self.confeti = []
        self.efectos = []
        self.giro = 0.0
        self.t_anim = 0
        self.aviso_atasco = 0
        self.aviso = ""             # aviso en el menú (por ejemplo, "tu rival se ha desconectado")
        # online
        self.con = None             # la conexión de red.py (None si no se juega online)
        self.lado = 0               # el equipo del anfitrión (0 = izquierda); cambia en cada revancha
        self.mi_eq = 0              # el equipo que manejo yo
        self.sel_online = dict(SEL_ONLINE)
        self.modo_online = "1v1"    # 1v1, 2v2 o historia (los dos juntos)
        self.reto_online = None     # el partido de la historia que se juega online (su número en RETOS)
        self.abiertos_rival = set() # los partidos de la historia que tiene abiertos el otro
        self.mi_control = "j1"      # mi ficha online: j1 = el anfitrión, j2 = el invitado
        self.otro_nombre = ""       # el nombre del otro jugador online
        self.rival_fuera = self.quiero_revancha = self.quiere_revancha = self.resultado_online = False
        self.teclas_rival, self.env_teclas, self.t_env = [0] * 5, None, 0.0
        self.ev_pend, self.n_paso, self.objetivos, self.desde_foto, self.esc_t = [], 0, None, 0, 0.0
        self.fin_base = []

        self.canvas.bind("<Motion>", self.al_mover)
        self.canvas.bind("<ButtonPress-1>", self.al_pulsar)
        self.root.bind("<KeyPress>", self.al_pulsar_tecla)
        self.root.bind("<KeyRelease>", self.al_soltar_tecla)
        self.root.bind("<FocusOut>", lambda e: self.teclas.clear())
        self.root.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.centrar()
        self.mostrar_menu()
        self.root.focus_force()
        self.proximo = time.monotonic()
        self.bucle()

    def centrar(self):
        self.root.update_idletasks()
        x = (self.root.winfo_screenwidth() - ANCHO) // 2
        y = max(0, (self.root.winfo_screenheight() - ALTO) // 3)
        self.root.geometry(f"+{x}+{y}")

    def cerrar(self):
        if self.con is not None:                    # cerrar a mitad de un partido online = abandonar
            if self.modo == "online" and self.estado == "partido" and not self.resultado_online:
                self.enviar("abandono")
                self.resultado_online = True
                self.contar_abandono()
            self.cerrar_red()
        guardar_datos(self.ruta, self.datos)
        self.root.destroy()

    def guardar(self):
        guardar_datos(self.ruta, self.datos)

    # ---------------------------------------------------------- bucle: 60 pasos por segundo
    def bucle(self):
        self.un_paso()
        self.proximo += 1.0 / FPS
        espera = int((self.proximo - time.monotonic()) * 1000)
        if espera < -100:                       # si vamos muy tarde, no intentamos recuperar
            self.proximo = time.monotonic()
        self.root.after(max(1, espera), self.bucle)

    def un_paso(self):
        """Lo que pasa en 1/60 de segundo."""
        if self.con is not None:
            self.red_online()
        if self.estado != "partido":
            return
        if self.modo == "online":
            if self.con is None:
                return
            if self.con.rol == "anfitrion":
                self.paso_anfitrion()
            else:
                self.paso_invitado()
            return
        self.leer_teclas()
        self.partido.paso()
        self.dibujar_partido()
        self.procesar_eventos()             # después de dibujar: la pantalla final queda por encima

    # ---------------------------------------------------------- teclado y ratón
    def al_pulsar_tecla(self, e):
        k = e.keysym.lower()
        pendiente = self.sueltas.pop(k, None)
        if pendiente is not None:
            self.root.after_cancel(pendiente)
        if k in self.teclas:
            return                              # es el "repetir tecla" de Linux, no una pulsación nueva
        self.teclas.add(k)
        self.tecla_nueva(k)

    def al_soltar_tecla(self, e):
        k = e.keysym.lower()
        if k in self.sueltas:
            self.root.after_cancel(self.sueltas[k])
        self.sueltas[k] = self.root.after(30, lambda: self.soltar(k))

    def soltar(self, k):
        self.sueltas.pop(k, None)
        self.teclas.discard(k)

    def tecla_nueva(self, k):
        s = self.estado
        if k == "escape":
            self.atras()
        elif s == "menu":
            acciones = {"1": self.mostrar_rapida, "2": self.mostrar_mapa, "3": self.mostrar_skins,
                        "4": self.mostrar_ayuda, "o": self.abrir_online}
            if k in acciones:
                acciones[k]()
        elif s == "rapida" and k in ("1", "2", "3", "4"):
            self.empezar_rapida(MODOS[int(k) - 1]["clave"])
        elif s == "online_reglas":
            self.tecla_reglas_online(k)
        elif s == "mapa":
            self.tecla_mapa(k)
        elif s == "skins":
            self.tecla_skins(k)
        elif s == "dialogo" and k in ("return", "kp_enter", "space"):
            self.avanzar_dialogo()
        elif s == "intro" and k == "return":
            self.empezar_historia(self.nreto)
        elif s == "intro" and k in ("c", "left", "right") and RETOS[self.nreto]["aliados"] >= 2:
            self.cambiar_companero()
        elif s == "fin" and k == "return" and self.fin_ops and time.monotonic() - self.t_fin > 0.8:
            self.fin_ops[0][1]()                # (la pausa evita pulsar Enter sin querer al acabar)
        elif s == "partido" and k == "p" and self.modo != "online":       # online no hay pausa
            self.pausar()
        elif s == "pausa" and k in ("p", "return"):
            self.reanudar()

    def atras(self):
        """Esc: un paso atrás."""
        s = self.estado
        if s == "menu":
            self.cerrar()
        elif s in ("rapida", "ayuda", "mapa", "skins"):
            self.mostrar_menu()
        elif s in ("online_reglas", "online_espera"):
            self.dejar_online()
        elif s == "partido" and self.modo == "online":
            self.esc_online()
        elif s == "intro":
            self.mostrar_mapa()
        elif s == "dialogo":
            self.fin_dialogo()                  # Esc salta el diálogo
        elif s == "partido":
            self.pausar()
        elif s == "pausa":
            self.reanudar()
        elif s == "fin":
            self.salir_del_partido()

    def al_mover(self, e):
        nuevo = None
        for i, (x0, y0, x1, y1, _) in enumerate(self.botones):
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                nuevo = i
        if nuevo != self.hover:
            self.hover = nuevo
            self.redibujar_pantalla()

    def al_pulsar(self, e):
        if self.estado == "dialogo":
            self.avanzar_dialogo()
            return
        for x0, y0, x1, y1, accion in self.botones:
            if x0 <= e.x <= x1 and y0 <= e.y <= y1:
                accion()
                return

    def leer_teclas(self):
        """Pone en cada jugador humano lo que están pulsando sus teclas. Online (solo lo hace el anfitrión):
        j1 es el anfitrión, con sus teclas, y j2 el invitado, con las que llegan por la red."""
        for j in self.partido.jugadores:
            if j.control == "bot":
                continue
            if self.modo == "online":
                d = self.teclas_de([MAPA_J1, MAPA_J2]) if j.control == "j1" else self.teclas_rival
            elif self.dos_humanos:
                d = self.teclas_de([MAPA_J1 if j.control == "j1" else MAPA_J2])
            else:
                d = self.teclas_de([MAPA_J1, MAPA_J2])      # solo hay un humano: vale cualquiera
            self.poner_teclas(j, d)

    def teclas_de(self, mapas):
        """[arriba, abajo, izquierda, derecha, chut] (1 = pulsada) con las teclas de esos mapas."""
        t = self.teclas
        return [int(any(k in t for m in mapas for k in m[c])) for c in ("arriba", "abajo", "izq", "der", "patada")]

    def poner_teclas(self, j, d):
        j.dx, j.dy, j.patada = d[3] - d[2], d[1] - d[0], bool(d[4])

    # ---------------------------------------------------------- dibujo básico
    def texto(self, x, y, txt, tam=14, color="white", ancla="center", sombra=True, tags=(), negrita=True):
        c = self.canvas
        fuente = (FUENTE, tam, "bold" if negrita else "normal")
        if sombra:
            c.create_text(x + 2, y + 2, text=txt, fill="#0a1a0e", font=fuente, anchor=ancla, tags=tags)
        return c.create_text(x, y, text=txt, fill=color, font=fuente, anchor=ancla, tags=tags)

    def zona(self, x0, y0, x1, y1, accion):
        """Registra una zona de clic y dice si el ratón está encima."""
        self.botones.append((x0, y0, x1, y1, accion))
        return self.hover == len(self.botones) - 1

    def boton(self, x0, y0, x1, y1, txt, accion, tam=16, tags=(), activo=False):
        encima = self.zona(x0, y0, x1, y1, accion)
        self.canvas.create_rectangle(x0, y0, x1, y1, fill=BOTON_ON if (encima or activo) else BOTON,
                                     outline=ORO if (encima or activo) else BORDE_BOTON, width=3, tags=tags)
        self.canvas.create_text((x0 + x1) / 2, (y0 + y1) / 2, text=txt, fill="white",
                                font=(FUENTE, tam, "bold"), tags=tags)

    def ficha(self, x, y, r, eq, txt="", tags=(), colores=None):
        """Una ficha de jugador, quieta (para menús). colores = (relleno, borde) si no es de un equipo."""
        c = self.canvas
        relleno, borde = colores or self.colores[eq]
        c.create_oval(x - r, y - r, x + r, y + r, fill=relleno, outline=borde, width=2, tags=tags)
        c.create_oval(x - r * 0.6, y - r * 0.65, x - r * 0.1, y - r * 0.2, fill="#ffffff",
                      stipple="gray50", outline="", tags=tags)
        if txt:
            c.create_text(x, y + r * 0.1, text=txt, fill=color_texto(relleno),
                          font=(FUENTE, max(7, int(r * 0.5)), "bold"), tags=tags)

    def balon(self, x, y, r, tags=(), skin=None):
        """Un balón quieto (para menús y vistas previas), con la skin puesta o la que se pase."""
        c, sk = self.canvas, skin or self.balon_sk
        c.create_oval(x - r, y - r, x + r, y + r, fill=sk["relleno"], outline=sk["borde"], width=2, tags=tags)
        p = []
        for i in range(5):
            a = i * 2 * math.pi / 5 - math.pi / 2
            p += [x + math.cos(a) * r * 0.45, y + math.sin(a) * r * 0.45]
        c.create_polygon(p, fill=sk["mancha"], outline="", tags=tags)

    def fondo_cesped(self):
        """Fondo de los menús: césped a rayas con el círculo central."""
        c = self.canvas
        c.delete("all")
        self.botones = []
        k = self.campo
        c.create_rectangle(0, 0, ANCHO, ALTO, fill=k["fuera"], outline="")
        ancho = ANCHO / 12
        for i in range(12):
            c.create_rectangle(i * ancho, 0, (i + 1) * ancho, ALTO, fill=k["raya_a"] if i % 2 == 0 else k["raya_b"],
                               outline="")
        claro = color_texto(k["raya_a"]) != "white"             # campos claros: se oscurecen más
        c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50" if claro else "gray25", outline="")
        c.create_line(CX, 0, CX, ALTO, fill=k["linea"], width=3, stipple="gray50")
        c.create_oval(CX - 190, ALTO / 2 - 190, CX + 190, ALTO / 2 + 190, outline=k["linea"], width=3,
                      stipple="gray50")

    def titulo(self, txt, y=70, tam=40):
        self.texto(CX, y, txt, tam, "white")

    def redibujar_pantalla(self):
        pantallas = {"menu": self.dibujar_menu, "rapida": self.dibujar_rapida, "mapa": self.dibujar_mapa,
                     "intro": self.dibujar_intro, "ayuda": self.dibujar_ayuda, "dialogo": self.dibujar_dialogo,
                     "skins": self.dibujar_skins, "online_reglas": self.dibujar_online_reglas,
                     "online_espera": self.dibujar_online_espera,
                     "pausa": self.dibujar_pausa, "fin": self.dibujar_fin}
        if self.estado in pantallas:
            pantallas[self.estado]()

    def total_estrellas(self):
        return sum(self.datos["historia"]["estrellas"])

    # ---------------------------------------------------------- menú principal
    def mostrar_menu(self, aviso=""):
        self.estado = "menu"
        self.partido = None
        self.hover = None
        self.aviso = aviso
        self.dibujar_menu()

    def dibujar_menu(self):
        self.fondo_cesped()
        self.ficha(110, 112, 40, 0)
        self.ficha(850, 112, 40, 1)
        self.titulo("FÚTBOL 2D", 112, 62)
        self.texto(CX, 170, "Marca más goles que el rival", 15, TEXTO_SUAVE, negrita=False)
        self.boton(250, 200, 710, 252, "1   PARTIDA RÁPIDA", self.mostrar_rapida, 18)
        self.boton(250, 262, 710, 314, f"2   HISTORIA  ·  {self.total_estrellas()} de {3 * len(RETOS)} ★",
                   self.mostrar_mapa, 17)
        self.boton(250, 324, 710, 376, "3   SKINS  ·  campo, balón, colores", self.mostrar_skins, 16)
        self.boton(250, 386, 710, 438, "4   CÓMO SE JUEGA", self.mostrar_ayuda, 18)
        self.boton(250, 448, 710, 492, "Salir", self.cerrar, 15)
        self.balon(CX, 528, 12)
        self.texto(CX - 22, 528, f"Hola, {self.usuario}", 14, ORO, "e")
        self.texto(CX, 580, "Jugador 1: W A S D + Espacio   ·   Jugador 2: flechas + Enter", 12,
                   TEXTO_SUAVE, negrita=False)
        self.texto(CX, 604, "Teclas 1 a 4 para ir rápido  ·  Esc: salir", 11, TEXTO_SUAVE, negrita=False)
        self.boton(800, 590, 946, 630, "Online (O)", self.abrir_online, 13)
        if self.aviso:
            self.texto(CX, 556, self.aviso, 12, "#ffc9c0")

    def mostrar_ayuda(self):
        self.estado = "ayuda"
        self.hover = None
        self.dibujar_ayuda()

    def dibujar_ayuda(self):
        c = self.canvas
        self.fondo_cesped()
        self.titulo("CÓMO SE JUEGA", 70, 38)
        c.create_rectangle(110, 115, 850, 505, fill=PANEL, outline=BORDE_BOTON, width=3)
        for i, linea in enumerate(AYUDA):
            self.texto(CX, 143 + i * 28, linea, 13, "white", sombra=False, negrita=False)
        self.boton(380, 530, 580, 580, "Volver", self.mostrar_menu, 15)

    # ---------------------------------------------------------- skins
    def aplicar_skins(self):
        """Pone los colores elegidos: el campo, el balón y las fichas de cada equipo."""
        sk = self.datos["skins"]
        self.campo = buscar_skin("campo", sk["campo"])
        self.balon_sk = buscar_skin("balon", sk["balon"])
        self.colores = [COLORES_FICHA[sk["color"]][1:], COLORES_FICHA[sk["color_rival"]][1:]]
        self.canvas.configure(bg=self.campo["fuera"])

    def victorias(self):
        """Partidos rápidos ganados contra el bot (los que cuentan para las skins)."""
        return sum(self.datos["rapida"][k]["ganadas"] for k in ("1v1_bot", "2v2_humanos", "2v2_mixto"))

    def skin_libre(self, sk):
        if sk["req"] is None:
            return True
        tipo, n = sk["req"]
        return (self.total_estrellas() if tipo == "estrellas" else self.victorias()) >= n

    def libres(self):
        return {(cat, sk["id"]) for cat in SKINS for sk in SKINS[cat] if self.skin_libre(sk)}

    def mostrar_skins(self):
        self.estado = "skins"
        self.hover = None
        self.dibujar_skins()

    def cambiar_pestana(self, cat):
        self.pestana = cat
        self.hover = None
        self.dibujar_skins()

    def tecla_skins(self, k):
        claves = [p[0] for p in PESTANAS]
        i = claves.index(self.pestana)
        if k in ("left", "right"):
            self.cambiar_pestana(claves[(i + (1 if k == "right" else -1)) % len(claves)])
        elif k in ("1", "2", "3"):
            self.cambiar_pestana(claves[int(k) - 1])

    def equipar(self, cat, ident):
        self.datos["skins"][cat] = ident
        self.aplicar_skins()
        self.guardar()
        self.dibujar_skins()

    def elegir_color(self, clave, i):
        """Cambia el color de tu equipo (clave "color") o del rival ("color_rival"); no pueden ser iguales."""
        sk = self.datos["skins"]
        otra = "color_rival" if clave == "color" else "color"
        if sk[otra] == i:
            sk[otra] = sk[clave]                    # si eliges el del otro, se cambian
        sk[clave] = i
        self.aplicar_skins()
        self.guardar()
        self.dibujar_skins()

    def dibujar_skins(self):
        c = self.canvas
        self.fondo_cesped()
        self.titulo("SKINS", 44, 34)
        self.texto(CX, 82, f"Tienes {self.total_estrellas()} ★ en la historia y {self.victorias()} "
                           f"{'victoria' if self.victorias() == 1 else 'victorias'} contra el bot en partida rápida",
                   12, TEXTO_SUAVE, negrita=False)
        for i, (cat, nombre) in enumerate(PESTANAS):
            x0 = 225 + i * 175
            self.boton(x0, 100, x0 + 160, 138, f"{i + 1}  {nombre}", lambda cat=cat: self.cambiar_pestana(cat), 14,
                       activo=cat == self.pestana)
        if self.pestana == "fichas":
            self.dibujar_colores()
        else:
            for i, sk in enumerate(SKINS[self.pestana]):
                x0, y0 = 76 + (i % 4) * 206, 152 + (i // 4) * 182
                self.tarjeta_skin(sk, x0, y0, x0 + 190, y0 + 170)
        self.boton(380, 528, 580, 568, "Volver", self.mostrar_menu, 14)
        c.create_text(CX, 600, text="Clic para elegir  ·  ← →: cambiar de pestaña  ·  Esc: volver",
                      fill="white", font=(FUENTE, 11))

    def tarjeta_skin(self, sk, x0, y0, x1, y1):
        """Una skin de campo o de balón: vista previa, nombre y si está puesta, libre o bloqueada."""
        c, cat = self.canvas, self.pestana
        libre = self.skin_libre(sk)
        puesta = self.datos["skins"][cat] == sk["id"]
        accion = (lambda: self.equipar(cat, sk["id"])) if libre else (lambda: None)
        encima = self.zona(x0, y0, x1, y1, accion) and libre
        c.create_rectangle(x0, y0, x1, y1, fill=BOTON_ON if encima else BOTON,
                           outline=ORO if (puesta or encima) else BORDE_BOTON, width=4 if puesta else 3)
        vx0, vy0, vx1, vy1 = x0 + 10, y0 + 10, x1 - 10, y0 + 104
        if cat == "campo":
            self.mini_campo(vx0, vy0, vx1, vy1, sk)
        else:
            c.create_rectangle(vx0, vy0, vx1, vy1, fill=self.campo["raya_a"], outline="")
            self.balon((vx0 + vx1) / 2, (vy0 + vy1) / 2, 30, skin=sk)
        if not libre:
            c.create_rectangle(vx0, vy0, vx1, vy1, fill="black", stipple="gray50", outline="")
            self.candado((vx0 + vx1) / 2, (vy0 + vy1) / 2 + 2)
        c.create_text((x0 + x1) / 2, y0 + 124, text=sk["nombre"], fill="white" if libre else "#9aa79f",
                      font=(FUENTE, 12, "bold"))
        if puesta:
            estado, color = "✔ Puesta", ORO
        elif libre:
            estado, color = "Clic para ponerla", TEXTO_SUAVE
        else:
            estado, color = texto_requisito(sk["req"]), "#e3cf9a"
        c.create_text((x0 + x1) / 2, y0 + 150, text=estado, fill=color, width=x1 - x0 - 10, justify="center",
                      font=(FUENTE, 9, "bold" if puesta else "normal"))

    def mini_campo(self, x0, y0, x1, y1, sk):
        """Un campo pequeñito con los colores de una skin."""
        c = self.canvas
        c.create_rectangle(x0, y0, x1, y1, fill=sk["fuera"], outline="")
        px0, py0, px1, py1 = x0 + 12, y0 + 10, x1 - 12, y1 - 10
        w = (px1 - px0) / 6
        for i in range(6):
            c.create_rectangle(px0 + i * w, py0, px0 + (i + 1) * w, py1,
                               fill=sk["raya_a"] if i % 2 == 0 else sk["raya_b"], outline="")
        xm, ym = (px0 + px1) / 2, (py0 + py1) / 2
        c.create_rectangle(px0, py0, px1, py1, outline=sk["linea"], width=2)
        c.create_line(xm, py0, xm, py1, fill=sk["linea"], width=2)
        c.create_oval(xm - 14, ym - 14, xm + 14, ym + 14, outline=sk["linea"], width=2)
        for gx in (px0 - 7, px1):
            c.create_rectangle(gx, ym - 12, gx + 7, ym + 12, fill=sk["red"], outline=sk["red_borde"])
        r = limitar((x1 - x0) / 24, 7, 16)                     # fichas más grandes si cabe
        self.ficha(px0 + r * 3.5, ym + r * 1.4, r, 0)
        self.ficha(px1 - r * 3.5, ym - r * 1.4, r, 1)
        self.balon(xm, ym, r * 0.65)

    def dibujar_colores(self):
        """La pestaña de las fichas: el color de tu equipo, el del rival y cómo quedan."""
        c = self.canvas
        sk = self.datos["skins"]
        filas = (("color", "Tu equipo", 206), ("color_rival", "El rival", 300))
        for clave, nombre, y in filas:
            self.texto(CX, y - 44 if clave == "color" else y - 38, f"{nombre}:  {COLORES_FICHA[sk[clave]][0]}",
                       15, "white")
            otra = sk["color_rival" if clave == "color" else "color"]
            for i, (_, relleno, borde) in enumerate(COLORES_FICHA):
                x = CX + (i - (len(COLORES_FICHA) - 1) / 2) * 66
                encima = self.zona(x - 28, y - 28, x + 28, y + 28, lambda clave=clave, i=i: self.elegir_color(clave, i))
                if sk[clave] == i or encima:
                    c.create_oval(x - 30, y - 30, x + 30, y + 30, outline=ORO if sk[clave] == i else "white", width=4)
                self.ficha(x, y, 22, 0, "TÚ" if clave == "color" else "", colores=(relleno, borde))
                if i == otra:                         # el color que ya tiene el otro equipo
                    c.create_line(x - 12, y + 24, x + 12, y + 24, fill="white", width=3)
        c.create_rectangle(170, 352, 790, 512, fill=PANEL, outline=BORDE_BOTON, width=2)
        self.mini_campo(186, 364, 774, 500, self.campo)
        c.create_text(CX, 340, text="(si eliges el color del otro equipo, se cambian)", fill="white",
                      font=(FUENTE, 10))

    # ---------------------------------------------------------- online (red local, con red.py)
    def abrir_online(self):
        """El botón «Online» del menú: crear partida o unirse (ventana de red.py)."""
        if self.estado != "menu":
            return
        if red is None:
            return self.mostrar_menu("Para jugar online falta red.py (va junto a Juegos.py).")
        try:
            con, ip = red.dialogo(self.root, "futbol", self.usuario, self.datos.get("ip", ""))
        except Exception as e:                      # (la red nunca debe cerrar el juego)
            return self.mostrar_menu(f"No se ha podido abrir el modo online: {e}")
        self.teclas.clear()
        if isinstance(ip, str) and ip.strip() != self.datos["ip"] and len(ip) <= 60:
            self.datos["ip"] = ip.strip()
            self.guardar()
        if con is None:
            return self.mostrar_menu()
        self.empezar_conexion(con)

    def empezar_conexion(self, con):
        """Ya hay conexión: el anfitrión elige el modo y las reglas y el invitado espera."""
        self.con, self.modo, self.lado = con, "online", 0
        self.rival_fuera = self.quiero_revancha = self.quiere_revancha = False
        self.hover = None
        self.abiertos_rival = set()
        if con.rol == "anfitrion":
            self.estado = "online_reglas"
            self.dibujar_online_reglas()
        else:
            self.esperar_reglas()

    def enviar(self, t, **datos):
        """Manda un mensaje al rival sin que un fallo de red pueda romper nada."""
        if self.con is None:
            return False
        try:
            return self.con.enviar(t, **datos)
        except Exception:
            return False

    def cerrar_red(self):
        if self.con is not None:
            try:
                self.con.cerrar()
            except Exception:
                pass
        self.con = None

    def dejar_online(self, aviso=""):
        """Cierra la conexión y vuelve al menú de siempre."""
        self.cerrar_red()
        self.modo = "rapida"
        self.partido = None
        self.aplicar_skins()                        # (en el invitado los colores iban cambiados)
        self.mostrar_menu(aviso)

    def texto_stats_online(self):
        o = self.datos["online"]
        return (f"Online: {o['jugadas']} jugadas  ·  {o['ganadas']} ganadas  ·  {o['perdidas']} perdidas  ·  "
                f"{o['empates']} empates  ·  goles {o['gf']}-{o['gc']}")

    # --- antes de empezar: modo y reglas (anfitrión) y espera (invitado)
    def esperar_reglas(self):
        """(Invitado) A esperar a que el anfitrión elija. Le cuenta qué partidos de la historia tiene abiertos."""
        self.partido = None
        self.quiero_revancha = self.quiere_revancha = False
        self.aplicar_skins()
        self.enviar("progreso", abiertos=[i for i in range(len(RETOS)) if self.desbloqueado(i)])
        self.estado = "online_espera"
        self.hover = None
        self.dibujar_online_espera()

    def tecla_reglas_online(self, k):
        claves = opciones_online(self.modo_online)
        if k in ("return", "kp_enter"):
            self.empezar_online()
        elif k == "m":
            i = [c for c, _ in MODOS_ONLINE].index(self.modo_online)
            self.cambiar_modo_online(MODOS_ONLINE[(i + 1) % len(MODOS_ONLINE)][0])
        elif k in ("left", "right") and self.modo_online == "historia":
            self.elegir_reto(1 if k == "right" else -1)
        elif k.isdigit() and 1 <= int(k) <= len(claves):
            self.cambiar_regla_online(claves[int(k) - 1])

    def cambiar_regla_online(self, k):
        self.sel_online[k] = (self.sel_online[k] + 1) % len(OPC_ONLINE[k])
        self.dibujar_online_reglas()

    def cambiar_modo_online(self, modo):
        self.modo_online = modo
        if modo == "historia":
            self.mover_reto(0)
        self.hover = None
        self.dibujar_online_reglas()

    def retos_juntos(self):
        """Los partidos de dos que se pueden jugar juntos: los que tenga abiertos cualquiera de los dos."""
        return [i for i in RETOS_JUNTOS if self.desbloqueado(i) or i in self.abiertos_rival]

    def mover_reto(self, d):
        """Pasa al partido anterior (d = -1) o al siguiente (d = 1). Si el elegido no vale, coge el más
        avanzado que tengan los dos (o, si no hay, el más avanzado de uno de ellos)."""
        lista = self.retos_juntos()
        if not lista:
            self.reto_online = None
        elif self.reto_online not in lista:
            los_dos = [i for i in lista if self.desbloqueado(i) and i in self.abiertos_rival]
            self.reto_online = max(los_dos or lista)
        else:
            self.reto_online = lista[(lista.index(self.reto_online) + d) % len(lista)]

    def elegir_reto(self, d):
        self.mover_reto(d)
        self.dibujar_online_reglas()

    def texto_cuenta(self, i):
        """Para quién cuenta el partido i de la historia si se juega juntos."""
        yo, el, rival = self.desbloqueado(i), i in self.abiertos_rival, self.con.rival
        if yo and el:
            return "Si ganáis, las estrellas cuentan en la historia de los dos"
        if yo:
            return f"Cuenta solo para tu historia ({rival} aún no ha llegado a este partido)"
        return f"Cuenta solo para la historia de {rival} (tú aún no has llegado a este partido)"

    def dibujar_online_reglas(self):
        """(Anfitrión) El modo y las reglas de la partida online. El otro los recibe al empezar."""
        self.fondo_cesped()
        self.titulo("PARTIDA ONLINE", 42, 32)
        self.texto(CX, 78, f"Con {self.con.rival}  ·  Tú eliges el modo y las reglas", 13, TEXTO_SUAVE,
                   negrita=False)
        for i, (clave, nombre) in enumerate(MODOS_ONLINE):
            x0 = 165 + i * 215
            self.boton(x0, 98, x0 + 200, 140, nombre, lambda clave=clave: self.cambiar_modo_online(clave), 15,
                       activo=clave == self.modo_online)
        if self.modo_online == "historia":
            self.dibujar_reto_online()
            teclas = "◀ ▶: elegir partido"
        else:
            self.dibujar_opciones_online()
            teclas = f"1 a {len(opciones_online(self.modo_online))}: cambiar reglas"
        self.boton(250, 470, 470, 522, "¡A jugar!", self.empezar_online, 16)
        self.boton(490, 470, 710, 522, "Cancelar", self.dejar_online, 16)
        self.texto(CX, 552, f"Enter: jugar  ·  M: cambiar de modo  ·  {teclas}  ·  Esc: cancelar", 11,
                   TEXTO_SUAVE, negrita=False)
        self.texto(CX, 584, self.texto_stats_online(), 11, TEXTO_SUAVE, negrita=False)

    def dibujar_opciones_online(self):
        """(Anfitrión, 1 contra 1 y 2 contra 2) Los botones de las reglas, en dos columnas."""
        for i, k in enumerate(opciones_online(self.modo_online)):
            x0, y = 120 + (i % 2) * 370, 160 + (i // 2) * 54
            valor = OPC_ONLINE[k][self.sel_online[k]][0]
            self.boton(x0, y, x0 + 350, y + 44, f"{i + 1}   {NOMBRE_OPC[k]}:  ◀  {valor}  ▶",
                       lambda k=k: self.cambiar_regla_online(k), 14)
        lado = "la izquierda (atacas hacia la derecha)" if self.lado == 0 else "la derecha (atacas hacia la izquierda)"
        quien = "1 contra 1" if self.modo_online == "1v1" else \
            f"2 contra 2: tú y un bot contra {self.con.rival} y otro bot"
        self.texto(CX, 352, quien, 14, "white")
        self.texto(CX, 382, f"Tú juegas en {lado}", 12, "white", negrita=False)
        self.texto(CX, 408, "Sin pausa  ·  Esc dos veces: abandonar (pierdes)  ·  Si hay empate, gol de oro", 12,
                   "white", negrita=False)

    def dibujar_reto_online(self):
        """(Anfitrión, historia juntos) El partido de la historia que vais a jugar los dos."""
        c = self.canvas
        c.create_rectangle(120, 152, 840, 458, fill=PANEL, outline=ORO, width=3)
        if self.reto_online not in self.retos_juntos():
            self.mover_reto(0)
        if self.reto_online is None:
            self.texto(CX, 280, "Ninguno de los dos ha llegado aún a un partido de dos en la historia.", 14,
                       "white", sombra=False)
            self.texto(CX, 312, "(el primero es «Un compañero nuevo», el partido 3 del capítulo 1)", 12,
                       TEXTO_SUAVE, sombra=False, negrita=False)
            return
        r = RETOS[self.reto_online]
        self.boton(140, 164, 190, 206, "◀", lambda: self.elegir_reto(-1), 16)
        self.boton(770, 164, 820, 206, "▶", lambda: self.elegir_reto(1), 16)
        self.texto(CX, 172, f"CAPÍTULO {r['cap'] + 1}: {HISTORIA[r['cap']]['nombre'].upper()}  ·  "
                            f"PARTIDO {r['num']}", 11, ORO, sombra=False)
        self.texto(CX, 197, r["titulo"], 18, "white", sombra=False)
        self.mini_equipos(CX, 238, r, 16, letras=["TÚ", self.con.rival[:2].upper()])
        for k, linea in enumerate(texto_reglas(r, amigo=self.con.rival)):
            self.texto(CX, 278 + k * 24, linea, 12, "#e3cf9a" if linea.startswith("Ojo") else "white",
                       sombra=False, negrita=False)
        self.texto(CX, 406, "Los dos en el mismo equipo contra los bots  ·  En online no salen los diálogos", 11,
                   TEXTO_SUAVE, sombra=False, negrita=False)
        self.texto(CX, 434, self.texto_cuenta(self.reto_online), 12, ORO, sombra=False)

    def dibujar_online_espera(self):
        """(Invitado) Esperando a que el anfitrión elija el modo y las reglas."""
        c = self.canvas
        self.fondo_cesped()
        self.titulo("PARTIDA ONLINE", 80, 36)
        c.create_rectangle(190, 150, 770, 420, fill=PANEL, outline=ORO, width=4)
        self.ficha(330, 236, 34, 0, "TÚ")
        self.ficha(630, 236, 34, 1, self.con.rival[:2].upper())
        self.texto(CX, 236, "VS", 22, ORO)
        self.texto(330, 292, self.usuario[:16], 13, "white")
        self.texto(630, 292, self.con.rival[:16], 13, "white")
        self.texto(CX, 344, f"Conectado con {self.con.rival}", 15, "white")
        self.texto(CX, 380, f"Esperando a que {self.con.rival} elija el modo y las reglas...", 13, TEXTO_SUAVE,
                   negrita=False)
        self.boton(380, 446, 580, 494, "Salir", self.dejar_online, 15)
        self.texto(CX, 528, "Esc: salir", 11, TEXTO_SUAVE, negrita=False)
        self.texto(CX, 584, self.texto_stats_online(), 11, TEXTO_SUAVE, negrita=False)

    # --- empezar el partido (los dos)
    def empezar_online(self):
        """(Anfitrión) Manda el modo, las reglas y el lado al otro, y empieza."""
        if self.con is None or self.con.rol != "anfitrion":
            return
        if self.modo_online == "historia" and self.reto_online not in self.retos_juntos():
            return                                      # (no hay ningún partido de la historia para jugar)
        reto = self.reto_online if self.modo_online == "historia" else None
        self.enviar("inicio", reglas=dict(self.sel_online), lado=self.lado, modo=self.modo_online, reto=reto)
        self.iniciar_online(self.sel_online, self.lado, self.modo_online, reto)

    def recibir_inicio(self, m):
        """(Invitado) El anfitrión ha elegido: se prepara el mismo partido."""
        modo = m.get("modo") if m.get("modo") in [c for c, _ in MODOS_ONLINE] else "1v1"
        lado = m.get("lado") if m.get("lado") in (0, 1) else 0
        reto = m.get("reto")
        if modo == "historia" and (type(reto) is not int or reto not in RETOS_JUNTOS):
            return self.dejar_online("La partida que ha elegido tu amigo no es válida.")
        self.iniciar_online(limpiar_sel(m.get("reglas")), lado, modo, reto if modo == "historia" else None)

    def iniciar_online(self, sel, lado, modo="1v1", reto=None):
        """Prepara el partido online. lado = el equipo del anfitrión (0 = izquierda, 1 = derecha).
        El anfitrión maneja la ficha j1 y el invitado la j2; las demás, los bots. En la historia juntos
        los dos van en el equipo de la izquierda, como en la historia normal."""
        anfitrion = self.con.rol == "anfitrion"
        self.sel_online, self.lado, self.modo_online, self.reto_online = dict(sel), lado, modo, reto
        self.mi_control = "j1" if anfitrion else "j2"
        self.otro_nombre = self.con.rival
        if modo == "historia":
            self.mi_eq = 0
            cfg = self.cfg_historia(reto, ["j1", "j2"])
        else:
            self.mi_eq = lado if anfitrion else 1 - lado
            cfg = self.cfg_contra(lado, anfitrion)
        self.modo = "online"
        self.quiero_revancha = self.quiere_revancha = self.resultado_online = False
        self.teclas_rival, self.env_teclas, self.t_env = [0] * 5, None, 0.0
        self.ev_pend, self.n_paso, self.objetivos, self.desde_foto, self.esc_t = [], 0, None, 0, 0.0
        self.aplicar_skins()
        mio, suyo = self.colores                    # mi equipo, con mi color, esté donde esté
        self.colores = [mio, suyo] if self.mi_eq == 0 else [suyo, mio]
        self.iniciar_partido(cfg)

    def cfg_contra(self, lado, anfitrion):
        """El partido online de uno contra otro: 1 contra 1, o 2 contra 2 con un bot cada uno."""
        anf, inv = (self.usuario, self.con.rival) if anfitrion else (self.con.rival, self.usuario)
        dos = self.modo_online == "2v2"
        equipos, nombres = [[], []], ["", ""]
        equipos[lado], equipos[1 - lado] = ["j1"] + ["bot"] * dos, ["j2"] + ["bot"] * dos
        nombres[lado], nombres[1 - lado] = (f"{anf[:10]} + bot", f"{inv[:10]} + bot") if dos else (anf[:14], inv[:14])
        return dict(reglas_online(self.sel_online), equipos=tuple(equipos), nombres=nombres)

    def juntos(self):
        """¿Se está jugando la historia juntos (los dos en el mismo equipo)?"""
        return self.modo == "online" and self.modo_online == "historia"

    def texto_partida_online(self):
        if self.juntos():
            return f"Historia juntos: {RETOS[self.reto_online]['titulo']}"
        return texto_reglas_online(self.sel_online, self.modo_online)

    # --- cada paso
    def red_online(self):
        """Lee lo que ha llegado del otro y lo aplica (sin esperar nunca)."""
        try:
            mensajes = self.con.recibir()
        except Exception:
            mensajes = [{"t": "_desconectado", "motivo": ""}]
        for m in mensajes:
            if self.con is None:
                break                               # (un mensaje anterior ha cerrado la conexión)
            if isinstance(m, dict):
                self.mensaje_online(m)

    def mensaje_online(self, m):
        t, anfitrion = m.get("t"), self.con.rol == "anfitrion"
        if t == "_desconectado":
            self.rival_se_va(abandono=False)
        elif t == "abandono":
            self.rival_se_va(abandono=True)
        elif t == "inicio" and not anfitrion:
            self.recibir_inicio(m)
        elif t == "progreso" and anfitrion:
            self.abiertos_rival = limpiar_abiertos(m.get("abiertos"))
            if self.estado == "online_reglas":
                self.dibujar_online_reglas()
        elif t == "reglas" and not anfitrion and self.estado in ("fin", "online_espera"):
            self.esperar_reglas()
        elif t == "teclas" and anfitrion:
            d = m.get("d")
            if isinstance(d, list) and len(d) == 5:
                self.teclas_rival = [1 if v else 0 for v in d]
        elif t == "foto" and not anfitrion and self.estado == "partido":
            self.aplicar_foto(m)
        elif t == "fin" and not anfitrion and self.estado == "partido":
            g = m.get("g") if m.get("g") in (0, 1) else None
            mm = m.get("m")
            if isinstance(mm, list) and len(mm) == 2 and all(type(v) is int for v in mm):
                self.partido.marcador = mm
            self.terminar_online(g, self.partido.marcador)
        elif t == "revancha":
            self.quiere_revancha = True
            self.revancha_cambia()

    def paso_anfitrion(self):
        """(Anfitrión) Simula el partido de verdad y manda fotos al invitado."""
        p = self.partido
        self.leer_teclas()
        p.paso()
        self.ev_pend += [evento_red(e) for e in p.eventos if e[0] != "fin"]
        self.n_paso += 1
        if self.n_paso % max(1, FPS // FOTOS_SEG) == 0 or p.estado == "fin":
            f = p.a_foto()
            f["ev"], self.ev_pend = self.ev_pend, []
            self.enviar("foto", **f)
        self.dibujar_partido()
        self.procesar_eventos()                 # (el fin llama a terminar_partido)

    def paso_invitado(self):
        """(Invitado) No simula: manda sus teclas y dibuja la última foto, suavizada."""
        d = self.teclas_de([MAPA_J1, MAPA_J2])
        ahora = time.monotonic()
        if d != self.env_teclas or ahora - self.t_env > REENVIO_TECLAS:
            self.enviar("teclas", d=d)
            self.env_teclas, self.t_env = d, ahora
        self.suavizar()
        self.dibujar_partido()

    def aplicar_foto(self, m):
        """(Invitado) Copia el estado que manda el anfitrión y saca sus efectos (chuts, goles...)."""
        try:
            self.objetivos = self.partido.de_foto(m)
        except (KeyError, TypeError, ValueError, IndexError):
            return                              # una foto rara no se usa
        self.desde_foto = 0
        eventos = m.get("ev")
        for ev in eventos if isinstance(eventos, list) else []:
            if isinstance(ev, list) and ev and isinstance(ev[0], str):
                try:
                    self.efecto_evento(tuple(ev))
                except (TypeError, ValueError, IndexError):
                    pass

    def suavizar(self):
        """(Invitado) Entre foto y foto, avanza cada cosa con su velocidad y la acerca a la foto."""
        if not self.objetivos:
            return
        self.desde_foto = min(self.desde_foto + 1, 6)
        p = self.partido
        for c, (x, y, vx, vy) in zip([p.bola] + p.jugadores, self.objetivos):
            tx = limitar(x + vx * self.desde_foto, X0 - PROF_RED + c.r, X1 + PROF_RED - c.r)
            ty = limitar(y + vy * self.desde_foto, Y0 + c.r, Y1 - c.r)
            if abs(tx - c.x) + abs(ty - c.y) > 80:      # un salto grande (saque, árbitro): de golpe
                c.x, c.y = tx, ty
            else:
                c.x += (tx - c.x) * 0.5
                c.y += (ty - c.y) * 0.5

    # --- Esc, abandono y desconexión
    def esc_online(self):
        """Esc una vez avisa; dos veces seguidas (en 4 s) abandona el partido."""
        ahora = time.monotonic()
        if ahora - self.esc_t < ESC_ABANDONO:
            self.abandonar()
        else:
            self.esc_t = ahora

    def contar_abandono(self):
        """Abandonar cuenta como derrota en 1 contra 1 y 2 contra 2. En la historia juntos no cuenta nada."""
        if not self.juntos():
            self.contar_online(1 - self.mi_eq, self.partido.marcador)

    def abandonar(self):
        """Dejar el partido a medias: se avisa al otro."""
        self.enviar("abandono")
        if not self.resultado_online:
            self.resultado_online = True
            self.contar_abandono()
        aviso = ("Has abandonado el partido: no cuenta para la historia." if self.juntos() else
                 "Has abandonado el partido online: cuenta como derrota.")
        self.dejar_online(aviso)

    def rival_se_va(self, abandono):
        """El otro ha abandonado o se ha cortado la conexión. En la historia juntos no se guarda nada."""
        juntos = self.juntos() and self.estado in ("partido", "fin")
        quien = "Tu compañero" if juntos else "Tu rival"
        texto = f"{quien} ha abandonado el partido." if abandono else f"{quien} se ha desconectado."
        self.rival_fuera = True
        self.cerrar_red()
        if self.estado == "partido" and juntos:
            self.terminar_online(None, self.partido.marcador, texto + " No cuenta para la historia.")
        elif self.estado == "partido":
            self.terminar_online(self.mi_eq, self.partido.marcador, texto + " ¡Ganas tú!")
        elif self.estado == "fin":
            self.ops_online()
            self.dibujar_fin()
        else:
            self.dejar_online(texto)

    # --- fin y revancha
    def terminar_online(self, ganador, m, motivo=""):
        """Pantalla final online (igual en los dos). 1 contra 1 y 2 contra 2 tienen sus estadísticas; en la
        historia juntos cada uno apunta las estrellas en su propia historia."""
        if self.resultado_online:
            return
        self.resultado_online = True
        p = self.partido
        p.estado = "fin"
        self.fin_base = [(f"{p.nombres[0]}  {m[0]} - {m[1]}  {p.nombres[1]}", "white")]
        if self.juntos():
            self.fin_juntos(ganador, m, motivo)
        else:
            self.contar_online(ganador, m)
            self.fin_titulo = "¡Empate!" if ganador is None else ("¡Has ganado!" if ganador == self.mi_eq else
                                                                   "Has perdido")
            if motivo:
                self.fin_base.append((motivo, ORO))
        self.ops_online()
        self.mostrar_fin()

    def fin_juntos(self, ganador, m, motivo):
        """(Historia juntos) Si alguien se ha ido, no se guarda nada. Si no, las estrellas van a MI historia,
        pero solo si ya había llegado a ese partido (así nadie se salta partidos)."""
        if motivo:
            self.fin_titulo = "Partido terminado"
            self.fin_base.append((motivo, ORO))
            return
        i = self.reto_online
        self.fin_titulo = titulo_historia(ganador)
        if not self.desbloqueado(i):
            self.fin_base.append(("Para ti no cuenta: aún no has llegado a este partido en tu historia.",
                                  TEXTO_SUAVE))
            return
        antes = self.libres()
        self.fin_base += self.apuntar_historia(i, ganador, m)
        self.fin_base += self.aviso_skins(antes)
        self.guardar()

    def contar_online(self, ganador, m):
        d, mi = self.datos["online"], self.mi_eq
        d["jugadas"] += 1
        d["gf"] += m[mi]
        d["gc"] += m[1 - mi]
        if ganador is None:
            d["empates"] += 1
        else:
            d["ganadas" if ganador == mi else "perdidas"] += 1
        self.guardar()

    def ops_online(self):
        """Los textos y botones de la pantalla final online, según cómo va la revancha."""
        juntos = self.juntos()
        otra = "repetir el partido" if juntos else "la revancha"
        lineas = list(self.fin_base)
        if self.rival_fuera:
            quien = "Tu compañero" if juntos else "Tu rival"
            lineas.append((f"{quien} ya no está: no se puede jugar {otra}.", TEXTO_SUAVE))
            ops = [("Volver al menú", self.dejar_online)]
        else:
            rival = self.con.rival
            if self.quiero_revancha and self.quiere_revancha:
                lineas.append(("¡Otra vez! Preparando el partido...", ORO))
            elif self.quiero_revancha:
                lineas.append((f"Esperando a que {rival} acepte...", TEXTO_SUAVE))
            elif self.quiere_revancha:
                lineas.append((f"{rival} quiere {otra}" + ("" if juntos else " (cambiando de lado)"), ORO))
            if juntos:
                primero = "Aceptar" if self.quiere_revancha else "Repetir"
            else:
                primero = "Aceptar revancha" if self.quiere_revancha else "Revancha"
            ops = [(primero, self.pedir_revancha)]
            if self.con.rol == "anfitrion":
                ops.append(("Cambiar modo", self.volver_a_reglas))
            ops.append(("Volver al menú", self.dejar_online))
        self.fin_lineas, self.fin_ops = lineas, ops

    def pedir_revancha(self):
        if self.rival_fuera or self.quiero_revancha or self.con is None:
            return
        self.quiero_revancha = True
        self.enviar("revancha")
        self.revancha_cambia()

    def revancha_cambia(self):
        """Uno ha pedido revancha: si los dos quieren, el anfitrión empieza otra (con los lados cambiados,
        salvo en la historia juntos, que se repite igual)."""
        if self.estado != "fin" or self.modo != "online":
            return
        if self.quiero_revancha and self.quiere_revancha and self.con is not None and self.con.rol == "anfitrion":
            if not self.juntos():
                self.lado = 1 - self.lado
            return self.empezar_online()
        self.ops_online()
        self.dibujar_fin()

    def volver_a_reglas(self):
        """(Anfitrión) Después de un partido, elegir otro modo o reglas sin desconectarse."""
        if self.con is None or self.rival_fuera or self.estado != "fin":
            return
        self.enviar("reglas")
        self.partido = None
        self.quiero_revancha = self.quiere_revancha = False
        self.aplicar_skins()
        self.estado = "online_reglas"
        self.hover = None
        self.dibujar_online_reglas()

    # ---------------------------------------------------------- partida rápida
    def mostrar_rapida(self):
        self.estado = "rapida"
        self.hover = None
        self.dibujar_rapida()

    def cambiar_opcion(self, clave, n):
        self.datos[clave] = (self.datos[clave] + 1) % n
        self.guardar()
        self.dibujar_rapida()

    def texto_stats(self, clave):
        e = self.datos["rapida"][clave]
        if clave == "1v1_humano":
            return f"J1 {e['ganadas']}  ·  J2 {e['perdidas']}  ·  empates {e['empates']}"
        return f"Ganadas {e['ganadas']}  ·  perdidas {e['perdidas']}  ·  empates {e['empates']}"

    def dibujar_rapida(self):
        self.fondo_cesped()
        self.titulo("PARTIDA RÁPIDA", 62, 38)
        self.texto(CX, 106, "Elige cómo quieres jugar", 14, TEXTO_SUAVE, negrita=False)
        for i, modo in enumerate(MODOS):
            x0, y0 = 90 + (i % 2) * 400, 140 + (i // 2) * 150
            self.tarjeta_modo(i, modo, x0, y0, x0 + 380, y0 + 135)
        self.boton(150, 450, 470, 494, f"Nivel del bot:  ◀  {NIVELES[self.datos['nivel']]}  ▶",
                   lambda: self.cambiar_opcion("nivel", len(NIVELES)), 14)
        self.boton(490, 450, 810, 494, f"Duración:  ◀  {NOMBRE_TIEMPO[self.datos['duracion']]}  ▶",
                   lambda: self.cambiar_opcion("duracion", len(TIEMPOS)), 14)
        self.boton(380, 520, 580, 564, "Volver", self.mostrar_menu, 14)
        self.texto(CX, 596, "Teclas 1 a 4 para jugar  ·  Si hay empate: gol de oro  ·  Esc: volver", 11,
                   TEXTO_SUAVE, negrita=False)

    def tarjeta_modo(self, i, modo, x0, y0, x1, y1):
        c = self.canvas
        encima = self.zona(x0, y0, x1, y1, lambda: self.empezar_rapida(modo["clave"]))
        c.create_rectangle(x0, y0, x1, y1, fill=BOTON_ON if encima else BOTON,
                           outline=ORO if encima else BORDE_BOTON, width=3)
        self.texto(x0 + 18, y0 + 24, modo["titulo"], 18, "white", "w")
        self.texto(x0 + 18, y0 + 50, modo["sub"], 11, TEXTO_SUAVE, "w", False, negrita=False)
        self.texto(x1 - 16, y0 + 22, str(i + 1), 16, ORO, "e")
        y = y0 + 85
        for eq, iconos in enumerate(modo["iconos"]):
            for k, txt in enumerate(iconos):
                x = (x0 + 70 + k * 40) if eq == 0 else (x1 - 70 - (len(iconos) - 1 - k) * 40)
                self.ficha(x, y, 15, eq, txt)
        self.texto((x0 + x1) / 2, y, "VS", 14, ORO)
        self.texto((x0 + x1) / 2, y1 - 14, self.texto_stats(modo["clave"]), 10, TEXTO_SUAVE,
                   sombra=False, negrita=False)

    # ---------------------------------------------------------- modo historia: capítulos
    def desbloqueado(self, i):
        h = self.datos["historia"]
        return i <= h["abiertos"] or h["estrellas"][i - 1] > 0

    def cap_abierto(self, ci):
        return self.desbloqueado(HISTORIA[ci]["partidos"][0]["gi"])

    def cap_ganado(self, ci):
        return self.datos["historia"]["estrellas"][HISTORIA[ci]["partidos"][-1]["gi"]] > 0

    def mostrar_mapa(self, cap=None):
        """La pantalla de la historia. Sin cap, abre el capítulo por el que vas."""
        self.estado = "mapa"
        self.partido = None
        self.hover = None
        if cap is None:
            ultimo = max(i for i in range(len(RETOS)) if self.desbloqueado(i))
            cap = RETOS[ultimo]["cap"]
        self.cap = cap
        self.dibujar_mapa()

    def cambiar_cap(self, d):
        ci = self.cap
        for _ in range(len(HISTORIA)):
            ci = (ci + d) % len(HISTORIA)
            if self.cap_abierto(ci):
                break
        self.elegir_cap(ci)

    def elegir_cap(self, ci):
        if self.cap_abierto(ci):
            self.cap = ci
            self.hover = None
            self.dibujar_mapa()

    def tecla_mapa(self, k):
        partidos = HISTORIA[self.cap]["partidos"]
        if k in ("left", "a"):
            self.cambiar_cap(-1)
        elif k in ("right", "d"):
            self.cambiar_cap(1)
        elif k.isdigit() and 1 <= int(k) <= len(partidos) and self.desbloqueado(partidos[int(k) - 1]["gi"]):
            self.empezar_episodio(partidos[int(k) - 1]["gi"])

    def dibujar_mapa(self):
        c = self.canvas
        cap = HISTORIA[self.cap]
        self.fondo_cesped()
        self.titulo("MODO HISTORIA", 44, 32)
        self.texto(CX, 80, f"De novato a campeón del mundo  ·  {self.total_estrellas()} de {3 * len(RETOS)} ★",
                   13, TEXTO_SUAVE, negrita=False)
        self.boton(170, 104, 230, 146, "◀", lambda: self.cambiar_cap(-1), 18)
        self.boton(730, 104, 790, 146, "▶", lambda: self.cambiar_cap(1), 18)
        c.create_rectangle(240, 104, 720, 146, fill=PANEL, outline=ORO, width=3)
        self.texto(CX, 125, f"CAPÍTULO {self.cap + 1}:  {cap['nombre'].upper()}", 17, "white", sombra=False)
        self.texto(CX, 164, f"{cap['lema']}   ·   Equipo: {cap['equipo']}", 12, TEXTO_SUAVE, sombra=False,
                   negrita=False)
        for k, r in enumerate(cap["partidos"]):
            x0 = 76 + k * 206
            self.tarjeta_partido(r, x0, 184, x0 + 190, 384)
        self.vitrina(400, 520)
        self.boton(380, 540, 580, 580, "Volver", self.mostrar_menu, 14)
        self.texto(CX, 606, "◀ ▶: cambiar de capítulo  ·  1 a 4: jugar  ·  Esc: volver", 11, TEXTO_SUAVE,
                   sombra=False, negrita=False)

    def tarjeta_partido(self, r, x0, y0, x1, y1):
        """Un partido del capítulo: título, rival, cuántos contra cuántos, sorpresas y estrellas."""
        c = self.canvas
        libre = self.desbloqueado(r["gi"])
        est = self.datos["historia"]["estrellas"][r["gi"]]
        accion = (lambda: self.empezar_episodio(r["gi"])) if libre else (lambda: None)
        encima = self.zona(x0, y0, x1, y1, accion) and libre
        final = r["num"] == len(HISTORIA[r["cap"]]["partidos"])
        fondo = "#26362d" if not libre else (BOTON_ON if encima else BOTON)
        borde = ORO if (encima or (libre and final)) else (BORDE_BOTON if libre else "#4a5a50")
        c.create_rectangle(x0, y0, x1, y1, fill=fondo, outline=borde, width=3)
        gris, xm = "#6f7f75", (x0 + x1) / 2
        c.create_text(xm, y0 + 18, text=f"{r['num']}  ·  " + ("FINAL" if final else "PARTIDO"),
                      fill=ORO if libre else gris, font=(FUENTE, 10, "bold"))
        c.create_text(xm, y0 + 48, text=r["titulo"], width=170, justify="center",
                      fill="white" if libre else gris, font=(FUENTE, 13, "bold"))
        if not libre:
            self.candado(xm, y0 + 120)
            c.create_text(xm, y0 + 172, text="gana el anterior", fill=gris, font=(FUENTE, 10))
            return
        c.create_text(xm, y0 + 84, text="contra " + r["rival"], width=176, justify="center",
                      fill=TEXTO_SUAVE, font=(FUENTE, 10))
        self.mini_equipos(xm, y0 + 112, r, 9)
        extras = rarezas(r)
        c.create_text(xm, y0 + 138, text=" · ".join(extras) if extras else puntos_dif(r["dif"]),
                      width=176, justify="center", fill="#e3cf9a", font=(FUENTE, 9, "bold"))
        c.create_text(xm, y0 + 172, text=estrellas_texto(est), fill=ORO if est else gris, font=(FUENTE, 17))

    def mini_equipos(self, xm, y, r, radio, companero="bot", letras=None):
        """Las fichas de los dos equipos de un partido (rojo = el tuyo) con un VS en medio."""
        paso = radio * 2 + 4
        if letras is None:
            letras = ["TÚ", "J2" if companero == "humano" else "B"] if radio >= 14 else []
            if letras and companero == "humano" and r["aliados"] >= 2:
                letras[0] = "J1"
        for k in range(r["aliados"]):
            self.ficha(xm - 22 - radio - k * paso, y, radio, 0, letras[k] if k < len(letras) else "")
        for k in range(r["rivales"]):
            self.ficha(xm + 22 + radio + k * paso, y, radio, 1)
        self.canvas.create_text(xm, y, text="VS", fill=ORO, font=(FUENTE, max(8, radio), "bold"))

    def candado(self, x, y):
        c = self.canvas
        c.create_arc(x - 10, y - 24, x + 10, y - 4, start=0, extent=180, style="arc", outline="#9aa79f", width=4)
        for lado in (-10, 10):
            c.create_line(x + lado, y - 14, x + lado, y - 5, fill="#9aa79f", width=4)
        c.create_rectangle(x - 15, y - 6, x + 15, y + 16, fill="#6f7f75", outline="#3b4a40", width=2)
        c.create_oval(x - 3, y + 1, x + 3, y + 7, fill="#26362d", outline="")

    def vitrina(self, y0, y1):
        """Los trofeos de los 6 capítulos: dorado si lo has ganado. Clic para ir a ese capítulo."""
        c = self.canvas
        ancho = 140
        x_ini = CX - ancho * len(HISTORIA) / 2
        for ci, cap in enumerate(HISTORIA):
            x0 = x_ini + ci * ancho
            xm = x0 + ancho / 2
            abierto, ganado = self.cap_abierto(ci), self.cap_ganado(ci)
            encima = self.zona(x0 + 6, y0, x0 + ancho - 6, y1, lambda ci=ci: self.elegir_cap(ci)) and abierto
            if ci == self.cap or encima:
                c.create_rectangle(x0 + 6, y0, x0 + ancho - 6, y1, fill=PANEL,
                                   outline=ORO if ci == self.cap else BORDE_BOTON, width=2)
            color = ORO if ganado else ("#b9c4b4" if abierto else "#3b4a40")
            self.trofeo(xm, y0 + 44, color)
            c.create_text(xm, y0 + 84, text=cap["trofeo"], width=ancho - 14, justify="center",
                          fill="white" if abierto else "#a9b5ad", font=(FUENTE, 9, "bold"))
            c.create_text(xm, y0 + 104, text="¡ganada!" if ganado else ("en juego" if abierto else "bloqueada"),
                          fill=ORO if ganado else "#9fb8a8", font=(FUENTE, 8))

    def trofeo(self, x, y, color, s=1.0):
        """Una copa con dos asas, centrada en (x, y). s = tamaño."""
        c = self.canvas
        borde = "#5a4a10" if color == ORO else "#26362d"
        c.create_arc(x - 27 * s, y - 22 * s, x - 7 * s, y - 2 * s, start=90, extent=180, style="arc",
                     outline=color, width=max(2, int(4 * s)))
        c.create_arc(x + 7 * s, y - 22 * s, x + 27 * s, y - 2 * s, start=270, extent=180, style="arc",
                     outline=color, width=max(2, int(4 * s)))
        c.create_polygon(x - 18 * s, y - 26 * s, x + 18 * s, y - 26 * s, x + 12 * s, y - 4 * s, x + 4 * s, y + 3 * s,
                         x - 4 * s, y + 3 * s, x - 12 * s, y - 4 * s, fill=color, outline=borde, width=2)
        c.create_rectangle(x - 3 * s, y + 3 * s, x + 3 * s, y + 14 * s, fill=color, outline=borde)
        c.create_rectangle(x - 13 * s, y + 14 * s, x + 13 * s, y + 21 * s, fill=color, outline=borde, width=2)

    # ---------------------------------------------------------- modo historia: diálogos
    def empezar_episodio(self, i):
        """Primero el diálogo de antes del partido; luego, la ficha del partido."""
        self.nreto = i
        self.abrir_dialogo(RETOS[i]["antes"], lambda: self.mostrar_intro(i))

    def abrir_dialogo(self, lineas, al_final):
        self.dialogo = {"lineas": lineas, "i": 0, "fin": al_final, "t": time.monotonic()}
        self.estado = "dialogo"
        self.hover = None
        self.dibujar_dialogo()

    def avanzar_dialogo(self):
        d = self.dialogo
        if time.monotonic() - d["t"] < 0.35:        # así no se salta una frase sin leerla
            return
        d["i"] += 1
        d["t"] = time.monotonic()
        if d["i"] >= len(d["lineas"]):
            self.fin_dialogo()
        else:
            self.dibujar_dialogo()

    def fin_dialogo(self):
        fin = self.dialogo["fin"]
        self.dialogo = None
        fin()

    def quien_habla(self, q, r):
        """(nombre, colores de la ficha, letras) de quien dice una frase."""
        nombre, colores, letras = HABLA[q]
        if type(colores) is int:
            colores = self.colores[colores]             # el color de tu equipo o el del rival
        if q == "t":
            nombre = self.usuario
        elif q == "r":
            nombre = r["capitan"]
            letras = "".join(p[0] for p in r["capitan"].split()[:2]).upper()
        return nombre, colores, letras

    def dibujar_dialogo(self):
        c = self.canvas
        d = self.dialogo
        r = RETOS[self.nreto]
        cap = HISTORIA[r["cap"]]
        quien, frase = d["lineas"][d["i"]]
        self.fondo_cesped()
        self.texto(CX, 40, f"CAPÍTULO {r['cap'] + 1}: {cap['nombre'].upper()}", 13, ORO)
        self.texto(CX, 72, f"{r['num']}. {r['titulo']}", 24, "white")
        # los que salen: tú (y Bruno o el míster si hablan) a la izquierda, el capitán rival a la derecha
        presentes = {q for q, _ in d["lineas"]}
        sitios = [("t", 330)]
        if "b" in presentes or r["aliados"] == 2:
            sitios.append(("b", 210))
        if "m" in presentes:
            sitios.append(("m", 90))
        sitios.append(("r", 690))
        for k in range(1, r["rivales"]):                       # sus compañeros, detrás
            self.ficha(690 + 60 + k * 42, 300 - k * 30, 24, 1)
        for q, x in sitios:
            nombre, colores, letras = self.quien_habla(q, r)
            habla = q == quien
            radio = 54 if habla else 40
            if habla:
                c.create_oval(x - radio - 8, 300 - radio - 8, x + radio + 8, 300 + radio + 8, outline=ORO, width=4)
            self.ficha(x, 300, radio, 0, letras, colores=colores)
            self.texto(x, 300 + radio + 22, nombre, 12, "white" if habla else TEXTO_SUAVE)
        # el bocadillo
        c.create_rectangle(40, 448, 920, 578, fill=PANEL, outline=ORO, width=3)
        if quien == "n":
            c.create_text(CX, 513, text=frase, width=820, justify="center", fill="#e4f2dc",
                          font=(FUENTE, 15, "italic"))
        else:
            x = dict(sitios)[quien]
            c.create_polygon(x - 14, 449, x + 14, 449, x, 424, fill=ORO, outline="")
            nombre, colores, _ = self.quien_habla(quien, r)
            self.texto(64, 474, nombre, 14, ORO, "w", sombra=False)
            c.create_text(64, 498, text=frase, width=830, anchor="nw", fill="white", font=(FUENTE, 16))
        self.texto(CX, 604, f"{d['i'] + 1} de {len(d['lineas'])}   ·   Enter, Espacio o clic: seguir   ·   "
                            f"Esc: saltar", 11, TEXTO_SUAVE, sombra=False, negrita=False)

    # ---------------------------------------------------------- modo historia: ficha del partido
    def mostrar_intro(self, i):
        self.estado = "intro"
        self.nreto = i
        self.hover = None
        self.dibujar_intro()

    def dibujar_intro(self):
        c = self.canvas
        r = RETOS[self.nreto]
        cap = HISTORIA[r["cap"]]
        self.fondo_cesped()
        c.create_rectangle(100, 50, 860, 590, fill=PANEL, outline=ORO, width=4)
        self.texto(CX, 84, f"CAPÍTULO {r['cap'] + 1}: {cap['nombre'].upper()}   ·   PARTIDO {r['num']} DE "
                           f"{len(cap['partidos'])}", 13, ORO)
        self.texto(CX, 126, r["titulo"], 30, "white")
        self.texto(CX, 168, f"{cap['equipo']}  contra  {r['rival']}", 15, TEXTO_SUAVE)
        companero = self.companero()
        self.mini_equipos(CX, 226, r, 22, companero)
        reglas = texto_reglas(r, companero)
        for k, linea in enumerate(reglas):
            resalta = k == len(reglas) - 1 or linea.startswith("Ojo")
            self.texto(CX, 286 + k * 28, linea, 13, "#e3cf9a" if resalta else "white", sombra=False,
                       negrita=resalta)
        ayuda = "Enter: jugar  ·  Esc: volver"
        if r["aliados"] >= 2:
            self.boton(250, 432, 710, 474, f"Compañero:  ◀  {COMPANEROS[companero]}  ▶", self.cambiar_companero, 14)
            ayuda = "Enter: jugar  ·  C: cambiar de compañero  ·  Esc: volver"
            if companero == "humano":
                ayuda = "J1: W A S D + Espacio  ·  J2: flechas + Enter  ·  " + ayuda
        self.boton(250, 494, 470, 546, "¡A jugar!", lambda: self.empezar_historia(self.nreto), 16)
        self.boton(490, 494, 710, 546, "Volver", lambda: self.mostrar_mapa(r["cap"]), 16)
        self.texto(CX, 570, ayuda, 11, TEXTO_SUAVE, sombra=False, negrita=False)

    def companero(self):
        return self.datos["historia"]["companero"]

    def cambiar_companero(self):
        self.datos["historia"]["companero"] = "humano" if self.companero() == "bot" else "bot"
        self.guardar()
        self.dibujar_intro()

    # ---------------------------------------------------------- empezar un partido
    def empezar_rapida(self, clave):
        modo = next(m for m in MODOS if m["clave"] == clave)
        self.modo, self.clave = "rapida", clave
        nivel = self.datos["nivel"]
        nombres = [t.format(u=self.usuario[:12], n=NIVELES[nivel]) for t in modo["nombres"]]
        self.iniciar_partido({"equipos": modo["equipos"], "nombres": nombres, "dif": NIVEL_DIF[nivel],
                              "goles": None, "tiempo": TIEMPOS[self.datos["duracion"]]})

    def empezar_historia(self, i):
        r = RETOS[i]
        self.modo, self.nreto = "historia", i
        mios = ["j1"] + ["bot"] * (r["aliados"] - 1)
        if r["aliados"] >= 2 and self.companero() == "humano":
            mios[1] = "j2"                                  # el compañero es otra persona
        self.iniciar_partido(self.cfg_historia(i, mios))

    def cfg_historia(self, i, mios):
        """La configuración del partido i de la historia. mios = quién lleva cada ficha de tu equipo."""
        r = RETOS[i]
        return {"equipos": (mios, ["bot"] * r["rivales"]), "nombres": [HISTORIA[r["cap"]]["equipo"], r["rival"]],
                "dif": r["dif"], "dif_aliado": r["dif"] * BRUNO, "goles": r["goles"], "tiempo": r["tiempo"],
                "porterias": r.get("porterias", (1.0, 1.0)), "hielo": r.get("hielo", False),
                "bola": r.get("bola", R_BOLA)}

    def iniciar_partido(self, cfg):
        self.partido = Partido(cfg)
        self.dos_humanos = any(j.control == "j2" for j in self.partido.jugadores)
        self.hover = None
        self.botones = []
        self.cache = {}
        self.confeti = []
        self.efectos = []
        self.giro = 0.0
        self.t_anim = 0             # pasos dibujados (para las animaciones)
        self.aviso_atasco = 0       # pasos que queda el aviso del árbitro
        self.dibujar_campo()
        self.crear_items()
        self.estado = "partido"
        self.dibujar_partido()

    def reiniciar_partido(self):
        if self.modo == "historia":
            self.empezar_historia(self.nreto)
        else:
            self.empezar_rapida(self.clave)

    def salir_del_partido(self):
        if self.modo == "online":
            self.dejar_online()
        elif self.modo == "historia":
            self.mostrar_mapa(RETOS[self.nreto]["cap"])
        else:
            self.mostrar_rapida()

    # ---------------------------------------------------------- dibujo del campo (una sola vez)
    def dibujar_campo(self):
        c, p = self.canvas, self.partido
        c.delete("all")
        sk = self.campo
        c.create_rectangle(0, 0, ANCHO, ALTO, fill=sk["fuera"], outline="")
        n = 10
        w = (X1 - X0) / n
        for i in range(n):
            c.create_rectangle(X0 + i * w, Y0, X0 + (i + 1) * w, Y1,
                               fill=sk["raya_a"] if i % 2 == 0 else sk["raya_b"], outline="")
        k = CHAFLAN
        for ex, ey, sx, sy in ((X0, Y0, 1, 1), (X1, Y0, -1, 1), (X0, Y1, 1, -1), (X1, Y1, -1, -1)):
            c.create_polygon(ex, ey, ex + sx * k, ey, ex, ey + sy * k, fill=sk["fuera"], outline="")   # esquinas cortadas
        self.dibujar_red(X0 - PROF_RED, X0, p.altos[0] / 2)
        self.dibujar_red(X1, X1 + PROF_RED, p.altos[1] / 2)
        c.create_polygon(X0 + k, Y0, X1 - k, Y0, X1, Y0 + k, X1, Y1 - k, X1 - k, Y1, X0 + k, Y1, X0, Y1 - k,
                         X0, Y0 + k, fill="", outline=sk["linea"], width=3)
        c.create_line(CX, Y0, CX, Y1, fill=sk["linea"], width=3)
        c.create_oval(CX - R_CENTRO, CY - R_CENTRO, CX + R_CENTRO, CY + R_CENTRO, outline=sk["linea"], width=3)
        c.create_oval(CX - 4, CY - 4, CX + 4, CY + 4, fill=sk["linea"], outline="")
        for px, py in p.postes:
            c.create_oval(px - R_POSTE, py - R_POSTE, px + R_POSTE, py + R_POSTE, fill=sk["poste"],
                          outline="#0b1360", width=2)
        self.dibujar_marcador()
        ayuda = ("Jugador 1: W A S D + Espacio   ·   Jugador 2: flechas + Enter   ·   Esc: pausa"
                 if self.dos_humanos else "Muévete: W A S D o flechas   ·   Chuta: Espacio o Enter   ·   Esc: pausa")
        if self.modo == "online":
            ayuda = f"Online  ·  {self.texto_partida_online()}  ·  Esc dos veces: abandonar"
        self.texto(CX, 592, ayuda, 12 if len(ayuda) < 105 else 10, "white", negrita=False)

    def dibujar_red(self, xa, xb, mitad):
        c = self.canvas
        sk = self.campo
        c.create_rectangle(xa, CY - mitad, xb, CY + mitad, fill=sk["red"], outline=sk["red_borde"], width=3)
        x = xa + 10
        while x < xb:
            c.create_line(x, CY - mitad, x, CY + mitad, fill=sk["red_hilo"])
            x += 10
        y = CY - mitad + 10
        while y < CY + mitad:
            c.create_line(xa, y, xb, y, fill=sk["red_hilo"])
            y += 10

    def dibujar_marcador(self):
        """El marcador de arriba: equipo rojo a la izquierda, azul a la derecha y el reloj en medio."""
        c, p = self.canvas, self.partido
        self.h_nom, self.h_gol = [], []
        for eq in (0, 1):
            x0, x1 = (X0, 420) if eq == 0 else (540, X1)
            c.create_rectangle(x0, 22, x1, 98, fill=PANEL, outline=self.colores[eq][0], width=3)
            self.ficha(x0 + 30 if eq == 0 else x1 - 30, 60, 17, eq)
            xn = x0 + 62 if eq == 0 else x1 - 62
            self.h_nom.append(self.texto(xn, 60, p.nombres[eq], 15, "white", "w" if eq == 0 else "e"))
            xg = x1 - 20 if eq == 0 else x0 + 20
            self.h_gol.append(self.texto(xg, 60, "0", 40, "white", "e" if eq == 0 else "w", False))
        c.create_rectangle(428, 22, 532, 98, fill=PANEL, outline=ORO, width=3)
        self.h_reloj = self.texto(CX, 52, "", 26, "white", sombra=False)      # sin sombra: cambian
        self.h_info = self.texto(CX, 82, "", 10, ORO, sombra=False)

    # ---------------------------------------------------------- elementos que se mueven
    def crear_items(self):
        """Se crean una vez; luego en cada paso solo se cambian sus coordenadas."""
        c, p = self.canvas, self.partido
        self.it_jug = []
        humanos = [j for j in p.jugadores if j.control != "bot"]
        for j in p.jugadores:
            relleno, borde = self.colores[j.equipo]
            it = {"sombra": c.create_oval(0, 0, 0, 0, fill=self.campo["sombra"], outline=""),
                  "aro": c.create_oval(0, 0, 0, 0, outline="white", width=3, state="hidden"),
                  "cuerpo": c.create_oval(0, 0, 0, 0, fill=relleno, outline=borde, width=3),
                  "brillo": c.create_oval(0, 0, 0, 0, fill="#ffffff", stipple="gray50", outline="")}
            for clave in ("gota1", "gota2"):                    # gotas de sudor (cuando pesa)
                it[clave] = c.create_polygon(0, 0, 0, 0, 0, 0, 0, 0, fill="#9fdcff", outline="#2a6fa8",
                                             state="hidden")
            if j.control != "bot":
                etiqueta = "TÚ" if len(humanos) == 1 else ("J1" if j.control == "j1" else "J2")
                if self.modo == "online":
                    etiqueta = "TÚ" if j.control == self.mi_control else self.otro_nombre[:10]
                it["etq_s"] = c.create_text(0, 0, text=etiqueta, fill="#0a1a0e", font=(FUENTE, 10, "bold"))
                it["etq"] = c.create_text(0, 0, text=etiqueta, fill="white", font=(FUENTE, 10, "bold"))
                it["aviso_s"] = c.create_text(0, 0, text="¡SUELTA!", fill="#0a1a0e", font=(FUENTE, 11, "bold"),
                                              state="hidden")
                it["aviso"] = c.create_text(0, 0, text="¡SUELTA!", fill=ORO, font=(FUENTE, 11, "bold"),
                                            state="hidden")
            self.it_jug.append(it)
        bs = self.balon_sk
        self.it_bola = {"sombra": c.create_oval(0, 0, 0, 0, fill=self.campo["sombra"], outline=""),
                        "cuerpo": c.create_oval(0, 0, 0, 0, fill=bs["relleno"], outline=bs["borde"], width=2),
                        "pent": c.create_polygon(0, 0, 0, 0, 0, 0, fill=bs["mancha"], outline="")}
        self.t_grande_s = c.create_text(CX + 3, CY - 110 + 3, text="", fill="#0a1a0e", font=(FUENTE, 54, "bold"))
        self.t_grande = c.create_text(CX, CY - 110, text="", fill="white", font=(FUENTE, 54, "bold"))
        self.t_peq_s = c.create_text(CX + 2, CY - 62 + 2, text="", fill="#0a1a0e", font=(FUENTE, 18, "bold"))
        self.t_peq = c.create_text(CX, CY - 62, text="", fill="white", font=(FUENTE, 18, "bold"))

    def poner(self, item, txt, color=None):
        """Cambia el texto (y color) de un elemento solo si ha cambiado."""
        clave = (txt, color)
        if self.cache.get(item) != clave:
            self.cache[item] = clave
            if color is None:
                self.canvas.itemconfigure(item, text=txt)
            else:
                self.canvas.itemconfigure(item, text=txt, fill=color)

    def mostrar_item(self, item, si):
        """Enseña o esconde un elemento (solo si cambia)."""
        clave = ("ver", item)
        if self.cache.get(clave) != si:
            self.cache[clave] = si
            self.canvas.itemconfigure(item, state="normal" if si else "hidden")

    def dibujar_jugador(self, it, j):
        """Una ficha en el campo. Si está pesado: se aplasta, se oscurece, tiembla y suda."""
        c, p = self.canvas, self.partido
        r, peso, t = j.r, j.peso, self.t_anim
        rx, ry = r * (1 + 0.2 * peso), r * (1 - 0.16 * peso)        # aplastada
        x = j.x + math.sin(t * 0.9) * 1.6 * peso                    # tiembla del esfuerzo
        y = j.y + (r - ry) * 0.5
        c.coords(it["sombra"], x - rx + 2, y - ry + 4, x + rx + 2 + 4 * peso, y + ry + 4 + 2 * peso)
        c.coords(it["cuerpo"], x - rx, y - ry, x + rx, y + ry)
        c.coords(it["brillo"], x - rx * 0.6, y - ry * 0.65, x - rx * 0.1, y - ry * 0.2)
        c.coords(it["aro"], x - rx - 4, y - ry - 4, x + rx + 4, y + ry + 4)
        nivel = round(peso * 8)                                     # el color se oscurece con el peso
        if self.cache.get(("color", it["cuerpo"])) != nivel:
            self.cache[("color", it["cuerpo"])] = nivel
            relleno, borde = self.colores[j.equipo]
            c.itemconfigure(it["cuerpo"], fill=mezclar(relleno, "#4a3a3a", nivel / 8 * 0.55),
                            outline=mezclar(borde, "#1a1a1a", nivel / 8 * 0.5))
        activo = j.ventana > 0 and p.estado == "juego"
        color = ORO if j.flash > 0 else "white"
        if (activo, color) != self.cache.get(it["aro"]):
            self.cache[it["aro"]] = (activo, color)
            c.itemconfigure(it["aro"], state="normal" if activo or j.flash > 0 else "hidden", outline=color)
        for k, clave in enumerate(("gota1", "gota2")):
            ver = peso > (0.25 if k == 0 else 0.6)
            if ver:
                lado = -1 if k == 0 else 1
                gx, gy = x + lado * (rx + 4), y - ry + (t * 0.6 + k * 7) % 14     # van cayendo
                c.coords(it[clave], gx, gy - 7, gx + 3.5, gy, gx, gy + 3.5, gx - 3.5, gy)
            self.mostrar_item(it[clave], ver)
        if "etq" in it:
            c.coords(it["etq"], x, y - ry - 13)
            c.coords(it["etq_s"], x + 1, y - ry - 12)
            ver = peso > 0.5 and (t // 15) % 2 == 0                 # "¡SUELTA!" parpadeando
            ver = ver and (self.modo != "online" or j.control == self.mi_control)   # (online, solo el tuyo)
            if ver:
                c.coords(it["aviso"], x, y - ry - 31)
                c.coords(it["aviso_s"], x + 1, y - ry - 30)
            self.mostrar_item(it["aviso"], ver)
            self.mostrar_item(it["aviso_s"], ver)

    def dibujar_partido(self):
        p = self.partido
        self.t_anim += 1
        for it, j in zip(self.it_jug, p.jugadores):
            self.dibujar_jugador(it, j)
        self.dibujar_bola()
        self.dibujar_efectos()
        self.dibujar_confeti()
        self.dibujar_avisos()
        for eq in (0, 1):
            self.poner(self.h_gol[eq], str(p.marcador[eq]))
        if p.oro:
            self.poner(self.h_reloj, "ORO", ORO)
            self.poner(self.h_info, "el próximo gol")
        elif p.restante is not None:
            self.poner(self.h_reloj, formato_tiempo(p.segundos()), "white")
            self.poner(self.h_info, f"primero a {p.meta}" if p.meta else "")
        else:
            self.poner(self.h_reloj, "", "white")

    def dibujar_bola(self):
        c, b = self.canvas, self.partido.bola
        x, y, r = b.x, b.y, b.r
        it = self.it_bola
        c.coords(it["sombra"], x - r + 2, y - r + 3, x + r + 2, y + r + 3)
        c.coords(it["cuerpo"], x - r, y - r, x + r, y + r)
        self.giro += b.vx / r * 0.8
        pts = []
        for i in range(5):
            a = self.giro + i * 2 * math.pi / 5
            pts += [x + math.cos(a) * r * 0.5, y + math.sin(a) * r * 0.5]
        c.coords(it["pent"], *pts)

    def dibujar_efectos(self):
        """Un aro que crece donde se chuta el balón (o donde lo deja el árbitro). e = [x, y, edad, tamaño]"""
        c = self.canvas
        c.delete("efecto")
        vivos = []
        for e in self.efectos:
            e[2] += 1
            if e[2] < 10:
                vivos.append(e)
                r = (4 + e[2] * 1.6) * e[3]
                c.create_oval(e[0] - r, e[1] - r, e[0] + r, e[1] + r, outline="white", width=2, tags="efecto")
        self.efectos = vivos

    def dibujar_confeti(self):
        c = self.canvas
        vivos = []
        for f in self.confeti:
            f["vida"] -= 1
            if f["vida"] <= 0:
                c.delete(f["id"])
                continue
            f["vy"] += 0.12
            c.move(f["id"], f["vx"], f["vy"])
            vivos.append(f)
        self.confeti = vivos

    def dibujar_avisos(self):
        """El texto grande del centro: cuenta atrás, ¡GOL!, gol de oro..."""
        p = self.partido
        grande, peq, color = "", "", "white"
        if p.estado == "cuenta":
            grande = str(math.ceil(p.cuenta * 3 / FRAMES_CUENTA))
            peq = f"Saca {p.nombres[p.saca]}"
        elif p.estado == "gol":
            grande, color = "¡GOL!", self.colores[p.ultimo][0]
            peq = f"{p.nombres[p.ultimo]}"
            if p.espera < 30:
                peq = ""
        elif p.estado == "juego" and p.oro and p.t_oro < 120:
            grande, color = "GOL DE ORO", ORO
        if self.aviso_atasco > 0 and p.estado == "juego":
            self.aviso_atasco -= 1
            peq = "¡Pii! Balón atascado: el árbitro lo saca"
        if self.modo == "online" and time.monotonic() - self.esc_t < ESC_ABANDONO:
            peq = ("Pulsa Esc otra vez para abandonar (no contará para la historia)" if self.juntos() else
                   "Pulsa Esc otra vez para abandonar (perderás el partido)")
        self.poner(self.t_grande, grande, color)
        self.poner(self.t_grande_s, grande)
        self.poner(self.t_peq, peq)
        self.poner(self.t_peq_s, peq)

    def procesar_eventos(self):
        for ev in self.partido.eventos:
            if ev[0] == "fin":
                self.terminar_partido()
            else:
                self.efecto_evento(ev)

    def efecto_evento(self, ev):
        """Lo que se ve cuando pasa algo: un aro al chutar, confeti en los goles, el aviso del árbitro."""
        if ev[0] == "patada":
            self.efectos.append([float(ev[1]), float(ev[2]), 0, 1.0])
        elif ev[0] == "gol":
            self.lanzar_confeti(int(ev[1]) % 2)
        elif ev[0] == "atasco":
            self.aviso_atasco = 80
            self.efectos.append([float(ev[1]), float(ev[2]), 0, 3.0])      # un aro más grande donde lo deja

    def lanzar_confeti(self, eq):
        x = X1 + PROF_RED / 2 if eq == 0 else X0 - PROF_RED / 2
        colores = [self.colores[eq][0], "white", ORO, self.colores[eq][0]]
        for _ in range(45):
            col = random.choice(colores)
            a = random.uniform(-math.pi, 0)                      # hacia arriba
            v = random.uniform(2, 7)
            ident = self.canvas.create_rectangle(x, CY, x + 5, CY + 3, fill=col, outline="")
            self.confeti.append({"id": ident, "vx": math.cos(a) * v * (-1 if x > CX else 1) * 0.8,
                                 "vy": math.sin(a) * v, "vida": random.randint(60, 100)})

    # ---------------------------------------------------------- pausa
    def pausar(self):
        self.estado = "pausa"
        self.hover = None
        self.dibujar_pausa()

    def reanudar(self):
        self.canvas.delete("pausa")
        self.botones = []
        self.estado = "partido"

    def dibujar_pausa(self):
        c = self.canvas
        c.delete("pausa")
        self.botones = []
        c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50", outline="", tags="pausa")
        c.create_rectangle(300, 190, 660, 460, fill=PANEL, outline=ORO, width=4, tags="pausa")
        self.texto(CX, 232, "PAUSA", 30, "white", tags="pausa")
        self.boton(340, 270, 620, 322, "Continuar", self.reanudar, 16, "pausa")
        self.boton(340, 332, 620, 384, "Empezar de nuevo", self.reiniciar_partido, 16, "pausa")
        self.boton(340, 394, 620, 446, "Salir", self.salir_del_partido, 16, "pausa")

    # ---------------------------------------------------------- fin del partido
    def terminar_partido(self):
        p = self.partido
        ganador, m = p.ganador, p.marcador
        if self.modo == "online":                       # (solo el anfitrión llega aquí)
            self.enviar("fin", g=ganador, m=list(m))
            return self.terminar_online(ganador, m)
        resultado = f"{p.nombres[0]}  {m[0]} - {m[1]}  {p.nombres[1]}"
        self.fin_lineas = [(resultado, "white")]
        antes = self.libres()
        if self.modo == "historia":
            self.fin_historia(ganador, m)
        else:
            self.fin_rapida(ganador, m)
        self.fin_lineas += self.aviso_skins(antes)
        self.guardar()
        if self.modo == "historia" and ganador == 0:     # al ganar, primero lo que dicen después
            self.abrir_dialogo(RETOS[self.nreto]["despues"], lambda: self.mostrar_fin(True))
        else:
            self.mostrar_fin()

    def mostrar_fin(self, limpiar=False):
        """La pantalla final. limpiar: vuelve a pintar el césped (al venir de un diálogo)."""
        if limpiar:
            self.fondo_cesped()
        self.estado = "fin"
        self.t_fin = time.monotonic()
        self.hover = None
        self.dibujar_fin()

    def fin_rapida(self, ganador, m):
        e = self.datos["rapida"][self.clave]
        e["partidas"] += 1
        e["gf"] += m[0]
        e["gc"] += m[1]
        if ganador is None:
            e["empates"] += 1
            self.fin_titulo = "¡Empate!"
        else:
            e["ganadas" if ganador == 0 else "perdidas"] += 1
            self.fin_titulo = f"¡Gana {self.partido.nombres[ganador]}!"
        self.fin_ops = [("Revancha", self.reiniciar_partido), ("Cambiar modo", self.mostrar_rapida),
                        ("Menú", self.mostrar_menu)]

    def aviso_skins(self, antes):
        """La línea de «¡Nueva skin!» si desde antes (lo que daba libres()) se ha desbloqueado alguna."""
        nuevas = [buscar_skin(cat, i)["nombre"] for cat, i in sorted(self.libres() - antes)]
        if not nuevas:
            return []
        mas = f" (y {len(nuevas) - 1} más)" if len(nuevas) > 1 else ""
        return [(f"¡Nueva skin: {nuevas[0]}{mas}! Mírala en Skins.", ORO)]

    def apuntar_historia(self, i, ganador, m):
        """Apunta en mi historia el partido i (las estrellas, si se ha ganado) y devuelve las líneas
        para la pantalla final. Lo usan la historia normal y la historia juntos (online)."""
        r = RETOS[i]
        cap = HISTORIA[r["cap"]]
        lista = self.datos["historia"]["estrellas"]
        if ganador != 0:
            return [("No pasa nada: inténtalo otra vez.", TEXTO_SUAVE)]
        sigue = i + 1 < len(RETOS)
        nuevo = lista[i] == 0                                    # la primera vez que lo ganas
        est = 3 if m[1] <= r["tres"] else 2 if m[1] <= r["dos"] else 1
        lista[i] = max(lista[i], est)
        lineas = [(estrellas_texto(est), ORO)]
        if r["num"] == len(cap["partidos"]):                     # la final del capítulo
            lineas.append((f"¡Habéis ganado la {cap['trofeo']}!", ORO))
            if sigue and nuevo:
                lineas.append((f"Nuevo capítulo: {HISTORIA[r['cap'] + 1]['nombre']}", TEXTO_SUAVE))
        if not sigue:
            lineas.append(("¡Has completado la historia! Ahora reta a tus amigos en partida rápida.", TEXTO_SUAVE))
        return lineas

    def fin_historia(self, ganador, m):
        r = RETOS[self.nreto]
        gano = ganador == 0
        sigue = self.nreto + 1 < len(RETOS)
        self.fin_titulo = titulo_historia(ganador)
        self.fin_lineas += self.apuntar_historia(self.nreto, ganador, m)
        self.fin_ops = []
        if gano and sigue:
            self.fin_ops.append(("Siguiente", lambda: self.empezar_episodio(self.nreto + 1)))
        self.fin_ops += [("Repetir", self.reiniciar_partido), ("Capítulos", lambda: self.mostrar_mapa(r["cap"]))]

    def dibujar_fin(self):
        c = self.canvas
        c.delete("fin")
        c.delete("pausa")
        self.botones = []
        c.create_rectangle(0, 0, ANCHO, ALTO, fill="black", stipple="gray50", outline="", tags="fin")
        caja_fin = c.create_rectangle(170, 130, 790, 500, fill=PANEL, outline=ORO, width=4, tags="fin")
        self.texto(CX, 176, self.fin_titulo, 32, "white", tags="fin")
        y = 224
        for txt, color in self.fin_lineas:
            grande = color == "white" or "★" in txt             # el resultado y las estrellas, grandes
            ident = c.create_text(CX, y, text=txt, fill=color, width=560, justify="center", anchor="n", tags="fin",
                                  font=(FUENTE, 20 if grande else 12, "bold" if grande else "normal"))
            caja = c.bbox(ident)
            y = caja[3] + (14 if grande else 8)
        yb = max(410, y + 12)                                     # los botones, siempre debajo del texto
        c.coords(caja_fin, 170, 130, 790, yb + 82)
        n = len(self.fin_ops)
        ancho = (560 - 16 * (n - 1)) / n
        for i, (txt, accion) in enumerate(self.fin_ops):
            x0 = 200 + i * (ancho + 16)
            self.boton(x0, yb + 8, x0 + ancho, yb + 60, txt, accion, 15, "fin")


# ============================================================== PRINCIPAL
def main():
    juego = Juego(leer_usuario())
    juego.root.mainloop()


if __name__ == "__main__":
    main()