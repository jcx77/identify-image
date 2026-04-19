# -*- coding: utf-8 -*-
"""生成开发日志 Word 文档到 D 盘根目录"""
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn

doc = Document()

# 默认字体
style = doc.styles["Normal"]
font = style.font
font.name = "微软雅黑"
font.size = Pt(10.5)
style.element.rPr.rFonts.set(qn("w:eastAsia"), "微软雅黑")


def add_title(text):
    t = doc.add_heading("", level=0)
    run = t.add_run(text)
    run.font.size = Pt(22)
    run.font.color.rgb = RGBColor(26, 26, 46)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER


def add_date_section(text):
    h = doc.add_heading(text, level=1)
    for run in h.runs:
        run.font.color.rgb = RGBColor(26, 26, 46)


def add_h2(text):
    doc.add_heading(text, level=2)


def add_h3(text):
    doc.add_heading(text, level=3)


def add_text(text):
    doc.add_paragraph(text)


def add_bullet(text):
    doc.add_paragraph(text, style="List Bullet")


def add_kw(keywords):
    p = doc.add_paragraph()
    run = p.add_run("关键词：")
    run.bold = True
    p.add_run(keywords)


# ============================================================
# 正文
# ============================================================

add_title("IdentifyImage 开发日志")
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("项目：本地图片搜索工具  |  自动记录，每次会话更新")
run.font.size = Pt(9)
run.font.color.rgb = RGBColor(128, 128, 128)
doc.add_paragraph()

# ============ 2026-04-19 ============
add_date_section("2026-04-19")
add_kw("一键安装, Python自动安装, 简化流程, 用户体验优化")

# --- 任务一 ---
add_h2("一、一键安装脚本")

add_h3("背景")
add_text("用户反馈安装流程复杂，需要依次双击 install.bat → build.bat → start.bat，容易搞混顺序。希望简化为一键操作。")

add_h3("做了什么")
add_bullet("新增 setup.bat（Windows）和 setup.command（macOS）")
add_bullet("删除原有分步脚本：install.bat/sh、build.bat/sh、start.bat/sh")
add_bullet("setup 脚本合并所有步骤：检测 Python → 安装依赖 → 选择文件夹 → 构建索引 → 启动服务")
add_bullet("macOS 使用 osascript 调出系统文件夹选择对话框，体验和 Windows 一致")
add_bullet("自动处理 macOS PEP 668 限制（创建虚拟环境）")

add_h3("技术细节")
add_bullet("Windows: PowerShell FolderBrowserDialog 选择文件夹")
add_bullet("macOS: osascript 'choose folder' 调出系统对话框")
add_bullet("setup.command 已设置可执行权限，Finder 中可直接双击")
add_bullet("再次运行时自动跳过已安装的依赖，直接启动服务")

add_h2("二、Python 自动安装")

add_h3("背景")
add_text("用户需要手动下载安装 Python，对小白用户门槛较高。希望脚本自动检测并安装 Python。")

add_h3("做了什么")
add_bullet("Windows: 使用 winget 自动安装 Python 3.12（Win10/11 内置）")
add_bullet("macOS: 自动安装 Homebrew（如未安装）+ Python")
add_bullet("安装后自动刷新环境变量，无需重启终端")
add_bullet("如果自动安装失败，给出清晰的手动安装提示")

add_h3("技术细节")
add_bullet("Windows: winget install Python.Python.3.12 --accept-source-agreements")
add_bullet("macOS: 检测 brew 命令，不存在则自动运行 Homebrew 安装脚本")
add_bullet("macOS: Apple Silicon 自动添加 /opt/homebrew/bin 到 PATH")
add_bullet("Windows: 通过注册表读取 PATH 并刷新当前会话")

add_h2("三、文档精简与优化")

add_h3("做了什么")
add_bullet("删除「技术特点」章节，避免技术细节干扰用户")
add_bullet("安装说明精简为一键操作，删除分步安装章节")
add_bullet("新增「安装过程中可能需要的授权操作」提示框")
add_bullet("Windows: UAC 授权、文件夹选择")
add_bullet("macOS: 首次打开授权、密码输入、文件夹选择、隐私授权")
add_bullet("macOS 文件夹选择步骤添加「文件夹路径需要是英文命名」提示")

add_h3("为什么这样做")
add_text("用户看到授权弹窗时不会感到意外，知道这是正常流程，减少疑惑和放弃率。")

add_h2("四、Git 提交记录")

