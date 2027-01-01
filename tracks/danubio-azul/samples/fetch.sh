#!/bin/sh
# Fetch the VS Chamber Orchestra 2: Community Edition files this track uses (10 SFZ maps + 296 WAVs, ~338 MB)
# from the pinned commit of github.com/sgossner/VSCO-2-CE (branch SFZ), into this folder. Skips files already complete.
# Samples: Versilian Studios (Sam Gossner, Simon Dalzell), CC0 1.0. They are NOT part of this repo: never commit them.
# usage: sh tracks/danubio-azul/samples/fetch.sh      (needs curl + python3; re-runnable)
set -e
cd "$(dirname "$0")"
C=6dd651d55dde97fd4028699be9d4481f26917891
while IFS="$(printf '\t')" read -r p size; do
  [ -f "$p" ] && [ "$(wc -c < "$p" | tr -d ' ')" = "$size" ] && continue
  mkdir -p "$(dirname "$p")"
  u=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "$p")
  echo "↓ $p"
  curl -sfL --retry 3 -m 120 -o "$p.part" "https://raw.githubusercontent.com/sgossner/VSCO-2-CE/$C/$u" && mv "$p.part" "$p"
done < files.txt
python3 - <<'PY'
import os
bad = [p for p, s in (l.rstrip('\n').split('\t') for l in open('files.txt', encoding='utf-8')) if not os.path.isfile(p) or os.path.getsize(p) != int(s)]
print('VSCO 2 CE:', 'all files present, sizes match' if not bad else f'{len(bad)} missing/incomplete: ' + ', '.join(bad[:5]))
raise SystemExit(1 if bad else 0)
PY
