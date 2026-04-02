# 本地图片搜索工具

基于 CLIP 模型的本地图片语义检索工具，支持中文文字搜图和以图搜图，完全离线运行。

## 功能

- 中文文字搜图（自动翻译为英文后检索）
- 以图搜图
- 透明背景图片自动标识
- 搜索结果批量勾选保存
- Web 界面，本地运行

---

## 环境要求

- Python 3.10+
- Windows 10/11（文件夹选择对话框依赖 tkinter，macOS/Linux 需调整）
- 内存建议 8GB+（模型约 1.7GB）
- 有 NVIDIA GPU 可加速，无 GPU 也可 CPU 运行

---

## 安装依赖

### 1. 安装 PyTorch

先去 [https://pytorch.org/get-started/locally](https://pytorch.org/get-started/locally) 根据你的环境选择命令。

**CPU 版本（无 GPU）：**
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

**CUDA 12.1 版本（有 NVIDIA GPU）：**
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

### 2. 安装其余依赖

```bash
pip install open_clip_torch transformers pillow numpy faiss-cpu flask deep-translator
```

各包说明：

| 包 | 用途 |
|----|------|
| `open_clip_torch` | 加载 ViT-L-14 laion2B 模型 |
| `transformers` | HuggingFace 模型支持（备用模型） |
| `pillow` | 图片读取与处理 |
| `numpy` | 向量计算 |
| `faiss-cpu` | 向量相似度检索 |
| `flask` | Web 服务 |
| `deep-translator` | 中文搜索词自动翻译为英文 |

> 如果安装 `faiss-cpu` 失败，可尝试：`pip install faiss-cpu --no-cache-dir`

---

## 首次运行：下载模型

程序使用 `ViT-L-14-laion2B-s32B-b82K` 模型，首次运行时会自动下载（约 1.7GB）。

国内网络通过镜像加速，已在代码中配置好：
```
https://hf-mirror.com
```

如果下载失败，可手动设置环境变量后再运行：
```bash
set HF_ENDPOINT=https://hf-mirror.com
```

---

## 使用步骤

### 第一步：构建图片索引

双击 `build.bat`，输入图片文件夹路径，等待索引构建完成。

或命令行运行：
```bash
cd src
python image_search.py build --dir "C:\你的图片目录"
```

索引文件保存在 `src/pkl/image_index.pkl`。

**强制重建索引（切换模型后必须执行）：**
```bash
python image_search.py build --dir "C:\你的图片目录" --force
```

### 第二步：启动 Web 界面

双击 `start.bat`，浏览器会自动打开。

或命令行运行：
```bash
cd src
python start_web.py
```

访问地址：`http://127.0.0.1:5002`

---

## 命令行搜索

```bash
# 文字搜图
python image_search.py search --text "猫咪"

# 以图搜图
python image_search.py search --image "C:\path\to\query.jpg"

# 指定返回数量
python image_search.py search --text "风景" --top-k 20
```

---

## 项目结构

```
IdentifyImage/
├── README.md
└── src/
    ├── image_search.py     # 核心模块（模型加载、索引、搜索、Web服务）
    ├── start_web.py        # Web 启动脚本
    ├── build.bat           # 构建索引（Windows 双击运行）
    ├── start.bat           # 启动 Web（Windows 双击运行）
    ├── fix_pytorch.bat     # PyTorch CPU 版修复脚本
    └── pkl/
        └── image_index.pkl # 索引文件（构建后生成）
```

---

## 常见问题

**Q: 提示 `索引文件不存在`**
先运行 `build.bat` 构建索引。

**Q: 模型下载很慢或失败**
确认 `HF_ENDPOINT` 已设置为 `https://hf-mirror.com`，或挂代理后重试。

**Q: 切换了模型但搜索结果不对**
切换模型后必须用 `--force` 重新构建索引，旧索引的向量维度与新模型不兼容。

**Q: 翻译失败**
中文搜索词翻译依赖网络（MyMemory 翻译服务），翻译失败时会自动降级使用原始中文，不影响搜索，但准确率会下降。

**Q: `faiss-cpu` 安装失败**
```bash
pip install faiss-cpu --no-cache-dir
# 或
conda install -c conda-forge faiss-cpu
```
