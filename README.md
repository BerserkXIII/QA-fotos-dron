# QA Drone

![Tests](https://github.com/BerserkXIII/qa-fotos-dron/actions/workflows/tests.yml/badge.svg)

Herramientas de control de calidad para proyectos de fotogrametría con dron. El proyecto tiene dos partes:

1. Antes de procesar las fotografías, `revisor_fotos.py` hace una revisión técnica de la tanda.
2. Después de generar un modelo 3D, `comparar_medidas.py` compara las medidas obtenidas del modelo con medidas de referencia tomadas a mano.

El objetivo no es demostrar por sí solo la precisión métrica de un levantamiento, sino detectar problemas de captura y proporcionar una prueba reproducible de la calidad del modelo.

## Qué hace el proyecto

### Puerta de calidad antes de procesar

El script `revisor_fotos.py` recibe una carpeta de imágenes y revisa su resolución, metadatos EXIF y características visuales. Sirve para localizar fotografías dudosas antes de incluirlas en el proceso fotogramétrico y para detectar posibles incoherencias de vuelo o configuración.

Uso:

```bash
python revisor_fotos.py <carpeta> [informe.csv]
```

Ejemplo:

```bash
python revisor_fotos.py "C:\fotografias\vuelo-01" informe_vuelo-01.csv
```

El segundo argumento es opcional. Si se indica, se genera un informe CSV.

#### Datos que se revisan

El programa procesa todos los archivos `.jpg`, en mayúsculas o minúsculas, y lee los EXIF principales, los datos de la toma y el bloque GPS. Para el análisis utiliza:

- Resolución.
- Modelo de cámara o dron, cuando está disponible.
- Fecha y hora original de la toma.
- Latitud y longitud.
- Validez básica de las coordenadas GPS.
- Nitidez.
- Porcentaje de píxeles quemados.
- Porcentaje de píxeles oscuros.
- ISO, velocidad de obturación y apertura.

Los campos ausentes no impiden procesar el resto de la fotografía. La salida por consola ya no muestra una línea individual por cada foto: se centra en el resumen de la tanda y en las fotografías que requieren atención.

#### Nitidez

La nitidez se calcula sobre una versión en escala de grises reducida al 25 % del tamaño original y aplicando el operador Laplaciano. El valor mostrado es la varianza del resultado:

- Valores más altos suelen indicar más contraste o detalle.
- Valores más bajos pueden indicar desenfoque, movimiento o una escena con poco detalle.
- Es una medida relativa a la tanda y depende de la escena, iluminación, altura y configuración.

Para detectar imágenes sospechosas se calcula la mediana de nitidez de todas las fotografías con dato disponible. Una foto se marca como borrosa si está por debajo del 75 % de esa mediana. El límite no elimina fotos automáticamente.

Si la mediana está por debajo de 600, el programa añade un aviso orientativo: toda la tanda puede estar borrosa y conviene revisar algunas fotografías al 100 % de zoom. Este mínimo provisional se calibró con una tanda de 41 fotografías tomadas en un día de sol.

#### Exposición

Sobre la imagen en escala de grises se cuentan:

- Píxeles quemados: brillo mayor o igual a 250.
- Píxeles oscuros: brillo menor o igual a 5.

Una fotografía se considera problemática por exposición si supera:

- 1 % de píxeles quemados.
- 5 % de píxeles oscuros.

Los umbrales son configurables al inicio de `revisor_fotos.py`. Están definidos como límites provisionales y deben recalibrarse si cambian las condiciones de luz, por ejemplo en días nublados.

#### Avisos sobre el conjunto

Además de revisar imágenes individuales, el script compara las fotografías y avisa si encuentra:

- Imágenes por debajo del umbral relativo de desenfoque.
- Exposición quemada o oscura por encima de los límites.
- Resoluciones distintas.
- Cámaras o modelos distintos.
- Cambios de ISO, velocidad de obturación o apertura.
- Saltos GPS superiores a 5 m entre posiciones válidas consecutivas.
- Fotografía de varios días.
- Pausas superiores a 60 s entre fechas consecutivas.

Al comenzar el resumen se muestra `Fotos revisadas: N`, con el número de imágenes procesadas. Después se presentan la mediana y límite de nitidez, las fotos sospechosas, los porcentajes de exposición problemática y los avisos de coherencia.

Los valores GPS y pausa están confirmados en `revisor_fotos.py` como `LIMITE_SALTO_GPS_M = 5` y `LIMITE_PAUSA_S = 60`.

Los cambios de exposición pueden indicar modo automático. Para fotogrametría conviene confirmar manualmente ISO, velocidad y apertura antes del vuelo.

El salto GPS compara únicamente posiciones válidas consecutivas y usa una aproximación local a partir de latitud y longitud. No valida la precisión absoluta de las coordenadas ni sustituye RTK. Este dron no lleva RTK, la altitud no es fiable y el proyecto no la utiliza.

Las pausas se calculan a partir de las fechas EXIF consecutivas. Las comprobaciones de días, pausa y GPS ayudan a detectar vuelos mezclados, pausas largas o errores de captura, pero requieren interpretación por parte del usuario.

#### Informe CSV

Si se proporciona una ruta de salida, `escribir_csv()` genera una fila por fotografía con:

- Nombre.
- Ancho y alto.
- Nitidez.
- Porcentajes de píxeles quemados y oscuros.
- ISO.
- Velocidad de obturación.
- Apertura.
- Fecha.
- Modelo de cámara o dron.
- Validez GPS.
- `borrosa`, `quemada` y `oscura`, con los valores `sí` o `no`.
- `estado`, con `OK` o `REVISAR`.

La cabecera actual contiene:

```text
nombre,ancho,alto,nitidez,quemado_pct,oscuro_pct,iso,tiempo,apertura,fecha,modelo,gps_valido,borrosa,quemada,oscura,estado
```

El estado es `REVISAR` si la foto está marcada como borrosa, quemada o oscura. Las coincidencias de nombres se procesan sin distinguir mayúsculas/minúsculas en la extensión; el contenido se escribe como UTF-8.

Ejemplo:

```csv
nombre,ancho,alto,nitidez,quemado_pct,oscuro_pct,iso,tiempo,apertura,fecha,modelo,gps_valido,borrosa,quemada,oscura,estado
DJI_0001.JPG,4000,3000,1250.4,0.2,1.1,100,1/1250,1.8,2026:12:14 10:00:00,FC9313,sí,no,no,no,OK
```

Ejemplo esquemático de la salida actual por consola:

```text
Fotos revisadas: 41

Mediana de nitidez: ... | Límite (75 %): ...
Fotos sospechosas de desenfoque: ... de 41
  nombre.JPG | ... | ... % de la mediana

Fotos con zonas quemadas (más del 1.0%): ...
Fotos con zonas oscuras (más del 5.0%): ...

AVISO: la exposición cambia entre fotos (...)
```

Los datos individuales de todas las fotografías quedan disponibles en el informe CSV. Sin el segundo argumento, la consola muestra únicamente el resumen agregado.

#### Código de salida

El script termina con código 1 si:

- Falta la carpeta o se proporcionan demasiados argumentos.
- La ruta no corresponde a una carpeta.
- La carpeta no contiene ningún archivo `.jpg`.

Con una ejecución correcta termina con código 0.

### Precisión del modelo 3D

`comparar_medidas.py` comprueba si las medidas tomadas sobre un modelo fotogramétrico se acercan a referencias hechas a mano.

Uso:

```bash
python comparar_medidas.py medidas.csv
```

El CSV debe tener una fila por medida y estas columnas exactas:

```text
id,tipo,pasada_m,manual_1,manual_2,manual_3,modelo
```

Todos los valores métricos se esperan en milímetros, salvo `pasada_m`, que indica la distancia de captura en metros.

Puede usarse `ejemplo_medidas.csv` como referencia.

El archivo debe:

- Tener las columnas anteriores en la primera línea, sin espacios ni una línea en blanco antes de la cabecera.
- Contener al menos una fila de datos.
- Tener celdas no vacías en todos los campos.
- Usar punto como separador decimal (por ejemplo `1500.5`), no coma ni unidades.
- Contener números finitos.
- Tener el mismo número de celdas que columnas en cada fila.

El lector acepta archivos UTF-8 con BOM de Excel. Si falta una columna, una celda está vacía o el número no es válido, el programa muestra un error claro con el número de línea y termina con código 1; no imprime una traza de Python. Si no se encuentra el archivo o se pasan argumentos incorrectos, también muestra un mensaje de uso o error.

#### Evaluación de cada fila

Para cada medida:

- Referencia = media de las tres medidas manuales.
- Error = modelo − referencia.
- Dispersión = máxima medida manual − mínima medida manual.
- Si la dispersión supera 1 mm, la fila se marca `REPETIR MEDIDA`.
- Si el error absoluto es menor o igual a 2 mm y la fila es fiable, se marca `PASA`; en caso contrario `FALLA`.

El signo del error permite detectar sesgos. Por ejemplo, errores positivos pueden indicar que el modelo mide sistemáticamente por encima de la referencia.

Las filas cuyo tipo es `barra_comprobacion` no se incluyen en el porcentaje general: se evalúan aparte.

#### Resumen por pasada

El script agrupa los resultados por el valor `pasada_m` y presenta:

- Número de medidas fiables; el mínimo es 20.
- Porcentaje de medidas fiables que pasan; el mínimo es 90 %.
- Error medio con signo, que sirve para detectar errores sistemáticos.
- Error máximo absoluto y la medida que lo produjo.
- Resultado de la barra de comprobación.
- Medidas con dispersión manual superior a 1 mm, listadas para repetir.

Una pasada es `PASADA VÁLIDA` solo si:

- Tiene al menos 20 medidas fiables.
- Al menos el 90 % de esas medidas pasa.
- Existe al menos una barra de comprobación y todas las barras fiables pasan.

La barra de comprobación no entra en el porcentaje del 90 %, se juzga aparte y no admite ningún fallo. Las medidas marcadas `REPETIR MEDIDA` no cuentan como fiables ni para el mínimo ni para el porcentaje.

## Requisitos e instalación

- Python 3.
- Pillow.
- OpenCV.
- NumPy.
- Para ejecutar los tests: pytest.

Las dependencias están indicadas en `requirements.txt`.

Desde la carpeta del proyecto:

```bash
python -m venv venv
venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Tests

Con el entorno virtual activo:

```bash
python -m pytest -v
```

El proyecto incluye 49 tests sobre `revisor_fotos.py`: tests unitarios con datos inventados, tests de integración con carpetas temporales y tests de línea de comandos. También se realizaron pruebas de mutación manuales: se rompió el código de forma controlada para comprobar que los tests detectaban cambios que deberían fallar.

También se incluyen 40 tests sobre `comparar_medidas.py`. Comprueban la evaluación de errores y dispersiones, los límites de aceptación, el resumen por pasada, la separación de pasadas, la barra de comprobación, las medidas dudosas y los casos de error de la línea de comandos y de lectura del CSV.

Los tests cubren, entre otros aspectos:

- Conversión y validación de GPS.
- Límites exactos de los criterios de quemado y oscuridad.
- Nitidez y detección de imágenes borrosas.
- Consistencia de resolución, cámara y parámetros de exposición.
- Saltos GPS y pausas temporales.
- Lectura de carpetas y generación/sobrescritura de informes CSV.
- Códigos de salida y mensajes de la interfaz de línea de comandos.
- Validación de columnas, celdas, números y formatos incorrectos en el CSV de medidas.
- Compatibilidad con CSV UTF-8 con BOM de Excel.

En total hay 89 tests recogidos por pytest: 49 para `revisor_fotos.py` y 40 para `comparar_medidas.py`.

## Privacidad y archivos excluidos

Las fotografías pueden contener GPS y otros datos personales o sensibles. No se deben subir al repositorio ni compartir sin comprobar primero su procedencia y permisos.

El `.gitignore` actual excluye entornos virtuales, cachés Python y archivos generados, incluidas carpetas de fotos, archivos `salida_*.txt`, informes `informe*.csv`, archivos CSV y `.pytest_cache/`. Tampoco incluye `.vscode/` en el bloque observado; si se desea excluir esa carpeta, debe añadirse explícitamente.

## Limitaciones

- Los umbrales de nitidez, exposición, GPS y pausas son provisionales. Se han tomado como referencia una tanda de 41 fotografías realizadas con sol y deben recalibrarse con otras tandas y condiciones, como luz nublada.
- La nitidez es relativa a cada tanda y depende de la textura de la escena y del enfoque. Todavía no está demostrado que eliminar las fotografías marcadas mejore automáticamente el modelo.
- Los umbrales de exposición, los saltos GPS y las pausas largos no tienen una demostración general de validez fuera de las tandas probadas.
- `revisor_fotos.py` no valida la precisión del modelo 3D. Esa precisión se comprueba con `comparar_medidas.py` en las condiciones y medidas del banco.
- El revisor detecta cambios de parámetros de exposición, pero no puede saber por sí solo si el dron estaba configurado en modo automático.
- El dron no lleva RTK. El GPS se usa para detectar posibles inconsistencias y saltos; la altitud no se usa y el GPS no aporta una escala métrica de referencia.
- La precisión del modelo no puede ser mejor que la precisión de las barras y de las medidas a mano. Con una tolerancia de 2 mm, las mediciones manuales deben realizarse con instrumento adecuado, como calibre.
- Una sola ejecución no caracteriza por sí sola la repetibilidad del método. Se han observado variaciones entre resultados del proceso; el código revisado no incluye generación aleatoria y, con las mismas entradas, se espera un resultado determinista. Si se obtienen diferencias entre ejecuciones, conviene comprobar las carpetas de entrada, los metadatos y el entorno antes de atribuirlas al software.
- El revisor procesa archivos `.jpg` que deben incluir los metadatos EXIF esperados de DJI. Los avisos no cambian el código de salida del script.
- Los controles GPS requieren EXIF presentes y no sustituyen datos RTK ni una comprobación georreferenciada.
- No todos los drones o cámaras almacenan los mismos campos EXIF.

## Uso de IA

El código se ha escrito con ayuda de un asistente de IA (Claude) y la documentación de este README se ha ampliado con ayuda de Copilot.

El trabajo humano incluye plantear el problema, elegir los criterios y umbrales, preparar y ejecutar las comprobaciones, y revisar los resultados. Como parte del proceso se han utilizado criterios de Definition of Done, comparaciones con una salida de referencia y pruebas de mutación realizadas a mano para comprobar que los tests detectaban cambios introducidos deliberadamente.

Los tests verificables y el flujo de CI ayudan a comprobar que el código sigue cumpliendo las condiciones descritas. Sin embargo, el uso de IA no convierte los umbrales o resultados experimentales en conclusiones generales: deben seguirse validando con datos nuevos y fotografías reales.

## Prueba de fallo de CI

Se creó la rama `prueba-rojo` con el propósito de comprobar que el flujo de integración continua detectaba cambios defectuosos. Después de realizar esa comprobación se restableció el código válido y se eliminó la rama de prueba.

El flujo de CI ejecuta `python -m pytest -v` con Python 3.12.8 en Ubuntu 24.04 cuando hay push a `main`, pull requests o ejecución manual.

Nota: la existencia de la rama `prueba-rojo` no se puede confirmar a partir del repositorio actual, porque se indica que fue eliminada y no consta entre las ramas disponibles. La prueba de CI se considera parte del procedimiento declarado por el proyecto.

## Prueba de Precisión

### Criterios de aceptación

- Longitud de barras: por determinar.
- Error máximo por medida: 2 mm. Es la diferencia entre la medida del modelo y la media de las tres medidas a mano, sin contar el signo.
- Porcentaje que debe pasar: 90 %, con un mínimo de 20 medidas fiables por pasada. Con 20 medidas, la pasada puede admitir como máximo 2 fallos si se alcanza exactamente el 90 %.
- Barra de comprobación: 2 mm. A 3 m de distancia un píxel es aproximadamente 0,55 mm, y con un error de 1 mm al marcar los puntos exigir 1 mm sería pedir casi un acierto perfecto. Si con 2 mm el resultado es bueno, la prueba lo confirmará.
- Cada pasada (1,5 m y 3 m) se evalúa por separado para determinar a qué distancia sirve el método.
- Si las tres medidas manuales de un mismo punto difieren en más de 1 mm entre sí, se repite la medida.
- Las filas `REPETIR MEDIDA` no cuentan en el porcentaje ni en el mínimo de 20. No se pueden juzgar, por lo que no suman ni restan al porcentaje. Si hay demasiadas, no se alcanza el mínimo y deben repetirse.
- La barra de comprobación no entra en el 90 %. Se juzga sola y no admite ningún fallo.
- Una pasada es válida solo si se cumplen las tres condiciones: al menos 20 medidas fiables, al menos el 90 % de aciertos y barra de comprobación válida.
