# Image Recognition and Retrieval System

A CLIP model-based image recognition and semantic retrieval tool that supports searching for target images via text descriptions or reference images.

Supports Windows and macOS.

## Features

- **CLIP Model Support**: Uses OpenAI's CLIP model for feature extraction of images and text
- **Bidirectional Retrieval**: Supports searching images by text description or finding similar images by a reference image
- **Image Index Construction**: Bulk scans folders and builds feature indexes for images
- **Web-based Search Interface**: Provides a web interface for online image search
- **Interactive CLI**: Supports command-line interactive search mode

## Core Modules

### image_search.py

Main functional module containing the following core functions:

| Function | Description |
|----------|-------------|
| `get_model()` | Loads the CLIP model |
| `encode_images()` | Encodes image features |
| `encode_text()` | Encodes text descriptions |
| `scan_images()` | Scans all images in a folder |
| `build_index()` | Builds an image feature index |
| `load_index()` | Loads a saved index file |
| `expand_query()` | Expands the search query |
| `search_by_text()` | Searches images by text description |
| `search_by_image()` | Searches similar images by reference image |
| `start_web()` | Starts the web service |

## Quick Start

### System Requirements

- Python 3.8+
- PyTorch
- transformers
- Flask

### Install Dependencies

```bash
pip install torch transformers flask numpy pillow
```

### Build Image Index

```python
from image_search import build_index

# Scan image folder and build index
build_index("path/to/your/images", "image_index.pkl")
```

### Command-Line Search

```python
from image_search import interactive_cli

interactive_cli("image_index.pkl")
```

### Start Web Service

```python
from image_search import start_web

start_web("image_index.pkl", port=5000)
```

Or use the provided startup script:

```bash
# Windows
start.bat

# macOS / Linux
./start.sh
```

## Device Selection

The tool automatically selects the best device (CUDA > MPS > CPU). Override with the `DEVICE` environment variable:

```bash
DEVICE=cpu ./start.sh       # Force CPU
DEVICE=mps ./start.sh       # Force MPS (Apple Silicon)
DEVICE=cuda ./start.sh      # Force CUDA
```

## macOS Notes

- Apple Silicon (M1/M2/M3/M4) Macs automatically use MPS acceleration
- If you encounter `externally-managed-environment` error, create a venv first: `python3 -m venv venv && source venv/bin/activate`
- If `faiss-cpu` fails to install via pip, use conda: `conda install -c conda-forge faiss-cpu`

## Project Structure

### Search by Text Description

```python
from image_search import load_index, search_by_text, print_results

# Load index
index_data = load_index("image_index.pkl")

# Search images
results = search_by_text("a yellow cat", index_data, top_k=5)
print_results(results)
```

### Search by Image

```python
from image_search import load_index, search_by_image, print_results

# Load index
index_data = load_index("image_index.pkl")

# Search by image
results = search_by_image("path/to/query/image.jpg", index_data, top_k=5)
print_results(results)
```

## Project Structure

```
identify-image/
├── image_search.py      # Core search module
├── start_web.py         # Web service startup script
├── test_search.py       # Test script
├── build.bat            # Windows build script
├── start.bat            # Windows startup script
├── install.bat          # Windows dependency installer
├── build.sh             # macOS/Linux build script
├── start.sh             # macOS/Linux startup script
├── install.sh           # macOS/Linux dependency installer
├── fix_pytorch.bat      # PyTorch environment fix script (Windows)
└── image_index.pkl      # Image index file (generated after running)
```

## License

MIT License