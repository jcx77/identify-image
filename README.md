

Based on the code map provided, I can see this is an image search and identification system. Let me create the README documentation.

---

# 图像识别与检索系统

一个基于 CLIP 模型的图像识别与语义检索工具，支持通过文字描述或参考图片搜索目标图像。

## 功能特性

- **CLIP 模型支持**：使用 OpenAI 的 CLIP 模型进行图像和文本的特征提取
- **双向检索**：支持按文字描述搜索图片，或按参考图片检索相似图像
- **图像索引构建**：批量扫描文件夹并构建图像特征索引
- **Web 在线检索**：提供 Web 界面进行在线图像搜索
- **交互式 CLI**：支持命令行交互模式进行搜索

## 核心模块

### image_search.py

主要功能模块，包含以下核心函数：

| 函数 | 说明 |
|------|------|
| `get_model()` | 加载 CLIP 模型 |
| `encode_images()` | 对图像进行特征编码 |
| `encode_text()` | 对文本描述进行特征编码 |
| `scan_images()` | 扫描文件夹中的所有图像 |
| `build_index()` | 构建图像特征索引 |
| `load_index()` | 加载已保存的索引文件 |
| `expand_query()` | 扩展搜索query |
| `search_by_text()` | 按文字描述搜索图像 |
| `search_by_image()` | 按参考图片搜索相似图像 |
| `start_web()` | 启动 Web 服务 |

## 快速开始

### 环境要求

- Python 3.8+
- PyTorch
- transformers
- Flask

### 安装依赖

```bash
pip install torch transformers flask numpy pillow
```

### 构建图像索引

```python
from image_search import build_index

# 扫描图片文件夹并构建索引
build_index("path/to/your/images", "image_index.pkl")
```

### 命令行搜索

```python
from image_search import interactive_cli

interactive_cli("image_index.pkl")
```

### 启动 Web 服务

```python
from image_search import start_web

start_web("image_index.pkl", port=5000)
```

或使用提供的启动脚本：

```bash
# Windows
start.bat

# 或直接运行
python start_web.py
```

## 使用示例

### 按文字描述搜索

```python
from image_search import load_index, search_by_text, print_results

# 加载索引
index_data = load_index("image_index.pkl")

# 搜索图片
results = search_by_text("一只黄色的猫", index_data, top_k=5)
print_results(results)
```

### 按图片搜索

```python
from image_search import load_index, search_by_image, print_results

# 加载索引
index_data = load_index("image_index.pkl")

# 以图搜图
results = search_by_image("path/to/query/image.jpg", index_data, top_k=5)
print_results(results)
```

## 项目结构

```
identify-image/
├── image_search.py      # 核心搜索模块
├── start_web.py         # Web 服务启动脚本
├── test_search.py       # 测试脚本
├── build.bat            # Windows 构建脚本
├── start.bat            # Windows 启动脚本
├── fix_pytorch.bat      # PyTorch 环境修复脚本
└── image_index.pkl      # 图像索引文件（运行后生成）
```

## 许可证

MIT License