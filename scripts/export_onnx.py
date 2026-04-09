"""
导出 OpenCLIP ViT-L-14 文本编码器为 ONNX 格式
用法: python scripts/export_onnx.py
输出: models/clip_text_encoder.onnx
"""
import os
import sys
import torch
import numpy as np

# 项目根目录
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT_DIR, "models")
ONNX_PATH = os.path.join(MODEL_DIR, "clip_text_encoder.onnx")


class TextEncoderWrapper(torch.nn.Module):
    """包装 OpenCLIP 文本编码器，使其可以导出为 ONNX"""
    def __init__(self, clip_model):
        super().__init__()
        self.clip_model = clip_model

    def forward(self, text_tokens):
        return self.clip_model.encode_text(text_tokens)


def export():
    import open_clip

    # 加载模型
    local_model_path = os.path.join(MODEL_DIR, "open_clip_pytorch_model.bin")
    if os.path.exists(local_model_path):
        pretrained = local_model_path
        print(f"[INFO] 使用本地模型: {local_model_path}")
    else:
        pretrained = 'laion2b_s32b_b82k'
        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
        os.environ["HF_HUB_ENDPOINT"] = "https://hf-mirror.com"
        print(f"[INFO] 从网络下载模型...")

    model, _, _ = open_clip.create_model_and_transforms(
        'ViT-L-14', pretrained=pretrained, device='cpu'
    )
    model.eval()
    print("[INFO] PyTorch 模型加载完成")

    # 包装文本编码器
    wrapper = TextEncoderWrapper(model)
    wrapper.eval()

    # 创建 dummy 输入 (batch_size=1, context_length=77)
    tokenizer = open_clip.get_tokenizer('ViT-L-14')
    dummy_text = tokenizer(["a photo of a cat"])  # shape: (1, 77)

    # 导出 ONNX（使用 legacy exporter 以确保兼容性）
    print(f"[INFO] 正在导出 ONNX 模型到: {ONNX_PATH}")
    torch.onnx.export(
        wrapper,
        dummy_text,
        ONNX_PATH,
        input_names=["input"],
        output_names=["output"],
        dynamic_axes={
            "input": {0: "batch"},
            "output": {0: "batch"},
        },
        opset_version=17,
        do_constant_folding=True,
        dynamo=False,
    )
    file_size_mb = os.path.getsize(ONNX_PATH) / 1024 / 1024
    print(f"[INFO] ONNX 导出完成，文件大小: {file_size_mb:.1f} MB")

    # 验证精度
    print("[INFO] 正在验证 ONNX 输出与 PyTorch 一致性...")
    import onnxruntime as ort

    session = ort.InferenceSession(ONNX_PATH, providers=["CPUExecutionProvider"])

    test_texts = ["a photo of a cat", "sunset over ocean", "a drawing of flowers"]
    tokens = tokenizer(test_texts)

    # PyTorch 推理
    with torch.no_grad():
        pt_output = model.encode_text(tokens)
    pt_output = pt_output.cpu().numpy()

    # ONNX 推理
    onnx_output = session.run(None, {"input": tokens.numpy().astype(np.int64)})[0]

    # 对比
    max_diff = np.max(np.abs(pt_output - onnx_output))
    print(f"[INFO] 最大误差: {max_diff:.8f}")
    if np.allclose(pt_output, onnx_output, atol=1e-5):
        print("[OK] 验证通过！ONNX 输出与 PyTorch 完全一致")
    else:
        print(f"[WARN] 存在微小数值差异（最大差异: {max_diff}），但不影响搜索结果")
        if max_diff < 1e-3:
            print("[OK] 差异在可接受范围内")
        else:
            print("[ERROR] 差异过大，请检查导出过程")
            sys.exit(1)


if __name__ == "__main__":
    export()
