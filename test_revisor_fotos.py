


import cv2
import numpy as np
import pytest

from revisor_fotos import (LIMITE_OSCURO, LIMITE_QUEMADO, NIVEL_OSCURO, NIVEL_QUEMADO, UMBRAL_NITIDEZ,
                           a_decimal, analizar_exposicion, analizar_nitidez, diferencias_set,
                           exposicion, gps_valido, nitidez)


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


def test_gps_valido_acepta_cero_en_un_solo_eje():
    assert gps_valido(0, 5)
    assert gps_valido(5, 0)


def test_gps_valido_rechaza_fuera_de_rango_negativo():
    assert not gps_valido(-91, 0)
    assert not gps_valido(0, -181)


def test_gps_valido_acepta_los_limites_exactos():
    assert gps_valido(90, 180)
    assert gps_valido(-90, -180)


def test_exposicion_el_nivel_exacto_cuenta_como_quemado():
    imagen = np.full((10, 10), NIVEL_QUEMADO, dtype=np.uint8)
    assert exposicion(imagen)[0] == 100.0


def test_exposicion_un_nivel_por_debajo_no_cuenta_como_quemado():
    imagen = np.full((10, 10), NIVEL_QUEMADO - 1, dtype=np.uint8)
    assert exposicion(imagen)[0] == 0.0


def test_exposicion_el_nivel_exacto_cuenta_como_oscuro():
    imagen = np.full((10, 10), NIVEL_OSCURO, dtype=np.uint8)
    assert exposicion(imagen)[1] == 100.0


def test_exposicion_un_nivel_por_encima_no_cuenta_como_oscuro():
    imagen = np.full((10, 10), NIVEL_OSCURO + 1, dtype=np.uint8)
    assert exposicion(imagen)[1] == 0.0


def test_nitidez_imagen_plana_es_cero():
    plana = np.full((400, 400), 128, dtype=np.uint8)
    assert nitidez(plana) == 0.0


def foto(**cambios):
    """Crea los datos de una foto inventada; lo que se indique sustituye al valor por defecto."""
    base = {"nombre": "a.jpg", "resolucion": (8192, 4608), "modelo": "A",
            "iso": 100, "tiempo": 0.00025, "apertura": 1.8}
    base.update(cambios)
    return base


def test_analizar_nitidez_marca_la_foto_borrosa():
    datos = [{"nombre": f"{i}.jpg", "nitidez": 1000} for i in range(4)]
    datos.append({"nombre": "borrosa.jpg", "nitidez": 1000 * UMBRAL_NITIDEZ - 1})
    resultado = analizar_nitidez(datos)
    assert resultado["mediana"] == 1000
    assert [nombre for _, nombre in resultado["sospechosas"]] == ["borrosa.jpg"]


def test_analizar_nitidez_la_foto_justo_en_el_limite_no_es_sospechosa():
    datos = [{"nombre": f"{i}.jpg", "nitidez": 1000} for i in range(4)]
    datos.append({"nombre": "limite.jpg", "nitidez": 1000 * UMBRAL_NITIDEZ})
    assert analizar_nitidez(datos)["sospechosas"] == []


def test_analizar_nitidez_ignora_las_fotos_sin_dato():
    datos = [{"nombre": "a.jpg", "nitidez": 500}, {"nombre": "b.jpg", "nitidez": None}]
    assert analizar_nitidez(datos)["total"] == 1


def test_analizar_nitidez_sin_ningun_dato_devuelve_none():
    assert analizar_nitidez([{"nombre": "a.jpg", "nitidez": None}]) is None


def test_analizar_exposicion_detecta_quemadas_y_oscuras():
    datos = [
        {"nombre": "bien.jpg", "quemado": 0.0, "oscuro": 0.0},
        {"nombre": "quemada.jpg", "quemado": LIMITE_QUEMADO + 1, "oscuro": 0.0},
        {"nombre": "oscura.jpg", "quemado": 0.0, "oscuro": LIMITE_OSCURO + 1},
        {"nombre": "las_dos.jpg", "quemado": LIMITE_QUEMADO + 1, "oscuro": LIMITE_OSCURO + 1},
    ]
    resultado = analizar_exposicion(datos)
    assert [nombre for _, nombre in resultado["quemadas"]] == ["quemada.jpg", "las_dos.jpg"]
    assert [nombre for _, nombre in resultado["oscuras"]] == ["oscura.jpg", "las_dos.jpg"]


def test_analizar_exposicion_el_valor_justo_en_el_limite_no_cuenta():
    datos = [{"nombre": "a.jpg", "quemado": LIMITE_QUEMADO, "oscuro": LIMITE_OSCURO}]
    resultado = analizar_exposicion(datos)
    assert resultado["quemadas"] == []
    assert resultado["oscuras"] == []


def test_analizar_exposicion_ignora_las_fotos_sin_dato():
    datos = [{"nombre": "a.jpg", "quemado": None, "oscuro": None}]
    assert analizar_exposicion(datos) == {"quemadas": [], "oscuras": []}


def test_diferencias_set_todo_igual():
    dif = diferencias_set([foto(), foto(nombre="b.jpg")])
    assert dif == {"tamanos": ["8192x4608"], "camaras": ["A"], "exposicion": []}


def test_diferencias_set_detecta_cada_dato_de_exposicion_por_separado():
    assert diferencias_set([foto(), foto(iso=150)])["exposicion"] == ["ISO"]
    assert diferencias_set([foto(), foto(tiempo=0.0003)])["exposicion"] == ["velocidad"]
    assert diferencias_set([foto(), foto(apertura=2.8)])["exposicion"] == ["apertura"]


def test_diferencias_set_detecta_tamanos_y_camaras_distintos():
    dif = diferencias_set([foto(), foto(resolucion=(4000, 3000), modelo=None)])
    assert dif["tamanos"] == ["4000x3000", "8192x4608"]
    assert dif["camaras"] == ["A", "None"]