"""Seslendirmeyi Whisper ile geri yazdırıp metinle karşılaştırır: yutulan ya da yanlış okunan sözler burada çıkar."""
import difflib, re

import numpy as np
from scipy.signal import resample_poly

from ortak import MODEL

W = MODEL / "sherpa-onnx-whisper-base.en"
ESIK = .85


def dinle(parcalar):
    """parcalar: (ses, örnekleme hızı, beklenen metin). Anlaşılan söz oranını ve farkları verir."""
    import sherpa_onnx as so
    t = so.OfflineRecognizer.from_whisper(encoder=str(W / "base.en-encoder.int8.onnx"), decoder=str(W / "base.en-decoder.int8.onnx"),
                                          tokens=str(W / "base.en-tokens.txt"), num_threads=4)
    kelime = lambda s: re.findall(r"[a-z0-9']+", s.lower().replace("-", " "))
    ayni = toplam = 0
    farklar = []
    for ses, hiz, metin in parcalar:
        x = np.concatenate([np.zeros(5000), resample_poly(ses, 16000, hiz), np.zeros(8000)]).astype(np.float32)
        a = t.create_stream()
        a.accept_waveform(16000, x / max(abs(x).max(), 1e-6) * .6)
        t.decode_stream(a)
        beklenen, duyulan = kelime(metin), kelime(a.result.text)
        for tur, i, j, k, m in difflib.SequenceMatcher(None, beklenen, duyulan, autojunk=False).get_opcodes():
            if tur == "equal":
                ayni += j - i
            else:
                farklar.append(f"“{' '.join(beklenen[i:j])}” yerine “{' '.join(duyulan[k:m])}”")
        toplam += len(beklenen)
    return ayni / max(toplam, 1), farklar
