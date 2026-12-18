# QA Drone

Proyecto inicial para verificar metadatos EXIF y nitidez en fotografías realizadas con drones para procesos de fotogrametría.

## Qué hace

QA Drone ayuda a hacer una revisión previa de un conjunto de fotografías aéreas antes de usarlo en un flujo de fotogrametría. La herramienta no sustituye la inspección visual ni garantiza por sí sola la calidad de un levantamiento; sirve para detectar de forma rápida posibles problemas técnicos y facilitar su corrección antes del procesamiento.

Analiza todos los archivos `.jpg` de una carpeta y muestra, por cada foto:

- Resolución de la imagen.
- Modelo de cámara o dron, si está disponible en los EXIF.
- Fecha y hora original de la toma.
- Coordenadas GPS convertidas y presentadas en grados, minutos y segundos.
- Validez básica de las coordenadas GPS.
- Nivel de nitidez.
- Porcentaje de píxeles quemados.
- Porcentaje de píxeles oscuros.

Además, realiza controles sobre el conjunto completo:

- Calcula la mediana de nitidez y marca imágenes por debajo del 75 % de esa mediana como sospechosas de desenfoque.
- Muestra un aviso si la mediana está por debajo del mínimo orientativo de 600.
- Identifica fotos con más del 1 % de píxeles quemados.
- Identifica fotos con más del 5 % de píxeles oscuros.
- Comprueba si hay cambios de resolución o de cámara entre fotografías.
- Detecta cambios en ISO, velocidad de obturación y apertura que puedan indicar exposición automática.
- Detecta saltos GPS superiores a 5 m entre posiciones consecutivas válidas.
- Detecta pausas superiores a 60 segundos entre fechas consecutivas de las fotografías.
- Comprueba si las fotos proceden de días distintos.

### Metadatos analizados

El script lee diferentes cajones EXIF:

- Metadatos principales de la imagen: resolución y modelo.
- Metadatos de la toma: fecha original y parámetros de exposición, entre ellos ISO, tiempo de exposición y apertura.
- Metadatos GPS: latitud, longitud y sus referencias norte/sur y este/oeste.

Los campos que no existan en una fotografía se muestran como ausentes o no disponibles. Las coordenadas se consideran válidas si están presentes y se encuentran dentro de los rangos geográficos esperados; además, la posición `(0, 0)` se considera inválida.

### Nitidez

La nitidez se calcula convirtiendo la fotografía a escala de grises, reduciéndola al 25 % de su tamaño y aplicando el operador Laplaciano. Se utiliza la varianza del resultado:

- Una varianza mayor suele indicar más bordes y detalle.
- Una varianza menor suele indicar una imagen menos contrastada o desenfocada.
- El resultado depende de la escena, el contenido, la resolución y las condiciones de vuelo, por lo que no es una medida absoluta.

La mediana del conjunto se usa como referencia porque es menos sensible a valores extremos que la media. Una fotografía se considera sospechosa si su nitidez es inferior al 75 % de la mediana.

Los umbrales actuales son orientativos y provisionales: `600` se calibró inicialmente con fotografías tomadas bajo sol. Deben ajustarse con pruebas propias para cada dron, cámara, altura, iluminación y tipo de vuelo.

### Exposición

Se analiza una versión en escala de grises de cada fotografía:

- Un píxel se considera quemado si su brillo es igual o superior a 250.
- Un píxel se considera oscuro si su brillo es igual o inferior a 5.
- La imagen se informa como problemática si supera el 1 % de píxeles quemados o el 5 % de píxeles oscuros.

Estos límites son configurables al inicio de `revisor_fotos.py`. También se avisa si ISO, velocidad o apertura cambian entre fotografías, ya que puede indicar que el modo automático no está fijado.

Para fotogrametría suele recomendarse revisar la configuración manual de la cámara: exposición fija, ISO lo más bajo posible y una velocidad adecuada para evitar movimiento de la aeronave o de la imagen.

### Consistencia del vuelo

Las alertas de GPS y tiempo tienen como finalidad localizar anomalías de captura:

- Un salto GPS compara posiciones válidas consecutivas y avisa si la distancia aproximada supera 5 m.
- La distancia se calcula con una aproximación local a partir de las diferencias de latitud y longitud.
- Una pausa compara las marcas de fecha consecutivas y avisa si supera 60 segundos.
- Las fechas de distintas fotografías también se agrupan por día.

Estas comprobaciones ayudan a detectar vuelos mezclados, posiciones incorrectas, pausas largas o posibles errores de captura, pero no validan por sí mismas la precisión absoluta de las coordenadas.

## Requisitos

- Python 3.
- Pillow.
- OpenCV.
- NumPy.

Las dependencias están indicadas en `requirements.txt`.

## Instalación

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

