


from revisor_fotos import diferencias_set, analizar_nitidez, analizar_exposicion, analizar_gps, analizar_fechas, linea_foto

fotos = [
    {"resolucion": (8192, 4608), "modelo": "A", "iso": 100, "tiempo": 0.00025, "apertura": 1.8},
    {"resolucion": (8192, 4608), "modelo": "B", "iso": 150, "tiempo": 0.00025, "apertura": 1.8},
]
print(diferencias_set(fotos))

datos = [
    {"nombre": "borrosa.jpg", "nitidez": 100},
    {"nombre": "a.jpg", "nitidez": 1000},
    {"nombre": "b.jpg", "nitidez": 1000},
    {"nombre": "c.jpg", "nitidez": 1000},
    {"nombre": "d.jpg", "nitidez": 1000},
]
print(analizar_nitidez(datos))
print(analizar_nitidez([{"nombre": "x.jpg", "nitidez": None}]))

datos = [
    {"nombre": "a.jpg", "quemado": 0.0, "oscuro": 0.0},
    {"nombre": "b.jpg", "quemado": 2.5, "oscuro": 0.0},
    {"nombre": "c.jpg", "quemado": 0.0, "oscuro": 7.0},
    {"nombre": "d.jpg", "quemado": 3.0, "oscuro": 8.0},
    {"nombre": "e.jpg", "quemado": None, "oscuro": None},
]
print(analizar_exposicion(datos))

datos = [
    {"nombre": "a.jpg", "lat": 43.0, "lon": -2.0, "fecha": "2026:12:14 10:00:00"},
    {"nombre": "b.jpg", "lat": 43.00001, "lon": -2.0, "fecha": "2026:12:14 10:00:10"},
    {"nombre": "c.jpg", "lat": 43.001, "lon": -2.0, "fecha": "2026:12:14 10:02:10"},
    {"nombre": "d.jpg", "lat": None, "lon": None, "fecha": None},
]
print(analizar_gps(datos))
print(analizar_fechas(datos))

d = {"nombre": "x.jpg", "resolucion": (8192, 4608), "modelo": "A", "fecha": "2026:12:14 10:00:00",
     "lat": 43.0, "lon": -2.0, "nitidez": 500.0, "quemado": 0.0, "oscuro": 0.5}
print(linea_foto(d))