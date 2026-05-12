#!/usr/bin/env python3
# ============================================================
# capture_template.py  —  辅助工具：交互式截取模板图片
# ============================================================
"""
运行此脚本，会弹出全屏截图，用鼠标拖拽选取下载按钮区域，
自动保存到 templates/ 目录。

用法:
    python capture_template.py
"""

import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
    import pyautogui
except ImportError:
    print("请先执行: pip install -r requirements.txt")
    sys.exit(1)

Path("templates").mkdir(exist_ok=True)

# ── 全屏截图 ──────────────────────────────────────────────────
print("[1/3] 正在截取全屏...")
shot = pyautogui.screenshot()
bgr  = cv2.cvtColor(np.array(shot), cv2.COLOR_RGB2BGR)

# 缩小显示（高分屏适配）
scale  = 0.8
small  = cv2.resize(bgr, (0, 0), fx=scale, fy=scale)
clone  = small.copy()

# ── 鼠标拖拽选框 ──────────────────────────────────────────────
start_pt = None
end_pt   = None
drawing  = False


def on_mouse(event, x, y, flags, param):
    global start_pt, end_pt, drawing, small, clone

    if event == cv2.EVENT_LBUTTONDOWN:
        drawing  = True
        start_pt = (x, y)
        end_pt   = (x, y)

    elif event == cv2.EVENT_MOUSEMOVE and drawing:
        end_pt = (x, y)
        tmp    = clone.copy()
        cv2.rectangle(tmp, start_pt, end_pt, (0, 255, 0), 2)
        cv2.imshow("选取下载按钮区域  [Enter=确认  Esc=取消]", tmp)

    elif event == cv2.EVENT_LBUTTONUP:
        drawing = False
        end_pt  = (x, y)


cv2.namedWindow("选取下载按钮区域  [Enter=确认  Esc=取消]", cv2.WINDOW_NORMAL)
cv2.setMouseCallback("选取下载按钮区域  [Enter=确认  Esc=取消]", on_mouse)
cv2.imshow("选取下载按钮区域  [Enter=确认  Esc=取消]", small)

print("[2/3] 在弹出窗口中拖拽鼠标框选下载按钮，按 Enter 确认，Esc 取消")

while True:
    key = cv2.waitKey(20) & 0xFF
    if key == 13 and start_pt and end_pt:   # Enter
        break
    if key == 27:                            # Esc
        print("已取消")
        cv2.destroyAllWindows()
        sys.exit(0)

cv2.destroyAllWindows()

# ── 还原到原始坐标并裁剪 ──────────────────────────────────────
x1, y1 = min(start_pt[0], end_pt[0]), min(start_pt[1], end_pt[1])
x2, y2 = max(start_pt[0], end_pt[0]), max(start_pt[1], end_pt[1])

ox1 = int(x1 / scale)
oy1 = int(y1 / scale)
ox2 = int(x2 / scale)
oy2 = int(y2 / scale)

crop = bgr[oy1:oy2, ox1:ox2]
if crop.size == 0:
    print("[错误] 选区为空，请重新运行并正确框选")
    sys.exit(1)

# ── 保存 ─────────────────────────────────────────────────────
out_path = "templates/download_btn_orange.png"
cv2.imwrite(out_path, crop)
print(f"[3/3] 模板已保存: {out_path}  ({crop.shape[1]}x{crop.shape[0]} px)")
print("你也可以将蓝色按钮截图保存为: templates/download_btn_blue.png")
