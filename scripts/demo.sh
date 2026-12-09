#!/bin/bash
# ------------------------------------------------------------------
# Demostración guiada del trabajo final (para las capturas F01-F33).
# Muestra cada comando antes de ejecutarlo, igual que si se escribiera.
# Uso:  bash scripts/demo.sh <fase>      (fases 0 a 10, ver GUIA_TRABAJO_FINAL.md)
# ------------------------------------------------------------------
PROYECTO="$HOME/labs/devnet-src/inventario-red"

mostrar() {
    printf '\n\033[01;32mdevasc@labvm\033[00m:\033[01;34m%s\033[00m$ %s\n' "${PWD/#$HOME/\~}" "$*"
}
paso() { mostrar "$*"; eval "$@"; }
pausa() {
    while read -r -t 0.2 -n 1000 _; do :; done   # descarta teclas pendientes
    printf '\n\033[01;33m>>> %s  (Enter para continuar)\033[00m' "$1"; read -r; clear
}

cd "$PROYECTO" 2>/dev/null || { echo "No existe $PROYECTO"; exit 1; }
[ -f venv/bin/activate ] && source venv/bin/activate

case "$1" in
0)
    clear
    paso "git checkout -b feature/proyecto-final 2>/dev/null || git checkout feature/proyecto-final"
    paso "cp -r /tmp/final/inventario-red/. ."
    paso "git status --short"
    pausa "Captura F01"
    paso "pip3 install -q -r requirements.txt && pip3 freeze | grep -i -E 'ncclient|defusedxml|requests|flask'"
    paso "[ -f .env ] && cp .env .env.parcial; cp .env.example .env && chmod 600 .env"
    paso "ls -l .env"
    pausa "Captura F02"
    ;;
1)
    clear
    # El token se recibe de un archivo temporal de la Mac (sin portapapeles) o se pega a mano.
    if wget -q -O /tmp/wx "http://10.0.2.2/token.txt" 2>/dev/null && [ -s /tmp/wx ]; then
        TOKEN=$(tr -d ' \r\n' < /tmp/wx); rm -f /tmp/wx
        echo "Token recibido desde la Mac."
    else
        printf 'Pega el token del bot de Webex (no se mostrará en pantalla): '
        read -rs TOKEN; echo
    fi
    python3 - "$TOKEN" <<'EOF'
import re, sys
ruta = ".env"
texto = open(ruta, encoding="utf-8").read()
texto = re.sub(r"(?m)^WEBEX_TOKEN=.*$", "WEBEX_TOKEN=" + sys.argv[1].strip(), texto)
open(ruta, "w", encoding="utf-8").write(texto)
print("Token guardado en .env")
EOF
    clear
    # Si el bot aún no está en ningún espacio y se indicó un correo, el bot crea el espacio.
    if [ -n "$WEBEX_CORREO" ] && ! python3 webex.py salas | grep -qi devops; then
        paso "python3 webex.py crear-espacio $WEBEX_CORREO"
    fi
    paso "python3 webex.py salas"
    pausa "Captura F03"
    # Se elige solo el espacio cuyo nombre contiene "DevOps" (o el primero que haya).
    SALA=$(python3 - <<'EOF'
import webex
try:
    salas = webex.listar_salas()
except webex.ErrorWebex:
    salas = []
elegidas = [s for s in salas if "devops" in s.get("title", "").lower()] or salas
print(elegidas[0]["id"] if elegidas else "")
EOF
)
    if [ -z "$SALA" ]; then
        printf 'Pega el ID del espacio de Webex: '
        read -r SALA
    fi
    python3 - "$SALA" <<'EOF'
import re, sys
ruta = ".env"
texto = open(ruta, encoding="utf-8").read()
texto = re.sub(r"(?m)^WEBEX_ROOM_ID=.*$", "WEBEX_ROOM_ID=" + sys.argv[1].strip(), texto)
open(ruta, "w", encoding="utf-8").write(texto)
print("Espacio de Webex guardado en .env")
EOF
    clear
    paso "python3 webex.py prueba"
    pausa "Capturas F04 (terminal) y F05 (app de Webex)"
    ;;
2)
    clear
    paso "python3 api_local/app.py > reportes/api_local.log 2>&1 &"
    sleep 3
    paso "python3 inventario.py --webex"
    pausa "Capturas F06 y F07 (Webex)"
    paso "CISCO_PASSWORD=incorrecta python3 inventario.py --webex"
    pausa "Captura F08"
    ;;
router)
    clear
    echo "Datos del router (sandbox Cisco Catalyst 8000 Always-On o CSR1000v local)"
    printf 'Host del router: '; read -r HOST
    printf 'Usuario: '; read -r USUARIO
    printf 'Contraseña (no se mostrará): '; read -rs CLAVE; echo
    python3 - "$HOST" "$USUARIO" "$CLAVE" <<'EOF'
import re, sys
host, usuario, clave = (x.strip() for x in sys.argv[1:4])
ruta = ".env"
texto = open(ruta, encoding="utf-8").read()
for clave_env, valor in (("ROUTER_HOST", host), ("ROUTER_USER", usuario), ("ROUTER_PASSWORD", clave)):
    texto = re.sub(r"(?m)^{}=.*$".format(clave_env), lambda m: clave_env + "=" + valor, texto)