add_h3("提交历史")
add_bullet("9de002a: [简化] 一键安装脚本替代分步安装")
add_bullet("f57ebe9: [优化] Python 自动安装 + 精简文档")
add_bullet("c62d337: [文档] 明确标注安装过程中需要的授权操作")
add_bullet("f59d3dd: [文档] macOS 安装说明添加图片文件夹英文命名提示")

add_h2("五、发布版同步")

add_h3("做了什么")
add_bullet("删除发布版中的分步脚本：install.bat/sh、build.bat/sh、start.bat/sh")
add_bullet("新增：setup.bat、setup.command")
add_bullet("更新：README.md（一键安装说明 + 授权操作提示）")
add_bullet("验证：发布版文件夹只保留必要文件")

# ============ 2026-04-11 ~ 04-12 ============
add_date_section("2026-04-11 ~ 2026-04-12")
add_kw("macOS支持, 跨平台, 批量推理, 图片去重, LLM语义理解, CLIP搜索")

# --- 任务一 ---
add_h2("一、macOS 跨平台支持")

add_h3("做了什么")
add_bullet("从 optimize/local-model 创建分支 feature/macos-support")
add_bullet("新建 install.sh / build.sh / start.sh / scripts/fix_pytorch.sh")
add_bullet(".gitattributes 确保 .sh 文件 LF 行尾，Git 可执行权限已设置")
add_bullet("image_search.py: 新增 _select_device() 支持 DEVICE 环境变量（cuda/mps/cpu 自动选择）")
add_bullet("image_search.py: kill_port() 跨平台（Windows netstat/taskkill, Unix lsof/kill）")
add_bullet("start_web.py: 脚本引用改为同时提示 .bat 和 .sh")
add_bullet("README.md / README.en.md: 添加 macOS 安装教程、PEP 668 提示、DEVICE 说明")

add_h3("卡点与解决")
add_bullet("Windows 创建的 .sh 默认 CRLF → .gitattributes 强制 LF")
add_bullet("onnxruntime macOS 安装偶尔失败 → install.sh 分开装，失败不中断")
add_bullet("faiss-cpu macOS pip 失败 → README 给出 conda install -c conda-forge faiss-cpu 备选")

# --- 任务二 ---
add_h2("二、以图搜图重复结果修复")

add_h3("做了什么")
add_bullet("定位原因：scan_images() 同时搜索 *.jpg 和 *.JPG，大小写不敏感系统导致重复")
add_bullet("修复：用 os.path.normcase() 去重")

add_h3("卡点与解决")
add_bullet("Path.resolve() 在 Windows 上大小写不稳定 → 用 os.path.normcase() 统一后再去重")
add_bullet("旧索引已有重复数据 → 需 --force 重建（已完成，--force 已去掉）")

# --- 任务三 ---
add_h2("三、索引构建速度优化")

add_h3("做了什么")
add_bullet("encode_images() 从逐张推理改为批量推理（batch inference）")
add_bullet("BATCH_SIZE 默认 16，环境变量可配置")
add_bullet("OOM 自动减半 batch_size 降级")
add_bullet("坏图在加载阶段过滤，不影响 batch 中其他图片")
add_bullet("torch.no_grad() 全部替换为 torch.inference_mode()")
add_bullet("新增吞吐日志：进度、速度（张/秒）、已用时间")

add_h3("卡点与解决")
add_bullet("批量推理时坏图导致整个 batch 失败 → 先加载过滤，只送成功的进模型")
add_bullet("内存不足整个 batch 失败 → OOM 捕获后自动减半 batch_size 重试")

add_h3("实测效果")
add_text("2500 张图（去重后）耗时 38 分钟（优化前 1~1.5 小时，提速约 50%）。"
         "CPU 上批量推理收益有限，瓶颈可能在图片 I/O 和模型本身。")

add_h3("可优化")
add_bullet("图片编码器导出 ONNX 可进一步加速（未来考虑）")

# --- 任务四 ---
add_h2("四、LLM 语义理解增强搜索（已实现）")

add_h3("背景")
add_text('用户输入古诗"满身雪白走将来"，CLIP 匹配到"雪"，实际应匹配"白色的鸡"。'
         'CLIP 是图文匹配模型，无法理解古诗隐喻，需要 LLM 做语义理解。')

add_h3("确定方案")
add_bullet("不配 API key → 走现有 CLIP 搜索（完全离线，零影响）")
add_bullet("配了 API key → 搜索前调 LLM，输出 3~5 个视觉描述候选短语")
add_bullet("候选短语接入现有多查询融合逻辑")
add_bullet("精确缓存：同一句话不重复调 API")

