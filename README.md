# 本地图片搜索工具

用中文直接搜索电脑里的照片，不上传任何数据。

**支持 Windows 和 macOS。**

## 能做什么

- 输入中文关键词（如"猫咪"、"风景"、"证件照"）直接搜索图片
- 用一张图片找相似的图片
- 自动标记透明背景的图片
- 批量保存搜索结果

---

## 安装使用

完全自动化，无需手动操作。

**Windows：**

1. **双击 `setup.bat`**，按提示操作即可

> ⚠️ **安装过程中可能需要的授权操作：**
>
> 1. **弹出用户账户控制（UAC）**：点"是"（用于安装 Python）
> 2. **弹出文件夹选择窗口**：选择你的图片文件夹
>
> 💡 **如果运行时提示缺少 DLL 文件或闪退**，双击 `vc_redist.x64.exe` 安装 VC++ 运行库（如果已安装会提示"已安装另一个版本"，忽略即可）

**macOS：**

**双击 `setup.command`**，按提示操作即可

> ⚠️ **安装过程中可能需要的授权操作：**
>
> 1. **首次双击提示"无法打开"**：右键 → 打开 → 打开（macOS 安全机制）
> 2. **提示输入密码**：输入你的 Mac 登录密码（用于安装 Python）
> 3. **弹出文件夹选择窗口**：选择你的图片文件夹（**文件夹路径需要是英文命名**）
> 4. **提示"终端想要访问文稿/桌面"**：点"好"或"允许"（macOS 隐私保护）
>
> ⚠️ 请不要把工具文件夹放在「桌面」或「下载」目录，建议放在「文稿」（Documents）或用户主目录下。

`setup` 脚本会自动完成：检测并安装 Python → 安装依赖 → 选择图片文件夹 → 构建索引 → 启动搜索服务。

安装完成后，浏览器会自动打开 http://127.0.0.1:5002。

- 在搜索框输入中文（比如"猫咪"、"日落"），点搜索
- 或者点"以图搜图"，上传一张图片来搜相似的

**之后再次使用：** 直接双击 `setup.bat` 或 `setup.command`，会自动跳过已安装的依赖，直接启动服务。

---

## 常见问题

### 安装阶段

**setup.bat / setup.command 没反应或闪退**  
→ 脚本会自动安装 Python，如果失败请检查网络连接  
→ Windows 用户：确保系统是 Win10 或更新版本（需要 winget）

**Windows 提示 "DLL 初始化例程失败" 或闪退**  
→ 没装 VC++ 运行库。双击文件夹里的 `vc_redist.x64.exe` 安装

**安装依赖时提示网络错误**  
→ 网络问题，检查网络连接后重试  
→ 如果公司网络有限制，试试连手机热点

**macOS 首次双击 setup.command 提示"无法打开"**  
→ 右键 → 打开 → 打开（macOS 安全机制，首次需要这样操作）

**macOS 提示需要输入密码**  
→ 这是安装 Python 时需要的系统权限，输入你的 Mac 登录密码即可

**macOS 弹出"终端想要访问文稿/桌面/下载"**  
→ 点"好"或"允许"，这是 macOS 的隐私保护，需要授权才能读取图片文件夹  
→ 如果不小心点了"不允许"，去「系统设置 → 隐私与安全性 → 文件和文件夹」里重新开启

**构建索引速度很慢**  
→ 正常现象，每张图片需要几秒处理。2000 张图大约 2~3 小时  
→ 只需要跑一次，之后新增图片会自动增量更新

**想重新选择图片文件夹**  
→ 删除 `src/pkl/image_index.pkl` 文件，再次运行 `setup` 会重新选择文件夹

### 使用阶段

**浏览器没有自动打开**  
→ 手动在浏览器地址栏输入 http://127.0.0.1:5002

**搜索结果不准确**  
→ 换个关键词试试，比如用"小猫"代替"猫"，用"夕阳"代替"日落"  
→ 或者用"以图搜图"功能，上传一张图片来搜相似的

**macOS Apple Silicon 报错**  
→ 编辑 `setup.command`，在最后一行 `$PYTHON start_web.py` 前面加上 `DEVICE=cpu`

---

## 高级配置

### 设备选择

默认自动选择最佳设备（CUDA > MPS > CPU）。如果需要强制指定设备，编辑 `setup.bat` 或 `setup.command`：

**Windows (`setup.bat`)：**
在 `cd /d "%~dp0src"` 后面添加：
```cmd
set DEVICE=cpu
```

**macOS (`setup.command`)：**
在最后一行 `$PYTHON start_web.py` 前面添加：
```bash
export DEVICE=cpu
```

### 语义理解增强（可选）

默认使用 CLIP 模型直接搜索。如果你需要搜索古诗、成语、典故等抽象内容，可以配置 LLM API 来增强语义理解。

支持任何兼容 OpenAI 格式的 API，包括 DeepSeek、通义千问、智谱 GLM、OpenAI、本地 Ollama 等。

在项目根目录新建一个文本文件，命名为 `.env`：
- Windows：用记事本打开 `.env.example`，另存为 `.env`（注意文件类型选"所有文件"）
- macOS：在终端运行 `cp .env.example .env`

编辑 `.env` 文件，填入你的 API key 和对应的服务商配置：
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

保存后，直接运行 `setup.bat` 或 `setup.command` 即可。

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
