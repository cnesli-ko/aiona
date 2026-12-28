#!/bin/bash
# Taslak sürüme dosya koyar ya da oradan alır. Aktarım takılırsa bekletmez, yeniden dener.
# Kullanım: tasi.sh koy <etiket> <dosya...>   |   tasi.sh al <etiket> <klasör> <desen...>
set -euo pipefail
is=$1 etiket=$2; shift 2
if [ "$is" = koy ]; then
  komut=(gh release upload "$etiket" "$@" --clobber)
else
  komut=(gh release download "$etiket" --dir "$1" --clobber); shift
  for d in "$@"; do komut+=(--pattern "$d"); done
fi
for deneme in 1 2 3 4; do
  timeout 300 "${komut[@]}" && exit 0
  echo "Aktarım olmadı (deneme $deneme), yeniden deniyorum." >&2
  sleep $((deneme * 10))
done
exit 1
