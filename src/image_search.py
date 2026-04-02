"""
本地图片搜索工具 - 文搜图 + 以图搜图
依赖：torch, torchvision, transformers, pillow, faiss-cpu, flask, numpy
"""

import os
import sys
import json
import pickle
import argparse
import threading
from pathlib import Path

# 设置 Hugging Face 镜像（解决国内网络问题）
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
# 设置 transformers 库使用镜像
os.environ["HF_HUB_ENDPOINT"] = "https://hf-mirror.com"
# 禁用符号链接（Windows 兼容性）
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import numpy as np
from PIL import Image, UnidentifiedImageError

# ─────────────────────────────────────────────
# 全局配置
# ─────────────────────────────────────────────
DEFAULT_IMAGE_DIR = "./images"          # 默认图片目录（可通过命令行覆盖）
INDEX_FILE = "pkl/image_index.pkl"         # 索引文件路径

# 模型选择（根据需求选择）
# 选项1：中文 CLIP Huge（最强中文理解，但需要更多内存和时间）
# MODEL_NAME = "OFA-Sys/chinese-clip-vit-huge-patch14"
# 选项2：中文 CLIP Large（中文理解较好，推荐）
#MODEL_NAME = "OFA-Sys/chinese-clip-vit-large-patch14"
# 选项3：OpenAI CLIP Large（稳定，多语言支持）
MODEL_NAME = "openai/clip-vit-large-patch14"
# 选项4：OpenAI CLIP Base（更快，内存占用小）
# MODEL_NAME = "openai/clip-vit-base-patch32"

SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".webp"}
TOP_K = 10                             # 默认返回前 N 条结果
FLASK_PORT = 5000                      # Web 界面端口

# 搜索增强配置（提高准确率）
ENABLE_MULTI_QUERY = True              # 启用多查询融合（推荐）
ENABLE_QUERY_ENHANCE = True            # 启用查询增强（推荐）
DEBUG_MODE = False                     # 调试模式：显示详细搜索过程

# 图片风格配置（针对不同类型的图片优化）
IMAGE_STYLE = "mixed"                  # 可选: "photo"（真实照片）, "illustration"（插画/AI生成）, "mixed"（混合类型）

# 同义词词典（可自定义扩展）
SYNONYMS = {
    "兔子": ["兔", "小兔", "野兔", "兔兔"],
    "猫": ["猫咪", "小猫", "猫猫", "喵"],
    "狗": ["狗狗", "小狗", "犬", "汪"],
    "人": ["人物", "人像", "角色", "人类"],
    "风景": ["景色", "自然", "山水", "风光"],
    "房子": ["建筑", "房屋", "屋子", "楼房"],
    "女孩": ["女生", "少女", "女性", "姑娘"],
    "男孩": ["男生", "少年", "男性", "小伙"],
    "花": ["花朵", "鲜花", "花卉"],
    "树": ["树木", "大树", "植物"],
    "车": ["汽车", "车辆", "轿车"],
    "食物": ["美食", "食品", "吃的"],
    "动物": ["动物们", "生物", "小动物"],
}

# 中英翻译词典（OpenAI CLIP 对英文理解更好）
CN_TO_EN = {
    "手指": "finger",
    "日历": "calendar",
    "章鱼": "octopus",
    "乌贼": "squid",
    "天": "sky",
    "地": "ground",
    "莺": "oriole",
    "燕": "swallow",
    "鸟": "bird",
    "人": "person",
    "飞蛾": "moth",
    "果实": "fruit",
    "女娲": "Nuwa",
    "云": "cloud",
    "星": "star",
    "春": "spring",
    "夏": "summer",
    "秋": "autumn",
    "冬": "winter",
    "梅": "plum blossom",
    "兰": "orchid",
    "竹": "bamboo",
    "菊": "chrysanthemum",
    "翻译": "translation",
    "花": "flower",
    "梭子鱼": "barracuda",
    "猫": "cat",
    "狗": "dog",
    "兔子": "rabbit",
    "树": "tree",
    "房子": "house",
    "车": "car",
    "食物": "food",
    "动物": "animal",
}

