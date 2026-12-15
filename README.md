# QA Drone

Proyecto inicial para verificar metadatos EXIF y nitidez en fotografias realizadas con drones para procesos de fotogrametria.

## Que hace

Analiza todos los archivos `.jpg` de una carpeta y muestra por cada foto:

- Resolucion de la imagen
- Modelo de camara o dron
- Fecha original de la toma
- Coordenadas GPS en grados, minutos y segundos
- Validez basica de las coordenadas GPS
- Nivel de nitidez

Tambien calcula:

- La mediana de nitidez del conjunto
- Un limite orientativo basado en el 75 % de esa mediana
- Las fotos cuyo nivel de nitidez esta por debajo del limite
- Un aviso si la mediana esta por debajo del minimo orientativo de 600

El metodo de nitidez usa OpenCV y mide la varianza del operador Laplaciano sobre una version reducida de la imagen. El umbral actual es provisional y esta pensado para revisiones iniciales.

## Requisitos

- Python 3
- Pillow
- OpenCV
- NumPy

Las dependencias estan indicadas en `requirements.txt`.

## Instalacion

Desde la carpeta del proyecto:

```bash
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Uso

Pasa como argumento la carpeta que contiene las fotos:

```bash
python revisor_fotos.py "C:\ruta\a\las\fotografias"
```

Si no se indica una carpeta o la ruta no existe, el script muestra un error. La carpeta debe existir y contener al menos un archivo `.jpg`.

Ejemplo de salida:

```text
DJI_0001.JPG | 4000x3000 | Modelo: sí | Fecha: sí | Lat: 40° 12' 34.56" N | Lon: 3° 7' 48.90" W | GPS válido: sí | Nitidez: 1250.4

Mediana de nitidez: 1180.5 | Límite (75 %): 885.4
Fotos sospechosas de desenfoque: 2 de 10
  DJI_0008.JPG | 420.3 | 36 % de la mediana
  DJI_0009.JPG | 510.8 | 43 % de la mediana
```
