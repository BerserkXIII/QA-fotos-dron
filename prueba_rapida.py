


from revisor_fotos import diferencias_set

fotos = [
    {"resolucion": (8192, 4608), "modelo": "A", "iso": 100, "tiempo": 0.00025, "apertura": 1.8},
    {"resolucion": (8192, 4608), "modelo": "B", "iso": 150, "tiempo": 0.00025, "apertura": 1.8},
]
print(diferencias_set(fotos))