add_h3("评估过的替代方案（未采纳）")
add_bullet("本地 NLP（HanLP/LTP）：能分词但无法理解古诗隐喻")
add_bullet("手工知识库：覆盖面取决于维护量，无泛化能力")
add_bullet("近似缓存（embedding 模糊匹配）：工程成本与收益不对等")
add_bullet("用户引导选择：增加交互摩擦")

add_h3("预估影响")
add_bullet("时间：首次查询多 1~2 秒，缓存命中后无额外开销")
add_bullet("费用：每次约 200 tokens / ¥0.0003，可忽略")
add_bullet("可回退：git revert 或不配 API key 即可")

add_h3("实施细节")
add_bullet("配置：LLM_API_KEY / LLM_BASE_URL / LLM_MODEL 环境变量")
add_bullet("LLM 输出 3~5 个视觉描述候选短语，以权重 2.5 追加到多查询融合")
add_bullet("精确缓存到 src/pkl/llm_cache.json，同一查询不重复调用")
add_bullet("Web API 返回 LLM 理解结果，前端状态栏显示前 3 个候选短语")
add_bullet("使用 urllib（标准库），无额外依赖")
add_bullet("README 已添加配置说明和使用示例")

# --- 当前状态 ---
doc.add_page_break()
add_h2("当前状态")
add_bullet("分支 feature/macos-support 上有未 commit 的改动")
add_bullet("索引已用 --force 重建完成（38 分钟），build.bat 中 --force 已去掉")
add_bullet("LLM 语义增强已实现，待测试验证")

# ============ 2026-04-13 ============
add_date_section("2026-04-13")
add_kw(".env自动加载, LLM测试验证, commit提交, API key安全")

add_h2("一、.env 自动加载功能")

add_h3("做了什么")
add_bullet("image_search.py 开头新增 _load_env() 函数，自动加载项目根目录 .env 文件")
add_bullet("使用 os.environ.setdefault()，不覆盖已有环境变量")
add_bullet("零依赖实现（不需要 python-dotenv），约 10 行代码")
add_bullet(".gitignore 添加 .env 和 .env.local 排除规则")
add_bullet("新建 .env.example 示例配置文件（可提交）")

add_h3("方案选择")
add_bullet("方案1（.env 文件自动加载）：一次配置永久生效，适合小白双击启动 ✅ 采用")
add_bullet("方案2（手动设置环境变量）：每次都要手动设置，不适合双击启动场景")

add_h2("二、LLM 语义增强测试验证")

add_h3("测试结果")
add_bullet("DeepSeek API 调用正常，使用用户私人 API key")
add_bullet('"满身雪白走将来" → 一只白色的鸡在走路、白色的公鸡、白色家禽...')
add_bullet('"儿童急走追黄蝶" → 小孩奔跑追赶黄色蝴蝶、儿童在菜花田里追蝴蝶...')
add_bullet('"两个黄鹂鸣翠柳" → 两只黄鹂鸟在翠绿的柳枝上鸣叫...')
add_bullet("缓存机制正常工作（写入 src/pkl/llm_cache.json）")

add_h2("三、README 更新")

add_h3("做了什么")
add_bullet("语义理解增强配置说明重写：方式一（.env 文件，推荐小白）+ 方式二（环境变量）")
add_bullet("添加效果说明和费用估算")

add_h2("四、Git 提交")

add_h3("做了什么")
add_bullet("commit ab33e35: [功能] 支持 macOS 和 LLM 语义增强搜索")
add_bullet("10 个文件，+653 行/-79 行")
add_bullet("API key 在 .env 中，不会被提交（.gitignore 已保护）")

# --- 当前状态 ---
add_h2("当前状态")
add_bullet("分支 feature/macos-support，最新 commit: ab33e35")
add_bullet("所有功能已实现并测试通过")
add_bullet("未 push 到远程（等用户手动 push）")

add_h2("五、文案优化与发布版更新")

add_h3("做了什么")
add_bullet('去掉"完全离线"描述（README.md、src/image_search.py、scripts/gen_doc.py）')
add_bullet("原因：配置 LLM 后会联网调用 API，不再是完全离线")
add_bullet('保留"不上传任何数据"和"本地运行"描述')
add_bullet('搜索框下方添加"首次搜索需要热身，耐心等待一分钟"提示')

add_h3("发布版文件夹更新")
add_bullet("路径：D:\\IdentifyImage_发布版")
add_bullet("更新 5 个文件：build.bat、install.bat、src/image_search.py、src/start_web.py、README.md")
add_bullet("新增 5 个文件：.env.example、build.sh、install.sh、start.sh、scripts/fix_pytorch.sh")
add_bullet("验证：.env（私人配置）不在发布版中")

