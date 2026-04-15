# 本地图片搜索工具

用中文直接搜索电脑里的照片，不上传任何数据。

**支持 Windows 和 macOS。**

## 能做什么

- 输入中文关键词（如"猫咪"、"风景"、"证件照"）直接搜索图片
- 用一张图片找相似的图片
- 自动标记透明背景的图片
- 批量保存搜索结果

## 技术特点

- 中文 CLIP 模型（OFA-Sys/chinese-clip-vit-large-patch14），直接理解中文，无需翻译
- ONNX Runtime 加速，CPU 上搜索响应约 2~3 秒
- 文本向量缓存，重复搜索秒出结果
- FAISS 批量检索，高效相似度搜索

---

## 安装教程（三步走）

### Windows

#### 第一步：安装 Python

1. 下载 Python 3.10 或更新版本：https://www.python.org/downloads/
2. 安装时**必须勾选** "Add Python to PATH"（非常重要！不勾选后面全部会失败）
3. 安装完成后，按 `Win + R` 键，输入 `cmd`，回车
4. 在黑色窗口输入 `python --version`，看到版本号就成功了

#### 第二步：安装 VC++ 运行库

PyTorch 依赖微软的 Visual C++ 运行库，大部分电脑已经有了，但如果没有会导致闪退。

**建议先装上，不会冲突：**

双击文件夹里的 `vc_redist.x64.exe`，点"安装"，一分钟就好。

#### 第三步：安装程序依赖

双击 `install.bat`，等待安装完成即可。

> 安装需要几分钟，看到 "All dependencies installed successfully" 就是成功了

### macOS

> ⚠️ **重要提示：** 请不要把本工具文件夹放在「桌面」或「下载」目录，macOS 对这些位置有额外的权限限制，可能导致运行失败。建议放在「文稿」（Documents）或用户主目录下。

#### 第一步：安装 Python

推荐用 Homebrew 安装（打开终端粘贴以下命令）：

```bash
brew install python
```

没有 Homebrew？先装 Homebrew：

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

或者从 https://www.python.org/downloads/ 下载安装包。

安装后验证：

```bash
python3 --version
```

看到版本号（如 `Python 3.12.x`）就是成功了。

#### 第二步：开放脚本权限

macOS 默认不允许运行下载的脚本文件，需要手动开权限。在终端中进入工具目录：

```bash
cd /你的路径/IdentifyImage
chmod +x install.sh build.sh start.sh
```

> 💡 **快捷方法：** 在终端输入 `cd `（cd 后面有个空格），然后把文件夹从 Finder 直接拖进终端窗口，回车即可进入目录。

#### 第三步：安装程序依赖

```bash
./install.sh
```

> macOS 不需要安装 VC++ 运行库
>
> Apple Silicon（M1/M2/M3/M4）会自动使用 MPS 加速，无需额外配置
>
> 如果遇到 `externally-managed-environment` 错误，先创建虚拟环境：
> ```bash
> python3 -m venv venv
> source venv/bin/activate
> ./install.sh
> ```
>
> 如果 faiss-cpu 安装失败，可以用 conda：
> ```bash
> conda install -c conda-forge faiss-cpu
> ```

---

## 开始使用

### 1. 构建图片索引（首次使用）

**Windows：** 双击 `build.bat`，选择你的图片文件夹，等待索引构建完成。

**macOS：** 在终端运行（首次需要授权文件夹访问，点"允许"即可）：

```bash
./build.sh
```

或直接指定路径：

```bash
./build.sh /path/to/your/photos
```

> 首次构建需要一些时间（取决于图片数量），之后新增图片会自动增量更新

### 2. 启动搜索

**Windows：** 双击 `start.bat`，浏览器会自动打开搜索页面。

**macOS：** 在终端运行：

```bash
./start.sh
```

浏览器会自动打开 http://127.0.0.1:5002，如果没有自动打开，手动访问这个地址。

- 在搜索框输入中文（比如"猫咪"、"日落"），点搜索
- 或者点"以图搜图"，上传一张图片来搜相似的

---

## 常见问题

### 安装阶段

**双击 install.bat 没反应 / 闪退（Windows）**  
→ Python 没装好。按 `Win + R` 输入 `cmd`，回车，输入 `python --version`  
→ 如果提示"不是内部或外部命令"，说明安装 Python 时没勾选 "Add Python to PATH"  
→ 重新安装 Python，这次记得勾选

**install.bat 提示 "VC++ Redistributable not found"（Windows）**  
→ 双击文件夹里的 `vc_redist.x64.exe` 安装  
→ 安装完后重新双击 `install.bat`

**install.bat 提示 "PyTorch install failed" 或 "Install failed"**  
→ 网络问题，检查网络连接后重试  
→ 如果公司网络有限制，试试连手机热点

**pip 提示 "不是内部或外部命令"**  
→ 同上，Python 安装时没勾选 "Add Python to PATH"，重装 Python

**macOS 提示 `externally-managed-environment`**
→ 这是 PEP 668 限制，Homebrew Python 默认不允许直接 pip install
→ 解决方案：创建虚拟环境后再安装

```bash
python3 -m venv venv
source venv/bin/activate
./install.sh
```

**macOS 提示 `permission denied`**
→ 在终端进入工具目录，运行：

```bash
chmod +x install.sh build.sh start.sh
```

