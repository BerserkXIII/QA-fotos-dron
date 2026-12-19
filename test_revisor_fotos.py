


import cv2
import numpy as np
import pytest

from revisor_fotos import a_decimal, exposicion, gps_valido, nitidez


def test_a_decimal_norte():
    assert a_decimal((43, 17, 41.51), "N") == pytest.approx(43.294864, abs=1e-6)


def test_a_decimal_oeste_es_negativo():
    assert a_decimal((2, 15, 31.91), "W") == pytest.approx(-2.258864, abs=1e-6)


def test_gps_valido_acepta_coordenadas_normales():
    assert gps_valido(43.29, -2.26)


def test_gps_valido_rechaza_cero_cero():
    assert not gps_valido(0, 0)


def test_gps_valido_rechaza_falta_de_datos():
    assert not gps_valido(None, None)


def test_gps_valido_rechaza_fuera_de_rango():
    assert not gps_valido(91, 0)
    assert not gps_valido(0, 181)


def test_exposicion_imagen_blanca():
    imagen = np.full((10, 10), 255, dtype=np.uint8)
    quemado, oscuro = exposicion(imagen)
    assert quemado == 100.0
    assert oscuro == 0.0


def test_exposicion_imagen_negra():
    imagen = np.zeros((10, 10), dtype=np.uint8)
    quemado, oscuro = exposicion(imagen)
    assert quemado == 0.0
    assert oscuro == 100.0


def test_exposicion_mitad_y_mitad():
    imagen = np.zeros((10, 10), dtype=np.uint8)
    imagen[:5, :] = 255
    quemado, oscuro = exposicion(imagen)
    assert quemado == 50.0
    assert oscuro == 50.0


def test_nitidez_rayas_mas_que_borrosa():
    fila = np.tile(np.repeat([0, 255], 8), 50).astype(np.uint8)
    rayas = np.tile(fila, (400, 1))
    borrosa = cv2.GaussianBlur(rayas, (0, 0), 4)
    assert nitidez(rayas) > nitidez(borrosa)