open(ruta, "w", encoding="utf-8").write(texto)
linea = "CSR1kv ansible_user={} ansible_password={} ansible_host={}\n".format(usuario, clave, host)
open("ansible/hosts", "w", encoding="utf-8").write(linea)
print("Datos guardados en .env y ansible/hosts")
EOF
    chmod 600 .env ansible/hosts
    clear
    paso "python3 -c \"import socket; [print('Puerto', p, 'abierto' if socket.create_connection(('$HOST', p), 5) else '') for p in (22, 443, 830)]\""
    pausa "Captura F09 (conectividad con el router)"
    ;;
4)
    clear
    paso "python3 automatizar_router.py estado"
    pausa "Captura F12"
    paso "python3 automatizar_router.py configurar --loopback 679 --ip 10.67.99.1 --mascara 255.255.255.255 --descripcion 'IDAT-679901 RESTCONF' --webex"
    pausa "Capturas F13 y F14"
    paso "python3 automatizar_router.py configurar --loopback 680 --ip 10.67.300.1"
    pausa "Captura F15 (validación del payload)"
    ;;
5)
    clear
    paso "python3 automatizar_router.py netconf"
    pausa "Captura F17"
    paso "python3 automatizar_router.py netconf --interfaz Loopback679 --descripcion 'IDAT-679901 NETCONF'"
    pausa "Captura F18"
    paso "python3 automatizar_router.py revertir --loopback 679 --webex"
    paso "ls -l reportes/ | tail -n 6"
    pausa "Captura F16 (reversión y reportes)"
    ;;
6)
    clear
    cd ansible || exit 1
    # El Ansible 2.9 de la DEVASC trae paramiko 2.7, que no acepta las llaves SSH de los
    # equipos IOS XE 17.x. Se usa un paramiko moderno instalado aparte (pip --target).
    [ -d "$HOME/.ansible-ssh" ] || pip install -q --target "$HOME/.ansible-ssh" "paramiko==3.4.0"
    export PYTHONPATH="$HOME/.ansible-ssh" PYTHONWARNINGS=ignore
    paso "cat ansible.cfg"
    paso "ansible --version | head -n 3"
    paso "ls -l hosts"
    pausa "Captura F19"
    paso "ansible-playbook 01_respaldo_router.yaml"
    paso "ls -l backups/"
    pausa "Captura F20"
    paso "ansible-playbook 02_configurar_router.yaml"
    paso "cat ios_configurations/verificacion_CSR1kv.txt"
    pausa "Captura F21"
    paso "ansible-playbook 03_estado_router.yaml"
    pausa "Captura F22"
    paso "ansible-playbook 04_limpieza_router.yaml"
    ;;
7)
    clear
    paso "pip3 install -q -r requirements-dev.txt"
    paso "python3 -m unittest discover -s tests -v"
    paso "flake8 --max-line-length=120 --exclude=venv . && echo 'flake8: sin errores'"
    paso "bandit -q -r . -x ./tests,./venv -ll && echo 'bandit: sin hallazgos'"
    pausa "Captura F23"
    ;;
8)
    clear
    paso "docker build --target pruebas -t inventario-red:pruebas ."
    pausa "Captura F24"
    paso "docker build --target final -t inventario-red:1.0 ."
    paso "docker images inventario-red"
    pausa "Captura F25"
    paso "docker run --rm --network host --env-file .env inventario-red:1.0 --fuente auto --webex"
    pausa "Captura F26"
    paso "docker run --rm --entrypoint whoami inventario-red:1.0"
    paso "docker run --rm --entrypoint ls inventario-red:1.0 -la"
    pausa "Captura F27"
    ;;
jenkins)
    clear
    # seccomp=unconfined: el Docker 19.03 de la DEVASC bloquea la llamada clone3 que usan
    # las imágenes modernas (Java no podría crear hilos). Solo para este laboratorio.
    paso "docker run -d -u root -p 8080:8080 --security-opt seccomp=unconfined -v jenkins-data:/var/jenkins_home -v \$(which docker):/usr/bin/docker -v /var/run/docker.sock:/var/run/docker.sock --name jenkins_server jenkins/jenkins:lts"
    echo "Esperando a que Jenkins arranque (puede tardar varios minutos)..."
    until docker exec jenkins_server test -f /var/jenkins_home/secrets/initialAdminPassword 2>/dev/null; do sleep 10; printf "."; done; echo
    paso "docker ps --filter name=jenkins_server"
    echo; echo "Clave inicial de Jenkins (doble clic sobre ella y Ctrl+Shift+C para copiarla):"
    docker exec jenkins_server cat /var/jenkins_home/secrets/initialAdminPassword
    ;;
10)
    clear
    paso "git add ."
    paso "git status --short"
    paso "git commit -m 'Proyecto final: RESTCONF, NETCONF, Ansible, Webex, Docker y Jenkins'"
    paso "git checkout main 2>/dev/null || git checkout master"
    paso "git merge feature/proyecto-final"
    paso "git push origin HEAD"
    paso "git log --oneline --graph | head -n 6"
    pausa "Captura F32"
    ;;
*)
    echo "Uso: bash scripts/demo.sh <0|1|2|router|4|5|6|7|8|jenkins|10>"
    ;;
esac
