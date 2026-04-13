"""
图片搜索工具 - 一键启动脚本
双击运行后自动启动 Web 界面并打开浏览器
"""

import os
import sys
import time
import webbrowser
import threading
import subprocess

# 设置 Hugging Face 镜像（确保子进程也能使用）
os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
os.environ["HF_HUB_ENDPOINT"] = "https://hf-mirror.com"

# 配置
INDEX_FILE = "pkl/image_index.pkl"
PORT = 5002
URL = f"http://127.0.0.1:{PORT}"


def check_index():
    """检查索引文件是否存在"""
    if not os.path.exists(INDEX_FILE):
        print("=" * 60)
        print("  ⚠️  未找到图片索引文件")
        print("=" * 60)
        print("\n请先建立索引，有两种方式：")
        print("\n方式一：命令行建立索引")
        print("  python image_search.py build --dir <你的图片目录>\n")
        print("方式二：使用快速建索引脚本")
        print("  运行 build.bat (Windows) 或 ./build.sh (Mac/Linux)\n")
        print("=" * 60)
        input("\n按回车键退出...")
        sys.exit(1)


def open_browser():
    """延迟打开浏览器"""
    time.sleep(2)  # 等待服务器启动
    print(f"\n🌐 正在打开浏览器: {URL}\n")
    try:
        webbrowser.open(URL)
    except Exception as e:
        print(f"⚠️  无法自动打开浏览器: {e}")
        print(f"请手动访问: {URL}")


def main():
    print("=" * 60)
    print("  📷 本地图片搜索工具 - Web 界面启动中...")
    print("=" * 60)

    # 检查索引
    check_index()

    # 在后台线程打开浏览器
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()

    # 启动 Web 服务
    print(f"\n✅ 服务启动成功！")
    print(f"   访问地址: {URL}")
    print(f"\n💡 使用提示:")
    print(f"   - 浏览器会自动打开")
    print(f"   - 关闭此窗口即可停止服务")
    print(f"   - 按 Ctrl+C 也可退出\n")
    print("=" * 60)

    # 调用主程序的 web 命令
    try:
        subprocess.run([sys.executable, "image_search.py", "web", "--port", str(PORT)])
    except KeyboardInterrupt:
        print("\n\n👋 服务已停止")
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        input("\n按回车键退出...")
        sys.exit(1)


if __name__ == "__main__":
    main()
