


import cv2
import csv
import pytest
import numpy as np
import os
import pathlib
import subprocess
import sys
from PIL import Image
from datetime import datetime, timedelta
from revisor_fotos import (LIMITE_OSCURO, LIMITE_PAUSA_S, LIMITE_QUEMADO, LIMITE_SALTO_GPS_M,
                           NIVEL_OSCURO, NIVEL_QUEMADO, UMBRAL_NITIDEZ, a_decimal, analizar_exposicion,
                           analizar_fechas, analizar_gps, analizar_nitidez, diferencias_set,
                           escribir_csv, exposicion, gps_valido, leer_carpeta, listar_pics, nitidez)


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
            "iso": 100, "tiempo": 0.00025, "apertura": 1.8, "lat": 43.0, "lon": -2.0}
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


INICIO = datetime(2026, 12, 14, 10, 0, 0)


def texto_fecha(momento):
    """Pasa una fecha de Python al formato de texto del EXIF."""
    return momento.strftime("%Y:%m:%d %H:%M:%S")


def metros_al_norte(metros):
    """Cuánto sumar a la latitud para desplazarse esos metros hacia el norte."""
    return metros / 111_000


def test_analizar_gps_sin_saltos_si_las_fotos_estan_cerca():
    datos = [
        {"nombre": "a.jpg", "lat": 43.0, "lon": -2.0},
        {"nombre": "b.jpg", "lat": 43.0 + metros_al_norte(LIMITE_SALTO_GPS_M - 1), "lon": -2.0},
    ]
    assert analizar_gps(datos) == []


def test_analizar_gps_detecta_un_salto_grande():
    datos = [
        {"nombre": "a.jpg", "lat": 43.0, "lon": -2.0},
        {"nombre": "b.jpg", "lat": 43.0 + metros_al_norte(LIMITE_SALTO_GPS_M + 1), "lon": -2.0},
    ]
    saltos = analizar_gps(datos)
    assert [(antes, despues) for _, antes, despues in saltos] == [("a.jpg", "b.jpg")]
    assert saltos[0][0] == pytest.approx(LIMITE_SALTO_GPS_M + 1, abs=0.01)


def test_analizar_gps_salta_las_fotos_sin_gps_valido():
    datos = [
        {"nombre": "a.jpg", "lat": 43.0, "lon": -2.0},
        {"nombre": "sin_gps.jpg", "lat": None, "lon": None},
        {"nombre": "cero.jpg", "lat": 0, "lon": 0},
        {"nombre": "lejos.jpg", "lat": 43.0 + metros_al_norte(LIMITE_SALTO_GPS_M + 1), "lon": -2.0},
    ]
    saltos = analizar_gps(datos)
    assert [(antes, despues) for _, antes, despues in saltos] == [("a.jpg", "lejos.jpg")]


def test_analizar_fechas_detecta_una_pausa_larga():
    datos = [
        {"nombre": "a.jpg", "fecha": texto_fecha(INICIO)},
        {"nombre": "b.jpg", "fecha": texto_fecha(INICIO + timedelta(seconds=LIMITE_PAUSA_S + 1))},
    ]
    resultado = analizar_fechas(datos)
    assert resultado["dias"] == ["14-12-2026"]
    assert resultado["pausas"] == [(LIMITE_PAUSA_S + 1, "a.jpg", "b.jpg")]


def test_analizar_fechas_la_pausa_justo_en_el_limite_no_cuenta():
    datos = [
        {"nombre": "a.jpg", "fecha": texto_fecha(INICIO)},
        {"nombre": "b.jpg", "fecha": texto_fecha(INICIO + timedelta(seconds=LIMITE_PAUSA_S))},
    ]
    assert analizar_fechas(datos)["pausas"] == []


def test_analizar_fechas_detecta_dias_distintos():
    datos = [
        {"nombre": "a.jpg", "fecha": texto_fecha(INICIO)},
        {"nombre": "b.jpg", "fecha": texto_fecha(INICIO + timedelta(days=1))},
    ]
    assert analizar_fechas(datos)["dias"] == ["14-12-2026", "15-12-2026"]


