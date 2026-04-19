#!/bin/bash
# macOS 一键安装脚本（可在 Finder 中双击运行）

set -e

echo "============================================================"
echo "  本地图片搜索工具 - 一键安装向导"
echo "============================================================"
echo ""
echo "本脚本将自动完成以下步骤："
echo "  1. 检查并安装 Python 环境（如需要）"
echo "  2. 安装所有依赖包"
echo "  3. 选择图片文件夹并构建索引"
echo "  4. 启动搜索服务"
echo ""
echo "整个过程需要 5-15 分钟（取决于网络速度和图片数量）"
echo "首次安装 Python 时可能需要输入系统密码"
echo ""
read -p "按回车继续..."

# 获取脚本所在目录（处理 Finder 双击的情况）
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# ============================================================
# 步骤 1: 检查并安装 Python
# ============================================================
echo ""
echo "[1/4] 检查 Python 环境..."

if command -v python3 &>/dev/null; then
    PYTHON=python3
    PIP="$PYTHON -m pip"
    $PYTHON --version
    echo "Python 环境正常！"
elif command -v python &>/dev/null; then
    PYTHON=python
    PIP="$PYTHON -m pip"
    $PYTHON --version
    echo "Python 环境正常！"
else
    echo ""
    echo "未检测到 Python，开始自动安装..."
    echo ""

    # 检查 Homebrew
    if ! command -v brew &>/dev/null; then
        echo "正在安装 Homebrew（macOS 包管理器）..."
        echo "可能需要输入系统密码，请按提示操作"
        echo ""
        /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

        if [ $? -ne 0 ]; then
            echo ""
            echo "[ERROR] Homebrew 安装失败"
            echo "请检查网络连接，或手动访问 https://brew.sh 安装"
            read -p "按回车退出..."
            exit 1
        fi

        # 添加 Homebrew 到 PATH（Apple Silicon）
        if [ -f "/opt/homebrew/bin/brew" ]; then
            eval "$(/opt/homebrew/bin/brew shellenv)"
        fi
    fi

    echo ""
    echo "正在安装 Python 3..."
    brew install python

    if [ $? -ne 0 ]; then
        echo ""
        echo "[ERROR] Python 安装失败"
        echo "请检查网络连接后重试"
        read -p "按回车退出..."
        exit 1
    fi

    # 重新检测 Python
    if command -v python3 &>/dev/null; then
        PYTHON=python3
        PIP="$PYTHON -m pip"
    else
        echo ""
        echo "[ERROR] Python 安装后仍无法检测到"
        read -p "按回车退出..."
        exit 1
    fi

    echo ""
    $PYTHON --version
    echo "Python 安装成功！"
fi

# ============================================================
# 步骤 2: 安装依赖
# ============================================================
echo ""
echo "[2/4] 安装依赖包（这可能需要几分钟）..."
echo ""

# 检查是否需要虚拟环境
if $PIP install --dry-run torch 2>&1 | grep -q "externally-managed-environment"; then
    echo "检测到 PEP 668 限制，创建虚拟环境..."
    if [ ! -d "venv" ]; then
        $PYTHON -m venv venv
    fi
    source venv/bin/activate
    PYTHON=python
    PIP="$PYTHON -m pip"
    echo "虚拟环境已激活"
    echo ""
fi

echo "正在安装 PyTorch..."
$PIP install torch torchvision

if [ $? -ne 0 ]; then
    echo ""
    echo "[ERROR] PyTorch 安装失败，请检查网络连接后重试"
    read -p "按回车退出..."
    exit 1
fi

echo ""
echo "正在安装其他依赖..."
$PIP install transformers pillow numpy faiss-cpu flask

if [ $? -ne 0 ]; then
    echo ""
    echo "[ERROR] 依赖安装失败"
    echo "[HINT] 如果 faiss-cpu 失败，可以尝试: conda install -c conda-forge faiss-cpu"
    read -p "按回车退出..."
    exit 1
fi

echo ""
echo "正在安装 onnxruntime（可选）..."
$PIP install onnxruntime || {
    echo ""
    echo "[WARN] onnxruntime 安装失败（可选依赖，不影响使用）"
}

echo ""
echo "依赖安装完成！"

# ============================================================
# 步骤 3: 构建索引
# ============================================================
echo ""
echo "[3/4] 构建图片索引..."
echo ""
echo "请在弹出的窗口中选择你的图片文件夹"
sleep 2

# 使用 osascript 调出系统文件夹选择对话框
DIR=$(osascript -e 'tell application "System Events"
    activate
    set folderPath to choose folder with prompt "选择图片文件夹"
    return POSIX path of folderPath
end tell' 2>/dev/null)

if [ -z "$DIR" ]; then
    echo ""
    echo "============================================================"
    echo "[ERROR] 未选择文件夹，无法继续"
    echo "============================================================"
    echo ""
    echo "首次使用必须选择图片文件夹来构建索引"
    echo "请重新运行 setup.command 并选择文件夹"
    echo ""
    echo "============================================================"
    read -p "按回车退出..."
    exit 1
fi

echo ""
echo "已选择文件夹: $DIR"
echo ""
echo "开始构建索引（这可能需要较长时间，请耐心等待）..."

cd src
$PYTHON image_search.py build --dir "$DIR"

if [ $? -ne 0 ]; then
    echo ""
    echo "============================================================"
    echo "[ERROR] 索引构建失败"
    echo "============================================================"
    echo ""
    echo "可能的原因："
    echo "  1. 文件夹路径包含中文或特殊字符"
    echo "     解决：选择路径为纯英文的文件夹"
    echo ""
    echo "  2. 文件夹中没有图片文件"
    echo "     解决：选择包含图片的文件夹"
    echo ""
    echo "  3. 权限问题"
    echo "     解决：确保对文件夹有读取权限"
    echo ""
    echo "============================================================"
    cd ..
    read -p "按回车退出..."
    exit 1
fi

cd ..
echo ""
echo "索引构建完成！"

# ============================================================
# 步骤 4: 启动服务
# ============================================================
echo ""
echo "[4/4] 启动搜索服务..."
echo ""
echo "浏览器将自动打开搜索页面"
echo "如果没有自动打开，请手动访问: http://127.0.0.1:5002"
echo ""
echo "按 Ctrl+C 可以停止服务"
echo ""

export HF_ENDPOINT=https://hf-mirror.com
cd src

# 启动服务（start_web.py 会自动打开浏览器）
$PYTHON start_web.py
