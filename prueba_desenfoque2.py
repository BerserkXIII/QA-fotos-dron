


import sys
import cv2


def nitidez(img):
    return cv2.Laplacian(img, cv2.CV_64F).var()


def reducida(img):
    return cv2.resize(img, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)


completa = cv2.imread(sys.argv[1], cv2.IMREAD_GRAYSCALE)
base = nitidez(reducida(completa))
print(f"Original (reducida): {base:.1f}")

for sigma in (1, 2, 4, 8):
    borrosa = cv2.GaussianBlur(completa, (0, 0), sigma)
    valor = nitidez(reducida(borrosa))
    print(f"Desenfoque {sigma}: {valor:.1f} ({valor / base:.0%} del original)")