def test_analizar_fechas_ignora_las_fotos_sin_fecha():
    datos = [
        {"nombre": "a.jpg", "fecha": texto_fecha(INICIO)},
        {"nombre": "sin_fecha.jpg", "fecha": None},
        {"nombre": "b.jpg", "fecha": texto_fecha(INICIO + timedelta(seconds=10))},
    ]
    resultado = analizar_fechas(datos)
    assert resultado["dias"] == ["14-12-2026"]
    assert resultado["pausas"] == []


def guardar_imagen(carpeta, nombre, color):
    """Guarda en la carpeta una imagen JPG lisa del color indicado."""
    Image.new("RGB", (100, 100), color).save(carpeta / nombre)


def leer_filas_csv(ruta):
    """Lee un CSV y devuelve una lista con una fila (diccionario) por línea."""
    with open(ruta, newline="", encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def test_leer_carpeta_lee_solo_los_jpg_y_en_orden(tmp_path):
    guardar_imagen(tmp_path, "b.jpg", "white")
    guardar_imagen(tmp_path, "a.jpg", "black")
    (tmp_path / "notas.txt").write_text("no soy una foto", encoding="utf-8")
    assert [d["nombre"] for d in leer_carpeta(tmp_path)] == ["a.jpg", "b.jpg"]


def test_leer_carpeta_mide_la_exposicion_de_cada_foto(tmp_path):
    guardar_imagen(tmp_path, "blanca.jpg", "white")
    guardar_imagen(tmp_path, "negra.jpg", "black")
    datos = {d["nombre"]: d for d in leer_carpeta(tmp_path)}
    assert datos["blanca.jpg"]["quemado"] == 100.0
    assert datos["blanca.jpg"]["oscuro"] == 0.0
    assert datos["negra.jpg"]["quemado"] == 0.0
    assert datos["negra.jpg"]["oscuro"] == 100.0
    assert datos["negra.jpg"]["resolucion"] == (100, 100)
    assert datos["negra.jpg"]["fecha"] is None


def test_leer_carpeta_vacia_devuelve_lista_vacia(tmp_path):
    assert leer_carpeta(tmp_path) == []


def test_escribir_csv_marca_las_fotos_que_hay_que_revisar(tmp_path):
    todos = [foto(nombre=f"{i}.jpg", nitidez=1000, quemado=0.0, oscuro=0.0, fecha="2026:12:14 10:00:00")
             for i in range(4)]
    todos.append(foto(nombre="borrosa.jpg", nitidez=100, quemado=0.0, oscuro=0.0, fecha=None))
    todos.append(foto(nombre="quemada.jpg", nitidez=1000, quemado=LIMITE_QUEMADO + 1, oscuro=0.0, fecha=None))
    ruta = tmp_path / "informe.csv"
    escribir_csv(todos, ruta)
    filas = {f["nombre"]: f for f in leer_filas_csv(ruta)}
    assert len(filas) == 6
    assert filas["0.jpg"]["estado"] == "OK"
    assert filas["0.jpg"]["ancho"] == "8192"
    assert filas["0.jpg"]["tiempo"] == "1/4000"
    assert filas["borrosa.jpg"]["estado"] == "REVISAR"
    assert filas["borrosa.jpg"]["borrosa"] == "sí"
    assert filas["quemada.jpg"]["estado"] == "REVISAR"
    assert filas["quemada.jpg"]["quemada"] == "sí"
    assert filas["quemada.jpg"]["borrosa"] == "no"


def test_escribir_csv_sin_datos_de_nitidez_no_rompe(tmp_path):
    todos = [foto(nombre="a.jpg", nitidez=None, quemado=None, oscuro=None, fecha=None)]
    ruta = tmp_path / "informe.csv"
    escribir_csv(todos, ruta)
    filas = leer_filas_csv(ruta)
    assert len(filas) == 1
    assert filas[0]["estado"] == "OK"
    assert filas[0]["nitidez"] == ""


def test_escribir_csv_sobrescribe_el_archivo_anterior(tmp_path):
    ruta = tmp_path / "informe.csv"
    escribir_csv([foto(nombre=f"{i}.jpg", nitidez=500, quemado=0.0, oscuro=0.0, fecha=None)
                  for i in range(3)], ruta)
    escribir_csv([foto(nombre="unica.jpg", nitidez=500, quemado=0.0, oscuro=0.0, fecha=None)], ruta)
    assert [f["nombre"] for f in leer_filas_csv(ruta)] == ["unica.jpg"]


def test_listar_pics_carpeta_vacia_sale_con_codigo_1(tmp_path, capsys):
    with pytest.raises(SystemExit) as salida:
        listar_pics(tmp_path)
    assert salida.value.code == 1
    assert "No se encontraron fotos JPG" in capsys.readouterr().out


SCRIPT = pathlib.Path(__file__).parent / "revisor_fotos.py"


def lanzar(*argumentos):
    """Ejecuta revisor_fotos.py como si lo lanzaras desde la terminal."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *[str(a) for a in argumentos]],
        capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )


def test_script_sin_argumentos_muestra_el_uso():
    resultado = lanzar()
    assert resultado.returncode == 1
    assert "Uso:" in resultado.stdout


def test_script_con_demasiados_argumentos_muestra_el_uso(tmp_path):
    resultado = lanzar(tmp_path, "informe.csv", "sobra")
    assert resultado.returncode == 1
    assert "Uso:" in resultado.stdout


def test_script_con_carpeta_inexistente_da_error(tmp_path):
    resultado = lanzar(tmp_path / "no_existe")
    assert resultado.returncode == 1
    assert "no es una carpeta válida" in resultado.stdout


def test_script_con_un_archivo_en_vez_de_carpeta_da_error(tmp_path):
    archivo = tmp_path / "foto.jpg"
    archivo.write_text("no soy una carpeta", encoding="utf-8")
    resultado = lanzar(archivo)
    assert resultado.returncode == 1
    assert "no es una carpeta válida" in resultado.stdout


def test_script_con_carpeta_sin_fotos_sale_con_codigo_1(tmp_path):
    resultado = lanzar(tmp_path)
    assert resultado.returncode == 1
    assert "No se encontraron fotos JPG" in resultado.stdout


def test_script_resume_las_fotos_revisadas_y_no_crea_csv_si_no_se_pide(tmp_path):
    fotos = tmp_path / "fotos"
    fotos.mkdir()
    guardar_imagen(fotos, "blanca.jpg", "white")
    guardar_imagen(fotos, "negra.jpg", "black")
    resultado = lanzar(fotos)
    assert resultado.returncode == 0
    assert "Fotos revisadas: 2" in resultado.stdout
    assert list(tmp_path.rglob("*.csv")) == []


def test_script_crea_el_csv_si_se_pide(tmp_path):
    fotos = tmp_path / "fotos"
    fotos.mkdir()
    guardar_imagen(fotos, "blanca.jpg", "white")
    guardar_imagen(fotos, "negra.jpg", "black")
    informe = tmp_path / "informe.csv"
    resultado = lanzar(fotos, informe)
    assert resultado.returncode == 0
    assert "Informe guardado en" in resultado.stdout
    assert [f["nombre"] for f in leer_filas_csv(informe)] == ["blanca.jpg", "negra.jpg"]


def test_escribir_csv_incluye_modelo_y_gps_valido(tmp_path):
    todos = [foto(nombre="con_gps.jpg", nitidez=500, quemado=0.0, oscuro=0.0, fecha=None),
             foto(nombre="sin_gps.jpg", nitidez=500, quemado=0.0, oscuro=0.0, fecha=None,
                  lat=None, lon=None, modelo=None)]
    ruta = tmp_path / "informe.csv"
    escribir_csv(todos, ruta)
    filas = {f["nombre"]: f for f in leer_filas_csv(ruta)}
    assert filas["con_gps.jpg"]["modelo"] == "A"
    assert filas["con_gps.jpg"]["gps_valido"] == "sí"
    assert filas["sin_gps.jpg"]["modelo"] == ""
    assert filas["sin_gps.jpg"]["gps_valido"] == "no"