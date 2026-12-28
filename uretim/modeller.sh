#!/bin/bash
# Seslendirme modeli Kokoro (Apache 2.0) ve sesi geri dinleyip denetleyen Whisper (MIT). Dosya değişmişse durur.
set -euo pipefail
cd "$(dirname "$0")/.." && mkdir -p modeller && cd modeller
getir() { # klasör, adres, sha256
  [ -d "$1" ] && return
  curl -sSfL --retry 4 -o "$1.tar.bz2" "https://github.com/k2-fsa/sherpa-onnx/releases/download/$2/$1.tar.bz2"
  echo "$3  $1.tar.bz2" | sha256sum -c
  tar xjf "$1.tar.bz2" && rm "$1.tar.bz2"
}
getir kokoro-multi-lang-v1_0 tts-models 554078e536e7f426be00f3bda601307dbc26b3baa3607af962abe61fe167c25c
getir sherpa-onnx-whisper-base.en asr-models 475bc7052ce299c007f6d5d5407ba8601f819a2867f6eecee510ed17df581542
rm -f sherpa-onnx-whisper-base.en/base.en-{en,de}coder.onnx
