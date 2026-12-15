

import sys
import pathlib
from PIL import Image, ExifTags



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

    return {
        "resolucion": resolucion,
        "modelo": base.get("Model"),
        "fecha": toma.get("DateTimeOriginal"),
        "lat": lat,
        "lon": lon,
    }


def si_no(valor):
    return "sí" if valor else "no"


def a_decimal(valores, ref):
    """Convierte coordenadas GPS de grados, minutos y segundos a decimal."""
    grados, minutos, segundos = [float(x) for x in valores]
    decimal = grados + minutos / 60 + segundos / 3600
    if ref in ["S", "W"]:
        decimal *= -1
    return decimal


def gps_valido(lat, lon):
    """Devuelve True si las coordenadas son válidas."""
    return lat is not None and lon is not None and -90 <= lat <= 90 and -180 <= lon <= 180 and (lat != 0 or lon != 0)


def listar_pics(carpeta):
    """Lista los JPG de la carpeta con sus metadatos."""
    pics = [p for p in sorted(carpeta.iterdir()) if p.suffix.lower() == ".jpg"]
    if not pics:
        print(f"No se encontraron fotos JPG en la carpeta {carpeta}.")
        sys.exit(1)
    for pic in pics:
        datos = leer_metadatos(pic)
        ancho, alto = datos["resolucion"]
        print(f"{pic.name} | {ancho}x{alto} | "
            f"Modelo: {si_no(datos['modelo'])} | "
            f"Fecha: {si_no(datos['fecha'])} | "
            f"Lat: {datos['lat']} | Lon: {datos['lon']} | "
            f"GPS válido: {si_no(gps_valido(datos['lat'], datos['lon']))}")
    print(f"Total: {len(pics)} fotos")

  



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