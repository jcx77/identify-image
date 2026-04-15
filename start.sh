#!/bin/bash

# Determine script directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Use python3 on macOS, python on others
if command -v python3 &>/dev/null; then
    PYTHON=python3
else
    PYTHON=python
fi

export HF_ENDPOINT=https://hf-mirror.com
export KMP_DUPLICATE_LIB_OK=TRUE

cd "$SCRIPT_DIR/src"
$PYTHON start_web.py
