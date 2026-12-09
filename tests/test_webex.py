"""Pruebas del formato de los mensajes de Webex (sin enviar nada)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from webex import ErrorWebex, enviar_mensaje, mensaje_cambio, mensaje_inventario, recortar  # noqa: E402

RESUMEN = {"total": 2, "por_familia": {"Routers": 2}, "por_estado": {"Reachable": 1, "Unreachable": 1}}


class PruebasWebex(unittest.TestCase):

    def test_mensaje_inventario_incluye_alertas(self):
        alertas = [{"hostname": "R2", "ip": "10.1.1.2", "motivo": "Equipo no alcanzable"}]
        texto = mensaje_inventario("API local", RESUMEN, alertas)
        self.assertIn("Alertas (1)", texto)
        self.assertIn("`R2`", texto)

    def test_mensaje_sin_alertas(self):
        self.assertIn("Sin alertas", mensaje_inventario("API local", RESUMEN, []))

    def test_mensaje_cambio(self):
        reporte = {"router": "CSR1kv", "operacion": "Crear Loopback100", "verificado": True,
                   "diferencias": {"agregadas": ["Loopback100"], "eliminadas": [], "modificadas": []}}
        texto = mensaje_cambio(reporte)
        self.assertIn("Cambio verificado", texto)
        self.assertIn("Loopback100", texto)

    def test_recorta_mensajes_largos(self):
        self.assertLessEqual(len(recortar("x" * 9000)), 7000)

    def test_sin_sala_no_envia(self):
        with self.assertRaises(ErrorWebex):
            enviar_mensaje("hola", token="abc", sala="")


if __name__ == "__main__":
    unittest.main(verbosity=2)
