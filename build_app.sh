#!/bin/sh
# Builds "Premiere Downgrade.app" into dist/. Needs only macOS (osacompile ships with it).
set -e
cd "$(dirname "$0")"
APP="dist/Premiere Downgrade.app"
rm -rf "$APP"
mkdir -p dist
osacompile -o "$APP" app/droplet.applescript
cp premiere_downgrade.py "$APP/Contents/Resources/"
echo "Built $APP"
