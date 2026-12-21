


import os
import pathlib
import subprocess
import sys

import pytest

from comparar_medidas import (DISPERSION_MAX_MM, ERROR_MAX_MM, MEDIDAS_MIN, PORCENTAJE_MIN,
                              TIPO_BARRA, ErrorCSV, evaluar, leer_medidas, resumen, veredicto)

SCRIPT = pathlib.Path(__file__).parent / "comparar_medidas.py"
CABECERA = "id,tipo,pasada_m,manual_1,manual_2,manual_3,modelo\n"


def medida(id_, error=0.0, dispersion=0.0, tipo="largo_banco", pasada=1.5):
    """Crea una fila ya leída del CSV, con el error y la dispersión indicados."""
    base = 1000.0
    manuales = [base - dispersion / 2, base, base + dispersion / 2]
    return {"id": str(id_), "tipo": tipo, "pasada_m": pasada, "manuales": manuales, "modelo": base + error}


def evaluadas(n, prefijo="m", **resto):
    """Crea n filas ya evaluadas con las mismas características."""
    return [evaluar(medida(f"{prefijo}{i}", **resto)) for i in range(n)]


def barra(error=0.0, pasada=1.5):
    """Crea la fila evaluada de la barra de comprobación."""
    return evaluar(medida("barra", error=error, tipo=TIPO_BARRA, pasada=pasada))


def salida(capsys, resultados):
    """Ejecuta el resumen y devuelve lo que ha impreso."""
    resumen(resultados)
    return capsys.readouterr().out


def lanzar(*argumentos):
    """Ejecuta comparar_medidas.py como si lo lanzaras desde la terminal."""
    return subprocess.run(
        [sys.executable, str(SCRIPT), *[str(a) for a in argumentos]],
        capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )


def test_criterios_de_aceptacion_son_los_del_readme():
    assert ERROR_MAX_MM == 2.0
    assert DISPERSION_MAX_MM == 1.0
    assert PORCENTAJE_MIN == 90.0
    assert MEDIDAS_MIN == 20


def test_evaluar_calcula_referencia_error_y_dispersion():
    fila = {"id": "1", "tipo": "largo_banco", "pasada_m": 1.5,
            "manuales": [1500.0, 1501.0, 1500.5], "modelo": 1502.1}
    r = evaluar(fila)
    assert r["referencia"] == pytest.approx(1500.5)
    assert r["error"] == pytest.approx(1.6)
    assert r["dispersion"] == pytest.approx(1.0)


def test_evaluar_el_error_justo_en_el_limite_pasa():
    assert evaluar(medida(1, error=ERROR_MAX_MM))["pasa"]
    assert evaluar(medida(1, error=-ERROR_MAX_MM))["pasa"]


def test_evaluar_un_error_por_encima_del_limite_falla():
    assert not evaluar(medida(1, error=ERROR_MAX_MM + 0.5))["pasa"]


def test_evaluar_un_error_negativo_grande_tambien_falla():
    assert not evaluar(medida(1, error=-ERROR_MAX_MM - 0.5))["pasa"]


def test_evaluar_la_dispersion_justo_en_el_limite_es_fiable():
    assert evaluar(medida(1, dispersion=DISPERSION_MAX_MM))["fiable"]


def test_evaluar_una_dispersion_por_encima_del_limite_no_es_fiable():
    assert not evaluar(medida(1, dispersion=DISPERSION_MAX_MM + 0.5))["fiable"]


def test_evaluar_no_modifica_la_fila_original():
    fila = medida(1)
    evaluar(fila)
    assert "error" not in fila


def test_veredicto_pasa_y_falla():
    assert veredicto(evaluar(medida(1))) == "PASA"
    assert veredicto(evaluar(medida(1, error=ERROR_MAX_MM + 1))) == "FALLA"


def test_veredicto_repetir_medida_tiene_prioridad_sobre_falla():
    fila = medida(1, error=ERROR_MAX_MM + 1, dispersion=DISPERSION_MAX_MM + 1)
    assert veredicto(evaluar(fila)) == "REPETIR MEDIDA"


def test_leer_medidas_convierte_los_numeros(tmp_path):
    ruta = tmp_path / "medidas.csv"
    ruta.write_text(CABECERA
                    + "1,largo_banco,1.5,1500.0,1501.0,1500.5,1502.1\n"
                    + "2,alto_respaldo,3.0,412.0,412.5,411.5,411.2\n", encoding="utf-8")
    filas = leer_medidas(ruta)
    assert [f["id"] for f in filas] == ["1", "2"]
    assert filas[0]["pasada_m"] == 1.5
    assert filas[0]["manuales"] == [1500.0, 1501.0, 1500.5]
    assert filas[0]["modelo"] == 1502.1
    assert filas[1]["tipo"] == "alto_respaldo"
    assert filas[1]["pasada_m"] == 3.0


