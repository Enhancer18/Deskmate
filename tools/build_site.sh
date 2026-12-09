#!/usr/bin/env sh
# Builds the website into _site/ exactly like the Pages workflow, then you can preview it:
#   sh tools/build_site.sh && python -m http.server -d _site 8000
set -e
cd "$(dirname "$0")/.."
make -C simulator web
rm -rf _site && mkdir -p _site/simulator _site/assets
cp -r site/* _site/
cp simulator/web/deskmate.wasm simulator/web/deskmate-sim.js _site/simulator/
cp -r assets/brand assets/screens assets/animations assets/photos _site/assets/
echo "built _site/"
