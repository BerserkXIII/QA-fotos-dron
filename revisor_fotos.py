

import sys
import csv
import cv2
import math
import pathlib
import statistics
from datetime import datetime
from PIL import Image, ExifTags


UMBRAL_NITIDEZ = 0.75  # fracción de la mediana
NITIDEZ_MINIMA =    600   # solo avisa; provisional, calibrado con fotos de sol
NIVEL_QUEMADO = 250   # píxeles con brillo igual o superior cuentan como quemados
NIVEL_OSCURO = 5      # píxeles con brillo igual o inferior cuentan como oscuros
LIMITE_QUEMADO = 1.0   # % máximo de píxeles quemados
LIMITE_OSCURO = 5.0    # % máximo de píxeles oscuros
LIMITE_SALTO_GPS_M = 5   # metros máximos entre dos fotos consecutivas
LIMITE_PAUSA_S = 60   # segundos máximos entre dos fotos consecutivas


def nitidez(imagen):
    """Nitidez de una imagen en gris: cuanto más alto, más nítida."""
    reducida = cv2.resize(imagen, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    return cv2.Laplacian(reducida, cv2.CV_64F).var()


def exposicion(imagen):
    """Devuelve el % de píxeles quemados y el % de píxeles oscuros."""
    quemado = (imagen >= NIVEL_QUEMADO).mean() * 100
    oscuro = (imagen <= NIVEL_OSCURO).mean() * 100
    return quemado, oscuro


def leer_metadatos(ruta):
    """Devuelve la resolución y los metadatos que nos interesan de una foto."""
    with Image.open(ruta) as img:
        resolucion = img.size
        exif = img.getexif()

        # Los tres "cajones" de metadatos, con nombres legibles en vez de números
        base = {ExifTags.TAGS.get(k, k): v for k, v in exif.items()}
        toma = {ExifTags.TAGS.get(k, k): v for k, v in exif.get_ifd(0x8769).items()}
        gps = {ExifTags.GPSTAGS.get(k, k): v for k, v in exif.get_ifd(0x8825).items()}
    lat = None
    lon = None
    if gps.get("GPSLatitude") and gps.get("GPSLatitudeRef"):
        lat = a_decimal(gps["GPSLatitude"], gps["GPSLatitudeRef"])
    if gps.get("GPSLongitude") and gps.get("GPSLongitudeRef"):
        lon = a_decimal(gps["GPSLongitude"], gps["GPSLongitudeRef"])
    imagen = cv2.imread(str(ruta), cv2.IMREAD_GRAYSCALE)
    if imagen is None:
        valor = None
        quemado, oscuro = None, None
    else:
        valor = nitidez(imagen)
        quemado, oscuro = exposicion(imagen)
    return {
        "resolucion": resolucion,
        "modelo": base.get("Model"),
        "fecha": toma.get("DateTimeOriginal"),
        "lat": lat,
        "lon": lon,
        "nitidez": round(valor, 1) if valor is not None else None,
        "quemado": round(quemado, 2) if quemado is not None else None,
        "oscuro": round(oscuro, 2) if oscuro is not None else None,
        "iso": toma.get("ISOSpeedRatings"),
        "tiempo": toma.get("ExposureTime"),
        "apertura": toma.get("FNumber"),
        "nombre": ruta.name,
    }


def si_no(valor):
    return "sí" if valor else "no"


def formato_tiempo(t):
    """Muestra el tiempo de exposición como fracción: 1/3000."""
    if t is None or float(t) == 0:
        return "?"
    return f"1/{round(1 / float(t))}"


def a_decimal(valores, ref):
    """Convierte coordenadas GPS de grados, minutos y segundos a decimal."""
    grados, minutos, segundos = [float(x) for x in valores]
    decimal = grados + minutos / 60 + segundos / 3600
    if ref in ["S", "W"]:
        decimal *= -1
    return decimal


def a_grados(valor, letras):
    """Convierte una coordenada decimal a texto en grados, minutos y segundos."""
    if valor is None:
        return "sin GPS"
    letra = letras[0] if valor >= 0 else letras[1]
    valor = abs(valor)
    grados = int(valor)
    resto = (valor - grados) * 60
    minutos = int(resto)
    segundos = (resto - minutos) * 60
    return f"{grados}° {minutos}' {segundos:.2f}\" {letra}"


def gps_valido(lat, lon):
    """Devuelve True si las coordenadas son válidas."""
    return lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180 and (lat != 0 or lon != 0)


def distancia_m(lat1, lon1, lat2, lon2):
    """Distancia aproximada en metros entre dos puntos cercanos."""
    metros_por_grado = 111_000
    dy = (lat2 - lat1) * metros_por_grado
    dx = (lon2 - lon1) * metros_por_grado * math.cos(math.radians((lat1 + lat2) / 2))
    return math.hypot(dx, dy)


def diferencias_set(todos):
    """Indica qué datos no son iguales en todas las fotos."""
    tamanos = sorted({f"{d['resolucion'][0]}x{d['resolucion'][1]}" for d in todos})
    camaras = sorted({str(d["modelo"]) for d in todos})
    isos = {str(d["iso"]) for d in todos}
    tiempos = {formato_tiempo(d["tiempo"]) for d in todos}
    aperturas = {str(d["apertura"]) for d in todos}
    cambian = [nombre for nombre, valores in (("ISO", isos), ("velocidad", tiempos), ("apertura", aperturas))
               if len(valores) > 1]
    return {"tamanos": tamanos, "camaras": camaras, "exposicion": cambian}


def analizar_nitidez(todos):
    """Devuelve la mediana, el límite y las fotos sospechosas de desenfoque."""
    valores = [(d["nitidez"], d["nombre"]) for d in todos if d["nitidez"] is not None]
    if not valores:
        return None
    mediana = statistics.median([v for v, _ in valores])
    limite = mediana * UMBRAL_NITIDEZ
    sospechosas = [(v, n) for v, n in sorted(valores) if v < limite]
    return {"mediana": mediana, "limite": limite, "sospechosas": sospechosas, "total": len(valores)}


def analizar_exposicion(todos):
    """Devuelve las fotos con demasiados píxeles quemados y con demasiados oscuros."""
    quemadas = [(d["quemado"], d["nombre"]) for d in todos
                if d["quemado"] is not None and d["quemado"] > LIMITE_QUEMADO]
    oscuras = [(d["oscuro"], d["nombre"]) for d in todos
               if d["oscuro"] is not None and d["oscuro"] > LIMITE_OSCURO]
    return {"quemadas": quemadas, "oscuras": oscuras}


def analizar_gps(todos):
    """Devuelve los saltos de GPS mayores que el límite entre fotos consecutivas."""
    posiciones = [(d["nombre"], d["lat"], d["lon"]) for d in todos if gps_valido(d["lat"], d["lon"])]
    saltos = []
    for (nombre1, lat1, lon1), (nombre2, lat2, lon2) in zip(posiciones, posiciones[1:]):
        metros = distancia_m(lat1, lon1, lat2, lon2)
        if metros > LIMITE_SALTO_GPS_M:
            saltos.append((metros, nombre1, nombre2))
    return saltos


def analizar_fechas(todos):
    """Devuelve los días distintos y las pausas largas entre fotos consecutivas."""
    fechas = [(d["nombre"], datetime.strptime(d["fecha"], "%Y:%m:%d %H:%M:%S")) for d in todos if d["fecha"]]
    dias = sorted({momento.strftime("%d-%m-%Y") for _, momento in fechas})
    pausas = []
    for (nombre1, hora1), (nombre2, hora2) in zip(fechas, fechas[1:]):
        segundos = (hora2 - hora1).total_seconds()
        if segundos > LIMITE_PAUSA_S:
            pausas.append((segundos, nombre1, nombre2))
    return {"dias": dias, "pausas": pausas}


def linea_foto(d):
    """Devuelve el texto de la línea del listado para una foto."""
    ancho, alto = d["resolucion"]
    return (f"{d['nombre']} | {ancho}x{alto} | "
            f"Modelo: {si_no(d['modelo'])} | "
            f"Fecha: {si_no(d['fecha'])} | "
            f"Lat: {a_grados(d['lat'], ('N', 'S'))} | "
            f"Lon: {a_grados(d['lon'], ('E', 'W'))} | "
            f"GPS válido: {si_no(gps_valido(d['lat'], d['lon']))} |"
            f"Nitidez: {d['nitidez']} | "
            f"Quemado: {d['quemado']}% | "
            f"Oscuro: {d['oscuro']}% | ")


def imprimir_informe(todos):
    """Analiza la tanda y imprime el informe final."""
    nit = analizar_nitidez(todos)
    if nit:
        mediana = nit["mediana"]
        limite = nit["limite"]
        sospechosas = nit["sospechosas"]
        print(f"\nMediana de nitidez: {mediana:.1f} | Límite ({UMBRAL_NITIDEZ:.0%}): {limite:.1f}")
        if mediana < NITIDEZ_MINIMA:
            print(f"AVISO: la mediana está por debajo del mínimo orientativo ({NITIDEZ_MINIMA}). "
                  "Revisa a mano unas fotos al 100 % de zoom.")
        print(f"Fotos sospechosas de desenfoque: {len(sospechosas)} de {nit['total']}")
        for valor, nombre in sospechosas:
            print(f"  {nombre} | {valor} | {valor / mediana:.0%} de la mediana")
    expo = analizar_exposicion(todos)
    quemadas = expo["quemadas"]
    oscuras = expo["oscuras"]
    print(f"\nFotos con zonas quemadas (más del {LIMITE_QUEMADO}%): {len(quemadas)} de {len(todos)}")
    for valor, nombre in sorted(quemadas, reverse=True):
        print(f"  {nombre} | Quemado: {valor}%")
    print(f"Fotos con zonas oscuras (más del {LIMITE_OSCURO}%): {len(oscuras)} de {len(todos)}")
    for valor, nombre in sorted(oscuras, reverse=True):
        print(f"  {nombre} | Oscuro: {valor}%")
    dif = diferencias_set(todos)
    if len(dif["tamanos"]) > 1:
        print(f"\nAVISO: las fotos tienen tamaños distintos ({', '.join(dif['tamanos'])}). "
              "En el protocolo todas deben ser iguales: revisa la configuración del dron.")
    if len(dif["camaras"]) > 1:
        print(f"\nAVISO: las fotos vienen de cámaras distintas ({', '.join(dif['camaras'])}).")
    if dif["exposicion"]:
        print(f"\nAVISO: la exposición cambia entre fotos ({', '.join(dif['exposicion'])}); "
              "probablemente está en automático. Fíjala en manual: ISO lo más bajo posible "
              "y una velocidad que no cambies durante el vuelo.")
    saltos = analizar_gps(todos)
    if saltos:
        print(f"\nAVISO: salto de GPS de más de {LIMITE_SALTO_GPS_M} m entre fotos consecutivas ({len(saltos)}):")
        for metros, antes, despues in sorted(saltos, reverse=True):
            print(f"  {antes} -> {despues} | {metros:.1f} m")
    info_fechas = analizar_fechas(todos)
    if len(info_fechas["dias"]) > 1:
        print(f"\nAVISO: las fotos son de días distintos ({', '.join(info_fechas['dias'])}).")
    if info_fechas["pausas"]:
        print(f"\nAVISO: pausa de más de {LIMITE_PAUSA_S} s entre fotos consecutivas ({len(info_fechas['pausas'])}):")
        for segundos, antes, despues in sorted(info_fechas["pausas"], reverse=True):
            print(f"  {antes} -> {despues} | {segundos:.0f} s")


def leer_carpeta(carpeta):
    """Lee los JPG de la carpeta y devuelve la lista de datos de cada foto."""
    pics = [p for p in sorted(carpeta.iterdir()) if p.suffix.lower() == ".jpg"]
    return [leer_metadatos(pic) for pic in pics]


def escribir_csv(todos, ruta):
    """Guarda un CSV con una fila por foto y si hay que revisarla."""
    nit = analizar_nitidez(todos)
    borrosas = {nombre for _, nombre in nit["sospechosas"]} if nit else set()
    expo = analizar_exposicion(todos)
    quemadas = {nombre for _, nombre in expo["quemadas"]}
    oscuras = {nombre for _, nombre in expo["oscuras"]}
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["nombre", "ancho", "alto", "nitidez", "quemado_pct", "oscuro_pct",
                           "iso", "tiempo", "apertura", "fecha",
                           "borrosa", "quemada", "oscura", "estado"])
        for d in todos:
            ancho, alto = d["resolucion"]
            es_borrosa = d["nombre"] in borrosas
            es_quemada = d["nombre"] in quemadas
            es_oscura = d["nombre"] in oscuras
            estado = "REVISAR" if (es_borrosa or es_quemada or es_oscura) else "OK"
            escritor.writerow([d["nombre"], ancho, alto, d["nitidez"], d["quemado"], d["oscuro"],
                               d["iso"], formato_tiempo(d["tiempo"]), d["apertura"], d["fecha"],
                               si_no(es_borrosa), si_no(es_quemada), si_no(es_oscura), estado])


def listar_pics(carpeta, ruta_csv=None):
    """Lee la carpeta, imprime cada foto y el informe final."""
    todos = leer_carpeta(carpeta)
    if not todos:
        print(f"No se encontraron fotos JPG en la carpeta {carpeta}.")
        sys.exit(1)
    for datos in todos:
        print(linea_foto(datos))
    imprimir_informe(todos)
    if ruta_csv:
        escribir_csv(todos, ruta_csv)
        print(f"\nInforme guardado en {ruta_csv}")
  


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        print("Uso: python revisor_fotos.py <carpeta> [informe.csv]")
        sys.exit(1)
    carpeta = pathlib.Path(sys.argv[1])
    if not carpeta.is_dir():
        print("Error: La ruta especificada no es una carpeta válida.")
        sys.exit(1)
    ruta_csv = pathlib.Path(sys.argv[2]) if len(sys.argv) == 3 else None
    listar_pics(carpeta, ruta_csv)