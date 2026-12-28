#!/bin/bash
# Kokoro ses modeli (Apache 2.0). Dosya değişmişse durur.
set -euo pipefail
cd "$(dirname "$0")/.." && mkdir -p modeller && cd modeller
[ -f kokoro-multi-lang-v1_0/model.onnx ] && exit 0
curl -sSfL --retry 4 -o k.tar.bz2 https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-multi-lang-v1_0.tar.bz2
echo "554078e536e7f426be00f3bda601307dbc26b3baa3607af962abe61fe167c25c  k.tar.bz2" | sha256sum -c
tar xjf k.tar.bz2 && rm k.tar.bz2
