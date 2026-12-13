# -*- coding: utf-8 -*-
"""Pruebas unitarias de la lógica pura del indicador de atención.

Se ejecutan sin hardware y sin OpenCV:
    python -m unittest discover -s raspberry/tests -v
o bien:
    python -m pytest raspberry/tests
"""

import os
import sys
import tempfile
import unittest

# Permite importar `config` e `indicador` desde el directorio raspberry/.
RASPBERRY_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RASPBERRY_DIR not in sys.path:
    sys.path.insert(0, RASPBERRY_DIR)

import config
import indicador


class TestNivelDe(unittest.TestCase):
    """`nivel_de` debe respetar los umbrales de config."""

    def test_limite_superior_es_nivel_0(self):
        self.assertEqual(indicador.nivel_de(config.UMBRAL_NIVEL_0), 0)
        self.assertEqual(indicador.nivel_de(100.0), 0)

    def test_entre_umbrales_es_nivel_1(self):
        self.assertEqual(indicador.nivel_de(config.UMBRAL_NIVEL_1), 1)
        self.assertEqual(indicador.nivel_de(config.UMBRAL_NIVEL_0 - 0.1), 1)

    def test_debajo_del_umbral_medio_es_nivel_2(self):
        self.assertEqual(indicador.nivel_de(config.UMBRAL_NIVEL_1 - 0.1), 2)
        self.assertEqual(indicador.nivel_de(0.0), 2)

    def test_valores_extremos(self):
        self.assertEqual(indicador.nivel_de(-10), 2)
        self.assertEqual(indicador.nivel_de(1000), 0)


class TestCalcularAtencion(unittest.TestCase):
    """`calcular_atencion` promedia fracciones en porcentaje."""

    def test_sin_muestras_devuelve_cero(self):
        self.assertEqual(indicador.calcular_atencion([]), 0.0)

    def test_todos_orientados(self):
        self.assertEqual(indicador.calcular_atencion([1, 1, 1, 1]), 100.0)

    def test_ninguno_orientado(self):
        self.assertEqual(indicador.calcular_atencion([0, 0, 0]), 0.0)

    def test_mezcla_booleana(self):
        self.assertEqual(indicador.calcular_atencion([1, 1, 0, 1]), 75.0)

    def test_fracciones_parciales(self):
        self.assertAlmostEqual(indicador.calcular_atencion([0.5, 1.0]), 75.0)
        self.assertAlmostEqual(indicador.calcular_atencion([0.25]), 25.0)

    def test_valores_fuera_de_rango_se_acotan(self):
        self.assertEqual(indicador.calcular_atencion([2.0, -1.0]), 50.0)

    def test_redondeo_un_decimal(self):
        # (1 + 0 + 0) / 3 * 100 = 33.33... -> 33.3
        self.assertEqual(indicador.calcular_atencion([1, 0, 0]), 33.3)


class TestParsearLineaArduino(unittest.TestCase):
    """`parsear_linea_arduino` interpreta el protocolo de entrada."""

    def test_listo(self):
        self.assertEqual(indicador.parsear_linea_arduino("LISTO\n"), ("LISTO", None))

    def test_ruido_valido(self):
        self.assertEqual(
            indicador.parsear_linea_arduino("RUIDO,512\n"), ("RUIDO", 512)
        )

    def test_ruido_fuera_de_rango_se_acota(self):
        self.assertEqual(
            indicador.parsear_linea_arduino("RUIDO,2000"), ("RUIDO", 1023)
        )
        self.assertEqual(
            indicador.parsear_linea_arduino("RUIDO,-5"), ("RUIDO", 0)
        )

    def test_ruido_invalido(self):
        self.assertEqual(
            indicador.parsear_linea_arduino("RUIDO,abc"), ("DESCONOCIDO", None)
        )

    def test_boton(self):
        self.assertEqual(
            indicador.parsear_linea_arduino("BOTON:1\r\n"), ("BOTON", 1)
        )

    def test_linea_desconocida(self):
        self.assertEqual(
            indicador.parsear_linea_arduino("HOLA"), ("DESCONOCIDO", None)
        )
        self.assertEqual(indicador.parsear_linea_arduino(None), ("DESCONOCIDO", None))


class TestEscrituraCSV(unittest.TestCase):
    """El CSV debe llevar la cabecera exacta del enunciado."""

    def test_cabecera_y_fila(self):
        with tempfile.TemporaryDirectory() as tmp:
            ruta = os.path.join(tmp, "salida.csv")
            fila = ["2026-01-01T10:00:00", 82.5, "muestras=3", 400, 0, "periodica"]
            indicador.escribir_csv(ruta, fila)
            indicador.escribir_csv(ruta, fila)

            with open(ruta, encoding="utf-8") as archivo:
                lineas = archivo.read().strip().splitlines()

            self.assertEqual(lineas[0].split(","), config.CABECERA_CSV)
            # Se escribe una sola cabecera y dos filas de datos.
            self.assertEqual(len(lineas), 3)


class TestEnviarNivel(unittest.TestCase):
    """`enviar_nivel` debe emitir exactamente `NIVEL:<n>\\n`."""

    def test_envia_formato_correcto(self):
        class FalsaConexion:
            def __init__(self):
                self.datos = b""

            def write(self, datos):
                self.datos += datos

            def flush(self):
                pass

        conexion = FalsaConexion()
        self.assertTrue(indicador.enviar_nivel(conexion, 2))
        self.assertEqual(conexion.datos, b"NIVEL:2\n")

    def test_sin_conexion(self):
        self.assertFalse(indicador.enviar_nivel(None, 1))


class TestEstadoSerie(unittest.TestCase):
    """El estado compartido acumula ruido, LISTO y pulsaciones."""

    def test_actualizaciones(self):
        estado = indicador.EstadoSerie()
        estado.actualizar("RUIDO", 300)
        estado.actualizar("LISTO", None)
        estado.actualizar("BOTON", 1)
        estado.actualizar("BOTON", 1)

        ruido, listo, pulsaciones = estado.instantanea()
        self.assertEqual(ruido, 300)
        self.assertTrue(listo)
        self.assertEqual(pulsaciones, 2)


if __name__ == "__main__":
    unittest.main()
