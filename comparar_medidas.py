


import csv
import pathlib
import sys
import statistics


ERROR_MAX_MM = 2.0        # error máximo permitido por medida
DISPERSION_MAX_MM = 1.0   # máxima diferencia permitida entre las 3 medidas a mano
PORCENTAJE_MIN = 90.0     # % de medidas que deben pasar
MEDIDAS_MIN = 20          # mínimo de medidas fiables por pasada
TIPO_BARRA = "barra_comprobacion"

def leer_medidas(ruta):
    """Lee el CSV de medidas y devuelve una lista de filas con los números ya convertidos."""
    filas = []
    with open(ruta, newline="", encoding="utf-8") as archivo:
        for fila in csv.DictReader(archivo):
            filas.append({
                "id": fila["id"],
                "tipo": fila["tipo"],
                "pasada_m": float(fila["pasada_m"]),
                "manuales": [float(fila["manual_1"]), float(fila["manual_2"]), float(fila["manual_3"])],
                "modelo": float(fila["modelo"]),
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
    resultados = []
    for fila in leer_medidas(pathlib.Path(sys.argv[1])):
        r = evaluar(fila)
        resultados.append(r)
        print(f"{r['id']} | {r['tipo']} | referencia {r['referencia']:.2f} | modelo {r['modelo']} | "
              f"error {r['error']:+.2f} mm | dispersión {r['dispersion']:.1f} | {veredicto(r)}")
    resumen(resultados)