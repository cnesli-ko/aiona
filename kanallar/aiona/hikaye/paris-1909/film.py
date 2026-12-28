"""Paris 1909: çizim cizim/assemble3.py içinde, burası uretim/film.py ile bağlantısı."""
import pathlib, sys
_B = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(_B / "cizim"), str(_B.parents[1] / "kit" / "cizim")]
import assemble3

W, H, FPS = 1080, 1920, 24


def frame(t):
    return assemble3.full(round(t * FPS))[..., ::-1]