**macOS 弹出"终端想要访问文稿/桌面/下载"**
→ 点"好"或"允许"，这是 macOS 的隐私保护，需要授权才能读取图片文件夹
→ 如果不小心点了"不允许"，去「系统设置 → 隐私与安全性 → 文件和文件夹」里重新开启

**macOS 构建索引时 Segmentation fault**
→ Apple Silicon 上可能出现，尝试强制使用 CPU：

```bash
DEVICE=cpu ./build.sh /path/to/your/photos
```

**faiss-cpu 安装失败（macOS）**
→ 用 conda 安装：

```bash
conda install -c conda-forge faiss-cpu
```

### 构建索引阶段

**双击 build.bat 报错 "DLL 初始化例程失败" 或 "OSError: c10.dll"（Windows）**  
→ 没装 VC++ 运行库。双击文件夹里的 `vc_redist.x64.exe` 安装

**build.bat 报错 "连接超时" / "ConnectTimeout"**  
→ 代码会自动使用本地模型，不需要联网。如果仍然报错，检查 models/ 文件夹下是否有 `OFA-Sys_chinese-clip-vit-large-patch14` 目录

**build.bat 报错 "索引文件不存在" / "FileNotFoundError"**  
→ 检查 `src/pkl/` 文件夹是否存在，如果不存在手动创建一个

**构建速度很慢**  
→ 正常现象，每张图片需要几秒处理。2000 张图大约 2~3 小时  
→ 只需要跑一次，之后新增图片会自动增量更新，不需要重新全部构建

### 使用阶段

**提示"索引文件不存在"**  
→ 先运行 `build.bat`（Windows）或 `./build.sh`（macOS）构建索引

**start.bat 闪退（Windows）**  
→ 同"DLL 初始化例程失败"，安装 VC++ 运行库  
→ 或者没有装依赖，先双击 `install.bat`

**浏览器没有自动打开**  
→ 手动在浏览器地址栏输入 http://127.0.0.1:5002

**搜索结果不准确**  
→ 换个关键词试试，比如用"小猫"代替"猫"，用"夕阳"代替"日落"  
→ 或者用"以图搜图"功能，上传一张图片来搜相似的

**MPS 加速报错（macOS Apple Silicon）**  
→ 设置环境变量强制使用 CPU：`DEVICE=cpu ./start.sh`

---

## 高级配置

### 设备选择

默认自动选择最佳设备（CUDA > MPS > CPU）。可通过环境变量 `DEVICE` 强制指定：

```bash
# 强制使用 CPU
DEVICE=cpu ./start.sh

# 强制使用 MPS (Apple Silicon)
DEVICE=mps ./start.sh

# 强制使用 CUDA
DEVICE=cuda ./start.sh
```

Windows 下：
```cmd
set DEVICE=cpu
start.bat
```

### 语义理解增强（可选）

默认使用 CLIP 模型直接搜索。如果你需要搜索古诗、成语、典故等抽象内容，可以配置 LLM API 来增强语义理解。

支持任何兼容 OpenAI 格式的 API，包括 DeepSeek、通义千问、智谱 GLM、OpenAI、本地 Ollama 等。

#### 方式一：创建 .env 文件（推荐，适合小白）

1. 在项目根目录新建一个文本文件，命名为 `.env`
   - Windows：用记事本打开 `.env.example`，另存为 `.env`（注意文件类型选"所有文件"）
   - macOS：在终端运行 `cp .env.example .env`

2. 编辑 `.env` 文件，填入你的 API key 和对应的服务商配置：
   ```
   LLM_API_KEY=sk-你的密钥
   LLM_BASE_URL=https://api.deepseek.com
   LLM_MODEL=deepseek-chat
   ```

   其他服务商示例（取消注释即可使用）：
   | 服务商 | LLM_BASE_URL | LLM_MODEL |
   |--------|-------------|-----------|
   | 讯飞 one-api（公司账号，推荐） | https://one.iflytek.com/api/llm/console/chat | claude-sonnet-4-6 |
   | DeepSeek | https://api.deepseek.com | deepseek-chat |
   | 通义千问 | https://dashscope.aliyuncs.com/compatible-mode | qwen-turbo |
   | 智谱 GLM | https://open.bigmodel.cn/api/paas | glm-4-flash |
   | OpenAI | https://api.openai.com | gpt-4o-mini |
   | 本地 Ollama | http://localhost:11434 | qwen2.5:7b |

3. 保存后，直接双击 `start_web.py` 或运行 `./start.sh` 即可，无需每次手动设置

#### 方式二：临时设置环境变量（适合高级用户）

macOS/Linux：
```bash
LLM_API_KEY=你的API密钥 LLM_BASE_URL=https://api.deepseek.com LLM_MODEL=deepseek-chat ./start.sh
```

Windows：
```cmd
set LLM_API_KEY=你的API密钥
set LLM_BASE_URL=https://api.deepseek.com
set LLM_MODEL=deepseek-chat
start.bat
```

#### 效果说明

> 不配置 API key 时，搜索行为和以前完全一样，不受任何影响
>
> 配置后，搜索"满身雪白走将来"会先理解为"白色的鸡"，再去匹配图片
>
> 同义词自动扩展：搜"叮咛"会同时搜索"叮嘱"、"嘱咐"等近义词
>
> 同一查询只调用一次 API，结果会缓存到本地（`src/pkl/llm_cache.json`）
>
> 费用极低：每次查询约 200 tokens，DeepSeek 约 ¥0.0003/次
