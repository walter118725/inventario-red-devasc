"""Procesamiento del inventario: normaliza, resume y detecta alertas."""

from collections import Counter

CAMPOS = (
    "hostname",
    "managementIpAddress",
    "family",
    "type",
    "softwareVersion",
    "serialNumber",
    "reachabilityStatus",
    "upTime",
)


def normalizar(dispositivo):
    """Devuelve un diccionario con los campos de interés, sin valores None."""
    return {campo: (dispositivo.get(campo) or "N/D") for campo in CAMPOS}


def dias_activo(uptime):
    """Convierte '112 days, 4:15:32.00' en 112. Devuelve 0 si no se puede leer."""
    try:
        return int(str(uptime).split(" ")[0])
    except (ValueError, IndexError):
        return 0


def resumir(dispositivos):
    """Calcula totales por familia, alcanzabilidad y versión de software."""
    return {
        "total": len(dispositivos),
        "por_familia": dict(Counter(d["family"] for d in dispositivos)),
        "por_estado": dict(Counter(d["reachabilityStatus"] for d in dispositivos)),
        "por_version": dict(Counter(d["softwareVersion"] for d in dispositivos)),
    }


def detectar_alertas(dispositivos, dias_reinicio=180):
    """Lista los equipos que requieren atención del equipo de red."""
    alertas = []
    for d in dispositivos:
        if d["reachabilityStatus"] != "Reachable":
            alertas.append({"hostname": d["hostname"], "ip": d["managementIpAddress"],
                            "motivo": "Equipo no alcanzable"})
        elif dias_activo(d["upTime"]) >= dias_reinicio:
            alertas.append({"hostname": d["hostname"], "ip": d["managementIpAddress"],
                            "motivo": "Más de {} días sin reinicio: programar mantenimiento".format(dias_reinicio)})
    return alertas


def filtrar_por_familia(dispositivos, familia):
    """Devuelve solo los dispositivos de una familia (p. ej. 'Routers')."""
    return [d for d in dispositivos if d["family"].lower() == familia.lower()]
