#!/bin/bash
# Taslak sürüme dosya koyar ya da oradan alır. Aktarım bazen takılır: her dosya kendi başına, süre sınırıyla yeniden denenir.
# Kullanım: tasi.sh koy <etiket> <dosya...>   |   tasi.sh al <etiket> <klasör> <desen...>
set -euo pipefail
is=$1 etiket=$2; shift 2
dene() { # süre, komut...
  local sure=$1; shift
  for deneme in 1 2 3 4 5; do
    timeout "$sure" "$@" && return 0
    echo "Aktarım olmadı (deneme $deneme), yeniden deniyorum." >&2
    sleep $((deneme * 5))
  done
  return 1
}
if [ "$is" = koy ]; then
  for d in "$@"; do
    dene $((60 + $(stat -c %s "$d") / 2000000)) gh release upload "$etiket" "$d" --clobber   # en az 2 MB/sn beklenir
  done
else
  klasor=$1; shift
  for d in "$@"; do dene 400 gh release download "$etiket" --dir "$klasor" --clobber --pattern "$d"; done
fi
