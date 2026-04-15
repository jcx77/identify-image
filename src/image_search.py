"""
本地图片搜索工具 - 文搜图 + 以图搜图（检索策略优化版）
依赖：torch, torchvision, transformers, pillow, faiss-cpu, flask, numpy
"""

import os
import sys
import pickle
import json
import argparse
from pathlib import Path

# 加载 .env 文件（如果存在）
def _load_env():
    """加载项目根目录的 .env 文件到环境变量（不覆盖已有值）"""
    env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if os.path.exists(env_file):
        try:
            with open(env_file, encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        key, value = line.split("=", 1)
                        os.environ.setdefault(key.strip(), value.strip())
        except Exception as e:
            print(f"[WARN] 加载 .env 文件失败: {e}")

_load_env()

# HuggingFace 离线模式（优先使用本地缓存，避免联网超时）
os.environ.setdefault("HF_HUB_OFFLINE", "1")

# 本地模型目录（相对于 src/ 的上级，即项目根目录）
LOCAL_MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
# 索引文件路径（相对于 src/ 目录）
INDEX_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pkl", "image_index.pkl")

import numpy as np
from PIL import Image, UnidentifiedImageError

# ─────────────────────────────────────────────
# 全局配置
# ─────────────────────────────────────────────
DEFAULT_IMAGE_DIR = "./images"

# 模型选择
MODEL_NAME = "OFA-Sys/chinese-clip-vit-large-patch14"
# MODEL_NAME = "laion/CLIP-ViT-L-14-laion2B-s32B-b82K"
# MODEL_NAME = "OFA-Sys/chinese-clip-vit-huge-patch14"
# MODEL_NAME = "google/siglip-so400m-patch14-384"  # 需要 pip install sentencepiece protobuf
# MODEL_NAME = "OFA-Sys/chinese-clip-vit-large-patch14"
# MODEL_NAME = "openai/clip-vit-large-patch14"
# MODEL_NAME = "openai/clip-vit-base-patch32"

SUPPORTED_EXT = {".jpg", ".jpeg", ".png", ".webp"}
TOP_K = 10
FLASK_PORT = 5002
BATCH_SIZE = int(os.environ.get("BATCH_SIZE", "16"))  # 图片编码批大小，OOM 时自动减半
# MPS 设备自动降低 batch size（避免 segfault）
_MPS_BATCH_SIZE = int(os.environ.get("MPS_BATCH_SIZE", "4"))

# LLM 语义理解配置（可选，不配置则走纯 CLIP 搜索）
LLM_API_KEY = os.environ.get("LLM_API_KEY", "")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://one.iflytek.com/api/llm/console/chat")
LLM_MODEL = os.environ.get("LLM_MODEL", "claude-sonnet-4-6")
LLM_CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pkl", "llm_cache.json")

# 搜索增强配置
ENABLE_MULTI_QUERY = True
ENABLE_QUERY_ENHANCE = True
DEBUG_MODE = False
IMAGE_STYLE = "mixed"
MIN_SCORE_THRESHOLD = float(os.environ.get("MIN_SCORE_THRESHOLD", "0.15"))  # 绝对最低分
SCORE_DROP_RATIO = float(os.environ.get("SCORE_DROP_RATIO", "0.6"))  # 相对最高分的最低比例

# 同义词词典（中文）
SYNONYMS = {
    "兔子": ["兔", "小兔", "野兔", "兔兔"],
    "猫": ["猫咪", "小猫", "猫猫", "喵"],
    "狗": ["狗狗", "小狗", "犬", "汪"],
    "人": ["人物", "人像", "角色", "人类"],
    "男人": ["男性", "男子", "男士", "男生"],
    "女人": ["女性", "女子", "女士", "女生"],
    "风景": ["景色", "自然", "山水", "风光"],
    "房子": ["建筑", "房屋", "屋子", "楼房"],
    "女孩": ["女生", "少女", "女性", "姑娘"],
    "男孩": ["男生", "少年", "男性", "小伙"],
    "花": ["花朵", "鲜花", "花卉"],
    "树": ["树木", "大树", "植物"],
    "车": ["汽车", "车辆", "轿车"],
    "食物": ["美食", "食品", "吃的"],
    "动物": ["动物们", "生物", "小动物"],
    # 情感 / 态度
    "高兴": ["开心", "快乐", "喜悦", "欢乐", "愉快"],
    "难过": ["伤心", "悲伤", "悲痛", "忧伤"],
    "生气": ["愤怒", "发怒", "恼怒"],
    "害怕": ["恐惧", "惊恐", "畏惧", "惊吓"],
    "骄傲": ["自豪", "得意", "傲慢"],
    "谦虚": ["谦逊", "虚心", "低调"],
    # 动作 / 行为
    "叮咛": ["叮嘱", "嘱咐", "嘱托", "交代", "告诫"],
    "叮嘱": ["叮咛", "嘱咐", "嘱托", "交代", "告诫"],
    "嘱咐": ["叮咛", "叮嘱", "嘱托", "交代"],
    "奔跑": ["跑步", "飞奔", "疾跑", "奔驰"],
    "思考": ["思索", "沉思", "深思", "冥想"],
    "学习": ["读书", "看书", "研读", "学"],
    "劳动": ["干活", "工作", "劳作"],
    "玩耍": ["嬉戏", "游戏", "玩"],
    "歌唱": ["唱歌", "歌", "唱"],
    "舞蹈": ["跳舞", "舞", "舞蹈"],
    # 自然 / 天气
    "下雨": ["雨", "雨天", "降雨", "暴雨"],
    "下雪": ["雪", "雪天", "降雪", "大雪"],
    "太阳": ["阳光", "日", "日光", "烈日"],
    "月亮": ["月", "明月", "月光"],
    "星星": ["星", "星辰", "繁星"],
    "春天": ["春", "春季", "春日"],
    "夏天": ["夏", "夏季", "夏日"],
    "秋天": ["秋", "秋季", "秋日"],
    "冬天": ["冬", "冬季", "冬日"],
    # 颜色
    "红色": ["红", "赤", "朱红", "红色的"],
    "蓝色": ["蓝", "碧蓝", "蔚蓝"],
    "绿色": ["绿", "翠绿", "碧绿"],
    "白色": ["白", "雪白", "洁白"],
    "黑色": ["黑", "漆黑", "乌黑"],
    "黄色": ["黄", "金黄", "橙黄"],
}

# 英文同义词词典（翻译后用于扩展）
SYNONYMS_EN = {
    "rabbit": ["bunny", "hare"],
    "cat": ["kitten", "kitty", "feline"],
    "dog": ["puppy", "canine", "doggy"],
    "person": ["people", "human", "figure", "portrait"],
    "landscape": ["scenery", "nature", "view"],
    "house": ["building", "architecture", "home"],
    "girl": ["woman", "lady", "female"],
    "boy": ["man", "male", "guy"],
    "flower": ["blossom", "floral"],
    "tree": ["plant", "vegetation"],
    "car": ["vehicle", "automobile"],
    "food": ["meal", "dish", "cuisine"],
    "animal": ["creature", "wildlife"],
    "bird": ["avian"],
    "fish": ["aquatic"],
    "mountain": ["hill", "peak"],
    "ocean": ["sea", "water"],
    "sky": ["cloud", "heaven"],
}

# ========== 设备选择 ==========
def _select_device():
    """选择推理设备：环境变量 DEVICE 可强制指定，否则自动选择 cuda > mps > cpu"""
    import torch
    forced = os.environ.get("DEVICE", "").strip().lower()
    if forced:
        if forced == "cuda" and torch.cuda.is_available():
            return "cuda"
        if forced == "mps" and hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        if forced == "cpu":
            return "cpu"
        print(f"[WARN] DEVICE={forced} 不可用，回退自动选择")
    if torch.cuda.is_available():
        return "cuda"
    if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        return "mps"
    return "cpu"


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
_text_vector_cache = {}  # text -> normalized numpy vector (1, dim)
TEXT_CACHE_MAX_SIZE = 1000

# ONNX 加速（可选）
_onnx_session = None
_onnx_tried = False  # 避免重复尝试加载失败的 ONNX
ONNX_MODEL_PATH = os.path.join(LOCAL_MODEL_DIR, "clip_text_encoder.onnx")
_tokenizer = None


def get_tokenizer():
    """独立缓存 tokenizer，ONNX 路径下不需要加载完整 PyTorch 模型"""
    global _tokenizer
    if _tokenizer is None:
        import open_clip
        _tokenizer = open_clip.get_tokenizer('ViT-L-14')
    return _tokenizer


def get_onnx_session():
    """懒加载 ONNX session，不存在则尝试自动导出"""
    global _onnx_session, _onnx_tried
    if _onnx_session is not None:
        return _onnx_session
    if _onnx_tried:
        return None
    _onnx_tried = True

    if not os.path.exists(ONNX_MODEL_PATH):
        # 尝试自动导出
        _auto_export_onnx()

    if os.path.exists(ONNX_MODEL_PATH):
        try:
            import onnxruntime as ort
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            _onnx_session = ort.InferenceSession(
                ONNX_MODEL_PATH, sess_options, providers=["CPUExecutionProvider"]
            )
            print(f"[INFO] ONNX 加速已启用")
            return _onnx_session
        except ImportError:
            print("[INFO] 未安装 onnxruntime，使用 PyTorch 推理（pip install onnxruntime 可加速）")
        except Exception as e:
            print(f"[WARN] ONNX 加载失败，回退 PyTorch: {e}")
    return None


def _auto_export_onnx():
    """首次运行时自动导出文本编码器到 ONNX"""
    try:
        import torch
        import onnxruntime  # noqa: F401 确认已安装

        # 需要 PyTorch 模型来导出
        model, _, _ = get_model()
        if model is None:
            return

        print("[INFO] 首次运行，正在导出 ONNX 模型（仅需一次）...")

        class TextEncoderWrapper(torch.nn.Module):
            def __init__(self, clip_model):
                super().__init__()
                self.clip_model = clip_model
            def forward(self, text_tokens):
                return self.clip_model.encode_text(text_tokens)

        wrapper = TextEncoderWrapper(model)
        wrapper.eval()

        tokenizer = get_tokenizer()
        dummy_input = tokenizer(["a photo of a cat"])

        torch.onnx.export(
            wrapper, dummy_input, ONNX_MODEL_PATH,
            input_names=["input"], output_names=["output"],
            dynamic_axes={"input": {0: "batch"}, "output": {0: "batch"}},
            opset_version=17, do_constant_folding=True, dynamo=False,
        )
        print(f"[INFO] ONNX 模型已导出: {ONNX_MODEL_PATH} ({os.path.getsize(ONNX_MODEL_PATH) / 1024 / 1024:.1f} MB)")
    except ImportError:
        pass  # onnxruntime 未安装，静默跳过
    except Exception as e:
        print(f"[WARN] ONNX 自动导出失败: {e}")


def get_model():
    global _model, _processor, _device
    if _model is None:
        import torch
        print("[INFO] 首次搜索需要热身，大约等待几秒就好...")
        # 根据模型名称选择加载方式
        if "laion" in MODEL_NAME.lower():
            # OpenCLIP 模型
            import open_clip
            _device = _select_device()
            # 检查本地模型文件
            local_model_path = os.path.join(LOCAL_MODEL_DIR, "open_clip_pytorch_model.bin")
            if os.path.exists(local_model_path):
                pretrained = local_model_path
                print(f"[INFO] 使用本地模型: {local_model_path}")
            else:
                pretrained = 'laion2b_s32b_b82k'
                os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
                os.environ["HF_HUB_ENDPOINT"] = "https://hf-mirror.com"
                os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
                print(f"[INFO] 本地模型不存在，从网络下载: {MODEL_NAME}")
            print(f"[INFO] 设备: {_device}")
            _model, _, _processor = open_clip.create_model_and_transforms(
                'ViT-L-14',
                pretrained=pretrained,
                device=_device
            )
            _model.eval()
            print("[INFO] 模型加载完成")
        else:
            # HuggingFace transformers 模型
            if "chinese-clip" in MODEL_NAME.lower() or "chinese_clip" in MODEL_NAME.lower():
                from transformers import ChineseCLIPModel, ChineseCLIPProcessor
                ModelClass, ProcessorClass = ChineseCLIPModel, ChineseCLIPProcessor
            else:
                from transformers import CLIPModel, CLIPProcessor
                ModelClass, ProcessorClass = CLIPModel, CLIPProcessor
            _device = _select_device()
            local_hf_path = os.path.join(LOCAL_MODEL_DIR, MODEL_NAME.replace("/", "_"))
            if os.path.isdir(local_hf_path):
                model_source = local_hf_path
                print(f"[INFO] 使用本地模型: {local_hf_path}")
            else:
                model_source = MODEL_NAME
                os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
                os.environ["HF_HUB_ENDPOINT"] = "https://hf-mirror.com"
                os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
                os.environ["HF_HUB_OFFLINE"] = "1"  # 优先使用本地缓存
                print(f"[INFO] 本地模型不存在，尝试从缓存或网络加载: {MODEL_NAME}")
            print(f"[INFO] 设备: {_device}")
            _processor = ProcessorClass.from_pretrained(model_source)
            _model = ModelClass.from_pretrained(model_source).to(_device)
            _model.eval()
            print("[INFO] 模型加载完成")
    return _model, _processor, _device


# ─────────────────────────────────────────────
# 特征提取（批量推理）
# ─────────────────────────────────────────────
def _encode_image_batch(model, processor, device, imgs, is_openclip):
    """编码一个 batch 的图片，OOM 时返回 None"""
    import torch
    try:
        if is_openclip:
            tensors = torch.stack([processor(img) for img in imgs]).to(device)
            with torch.inference_mode():
                features = model.encode_image(tensors)
            vecs = torch.nn.functional.normalize(features, p=2, dim=-1)
            return vecs.cpu().numpy().astype("float32")
        else:
            inputs = processor(images=imgs, return_tensors="pt", padding=True).to(device)
            with torch.inference_mode():
                image_features = model.get_image_features(**inputs)
            if isinstance(image_features, torch.Tensor):
                vecs = image_features
            elif hasattr(image_features, 'pooler_output'):
                vecs = image_features.pooler_output
            elif hasattr(image_features, 'last_hidden_state'):
                vecs = image_features.last_hidden_state[:, 0, :]
            else:
                vecs = image_features[0] if isinstance(image_features, (tuple, list)) else image_features
            vecs = torch.nn.functional.normalize(vecs, p=2, dim=-1)
            return vecs.cpu().numpy().astype("float32")
    except RuntimeError as e:
        if "out of memory" in str(e).lower() or "oom" in str(e).lower():
            return None
        raise


def encode_images(image_paths: list[str]) -> np.ndarray:
    """批量提取图片特征向量（batch inference + OOM 自动降级）"""
    import time
    model, processor, device = get_model()
    all_vectors = []
    failed = []
    total = len(image_paths)

    is_openclip = "laion" in MODEL_NAME.lower()
    batch_size = _MPS_BATCH_SIZE if device == "mps" else BATCH_SIZE
    t_global_start = time.time()
    processed = 0

    for batch_start in range(0, total, batch_size):
        batch_paths = image_paths[batch_start:batch_start + batch_size]

        # 阶段1：加载并预处理图片，过滤损坏文件
        batch_imgs = []
        batch_valid_paths = []
        for path in batch_paths:
            try:
                img = Image.open(path).convert("RGB")
                batch_imgs.append(img)
                batch_valid_paths.append(path)
            except Exception as e:
                print(f"[WARN] 跳过损坏图片: {os.path.basename(path)}  ({e})")
                failed.append(path)

        if not batch_imgs:
            continue

        # 阶段2：批量推理
        batch_vecs = _encode_image_batch(
            model, processor, device, batch_imgs, is_openclip
        )
        if batch_vecs is None:
            # OOM: 逐张降级处理
            print(f"[WARN] 批量推理 OOM，降级为逐张处理")
            for img, path in zip(batch_imgs, batch_valid_paths):
                vec = _encode_image_batch(
                    model, processor, device, [img], is_openclip
                )
                if vec is not None:
                    all_vectors.append(vec[0])
                else:
                    print(f"[WARN] 跳过图片（内存不足）: {os.path.basename(path)}")
                    failed.append(path)
                processed += 1
            batch_size = max(1, batch_size // 2)
            print(f"[INFO] batch_size 已降至 {batch_size}")
            continue

        for vec in batch_vecs:
            all_vectors.append(vec)
        processed += len(batch_valid_paths)

        # 吞吐日志
        elapsed = time.time() - t_global_start
        speed = processed / elapsed if elapsed > 0 else 0
        batch_end = min(batch_start + batch_size, total)
        print(f"[INFO] 进度 {batch_end}/{total}  "
              f"速度 {speed:.1f} 张/秒  "
              f"已用 {elapsed:.0f}s")

    if not all_vectors:
        return np.array([], dtype="float32"), failed
    return np.array(all_vectors, dtype="float32"), failed


def encode_text(text: str, enhance: bool = True) -> np.ndarray:
    """文本编码（带缓存 + ONNX 加速）"""
    is_openclip = "laion" in MODEL_NAME.lower()

    if is_openclip:
        if enhance:
            enhanced_text = f"a photo of {text}"
        else:
            enhanced_text = text
        # 缓存检查
        if enhanced_text in _text_vector_cache:
            return _text_vector_cache[enhanced_text].copy()
        # ONNX 路径
        session = get_onnx_session()
        if session is not None:
            tokenizer = get_tokenizer()
            tokens_np = tokenizer([enhanced_text]).numpy().astype(np.int64)
            output = session.run(None, {"input": tokens_np})[0]
            result = output / np.linalg.norm(output, axis=-1, keepdims=True)
            result = result.astype("float32")
        else:
            # PyTorch 回退
            import torch
            model, processor, device = get_model()
            tokenizer = get_tokenizer()
            text_tokens = tokenizer([enhanced_text]).to(device)
            with torch.inference_mode():
                text_features = model.encode_text(text_tokens)
            vec = torch.nn.functional.normalize(text_features, p=2, dim=-1)
            result = vec.cpu().numpy().astype("float32")
        # 写入缓存
        if len(_text_vector_cache) >= TEXT_CACHE_MAX_SIZE:
            _text_vector_cache.clear()
        _text_vector_cache[enhanced_text] = result.copy()
        return result
    else:
        # HuggingFace transformers
        import torch
        model, processor, device = get_model()
        if enhance and "chinese" in MODEL_NAME.lower():
            enhanced_text = f"{text}的图片"
        else:
            enhanced_text = f"a photo of {text}" if enhance else text
        # 缓存检查
        if enhanced_text in _text_vector_cache:
            return _text_vector_cache[enhanced_text].copy()
        inputs = processor(text=[enhanced_text], return_tensors="pt", padding=True).to(device)
        with torch.inference_mode():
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
        result = vec.cpu().numpy().astype("float32")
        # 写入缓存
        if len(_text_vector_cache) >= TEXT_CACHE_MAX_SIZE:
            _text_vector_cache.clear()
        _text_vector_cache[enhanced_text] = result.copy()
        return result


def encode_texts_batch(texts: list[str]) -> np.ndarray:
    """批量文本编码（带缓存），一次模型调用编码多个文本，返回 (N, dim) 的向量矩阵"""
    # 区分已缓存和未缓存的文本
    cached_vecs = {}
    uncached_indices = []
    for i, text in enumerate(texts):
        if text in _text_vector_cache:
            cached_vecs[i] = _text_vector_cache[text]
        else:
            uncached_indices.append(i)

    # 全部命中缓存，直接返回
    if not uncached_indices:
        return np.vstack([cached_vecs[i] for i in range(len(texts))])

    # 编码未缓存的文本
    uncached_texts = [texts[i] for i in uncached_indices]
    new_vecs = _encode_texts_batch_raw(uncached_texts)

    # 写入缓存
    if len(_text_vector_cache) + len(uncached_indices) >= TEXT_CACHE_MAX_SIZE:
        _text_vector_cache.clear()
    for j, idx in enumerate(uncached_indices):
        vec = new_vecs[j:j+1]
        _text_vector_cache[texts[idx]] = vec.copy()
        cached_vecs[idx] = vec

    return np.vstack([cached_vecs[i] for i in range(len(texts))])


def _encode_texts_batch_raw(texts: list[str]) -> np.ndarray:
    """批量文本编码（无缓存 + ONNX 加速），返回 (N, dim) 的向量矩阵"""
    is_openclip = "laion" in MODEL_NAME.lower()

    if is_openclip:
        # ONNX 路径
        session = get_onnx_session()
        if session is not None:
            tokenizer = get_tokenizer()
            tokens_np = tokenizer(texts).numpy().astype(np.int64)
            output = session.run(None, {"input": tokens_np})[0]
            vecs = output / np.linalg.norm(output, axis=-1, keepdims=True)
            return vecs.astype("float32")
        # PyTorch 回退
        import torch
        model, processor, device = get_model()
        tokenizer = get_tokenizer()
        text_tokens = tokenizer(texts).to(device)
        with torch.inference_mode():
            text_features = model.encode_text(text_tokens)
        vecs = torch.nn.functional.normalize(text_features, p=2, dim=-1)
        return vecs.cpu().numpy().astype("float32")
    else:
        import torch
        model, processor, device = get_model()
        inputs = processor(text=texts, return_tensors="pt", padding=True).to(device)
        with torch.inference_mode():
            text_features = model.get_text_features(**inputs)
        if isinstance(text_features, torch.Tensor):
            vecs = text_features
        elif hasattr(text_features, 'pooler_output'):
            vecs = text_features.pooler_output
        elif hasattr(text_features, 'last_hidden_state'):
            vecs = text_features.last_hidden_state[:, 0, :]
        else:
            vecs = text_features[0] if isinstance(text_features, (tuple, list)) else text_features
        vecs = torch.nn.functional.normalize(vecs, p=2, dim=-1)
        return vecs.cpu().numpy().astype("float32")


# ─────────────────────────────────────────────
# 索引管理（添加 path_to_idx 映射）
# ─────────────────────────────────────────────
def scan_images(folder: str) -> list[str]:
    folder = Path(folder)
    seen = set()
    paths = []
    for ext in SUPPORTED_EXT:
        for p in folder.rglob(f"*{ext}"):
            resolved = str(p.resolve())
            key = os.path.normcase(resolved)
            if key not in seen:
                seen.add(key)
                paths.append(resolved)
        for p in folder.rglob(f"*{ext.upper()}"):
            resolved = str(p.resolve())
            key = os.path.normcase(resolved)
            if key not in seen:
                seen.add(key)
                paths.append(resolved)
    return paths


def build_index(folder: str, index_path: str = INDEX_FILE, force: bool = False):
    import faiss
    import time

    t_total_start = time.time()

    all_paths = scan_images(folder)
    print(f"[INFO] 共发现 {len(all_paths)} 张图片")
    if os.path.exists(index_path) and not force:
        try:
            with open(index_path, "rb") as f:
                index_data = pickle.load(f)
            existing = set(index_data["paths"])
            new_paths = [p for p in all_paths if p not in existing]
            print(f"[INFO] 已有 {len(existing)} 条索引，新增 {len(new_paths)} 张")
        except Exception as e:
            print(f"[WARN] 索引文件损坏 ({e})，将重新构建")
            index_data = {"paths": [], "vectors": None}
            new_paths = all_paths
    else:
        index_data = {"paths": [], "vectors": None}
        new_paths = all_paths
    if not new_paths:
        print("[INFO] 无新图片，索引已是最新")
        return index_data

    print(f"[INFO] 正在提取 {len(new_paths)} 张图片的特征...")
    t_encode_start = time.time()
    new_vecs, failed = encode_images(new_paths)
    t_encode_elapsed = time.time() - t_encode_start

    valid_paths = [p for p in new_paths if p not in failed]
    if len(new_vecs) == 0:
        print("[WARN] 没有成功处理任何图片")
        return index_data

    print(f"[INFO] 特征提取完成，耗时 {t_encode_elapsed:.2f}s，平均 {t_encode_elapsed/len(valid_paths):.2f}s/张")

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

    t_total_elapsed = time.time() - t_total_start
    print(f"[INFO] 索引已保存到 {index_path}，共 {len(all_paths_indexed)} 条")
    print(f"[INFO] 总耗时 {t_total_elapsed:.2f}s")
    return index_data


def load_index(index_path: str = INDEX_FILE):
    import faiss
    if not os.path.exists(index_path):
        print(f"[ERROR] 索引文件不存在: {index_path}")
        print("[HINT]  请先运行:  python image_search.py build --dir <图片目录>")
        sys.exit(1)
    try:
        with open(index_path, "rb") as f:
            data = pickle.load(f)
    except Exception as e:
        print(f"[ERROR] 索引文件损坏: {e}")
        print("[HINT]  请运行:  python image_search.py build --dir <图片目录> --force")
        sys.exit(1)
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
# 中文→英文翻译（离线降级）
# ─────────────────────────────────────────────
_translation_cache = {}


def _contains_chinese(text: str) -> bool:
    return any('\u4e00' <= ch <= '\u9fff' for ch in text)


def translate_to_english(text: str) -> str:
    """中文翻译为英文，失败时返回原文"""
    if not _contains_chinese(text):
        return text
    if text in _translation_cache:
        return _translation_cache[text]
    try:
        from deep_translator import MyMemoryTranslator
        result = MyMemoryTranslator(source='zh-CN', target='en-US').translate(text)
        if result:
            # 去掉翻译结果末尾可能带的句号
            result = result.rstrip('.')
            _translation_cache[text] = result
            print(f"[INFO] 翻译: {text} -> {result}")
            return result
    except Exception as e:
        print(f"[WARN] 翻译失败，使用原文: {text} ({e})")
    return text


# ─────────────────────────────────────────────
# 查询预处理（同义词扩展）
# ─────────────────────────────────────────────
def expand_query(query: str) -> list[str]:
    expanded = [query]
    # 中文同义词扩展
    # 先找出所有在 query 中匹配的词典 key，按长度降序
    matched_keys = sorted(
        [key for key in SYNONYMS if key in query],
        key=len, reverse=True
    )
    # 记录已被覆盖的字符位置，避免短词替换长词内部的子串
    covered = set()
    for key in matched_keys:
        start = query.find(key)
        if start == -1:
            continue
        key_positions = set(range(start, start + len(key)))
        # 如果这个 key 的位置已经被更长的词覆盖，跳过
        if key_positions & covered:
            continue
        covered |= key_positions
        for syn in SYNONYMS[key]:
            expanded.append(query.replace(key, syn, 1))

    if len(query) > 2:
        for pattern, replacement in [("的", ""), ("一只", ""), ("一个", ""), ("一张", "")]:
            if pattern in query:
                expanded.append(query.replace(pattern, replacement))
    # 英文同义词扩展（对翻译后的英文查询）
    query_lower = query.lower()
    for key, synonyms in SYNONYMS_EN.items():
        if key in query_lower:
            for syn in synonyms:
                expanded.append(query_lower.replace(key, syn))
    return list(set(expanded))


# ─────────────────────────────────────────────
# LLM 语义理解（可选增强）
# ─────────────────────────────────────────────
_llm_cache = None

LLM_SYSTEM_PROMPT = """你是一个图片搜索助手。用户会输入一段文字（可能是古诗、成语、典故、抽象描述、或日常词汇），你需要理解其深层含义，然后输出 3~5 个简短的"可视化检索短语"，用于在图片库中搜索匹配的图片。

要求：
1. 每个短语描述一个具体的视觉画面（主体+属性+场景/动作）
2. 用中文输出
3. 从最具体到最宽泛排列
4. 每行一个短语，不要编号，不要其他解释
5. 如果输入词有近义词/同义词（如叮咛=叮嘱），务必在输出中覆盖这些近义词的画面

示例：
输入：满身雪白走将来
输出：
一只白色的鸡在走路
白色的公鸡
白色家禽
白色的鸟在行走
雪白的动物

输入：儿童急走追黄蝶
输出：
小孩奔跑追赶黄色蝴蝶
儿童在菜花田里追蝴蝶
田园里奔跑的孩子
黄色蝴蝶飞舞
春天的乡村田野

输入：叮咛
输出：
长辈叮嘱孩子
母亲嘱咐出门的孩子
老师叮嘱学生
家人在门口告别叮咛
温馨的嘱托场景"""


def _load_llm_cache() -> dict:
    """加载 LLM 缓存"""
    global _llm_cache
    if _llm_cache is not None:
        return _llm_cache
    if os.path.exists(LLM_CACHE_FILE):
        try:
            with open(LLM_CACHE_FILE, "r", encoding="utf-8") as f:
                _llm_cache = json.load(f)
        except Exception:
            _llm_cache = {}
    else:
        _llm_cache = {}
    return _llm_cache


def _save_llm_cache():
    """保存 LLM 缓存"""
    if _llm_cache is None:
        return
    os.makedirs(os.path.dirname(LLM_CACHE_FILE), exist_ok=True)
    try:
        with open(LLM_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(_llm_cache, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[WARN] LLM 缓存保存失败: {e}")


def llm_understand_query(query: str) -> list[str]:
    """调用 LLM 理解查询语义，返回 3~5 个视觉描述候选短语。
    无 API key 或调用失败时返回空列表（降级为纯 CLIP 搜索）。"""
    if not LLM_API_KEY:
        return []

    # 精确缓存命中
    cache = _load_llm_cache()
    if query in cache:
        phrases = cache[query]
        if DEBUG_MODE:
            print(f"[DEBUG] LLM 缓存命中: {query} -> {phrases}")
        return phrases

    # 调用 LLM API（OpenAI 兼容格式）
    try:
        import urllib.request
        import urllib.error

        url = f"{LLM_BASE_URL.rstrip('/')}/v1/chat/completions"
        payload = json.dumps({
            "model": LLM_MODEL,
            "messages": [
                {"role": "system", "content": LLM_SYSTEM_PROMPT},
                {"role": "user", "content": query}
            ],
            "temperature": 0.3,
            "max_tokens": 200,
        }).encode("utf-8")

        req = urllib.request.Request(url, data=payload, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {LLM_API_KEY}",
        })

        print(f"[INFO] LLM 语义理解中: {query}")
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read().decode("utf-8"))

        content = result["choices"][0]["message"]["content"].strip()
        phrases = [line.strip() for line in content.splitlines() if line.strip()]
        phrases = phrases[:5]  # 最多 5 个

        if phrases:
            # 写入缓存
            cache[query] = phrases
            _save_llm_cache()
            print(f"[INFO] LLM 理解结果: {phrases}")
        return phrases

    except Exception as e:
        print(f"[WARN] LLM 调用失败，降级为纯 CLIP 搜索: {e}")
        return []
def calc_filename_match_score(filename: str, terms: list[str]) -> float:
    """
    计算文件名与搜索词组的匹配分数（0~1）
    - 文件名（去扩展名）完全等于搜索词：1.0
    - 子串包含：0.5
    - 无匹配：0.0
    """
    name_no_ext = os.path.splitext(filename)[0].lower()
    best_score = 0.0
    for term in terms:
        term_lower = term.lower()
        if name_no_ext == term_lower:
            best_score = max(best_score, 1.0)
        elif term_lower in name_no_ext:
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
    query = query.strip()
    query_len = len(query)

    # ========== 查询语言处理 ==========
    is_chinese_model = "chinese" in MODEL_NAME.lower()
    if is_chinese_model:
        query_for_model = query  # 中文模型直接用中文
    else:
        query_for_model = translate_to_english(query)  # 英文模型需翻译

    # ========== LLM 语义理解（可选） ==========
    llm_phrases = llm_understand_query(query)

    # ========== 动态权重调整 ==========
    if ENABLE_DYNAMIC_WEIGHT:
        if query_len <= 2:
            visual_weight = 1.0
            filename_boost = 3.0
        elif query_len <= 5:
            visual_weight = 1.0
            filename_boost = 2.5
        else:
            visual_weight = 1.0
            filename_boost = 2.0
    else:
        visual_weight = 1.0
        filename_boost = 2.0

    # 查询扩展（中文原文 + 模型查询都扩展）
    expanded_queries = expand_query(query)
    if query_for_model != query:
        expanded_queries.extend(expand_query(query_for_model))
    search_terms = list(set(expanded_queries))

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

    # 多查询融合
    if ENABLE_MULTI_QUERY:
        q = query_for_model
        if is_chinese_model:
            # 中文模型：中文模板
            if IMAGE_STYLE == "illustration":
                queries = [
                    q,
                    f"{q}的插画",
                    f"{q}的画",
                    f"{q}的绘画",
                    f"{q}的卡通",
                ]
                weights = [2.5, 2.0, 1.8, 1.5, 1.5]
            elif IMAGE_STYLE == "photo":
                queries = [
                    q,
                    f"{q}的照片",
                    f"{q}的摄影",
                    f"{q}的相片",
                ]
                weights = [2.5, 2.0, 1.5, 1.2]
            else:  # mixed
                queries = [
                    q,
                    f"{q}的图片",
                    f"{q}的照片",
                    f"一张{q}的图",
                    f"{q}的插画",
                    f"{q}的画",
                ]
                weights = [3.0, 2.5, 2.0, 1.8, 1.5, 1.5]
        else:
            # 英文模型：英文模板
            if IMAGE_STYLE == "illustration":
                queries = [
                    q,
                    f"an illustration of {q}",
                    f"a drawing of {q}",
                    f"a painting of {q}",
                    f"a cartoon of {q}",
                ]
                weights = [2.5, 2.0, 1.8, 1.5, 1.5]
            elif IMAGE_STYLE == "photo":
                queries = [
                    q,
                    f"a photo of {q}",
                    f"a photograph of {q}",
                    f"a picture of {q}",
                ]
                weights = [2.5, 2.0, 1.5, 1.2]
            else:  # mixed
                queries = [
                    q,
                    f"a photo of {q}",
                    f"an image of {q}",
                    f"a picture of {q}",
                    f"an illustration of {q}",
                    f"a drawing of {q}",
                ]
                weights = [3.0, 2.5, 2.0, 1.8, 1.5, 1.5]

        # ========== LLM 候选短语追加到查询变体 ==========
        if llm_phrases:
            for phrase in llm_phrases:
                queries.append(phrase)
                weights.append(2.5)  # LLM 候选权重与原始查询接近

        if DEBUG_MODE:
            print(f"[DEBUG] 原始查询: {query}")
            print(f"[DEBUG] 模型查询: {query_for_model}")
            print(f"[DEBUG] 扩展查询: {expanded_queries}")
            print(f"[DEBUG] 查询变体: {queries}")

        all_results = {}
        # 批量编码所有查询变体（一次模型调用替代多次）
        all_query_vecs = encode_texts_batch(queries)
        raw_query_vec = all_query_vecs[0:1]  # queries[0]=query_en，供重排序复用

        # 批量 FAISS 搜索（一次调用替代多次）
        all_search_results = _run_search_batch(all_query_vecs, index_data, top_k * 10)

        for i, weight in enumerate(weights):
            results = all_search_results[i]

            for r in results:
                path = r['path']
                # 获取文件名匹配分数（0~1）
                match_score = filename_matches.get(path, 0.0)
                # 动态提升倍数 = visual_weight + match_score * (filename_boost - visual_weight)
                boost = visual_weight + match_score * (filename_boost - visual_weight)

                if path in all_results:
                    all_results[path]['score'] += r['score'] * weight * boost
                    all_results[path]['count'] += weight * boost
                else:
                    all_results[path] = {
                        'path': path,
                        'score': r['score'] * weight * boost,
                        'count': weight * boost,
                        'filename': r['filename'],
                        'has_transparency': r.get('has_transparency', False),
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
        query_vec = encode_text(query_for_model, enhance=ENABLE_QUERY_ENHANCE)
        raw_query_vec = encode_text(query_for_model, enhance=False)
        results = _run_search(query_vec, index_data, top_k)

    # ========== 重排序（Re-ranking） ==========
    if ENABLE_RERANK and len(results) > 0:
        candidates = results[:min(RERANK_K, len(results))]
        reranked = rerank_candidates(raw_query_vec, candidates, index_data)
        # 融合分数 = 多查询融合分 * 0.3 + 视觉重排分 * 0.7
        for cand in reranked:
            path = cand['path']
            match_score = filename_matches.get(path, 0.0)
            boost = visual_weight + match_score * (filename_boost - visual_weight)
            fusion_score = cand['score']  # 多查询融合阶段的分数
            visual_score = cand['visual_score'] * boost
            cand['score'] = fusion_score * 0.3 + visual_score * 0.7
        results = reranked
        # ========== 补全 visual_score（仅在未重排序且将使用 MMR 时） ==========
    if not ENABLE_RERANK and ENABLE_MMR:
        for r in results:
            r['visual_score'] = r['score']  # 使用 boost 后的分数作为视觉分（降级）
    # ========== MMR多样性控制 ==========
    if ENABLE_MMR and len(results) > top_k:
        results = mmr_select(results, index_data, top_k, MMR_LAMBDA)

    # 最终按相似度降序排序
    results.sort(key=lambda x: x['score'], reverse=True)

    final_results = results[:top_k]
    # 动态过滤低分结果：绝对阈值 + 分数断层检测
    if final_results:
        max_score = final_results[0]['score']
        abs_threshold = max(MIN_SCORE_THRESHOLD, max_score * SCORE_DROP_RATIO)
        # 分数断层检测：如果相邻结果分数跳跃超过最高分的 10%，截断
        gap_threshold = max_score * 0.10
        cut_idx = len(final_results)
        for i in range(1, len(final_results)):
            if final_results[i - 1]['score'] - final_results[i]['score'] > gap_threshold:
                cut_idx = i
                break
        final_results = final_results[:cut_idx]
        # 再用绝对阈值兜底
        final_results = [r for r in final_results if r['score'] >= abs_threshold]
    # 仅对最终结果检查透明度（避免对所有候选图片做文件I/O）
    for r in final_results:
        r['has_transparency'] = _check_transparency(r['path'])
    return final_results



def search_by_image(image_path: str, index_data: dict, top_k: int = TOP_K) -> list[dict]:
    """以图搜图（不变）"""
    vecs, failed = encode_images([image_path])
    if len(vecs) == 0:
        print(f"[ERROR] 无法读取图片: {image_path}")
        return []
    if vecs.ndim == 1:
        vecs = vecs.reshape(1, -1)
    results = _run_search(vecs, index_data, top_k)
    for r in results:
        r['has_transparency'] = _check_transparency(r['path'])
    return results


def _run_search(query_vec: np.ndarray, index_data: dict, top_k: int) -> list[dict]:
    faiss_index = index_data["faiss_index"]
    paths = index_data["paths"]
    k = min(top_k, len(paths))
    scores, indices = faiss_index.search(query_vec, k)
    results = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0:
            continue
        path = paths[idx]
        results.append({
            "path": path,
            "score": float(score),
            "filename": os.path.basename(path),
            "has_transparency": False,
        })
    return results


def _run_search_batch(query_vecs: np.ndarray, index_data: dict, top_k: int) -> list[list[dict]]:
    """批量 FAISS 搜索：query_vecs shape (N, dim)，返回 N 个结果列表"""
    faiss_index = index_data["faiss_index"]
    paths = index_data["paths"]
    k = min(top_k, len(paths))
    scores, indices = faiss_index.search(query_vecs, k)
    all_results = []
    for q_idx in range(len(query_vecs)):
        results = []
        for score, idx in zip(scores[q_idx], indices[q_idx]):
            if idx < 0:
                continue
            path = paths[idx]
            results.append({
                "path": path,
                "score": float(score),
                "filename": os.path.basename(path),
                "has_transparency": False,
            })
        all_results.append(results)
    return all_results


def _check_transparency(image_path: str) -> bool:
    """检测图片是否有透明背景"""
    try:
        img = Image.open(image_path)
        # PNG 格式检查 alpha 通道
        if img.mode in ('RGBA', 'LA', 'PA'):
            alpha = img.getchannel('A') if img.mode == 'RGBA' else img.getchannel('A')
            # 检查是否有非完全不透明的像素
            extrema = alpha.getextrema()
            return extrema[0] < 255  # 最小值小于255说明有透明
        # GIF 格式检查透明色
        elif img.mode == 'P' and 'transparency' in img.info:
            return True
        return False
    except Exception:
        return False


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
  .card { background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,.1); position: relative; }
  .card img { width: 100%; height: 160px; object-fit: contain; display: block; background: #f0f0f0; }
  .card-body { padding: 8px 10px; font-size: 0.8rem; color: #555; }
  .card-checkbox { position: absolute; top: 8px; left: 8px; width: 20px; height: 20px; cursor: pointer; }
  .transparency-badge { position: absolute; top: 8px; right: 8px; background: rgba(0,150,255,0.9); color: #fff; padding: 2px 6px; border-radius: 3px; font-size: 0.7rem; font-weight: bold; }
  .score { font-weight: bold; color: #1a1a2e; }
  .fname { word-break: break-all; margin-top: 2px; }
  .empty { text-align: center; padding: 40px; color: #999; }
  #status { color: #888; font-size: 0.9rem; margin-top: 8px; }
  .progress-wrap { display: none; margin-top: 10px; }
  .progress-wrap.show { display: block; }
  .progress-bar { width: 100%; height: 6px; background: #e0e0e0; border-radius: 3px; overflow: hidden; }
  .progress-bar-inner { height: 100%; width: 0%; background: linear-gradient(90deg, #1a1a2e, #3a5ba0); border-radius: 3px; transition: width 0.5s ease; }
  .progress-text { font-size: 0.8rem; color: #888; margin-top: 4px; }
  .pane { display: none; } .pane.active { display: block; }
  .batch-actions { background: #fff; border-radius: 8px; padding: 12px 20px; box-shadow: 0 1px 4px rgba(0,0,0,.1); margin-bottom: 16px; display: none; align-items: center; gap: 12px; }
  .batch-actions.show { display: flex; }
  .batch-actions input[type=text] { flex: 1; padding: 6px 10px; border: 1px solid #ccc; border-radius: 4px; background: #f9f9f9; }
  .batch-actions button { padding: 6px 16px; background: #1a1a2e; color: #fff; border: none; border-radius: 4px; cursor: pointer; font-size: 0.9rem; }
  .batch-actions button:hover { background: #16213e; }
  .batch-actions .count { color: #1a1a2e; font-weight: bold; }
</style>
</head>
<body>
<header>本地图片搜索工具</header>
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

    <div id="status">首次搜索需要热身，耐心等待一分钟</div>
    <div class="progress-wrap" id="progress-wrap">
      <div class="progress-bar"><div class="progress-bar-inner" id="progress-bar"></div></div>
      <div class="progress-text" id="progress-text"></div>
    </div>
  </div>
  <div class="batch-actions" id="batch-actions">
    <button onclick="toggleSelectAll()">全选/取消</button>
    <span class="count">已选 <span id="selected-count">0</span> 张</span>
    <input type="text" id="save-folder" placeholder="点击右侧按钮选择保存位置" readonly>
    <button onclick="selectFolder()">选择文件夹</button>
    <button onclick="batchSave()">保存选中</button>
  </div>
  <div class="results" id="results"></div>
</div>
<script>
let _progressTimer = [];
let _isFirstSearch = true;

function startProgress() {
  const wrap = document.getElementById('progress-wrap');
  const bar = document.getElementById('progress-bar');
  const text = document.getElementById('progress-text');
  wrap.classList.add('show');
  bar.style.width = '5%';
  text.textContent = '准备中...';

  const steps = _isFirstSearch
    ? [
        {pct: 10, msg: '正在加载模型...', delay: 500},
        {pct: 25, msg: '模型加载中，首次需要约30秒...', delay: 3000},
        {pct: 40, msg: '模型加载中，请耐心等待...', delay: 8000},
        {pct: 55, msg: '正在编码查询文本...', delay: 15000},
        {pct: 65, msg: '正在搜索匹配图片...', delay: 10000},
        {pct: 75, msg: '快好了，正在整理结果...', delay: 15000},
        {pct: 85, msg: '即将完成...', delay: 15000},
      ]
    : [
        {pct: 30, msg: '正在分析查询...', delay: 300},
        {pct: 60, msg: '正在搜索匹配图片...', delay: 1000},
        {pct: 80, msg: '正在整理结果...', delay: 1500},
      ];

  _progressTimer = [];
  let elapsed = 0;
  for (const step of steps) {
    elapsed += step.delay;
    const t = setTimeout(() => {
      bar.style.width = step.pct + '%';
      text.textContent = step.msg;
    }, elapsed);
    _progressTimer.push(t);
  }
}

function stopProgress() {
  _progressTimer.forEach(t => clearTimeout(t));
  _progressTimer = [];
  const bar = document.getElementById('progress-bar');
  const text = document.getElementById('progress-text');
  bar.style.width = '100%';
  text.textContent = '完成！';
  _isFirstSearch = false;
  setTimeout(() => {
    document.getElementById('progress-wrap').classList.remove('show');
  }, 800);
}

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
  startProgress();
  const res = await fetch('/search/text', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({query: q, top_k: 20})
  });
  const data = await res.json();
  stopProgress();
  renderResults(data.results);
  let statusMsg = `找到 ${data.results.length} 条结果（耗时 ${data.elapsed}ms）`;
  if (data.llm && data.llm.phrases) {
    statusMsg += `  |  语义理解: ${data.llm.phrases.slice(0, 3).join('、')}`;
  }
  setStatus(statusMsg);
}

async function doImageSearch() {
  const file = document.getElementById('img-file').files[0];
  if (!file) return;
  setStatus('分析图片中...');
  startProgress();
  const fd = new FormData();
  fd.append('file', file);
  fd.append('top_k', 20);
  const res = await fetch('/search/image', {method:'POST', body: fd});
  const data = await res.json();
  stopProgress();
  renderResults(data.results);
  setStatus(`找到 ${data.results.length} 条结果（耗时 ${data.elapsed}ms）`);
}

function renderResults(results) {
  const el = document.getElementById('results');
  const batchEl = document.getElementById('batch-actions');
  if (!results.length) {
    el.innerHTML = '<div class="empty">图库暂无可匹配的图片，试试换个关键词吧</div>';
    batchEl.classList.remove('show');
    return;
  }
  el.innerHTML = results.map((r, idx) => `
    <div class="card">
      <input type="checkbox" class="card-checkbox" data-path="${r.path}" onchange="updateSelectedCount()">
      ${r.has_transparency ? '<span class="transparency-badge">透明</span>' : ''}
      <img src="/img?path=${encodeURIComponent(r.path)}" loading="lazy" onerror="this.style.display='none'">
      <div class="card-body">
        <div class="score">相似度: ${r.score.toFixed(4)}</div>
        <div class="fname">${r.filename}</div>
      </div>
    </div>`).join('');
  batchEl.classList.add('show');
  updateSelectedCount();
}

function updateSelectedCount() {
  const checked = document.querySelectorAll('.card-checkbox:checked').length;
  document.getElementById('selected-count').textContent = checked;
}

function toggleSelectAll() {
  const checkboxes = document.querySelectorAll('.card-checkbox');
  const allChecked = Array.from(checkboxes).every(cb => cb.checked);
  checkboxes.forEach(cb => cb.checked = !allChecked);
  updateSelectedCount();
}

async function selectFolder() {
  try {
    const res = await fetch('/select-folder');
    const data = await res.json();
    if (data.folder) {
      document.getElementById('save-folder').value = data.folder;
    }
  } catch (e) {
    alert(`选择文件夹失败: ${e.message}`);
  }
}

async function batchSave() {
  const folder = document.getElementById('save-folder').value.trim();
  if (!folder) {
    alert('请输入保存路径');
    return;
  }
  const selected = Array.from(document.querySelectorAll('.card-checkbox:checked'))
    .map(cb => cb.dataset.path);
  if (!selected.length) {
    alert('请至少选择一张图片');
    return;
  }
  setStatus(`正在保存 ${selected.length} 张图片...`);
  try {
    const res = await fetch('/batch-save', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({paths: selected, folder: folder})
    });
    const data = await res.json();
    if (data.success) {
      alert(`成功保存 ${data.saved} 张图片到 ${folder}`);
      setStatus(`已保存 ${data.saved} 张图片`);
    } else {
      alert(`保存失败: ${data.error}`);
    }
  } catch (e) {
    alert(`保存失败: ${e.message}`);
  }
}

function setStatus(msg) { document.getElementById('status').textContent = msg; }
</script>
</body>
</html>
"""


def kill_port(port: int):
    """关闭占用指定端口的所有进程（跨平台）"""
    import subprocess
    try:
        if sys.platform == "win32":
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
                ret = subprocess.run(f'taskkill /PID {pid} /F', shell=True,
                                     capture_output=True, text=True)
                if ret.returncode == 0:
                    print(f"[INFO] 已关闭占用端口 {port} 的进程 PID={pid}")
                else:
                    print(f"[WARN] 无法关闭 PID={pid}，请手动执行: taskkill /PID {pid} /F")
        else:
            result = subprocess.run(
                ['lsof', '-ti', f':{port}'],
                capture_output=True, text=True
            )
            pids = set(result.stdout.strip().splitlines())
            for pid in pids:
                if pid:
                    ret = subprocess.run(['kill', '-9', pid],
                                         capture_output=True, text=True)
                    if ret.returncode == 0:
                        print(f"[INFO] 已关闭占用端口 {port} 的进程 PID={pid}")
                    else:
                        print(f"[WARN] 无法关闭 PID={pid}，请手动执行: kill -9 {pid}")
    except Exception as e:
        print(f"[WARN] 清理端口失败: {e}")
        print(f"[HINT] 请手动关闭占用端口 {port} 的进程")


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
        data = request.get_json()
        query = data.get("query", "")
        top_k = int(data.get("top_k", TOP_K))
        t0 = time.time()
        results = search_by_text(query, index_data, top_k)
        elapsed = int((time.time() - t0) * 1000)
        # LLM 增强状态
        llm_info = None
        if LLM_API_KEY:
            cache = _load_llm_cache()
            if query in cache:
                llm_info = {"enabled": True, "phrases": cache[query]}
        return jsonify({"results": results, "elapsed": elapsed, "llm": llm_info})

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

    @app.route("/select-folder")
    def api_select_folder():
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()  # 隐藏主窗口
            root.attributes('-topmost', True)  # 置顶
            folder = filedialog.askdirectory(title="选择保存位置")
            root.destroy()
            if folder:
                return jsonify({"folder": folder})
            else:
                return jsonify({"folder": None})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.route("/batch-save", methods=["POST"])
    def api_batch_save():
        import shutil
        data = request.get_json()
        paths = data.get("paths", [])
        folder = data.get("folder", "")
        if not paths or not folder:
            return jsonify({"success": False, "error": "缺少参数"}), 400
        # 验证所有路径都在索引中
        for path in paths:
            if path not in index_data["paths"]:
                return jsonify({"success": False, "error": f"非法路径: {path}"}), 403
        # 创建目标文件夹
        try:
            os.makedirs(folder, exist_ok=True)
        except Exception as e:
            return jsonify({"success": False, "error": f"无法创建文件夹: {e}"}), 500
        # 复制文件
        saved = 0
        for path in paths:
            try:
                if os.path.exists(path):
                    filename = os.path.basename(path)
                    dest = os.path.join(folder, filename)
                    # 如果文件名冲突，添加序号
                    if os.path.exists(dest):
                        name, ext = os.path.splitext(filename)
                        counter = 1
                        while os.path.exists(dest):
                            dest = os.path.join(folder, f"{name}_{counter}{ext}")
                            counter += 1
                    shutil.copy2(path, dest)
                    saved += 1
            except Exception as e:
                print(f"[WARN] 复制失败: {path} -> {e}")
        return jsonify({"success": True, "saved": saved})

    print(f"\n[INFO] Web 界面已启动: http://127.0.0.1:{port}")
    print("[INFO] 按 Ctrl+C 退出\n")
    app.run(host="127.0.0.1", port=port, debug=False)


# ─────────────────────────────────────────────
# 入口
# ─────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="本地图片搜索工具")
    sub = parser.add_subparsers(dest="cmd")

    p_build = sub.add_parser("build", help="建立/更新索引")
    p_build.add_argument("--dir", default=DEFAULT_IMAGE_DIR)
    p_build.add_argument("--index", default=INDEX_FILE)
    p_build.add_argument("--force", action="store_true")

    p_search = sub.add_parser("search", help="搜索图片")
    p_search.add_argument("--text", help="文字描述搜索")
    p_search.add_argument("--image", help="以图搜图")
    p_search.add_argument("--index", default=INDEX_FILE)
    p_search.add_argument("--top-k", type=int, default=TOP_K)

    p_web = sub.add_parser("web", help="启动 Web 界面")
    p_web.add_argument("--index", default=INDEX_FILE)
    p_web.add_argument("--port", type=int, default=FLASK_PORT)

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
        if not results:
            print("[INFO] 未找到相关图片")
        else:
            print(f"\n{'─'*60}")
            print(f"  搜索结果（共 {len(results)} 条）")
            print(f"{'─'*60}")
            for i, r in enumerate(results, 1):
                print(f"  [{i:>2}] 相似度: {r['score']:.4f}  {r['filename']}")
                print(f"       路径: {r['path']}")
            print(f"{'─'*60}\n")
    elif args.cmd == "web":
        start_web(args.index, args.port)
    else:
        start_web()
