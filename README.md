# 本地图片搜索工具

用中文直接搜索电脑里的照片，完全离线运行，不上传任何数据。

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

### 第一步：安装 Python

1. 下载 Python 3.10 或更新版本：https://www.python.org/downloads/
2. 安装时**必须勾选** "Add Python to PATH"（非常重要！不勾选后面全部会失败）
3. 安装完成后，按 `Win + R` 键，输入 `cmd`，回车
4. 在黑色窗口输入 `python --version`，看到版本号就成功了

### 第二步：安装 VC++ 运行库

PyTorch 依赖微软的 Visual C++ 运行库，大部分电脑已经有了，但如果没有会导致闪退。

**建议先装上，不会冲突：**

下载地址：https://aka.ms/vs/17/release/vc_redist.x64.exe

双击下载的文件，点"安装"，一分钟就好。

### 第三步：安装程序依赖

双击 `install.bat`，等待安装完成即可。

> 安装需要几分钟，看到 "All dependencies installed successfully" 就是成功了

---

## 开始使用

### 1. 构建图片索引（首次使用）

双击 `build.bat`，选择你的图片文件夹，等待索引构建完成。

> 首次构建需要一些时间（取决于图片数量），之后新增图片会自动增量更新

### 2. 启动搜索

双击 `start.bat`，浏览器会自动打开搜索页面。

- 在搜索框输入中文（比如"猫咪"、"日落"），点搜索
- 或者点"以图搜图"，上传一张图片来搜相似的

---

## 常见问题

### 安装阶段

**双击 install.bat 没反应 / 闪退**  
→ Python 没装好。按 `Win + R` 输入 `cmd`，回车，输入 `python --version`  
→ 如果提示"不是内部或外部命令"，说明安装 Python 时没勾选 "Add Python to PATH"  
→ 重新安装 Python，这次记得勾选

**install.bat 提示 "VC++ Redistributable not found"**  
→ 下载安装 VC++ 运行库：https://aka.ms/vs/17/release/vc_redist.x64.exe  
→ 安装完后重新双击 `install.bat`

**install.bat 提示 "PyTorch install failed" 或 "Install failed"**  
→ 网络问题，检查网络连接后重试  
→ 如果公司网络有限制，试试连手机热点

**pip 提示 "不是内部或外部命令"**  
→ 同上，Python 安装时没勾选 "Add Python to PATH"，重装 Python

### 构建索引阶段

**双击 build.bat 报错 "DLL 初始化例程失败" 或 "OSError: c10.dll"**  
→ 没装 VC++ 运行库。下载安装：https://aka.ms/vs/17/release/vc_redist.x64.exe

**build.bat 报错 "连接超时" / "ConnectTimeout"**  
→ 代码会自动使用本地模型，不需要联网。如果仍然报错，检查 models/ 文件夹下是否有 `OFA-Sys_chinese-clip-vit-large-patch14` 目录

**build.bat 报错 "索引文件不存在" / "FileNotFoundError"**  
→ 检查 `src/pkl/` 文件夹是否存在，如果不存在手动创建一个

**构建速度很慢**  
→ 正常现象，每张图片需要几秒处理。2000 张图大约 2~3 小时  
→ 只需要跑一次，之后新增图片会自动增量更新，不需要重新全部构建

### 使用阶段

**提示"索引文件不存在"**  
→ 先双击运行 `build.bat` 构建索引

**start.bat 闪退**  
→ 同"DLL 初始化例程失败"，安装 VC++ 运行库  
→ 或者没有装依赖，先双击 `install.bat`

**浏览器没有自动打开**  
→ 手动在浏览器地址栏输入 http://127.0.0.1:5002

**搜索结果不准确**  
→ 换个关键词试试，比如用"小猫"代替"猫"，用"夕阳"代替"日落"  
→ 或者用"以图搜图"功能，上传一张图片来搜相似的