# 权重配置（可根据实际效果调整）
FILENAME_MATCH_BOOST = 15.0    # 文件名匹配权重（提高到15倍）
VISUAL_WEIGHT = 1.0            # 视觉相似度基础权重

# ─────────────────────────────────────────────
# 延迟加载模型（首次使用时才加载，节省启动时间）
# ─────────────────────────────────────────────
_model = None
_processor = None
_device = None

def get_model():
    global _model, _processor, _device
    if _model is None:
        import torch
        from transformers import CLIPModel, CLIPProcessor
        _device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"[INFO] 加载 CLIP 模型: {MODEL_NAME}")
        print(f"[INFO] 设备: {_device}")
        print(f"[INFO] 使用镜像: {os.environ.get('HF_ENDPOINT', 'default')}")
        _processor = CLIPProcessor.from_pretrained(MODEL_NAME)
        _model = CLIPModel.from_pretrained(MODEL_NAME).to(_device)
        _model.eval()
        print("[INFO] 模型加载完成")
    return _model, _processor, _device


# ─────────────────────────────────────────────
# 特征提取
# ─────────────────────────────────────────────
def encode_images(image_paths: list[str]) -> np.ndarray:
    """批量提取图片特征向量，返回 shape=(N, D) 的 float32 数组。"""
    import torch
    model, processor, device = get_model()
    vectors = []
    failed = []

    for idx, path in enumerate(image_paths, 1):
        try:
            print(f"[INFO] 处理图片 {idx}/{len(image_paths)}: {os.path.basename(path)}")
            img = Image.open(path).convert("RGB")
            inputs = processor(images=img, return_tensors="pt").to(device)
            with torch.no_grad():
                image_features = model.get_image_features(**inputs)

            # 从输出中提取 tensor（处理不同的返回类型）
            if isinstance(image_features, torch.Tensor):
                vec = image_features
            elif hasattr(image_features, 'pooler_output'):
                vec = image_features.pooler_output
            elif hasattr(image_features, 'last_hidden_state'):
                vec = image_features.last_hidden_state[:, 0, :]  # 取 CLS token
            else:
                # 尝试直接索引
                vec = image_features[0] if isinstance(image_features, (tuple, list)) else image_features

            # L2 归一化
            vec = torch.nn.functional.normalize(vec, p=2, dim=-1)
            # 转换为 numpy，保持 2D 形状 (1, D)
            vec_np = vec.cpu().numpy().astype("float32")
            vectors.append(vec_np[0])  # 只取第一个元素，但保持 1D
        except (UnidentifiedImageError, OSError, Exception) as e:
            print(f"[WARN] 跳过损坏图片: {path}  ({e})")
            failed.append(path)

    return np.array(vectors, dtype="float32"), failed


def encode_text(text: str, enhance: bool = True) -> np.ndarray:
    """将文本描述编码为特征向量。

    Args:
        text: 查询文本
        enhance: 是否启用查询增强（添加更详细的描述词）
    """
    import torch
    model, processor, device = get_model()

    # 查询增强：针对中文模型优化
    if enhance:
        # 检测是否为中文模型
        is_chinese_model = "chinese" in MODEL_NAME.lower()
        if is_chinese_model:
            # 中文模型：使用更自然的中文描述
            enhanced_text = f"{text}的图片"
        else:
            # 英文模型：保持原有策略
            enhanced_text = f"一张关于{text}的图片"
    else:
        enhanced_text = text

    inputs = processor(text=[enhanced_text], return_tensors="pt", padding=True).to(device)
    with torch.no_grad():
        text_features = model.get_text_features(**inputs)

    # 从输出中提取 tensor（处理不同的返回类型）
    if isinstance(text_features, torch.Tensor):
        vec = text_features
    elif hasattr(text_features, 'pooler_output'):
        vec = text_features.pooler_output
    elif hasattr(text_features, 'last_hidden_state'):
        vec = text_features.last_hidden_state[:, 0, :]  # 取 CLS token
    else:
        vec = text_features[0] if isinstance(text_features, (tuple, list)) else text_features

    # L2 归一化
    vec = torch.nn.functional.normalize(vec, p=2, dim=-1)
    # 返回 2D 数组 (1, D) 用于 FAISS 搜索
    return vec.cpu().numpy().astype("float32")


