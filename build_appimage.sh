#!/usr/bin/env bash
# Ortak Kontrol - Linux AppImage derleme scripti
# Kullanim: ./build_appimage.sh
# Gereksinimler: python3, pip, internet (appimagetool indirir)

set -euo pipefail
cd "$(dirname "$0")"

APP_NAME="Ortakkontrol"
APP_ID="com.ortakkontrol.app"
VERSION="${VERSION:-1.0.0}"
ARCH="${ARCH:-x86_64}"

echo "==> Sanal ortam ve bagimliliklar"
python3 -m venv build-venv
# shellcheck disable=SC1091
source build-venv/bin/activate
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt pyinstaller

echo "==> Ikon kontrolu"
if [ ! -f assets/icon.png ]; then
  python3 tools/make_icon.py
fi

echo "==> PyInstaller derlemesi"
pyinstaller Ortakkontrol.spec --noconfirm --clean
test -f "dist/${APP_NAME}"

echo "==> AppDir hazirlaniyor"
rm -rf AppDir
mkdir -p "AppDir/usr/bin" "AppDir/usr/share/icons/hicolor/256x256/apps"

cp "dist/${APP_NAME}" "AppDir/usr/bin/${APP_NAME}"
cp assets/icon.png "AppDir/usr/share/icons/hicolor/256x256/apps/${APP_ID}.png"
cp assets/icon.png "AppDir/${APP_ID}.png"

cat > "AppDir/${APP_ID}.desktop" <<DESKTOP
[Desktop Entry]
Type=Application
Name=Ortak Kontrol
Comment=Web tabanli ortak masaustu kontrol sunucusu
Exec=${APP_NAME}
Icon=${APP_ID}
Categories=Network;Utility;
Terminal=true
DESKTOP

cat > AppDir/AppRun <<'APPRUN'
#!/bin/bash
HERE="$(dirname "$(readlink -f "${0}")")"
exec "${HERE}/usr/bin/Ortakkontrol" "$@"
APPRUN
chmod +x AppDir/AppRun

echo "==> appimagetool ve runtime indiriliyor"
mkdir -p build-tools
cd build-tools
if [ ! -f appimagetool-${ARCH}.AppImage ]; then
  curl -fSL --retry 3 -o "appimagetool-${ARCH}.AppImage" \
    "https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-${ARCH}.AppImage"
  chmod +x "appimagetool-${ARCH}.AppImage"
fi
if [ ! -f runtime-${ARCH} ]; then
  curl -fSL --retry 3 -o "runtime-${ARCH}" \
    "https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-${ARCH}"
  chmod +x "runtime-${ARCH}"
fi

echo "==> AppImage olusturuluyor"
cd ..
rm -f "dist/${APP_NAME}-${VERSION}-${ARCH}.AppImage"
if command -v appimagetool >/dev/null 2>&1; then
  appimagetool --runtime-file "build-tools/runtime-${ARCH}" \
    AppDir "dist/${APP_NAME}-${VERSION}-${ARCH}.AppImage"
else
  ./build-tools/appimagetool-${ARCH}.AppImage --appimage-extract-and-run \
    --runtime-file "build-tools/runtime-${ARCH}" \
    AppDir "dist/${APP_NAME}-${VERSION}-${ARCH}.AppImage"
fi

echo "==> Tamamlandi: dist/${APP_NAME}-${VERSION}-${ARCH}.AppImage"
