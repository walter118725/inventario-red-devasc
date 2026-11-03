"""Generación de reportes del inventario en CSV, JSON y texto."""

import csv
import json
from datetime import datetime

from procesamiento import CAMPOS


def guardar_reportes(carpeta, fuente, dispositivos, resumen, alertas):
    """Escribe los tres reportes y devuelve sus rutas."""
    carpeta.mkdir(parents=True, exist_ok=True)
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta_csv = carpeta / "inventario_{}.csv".format(marca)
    ruta_json = carpeta / "inventario_{}.json".format(marca)
    ruta_txt = carpeta / "resumen_{}.txt".format(marca)

    with open(ruta_csv, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS)
        escritor.writeheader()
        escritor.writerows(dispositivos)

    with open(ruta_json, "w", encoding="utf-8") as archivo:
        json.dump({"fuente": fuente, "generado": marca, "resumen": resumen,
                   "alertas": alertas, "dispositivos": dispositivos},
                  archivo, ensure_ascii=False, indent=2)

    with open(ruta_txt, "w", encoding="utf-8") as archivo:
        archivo.write(texto_resumen(fuente, resumen, alertas))

    return [ruta_csv, ruta_json, ruta_txt]


def texto_resumen(fuente, resumen, alertas):
    """Arma el resumen legible que se muestra en consola y en el .txt."""
    lineas = [
        "=" * 60,
        " INVENTARIO DE RED - RESUMEN",
        " Fuente: {}".format(fuente),
        " Fecha:  {}".format(datetime.now().strftime("%d/%m/%Y %H:%M")),
        "=" * 60,
        " Total de dispositivos: {}".format(resumen["total"]),
        "",
        " Por familia:",
    ]
    lineas += ["   - {:<28} {}".format(k, v) for k, v in sorted(resumen["por_familia"].items())]
    lineas += ["", " Por estado:"]
    lineas += ["   - {:<28} {}".format(k, v) for k, v in sorted(resumen["por_estado"].items())]
    lineas += ["", " Alertas ({}):".format(len(alertas))]
    if alertas:
        lineas += ["   ! {} ({}) -> {}".format(a["hostname"], a["ip"], a["motivo"]) for a in alertas]
    else:
        lineas.append("   Sin alertas.")
    lineas.append("=" * 60)
    return "\n".join(lineas) + "\n"


def tabla(dispositivos):
    """Tabla simple para consola."""
    encabezado = "{:<20} {:<16} {:<20} {:<12} {}".format(
        "HOSTNAME", "IP", "FAMILIA", "VERSION", "ESTADO")
    filas = [encabezado, "-" * len(encabezado)]
    for d in dispositivos:
        filas.append("{:<20} {:<16} {:<20} {:<12} {}".format(
            d["hostname"][:20], d["managementIpAddress"], d["family"][:20],
            d["softwareVersion"][:12], d["reachabilityStatus"]))
    return "\n".join(filas)
