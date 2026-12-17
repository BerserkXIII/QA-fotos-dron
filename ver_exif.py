


import sys
import pathlib
from collections import Counter
from PIL import Image, ExifTags

CAMPOS = [
    "ISOSpeedRatings",
    "ExposureTime",
    "FNumber",
    "ExposureProgram",
    "ExposureMode",
    "WhiteBalance",
    "ExposureBiasValue",
    "FocalLength",
]


def leer_toma(ruta):
    """Devuelve los datos de la toma de una foto, con nombres legibles."""
    with Image.open(ruta) as img:
        toma = img.getexif().get_ifd(0x8769)
    return {ExifTags.TAGS.get(k, k): v for k, v in toma.items()}


def formatear(campo, valor):
    """Convierte un valor EXIF en texto corto y comparable."""
    if valor is None:
        return "?"
    if campo == "ExposureTime":
        return f"1/{round(1 / float(valor))}" if float(valor) else "?"
    if isinstance(valor, int):
        return str(valor)
    return str(round(float(valor), 2))


carpeta = pathlib.Path(sys.argv[1])
fotos = [p for p in sorted(carpeta.iterdir()) if p.suffix.lower() == ".jpg"]
contadores = {campo: Counter() for campo in CAMPOS}

print("foto | " + " | ".join(CAMPOS))
for foto in fotos:
    toma = leer_toma(foto)
    valores = [formatear(c, toma.get(c)) for c in CAMPOS]
    for campo, valor in zip(CAMPOS, valores):
        contadores[campo][valor] += 1
    print(foto.name, "|", " | ".join(valores))

print(f"\nRESUMEN ({len(fotos)} fotos): valor y nº de fotos que lo tienen")
for campo in CAMPOS:
    print(f"{campo}: {dict(contadores[campo].most_common())}")