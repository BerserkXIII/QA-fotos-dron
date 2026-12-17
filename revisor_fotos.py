

import sys
import pathlib
import cv2
import statistics
from PIL import Image, ExifTags


UMBRAL_NITIDEZ = 0.75  # fracción de la mediana
NITIDEZ_MINIMA =    600   # solo avisa; provisional, calibrado con fotos de sol
NIVEL_QUEMADO = 250   # píxeles con brillo igual o superior cuentan como quemados
NIVEL_OSCURO = 5      # píxeles con brillo igual o inferior cuentan como oscuros
LIMITE_QUEMADO = 1.0   # % máximo de píxeles quemados
LIMITE_OSCURO = 5.0    # % máximo de píxeles oscuros


def nitidez(ruta):
    """Devuelve un número de nitidez: cuanto más alto, más nítida es la foto."""
    imagen = cv2.imread(str(ruta), cv2.IMREAD_GRAYSCALE)
    if imagen is None:
        return None
    reducida = cv2.resize(imagen, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    return cv2.Laplacian(reducida, cv2.CV_64F).var()


def exposicion(ruta):
    """Devuelve el % de píxeles quemados y el % de píxeles oscuros de una foto."""
    imagen = cv2.imread(str(ruta), cv2.IMREAD_GRAYSCALE)
    if imagen is None:
        return None, None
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
    quemado, oscuro = exposicion(ruta)
    lat = None
    lon = None
    if gps.get("GPSLatitude") and gps.get("GPSLatitudeRef"):
        lat = a_decimal(gps["GPSLatitude"], gps["GPSLatitudeRef"])
    if gps.get("GPSLongitude") and gps.get("GPSLongitudeRef"):
        lon = a_decimal(gps["GPSLongitude"], gps["GPSLongitudeRef"])

    valor = nitidez(ruta)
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


def listar_pics(carpeta):
    """Lista los JPG de la carpeta con sus metadatos."""
    pics = [p for p in sorted(carpeta.iterdir()) if p.suffix.lower() == ".jpg"]
    if not pics:
        print(f"No se encontraron fotos JPG en la carpeta {carpeta}.")
        sys.exit(1)
    valores = []
    quemadas = []
    oscuras = []
    isos = []
    tiempos = []
    aperturas = []
    resoluciones = []
    modelos = []
    for pic in pics:
        datos = leer_metadatos(pic)
        if datos["quemado"] is not None:
            if datos["quemado"] > LIMITE_QUEMADO:
                quemadas.append((datos["quemado"], pic.name))
        if datos["oscuro"] is not None:
            if datos["oscuro"] > LIMITE_OSCURO:
                oscuras.append((datos["oscuro"], pic.name))
        if datos["nitidez"] is not None:
            valores.append((datos["nitidez"], pic.name))
        ancho, alto = datos["resolucion"]
        print(f"{pic.name} | {ancho}x{alto} | "
            f"Modelo: {si_no(datos['modelo'])} | "
            f"Fecha: {si_no(datos['fecha'])} | "
            f"Lat: {a_grados(datos['lat'], ('N', 'S'))} | "
            f"Lon: {a_grados(datos['lon'], ('E', 'W'))} | "
            f"GPS válido: {si_no(gps_valido(datos['lat'], datos['lon']))} |"
            f"Nitidez: {datos['nitidez']} | "
            f"Quemado: {datos['quemado']}% | "
            f"Oscuro: {datos['oscuro']}% | ")
        isos.append(str(datos["iso"]))
        tiempos.append(formato_tiempo(datos["tiempo"]))
        aperturas.append(str(datos["apertura"]))
        resoluciones.append(datos["resolucion"])
        modelos.append(datos["modelo"])                    
    if valores:
        mediana = statistics.median([v for v, _ in valores])
        limite = mediana * UMBRAL_NITIDEZ
        sospechosas = [(v, n) for v, n in sorted(valores) if v < limite]
        print(f"\nMediana de nitidez: {mediana:.1f} | Límite ({UMBRAL_NITIDEZ:.0%}): {limite:.1f}")
        if mediana < NITIDEZ_MINIMA:
            print(f"AVISO: la mediana está por debajo del mínimo orientativo ({NITIDEZ_MINIMA}). "
                  "Revisa a mano unas fotos al 100 % de zoom.")
        print(f"Fotos sospechosas de desenfoque: {len(sospechosas)} de {len(valores)}")
        for valor, nombre in sospechosas:
            print(f"  {nombre} | {valor} | {valor / mediana:.0%} de la mediana")
    print(f"\nFotos con zonas quemadas (más del {LIMITE_QUEMADO}%): {len(quemadas)} de {len(pics)}")
    for valor, nombre in sorted(quemadas, reverse=True):
        print(f"  {nombre} | Quemado: {valor}%")
    print(f"Fotos con zonas oscuras (más del {LIMITE_OSCURO}%): {len(oscuras)} de {len(pics)}")
    for valor, nombre in sorted(oscuras, reverse=True):
        print(f"  {nombre} | Oscuro: {valor}%")
    tamanos = sorted({f"{ancho}x{alto}" for ancho, alto in resoluciones})
    camaras = sorted({str(m) for m in modelos})
    if len(tamanos) > 1:
        print(f"\nAVISO: las fotos tienen tamaños distintos ({', '.join(tamanos)}). "
              "En el protocolo todas deben ser iguales: revisa la configuración del dron.")
    if len(camaras) > 1:
        print(f"\nAVISO: las fotos vienen de cámaras distintas ({', '.join(camaras)}).")
    cambian = [nombre for nombre, lista in (("ISO", isos), ("velocidad", tiempos), ("apertura", aperturas)) if len(set(lista)) > 1]
    if cambian:
        print(f"\nAVISO: la exposición cambia entre fotos ({', '.join(cambian)}); "
              "probablemente está en automático. Fíjala en manual: ISO lo más bajo posible "
              "y una velocidad que no cambies durante el vuelo.")
  



if __name__ == "__main__":
    carpeta = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if len(sys.argv) != 2:
        print("Error: python revisor_fotos.py necesita <carpeta> como argumento.")
        sys.exit(1)
    elif not carpeta.is_dir():
        print("Error: La ruta especificada no es una carpeta válida.")
        sys.exit(1)
    else:
        listar_pics(carpeta)