def test_leer_medidas_solo_con_cabecera_devuelve_lista_vacia(tmp_path):
    ruta = tmp_path / "medidas.csv"
    ruta.write_text(CABECERA, encoding="utf-8")
    assert leer_medidas(ruta) == []


def test_resumen_pasada_valida_con_exactamente_las_medidas_minimas(capsys):
    texto = salida(capsys, evaluadas(MEDIDAS_MIN) + [barra()])
    assert "PASADA VÁLIDA" in texto
    assert "PASADA NO VÁLIDA" not in texto


def test_resumen_con_una_medida_menos_del_minimo_no_es_valida(capsys):
    texto = salida(capsys, evaluadas(MEDIDAS_MIN - 1) + [barra()])
    assert "INSUFICIENTES" in texto
    assert "PASADA NO VÁLIDA" in texto


def test_resumen_el_90_por_ciento_justo_es_valido(capsys):
    resultados = (evaluadas(18, prefijo="ok") + evaluadas(2, prefijo="mal", error=ERROR_MAX_MM + 1)
                  + [barra()])
    texto = salida(capsys, resultados)
    assert "Pasan: 18 de 20 = 90 %" in texto
    assert "PASADA VÁLIDA" in texto


def test_resumen_por_debajo_del_90_por_ciento_no_es_valido(capsys):
    resultados = (evaluadas(17, prefijo="ok") + evaluadas(3, prefijo="mal", error=ERROR_MAX_MM + 1)
                  + [barra()])
    texto = salida(capsys, resultados)
    assert "Pasan: 17 de 20 = 85 %" in texto
    assert "PASADA NO VÁLIDA" in texto


def test_resumen_barra_de_comprobacion_fuera_de_limite_invalida_la_pasada(capsys):
    texto = salida(capsys, evaluadas(MEDIDAS_MIN) + [barra(error=ERROR_MAX_MM + 1)])
    assert "Barra de comprobación: NO" in texto
    assert "PASADA NO VÁLIDA" in texto


def test_resumen_sin_barra_de_comprobacion_no_es_valida(capsys):
    texto = salida(capsys, evaluadas(MEDIDAS_MIN))
    assert "Barra de comprobación: NO (o falta)" in texto
    assert "PASADA NO VÁLIDA" in texto


def test_resumen_las_filas_dudosas_no_cuentan_y_se_listan_para_repetir(capsys):
    dudosas = evaluadas(3, prefijo="dudosa", dispersion=DISPERSION_MAX_MM + 1)
    texto = salida(capsys, evaluadas(MEDIDAS_MIN) + dudosas + [barra()])
    assert "Medidas fiables: 20" in texto
    assert "A repetir (3):" in texto
    assert "dudosa0" in texto
    assert "PASADA VÁLIDA" in texto


def test_resumen_error_medio_y_maximo_no_cuentan_la_barra(capsys):
    resultados = (evaluadas(1, prefijo="a", error=1.0) + evaluadas(1, prefijo="b", error=-0.5)
                  + [barra(error=1.5)])
    texto = salida(capsys, resultados)
    assert "Error medio con signo: +0.25 mm" in texto
    assert "Error máximo: 1.00 mm (medida a0, largo_banco)" in texto


def test_resumen_sin_medidas_fiables_no_rompe(capsys):
    texto = salida(capsys, evaluadas(3, dispersion=DISPERSION_MAX_MM + 1))
    assert "Error medio con signo" not in texto
    assert "PASADA NO VÁLIDA" in texto


def test_resumen_evalua_cada_pasada_por_separado(capsys):
    buena = evaluadas(MEDIDAS_MIN, prefijo="c", pasada=1.5) + [barra(pasada=1.5)]
    corta = evaluadas(3, prefijo="l", pasada=3.0) + [barra(pasada=3.0)]
    texto = salida(capsys, buena + corta)
    assert "=== Pasada a 1.5 m ===" in texto
    assert "=== Pasada a 3.0 m ===" in texto
    assert texto.count("PASADA VÁLIDA") == 1
    assert texto.count("PASADA NO VÁLIDA") == 1


def test_script_lee_un_csv_y_muestra_el_resumen(tmp_path):
    ruta = tmp_path / "medidas.csv"
    ruta.write_text(CABECERA
                    + "1,largo_banco,1.5,1500.0,1501.0,1500.5,1502.1\n"
                    + "2,barra_comprobacion,1.5,500.0,500.0,500.5,500.8\n", encoding="utf-8")
    resultado = lanzar(ruta)
    assert resultado.returncode == 0
    assert "1 | largo_banco" in resultado.stdout
    assert "=== Pasada a 1.5 m ===" in resultado.stdout
    assert "PASADA NO VÁLIDA" in resultado.stdout


