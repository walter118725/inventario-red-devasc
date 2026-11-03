"""Pruebas unitarias del procesamiento del inventario (unittest)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from procesamiento import (  # noqa: E402
    detectar_alertas,
    dias_activo,
    filtrar_por_familia,
    normalizar,
    resumir,
)

MUESTRA = [
    {"hostname": "R1", "managementIpAddress": "10.1.1.1", "family": "Routers",
     "type": "ISR", "softwareVersion": "17.9", "serialNumber": "A1",
     "reachabilityStatus": "Reachable", "upTime": "10 days, 1:00:00.00"},
    {"hostname": "R2", "managementIpAddress": "10.1.1.2", "family": "Routers",
     "type": "ISR", "softwareVersion": "16.12", "serialNumber": "A2",
     "reachabilityStatus": "Unreachable", "upTime": "0 days, 0:00:00.00"},
    {"hostname": "S1", "managementIpAddress": "10.1.10.1", "family": "Switches and Hubs",
     "type": "C9300", "softwareVersion": "17.9", "serialNumber": "B1",
     "reachabilityStatus": "Reachable", "upTime": "200 days, 3:00:00.00"},
]


class PruebasProcesamiento(unittest.TestCase):

    def test_normalizar_rellena_campos_vacios(self):
        resultado = normalizar({"hostname": "R9", "softwareVersion": None})
        self.assertEqual(resultado["hostname"], "R9")
        self.assertEqual(resultado["softwareVersion"], "N/D")
        self.assertEqual(resultado["managementIpAddress"], "N/D")

    def test_dias_activo(self):
        self.assertEqual(dias_activo("112 days, 4:15:32.00"), 112)
        self.assertEqual(dias_activo("texto raro"), 0)
        self.assertEqual(dias_activo(None), 0)

    def test_resumir_cuenta_por_familia_y_estado(self):
        resumen = resumir(MUESTRA)
        self.assertEqual(resumen["total"], 3)
        self.assertEqual(resumen["por_familia"]["Routers"], 2)
        self.assertEqual(resumen["por_estado"]["Unreachable"], 1)
        self.assertEqual(resumen["por_version"]["17.9"], 2)

    def test_alertas_detecta_caidos_y_sin_reinicio(self):
        alertas = detectar_alertas(MUESTRA, dias_reinicio=180)
        nombres = [a["hostname"] for a in alertas]
        self.assertEqual(nombres, ["R2", "S1"])

    def test_filtrar_por_familia_ignora_mayusculas(self):
        self.assertEqual(len(filtrar_por_familia(MUESTRA, "routers")), 2)
        self.assertEqual(filtrar_por_familia(MUESTRA, "Firewalls"), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
