#!/bin/bash
set -e

echo "============================================================"
echo "  Installing dependencies, please wait..."
echo "============================================================"
echo ""

# Use python3 on macOS, python on others
if command -v python3 &>/dev/null; then
    PYTHON=python3
    PIP="$PYTHON -m pip"
else
    PYTHON=python
    PIP="$PYTHON -m pip"
fi

# Detect OS
OS="$(uname -s)"

echo "[1/3] Installing PyTorch..."
if [ "$OS" = "Darwin" ]; then
    # macOS: default install (includes MPS support on Apple Silicon)
    $PIP install torch torchvision
else
    # Linux: CPU-only version
    $PIP install torch torchvision --index-url https://download.pytorch.org/whl/cpu
fi

if [ $? -ne 0 ]; then
    echo ""
    echo "[ERROR] PyTorch install failed. Check your network and retry."
    exit 1
fi

echo ""
echo "[2/3] Installing core dependencies..."
$PIP install transformers pillow numpy faiss-cpu flask

if [ $? -ne 0 ]; then
    echo ""
    echo "[ERROR] Install failed. Check your network and retry."
    echo "[HINT] If faiss-cpu fails, try: conda install -c conda-forge faiss-cpu"
    exit 1
fi

echo ""
echo "[3/3] Installing optional dependencies (onnxruntime)..."
$PIP install onnxruntime || {
    echo ""
    echo "[WARN] onnxruntime install failed. This is optional."
    echo "       The tool will use PyTorch for inference (slightly slower)."
    echo "       You can retry later: pip install onnxruntime"
}

echo ""
echo "============================================================"
echo "  All dependencies installed successfully!"
echo "  Next: run ./build.sh to build index"
echo "  Then: run ./start.sh to start search"
echo "============================================================"
