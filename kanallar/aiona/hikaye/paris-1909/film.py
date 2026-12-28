"""Paris 1909: çizim cizim/assemble3.py içinde, burası uretim/film.py ile bağlantısı."""
import pathlib, sys

import cv2
import numpy as np

_B = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(_B / "cizim"), str(_B.parents[1] / "kit" / "cizim")]
import assemble3

W, H, FPS = 1080, 1920, 24

# Hikâyelerin yayındaki rengi: ilk iki video BT.601 ile kodlanıp BT.709 diye işaretlendi, gece mavisi buradan geliyor.
_YUV601 = np.array([[.299, .587, .114], [-.299 / 1.772, -.587 / 1.772, .886 / 1.772], [.701 / 1.402, -.587 / 1.402, -.114 / 1.402]])
_RGB709 = np.array([[1, 0, 1.5748], [1, -.1873, -.4681], [1, 1.8556, 0]])
RENK = (_RGB709 @ _YUV601).astype(np.float32)


def frame(t):
    return cv2.transform(assemble3.full(round(t * FPS))[..., ::-1].astype(np.float32), RENK).round().clip(0, 255).astype(np.uint8)
