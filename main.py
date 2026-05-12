#!/usr/bin/env python3
# ============================================================
# main.py  —  程序入口
# ============================================================
"""
Telegram 群文件自动下载工具
================================
用法:
    python main.py

前置条件:
    1. Telegram Desktop 已打开并定位到目标群的文件列表
    2. templates/ 目录中有下载按钮截图（见 README）
    3. 已执行 `pip install -r requirements.txt`

停止方法:
    - 按 Ctrl+C
    - 或将鼠标快速移到屏幕左上角（pyautogui FAILSAFE）
"""

import sys
import time
from pathlib import Path
from loguru import logger

# 确保 templates/ 目录存在
Path("templates").mkdir(exist_ok=True)
Path("logs").mkdir(exist_ok=True)


def _check_deps() -> bool:
    """依赖检查：提前给出友好提示。"""
    missing = []
    for pkg in ["pyautogui", "cv2", "pygetwindow", "PIL", "loguru"]:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)
    if missing:
        print(f"[错误] 缺少依赖: {missing}")
        print("请执行: pip install -r requirements.txt")
        return False
    return True


def _check_templates() -> bool:
    """检查至少有一个模板文件存在。"""
    import config
    tpl_files = [config.TEMPLATE_ORANGE, config.TEMPLATE_BLUE]
    found = [p for p in tpl_files if Path(p).exists()]
    if not found:
        print("\n[警告] 未找到下载按钮模板图片！")
        print("请参考 README：")
        print("  1. 打开 Telegram Desktop，找到群文件列表")
        print("  2. 截取橙色下载按钮图标，保存为:")
        print(f"     {config.TEMPLATE_ORANGE}")
        print("  3. （可选）截取蓝色下载按钮图标，保存为:")
        print(f"     {config.TEMPLATE_BLUE}")
        return False
    print(f"[OK] 找到模板: {found}")
    return True


def main():
    print("=" * 55)
    print("   Telegram 群文件自动下载工具")
    print("=" * 55)

    if not _check_deps():
        sys.exit(1)

    if not _check_templates():
        sys.exit(1)

    from downloader import TelegramFileDownloader

    try:
        bot = TelegramFileDownloader()
    except FileNotFoundError as e:
        logger.error(str(e))
        sys.exit(1)

    print("\n[提示] 3 秒后开始运行，请切换到 Telegram 文件列表界面...")
    for i in range(3, 0, -1):
        print(f"  倒计时 {i}...")
        time.sleep(1)

    try:
        bot.run()
    except KeyboardInterrupt:
        print("\n[已停止] 用户中断")
    except Exception as e:
        logger.exception(f"运行时错误: {e}")
        sys.exit(1)

    print("\n[完成] 所有可见文件处理完毕。")


if __name__ == "__main__":
    main()
