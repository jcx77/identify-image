"""
本地图片搜索工具 - 文搜图 + 以图搜图（检索策略优化版）
依赖：torch, torchvision, transformers, pillow, faiss-cpu, flask, numpy
"""

import os
import sys
import json
import pickle
import argparse
import threading
import re
from pathlib import Path

# 设置 Hugging Face 镜像（解决国内网络问题）
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HUB_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"

import numpy as np
from PIL import Image, UnidentifiedImageError

# ─────────────────────────────────────────────
# 全局配置
# ─────────────────────────────────────────────
DEFAULT_IMAGE_DIR = "./images"
INDEX_FILE = "pkl/image_index.pkl"

# 模型选择
MODEL_NAME = "OFA-Sys/chinese-clip-vit-huge-patch14"
# MODEL_NAME = "OFA-Sys/chinese-clip-vit-large-patch14"
# MODEL_NAME = "openai/clip-vit-large-patch14"
# MODEL_NAME = "openai/clip-vit-base-patch32"

SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".webp"}
TOP_K = 10
FLASK_PORT = 5002

# 搜索增强配置
ENABLE_MULTI_QUERY = True
ENABLE_QUERY_ENHANCE = True
DEBUG_MODE = False
IMAGE_STYLE = "mixed"

# 同义词词典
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

# ========== 优化配置 ==========
ENABLE_DYNAMIC_WEIGHT = True  # 动态权重调整
ENABLE_FILENAME_MATCH_SCORE = True  # 精细化文件名匹配
ENABLE_RERANK = True  # 重排序
ENABLE_MMR = True  # MMR多样性控制
RERANK_K = 50  # 重排序候选数（建议为最终TOP_K的3~5倍）
MMR_LAMBDA = 0.7  # MMR相关性权重（0~1，值越大越相关）
# ==============================

# ─────────────────────────────────────────────
# 延迟加载模型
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
# 特征提取（不变）
# ─────────────────────────────────────────────
def encode_images(image_paths: list[str]) -> np.ndarray:
    """批量提取图片特征向量"""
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
            if isinstance(image_features, torch.Tensor):
                vec = image_features
            elif hasattr(image_features, 'pooler_output'):
                vec = image_features.pooler_output
            elif hasattr(image_features, 'last_hidden_state'):
                vec = image_features.last_hidden_state[:, 0, :]
            else:
                vec = image_features[0] if isinstance(image_features, (tuple, list)) else image_features
            vec = torch.nn.functional.normalize(vec, p=2, dim=-1)
            vectors.append(vec.cpu().numpy().astype("float32")[0])
        except Exception as e:
            print(f"[WARN] 跳过损坏图片: {path}  ({e})")
            failed.append(path)
    return np.array(vectors, dtype="float32"), failed


def encode_text(text: str, enhance: bool = True) -> np.ndarray:
    """文本编码"""
    import torch
    model, processor, device = get_model()
    if enhance and "chinese" in MODEL_NAME.lower():
        enhanced_text = f"{text}的图片"
    else:
        enhanced_text = f"一张关于{text}的图片" if enhance else text
    inputs = processor(text=[enhanced_text], return_tensors="pt", padding=True).to(device)
    with torch.no_grad():
        text_features = model.get_text_features(**inputs)
    if isinstance(text_features, torch.Tensor):
        vec = text_features
    elif hasattr(text_features, 'pooler_output'):
        vec = text_features.pooler_output
    elif hasattr(text_features, 'last_hidden_state'):
        vec = text_features.last_hidden_state[:, 0, :]
    else:
        vec = text_features[0] if isinstance(text_features, (tuple, list)) else text_features
    vec = torch.nn.functional.normalize(vec, p=2, dim=-1)
    return vec.cpu().numpy().astype("float32")


# ─────────────────────────────────────────────
# 索引管理（添加 path_to_idx 映射）
# ─────────────────────────────────────────────
def scan_images(folder: str) -> list[str]:
    folder = Path(folder)
    paths = []
    for ext in SUPPORTED_EXT:
        paths.extend(folder.rglob(f"*{ext}"))
        paths.extend(folder.rglob(f"*{ext.upper()}"))
    return [str(p.resolve()) for p in paths]