La ruta debe ser una carpeta existente. El script procesa únicamente archivos cuya extensión sea `.jpg`, sin distinguir mayúsculas de minúsculas. Si no se proporciona exactamente un argumento, la ruta no existe o no contiene fotos JPEG, se muestra un error y la ejecución termina.

Ejemplo de salida:

```text
DJI_0001.JPG | 4000x3000 | Modelo: sí | Fecha: sí | Lat: 40° 12' 34.56" N | Lon: 3° 7' 48.90" W | GPS válido: sí | Nitidez: 1250.4 | Quemado: 0.2% | Oscuro: 1.1%

Mediana de nitidez: 1180.5 | Límite (75 %): 885.4
Fotos sospechosas de desenfoque: 2 de 10
  DJI_0008.JPG | 420.3 | 36 % de la mediana
  DJI_0009.JPG | 510.8 | 43 % de la mediana

Fotos con zonas quemadas (más del 1.0%): ...
Fotos con zonas oscuras (más del 5.0%): ...
```

## Scripts adicionales

### Comparación de medidas

`comparar_medidas.py` evalúa medidas tomadas sobre un modelo frente a medidas manuales registradas en CSV:

```bash
python comparar_medidas.py medidas.csv
```

El CSV debe contener las columnas `id`, `tipo`, `pasada_m`, `manual_1`, `manual_2`, `manual_3` y `modelo`. Puede usarse `ejemplo_medidas.csv` como referencia.

Para cada fila calcula:

- La media de las tres medidas manuales, usada como referencia.
- La dispersión entre las tres medidas manuales.
- El error entre el valor del modelo y la referencia.
- Si la dispersión está dentro del límite permitido.
- Si el error absoluto está dentro del límite permitido.

La barra de comprobación se identifica mediante el valor `barra_comprobacion` en la columna `tipo` y se evalúa aparte de las demás medidas.

### Pruebas de desenfoque

Dentro de `scripts de prueba` hay utilidades para estudiar el comportamiento del algoritmo de nitidez:

- `prueba_desenfoque.py`: calcula la nitidez sobre la imagen original y aplica desenfoques gaussianos con sigmas 1, 2, 4 y 8.
- `prueba_desenfoque2.py`: aplica el mismo análisis después de reducir la imagen, siguiendo el enfoque usado por el programa principal.
- `ver_exif.py`: muestra campos EXIF de toma relevantes para varias fotografías y un resumen de los valores encontrados.

Las utilidades de desenfoque reciben la ruta de una imagen como argumento:

```bash
python "scripts de prueba\prueba_desenfoque.py" "C:\ruta\foto.jpg"
python "scripts de prueba\prueba_desenfoque2.py" "C:\ruta\foto.jpg"
```

`ver_exif.py` recibe una carpeta:

```bash
python "scripts de prueba\ver_exif.py" "C:\ruta\a\las\fotografias"
```

### Limitaciones actuales

- Es un proyecto inicial y algunos umbrales son provisionales.
- Los controles dependen de que las fotografías incluyan EXIF y, en especial, GPS.
- No todos los drones o cámaras almacenan los mismos campos.
- Los saltos GPS son una aproximación y no sustituyen una comprobación georreferenciada.
- Los avisos de nitidez y exposición deben interpretarse junto con una revisión visual.
- El resultado de nitidez puede variar por escena, iluminación, resolución y altura de vuelo.

## Prueba de Precisión

### Criterios de aceptación:

- Longitud de barras: por determinar.
- Error máximo por medida: 2 mm. Es la diferencia entre la medida del modelo y la media de las tres medidas a mano, sin contar el signo.
- Porcentaje que debe pasar: 90 %, con un mínimo de 20 medidas por pasada. Con 20, el 90 % admite como máximo 2 fallos.
- Barra de comprobación: 2 mm. A 3 m de distancia un píxel son ~0,55 mm, y con un error de 1 mm al marcar los puntos, exigir 1 mm sería pedir casi un acierto perfecto. Si con 2 mm sale muy bien, la prueba ya lo dirá.
- Cada pasada (1,5 m y 3 m) se evalúa por separado, para saber a qué distancia sirve el método.
- Si las tres medidas manuales de un mismo punto difieren en más de 1 mm entre sí, se repite la medida.
- Las filas «REPETIR MEDIDA» no cuentan en el porcentaje ni en el mínimo de 20. No se pueden juzgar, así que ni suman ni restan. Se listan aparte. Si hay demasiadas, el mínimo no se alcanza y hay que repetir esas medidas.
- La barra de comprobación no entra en el 90 %. Se juzga sola y no admite ningún fallo.
- Una pasada es válida solo si se cumplen las tres cosas: hay al menos 20 medidas fiables, pasa el 90 % o más, y la barra está bien.
