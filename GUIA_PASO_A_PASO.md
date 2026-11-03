# Guía paso a paso: qué ejecutar y qué capturar

Proyecto: **Automatización de inventario de red con API REST**.
Todo se hace dentro de la **VM DEVASC** (VirtualBox), en la terminal.

Cada vez que veas **📸 Cn**, toma una captura de pantalla. El número coincide con el
de la sección *Evidencias* del informe, así que solo tienes que pegarla en su lugar.

> Consejo: antes de cada captura escribe `clear` para que la pantalla se vea limpia.
> Al cerrar la VM, elige **"Guardar el estado de la máquina"**, no "Apagar".

---

## Parte 0. Llevar el proyecto a la VM

1. Dentro de la VM, abre **Chromium** y descarga `inventario-red.zip` (desde tu correo
   o desde este chat). Quedará en `~/Downloads`.
2. Abre la terminal y ejecuta:

```bash
cd ~/labs/devnet-src
unzip ~/Downloads/inventario-red.zip -d .
cd inventario-red
```

---

## Parte 1. Entorno de desarrollo (DEVASC)

```bash
lsb_release -a
python3 -V
which python3
git --version
pwd
```

📸 **C1** — Versión del sistema, de Python 3 y de Git, y la ruta del proyecto.

---

## Parte 2. Linux: estructura, archivos y permisos

### 2.1 Estructura del proyecto

```bash
ls -la
find . -type f | sort
cat requirements.txt
```

📸 **C2** — Archivos del proyecto (fíjate en los ocultos `.env.example` y `.gitignore`).

### 2.2 Permiso de ejecución del script

```bash
ls -l scripts/
./scripts/ejecutar.sh
```

Si aparece `Permission denied`, es lo esperado: el archivo no tiene permiso `x`.

```bash
chmod +x scripts/ejecutar.sh inventario.py
ls -l scripts/ inventario.py
```

📸 **C3** — El `Permission denied` y luego los permisos `-rwxr-xr-x` después del `chmod`.

### 2.3 Proteger las credenciales

```bash
cp .env.example .env
ls -l .env
chmod 600 .env
ls -l .env
cat .env
```

📸 **C4** — `.env` pasa de `-rw-r--r--` a `-rw-------` (solo el propietario puede leer
y escribir: 6 = r+w, 0 = nada para grupo y otros).

---

## Parte 3. Python: entorno virtual y dependencias

```bash
python3 -m venv venv
source venv/bin/activate
pip3 install -r requirements.txt
pip3 freeze
```

📸 **C5** — El prompt con `(venv)` y los paquetes instalados (`requests`, `Flask`…).

Abre el código en VS Code:

```bash
code .
```

📸 **C6** — VS Code con el explorador de archivos y `inventario.py` abierto.
📸 **C7** — `cliente_api.py` abierto, mostrando `obtener_token` y `obtener_dispositivos`.
📸 **C8** — `procesamiento.py` abierto (listas, diccionarios, `for`, `if`, funciones).

---

## Parte 4. API REST

### 4.1 Levantar la API local de respaldo

```bash
python3 api_local/app.py &
ps aux | grep app.py
ss -tlnp | grep 5000
```

📸 **C9** — El proceso corriendo y el puerto 5000 escuchando.

### 4.2 Probar la API con curl

```bash
curl -s -X POST -u admin:devasc123 http://127.0.0.1:5000/dna/system/api/v1/auth/token
```

Copia el valor de `Token` y reemplázalo en `TU_TOKEN`:

```bash
curl -s -H "X-Auth-Token: TU_TOKEN" "http://127.0.0.1:5000/dna/intent/api/v1/network-device?family=Routers" | python3 -m json.tool
curl -s -o /dev/null -w "Código HTTP sin token: %{http_code}\n" http://127.0.0.1:5000/dna/intent/api/v1/network-device
```

📸 **C10** — El token, el JSON de los routers y el `401` cuando no se envía token.

### 4.3 Sandbox de Cisco con Postman (en la VM)

En Postman: método **POST**, URL
`https://sandboxdnac.cisco.com/dna/system/api/v1/auth/token`, pestaña **Authorization →
Basic Auth**, usuario `devnetuser`, contraseña `Cisco123!` → **Send**.

📸 **C11** — Respuesta `200` con el `Token`. Si Cisco responde `401` o no carga, captura
igual el error: sirve para explicar por qué existe la API de respaldo.