def build_index(folder: str, index_path: str = INDEX_FILE, force: bool = False):
    import faiss
    all_paths = scan_images(folder)
    print(f"[INFO] 共发现 {len(all_paths)} 张图片")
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
    print(f"[INFO] 正在提取 {len(new_paths)} 张图片的特征...")
    new_vecs, failed = encode_images(new_paths)
    valid_paths = [p for p in new_paths if p not in failed]
    if len(new_vecs) == 0:
        print("[WARN] 没有成功处理任何图片")
        return index_data
    if index_data["vectors"] is not None:
        all_vecs = np.vstack([index_data["vectors"], new_vecs])
        all_paths_indexed = index_data["paths"] + valid_paths
    else:
        all_vecs = new_vecs
        all_paths_indexed = valid_paths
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
    import faiss
    if not os.path.exists(index_path):
        print(f"[ERROR] 索引文件不存在: {index_path}")
        print("[HINT]  请先运行:  python image_search.py build --dir <图片目录>")
        sys.exit(1)
    with open(index_path, "rb") as f:
        data = pickle.load(f)
    if "faiss_index" not in data:
        dim = data["vectors"].shape[1]
        faiss_index = faiss.IndexFlatIP(dim)
        faiss_index.add(data["vectors"])
        data["faiss_index"] = faiss_index
    # 建立路径到向量索引的映射（优化重排序和MMR）
    data["path_to_idx"] = {path: idx for idx, path in enumerate(data["paths"])}
    print(f"[INFO] 已加载索引，共 {len(data['paths'])} 条记录")
    return data


# ─────────────────────────────────────────────
# 查询预处理（同义词扩展）
# ─────────────────────────────────────────────
def expand_query(query: str) -> list[str]:
    expanded = [query]
    for key, synonyms in SYNONYMS.items():
        if key in query:
            for syn in synonyms:
                expanded.append(query.replace(key, syn))
    if len(query) > 2:
        for pattern, replacement in [("的", ""), ("一只", ""), ("一个", ""), ("一张", "")]:
            if pattern in query:
                expanded.append(query.replace(pattern, replacement))
    return list(set(expanded))


# ========== 新增：精细化文件名匹配评分 ==========
def calc_filename_match_score(filename: str, terms: list[str]) -> float:
    """
    计算文件名与搜索词组的匹配分数（0~1）
    - 完全匹配（词边界匹配）：1.0
    - 部分匹配（子串包含）：0.5
    - 无匹配：0.0
    """
    filename_lower = filename.lower()
    best_score = 0.0
    for term in terms:
        term_lower = term.lower()
        # 精确词边界匹配
        if re.search(r'\b' + re.escape(term_lower) + r'\b', filename_lower):
            best_score = max(best_score, 1.0)
        elif term_lower in filename_lower:
            best_score = max(best_score, 0.5)
    return best_score


# =============================================

# ========== 新增：重排序（Re-ranking） ==========
def rerank_candidates(query_vec: np.ndarray, candidates: list[dict], index_data: dict) -> list[dict]:
    """返回每个候选新增 visual_score 字段的列表"""
    path_to_idx = index_data.get("path_to_idx", {})
    vectors = index_data["vectors"]
    reranked = []
    for cand in candidates:
        path = cand["path"]
        idx = path_to_idx.get(path)
        if idx is not None:
            vec = vectors[idx]
            sim = float(np.dot(query_vec.flatten(), vec))
        else:
            sim = cand["score"]  # 降级
        new_cand = cand.copy()
        new_cand["visual_score"] = sim
        reranked.append((new_cand, sim))
    reranked.sort(key=lambda x: x[1], reverse=True)
    return [cand for cand, _ in reranked]


# =============================================

# ========== 新增：MMR多样性选择 ==========
def mmr_select(
        candidates: list[dict],
        index_data: dict,
        top_k: int,
        lambda_val: float = 0.7
) -> list[dict]:
    if len(candidates) <= top_k:
        return candidates

    path_to_idx = index_data.get("path_to_idx", {})
    vectors = index_data["vectors"]

    selected = []
    remaining = candidates.copy()

    if remaining:
        selected.append(remaining.pop(0))

    while len(selected) < top_k and remaining:
        best_idx = -1
        best_mmr = -float('inf')
        for i, cand in enumerate(remaining):
            # 优先使用视觉相似度作为相关性分数
            sim_q = cand.get('visual_score', cand['score'])
            # 与已选结果的最大视觉相似度
            max_sim_s = 0.0
            if selected:
                cand_vec = vectors[path_to_idx[cand["path"]]]
                for sel in selected:
                    sel_vec = vectors[path_to_idx[sel["path"]]]
                    sim = float(np.dot(cand_vec, sel_vec))
                    if sim > max_sim_s:
                        max_sim_s = sim
            mmr = lambda_val * sim_q - (1 - lambda_val) * max_sim_s
            if mmr > best_mmr:
                best_mmr = mmr
                best_idx = i
        if best_idx != -1:
            selected.append(remaining.pop(best_idx))
    return selected


# =============================================

