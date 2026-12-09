# Guía paso a paso del trabajo final

Esta guía cubre todo lo que pide la rúbrica final. Cada **📸 Fnn** es una captura que va al informe con ese mismo número.

> Antes de cada captura escribe `clear`. Las capturas tienen que mostrar la VM DEVASC completa (con la barra de arriba), como en el parcial.

**Orden de prioridad**, por si se acaba el tiempo. Las fases están ordenadas según los puntos de la rúbrica:

| Fase | Tema | Criterio de la rúbrica | Puntos máx. |
|---|---|---|---|
| 1–2 | Webex + inventario | 3. APIs de Cisco | 4 |
| 3–6 | Router, RESTCONF, NETCONF, Ansible | 2. Automatización y pruebas | 6 |
| 7–9 | Pruebas, Docker, Jenkins | 1. Contenedor, CI/CD y seguridad | 6 |

---

## Fase 0. Llevar el proyecto nuevo a la VM y crear la rama

1. En la **Mac**, en la carpeta donde descargaste `inventario-red-final.zip`:
   ```bash
   python3 -m http.server 8000
   ```
2. En la **VM DEVASC**:
   ```bash
   cd ~/labs/devnet-src/inventario-red
   git checkout -b feature/proyecto-final
   wget http://10.0.2.2:8000/inventario-red-final.zip -O /tmp/final.zip
   unzip -o /tmp/final.zip -d /tmp/final && cp -r /tmp/final/inventario-red/. .
   git status
   ```
   📸 **F01** — La rama nueva y `git status` con los archivos nuevos: `Dockerfile`, `Jenkinsfile`, `ansible/`, `red/`, `webex.py`, etc.

3. Instala las dependencias nuevas y actualiza el `.env`:
   ```bash
   source venv/bin/activate
   pip3 install -r requirements.txt
   cp .env .env.parcial            # guarda el anterior por si acaso
   cp .env.example .env && chmod 600 .env
   ls -l .env
   ```
   📸 **F02** — `pip3` instalando `ncclient` y `defusedxml`, y `.env` con permisos `-rw-------`.

---

## Fase 1. Cisco Webex (obligatorio en la rúbrica)

1. En **developer.webex.com**, inicia sesión y entra a **My Webex Apps → Create a New App → Create a Bot**:
   - Nombre: `Bot Inventario Red`
   - Usuario: `inventario-red-idat` (u otro libre)
   - Copia el **Bot access token**. Solo se muestra una vez y **no se pone en ninguna captura**.
2. En la app de **Webex**, crea el espacio **"Equipo de Red - DevOps"**. Agrega a Joel, a Maricielo y al bot (busca `inventario-red-idat@webex.bot`).
3. En la VM, pega el token en el `.env`:
   ```bash
   nano .env          # completa la línea WEBEX_TOKEN=...
   python3 webex.py salas
   ```
   El comando muestra el nombre del espacio y su **ID**. Copia ese ID en `WEBEX_ROOM_ID=` dentro del `.env`.

   📸 **F03** — `python3 webex.py salas` mostrando el espacio. Antes de capturar, comprueba que el token no aparezca en pantalla.

4. Prueba de envío:
   ```bash
   python3 webex.py prueba
   ```
   📸 **F04** — La terminal con "Mensaje de prueba enviado".
   📸 **F05** — La app de Webex con el mensaje del bot en el espacio.

---

## Fase 2. Inventario por API + alertas en Webex

```bash
python3 api_local/app.py &
python3 inventario.py --webex
```
📸 **F06** — La terminal: token de Cisco, los 4 switches, el resumen y "Mensaje enviado a Webex".
📸 **F07** — Webex con el resumen del inventario y las alertas.

Prueba de resiliencia (como en el parcial):
```bash
CISCO_PASSWORD=incorrecta python3 inventario.py --webex
```
📸 **F08** — El aviso 401, el cambio al respaldo y el mensaje en Webex con los 12 equipos.

---

## Fase 3. Router CSR1000v (lo hacemos juntos en vivo)

