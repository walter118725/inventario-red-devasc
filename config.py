"""Configuración del proyecto.

Las credenciales NO se escriben en el código: se leen de un archivo .env
(protegido con permisos 600 en Linux) o de variables de entorno.
"""

import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
ARCHIVO_ENV = RAIZ / ".env"


def cargar_env(ruta=ARCHIVO_ENV):
    """Carga pares CLAVE=valor del archivo .env sin librerías externas.

    Las variables que ya existen en el entorno tienen prioridad.
    """
    if not Path(ruta).exists():
        return
    with open(ruta, encoding="utf-8") as archivo:
        for linea in archivo:
            linea = linea.strip()
            if not linea or linea.startswith("#") or "=" not in linea:
                continue
            clave, valor = linea.split("=", 1)
            os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))


def _bool(valor):
    return str(valor).strip().lower() in ("1", "true", "si", "sí", "yes")


cargar_env()

# --- Fuente 1: sandbox Always-On de Cisco Catalyst Center (DevNet) ---
CISCO = {
    "nombre": "Cisco Catalyst Center (sandbox DevNet)",
    "url": os.getenv("CISCO_URL", "https://sandboxdnac.cisco.com"),
    "usuario": os.getenv("CISCO_USER", "devnetuser"),
    "clave": os.getenv("CISCO_PASSWORD", ""),
    "verificar_ssl": _bool(os.getenv("CISCO_VERIFY_SSL", "false")),
}

# --- Fuente 2 (respaldo): API REST local en la VM DEVASC ---
LOCAL = {
    "nombre": "API local de respaldo (Flask)",
    "url": os.getenv("LOCAL_API_URL", "http://127.0.0.1:5000"),
    "usuario": os.getenv("LOCAL_API_USER", "admin"),
    "clave": os.getenv("LOCAL_API_PASSWORD", "devasc123"),
    "verificar_ssl": True,
}

RUTA_TOKEN = "/dna/system/api/v1/auth/token"
RUTA_DISPOSITIVOS = "/dna/intent/api/v1/network-device"
TIMEOUT = int(os.getenv("TIMEOUT_SEGUNDOS", "10"))
CARPETA_REPORTES = RAIZ / "reportes"