# ─────────────────────────────────────────────
# 索引管理
# ─────────────────────────────────────────────
def scan_images(folder: str) -> list[str]:
    """扫描文件夹内所有支持格式的图片路径。"""
    folder = Path(folder)
    paths = []
    for ext in SUPPORTED_EXT:
        paths.extend(folder.rglob(f"*{ext}"))
        paths.extend(folder.rglob(f"*{ext.upper()}"))
    return [str(p.resolve()) for p in paths]


def build_index(folder: str, index_path: str = INDEX_FILE, force: bool = False):
    """
    扫描 folder 内的图片，建立/更新向量索引，保存到 index_path。
    支持增量更新：只处理新增图片。
    """
    import faiss

    all_paths = scan_images(folder)
    print(f"[INFO] 共发现 {len(all_paths)} 张图片")

    # 加载已有索引
    if os.path.exists(index_path) and not force:
        with open(index_path, "rb") as f:
            index_data = pickle.load(f)
        existing = set(index_data["paths"])
        new_paths = [p for p in all_paths if p not in existing]
        print(f"[INFO] 已有 {len(existing)} 条索引，新增 {len(new_paths)} 张")
    else:
        index_data = {"paths": [], "vectors": None}
        new_paths = all_paths

    if not new_paths:
        print("[INFO] 无新图片，索引已是最新")
        return index_data

    # 提取新图片特征
    print(f"[INFO] 正在提取 {len(new_paths)} 张图片的特征...")
    new_vecs, failed = encode_images(new_paths)
    valid_paths = [p for p in new_paths if p not in failed]

    if len(new_vecs) == 0:
        print("[WARN] 没有成功处理任何图片")
        return index_data

    # 合并向量与路径
    if index_data["vectors"] is not None:
        all_vecs = np.vstack([index_data["vectors"], new_vecs])
        all_paths_indexed = index_data["paths"] + valid_paths
    else:
        all_vecs = new_vecs
        all_paths_indexed = valid_paths

    # 构建 FAISS 内积索引（向量已 L2 归一化，内积 = 余弦相似度）
    dim = all_vecs.shape[1]
    faiss_index = faiss.IndexFlatIP(dim)
    faiss_index.add(all_vecs)

    index_data = {
        "paths": all_paths_indexed,
        "vectors": all_vecs,
        "faiss_index": faiss_index,
        "dim": dim,
    }

    with open(index_path, "wb") as f:
        pickle.dump(index_data, f)

    print(f"[INFO] 索引已保存到 {index_path}，共 {len(all_paths_indexed)} 条")
    return index_data


def load_index(index_path: str = INDEX_FILE):
    """加载已有索引，如不存在则报错提示。"""
    import faiss

    if not os.path.exists(index_path):
        print(f"[ERROR] 索引文件不存在: {index_path}")
        print("[HINT]  请先运行:  python image_search.py build --dir <图片目录>")
        sys.exit(1)

    with open(index_path, "rb") as f:
        data = pickle.load(f)

    # 兼容旧索引（未含 faiss_index 对象）
    if "faiss_index" not in data:
        dim = data["vectors"].shape[1]
        faiss_index = faiss.IndexFlatIP(dim)
        faiss_index.add(data["vectors"])
        data["faiss_index"] = faiss_index

    print(f"[INFO] 已加载索引，共 {len(data['paths'])} 条记录")
    return data