# ─────────────────────────────────────────────
# 搜索（整合优化）
# ─────────────────────────────────────────────
def search_by_text(query: str, index_data: dict, top_k: int = TOP_K) -> list[dict]:
    """文搜图（优化版）"""
    print(f"\n[DEBUG] ===== search_by_text 被调用 =====")
    print(f"[DEBUG] 查询: {query}, top_k: {top_k}")
    import sys
    sys.stdout.flush()
    query = query.strip()
    query_len = len(query)

    # ========== 动态权重调整 ==========
    if ENABLE_DYNAMIC_WEIGHT:
        if query_len <= 2:
            visual_weight = 0.8
            filename_boost = 18.0
        elif query_len <= 5:
            visual_weight = 1.0
            filename_boost = 15.0
        else:
            visual_weight = 1.5
            filename_boost = 10.0
    else:
        visual_weight = 1.0
        filename_boost = 15.0

    # 查询扩展
    expanded_queries = expand_query(query)
    search_terms = expanded_queries

    # ========== 精细化文件名匹配 ==========
    filename_matches = {}  # path -> match_score
    if ENABLE_FILENAME_MATCH_SCORE:
        for path in index_data['paths']:
            filename = os.path.basename(path)
            match_score = calc_filename_match_score(filename, search_terms)
            if match_score > 0:
                filename_matches[path] = match_score
    else:
        # 兼容旧逻辑：简单布尔匹配
        for path in index_data['paths']:
            filename = os.path.basename(path)
            if any(term.lower() in filename.lower() for term in search_terms):
                filename_matches[path] = 1.0

    # 多查询融合（保持原有逻辑，但权重使用动态值）
    if ENABLE_MULTI_QUERY:
        # 根据图片风格生成查询变体（不变）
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
        else:  # mixed
            queries = [
                f"{query}",
                f"{query}的图片",
                f"一张{query}的照片",
                f"{query}的插画",
                f"包含{query}的图",
                f"{query}相关的图像",
                f"{query}",
                f"有{query}的图",
                f"{query}的画",
                f"关于{query}",
            ]
            weights = [3.0, 2.5, 2.0, 2.0, 1.8, 1.5, 2.5, 1.8, 1.5, 1.3]

        if DEBUG_MODE:
            print(f"[DEBUG] 原始查询: {query}")
            print(f"[DEBUG] 扩展查询: {expanded_queries}")
            print(f"[DEBUG] 查询变体: {queries}")

        all_results = {}
        for q, weight in zip(queries, weights):
            query_vec = encode_text(q, enhance=False)
            results = _run_search(query_vec, index_data, top_k * 10)

            for r in results:
                path = r['path']
                # 获取文件名匹配分数（0~1）
                match_score = filename_matches.get(path, 0.0)
                # 动态提升倍数 = visual_weight + match_score * (filename_boost - visual_weight)
                boost = visual_weight + match_score * (filename_boost - visual_weight)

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
        )
        for r in results:
            r['score'] = r['score'] / r['count']
            del r['count']
    else:
        query_vec = encode_text(query, enhance=ENABLE_QUERY_ENHANCE)
        results = _run_search(query_vec, index_data, top_k)

    # ========== 重排序（Re-ranking） ==========
    if ENABLE_RERANK and len(results) > 0:
        candidates = results[:min(RERANK_K, len(results))]
        raw_query_vec = encode_text(query, enhance=False)
        reranked = rerank_candidates(raw_query_vec, candidates, index_data)
        # 更新 score 为视觉相似度 * boost
        if ENABLE_FILENAME_MATCH_SCORE:
            for cand in reranked:
                path = cand['path']
                match_score = filename_matches.get(path, 0.0)
                boost = visual_weight + match_score * (filename_boost - visual_weight)
                cand['score'] = cand['visual_score'] * boost
        results = reranked
        # ========== 补全 visual_score（仅在未重排序且将使用 MMR 时） ==========
    if not ENABLE_RERANK and ENABLE_MMR:
        for r in results:
            r['visual_score'] = r['score']  # 使用 boost 后的分数作为视觉分（降级）
    # ========== MMR多样性控制 ==========
    if ENABLE_MMR and len(results) > top_k:
        results = mmr_select(results, index_data, top_k, MMR_LAMBDA)

    # 最终按相似度降序排序，保证输出顺序合理
    print("\n" + "="*60)
    print("排序前:", [(r['filename'], r['score']) for r in results[:5]])
    results.sort(key=lambda x: x['score'], reverse=True)
    print("排序后:", [(r['filename'], r['score']) for r in results[:5]])
    print("="*60 + "\n")
    import sys
    sys.stdout.flush()

    return results[:top_k]



