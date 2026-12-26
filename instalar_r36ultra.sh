#!/bin/bash
# ==============================================================================
# Instalador automático 1-clic de Ajedrez Panda para R36 Ultra (ArkOS) vía SSH
# Detecta /roms2/ports o /roms/ports, descarga desde GitHub y deja listo el .sh
# ==============================================================================
set -e

REPO_URL="https://github.com/agustsirk/ajedrez-panda.git"
TAR_URL="https://github.com/agustsirk/ajedrez-panda/archive/refs/heads/main.tar.gz"

# Detectar carpeta de Ports en ArkOS (prioriza segunda microSD si existe /roms2/ports)
if [ -d "/roms2/ports" ]; then
    PORTS_DIR="/roms2/ports"
elif [ -d "/roms/ports" ]; then
    PORTS_DIR="/roms/ports"
else
    PORTS_DIR="$HOME/ports"
    mkdir -p "$PORTS_DIR"
fi

TARGET_DIR="$PORTS_DIR/ajedrez_panda"
echo "=============================================="
echo "  Instalando Ajedrez Panda en: $PORTS_DIR"
echo "=============================================="

if command -v git >/dev/null 2>&1; then
    if [ -d "$TARGET_DIR/.git" ]; then
        echo "[1/3] Actualizando repositorio existente..."
        if ! (git -c safe.directory='*' -C "$TARGET_DIR" fetch --depth 1 origin main && git -c safe.directory='*' -C "$TARGET_DIR" reset --hard origin/main); then
            echo "Reclonando desde cero..."
            rm -rf "$TARGET_DIR"
            git clone --depth 1 "$REPO_URL" "$TARGET_DIR"
        fi
    else
        echo "[1/3] Clonando desde GitHub..."
        rm -rf "$TARGET_DIR"
        git clone --depth 1 "$REPO_URL" "$TARGET_DIR"
    fi
else
    echo "[1/3] Descargando archivo desde GitHub (sin git)..."
    TMP_TAR="/tmp/ajedrez_panda.tar.gz"
    TMP_DIR="/tmp/ajedrez_panda_extract"
    rm -rf "$TMP_TAR" "$TMP_DIR" "$TARGET_DIR"
    curl -fSL "$TAR_URL" -o "$TMP_TAR"
    mkdir -p "$TMP_DIR"
    tar -xzf "$TMP_TAR" -C "$TMP_DIR"
    mv "$TMP_DIR"/ajedrez-panda-* "$TARGET_DIR"
    rm -rf "$TMP_TAR" "$TMP_DIR"
fi

echo "[2/3] Copiando lanzador Ajedrez_Panda.sh..."
cp "$TARGET_DIR/Ajedrez_Panda.sh" "$PORTS_DIR/Ajedrez_Panda.sh"
chmod +x "$PORTS_DIR/Ajedrez_Panda.sh" "$TARGET_DIR/Ajedrez_Panda.sh" "$TARGET_DIR/main.py"

echo "[3/3] Verificando Python y Pygame..."
if python3 -c "import pygame" 2>/dev/null; then
    echo "OK: Python3 + Pygame listos."
else
    echo "AVISO: No se detectó pygame todavía. Instálalo con: sudo apt update && sudo apt install -y python3-pygame"
fi

echo ""
echo "¡LISTO! Ajedrez Panda instalado en $PORTS_DIR"
echo "Reinicia EmulationStation (o entra a Ports -> Ajedrez Panda) para jugar Iker vs Papá."