# ─────────────────────────────────────────────
# 查询预处理
# ─────────────────────────────────────────────
def expand_query(query: str) -> list[str]:
    """扩展查询词，提高召回率。

    Args:
        query: 原始查询

    Returns:
        扩展后的查询词列表
    """
    expanded = [query]

    # 添加英文翻译（OpenAI CLIP 对英文理解更好）
    for cn, en in CN_TO_EN.items():
        if cn in query:
            expanded.append(query.replace(cn, en))
            # 如果查询就是这个词，直接添加英文
            if query == cn:
                expanded.append(en)

    # 添加同义词
    for key, synonyms in SYNONYMS.items():
        if key in query:
            for syn in synonyms:
                expanded.append(query.replace(key, syn))

    # 分词处理（简单的中文分词）
    # 如果查询包含多个词，尝试拆分
    if len(query) > 2:
        # 常见的组合词拆分
        common_patterns = [
            ("的", ""),  # 去掉"的"
            ("一只", ""),
            ("一个", ""),
            ("一张", ""),
        ]
        for pattern, replacement in common_patterns:
            if pattern in query:
                expanded.append(query.replace(pattern, replacement))

    return list(set(expanded))  # 去重


# ─────────────────────────────────────────────
# 搜索
# ─────────────────────────────────────────────
def search_by_text(query: str, index_data: dict, top_k: int = TOP_K) -> list[dict]:
    """文搜图：输入文字，返回最相似的图片列表。

    Args:
        query: 查询文本
        index_data: 索引数据
        top_k: 返回结果数量
    """
    # 查询预处理：去除多余空格
    query = query.strip()

    # 查询扩展：添加同义词和变体
    expanded_queries = expand_query(query)
    search_terms = expanded_queries

    # 文件名匹配（只匹配文件名，不包括路径）
    filename_matches = []
    for path in index_data['paths']:
        filename = os.path.basename(path)
        # 检查所有搜索词（包括同义词）
        for term in search_terms:
            if term.lower() in filename.lower():
                filename_matches.append(path)
                break

    if ENABLE_MULTI_QUERY:
        # 根据图片风格生成不同的查询变体
        if IMAGE_STYLE == "illustration":
            queries = [
                f"{query}",
                f"{query}的插画",
                f"{query}的绘画",
                f"一幅{query}的画",
                f"{query}的卡通图",
            ]
            weights = [2.0, 1.5, 1.5, 1.2, 1.2]
        elif IMAGE_STYLE == "photo":
            queries = [
                query,
                f"一张{query}的照片",
                f"{query}图片",
                f"{query}的摄影作品",
            ]
            weights = [2.0, 1.5, 1.2, 1.0]
        else:  # mixed - 混合类型，适用于各种图片
            # 大幅扩展查询变体，提高召回率
            queries = [
                f"{query}",
                f"{query}的图片",
                f"一张{query}的照片",
                f"{query}的插画",
                f"包含{query}的图",
                f"{query}相关的图像",
                f"{query}",  # 纯关键词（重复以增加权重）
                f"有{query}的图",
                f"{query}的画",
                f"关于{query}",
            ]
            weights = [3.0, 2.5, 2.0, 2.0, 1.8, 1.5, 2.5, 1.8, 1.5, 1.3]

        if DEBUG_MODE:
            print(f"[DEBUG] 原始查询: {query}")
            print(f"[DEBUG] 扩展查询: {expanded_queries}")
            print(f"[DEBUG] 查询变体: {queries}")
            print(f"[DEBUG] 文件名匹配: {len(filename_matches)} 个")

        # 对每个查询进行搜索（扩大搜索范围以提高召回率）
        all_results = {}
        for q, weight in zip(queries, weights):
            query_vec = encode_text(q, enhance=False)
            results = _run_search(query_vec, index_data, top_k * 10)  # 从3倍提升到10倍

            for r in results:
                path = r['path']
                # 只对文件名匹配提升权重
                boost = FILENAME_MATCH_BOOST if path in filename_matches else VISUAL_WEIGHT

                if path in all_results:
                    all_results[path]['score'] += r['score'] * weight * boost
                    all_results[path]['count'] += weight
                else:
                    all_results[path] = {
                        'path': path,
                        'score': r['score'] * weight * boost,
                        'count': weight,
                        'filename': r['filename']
                    }

        # 按加权平均分数排序
        results = sorted(
            all_results.values(),
            key=lambda x: x['score'] / x['count'],
            reverse=True
        )[:top_k]

        for r in results:
            r['score'] = r['score'] / r['count']
            del r['count']

        return results
    else:
        query_vec = encode_text(query, enhance=ENABLE_QUERY_ENHANCE)
        return _run_search(query_vec, index_data, top_k)