# --- 最终状态 ---
add_h2("最终状态")
add_bullet("分支 feature/macos-support，commit ab33e35")
add_bullet("发布版已同步最新改动")
add_bullet("有未提交改动：文案优化（去掉完全离线、添加热身提示）")

# ============ 2026-04-14 ============
add_date_section("2026-04-14")
add_kw("多模型支持, 语义理解优化, 低分过滤, 进度条, 讯飞 one-api")

add_h2("一、多 LLM 模型支持")

add_h3("做了什么")
add_bullet("验证公司讯飞 one-api 平台（https://one.iflytek.com）已兼容 OpenAI 格式")
add_bullet("测试调通 Claude Sonnet 4.6，单次搜索约 48~350 tokens")
add_bullet(".env.example 更新为讯飞 one-api 配置示例（默认推荐）")
add_bullet("README 新增服务商对照表，包含讯飞、DeepSeek、通义千问、智谱、OpenAI、Ollama")
add_bullet("代码默认值改为讯飞 one-api + Claude Sonnet 4.6")

add_h3("技术细节")
add_bullet("讯飞 one-api 提供 5 个 Claude 模型：sonnet-4-6, sonnet-4-5, sonnet-4, opus-4-6, haiku-4-5")
add_bullet("API 格式完全兼容 OpenAI，无需修改核心代码")
add_bullet("用户只需填 LLM_API_KEY，无需配置 URL 和模型名")

add_h2("二、语义理解优化（解决叮咛/叮嘱问题）")

add_h3("问题")
add_text("用户搜索'叮咛'搜不中图片，但搜'叮嘱'能搜中。原因是 CLIP 模型训练数据中'叮咛'出现频率低，语义向量偏移。")

add_h3("做了什么")
add_bullet("同义词词典从 13 组扩充到 40+ 组，覆盖情感、动作、自然、颜色等类别")
add_bullet("新增'叮咛'='叮嘱/嘱咐/嘱托/交代/告诫'等映射")
add_bullet("优化 LLM system prompt，增加近义词扩展要求和'叮咛'示例")
add_bullet("搜索时自动扩展同义词，任一变体匹配到就会出结果")

add_h3("匹配度逻辑说明")
add_bullet("CLIP 把文本和图片都编码为 768 维向量")
add_bullet("计算余弦相似度（内积），分数范围 0~1，通常 0.15~0.35")
add_bullet("分数 >0.25 算比较好的匹配，>0.18 显示结果")

add_h2("三、低分结果过滤")

add_h3("做了什么")
add_bullet("新增 MIN_SCORE_THRESHOLD=0.18（可通过环境变量调整）")
add_bullet("低于阈值的结果不显示，避免无关图片干扰")
add_bullet("无结果时前端提示：'图库暂无可匹配的图片，试试换个关键词吧'")

add_h2("四、搜索进度条")

add_h3("背景")
add_text("首次搜索需要加载模型（约 30~60 秒），用户不知道进度以为卡死。")

add_h3("做了什么")
add_bullet("前端新增进度条组件（CSS + JS 动画）")
add_bullet("首次搜索：7 步推进（加载模型→编码文本→搜索匹配→整理结果），覆盖约 60 秒")
add_bullet("后续搜索：3 步快速推进，约 3 秒完成")
add_bullet("搜索完成后进度条自动隐藏")

add_h3("技术细节")
add_bullet("用 setTimeout 链式调用，每步延迟不同")
add_bullet("_isFirstSearch 标志区分首次和后续搜索")
add_bullet("进度条宽度用 CSS transition 平滑过渡")

add_h2("五、Git 提交记录")

add_h3("提交历史")
add_bullet("8c1dd2c: [功能] 多模型支持 + 语义理解优化 + 低分过滤")
add_bullet("a46a13e: [配置] 默认使用讯飞 one-api + Claude Sonnet 4.6")
add_bullet("a418ec5: [优化] 搜索时显示进度条和状态提示")

add_h2("六、发布版同步")

add_h3("做了什么")
add_bullet("同步 3 个文件到 D:\\IdentifyImage_发布版：src/image_search.py, README.md, .env.example")
add_bullet("验证：.env（私人配置）不在发布版中")

# --- 当前状态 ---
add_h2("当前状态")
add_bullet("分支 feature/macos-support，最新 commit: f59d3dd")
add_bullet("所有功能已实现并测试通过")
add_bullet("发布版已同步最新改动")
add_bullet("未 push 到远程（等用户手动 push）")

doc.save("D:/IdentifyImage_开发日志.docx")
print("Done: D:/IdentifyImage_开发日志.docx")
