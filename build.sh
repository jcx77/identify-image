#!/bin/bash
set -e

# Determine script directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Use python3 on macOS, python on others
if command -v python3 &>/dev/null; then
    PYTHON=python3
else
    PYTHON=python
fi

# Folder selection
if [ -n "$1" ]; then
    dir="$1"
else
    OS="$(uname -s)"
    if [ "$OS" = "Darwin" ]; then
        # macOS: native folder picker via AppleScript
        dir=$(osascript -e 'tell application "Finder" to set folderPath to POSIX path of (choose folder with prompt "Select image folder")' 2>/dev/null) || true
    else
        # Linux: try zenity, fall back to manual input
        if command -v zenity &>/dev/null; then
            dir=$(zenity --file-selection --directory --title="Select image folder" 2>/dev/null) || true
        else
            echo "Enter image folder path:"
            read -r dir
        fi
    fi
fi

if [ -z "$dir" ]; then
    echo "No folder selected, exiting."
    exit 0
fi

echo "Selected folder: $dir"
read -p "Press Enter to confirm, or Ctrl+C to cancel..."

cd "$SCRIPT_DIR/src"
KMP_DUPLICATE_LIB_OK=TRUE $PYTHON image_search.py build --dir "$dir"
