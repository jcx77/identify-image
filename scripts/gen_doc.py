# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

doc = Document()

# 设置默认字体
style = doc.styles["Normal"]
font = style.font
font.name = "微软雅黑"
font.size = Pt(10.5)
style.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")


def add_title(text):
    title = doc.add_heading("", level=0)
    run = title.add_run(text)
    run.font.size = Pt(22)
    run.font.color.rgb = RGBColor(26, 26, 46)
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_subtitle(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(text)
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(128, 128, 128)


def add_h1(text):
    doc.add_heading(text, level=1)


def add_h2(text):
    doc.add_heading(text, level=2)


def add_h3(text):
    doc.add_heading(text, level=3)


def add_text(text):
    doc.add_paragraph(text)


def add_bullet(text):
    doc.add_paragraph(text, style="List Bullet")


def add_problem(title_text, desc):
    p = doc.add_paragraph()
    run = p.add_run(title_text + "：")
    run.bold = True
    p.add_run(desc)


def add_table(headers, data):
    table = doc.add_table(rows=len(data) + 1, cols=len(headers), style="Table Grid")
    for i, h in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = h
        for paragraph in cell.paragraphs:
            for run in paragraph.runs:
                run.bold = True
    for r, row_data in enumerate(data):
        for c, val in enumerate(row_data):
            table.rows[r + 1].cells[c].text = val
    doc.add_paragraph()


# ============================================================
# 正文
# ============================================================

add_title("电子课本图片素材搜索工具 — 开发过程记录")
add_subtitle("项目：小学语文电子课本  |  负责人：王晨霜  |  开发时间：2026年3月31日 - 4月10日")
doc.add_paragraph()

# ============ 一、项目背景 ============
add_h1("一、项目背景与目标")
add_text(
    "在电子课本制作过程中，团队积累了大量图片素材（数千张），但查找特定图片一直依赖人的记忆："
    "如果记得很清楚，找一张图片大约需要1~2分钟；如果只是有印象但记不清楚，需要5分钟甚至更久；"
    "如果从未见过这张图片，则完全无法复用，只能重新寻找或采购。"
)
add_text(
    "为解决这一痛点，我们使用Claude Code辅助开发了一个本地图片语义搜索工具，"
    "支持用中文关键词直接搜索图片，也支持以图搜图，数据不上传，最终将查找时间从平均3分钟缩短到2秒。"
)

# ============ 二、开发过程 ============
add_h1("二、完整开发过程")

# --- 阶段1 ---
add_h2("阶段一：基础框架搭建（3月31日 - 4月1日）")

add_h3("做了什么")
add_bullet("使用Claude Code搭建基础搜索引擎（image_search.py），基于英文CLIP模型（laion/CLIP-ViT-L-14）")
add_bullet("实现核心功能：扫描图片文件夹 -> 提取图片特征向量 -> 构建FAISS索引 -> 文字搜图")
add_bullet("开发Flask Web界面，支持浏览器操作")
add_bullet("实现多查询变体融合：将用户输入扩展为多个英文查询（如 cat、a photo of cat、an image of cat），加权融合提升召回率")

add_h3("遇到的问题")
add_problem("索引路径问题", "修改目录位置后索引文件找不到，多次调整相对路径。")
add_problem("检索策略调优", "初版搜索结果排序不理想，反复优化检索策略——添加MMR多样性控制、重排序机制、动态权重调整。")
add_problem("命令行功能丢失", "优化Web界面时不小心破坏了命令行搜索入口，需要恢复。")

# --- 阶段2 ---
add_h2("阶段二：功能完善（4月2日 - 4月3日）")

add_h3("做了什么")
add_bullet("添加中文->英文翻译组件（MyMemoryTranslator），让用户可以输入中文关键词搜索")
add_bullet("添加批量保存功能：勾选搜索结果中的图片，一键保存到指定文件夹")
add_bullet("添加透明背景检测：搜索结果中自动标记有透明通道的PNG图片")
add_bullet("添加索引构建时间统计，方便评估处理速度")
add_bullet("自动处理损坏的索引文件，增强鲁棒性")
add_bullet("整理项目目录结构，build.bat / start.bat 移至根目录方便使用")

add_h3("遇到的问题")
add_problem(
    "翻译不准确",
    "中文\"证件照\"、\"风景\"等词翻译成英文后语义偏移，导致搜索结果不准确。"
    "这是英文CLIP模型的固有缺陷——中文查询必须先翻译，翻译质量直接影响搜索准确度。",
)
add_problem(
    "翻译API网络延迟",
    "MyMemoryTranslator是在线API，首次翻译需要0.5~2秒网络请求，离线时直接失败。",
)
add_problem("透明标识丢失", "多查询融合过程中has_transparency字段被丢弃，需要修复字段传递。")
add_problem("图片显示裁切", "Web界面图片显示使用cover模式导致图片被裁切放大，改为contain模式。")

# --- 阶段3 ---
add_h2("阶段三：本地模型与部署优化（4月7日 - 4月8日）")

add_h3("做了什么")
add_bullet("支持本地模型加载：优先从models/目录读取模型文件，避免每次联网下载")
add_bullet("镜像配置优化：仅在网络下载时设置HuggingFace镜像，本地加载不设环境变量")
add_bullet("build.bat改为弹出文件夹选择对话框，替代手动输入路径")
add_bullet("首次搜索添加热身提示，告知用户模型正在加载")
add_bullet("简化README为傻瓜式安装教程")

add_h3("遇到的问题")
add_problem(
    "build.bat中文乱码",
    "bat文件用UTF-8编码，但cmd默认GBK，导致中文乱码。先改为英文提示，后通过chcp 65001解决。",
)
add_problem("模型文件体积大", "CLIP模型约1.7GB，网络下载慢且不稳定，必须支持本地离线加载。")

# --- 阶段4 ---
add_h2("阶段四：搜索速度优化（4月9日）")

add_h3("做了什么")
add_text("搜索响应约10秒，用户体验差。我们进行了三项零精度损失的优化：")
add_bullet("批量文本编码：将6个查询变体从逐个编码改为一次性批量编码，减少模型调用次数")
add_bullet("延迟透明度检测：从对所有候选图片检测，改为只对最终10个结果检测，避免不必要的文件I/O")
add_bullet("ONNX Runtime加速：将CLIP文本编码器导出为ONNX格式，用ONNX Runtime替代PyTorch推理，CPU上提速3~5倍")
add_bullet("文本向量缓存：相同查询文本直接返回缓存向量，重复搜索0毫秒")
add_bullet("FAISS批量搜索：将6次独立的FAISS检索合并为1次批量调用")

add_h3("遇到的问题")
add_problem(
    "ONNX导出失败",
    "新版PyTorch默认使用dynamo-based导出器，与OpenCLIP模型不兼容，"
    "导致形状错误（input shape {77,3,768} vs requested {77,768}）。解决方案：设置dynamo=False使用legacy exporter。",
)
add_problem(
    "ONNX导出文件异常小",
    "首次导出的ONNX文件只有1MB（正常应为400+MB），因为dynamo exporter没有正确导出权重。"
    "切换legacy exporter后导出472MB，验证通过。",
)
add_problem(
    "Windows编码问题",
    "PyTorch的ONNX导出日志包含emoji字符，在Windows GBK终端下抛出UnicodeEncodeError。"
    "通过设置PYTHONIOENCODING=utf-8解决。",
)
add_problem(
    "onnxruntime安装依赖冲突",
    "Python 3.14环境下pip无法解析protobuf依赖，需要先手动安装protobuf再装onnxruntime。",
)
add_problem(
    "Tokenizer冷启动慢",
    "首次调用open_clip.get_tokenizer()需要加载整个open_clip库（约60秒），但这是一次性开销，后续调用无延迟。",
)

add_h3("优化效果")
add_table(
    ["指标", "优化前", "优化后"],
    [
        ["文本编码（6个变体）", "3~6秒", "~1秒（ONNX）/ 0ms（缓存）"],
        ["FAISS搜索", "6次独立调用", "1次批量调用"],
        ["整体搜索响应", "~10秒", "~2-3秒（首次）/ <1秒（重复）"],
    ],
)

# --- 阶段5 ---
add_h2("阶段五：切换中文CLIP模型（4月9日）")

add_h3("做了什么")
add_text(
    "英文CLIP模型的根本缺陷是：中文搜索必须经过翻译，翻译质量直接制约搜索准确度。"
    "我们决定切换为中文CLIP模型（OFA-Sys/chinese-clip-vit-large-patch14），该模型专门为中文训练，"
    "可以直接理解中文语义，完全跳过翻译环节。"
)
add_bullet("将MODEL_NAME从英文模型切换为中文CLIP模型")
add_bullet("适配模型加载：使用ChineseCLIPModel + ChineseCLIPProcessor（非通用CLIPModel）")
add_bullet("去掉翻译环节：search_by_text中不再调用translate_to_english()")
add_bullet("多查询变体改为中文模板：\"猫的图片\"、\"猫的照片\"、\"一张猫的图\"等")

add_h3("遇到的问题")
add_problem(
    "用旧索引搜索没有准确度",
    "切换模型后直接搜索，结果完全不准。原因：旧索引是英文模型编码的向量，与中文模型不兼容。必须用新模型重建索引。",
)
add_problem(
    "索引重建报FileNotFoundError",
    "INDEX_FILE使用相对路径\"pkl/image_index.pkl\"，从项目根目录运行时路径不对。修复：改为基于__file__的绝对路径。",
)
add_problem(
    "HuggingFace联网超时",
    "模型在本地HuggingFace缓存中，但transformers库默认先联网检查更新，网络不通就超时报错。"
    "修复：在代码中默认设置HF_HUB_OFFLINE=1，优先使用本地缓存。",
)
add_problem(
    "尝试离线翻译方案失败",
    "为提升翻译质量，尝试安装argostranslate离线翻译库，但其依赖stanza需要从GitHub下载语言资源，网络超时。"
    "尝试Helsinki-NLP/opus-mt-zh-en翻译模型，HuggingFace和镜像站均503。最终放弃翻译方案，直接切换中文模型彻底解决。",
)

add_h3("验证结果")
add_text("用10张测试图片重建索引后，中文搜索准确度验证：")
add_table(
    ["搜索词", "第一个结果", "分数"],
    [
        ["山", "珠穆朗玛峰.jpg", "0.275"],
        ["思考", "思考.png", "0.700"],
        ["印刷术", "印刷术.png", "0.593"],
        ["骄傲", "骄傲.png", "0.733"],
        ["维吾尔", "维吾尔.png", "0.688"],
    ],
)

# --- 阶段6 ---
add_h2("阶段六：打包分发（4月9日 - 4月10日）")

add_h3("做了什么")
add_bullet("将工具打包为可分发的离线安装包（D:\\IdentifyImage_发布版）")
add_bullet("内置中文CLIP模型文件（1.6GB），无需用户联网下载")
add_bullet("编写install.bat一键安装脚本，双击即可安装所有Python依赖")
add_bullet("内置VC++ Redistributable安装包（vc_redist.x64.exe），解决DLL缺失问题")
add_bullet("编写完整的README文档，覆盖安装/构建/使用三个阶段的常见问题及解决办法")

add_h3("遇到的问题")
add_problem("install.bat中文乱码", "bat文件包含中文在cmd中显示乱码，改为纯英文提示。")
add_problem(
    "分发给别人后DLL报错",
    "对方电脑缺少VC++ Redistributable运行库，PyTorch的c10.dll初始化失败。"
    "解决：将vc_redist.x64.exe内置到发布版文件夹中。",
)
add_problem(
    "分发后模型加载超时",
    "对方电脑网络环境无法访问HuggingFace，代码尝试联网检查更新导致超时。修复：默认启用离线模式。",
)

# ============ 三、最终效果 ============
add_h1("三、最终效果")
add_table(
    ["指标", "优化前（人工）", "优化后（工具）"],
    [
        [
            "查找速度",
            "记忆清晰：1~2分钟\n印象模糊：5分钟+\n未见过：无法复用",
            "中文搜索：2秒\n以图搜图：2秒\n重复搜索：<1秒",
        ],
        ["准确度", "依赖记忆，容易遗漏", "语义理解，支持模糊搜索"],
        ["素材复用率", "仅限记忆范围内的素材", "全量素材均可被搜索"],
        ["人效提升", "—", "约98%（按平均3分钟->2秒计算）"],
    ],
)

# ============ 四、技术架构 ============
add_h1("四、技术架构")
add_bullet("搜索模型：中文CLIP（OFA-Sys/chinese-clip-vit-large-patch14），768维向量，直接理解中文语义")
add_bullet("向量检索：FAISS IndexFlatIP（内积相似度），支持批量检索")
add_bullet("推理加速：ONNX Runtime（CPU上提速3~5倍），文本向量缓存（重复查询0延迟）")
add_bullet("搜索策略：多查询变体融合 + 同义词扩展（40+组） + 文件名匹配加权 + 重排序 + MMR多样性控制")
add_bullet("语义增强：可选 LLM API（支持讯飞 one-api / DeepSeek / 通义千问等），理解古诗、成语、近义词")
add_bullet("结果过滤：最低相似度阈值（0.18），低分结果不显示")
add_bullet("Web界面：Flask + 原生HTML/CSS/JS，搜索进度条，浏览器操作")
add_bullet("部署方式：本地运行，双击bat文件即可使用")

# ============ 五、开发工具 ============
add_h1("五、开发工具")
add_text(
    "本工具全程使用Claude Code（Claude Opus 4.6模型）辅助开发，包括："
    "代码编写、bug调试、性能分析、ONNX导出、文档编写等。"
    "从零到可分发的完整工具，开发周期约1周。"
)

# ============ 六、后续规划 ============
add_h1("六、后续规划")
add_bullet("收集团队使用反馈，持续优化搜索准确度")
add_bullet("探索图片批量编码加速（GPU批处理、图片编码器ONNX导出），缩短索引构建时间")
add_bullet("考虑支持更多图片格式和更大规模的素材库")

doc.save("D:/电子课本图片搜索工具_开发过程记录.docx")
print("Done!")