---

## Parte 5. Ejecutar la automatización

### 5.1 Contra el sandbox de Cisco

```bash
python3 inventario.py --fuente cisco
```

📸 **C12** — El inventario real de Cisco o el error controlado (sin que el programa se caiga).

### 5.2 Modo automático (Cisco → respaldo)

```bash
python3 inventario.py
```

📸 **C13** — Tabla de dispositivos, resumen por familia y estado, y alertas.

### 5.3 Filtro y ayuda

```bash
python3 inventario.py --help
python3 inventario.py --fuente local --familia Routers --sin-reportes
```

📸 **C14** — La ayuda de argumentos y el resultado filtrado.

### 5.4 Revisar los reportes con comandos Linux

```bash
ls -l reportes/
cat reportes/resumen_*.txt
head -5 reportes/inventario_*.csv
wc -l reportes/inventario_*.csv
grep Unreachable reportes/inventario_*.csv
tail -5 reportes/ejecucion.log
```

📸 **C15** — Reportes generados y su contenido filtrado con `grep`, `head`, `wc` y `tail`.

---

## Parte 6. Pruebas y depuración

```bash
python3 -m unittest discover -s tests -v
```

📸 **C16** — `Ran 5 tests ... OK`.

Prueba de error a propósito (contraseña equivocada):

```bash
LOCAL_API_PASSWORD=incorrecta python3 inventario.py --fuente local
```

📸 **C17** — El programa detecta el `HTTP 401`, lo registra y termina sin traceback.

Detén la API local:

```bash
kill %1
```

---

## Parte 7. Git y GitHub

### 7.1 Identidad (con tus datos reales de GitHub)

```bash
git config --global user.name "TU_USUARIO_GITHUB"
git config --global user.email "TU_CORREO_GITHUB"
git config --list
```

📸 **C18** — `user.name` y `user.email` configurados.

### 7.2 Repositorio local y primer commit

```bash
git init
git status
git add .
git status
git commit -m "Versión inicial: inventario de red vía API REST"
git log
```

📸 **C19** — `git status` (fíjate que `.env`, `venv/` y los reportes NO aparecen, gracias
a `.gitignore`), el commit y el `git log`.

### 7.3 Rama, cambio y fusión

```bash
git branch feature/changelog
git checkout feature/changelog
git branch
echo "# Registro de cambios" > CHANGELOG.md
echo "- v1.0: consulta de inventario, reportes y API de respaldo" >> CHANGELOG.md
cat CHANGELOG.md
git add CHANGELOG.md
git commit -m "Agrega registro de cambios"
git checkout master
git merge feature/changelog
git branch -d feature/changelog
git log --oneline --graph
```

> Si tu rama principal se llama `main` en lugar de `master`, usa `git checkout main`.

📸 **C20** — Creación de la rama, el commit, el `merge` y el historial con `--graph`.

### 7.4 Subir a GitHub

1. En github.com: **+ → New repository** → nombre `inventario-red-devasc`,
   visibilidad **Public**, **sin** README → **Create repository**.
2. Crea un token: **Settings → Developer settings → Personal access tokens →
   Tokens (classic) → Generate new token (classic)**, marca el permiso **repo**,
   vencimiento 30 días. Cópialo (solo se muestra una vez).
3. En la terminal:

```bash
git remote add origin https://github.com/TU_USUARIO_GITHUB/inventario-red-devasc.git
git branch -M main
git push -u origin main
```

Cuando pida **Password**, pega el **token** (no tu contraseña).

📸 **C21** — El `push` exitoso en la terminal.
📸 **C22** — El repositorio en GitHub con los archivos y los commits.

Copia el enlace del repositorio: va en la portada y en el anexo del informe.

> Opcional y recomendable para el trabajo grupal: en el repo, **Settings → Collaborators**,
> agrega a tus compañeros para que cada uno haga al menos un commit propio.

---

## Checklist final

- [ ] 22 capturas pegadas en el informe, cada una con su explicación.
- [ ] Enlace de GitHub en el informe.
- [ ] Informe exportado a **PDF**.
- [ ] Un solo integrante sube el PDF al EVA; los demás entregan el texto
      "Trabajo realizado y entregado por el estudiante (nombre)".
- [ ] Exámenes de Cisco NetAcad de los módulos 1 a 4 rendidos (valen 4 puntos).
