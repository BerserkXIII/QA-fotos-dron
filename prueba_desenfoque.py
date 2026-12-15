

import sys
import cv2

ruta = sys.argv[1]
imagen = cv2.imread(ruta, cv2.IMREAD_GRAYSCALE)
original = cv2.Laplacian(imagen, cv2.CV_64F).var()
print(f"Original: {original:.1f}")

for sigma in (1, 2, 4, 8):
    borrosa = cv2.GaussianBlur(imagen, (0, 0), sigma)
    valor = cv2.Laplacian(borrosa, cv2.CV_64F).var()
    print(f"Desenfoque {sigma}: {valor:.1f} ({valor / original:.0%} del original)")