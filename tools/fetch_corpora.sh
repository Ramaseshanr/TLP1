#!/bin/sh
# Fetch the three public corpora behind Table 2 of the paper and §9 of the specification,
# each at the exact commit that was measured. They are not redistributed in this repository.
#
#   ThamizhiMorph   Apache-2.0                       sarves/thamizhi-morph
#   UD Tamil-TTB    CC BY-NC-SA 3.0                  UniversalDependencies/UD_Tamil-TTB
#   UD Tamil-MWTT   CC BY-SA 4.0                     UniversalDependencies/UD_Tamil-MWTT
#
#   sh tools/fetch_corpora.sh            # into data/ (ignored by git)
#   python3 tools/reproduce_table2.py
set -e
DATA="$(cd "$(dirname "$0")/.." && pwd)/data"
mkdir -p "$DATA"

fetch() {  # name url commit
    if [ -d "$DATA/$1" ]; then echo "already present: data/$1"; return; fi
    git clone --quiet "$2" "$DATA/$1"
    git -C "$DATA/$1" checkout --quiet "$3"
    rm -rf "$DATA/$1/.git"
    echo "fetched $1 @ $3"
}

fetch thamizhi-morph https://github.com/sarves/thamizhi-morph            adbacceda5e8aa902e4b6ed58a3edf5f78cd46fb
fetch UD_Tamil-TTB   https://github.com/UniversalDependencies/UD_Tamil-TTB  a417c5d6433841694aa66aeac920c9a68d100187
fetch UD_Tamil-MWTT  https://github.com/UniversalDependencies/UD_Tamil-MWTT 16442f17973af9065378b0347eb6fb9877c9bda8

# The noun lexicon is inside a zip in ThamizhiMorph.
if [ ! -f "$DATA/thamizhi-morph/foma/src/Nouns.lexc" ]; then
    mkdir -p "$DATA/thamizhi-morph/foma/src"
    unzip -q -o "$DATA/thamizhi-morph/foma/ThamizhiMorph-Nouns.zip" -d "$DATA/thamizhi-morph/foma/src"
fi
