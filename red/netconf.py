"""Operaciones NETCONF (puerto 830, XML sobre SSH) en routers Cisco IOS XE.

NETCONF trabaja con datastores (running, candidate...) y permite bloquear el
datastore (lock) mientras se edita, para que nadie más lo cambie a la vez.
"""

import logging
from xml.sax.saxutils import escape

from defusedxml import ElementTree

log = logging.getLogger(__name__)

NS_INTERFACES = "urn:ietf:params:xml:ns:yang:ietf-interfaces"
NS_NETCONF = "urn:ietf:params:xml:ns:netconf:base:1.0"
FILTRO_INTERFACES = '<interfaces xmlns="{}"/>'.format(NS_INTERFACES)


class ErrorNetconf(Exception):
    """Error controlado al usar NETCONF."""


def conectar(host, usuario, clave, puerto=830, timeout=30):
    """Abre la sesión NETCONF (se importa ncclient aquí para no exigirlo en las pruebas)."""
    from ncclient import manager
    from ncclient.transport.errors import SSHError, AuthenticationError
    try:
        return manager.connect(host=host, port=puerto, username=usuario, password=clave,
                               hostkey_verify=False, device_params={"name": "csr"},
                               allow_agent=False, look_for_keys=False, timeout=timeout)
    except (SSHError, AuthenticationError, OSError) as error:
        raise ErrorNetconf("No se pudo abrir NETCONF en {}:{}: {}".format(host, puerto, error)) from error


def config_interfaces(sesion):
    """get-config del datastore running, filtrado solo a las interfaces (filtro subtree)."""
    respuesta = sesion.get_config(source="running", filter=("subtree", FILTRO_INTERFACES))
    return respuesta.data_xml


def extraer_interfaces(xml):
    """Convierte la respuesta XML en una lista de diccionarios."""
    raiz = ElementTree.fromstring(xml.encode("utf-8") if isinstance(xml, str) else xml)
    ns = {"if": NS_INTERFACES}
    interfaces = []
    for nodo in raiz.iter("{%s}interface" % NS_INTERFACES):
        interfaces.append({
            "nombre": nodo.findtext("if:name", default="", namespaces=ns),
            "descripcion": nodo.findtext("if:description", default="", namespaces=ns),
            "habilitada": nodo.findtext("if:enabled", default="true", namespaces=ns) == "true",
        })
    return interfaces


def xml_descripcion(interfaz, descripcion):
    """Arma el <config> para cambiar la descripción de una interfaz."""
    return (
        '<config xmlns="{nc}"><interfaces xmlns="{ns}"><interface>'
        "<name>{nombre}</name><description>{desc}</description>"
        "</interface></interfaces></config>"
    ).format(nc=NS_NETCONF, ns=NS_INTERFACES, nombre=escape(interfaz), desc=escape(descripcion))


def cambiar_descripcion(sesion, interfaz, descripcion):
    """edit-config con lock/unlock del datastore running."""
    from ncclient.operations import RPCError
    try:
        with sesion.locked(target="running"):
            log.info("Datastore running bloqueado (lock)")
            sesion.edit_config(target="running", config=xml_descripcion(interfaz, descripcion))
            log.info("edit-config aplicado en %s", interfaz)
    except RPCError as error:
        raise ErrorNetconf("El router rechazó el edit-config: {}".format(error.message or error.tag)) from error
    log.info("Datastore running liberado (unlock)")
