# QA Drone

Proyecto inicial para verificar los metadatos EXIF de fotografias realizadas con drones y utilizadas en procesos de fotogrametria.

## Que hace

Actualmente analiza los archivos `.jpg` de una carpeta y muestra:

- Resolucion de la imagen
- Modelo de camara o dron
- Fecha original de la toma
- Latitud y longitud
- Validez basica de las coordenadas GPS
- Numero total de fotos encontradas

## Requisitos

- Python 3
- Pillow

## Instalacion

```bash
pip install -r requirements.txt
```

## Uso

Coloca las fotografias en:

```text
%USERPROFILE%\Desktop\gps
```

Ejecuta el script:

```bash
python revisor_fotos.py
```

Ejemplo de salida:

```text
DJI_0001.JPG | 4000x3000 | Modelo: sí | Fecha: sí | Lat: 40.123456 | Lon: -3.123456 | GPS válido: sí
Total: 1 fotos
```
