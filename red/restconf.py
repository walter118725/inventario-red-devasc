"""Cliente RESTCONF para routers Cisco IOS XE (modelo YANG ietf-interfaces).

RESTCONF es una API REST sobre HTTPS basada en modelos YANG:
  GET    /restconf/data/ietf-interfaces:interfaces                  -> leer
  PUT    /restconf/data/ietf-interfaces:interfaces/interface=<nombre> -> crear/reemplazar
  DELETE /restconf/data/ietf-interfaces:interfaces/interface=<nombre> -> eliminar
"""

import ipaddress
import logging
import re

import requests
import urllib3

log = logging.getLogger(__name__)

TIPO_LOOPBACK = "iana-if-type:softwareLoopback"
CABECERAS = {"Accept": "application/yang-data+json", "Content-Type": "application/yang-data+json"}


class ErrorRestconf(Exception):
    """Error controlado al usar RESTCONF."""


class ErrorPayload(ErrorRestconf):
    """El payload no pasó la validación y no se envió al router."""


class ClienteRestconf:
    """Encapsula la conexión RESTCONF con un router IOS XE."""

    def __init__(self, host, usuario, clave, puerto=443, verificar_ssl=False, timeout=10):
        if not clave:
            raise ErrorRestconf("Falta ROUTER_PASSWORD en el archivo .env")
        self.base = "https://{}:{}/restconf/data".format(host, puerto)
        self.auth = (usuario, clave)
        self.verificar_ssl = verificar_ssl
        self.timeout = timeout
        if not verificar_ssl:
            # El CSR1000v del laboratorio usa un certificado autofirmado.
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    def _solicitar(self, metodo, ruta, payload=None):
        url = "{}/{}".format(self.base, ruta)
        try:
            respuesta = requests.request(metodo, url, auth=self.auth, headers=CABECERAS, json=payload,
                                         verify=self.verificar_ssl, timeout=self.timeout)
        except requests.exceptions.RequestException as error:
            raise ErrorRestconf("No se pudo conectar a {}: {}".format(url, error)) from error
        if respuesta.status_code == 401:
            raise ErrorRestconf("Usuario o clave del router incorrectos (HTTP 401)")
        if respuesta.status_code == 404 and metodo == "GET":
            return None
        if respuesta.status_code >= 400:
            raise ErrorRestconf("{} {} rechazado (HTTP {}): {}".format(
                metodo, ruta, respuesta.status_code, respuesta.text[:300]))
        log.info("RESTCONF %s %s -> HTTP %s", metodo, ruta, respuesta.status_code)
        return respuesta.json() if respuesta.text.strip() else None

    def hostname(self):
        datos = self._solicitar("GET", "Cisco-IOS-XE-native:native/hostname") or {}
        return datos.get("Cisco-IOS-XE-native:hostname", "desconocido")

    def interfaces(self):
        """Devuelve la configuración de todas las interfaces como lista de diccionarios."""
        datos = self._solicitar("GET", "ietf-interfaces:interfaces") or {}
        return datos.get("ietf-interfaces:interfaces", {}).get("interface", [])

    def aplicar_interfaz(self, payload):
        """Crea o reemplaza una interfaz (PUT es idempotente)."""
        errores = validar_payload(payload)
        if errores:
            raise ErrorPayload("Payload inválido: " + "; ".join(errores))
        nombre = payload["ietf-interfaces:interface"]["name"]
        self._solicitar("PUT", "ietf-interfaces:interfaces/interface=" + nombre, payload)

    def eliminar_interfaz(self, nombre):
        self._solicitar("DELETE", "ietf-interfaces:interfaces/interface=" + nombre)


def payload_loopback(numero, ip, mascara, descripcion):
    """Arma el cuerpo JSON (modelo ietf-interfaces) de una interfaz Loopback."""
    return {
        "ietf-interfaces:interface": {
            "name": "Loopback{}".format(numero),
            "description": descripcion,
            "type": TIPO_LOOPBACK,
            "enabled": True,
            "ietf-ip:ipv4": {"address": [{"ip": ip, "netmask": mascara}]},
        }
    }


def validar_payload(payload):
    """Valida el payload ANTES de enviarlo al router. Devuelve la lista de errores."""
    errores = []
    interfaz = payload.get("ietf-interfaces:interface") if isinstance(payload, dict) else None
    if not isinstance(interfaz, dict):
        return ["falta la clave 'ietf-interfaces:interface'"]
    nombre = interfaz.get("name", "")
    if not re.fullmatch(r"Loopback([0-9]|[1-9][0-9]{1,3})", nombre):
        errores.append("nombre de interfaz no permitido: '{}' (solo Loopback0-9999)".format(nombre))
    if interfaz.get("type") != TIPO_LOOPBACK:
        errores.append("el tipo debe ser " + TIPO_LOOPBACK)
    if len(interfaz.get("description", "")) > 200:
        errores.append("la descripción supera 200 caracteres")
    direcciones = interfaz.get("ietf-ip:ipv4", {}).get("address", [])
    if not direcciones:
        errores.append("falta la dirección IPv4")
    for direccion in direcciones:
        try:
            ipaddress.IPv4Network("{}/{}".format(direccion.get("ip"), direccion.get("netmask")), strict=False)
        except (ValueError, TypeError):
            errores.append("IP o máscara inválida: {} {}".format(direccion.get("ip"), direccion.get("netmask")))
    return errores


def resumir_interfaces(interfaces):
    """Reduce cada interfaz a {nombre: {descripcion, habilitada, ipv4}} para comparar."""
    resumen = {}
    for interfaz in interfaces:
        direcciones = interfaz.get("ietf-ip:ipv4", {}).get("address", [])
        resumen[interfaz["name"]] = {
            "descripcion": interfaz.get("description", ""),
            "habilitada": interfaz.get("enabled", True),
            "ipv4": ["{}/{}".format(d.get("ip"), d.get("netmask")) for d in direcciones],
        }
    return resumen


def comparar(antes, despues):
    """Compara dos resúmenes de interfaces (antes y después de un cambio)."""
    return {
        "agregadas": sorted(set(despues) - set(antes)),
        "eliminadas": sorted(set(antes) - set(despues)),
        "modificadas": sorted(n for n in set(antes) & set(despues) if antes[n] != despues[n]),
    }
