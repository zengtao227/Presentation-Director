#!/usr/bin/env bash
# Shared app payload; legacy skill installers and contract wheel are separate.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
FILES="$1"
mkdir -p "$FILES/engine/generator" "$FILES/engine/samples" "$FILES/engine/host-skill"
cp "$ROOT"/engine/*.py "$FILES/engine/"
cp "$ROOT"/engine/samples/*.json "$FILES/engine/samples/"
cp "$ROOT/engine/host-skill/SKILL.md" "$FILES/engine/host-skill/"
cp "$ROOT"/engine/generator/{generate.mjs,package.json,package-lock.json} "$FILES/engine/generator/"
(cd "$FILES/engine/generator" && npm ci --omit=dev --ignore-scripts --no-audit --no-fund --silent)
mkdir -p "$FILES/skills/deck-builder/scripts" "$FILES/skills/html-deck/pakco-html/assets"
cp "$ROOT/skills/deck-builder/scripts/presentation_director.py" "$FILES/skills/deck-builder/scripts/"
PAKCO="$ROOT/skills/html-deck/pakco-html"
DEST="$FILES/skills/html-deck/pakco-html"
cp "$PAKCO/LICENSE" "$DEST/"
cp "$PAKCO/assets/"{base.css,runtime.js} "$DEST/assets/"
cp -R "$PAKCO/assets/themes" "$DEST/assets/"
cp "$ROOT/LICENSE" "$FILES/LICENSE.txt"
cp "$ROOT/packaging/necto-registration.mjs" "$FILES/"
