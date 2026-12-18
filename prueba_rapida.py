


from revisor_fotos import diferencias_set, analizar_nitidez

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