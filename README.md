# Automatización de inventario y configuración de red Cisco

Proyecto final de **DevOps: Fundamentos** (IDAT, VII ciclo).

Automatiza el **monitoreo** y la **configuración** de una infraestructura de red Cisco:

| Necesidad | Solución | Archivo |
|---|---|---|
| Consultar el estado de la red por API | Cisco Catalyst Center (DNA Center) con respaldo automático a una API local | `inventario.py`, `cliente_api.py` |
| Cambiar la configuración del router | **RESTCONF** (crear y eliminar Loopback con verificación antes/después) | `automatizar_router.py`, `red/restconf.py` |
| Operaciones basadas en modelos | **NETCONF** con filtro subtree y bloqueo del datastore (lock) | `red/netconf.py` |
| Configuración y respaldo masivo | **Ansible** (respaldo, configuración estándar con validación, estado) | `ansible/` |
| Colaboración | **Cisco Webex**: el programa publica resúmenes, alertas y cambios | `webex.py` |
| Aplicación contenerizada | **Docker** multistage con usuario sin privilegios | `Dockerfile` |
| Integración y despliegue continuo | **Jenkins**: pruebas, análisis estático, construcción, escaneo y despliegue | `Jenkinsfile` |
| Calidad | 16 pruebas con `unittest`, `flake8` y `bandit` | `tests/` |

## Integrantes
- Joel Anderson Machaca Nina
- Maricielo Fernanda Ochoa Garcia
- Walter Malpartida Soto

## Arquitectura

```
                        ┌──────────────── Jenkins (CI/CD) ────────────────┐
  GitHub ──checkout──►  │ pruebas+flake8+bandit → build → Trivy → deploy  │
                        └───────────────────────┬─────────────────────────┘
                                                ▼
                          contenedor inventario-red (Docker)
                                                │
       ┌────────────────────────┬───────────────┴──────────┬────────────────────┐
       ▼                        ▼                          ▼                    ▼
 Catalyst Center API     API local (Flask)        Equipo IOS XE*          Webex API
 (inventario, HTTPS)     (respaldo)               RESTCONF :443           (mensajes al
                                                  NETCONF  :830            espacio del grupo)
                                                  SSH/Ansible :22
```
\* Probado con un switch **Catalyst 9300 real** (IOS XE 17) del Cisco DevNet Sandbox, alcanzado por VPN.
El mismo código funciona con el CSR1000v del laboratorio: solo cambian los datos de `ROUTER_*` en `.env`.

## Uso rápido (VM DEVASC)

```bash
python3 -m venv venv && source venv/bin/activate
pip3 install -r requirements.txt
cp .env.example .env && chmod 600 .env        # completar IP del router y token de Webex

python3 api_local/app.py &                     # API de respaldo
python3 inventario.py --webex                  # inventario + aviso en Webex

python3 automatizar_router.py estado           # RESTCONF: interfaces del router
python3 automatizar_router.py configurar --loopback 679 --ip 10.67.99.1 --mascara 255.255.255.255 --webex
python3 automatizar_router.py netconf --interfaz Loopback679 --descripcion "IDAT-679901 NETCONF"
python3 automatizar_router.py revertir --loopback 679 --webex

cd ansible && cp hosts.example hosts && chmod 600 hosts
ansible-playbook 01_respaldo_router.yaml
ansible-playbook 02_configurar_router.yaml
ansible-playbook 03_estado_router.yaml
ansible-playbook 04_limpieza_router.yaml        # deja el equipo compartido como estaba

docker build --target pruebas -t inventario-red:pruebas .   # CI local
docker build --target final -t inventario-red:1.0 .
docker run --rm --network host --env-file .env inventario-red:1.0 --fuente auto --webex

bash scripts/demo.sh jenkins                   # levanta Jenkins en un contenedor
bash scripts/configurar_jenkins.sh             # crea la credencial y el job (configuración como código)
```

## Seguridad
- Credenciales solo en `.env` (permisos `600`) y en `ansible/hosts`; ambos están en `.gitignore`.
- `.dockerignore` impide que el `.env` entre a la imagen; se pasa en tiempo de ejecución con `--env-file`.
- En Jenkins las credenciales se guardan como *Secret file* (`inventario-env`).
- La imagen final corre con un usuario sin privilegios (`automatizador`) y no incluye herramientas de prueba.
- Los payloads RESTCONF se validan antes de enviarse; NETCONF bloquea el datastore mientras edita.
- `VERIFY_SSL=false` solo con los equipos de laboratorio (certificados autofirmados); en producción debe ser `true`.
