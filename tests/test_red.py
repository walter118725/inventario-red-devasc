"""Pruebas de la lógica de RESTCONF y NETCONF (sin conectarse al router)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from red.netconf import extraer_interfaces, xml_descripcion  # noqa: E402
from red.restconf import comparar, payload_loopback, resumir_interfaces, validar_payload  # noqa: E402

XML_NETCONF = """<data xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">
  <interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">
    <interface><name>GigabitEthernet1</name><description>Gestion</description><enabled>true</enabled></interface>
    <interface><name>Loopback100</name><enabled>false</enabled></interface>
  </interfaces>
</data>"""


class PruebasRestconf(unittest.TestCase):

    def test_payload_valido_no_tiene_errores(self):
        payload = payload_loopback(100, "10.100.100.1", "255.255.255.0", "Prueba")
        self.assertEqual(validar_payload(payload), [])
        self.assertEqual(payload["ietf-interfaces:interface"]["name"], "Loopback100")

    def test_rechaza_ip_invalida(self):
        payload = payload_loopback(100, "10.100.300.1", "255.255.255.0", "Prueba")
        self.assertTrue(any("IP" in e for e in validar_payload(payload)))

    def test_rechaza_interfaz_que_no_es_loopback(self):
        payload = payload_loopback(1, "10.0.0.1", "255.255.255.0", "x")
        payload["ietf-interfaces:interface"]["name"] = "GigabitEthernet1"
        self.assertTrue(validar_payload(payload))

    def test_comparar_detecta_cambios(self):
        antes = resumir_interfaces([{"name": "Gi1", "description": "a", "enabled": True}])
        despues = resumir_interfaces([
            {"name": "Gi1", "description": "b", "enabled": True},
            {"name": "Loopback100", "ietf-ip:ipv4": {"address": [{"ip": "10.1.1.1", "netmask": "255.0.0.0"}]}},
        ])
        dif = comparar(antes, despues)
        self.assertEqual(dif["agregadas"], ["Loopback100"])
        self.assertEqual(dif["modificadas"], ["Gi1"])
        self.assertEqual(despues["Loopback100"]["ipv4"], ["10.1.1.1/255.0.0.0"])


class PruebasNetconf(unittest.TestCase):

    def test_extraer_interfaces_desde_xml(self):
        interfaces = extraer_interfaces(XML_NETCONF)
        self.assertEqual(len(interfaces), 2)
        self.assertEqual(interfaces[0]["descripcion"], "Gestion")
        self.assertFalse(interfaces[1]["habilitada"])

    def test_xml_descripcion_escapa_caracteres(self):
        xml = xml_descripcion("GigabitEthernet1", "Enlace <DEVASC> & router")
        self.assertIn("&lt;DEVASC&gt; &amp; router", xml)


if __name__ == "__main__":
    unittest.main(verbosity=2)
