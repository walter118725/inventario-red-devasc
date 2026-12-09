#!/usr/bin/env python3
"""Automatización de inventario de red.

Consulta el inventario de dispositivos mediante una API REST
(Cisco Catalyst Center o, si no responde, la API local de respaldo),
procesa los datos con Python y genera reportes en CSV, JSON y TXT.

Uso:
  python3 inventario.py                    # auto: Cisco y, si falla, la API local
  python3 inventario.py --fuente local     # solo la API local
  python3 inventario.py --fuente cisco     # solo el sandbox de Cisco
  python3 inventario.py --familia Routers  # filtra por familia
  python3 inventario.py --webex            # además envía el resumen a Webex
"""

import argparse
import logging
import sys

import config
from cliente_api import ErrorAPI, consultar_inventario
from procesamiento import detectar_alertas, filtrar_por_familia, normalizar, resumir
from reportes_inventario import guardar_reportes, tabla, texto_resumen
from webex import ErrorWebex, enviar_mensaje, mensaje_inventario


def configurar_logs():
    config.CARPETA_REPORTES.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(config.CARPETA_REPORTES / "ejecucion.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def leer_argumentos():
    parser = argparse.ArgumentParser(description="Inventario de red vía API REST")
    parser.add_argument("--fuente", choices=["auto", "cisco", "local"], default="auto",
                        help="De dónde leer el inventario (por defecto: auto)")
    parser.add_argument("--familia", help="Filtrar por familia, p. ej. Routers")
    parser.add_argument("--sin-reportes", action="store_true",
                        help="Solo mostrar en pantalla, sin generar archivos")
    parser.add_argument("--webex", action="store_true",
                        help="Enviar el resumen y las alertas al espacio de Webex")
    return parser.parse_args()


def main():
    args = leer_argumentos()
    configurar_logs()

    fuentes = {"auto": [config.CISCO, config.LOCAL],
               "cisco": [config.CISCO],
               "local": [config.LOCAL]}[args.fuente]

    try:
        fuente, crudos = consultar_inventario(fuentes)
    except ErrorAPI as error:
        logging.error(error)
        print("\nSugerencia: inicia la API local con  python3 api_local/app.py")
        return 1

    dispositivos = [normalizar(d) for d in crudos]
    if args.familia:
        dispositivos = filtrar_por_familia(dispositivos, args.familia)

    resumen = resumir(dispositivos)
    alertas = detectar_alertas(dispositivos)

    print()
    print(tabla(dispositivos))
    print()
    print(texto_resumen(fuente, resumen, alertas))

    if not args.sin_reportes:
        for ruta in guardar_reportes(config.CARPETA_REPORTES, fuente, dispositivos, resumen, alertas):
            logging.info("Reporte generado: %s", ruta.relative_to(config.RAIZ))

    if args.webex:
        try:
            enviar_mensaje(mensaje_inventario(fuente, resumen, alertas))
        except ErrorWebex as error:
            logging.warning("No se pudo enviar a Webex: %s", error)
    return 0


if __name__ == "__main__":
    sys.exit(main())
