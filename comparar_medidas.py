


import csv
import pathlib
import sys
import statistics
import math



ERROR_MAX_MM = 2.0        # error máximo permitido por medida
DISPERSION_MAX_MM = 1.0   # máxima diferencia permitida entre las 3 medidas a mano
PORCENTAJE_MIN = 90.0     # % de medidas que deben pasar
MEDIDAS_MIN = 20          # mínimo de medidas fiables por pasada
TIPO_BARRA = "barra_comprobacion"


CAMPOS = ["id", "tipo", "pasada_m", "manual_1", "manual_2", "manual_3", "modelo"]


class ErrorCSV(Exception):
    """Error en la forma o el contenido del CSV de medidas."""


def texto(fila, campo, linea):
    """Devuelve el contenido de una celda; si está vacía, lanza ErrorCSV."""
    valor = (fila[campo] or "").strip()
    if not valor:
        raise ErrorCSV(f"Línea {linea}: la celda '{campo}' está vacía.")
    return valor


def numero(fila, campo, linea):
    """Convierte una celda en número; si no se puede, lanza ErrorCSV."""
    contenido = texto(fila, campo, linea)
    try:
        valor = float(contenido)
    except ValueError:
        raise ErrorCSV(f"Línea {linea}: '{contenido}' en '{campo}' no es un número. "
                       "Usa punto decimal (1500.5) y sin unidades.")
    if not math.isfinite(valor):
        raise ErrorCSV(f"Línea {linea}: '{contenido}' en '{campo}' no es un número válido.")
    return valor


def leer_medidas(ruta):
    """Lee el CSV de medidas y devuelve una lista de filas con los números ya convertidos."""
    filas = []
    with open(ruta, newline="", encoding="utf-8-sig") as archivo:
        lector = csv.DictReader(archivo)
        faltan = [c for c in CAMPOS if c not in (lector.fieldnames or [])]
        if faltan:
            raise ErrorCSV(f"Faltan columnas en la primera línea: {', '.join(faltan)}. "
                           f"Debe contener: {','.join(CAMPOS)} (sin líneas en blanco antes).")
        for fila in lector:
            linea = lector.line_num
            if None in fila:
                raise ErrorCSV(f"Línea {linea}: hay más celdas que columnas. "
                               "¿Escribiste los decimales con coma? Usa punto (1500.5).")
            filas.append({
                "id": texto(fila, "id", linea),
                "tipo": texto(fila, "tipo", linea),
                "pasada_m": numero(fila, "pasada_m", linea),
                "manuales": [numero(fila, c, linea) for c in ("manual_1", "manual_2", "manual_3")],
                "modelo": numero(fila, "modelo", linea),
            })
    return filas


def evaluar(fila):
    """Calcula referencia, dispersión, error y si la medida pasa."""
    manuales = fila["manuales"]
    referencia = statistics.mean(manuales)
    dispersion = max(manuales) - min(manuales)
    error = fila["modelo"] - referencia

    resultado = dict(fila)
    resultado["referencia"] = referencia
    resultado["dispersion"] = dispersion
    resultado["error"] = error
    resultado["fiable"] = dispersion <= DISPERSION_MAX_MM
    resultado["pasa"] = abs(error) <= ERROR_MAX_MM
    return resultado


def veredicto(r):
    if not r["fiable"]:
        return "REPETIR MEDIDA"
    return "PASA" if r["pasa"] else "FALLA"


def resumen(resultados):
    """Imprime, para cada pasada, si cumple los criterios de aceptación."""
    for pasada in sorted({r["pasada_m"] for r in resultados}):
        filas = [r for r in resultados if r["pasada_m"] == pasada]
        barras = [r for r in filas if r["tipo"] == TIPO_BARRA]
        medidas = [r for r in filas if r["tipo"] != TIPO_BARRA and r["fiable"]]
        repetir = [r for r in filas if not r["fiable"]]
        aciertos = [r for r in medidas if r["pasa"]]

        porcentaje = len(aciertos) / len(medidas) * 100 if medidas else 0.0
        suficientes = len(medidas) >= MEDIDAS_MIN
        porcentaje_ok = porcentaje >= PORCENTAJE_MIN
        barra_ok = bool(barras) and all(b["fiable"] and b["pasa"] for b in barras)

        print(f"\n=== Pasada a {pasada} m ===")
        print(f"Medidas fiables: {len(medidas)} (mínimo {MEDIDAS_MIN}): {'OK' if suficientes else 'INSUFICIENTES'}")
        print(f"Pasan: {len(aciertos)} de {len(medidas)} = {porcentaje:.0f} % (mínimo {PORCENTAJE_MIN:.0f} %): {'OK' if porcentaje_ok else 'NO'}")
        if medidas:
            sesgo = statistics.mean([r["error"] for r in medidas])
            peor_error, peor_id, peor_tipo = max([(abs(r["error"]), r["id"], r["tipo"]) for r in medidas])
            print(f"Error medio con signo: {sesgo:+.2f} mm | Error máximo: {peor_error:.2f} mm (medida {peor_id}, {peor_tipo})")
        print(f"Barra de comprobación: {'OK' if barra_ok else 'NO (o falta)'}")
        if repetir:
            print(f"A repetir ({len(repetir)}):")
            for r in repetir:
                print(f"  - {r['id']} {r['tipo']}")
        print("RESULTADO:", "PASADA VÁLIDA" if suficientes and porcentaje_ok and barra_ok else "PASADA NO VÁLIDA")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python comparar_medidas.py <medidas.csv>")
        sys.exit(1)
    ruta = pathlib.Path(sys.argv[1])
    if not ruta.is_file():
        print(f"Error: no se encuentra el archivo {ruta}.")
        sys.exit(1)
    try:
        filas = leer_medidas(ruta)
    except ErrorCSV as error:
        print(f"Error: {error}")
        sys.exit(1)
    if not filas:
        print("Error: el archivo no tiene ninguna medida debajo de la cabecera.")
        sys.exit(1)
    resultados = []
    for fila in filas:
        r = evaluar(fila)
        resultados.append(r)
        print(f"{r['id']} | {r['tipo']} | referencia {r['referencia']:.2f} | modelo {r['modelo']} | "
              f"error {r['error']:+.2f} mm | dispersión {r['dispersion']:.1f} | {veredicto(r)}")
    resumen(resultados)