def search_by_image(image_path: str, index_data: dict, top_k: int = TOP_K) -> list[dict]:
    """以图搜图：输入图片路径，返回最相似的图片列表。"""
    vecs, failed = encode_images([image_path])
    if len(vecs) == 0:
        print(f"[ERROR] 无法读取图片: {image_path}")
        return []
    # 确保 vecs 是 2D 数组 (N, D)
    if vecs.ndim == 1:
        vecs = vecs.reshape(1, -1)
    return _run_search(vecs, index_data, top_k)


def _run_search(query_vec: np.ndarray, index_data: dict, top_k: int) -> list[dict]:
    """执行向量检索，返回结果列表（含路径、相似度分数）。"""
    faiss_index = index_data["faiss_index"]
    paths = index_data["paths"]

    # 确保 query_vec 是 2D 数组
    if query_vec.ndim == 1:
        query_vec = query_vec.reshape(1, -1)

    # 调试信息：检查维度匹配
    if query_vec.shape[1] != faiss_index.d:
        print(f"[ERROR] 维度不匹配: query_vec={query_vec.shape[1]}, index={faiss_index.d}")
        print(f"[HINT] 请重新构建索引: python image_search.py build --dir <图片目录> --force")
        raise ValueError(f"查询向量维度 {query_vec.shape[1]} 与索引维度 {faiss_index.d} 不匹配")

    k = min(top_k, len(paths))
    scores, indices = faiss_index.search(query_vec, k)

    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0:
            continue
        results.append({
            "path": paths[idx],
            "score": float(score),
            "filename": os.path.basename(paths[idx]),
        })
    return results


def print_results(results: list[dict]):
    """命令行格式化输出搜索结果。"""
    if not results:
        print("[INFO] 未找到相关图片")
        return
    print(f"\n{'─'*60}")
    print(f"  搜索结果（共 {len(results)} 条）")
    print(f"{'─'*60}")
    for i, r in enumerate(results, 1):
        print(f"  [{i:>2}] 相似度: {r['score']:.4f}  {r['filename']}")
        print(f"       路径: {r['path']}")
    print(f"{'─'*60}\n")