Se levanta en **UTM**, como la DEVASC. La red se arma así para que las dos VMs se vean, igual que la red "solo anfitrión" de VirtualBox que usó el profesor:
- **CSR1000v:** una tarjeta en modo **Host Only**, tipo Intel e1000.
- **DEVASC:** se deja la tarjeta actual para internet y se le **agrega una segunda** tarjeta Host Only, tipo e1000.

Cuando arranque el router:
```
Router> enable
Router# show ip interface brief
```
📸 **F09** — El router encendido con la IP de GigabitEthernet1. Esa IP va en `ROUTER_HOST` del `.env` y en `ansible/hosts`.

Desde la DEVASC (si la segunda tarjeta no tiene IP: `sudo dhclient` y `ip addr`):
```bash
ping -c 4 IP_DEL_ROUTER
ssh cisco@IP_DEL_ROUTER        # clave: cisco123!
show running-config | include restconf|netconf|http secure
exit
```
📸 **F10** — El ping exitoso y el SSH dentro del router, mostrando que RESTCONF y NETCONF están activos.

Si no aparecen `restconf` o `netconf-yang`, actívalos dentro del router:
```
configure terminal
netconf-yang
restconf
ip http secure-server
ip http authentication local
end
```

📸 **F11** — Chromium en la DEVASC con `https://IP_DEL_ROUTER`: la interfaz web del router después del login.

---

## Fase 4. RESTCONF: cambios con verificación de antes y después

```bash
nano .env                                   # ROUTER_HOST=IP_DEL_ROUTER
python3 automatizar_router.py estado
```
📸 **F12** — El hostname y la tabla de interfaces leídas por RESTCONF.

```bash
python3 automatizar_router.py configurar --loopback 100 --ip 10.100.100.1 --webex
```
📸 **F13** — El estado ANTES, el PUT con HTTP 201, el estado DESPUÉS, las diferencias, "Verificación: OK" y los reportes generados.

En el router (por SSH o en su consola):
```
show ip interface brief
```
📸 **F14** — Loopback100 con la IP 10.100.100.1 en el router.

Validación del payload (la IP inválida se rechaza **antes** de enviarse):
```bash
python3 automatizar_router.py configurar --loopback 101 --ip 10.100.300.1
```
📸 **F15** — "Payload inválido … no se envió nada al router".

Reversión del cambio:
```bash
python3 automatizar_router.py revertir --loopback 100 --webex
cat reportes/cambio_*.txt
```
📸 **F16** — La eliminación verificada, el reporte en texto y los dos mensajes en Webex (crear y eliminar).

---

## Fase 5. NETCONF: filtro y bloqueo del datastore

```bash
python3 automatizar_router.py netconf
python3 automatizar_router.py netconf --interfaz GigabitEthernet1 --descripcion "Gestion - DEVASC"
```
📸 **F17** — La sesión NETCONF abierta y las interfaces leídas con el filtro subtree.
📸 **F18** — El lock, el edit-config, el unlock, la nueva descripción y "Verificación: OK".

---

## Fase 6. Ansible

```bash
cd ansible
cp hosts.example hosts && chmod 600 hosts
nano hosts                                  # ansible_host=IP_DEL_ROUTER
cat ansible.cfg
ansible --version
```
📸 **F19** — `ansible.cfg`, la versión de Ansible y `hosts` con permisos `600`. Como `hosts` tiene la clave, no muestres su contenido en la captura.

```bash
ansible-playbook 01_respaldo_router.yaml
ls backups/
```
📸 **F20** — El playbook con `ok`/`changed` y el archivo de respaldo con fecha.

```bash
ansible-playbook 02_configurar_router.yaml
cat ios_configurations/verificacion_CSR1kv.txt
```
📸 **F21** — Las tareas del playbook: banner, Loopback200, IPv6 y la verificación **assert** correcta. Debajo, el archivo de evidencia.

```bash
ansible-playbook 03_estado_router.yaml
cd ..
```
📸 **F22** — El estado del router: versión, tiempo activo e interfaces.

---

## Fase 7. Pruebas automáticas y análisis estático

