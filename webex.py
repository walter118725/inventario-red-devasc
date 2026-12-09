#!/usr/bin/env python3
"""Integración con la API REST de Cisco Webex.

Envía al espacio del equipo de red los resúmenes del inventario y los
resultados de los cambios de configuración.

Uso desde la terminal:
  python3 webex.py salas          # lista los espacios donde está el bot (para obtener el roomId)
  python3 webex.py crear-espacio CORREO   # el bot crea "Equipo de Red - DevOps" y agrega a CORREO
  python3 webex.py prueba         # envía un mensaje de prueba al espacio de WEBEX_ROOM_ID
"""

import logging
import sys

import requests

import config

API = "https://webexapis.com/v1"
LIMITE_MENSAJE = 7000  # Webex acepta hasta 7439 caracteres por mensaje

log = logging.getLogger(__name__)


class ErrorWebex(Exception):
    """Error controlado al usar la API de Webex."""


def _cabeceras(token):
    if not token:
        raise ErrorWebex("Falta WEBEX_TOKEN en el archivo .env")
    return {"Authorization": "Bearer " + token, "Content-Type": "application/json"}


def _revisar(respuesta, accion):
    if respuesta.status_code == 401:
        raise ErrorWebex("Token de Webex inválido o vencido (HTTP 401)")
    if respuesta.status_code >= 400:
        raise ErrorWebex("{} rechazado por Webex (HTTP {}): {}".format(
            accion, respuesta.status_code, respuesta.text[:200]))
    return respuesta.json()


def listar_salas(token=None):
    """GET /rooms: devuelve los espacios donde está el bot o el usuario."""
    try:
        respuesta = requests.get(API + "/rooms", headers=_cabeceras(token or config.WEBEX["token"]),
                                 params={"max": 50}, timeout=config.TIMEOUT)
    except requests.exceptions.RequestException as error:
        raise ErrorWebex("No se pudo conectar a Webex: {}".format(error)) from error
    return _revisar(respuesta, "Consulta de espacios").get("items", [])


def crear_espacio(titulo, correo, token=None):
    """POST /rooms y POST /memberships: el bot crea un espacio y agrega a una persona."""
    token = token or config.WEBEX["token"]
    try:
        respuesta = requests.post(API + "/rooms", headers=_cabeceras(token),
                                  json={"title": titulo}, timeout=config.TIMEOUT)
        sala = _revisar(respuesta, "Creación del espacio")
        respuesta = requests.post(API + "/memberships", headers=_cabeceras(token),
                                  json={"roomId": sala["id"], "personEmail": correo},
                                  timeout=config.TIMEOUT)
        _revisar(respuesta, "Invitación al espacio")
    except requests.exceptions.RequestException as error:
        raise ErrorWebex("No se pudo conectar a Webex: {}".format(error)) from error
    return sala


def enviar_mensaje(markdown, token=None, sala=None):
    """POST /messages: publica un mensaje en formato Markdown en el espacio."""
    sala = sala or config.WEBEX["sala"]
    if not sala:
        raise ErrorWebex("Falta WEBEX_ROOM_ID en el archivo .env")
    cuerpo = {"roomId": sala, "markdown": recortar(markdown)}
    try:
        respuesta = requests.post(API + "/messages", headers=_cabeceras(token or config.WEBEX["token"]),
                                  json=cuerpo, timeout=config.TIMEOUT)
    except requests.exceptions.RequestException as error:
        raise ErrorWebex("No se pudo conectar a Webex: {}".format(error)) from error
    datos = _revisar(respuesta, "Envío de mensaje")
    log.info("Mensaje enviado a Webex (id %s)", datos.get("id", "?")[:16])
    return datos


def recortar(texto, limite=LIMITE_MENSAJE):
    """Evita que Webex rechace el mensaje por ser demasiado largo."""
    if len(texto) <= limite:
        return texto
    return texto[:limite - 30] + "\n\n_(mensaje recortado)_"


def mensaje_inventario(fuente, resumen, alertas):
    """Arma el mensaje Markdown con el resumen del inventario."""
    lineas = [
        "### 📡 Inventario de red automatizado",
        "**Fuente:** {}  ".format(fuente),
        "**Total de dispositivos:** {}".format(resumen["total"]),
        "",
        "**Por estado:** " + ", ".join("{} {}".format(v, k) for k, v in sorted(resumen["por_estado"].items())),
        "**Por familia:** " + ", ".join("{} {}".format(v, k) for k, v in sorted(resumen["por_familia"].items())),
        "",
    ]
    if alertas:
        lineas.append("**⚠️ Alertas ({}):**".format(len(alertas)))
        lineas += ["- `{}` ({}): {}".format(a["hostname"], a["ip"], a["motivo"]) for a in alertas]
    else:
        lineas.append("✅ Sin alertas: todos los equipos operan con normalidad.")
    return "\n".join(lineas)


def mensaje_cambio(reporte):
    """Arma el mensaje Markdown con el resultado de un cambio de configuración."""
    estado = "✅ Cambio verificado" if reporte["verificado"] else "❌ Cambio NO verificado"
    lineas = [
        "### 🔧 Cambio de configuración en {}".format(reporte["router"]),
        "**Operación:** {}  ".format(reporte["operacion"]),
        "**Resultado:** {}".format(estado),
    ]
    dif = reporte["diferencias"]
    for clave, titulo in (("agregadas", "Interfaces agregadas"), ("eliminadas", "Interfaces eliminadas"),
                          ("modificadas", "Interfaces modificadas")):
        if dif.get(clave):
            lineas.append("- **{}:** {}".format(titulo, ", ".join(dif[clave])))
    return "\n".join(lineas)


def main(argv):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    orden = argv[1] if len(argv) > 1 else "salas"
    try:
        if orden == "salas":
            salas = listar_salas()
            if not salas:
                print("El bot no está en ningún espacio. Agrégalo a un espacio desde la app de Webex.")
            for sala in salas:
                print("{:<40} {}".format(sala.get("title", "")[:40], sala["id"]))
        elif orden == "crear-espacio" and len(argv) > 2:
            sala = crear_espacio("Equipo de Red - DevOps", argv[2])
            print("Espacio creado: {}  {}".format(sala.get("title"), sala["id"]))
        elif orden == "prueba":
            enviar_mensaje("✅ **Prueba de integración**: el proyecto de automatización ya se comunica con Webex.")
            print("Mensaje de prueba enviado.")
        else:
            print(__doc__)
            return 2
    except ErrorWebex as error:
        log.error(error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
