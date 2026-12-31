#!/bin/bash
# Claude'un zamanlanmış görevi: sıradaki story'yi paylaşır ve sırayı kaydeder. Kullanım: gunluk.sh [deneme|paylas]
set -euo pipefail
cd "$(dirname "$0")"
git diff --quiet durum.json || { echo "HATA: önceki paylaşımın sırası kaydedilmemiş (durum.json)"; exit 1; }
git pull -q --rebase
export IG_PROXY=1 IG_KIMLIK=17841450114535882 IG_HESAP=dogapark.kids.dental.clinics
export GORSEL_ADRESI="https://raw.githubusercontent.com/ouzyaaaa/dogapark-story/$(git rev-parse HEAD)"
python3 paylas.py "${1:-deneme}"
git diff --quiet durum.json && exit 0
git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "Story paylaşıldı" durum.json
for i in 1 2 3; do git push -q && { echo "Sıra kaydedildi"; exit 0; }; git pull -q --rebase; sleep 3; done
echo "HATA: story paylaşıldı ama sıra GitHub'a kaydedilemedi"; exit 1
