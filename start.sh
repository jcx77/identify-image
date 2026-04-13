#!/bin/bash

# Determine script directory
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

export HF_ENDPOINT=https://hf-mirror.com

cd "$SCRIPT_DIR/src"
python start_web.py