# ─────────────────────────────────────────────
# Flask Web 界面
# ─────────────────────────────────────────────
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>本地图片搜索</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: system-ui, sans-serif; background: #f5f5f5; color: #333; }
  header { background: #1a1a2e; color: #fff; padding: 16px 24px; font-size: 1.2rem; }
  .container { max-width: 1100px; margin: 24px auto; padding: 0 16px; }
  .search-box { background: #fff; border-radius: 8px; padding: 20px; box-shadow: 0 1px 4px rgba(0,0,0,.1); margin-bottom: 24px; }
  .tabs { display: flex; gap: 8px; margin-bottom: 16px; }
  .tab { padding: 6px 16px; border: 1px solid #ccc; border-radius: 20px; cursor: pointer; background: #fff; }
  .tab.active { background: #1a1a2e; color: #fff; border-color: #1a1a2e; }
  .input-row { display: flex; gap: 8px; }
  input[type=text] { flex: 1; padding: 8px 12px; border: 1px solid #ccc; border-radius: 6px; font-size: 1rem; }
  input[type=file] { flex: 1; padding: 6px; border: 1px solid #ccc; border-radius: 6px; }
  button.btn { padding: 8px 20px; background: #1a1a2e; color: #fff; border: none; border-radius: 6px; cursor: pointer; font-size: 1rem; }
  button.btn:hover { background: #16213e; }
  .results { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 16px; }
  .card { background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,.1); }
  .card img { width: 100%; height: 160px; object-fit: cover; display: block; }
  .card-body { padding: 8px 10px; font-size: 0.8rem; color: #555; }
  .score { font-weight: bold; color: #1a1a2e; }
  .fname { word-break: break-all; margin-top: 2px; }
  .empty { text-align: center; padding: 40px; color: #999; }
  #status { color: #888; font-size: 0.9rem; margin-top: 8px; }
  .pane { display: none; } .pane.active { display: block; }
</style>
</head>
<body>
<header>本地图片搜索工具（完全离线）</header>
<div class="container">
  <div class="search-box">
    <div class="tabs">
      <button class="tab active" onclick="switchTab('text', this)">文字搜图</button>
      <button class="tab" onclick="switchTab('image', this)">以图搜图</button>
    </div>

    <div id="pane-text" class="pane active">
      <div class="input-row">
        <input type="text" id="query" placeholder="输入描述，例如：猫咪、风景、证件照..." onkeydown="if(event.key==='Enter')doSearch()">
        <button class="btn" onclick="doSearch()">搜索</button>
      </div>
    </div>

    <div id="pane-image" class="pane">
      <div class="input-row">
        <input type="file" id="img-file" accept="image/*">
        <button class="btn" onclick="doImageSearch()">以图搜图</button>
      </div>
    </div>

    <div id="status"></div>
  </div>
  <div class="results" id="results"></div>
</div>
<script>
function switchTab(name, el) {
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.pane').forEach(p => p.classList.remove('active'));
  el.classList.add('active');
  document.getElementById('pane-' + name).classList.add('active');
}

async function doSearch() {
  const q = document.getElementById('query').value.trim();
  if (!q) return;
  setStatus('搜索中...');
  const res = await fetch('/search/text', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({query: q, top_k: 20})
  });
  const data = await res.json();
  renderResults(data.results);
  setStatus(`找到 ${data.results.length} 条结果（耗时 ${data.elapsed}ms）`);
}

async function doImageSearch() {
  const file = document.getElementById('img-file').files[0];
  if (!file) return;
  setStatus('分析图片中...');
  const fd = new FormData();
  fd.append('file', file);
  fd.append('top_k', 20);
  const res = await fetch('/search/image', {method:'POST', body: fd});
  const data = await res.json();
  renderResults(data.results);
  setStatus(`找到 ${data.results.length} 条结果（耗时 ${data.elapsed}ms）`);
}

function renderResults(results) {
  const el = document.getElementById('results');
  if (!results.length) { el.innerHTML = '<div class="empty">未找到相关图片</div>'; return; }
  el.innerHTML = results.map(r => `
    <div class="card">
      <img src="/img?path=${encodeURIComponent(r.path)}" loading="lazy" onerror="this.style.display='none'">
      <div class="card-body">
        <div class="score">相似度: ${r.score.toFixed(4)}</div>
        <div class="fname">${r.filename}</div>
      </div>
    </div>`).join('');
}

function setStatus(msg) { document.getElementById('status').textContent = msg; }
</script>
</body>
</html>
"""

def start_web(index_path: str = INDEX_FILE, port: int = FLASK_PORT):
    """启动 Flask Web 界面。"""
    try:
        from flask import Flask, request, jsonify, send_file, Response
        import io, time
    except ImportError:
        print("[ERROR] 请安装 flask: pip install flask")
        sys.exit(1)

    app = Flask(__name__)
    index_data = load_index(index_path)

    @app.route("/")
    def index():
        return HTML_TEMPLATE

    @app.route("/search/text", methods=["POST"])
    def api_text_search():
        data = request.get_json()
        query = data.get("query", "")
        top_k = int(data.get("top_k", TOP_K))
        t0 = time.time()
        results = search_by_text(query, index_data, top_k)
        elapsed = int((time.time() - t0) * 1000)
        return jsonify({"results": results, "elapsed": elapsed})

    @app.route("/search/image", methods=["POST"])
    def api_image_search():
        import tempfile, time
        file = request.files.get("file")
        top_k = int(request.form.get("top_k", TOP_K))
        if not file:
            return jsonify({"error": "no file"}), 400
        suffix = Path(file.filename).suffix
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            file.save(tmp.name)
            t0 = time.time()
            results = search_by_image(tmp.name, index_data, top_k)
            elapsed = int((time.time() - t0) * 1000)
        os.unlink(tmp.name)
        return jsonify({"results": results, "elapsed": elapsed})

    @app.route("/img")
    def serve_image():
        path = request.args.get("path", "")
        if not os.path.exists(path):
            return "not found", 404
        # 安全校验：只允许访问已索引的图片路径
        if path not in index_data["paths"]:
            return "forbidden", 403
        return send_file(path)

    print(f"\n[INFO] Web 界面已启动: http://127.0.0.1:{port}")
    print("[INFO] 按 Ctrl+C 退出\n")
    app.run(host="127.0.0.1", port=port, debug=False)


# ─────────────────────────────────────────────
# 命令行交互模式
# ─────────────────────────────────────────────
def interactive_cli(index_path: str):
    """交互式命令行搜索循环。"""
    index_data = load_index(index_path)
    print("\n命令行搜索模式")
    print("  t <文字>          文字搜图，例如: t 一只猫")
    print("  i <图片路径>      以图搜图，例如: i /path/to/photo.jpg")
    print("  q                 退出\n")

    while True:
        try:
            line = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n退出")
            break

        if not line:
            continue
        if line.lower() == "q":
            print("退出")
            break

        parts = line.split(maxsplit=1)
        cmd = parts[0].lower()

        if cmd == "t" and len(parts) > 1:
            results = search_by_text(parts[1], index_data)
            print_results(results)
        elif cmd == "i" and len(parts) > 1:
            results = search_by_image(parts[1].strip('"').strip("'"), index_data)
            print_results(results)
        else:
            print("[HINT] 使用 t <文字> 或 i <图片路径>，q 退出")


# ─────────────────────────────────────────────
# 入口
# ─────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="本地图片搜索工具（文搜图 + 以图搜图）",
        formatter_class=argparse.RawTextHelpFormatter,
        epilog="""
使用示例:
  # 1. 建立索引（首次使用）
  python image_search.py build --dir ./my_photos

  # 2. 增量更新索引（新增图片后）
  python image_search.py build --dir ./my_photos

  # 3. 强制重建索引
  python image_search.py build --dir ./my_photos --force

  # 4. 文字搜图（命令行）
  python image_search.py search --text "猫咪"

  # 5. 以图搜图（命令行）
  python image_search.py search --image ./query.jpg

  # 6. 启动 Web 界面
  python image_search.py web

  # 7. 交互式命令行
  python image_search.py cli
""",
    )

    sub = parser.add_subparsers(dest="cmd")

    # build 子命令
    p_build = sub.add_parser("build", help="扫描图片目录，建立/更新索引")
    p_build.add_argument("--dir", default=DEFAULT_IMAGE_DIR, help="图片目录路径")
    p_build.add_argument("--index", default=INDEX_FILE, help="索引文件保存路径")
    p_build.add_argument("--force", action="store_true", help="强制重建索引（忽略已有）")

    # search 子命令
    p_search = sub.add_parser("search", help="搜索图片")
    p_search.add_argument("--text", help="文字描述搜索")
    p_search.add_argument("--image", help="以图搜图（本地图片路径）")
    p_search.add_argument("--index", default=INDEX_FILE, help="索引文件路径")
    p_search.add_argument("--top-k", type=int, default=TOP_K, help="返回结果数量")

    # web 子命令
    p_web = sub.add_parser("web", help="启动 Web 界面")
    p_web.add_argument("--index", default=INDEX_FILE, help="索引文件路径")
    p_web.add_argument("--port", type=int, default=FLASK_PORT, help="端口号")

    # cli 子命令
    p_cli = sub.add_parser("cli", help="交互式命令行模式")
    p_cli.add_argument("--index", default=INDEX_FILE, help="索引文件路径")

    args = parser.parse_args()

    if args.cmd == "build":
        build_index(args.dir, args.index, args.force)

    elif args.cmd == "search":
        if not args.text and not args.image:
            print("[ERROR] 请指定 --text 或 --image")
            sys.exit(1)
        index_data = load_index(args.index)
        if args.text:
            results = search_by_text(args.text, index_data, args.top_k)
        else:
            results = search_by_image(args.image, index_data, args.top_k)
        print_results(results)

    elif args.cmd == "web":
        start_web(args.index, args.port)

    elif args.cmd == "cli":
        interactive_cli(args.index)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
