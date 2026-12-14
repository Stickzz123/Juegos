# Montar el servidor de cuentas en internet (gratis)

Con esto, tus amigos y tú entráis con vuestro usuario desde cualquier ordenador y el progreso os sigue.

> Esto lo hace **una sola persona** del grupo, una vez. Los demás solo usan el lanzador.

Hay dos formas. **La A es la fácil** (10 minutos, sin tarjeta, sin instalar nada).

---

## A) PythonAnywhere (recomendada)

Gratis, sin tarjeta, con HTTPS ya puesto. Tu servidor queda en `https://TU_USUARIO.pythonanywhere.com`.

### 1. Crear la cuenta
1. Entra en `www.pythonanywhere.com` → **Pricing & signup** → **Create a Beginner account** (la gratuita).
2. Elige bien el **nombre de usuario**: será parte de la dirección del servidor.

### 2. Subir el servidor
1. Pestaña **Files**. En "Directories" escribe `misjuegos` y pulsa **New directory**.
2. Dentro de `misjuegos`, pulsa **Upload a file** y sube `servidor.py` (de esta carpeta).

### 3. Crear la web
1. Pestaña **Web** → **Add a new web app** → **Next**.
2. Elige **Manual configuration** (¡no Flask ni Django!) → la versión de **Python 3** más nueva → **Next**.
3. En la página que sale, busca **WSGI configuration file** y pulsa el enlace (algo como `/var/www/tu_usuario_pythonanywhere_com_wsgi.py`).
4. **Borra todo** lo que hay en ese archivo y pon solo esto (cambia `TU_USUARIO` y `PALABRA_DEL_GRUPO`):
   ```python
   import sys
   sys.path.insert(0, "/home/TU_USUARIO/misjuegos")
   from servidor import aplicacion_wsgi
   application = aplicacion_wsgi(codigo="PALABRA_DEL_GRUPO")
   ```
   `PALABRA_DEL_GRUPO` es un código que solo conocéis vosotros: sin él nadie puede crear cuentas.
5. **Save** (arriba a la derecha) y vuelve a la pestaña **Web** → botón verde **Reload**.

### 4. Probar
Abre `https://TU_USUARIO.pythonanywhere.com/estado` en el navegador. Debe salir:
`{"ok": true, "servidor": "mis-juegos", ...}`

Si sale un error, en la pestaña **Web** está el enlace **Error log**: la última línea dice qué pasa.

### 5. Que no se apague
En la cuenta gratis, la web se para si nadie la "renueva". En la pestaña **Web** hay un botón para alargarla
(te avisan por correo antes). Es un clic de vez en cuando.

Tu dirección para el lanzador: **`https://TU_USUARIO.pythonanywhere.com`**

---

## B) Oracle Cloud (más difícil; pide tarjeta)

Una máquina entera para ti, siempre encendida. Necesitas Oracle Cloud (nivel "Always Free"),
una dirección de DuckDNS y Caddy para el HTTPS.

1. **Máquina:** en `cloud.oracle.com`, *Compute → Instances → Create instance*, imagen **Ubuntu**, forma "Always Free".
   Guarda la clave SSH y apunta la **IP pública**.
2. **Puertos 80 y 443:** en *Networking → Virtual Cloud Networks →* tu subred *→ Security Lists → Add Ingress Rules*
   (Source `0.0.0.0/0`, TCP, puertos 80 y 443). Y en la máquina:
   ```
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
   sudo netfilter-persistent save
   ```
3. **Nombre:** en `duckdns.org` crea un subdominio (por ejemplo `misjuegos`) con la IP pública.
4. **Subir:** `ssh -i CLAVE ubuntu@IP` → `mkdir -p ~/misjuegos`; desde tu PC: `scp -i CLAVE servidor.py ubuntu@IP:~/misjuegos/`
5. **Servicio** (siempre encendido):
   ```
   sudo tee /etc/systemd/system/misjuegos.service >/dev/null <<'EOF'
   [Unit]
   Description=Servidor Mis juegos
   After=network.target

   [Service]
   User=ubuntu
   WorkingDirectory=/home/ubuntu/misjuegos
   ExecStart=/usr/bin/python3 servidor.py --direccion 127.0.0.1 --puerto 8080 --proxy --codigo PALABRA_DEL_GRUPO
   Restart=always

   [Install]
   WantedBy=multi-user.target
   EOF
   sudo systemctl daemon-reload
   sudo systemctl enable --now misjuegos
   ```
6. **HTTPS:** `sudo apt update && sudo apt install caddy`; en `/etc/caddy/Caddyfile` pon solo
   ```
   misjuegos.duckdns.org {
       reverse_proxy 127.0.0.1:8080
   }
   ```
   y `sudo systemctl reload caddy`.
7. **Probar:** `https://misjuegos.duckdns.org/estado`.

---

## Usarlo en el lanzador (todos)
1. En `Juegos.py`, pantalla de entrada: **Cuenta en línea (entrar desde otro ordenador)**.
2. Primera vez: **¿No tienes? Crea una cuenta en línea** → servidor (la dirección de arriba), código del grupo,
   usuario y contraseña. Si ya tenías usuario en ese ordenador, pon el mismo nombre y contraseña y tu progreso se sube.
3. En otro ordenador: **Cuenta en línea → Entrar** con el mismo servidor, usuario y contraseña. Se baja tu progreso.

Para probar sin internet, en tu PC: `python servidor.py --codigo prueba` y en el lanzador el servidor `http://localhost:8080`
(o `http://IP_DE_TU_PC:8080` desde otro ordenador de tu misma wifi).

## Cómo se comporta
- El progreso se sube al cerrar cada juego y se baja al entrar. Si juegas en dos ordenadores, gana el archivo **más nuevo**.
- Sin internet entras con tu usuario y contraseña normales y juegas igual; se sincroniza la próxima vez.
- Una cuenta en línea **no puede cambiar de nombre ni de contraseña** desde Ajustes (por ahora).
- Si la sesión caduca (30 días), vuelve a entrar por "Cuenta en línea".

## Mantenimiento
- Copia de seguridad: descarga de vez en cuando la carpeta `misjuegos/datos_servidor/`
  (en PythonAnywhere, desde la pestaña **Files**).
- Actualizar el servidor: sube el nuevo `servidor.py` y pulsa **Reload** (PythonAnywhere)
  o `sudo systemctl restart misjuegos` (Oracle).
- No subas `datos_servidor/` a GitHub (tiene las contraseñas picadas y la clave secreta). Ya está en `.gitignore`.
