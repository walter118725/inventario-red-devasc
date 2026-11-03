# Automatización de inventario de red con API REST

Proyecto de la evaluación parcial de **DevOps: Fundamentos** (IDAT, VII ciclo).

Consulta el inventario de dispositivos de red mediante una **API REST** (Cisco Catalyst
Center del sandbox DevNet), procesa los datos con **Python**, genera reportes y se
versiona con **Git/GitHub**. Si el sandbox de Cisco no responde, usa una API local de
respaldo (Flask) con el mismo contrato, para que la demostración nunca falle.

## Integrantes
- Joel Anderson Machaca Nina
- Maricielo Fernanda Ochoa Garcia
- Walter Malpartida Soto

## Arquitectura

```
                    ┌──────────────────────────────────────┐
                    │ 1) Cisco Catalyst Center (sandbox)   │
 inventario.py ───► │    https://sandboxdnac.cisco.com     │
   │  token + GET   └──────────────────────────────────────┘
   │                         si falla ▼
   │                ┌──────────────────────────────────────┐
   └──────────────► │ 2) API local Flask (127.0.0.1:5000)  │
                    │    datos/dispositivos.json           │
                    └──────────────────────────────────────┘
   procesamiento.py → resumen y alertas
   reportes_inventario.py → reportes/*.csv, *.json, *.txt
```

## Estructura

| Archivo | Función |
|---|---|
| `inventario.py` | Programa principal (argumentos, flujo, salida) |
| `config.py` | Lee la configuración y las credenciales desde `.env` |
| `cliente_api.py` | Token (POST) e inventario (GET), con respaldo automático |
| `procesamiento.py` | Normaliza datos, totales y alertas |
| `reportes_inventario.py` | Reportes CSV, JSON y TXT |
| `api_local/app.py` | API REST de respaldo en Flask |
| `datos/dispositivos.json` | Inventario que sirve la API local |
| `tests/test_procesamiento.py` | Pruebas unitarias con `unittest` |
| `scripts/ejecutar.sh` | Prepara el entorno y ejecuta todo |

## Uso rápido (VM DEVASC)

```bash
chmod +x scripts/ejecutar.sh
./scripts/ejecutar.sh          # auto: Cisco y, si falla, la API local
./scripts/ejecutar.sh local    # solo la API local
```

Manual:

```bash
python3 -m venv venv && source venv/bin/activate
pip3 install -r requirements.txt
cp .env.example .env && chmod 600 .env
python3 api_local/app.py &                 # API de respaldo
python3 inventario.py --familia Routers    # consulta filtrada
python3 -m unittest discover -s tests -v   # pruebas
```

## Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| POST | `/dna/system/api/v1/auth/token` | Autenticación básica; devuelve `{"Token": "..."}` |
| GET | `/dna/intent/api/v1/network-device` | Inventario; cabecera `X-Auth-Token` |
| GET | `/dna/intent/api/v1/network-device/count` | Cantidad de equipos (solo API local) |

## Seguridad
- Las credenciales van en `.env` (permisos `600`) y `.gitignore` evita subirlo a GitHub.
- `CISCO_VERIFY_SSL=false` se usa solo con el sandbox público de laboratorio, igual que
  en los laboratorios de Cisco DevNet; en producción debe ser `true`.
