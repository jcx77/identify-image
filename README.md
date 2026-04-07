# 本地图片搜索工具

用文字或图片搜索电脑里的照片，完全离线运行，不上传任何数据。

## 能做什么

- 输入"猫咪"找出所有猫的照片
- 用一张图片找相似的图片
- 自动标记透明背景的图片
- 批量保存搜索结果

---

## 安装教程（三步走）

### 第一步：安装 Python

1. 下载 Python 3.10 或更新版本：https://www.python.org/downloads/
2. 安装时**勾选** "Add Python to PATH"（重要！）
3. 安装完成后，按 `Win + R` 键，输入 `cmd`，回车
4. 在黑色窗口输入 `python --version`，看到版本号就成功了

### 第二步：安装程序依赖

在刚才的黑色窗口（cmd）里，**依次**复制粘贴下面两行命令，每行回车执行：

```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

```bash
pip install open_clip_torch transformers pillow numpy faiss-cpu flask deep-translator
```

> 每行命令执行需要几分钟，看到 "Successfully installed" 就是成功了

### 第三步：准备图片索引

1. 找到下载的文件夹，双击 `build.bat`
2. 会弹出窗口让你选择图片文件夹（就是你想搜索的照片所在的文件夹）
3. 等待进度条走完（第一次会下载模型，大约 1.7GB，需要等几分钟）

---

## 开始使用

双击 `start.bat`，浏览器会自动打开搜索页面。

- 在搜索框输入文字（比如"猫咪"），点搜索
- 或者点"上传图片"按钮，选一张图片来搜相似的

---

## 遇到问题怎么办

**提示"索引文件不存在"**  
→ 先双击运行 `build.bat`

**模型下载很慢**  
→ 耐心等待，或者连接手机热点试试

**安装依赖时报错**  
→ 确认第一步安装 Python 时勾选了 "Add Python to PATH"  
→ 关闭 cmd 窗口重新打开再试

**搜索结果不准确**  
→ 换个关键词试试，或者用图片搜索
