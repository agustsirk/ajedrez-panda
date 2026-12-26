#!/bin/bash
# ==============================================================================
# Lanzador de 'Ajedrez Panda (Iker vs Papá)' para ArkOS / R36 Ultra (720x720)
# Usa libSDL2 nativo de ArkOS con soporte KMSDRM real.
# ==============================================================================

GAMEDIR="$(dirname "$(readlink -f "$0")")"
if [ -d "$GAMEDIR/ajedrez_panda" ]; then
    GAMEDIR="$GAMEDIR/ajedrez_panda"
fi

cd "$GAMEDIR" || exit 1

# 1. Permisos para video DRM/KMS, framebuffer y consola tty1
sudo chmod 666 /dev/dri/* /dev/fb0 /dev/tty1 2>/dev/null || chmod 666 /dev/dri/* /dev/fb0 /dev/tty1 2>/dev/null || true

# 2. Preload de libSDL2 nativo de ArkOS con soporte KMSDRM
if [ -f "/usr/lib/aarch64-linux-gnu/libSDL2-2.0.so.0.3000.10" ]; then
    export LD_PRELOAD="/usr/lib/aarch64-linux-gnu/libSDL2-2.0.so.0.3000.10"
elif [ -f "/usr/lib/aarch64-linux-gnu/libSDL2-2.0.so.0" ]; then
    export LD_PRELOAD="/usr/lib/aarch64-linux-gnu/libSDL2-2.0.so.0"
fi

export SDL_VIDEODRIVER=kmsdrm
export SDL_VIDEO_CENTERED=1
export PYGAME_HIDE_SUPPORT_PROMPT=1
export XDG_RUNTIME_DIR="/tmp/runtime-ark"
mkdir -p "$XDG_RUNTIME_DIR" 2>/dev/null || true

clear > /dev/tty1 2>/dev/null || true
python3 "$GAMEDIR/main.py" > "$GAMEDIR/log.txt" 2>&1
