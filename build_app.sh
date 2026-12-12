#!/bin/sh
# Builds "Premiere Downgrade.app" into dist/. Needs only macOS (osacompile ships with it).
set -e
cd "$(dirname "$0")"
APP="dist/Premiere Downgrade.app"
rm -rf "$APP"
mkdir -p dist
osacompile -o "$APP" app/droplet.applescript
cp premiere_downgrade.py "$APP/Contents/Resources/"
# Re-sign (ad hoc) after adding the script, so the bundle's signature stays valid.
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP"
# Zip for a GitHub release (ditto keeps the app bundle intact).
rm -f dist/Premiere-Downgrade.zip
ditto -c -k --keepParent "$APP" dist/Premiere-Downgrade.zip
echo "Built $APP and dist/Premiere-Downgrade.zip"
