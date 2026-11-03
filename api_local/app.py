"""API REST local de inventario (respaldo del sandbox de Cisco).

Imita el mismo contrato que Cisco Catalyst Center (antes DNA Center):
  - POST /dna/system/api/v1/auth/token        -> devuelve {"Token": "..."}
  - GET  /dna/intent/api/v1/network-device    -> devuelve {"response": [...]}
  - GET  /dna/intent/api/v1/network-device/count

Así el cliente (inventario.py) usa exactamente el mismo código contra
Cisco o contra esta API; solo cambia la URL base.

Ejecución:  python3 api_local/app.py   (escucha en http://127.0.0.1:5000)
"""

import json
import os
import secrets
import sys
from pathlib import Path

from flask import Flask, jsonify, request

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from config import cargar_env  # noqa: E402

cargar_env()

ARCHIVO_DATOS = RAIZ / "datos" / "dispositivos.json"
USUARIO = os.getenv("LOCAL_API_USER", "admin")
CLAVE = os.getenv("LOCAL_API_PASSWORD", "devasc123")

app = Flask(__name__)
TOKENS_VALIDOS = set()


def leer_dispositivos():
    """Lee el inventario desde el archivo JSON."""
    with open(ARCHIVO_DATOS, encoding="utf-8") as archivo:
        return json.load(archivo)


def token_valido():
    """Verifica la cabecera X-Auth-Token, igual que Catalyst Center."""
    return request.headers.get("X-Auth-Token") in TOKENS_VALIDOS


@app.route("/dna/system/api/v1/auth/token", methods=["POST"])
def obtener_token():
    auth = request.authorization
    if not auth or auth.username != USUARIO or auth.password != CLAVE:
        return jsonify({"error": "Credenciales invalidas"}), 401
    token = secrets.token_hex(24)
    TOKENS_VALIDOS.add(token)
    return jsonify({"Token": token})


@app.route("/dna/intent/api/v1/network-device", methods=["GET"])
def listar_dispositivos():
    if not token_valido():
        return jsonify({"error": "Token ausente o invalido"}), 401
    dispositivos = leer_dispositivos()
    # Filtros opcionales por query string, p. ej. ?family=Routers
    for campo in ("family", "hostname", "reachabilityStatus", "role"):
        valor = request.args.get(campo)
        if valor:
            dispositivos = [d for d in dispositivos if d.get(campo) == valor]
    return jsonify({"response": dispositivos, "version": "1.0"})


@app.route("/dna/intent/api/v1/network-device/count", methods=["GET"])
def contar_dispositivos():
    if not token_valido():
        return jsonify({"error": "Token ausente o invalido"}), 401
    return jsonify({"response": len(leer_dispositivos()), "version": "1.0"})


if __name__ == "__main__":
    puerto = int(os.getenv("LOCAL_API_PORT", "5000"))
    app.run(host="127.0.0.1", port=puerto, debug=False)
