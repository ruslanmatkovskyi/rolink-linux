#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .local
if [[ ! -f .local/appimagetool ]]; then
  curl -fL https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage -o .local/appimagetool
fi
runtime=.local/uruntime-0.8.5
if [[ ! -f "$runtime" ]]; then
  curl -fL --remove-on-error https://github.com/VHSgunzo/uruntime/releases/download/v0.8.5/uruntime-appimage-squashfs-x86_64 -o "$runtime"
fi
echo "1a91044063c2735208e347ff19a35e5a2d1650e4a2f2a7b63fbd4a4218bd6ece  $runtime" | sha256sum -c -
chmod +x .local/appimagetool
stage=$(mktemp -d "$PWD/.local/build.XXXXXX")
dir="$stage/AppDir"
mkdir "$dir"
chmod 755 "$dir"
trap 'python3 -c "import shutil,sys;shutil.rmtree(sys.argv[1])" "$stage"' EXIT
cp server.py scene.py lifecycle.py setup_local.py plugin.lua actions.lua desktop.py "$dir/"
python_root=$(.venv/bin/python -c 'import sys;print(sys.base_prefix)')
cp -a "$python_root" "$dir/python"
cp -a .venv/lib/python3.12/site-packages/. "$dir/python/lib/python3.12/site-packages/"
cat > "$dir/AppRun" <<'EOF'
#!/bin/sh
set -eu
export ROLINK_IMAGE="$APPIMAGE"
base=$(dirname "$APPIMAGE")
if [ -f "$base/server.py" ] && [ -f "$base/.local/token" ]; then
  export ROLINK_STATE="$base/.local"
else
  export ROLINK_STATE="${XDG_DATA_HOME:-$HOME/.local/share}/rolink"
  mkdir -p -m 700 "$ROLINK_STATE"
fi
case "${1:-}" in
 --mcp|--standalone)
   "$APPDIR/python/bin/python3" "$APPDIR/setup_local.py" >/dev/null
   exec "$APPDIR/python/bin/python3" "$APPDIR/server.py" "$@" ;;
 --install) exec /usr/bin/python3 "$APPDIR/setup_local.py" --install ;;
 *) exec /usr/bin/python3 "$APPDIR/desktop.py" "$@" ;;
esac
EOF
chmod +x "$dir/AppRun"
cat > "$dir/rolink.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=RoLink
Exec=AppRun
Icon=rolink
Categories=Development;
Terminal=false
EOF
cat > "$dir/rolink.svg" <<'EOF'
<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 128 128"><rect width="128" height="128" rx="32" fill="#b55331"/><g transform="rotate(-35 64 64)" stroke-width="11" stroke="#fffaf2" fill="none"><rect x="15" y="43" width="60" height="42" rx="21"/><rect x="53" y="43" width="60" height="42" rx="21"/></g></svg>
EOF
install -m 755 "$runtime" "$stage/runtime"
"$stage/runtime" --appimage-addenvs 'APPIMAGE_EXTRACT_AND_RUN=1'
out="$stage/RoLink-x86_64.AppImage"
ARCH=x86_64 .local/appimagetool --appimage-extract-and-run --no-appstream --runtime-file "$stage/runtime" "$dir" "$out"
"$out" --appimage-envs | grep -qx 'APPIMAGE_EXTRACT_AND_RUN=1'
mv -f "$out" "$PWD/RoLink-x86_64.AppImage"