```bash
pip3 install -r requirements-dev.txt
python3 -m unittest discover -s tests -v
flake8 --max-line-length=120 --exclude=venv .
bandit -q -r . -x ./tests,./venv -ll && echo "bandit: sin hallazgos"
```
📸 **F23** — `Ran 16 tests … OK`, flake8 sin errores y bandit sin hallazgos.

---

## Fase 8. Docker (Dockerfile multistage)

```bash
cat Dockerfile
docker build --target pruebas -t inventario-red:pruebas .
```
📸 **F24** — La etapa de pruebas: flake8, bandit y los 16 tests dentro del contenedor.

```bash
docker build --target final -t inventario-red:1.0 .
docker images inventario-red
```
📸 **F25** — La imagen final construida y su tamaño.

```bash
docker run --rm --network host --env-file .env inventario-red:1.0 --fuente auto --webex
docker run --rm --entrypoint whoami inventario-red:1.0
docker run --rm --entrypoint ls inventario-red:1.0 -la
```
📸 **F26** — El inventario ejecutándose **desde el contenedor** con el aviso a Webex.
📸 **F27** — `whoami` muestra `automatizador`, un usuario sin privilegios, y el `.env` **no** está dentro de la imagen.

---

## Fase 9. Jenkins (CI/CD)

1. Antes, sube el código a GitHub (ver la Fase 10), porque Jenkins lo descarga de ahí.
2. Levanta Jenkins en la DEVASC, igual que en el laboratorio de Cisco:
   ```bash
   docker run -d -u root -p 8080:8080 -v jenkins-data:/var/jenkins_home \
     -v $(which docker):/usr/bin/docker -v /var/run/docker.sock:/var/run/docker.sock \
     --name jenkins_server jenkins/jenkins:lts
   docker exec jenkins_server cat /var/jenkins_home/secrets/initialAdminPassword
   ```
3. En Chromium entra a `http://localhost:8080`, pega la clave inicial, elige **Install suggested plugins** y crea tu usuario administrador.
4. Crea la credencial: **Manage Jenkins → Credentials → System → Global credentials → Add Credentials**:
   - Kind: **Secret file**
   - File: tu `.env`
   - ID: `inventario-env`

   📸 **F28** — La credencial creada. Se ve solo el nombre, nunca el contenido.
5. Crea el pipeline: **New Item → `inventario-red-pipeline` → Pipeline → OK**. En la sección *Pipeline*:
   - Definition: **Pipeline script from SCM**
   - SCM: **Git**
   - Repository URL: `https://github.com/walter118725/inventario-red-devasc.git`
   - Branch: `*/main`
   - Script Path: `Jenkinsfile`
   - **Save** y luego **Build Now**.

   📸 **F29** — La vista de etapas con las 5 en verde: Checkout, Pruebas, Construir, Escanear y Desplegar.
   📸 **F30** — La consola (*Console Output*) con el resultado del escaneo de Trivy y el despliegue.
   📸 **F31** — El mensaje en Webex enviado por el despliegue de Jenkins.

---

## Fase 10. Git y GitHub

```bash
git add .
git status            # .env, ansible/hosts, venv y los reportes NO deben aparecer
git commit -m "Proyecto final: RESTCONF, NETCONF, Ansible, Webex, Docker y Jenkins"
git checkout main
git merge feature/proyecto-final
git push origin main
git log --oneline --graph
```
📸 **F32** — `git status` sin archivos sensibles, el commit, el merge y el push.
📸 **F33** — El repositorio en GitHub con las carpetas nuevas y el README actualizado.

---

## Checklist final (jueves 10)

- [ ] Las 33 capturas, enviadas a Claude para armar el informe.
- [ ] Informe en PDF con portada, introducción, desarrollo, evidencias, conclusiones y enlace al repositorio.
- [ ] Presentación con una parte para cada integrante.
- [ ] Uno sube el PDF al EVA **antes de las 7:00 p.m.** Los otros dos entregan: "Trabajo realizado y entregado por el estudiante (nombre)".
- [ ] Cada uno termina los exámenes de Cisco (módulos 5 a 8, final de práctica, encuesta y examen final).