FILA_OK = "1,largo_banco,1.5,1500.0,1501.0,1500.5,1502.1\n"


def csv_con(tmp_path, texto, nombre="medidas.csv"):
    """Crea un CSV de prueba con el texto indicado y devuelve su ruta."""
    ruta = tmp_path / nombre
    ruta.write_text(texto, encoding="utf-8")
    return ruta


def comprobar_error(resultado, *frases):
    """Comprueba que el script terminó con un mensaje claro y sin traza de error."""
    assert resultado.returncode == 1
    assert "Traceback" not in resultado.stderr
    for frase in frases:
        assert frase in resultado.stdout


def test_sin_argumentos_muestra_el_uso():
    comprobar_error(lanzar(), "Uso:")


def test_con_demasiados_argumentos_muestra_el_uso():
    comprobar_error(lanzar("a.csv", "b.csv"), "Uso:")


def test_archivo_inexistente_da_error_claro(tmp_path):
    comprobar_error(lanzar(tmp_path / "no_existe.csv"), "no se encuentra el archivo")


def test_una_carpeta_en_vez_de_archivo_da_error_claro(tmp_path):
    comprobar_error(lanzar(tmp_path), "no se encuentra el archivo")


def test_falta_una_columna(tmp_path):
    ruta = csv_con(tmp_path, "id,tipo,pasada_m,manual_1,manual_2,manual_3\n"
                             "1,largo_banco,1.5,1500.0,1501.0,1500.5\n")
    comprobar_error(lanzar(ruta), "Faltan columnas", "modelo")


def test_linea_en_blanco_antes_de_la_cabecera(tmp_path):
    comprobar_error(lanzar(csv_con(tmp_path, "\n" + CABECERA + FILA_OK)),
                    "Faltan columnas", "sin líneas en blanco")


def test_archivo_vacio(tmp_path):
    comprobar_error(lanzar(csv_con(tmp_path, "")), "Faltan columnas")


def test_solo_cabecera_no_tiene_medidas(tmp_path):
    comprobar_error(lanzar(csv_con(tmp_path, CABECERA)), "ninguna medida")


def test_celda_vacia(tmp_path):
    ruta = csv_con(tmp_path, CABECERA + "1,largo_banco,1.5,1500.0,,1500.5,1502.1\n")
    comprobar_error(lanzar(ruta), "Línea 2", "manual_2", "vacía")


def test_id_vacio(tmp_path):
    ruta = csv_con(tmp_path, CABECERA + ",largo_banco,1.5,1500.0,1501.0,1500.5,1502.1\n")
    comprobar_error(lanzar(ruta), "Línea 2", "'id'", "vacía")


def test_fila_con_menos_celdas_que_columnas(tmp_path):
    ruta = csv_con(tmp_path, CABECERA + "1,largo_banco,1.5,1500.0,1501.0\n")
    comprobar_error(lanzar(ruta), "Línea 2", "manual_3", "vacía")


def test_numero_escrito_con_texto(tmp_path):
    ruta = csv_con(tmp_path, CABECERA + "1,largo_banco,1.5,1500.0,1501.0,1500.5,mil\n")
    comprobar_error(lanzar(ruta), "Línea 2", "'mil'", "modelo", "no es un número")


def test_coma_decimal_entre_comillas(tmp_path):
    ruta = csv_con(tmp_path, CABECERA + '1,largo_banco,1.5,1500.0,1501.0,1500.5,"1502,1"\n')
    comprobar_error(lanzar(ruta), "'1502,1'", "punto decimal")


def test_coma_decimal_sin_comillas_crea_celdas_de_mas(tmp_path):
    ruta = csv_con(tmp_path, CABECERA + "1,largo_banco,1.5,1500.0,1501.0,1500.5,1502,1\n")
    comprobar_error(lanzar(ruta), "Línea 2", "más celdas que columnas", "punto")


def test_numero_no_finito(tmp_path):
    ruta = csv_con(tmp_path, CABECERA + "1,largo_banco,1.5,1500.0,1501.0,1500.5,nan\n")
    comprobar_error(lanzar(ruta), "Línea 2", "modelo")


def test_csv_con_bom_de_excel_se_lee_bien(tmp_path):
    ruta = tmp_path / "medidas.csv"
    ruta.write_text(CABECERA + FILA_OK, encoding="utf-8-sig")
    resultado = lanzar(ruta)
    assert resultado.returncode == 0
    assert "1 | largo_banco" in resultado.stdout


def test_leer_medidas_lanza_error_con_el_numero_de_linea(tmp_path):
    ruta = csv_con(tmp_path, CABECERA + FILA_OK + "2,alto_respaldo,1.5,412.0,x,411.5,411.2\n")
    with pytest.raises(ErrorCSV, match="Línea 3"):
        leer_medidas(ruta)