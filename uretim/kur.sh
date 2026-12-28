#!/bin/bash
# Sistem paketlerini kurar. Paket sunucusu takılırsa beklemez, yeniden dener.
set -uo pipefail
for deneme in 1 2 3 4; do
  sudo timeout 240 apt-get update -q && sudo timeout 240 apt-get install -y -q "$@" && exit 0
  echo "Kurulum olmadı (deneme $deneme), yeniden deniyorum." >&2
  sudo dpkg --configure -a; sleep 5
done
exit 1
