#!/bin/bash
set -e

echo "========================================"
echo "  Reinstalling PyTorch"
echo "========================================"
echo ""

echo "Step 1: Uninstalling old PyTorch..."
pip uninstall torch torchvision -y

echo ""
echo "Step 2: Installing PyTorch..."
OS="$(uname -s)"
if [ "$OS" = "Darwin" ]; then
    pip install torch torchvision
else
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
fi

echo ""
echo "========================================"
echo "  Installation complete!"
echo "========================================"
echo ""
echo "Next: Run ./build.sh to create index"
