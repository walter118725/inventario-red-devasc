#!/usr/bin/env python3
"""Automatización del router CSR1000v con RESTCONF y NETCONF.

Cada cambio sigue el flujo: estado ANTES -> validar payload -> aplicar ->
estado DESPUÉS -> comparar -> reporte JSON/TXT -> aviso en Webex.

Uso:
  python3 automatizar_router.py estado
  python3 automatizar_router.py configurar --loopback 100 --ip 10.100.100.1 --mascara 255.255.255.0
  python3 automatizar_router.py revertir --loopback 100
  python3 automatizar_router.py netconf
  python3 automatizar_router.py netconf --interfaz GigabitEthernet1 --descripcion "Enlace a DEVASC"
  (agrega --webex para avisar al espacio del equipo)
"""

import argparse
import json
import logging
import sys
from datetime import datetime

import config
from red import netconf
from red.restconf import ClienteRestconf, ErrorPayload, ErrorRestconf, comparar, payload_loopback, resumir_interfaces
from webex import ErrorWebex, enviar_mensaje, mensaje_cambio

log = logging.getLogger("automatizar_router")


def configurar_logs():
    config.CARPETA_REPORTES.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(config.CARPETA_REPORTES / "router.log", encoding="utf-8"),
                  logging.StreamHandler(sys.stdout)],
    )
    logging.getLogger("ncclient").setLevel(logging.WARNING)


def leer_argumentos(argv=None):
    parser = argparse.ArgumentParser(description="Automatización del router IOS XE (RESTCONF / NETCONF)")
    sub = parser.add_subparsers(dest="orden", required=True)
    sub.add_parser("estado", help="Muestra hostname e interfaces (RESTCONF GET)")
    conf = sub.add_parser("configurar", help="Crea una Loopback con verificación antes/después")
    conf.add_argument("--loopback", type=int, required=True)
    conf.add_argument("--ip", required=True)
    conf.add_argument("--mascara", default="255.255.255.0")
    conf.add_argument("--descripcion", default="Creada por automatizacion RESTCONF")
    rev = sub.add_parser("revertir", help="Elimina la Loopback creada (rollback)")
    rev.add_argument("--loopback", type=int, required=True)
    net = sub.add_parser("netconf", help="Lee interfaces y opcionalmente cambia una descripción por NETCONF")
    net.add_argument("--interfaz")
    net.add_argument("--descripcion")
    for p in sub.choices.values():
        p.add_argument("--webex", action="store_true", help="Envía el resultado al espacio de Webex")
    return parser.parse_args(argv)


def cliente():
    r = config.ROUTER
    return ClienteRestconf(r["host"], r["usuario"], r["clave"], r["puerto_restconf"],
                           r["verificar_ssl"], config.TIMEOUT)


def imprimir_interfaces(resumen):
    print("{:<20} {:<9} {:<30} {}".format("INTERFAZ", "ESTADO", "IPv4", "DESCRIPCION"))
    print("-" * 80)
    for nombre, datos in sorted(resumen.items()):
        print("{:<20} {:<9} {:<30} {}".format(nombre, "up" if datos["habilitada"] else "down",
                                              ", ".join(datos["ipv4"]) or "-", datos["descripcion"][:30]))


def guardar_reporte(reporte):
    marca = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
    ruta_json = config.CARPETA_REPORTES / "cambio_{}.json".format(marca)
    ruta_txt = config.CARPETA_REPORTES / "cambio_{}.txt".format(marca)
    with open(ruta_json, "w", encoding="utf-8") as archivo:
        json.dump(reporte, archivo, ensure_ascii=False, indent=2)
    dif = reporte["diferencias"]
    with open(ruta_txt, "w", encoding="utf-8") as archivo:
        archivo.write("REPORTE DE CAMBIO - {}\n".format(reporte["fecha"]))
        archivo.write("Router: {}\nOperación: {}\n".format(reporte["router"], reporte["operacion"]))
        archivo.write("Verificado: {}\n".format("SÍ" if reporte["verificado"] else "NO"))
        for clave in ("agregadas", "eliminadas", "modificadas"):
            archivo.write("{}: {}\n".format(clave.capitalize(), ", ".join(dif[clave]) or "ninguna"))
    log.info("Reporte generado: %s", ruta_json.relative_to(config.RAIZ))
    log.info("Reporte generado: %s", ruta_txt.relative_to(config.RAIZ))


