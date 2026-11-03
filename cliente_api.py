"""Cliente REST para consultar el inventario de dispositivos de red."""

import logging

import requests
import urllib3

from config import RUTA_DISPOSITIVOS, RUTA_TOKEN, TIMEOUT

log = logging.getLogger(__name__)


class ErrorAPI(Exception):
    """Error controlado al consumir una API de inventario."""


def obtener_token(fuente):
    """Pide un token con autenticación básica (POST .../auth/token)."""
    if not fuente["clave"]:
        raise ErrorAPI("Falta la contraseña de {} en el archivo .env".format(fuente["nombre"]))
    if not fuente["verificar_ssl"]:
        # Solo para el sandbox público de Cisco, que se usa con fines de laboratorio.
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    url = fuente["url"] + RUTA_TOKEN
    try:
        respuesta = requests.post(
            url,
            auth=(fuente["usuario"], fuente["clave"]),
            headers={"Content-Type": "application/json"},
            verify=fuente["verificar_ssl"],
            timeout=TIMEOUT,
        )
    except requests.exceptions.RequestException as error:
        raise ErrorAPI("No se pudo conectar a {}: {}".format(url, error)) from error
    if respuesta.status_code != 200:
        raise ErrorAPI("Autenticación rechazada (HTTP {})".format(respuesta.status_code))
    token = respuesta.json().get("Token")
    if not token:
        raise ErrorAPI("La respuesta no contiene el campo 'Token'")
    log.info("Token obtenido de %s", fuente["nombre"])
    return token


def obtener_dispositivos(fuente, token, filtros=None):
    """Consulta el inventario (GET .../network-device) con el token."""
    url = fuente["url"] + RUTA_DISPOSITIVOS
    try:
        respuesta = requests.get(
            url,
            headers={"X-Auth-Token": token, "Accept": "application/json"},
            params=filtros or {},
            verify=fuente["verificar_ssl"],
            timeout=TIMEOUT,
        )
    except requests.exceptions.RequestException as error:
        raise ErrorAPI("No se pudo consultar {}: {}".format(url, error)) from error
    if respuesta.status_code != 200:
        raise ErrorAPI("Consulta rechazada (HTTP {})".format(respuesta.status_code))
    dispositivos = respuesta.json().get("response", [])
    log.info("%d dispositivos recibidos de %s", len(dispositivos), fuente["nombre"])
    return dispositivos


def consultar_inventario(fuentes, filtros=None):
    """Prueba cada fuente en orden y devuelve la primera que responda.

    Retorna (nombre_de_la_fuente, lista_de_dispositivos).
    """
    errores = []
    for fuente in fuentes:
        try:
            token = obtener_token(fuente)
            return fuente["nombre"], obtener_dispositivos(fuente, token, filtros)
        except ErrorAPI as error:
            log.warning("%s no disponible: %s", fuente["nombre"], error)
            errores.append("{}: {}".format(fuente["nombre"], error))
    raise ErrorAPI("Ninguna fuente respondió -> " + " | ".join(errores))