def search_by_image(image_path: str, index_data: dict, top_k: int = TOP_K) -> list[dict]:
    """以图搜图（不变）"""
    vecs, failed = encode_images([image_path])
    if len(vecs) == 0:
        print(f"[ERROR] 无法读取图片: {image_path}")
        return []
    if vecs.ndim == 1:
        vecs = vecs.reshape(1, -1)
    return _run_search(vecs, index_data, top_k)


def _run_search(query_vec: np.ndarray, index_data: dict, top_k: int) -> list[dict]:
    faiss_index = index_data["faiss_index"]
    paths = index_data["paths"]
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
    """命令行输出（不变）"""
    if not results:
        print("[INFO] 未找到相关图片")
        return
    print(f"\n{'─' * 60}")
    print(f"  搜索结果（共 {len(results)} 条）")
    print(f"{'─' * 60}")
    for i, r in enumerate(results, 1):
        print(f"  [{i:>2}] 相似度: {r['score']:.4f}  {r['filename']}")
        print(f"       路径: {r['path']}")
    print(f"{'─' * 60}\n")


# ─────────────────────────────────────────────
# Flask Web 界面（不变）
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


def kill_port(port: int):
    """关闭占用指定端口的所有进程"""
    import subprocess
    try:
        result = subprocess.run(
            f'netstat -ano | findstr :{port}',
            shell=True, capture_output=True, text=True
        )
        pids = set()
        for line in result.stdout.splitlines():
            parts = line.split()
            if len(parts) >= 5 and 'LISTENING' in line:
                pids.add(parts[-1])
        for pid in pids:
            subprocess.run(f'taskkill /PID {pid} /F', shell=True,
                           capture_output=True)
            print(f"[INFO] 已关闭占用端口 {port} 的进程 PID={pid}")
    except Exception as e:
        print(f"[WARN] 清理端口失败: {e}")


def start_web(index_path: str = INDEX_FILE, port: int = FLASK_PORT):
    try:
        from flask import Flask, request, jsonify, send_file
        import time
    except ImportError:
        print("[ERROR] 请安装 flask: pip install flask")
        sys.exit(1)

    kill_port(port)

    app = Flask(__name__)
    index_data = load_index(index_path)

    @app.route("/")
    def index():
        return HTML_TEMPLATE

    @app.route("/search/text", methods=["POST"])
    def api_text_search():
        print("\n[DEBUG] 收到搜索请求")
        import sys
        sys.stdout.flush()
        data = request.get_json()
        query = data.get("query", "")
        print(f"[DEBUG] 查询词: {query}")
        sys.stdout.flush()
        top_k = int(data.get("top_k", TOP_K))
        t0 = time.time()
        results = search_by_text(query, index_data, top_k)
        elapsed = int((time.time() - t0) * 1000)
        print(f"[DEBUG] 搜索完成，返回 {len(results)} 条结果")
        sys.stdout.flush()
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
        if not path:
            return "not found", 404
        # 规范化路径以处理 Windows 路径问题
        path = os.path.normpath(path)
        if not os.path.exists(path):
            return "not found", 404
        if path not in index_data["paths"]:
            return "forbidden", 403
        # 根据文件扩展名自动判断 MIME 类型
        ext = os.path.splitext(path)[1].lower()
        mime_map = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.webp': 'image/webp'
        }
        mimetype = mime_map.get(ext, 'image/jpeg')
        return send_file(path, mimetype=mimetype)

    print(f"\n[INFO] Web 界面已启动: http://127.0.0.1:{port}")
    print("[INFO] 按 Ctrl+C 退出\n")
    app.run(host="127.0.0.1", port=port, debug=False)


# ─────────────────────────────────────────────
# 命令行交互模式（不变）
# ─────────────────────────────────────────────
def interactive_cli(index_path: str):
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

    p_build = sub.add_parser("build", help="扫描图片目录，建立/更新索引")
    p_build.add_argument("--dir", default=DEFAULT_IMAGE_DIR, help="图片目录路径")
    p_build.add_argument("--index", default=INDEX_FILE, help="索引文件保存路径")
    p_build.add_argument("--force", action="store_true", help="强制重建索引（忽略已有）")

    p_search = sub.add_parser("search", help="搜索图片")
    p_search.add_argument("--text", help="文字描述搜索")
    p_search.add_argument("--image", help="以图搜图（本地图片路径）")
    p_search.add_argument("--index", default=INDEX_FILE, help="索引文件路径")
    p_search.add_argument("--top-k", type=int, default=TOP_K, help="返回结果数量")

    p_web = sub.add_parser("web", help="启动 Web 界面")
    p_web.add_argument("--index", default=INDEX_FILE, help="索引文件路径")
    p_web.add_argument("--port", type=int, default=FLASK_PORT, help="端口号")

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