def avisar(args, reporte):
    if not args.webex:
        return
    try:
        enviar_mensaje(mensaje_cambio(reporte))
    except ErrorWebex as error:
        log.warning("No se pudo avisar en Webex: %s", error)


def cambio(args, rc, operacion, accion, verificar):
    """Ejecuta un cambio con verificación de estado antes y después."""
    hostname = rc.hostname()
    antes = resumir_interfaces(rc.interfaces())
    log.info("Estado ANTES: %d interfaces", len(antes))
    accion()
    despues = resumir_interfaces(rc.interfaces())
    log.info("Estado DESPUÉS: %d interfaces", len(despues))
    diferencias = comparar(antes, despues)
    verificado = verificar(despues)
    reporte = {"fecha": datetime.now().isoformat(timespec="seconds"), "router": hostname,
               "operacion": operacion, "verificado": verificado, "diferencias": diferencias,
               "antes": antes, "despues": despues}
    print("\nDiferencias:", json.dumps(diferencias, ensure_ascii=False))
    print("Verificación:", "OK, el cambio se aplicó como se esperaba" if verificado else "FALLÓ")
    guardar_reporte(reporte)
    avisar(args, reporte)
    return 0 if verificado else 3


def ejecutar(args):
    if args.orden == "netconf":
        return ejecutar_netconf(args)
    rc = cliente()
    if args.orden == "estado":
        print("\nRouter:", rc.hostname())
        imprimir_interfaces(resumir_interfaces(rc.interfaces()))
        return 0
    nombre = "Loopback{}".format(args.loopback)
    if args.orden == "configurar":
        payload = payload_loopback(args.loopback, args.ip, args.mascara, args.descripcion)
        esperado = "{}/{}".format(args.ip, args.mascara)
        return cambio(args, rc, "Crear {} con {}".format(nombre, esperado),
                      lambda: rc.aplicar_interfaz(payload),
                      lambda d: nombre in d and esperado in d[nombre]["ipv4"])
    return cambio(args, rc, "Eliminar {}".format(nombre),
                  lambda: rc.eliminar_interfaz(nombre),
                  lambda d: nombre not in d)


def ejecutar_netconf(args):
    r = config.ROUTER
    with netconf.conectar(r["host"], r["usuario"], r["clave"], r["puerto_netconf"]) as sesion:
        log.info("Sesión NETCONF abierta (id %s)", sesion.session_id)
        if args.interfaz and args.descripcion:
            netconf.cambiar_descripcion(sesion, args.interfaz, args.descripcion)
        interfaces = netconf.extraer_interfaces(netconf.config_interfaces(sesion))
    print("\n{:<20} {:<9} {}".format("INTERFAZ", "ESTADO", "DESCRIPCION"))
    print("-" * 60)
    for i in interfaces:
        print("{:<20} {:<9} {}".format(i["nombre"], "up" if i["habilitada"] else "down", i["descripcion"]))
    if args.interfaz and args.descripcion:
        ok = any(i["nombre"] == args.interfaz and i["descripcion"] == args.descripcion for i in interfaces)
        print("\nVerificación:", "OK, descripción aplicada" if ok else "FALLÓ")
        return 0 if ok else 3
    return 0


def main(argv=None):
    args = leer_argumentos(argv)
    configurar_logs()
    try:
        return ejecutar(args)
    except ErrorPayload as error:
        log.error("%s (no se envió nada al router)", error)
        return 2
    except (ErrorRestconf, netconf.ErrorNetconf) as error:
        log.error(error)
        print("\nRevisa que el router esté encendido, la IP en ROUTER_HOST y las credenciales en .env")
        return 1


if __name__ == "__main__":
    sys.exit(main())
