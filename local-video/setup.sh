#!/usr/bin/env bash
# Sets up the local text-to-video pipeline:
#  - installs the comfyui-local MCP server's Python dependency
#  - optionally installs the VideoHelperSuite custom node into a ComfyUI install
#  - creates the output directory for downloaded videos
#
# Usage:
#   ./setup.sh [path-to-ComfyUI]
#
# If [path-to-ComfyUI] is given (e.g. the folder Pinokio created, containing
# custom_nodes/, models/, etc.), the VideoHelperSuite custom node is cloned into
# <ComfyUI>/custom_nodes/ if not already present.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMFYUI_DIR="${1:-}"

echo "==> Installing MCP server dependencies"
pip install -r "$SCRIPT_DIR/mcp/requirements.txt"

OUTPUT_DIR="${LOCAL_VIDEO_OUTPUT_DIR:-$HOME/local-video-outputs}"
echo "==> Creating output directory: $OUTPUT_DIR"
mkdir -p "$OUTPUT_DIR"

if [ -n "$COMFYUI_DIR" ]; then
  if [ ! -d "$COMFYUI_DIR" ]; then
    echo "Error: ComfyUI directory not found: $COMFYUI_DIR" >&2
    exit 1
  fi

  CUSTOM_NODES_DIR="$COMFYUI_DIR/custom_nodes"
  mkdir -p "$CUSTOM_NODES_DIR"

  if [ -d "$CUSTOM_NODES_DIR/ComfyUI-VideoHelperSuite" ]; then
    echo "==> ComfyUI-VideoHelperSuite already installed, skipping"
  else
    echo "==> Cloning ComfyUI-VideoHelperSuite into $CUSTOM_NODES_DIR"
    git clone https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite.git \
      "$CUSTOM_NODES_DIR/ComfyUI-VideoHelperSuite"
  fi

  echo
  echo "Custom node installed. Restart ComfyUI to load it."
  echo
  echo "Still needed: download the HunyuanVideo model files into"
  echo "  $COMFYUI_DIR/models/{diffusion_models,clip,vae}/"
  echo "(see local-video/README.md, section 3, for the exact files/paths)."
else
  echo
  echo "No ComfyUI path given — skipped custom node install."
  echo "Re-run with the path to your ComfyUI install to set up"
  echo "ComfyUI-VideoHelperSuite automatically, e.g.:"
  echo "  ./setup.sh ~/pinokio/api/comfy.git/app/ComfyUI"
fi

echo
echo "==> Done. Next steps:"
echo "  1. Make sure the HunyuanVideo model files are in place (README.md, section 3)."
echo "  2. Start ComfyUI (via Pinokio)."
echo "  3. Restart Claude Code so it picks up the comfyui-local MCP server."
